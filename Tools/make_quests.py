"""Pribeh hry: postavy a jejich ukoly do tabulky DT_Quests. Novy ukol = novy radek, po zmene staci spustit znovu.
Postavy podle Id stavi do sveta make_world.py, prubeh ridi Source/Yamurath/Combat/Quests.cpp."""
import json
import math
import os
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from lowpoly import *  # noqa: E402,F403

# souradnice mist a kamenu primo z mapy, aby se znacka nerozesla se svetem
source = open(os.path.join(HERE, "make_world.py"), encoding="utf-8").read()
world = {"__file__": os.path.join(HERE, "make_world.py")}
exec(source.split("# --- tvar krajiny")[0], world)
exec(source[source.index("stones = ["):source.index("for x, y, level, name, monsters")], world)
STONE = {s[3]: s[:2] for s in world["stones"]}
PLACE = {k: world[k] for k in ("CAMP", "SWAMP", "GRAVES", "GORGE", "LAVA", "TEMPLE", "HAMLET")}
FOLK = world["FOLK"]
ANIMALS = ["Wolf", "AlphaWolf", "Boar", "Tiger", "Bear", "Raptor"]
ORCS = ["Orc", "OrcFighter"]

# Id, kdo dava, komu se odevzda, od levelu, po kterem ukolu, druh, cile, pocet, misto, podil levelu ve zkusenostech, Yang, vec, bonusy,
# nazev, kratky ukol, nabidka, cekani, podekovani
Q = [
    ("Vlci", "Starosta", "", 1, "", "Kill", ["Wolf"], 6, (10, -139), 0.8, 60, "", 0,
     "Vlci u cesty", "Zabij vlky severně od vesnice",
     "Vítej v Yamurathu, poutníku. Od té noci, kdy z nebe spadly kameny, chodí vlci až k prvním domům. Děti nesmí ven a rýže zůstává na poli. Vyžeň je, prosím, od severní cesty.",
     "Vlci se potulují hned za červenými branami. Drž se cesty a dávej pozor na záda.",
     "Dnes v noci vesnice poprvé klidně usne. Máš pevnou ruku, a tu teď budeme potřebovat."),
    ("Kenta", "Starosta", "Lovec", 1, "Vlci", "Talk", [], 0, None, 0.25, 30, "", 0,
     "Muž z lesa", "Promluv si s lovcem Kentou u jezírka",
     "Vlci tu byli vždycky, ale nikdy takhle zuřiví. Lovec Kenta zná les nejlíp z nás všech. Stojí u jezírka pod pagodou, zeptej se ho, co viděl.",
     "Kenta stojí u jezírka, kousek odsud.",
     "Takže tě posílá Hiroši. Dobře. To, co jsem viděl v lese, by totiž sám neuvěřil."),
    ("VlciKamen", "Starosta", "", 2, "Kenta", "Stone", ["Vlčí kámen Yamur"], 1, STONE["Vlčí kámen Yamur"], 0.9, 150, "LeatherBoots", 1,
     "Co spadlo z nebe", "Rozbij Vlčí kámen Yamur",
     "Kenta má pravdu. Kámen v lese na východě pulzuje jako srdce a zvířata kolem něj šílí. Rozbij ho. Až začne praskat, přiběhnou ho bránit, tak si nech dost sil.",
     "Vlčí kámen leží v lese východně od pagody. Na mapě ho máš označený.",
     "Slyšel jsem tu ránu až sem! Kameny se časem vrátí, ale teď víme, že krvácejí. Vezmi si tohle, patřilo to mému synovi."),
    ("Pagoda", "Starosta", "Mnich", 3, "VlciKamen", "Talk", [], 0, None, 0.3, 40, "", 0,
     "Hlas starého zvonu", "Promluv si s mnichem Dógenem v bambusovém lese",
     "Jeden kámen jsme rozbili, ale jsou jich v kraji tucty. Mnich Dógen čte staré svitky. Najdeš ho u zvoničky v bambusovém lese na západ od vesnice.",
     "Z náměstí vede k Dógenovi kamenná cestička kolem svatyně, pořád na západ. Až zašumí bambus, jsi tam.",
     "Čekal jsem tě. Svitky mluví o válečníkovi, který přijde, až nebe začne plakat kamením."),

    ("Smecka", "Lovec", "", 3, "Kenta", "Kill", ["AlphaWolf"], 3, None, 0.9, 120, "", 0,
     "Vůdce smečky", "Zabij vůdce smečky",
     "Obyčejní vlci utečou. Jejich vůdci ne. Jsou větší, tmavší a oči jim svítí jako ten kámen. Bez nich se smečky rozpadnou.",
     "Vůdce smečky poznáš snadno. Je to ten, který neuhne.",
     "Dobrá práce. Tahle jizva? Ta je taky od jednoho z nich."),
    ("Buvoli", "Lovec", "", 4, "Smecka", "Kill", ["Boar"], 8, None, 0.9, 160, "LeatherHelmet", 1,
     "Rozzuření buvoli", "Zabij divoké buvoly",
     "Buvoli převrátili kupcům dva vozy. Dřív tahali pluhy, teď útočí na všechno, co se hne. Je mi jich líto, ale někdo to udělat musí.",
     "Buvoli se drží na loukách dál od vesnice.",
     "Ať odpočívají. Z jejich kůží bude aspoň dobrá výstroj, vezmi si kus."),
    ("Tygri", "Lovec", "", 6, "Buvoli", "Kill", ["Tiger", "Bear"], 10, None, 0.9, 260, "", 0,
     "Bílý stín", "Zabij tygry a levharty",
     "Bílý tygr byl odjakživa strážcem hor. Teď sestoupil do údolí a s ním i černí levharti. Neuslyšíš je, dokud nebude pozdě.",
     "Tygři a levharti loví mezi hradem a skřetím táborem.",
     "Ty se opravdu vracíš pokaždé živý. Začínám si zvykat."),
    ("DenniLov", "Lovec", "", 2, "Kenta", "Kill", ANIMALS, 20, None, 0.5, 120, "", 0,
     "Denní lov", "Ulov zvířata",
     "Les potřebuje klid a já potřebuju kůže. Každý den ti zaplatím za dvacet kusů, je jedno jakých.",
     "Dvacet kusů. Počítám poctivě.",
     "Přesně dvacet. Zítra tu budu zase."),

    ("Ocel", "Kovar", "", 4, "", "Stone", [], 2, None, 0.8, 200, "Moon", 1,
     "Nebeská ocel", "Rozbij dva kameny Yamur",
     "Vidíš tenhle úlomek? Z kamene Yamur. Taví se pomalu a zpívá, když do něj uhodíš. Přines mi úlomky ze dvou kamenů a ukovám ti čepel, jakou tu nikdo nemá.",
     "Dva kameny. Je mi jedno které, jen ať jsou úlomky čerstvé.",
     "Poslouchej, jak zní! Tady ji máš. A pamatuj, že i dobrou čepel můžu ještě vylepšit."),
    ("DenniUlomky", "Kovar", "", 5, "Ocel", "Stone", [], 3, None, 0.6, 250, "", 0,
     "Úlomky do výhně", "Rozbij tři kameny Yamur",
     "Výheň žere úlomky rychleji než já rýži. Každý den vezmu ze tří kamenů a dobře zaplatím.",
     "Tři kameny denně, víc neunesu.",
     "Krása. Zítra přijď zas, oheň nesmí vyhasnout."),
    ("Golemi", "Kovar", "", 14, "Ocel", "Kill", ["Golem"], 8, PLACE["GORGE"], 1.0, 1500, "Greatsword", 3,
     "Srdce z kamene", "Zabij kamenné golemy v soutěsce",
     "V soutěsce za hradem chodí kamení. Doslova. Golemové mají v hrudi rozžhavené jádro a já z něj chci ukovat svoje mistrovské dílo. Přežiješ-li, bude tvoje.",
     "Soutěska je na západě za hradním kopcem. Golemové jsou pomalí, ale jednu ránu od nich nechceš.",
     "Třicet let jsem čekal na takový žár. Vezmi si ho. Lepší meč už za života neukovám."),

    ("Nemoc", "Mnich", "", 5, "Pagoda", "Stone", ["Divoký kámen Yamur"], 1, STONE["Divoký kámen Yamur"], 0.9, 250, "", 0,
     "Nemoc země", "Rozbij Divoký kámen Yamur",
     "Kameny nejsou z nebe. Nebe je jen vrátilo. Kdysi je tam vyhnal Kirin, strážce tisíce bran. Rozbij Divoký kámen a přines mi jeho prach, chci vědět, co je uvnitř.",
     "Divoký kámen najdeš na severovýchodě, za lesem vlků.",
     "Podívej se do toho prachu. Vidíš ty tváře? V kamenech jsou uvěznění mrtví. Tohle je horší, než jsem myslel."),
    ("Mrtvi", "Mnich", "Duch", 11, "Nemoc", "Visit", [], 1, FOLK["Duch"], 0.6, 300, "", 0,
     "Volání mrtvých", "Najdi Údolí padlých na východě",
     "Na východě leží Údolí padlých, kde před sto lety padla celá armáda. Vojáci tam znovu vstávají. Jeden z nich si ale zachoval rozum. Najdi ho a vyslechni.",
     "Cesta do Údolí padlých odbočuje za hradem na východ. Poznáš ho podle mečů v zemi.",
     "Ty mě vidíš? Sto let kolem mě všichni jen procházeli. Jmenuji se Kenšin a tohle byli moji muži."),
    ("Brany", "Mnich", "Poustevnik", 14, "Mrtvi", "Visit", [], 1, FOLK["Poustevnik"], 0.6, 400, "", 0,
     "Tisíc bran", "Projdi tisícem bran k zapomenutému chrámu",
     "Odpověď je v zapomenutém chrámu na severu. Vede k němu cesta pod tisícem rudých bran. Dávej pozor, obchází skřetí tábor jen těsně.",
     "Cesta k chrámu začíná východně od skřetího tábora. Jdi pod branami až nahoru.",
     "Málokdo dojde až sem. A ještě méně jich jde po svých i zpátky. Posaď se, poutníku."),

    ("Jezero", "Rybar", "", 4, "", "Kill", ["Wolf", "AlphaWolf", "Boar"], 10, PLACE["HAMLET"], 0.8, 140, "", 0,
     "Klid u jezera", "Zabij vlky a buvoly kolem jezera",
     "Pst! Ryby se bojí hluku. A hluk dělá všechna ta zvěř, co se sem chodí napít a pak se servat. Udělej tu klid a podělím se s tebou o úlovek.",
     "Slyšíš to dupání? Ne? Tak ho ještě není konec.",
     "Ticho. Konečně. Hele, bere! Tady máš svůj díl."),
    ("Bubnovani", "Rybar", "Bubenik", 6, "Jezero", "Talk", [], 0, None, 0.4, 80, "", 0,
     "Bubnování v mlze", "Najdi bubeníka v bažině na jihozápadě",
     "V noci se přes celé údolí nese bubnování. Bum. Bum. Odněkud z bažiny na jihozápadě. Ryby z toho mají bolení hlavy a já taky. Zjisti, kdo to je.",
     "Bažina je na druhé straně vesnice, na jihozápadě. Jdi za zvukem.",
     "Goro nechtěl nikoho budit! Goro bubnuje, aby se ještěři báli. Když Goro přestane, přijdou k lidem."),

    ("Vuz", "Kupec", "", 6, "", "Visit", [], 1, FOLK["Vuz"], 0.5, 220, "", 0,
     "Ztracený vůz", "Najdi bažinu, kde zmizel kupcův vůz",
     "Hedvábí, čaj, dvě bedny saké! Všechno pryč, a poslíček přiběhl bez bot a mluvil o drakovi z bažiny. Zajdi tam a podívej se, co z mého vozu zbylo.",
     "Bažina, jihozápad. A kdybys našel saké, tak ho nepij.",
     "Ještěři velcí jako kůň? A roztrhali i hedvábí? To bylo celé moje jmění! Tohle si vyžádá odvetu."),
    ("Kuze", "Kupec", "", 7, "Vuz", "Kill", ["Raptor"], 10, PLACE["SWAMP"], 0.9, 450, "IronBoots", 2,
     "Ještěří kůže", "Zabij bažinné ještěry",
     "Když mi sežrali zboží, stanou se zbožím oni. Ještěří kůže se prodává na váhu zlata. Deset kusů, a nejlepší boty z ní budou tvoje.",
     "Deset kůží, a pokud možno bez děr.",
     "Tomu říkám obchod! Tady jsou boty podšité ještěří kůží. Trochu páchnou, to vyvětrá."),

    ("Rytmus", "Bubenik", "", 7, "Bubnovani", "Kill", ["Raptor"], 12, PLACE["SWAMP"], 1.0, 350, "", 0,
     "Rytmus bažiny", "Zabij bažinné ještěry",
     "Goro má velké bubny, ale malé nohy. Ještěři jsou rychlí. Ty máš meč. Goro bude bubnovat, ty budeš tančit s ještěry. Dobrý plán!",
     "Bum bum! Goro bubnuje, ty bojuj!",
     "Krásný tanec! Goro se tak nebavil od posledního slunovratu."),
    ("BazinnyKamen", "Bubenik", "", 9, "Rytmus", "Stone", ["Bažinný kámen Yamur"], 1, STONE["Bažinný kámen Yamur"], 1.0, 600, "IronShield", 2,
     "Kámen, který bubnuje zpátky", "Rozbij Bažinný kámen Yamur",
     "V bažině je kámen a ten bubnuje zpátky. Bum, a kámen taky bum. Goro se bojí. Goro se nebojí ničeho, jen tohohle.",
     "Slyšíš ho? Bum. To nebyl Goro.",
     "Ticho. Teď bubnuje jenom Goro. Vezmi si štít, Goro ho nosil jako talíř."),

    ("Skreti", "General", "", 8, "", "Kill", ORCS, 10, None, 0.9, 400, "", 0,
     "Skřeti před branami", "Zabij skřety",
     "Jsem Katsuro, velitel téhle pevnosti, a tohle je všechno, co z posádky zbylo. Skřeti se šikují na severu. Než přijde léto, budou tady. Pomoz mi je zdržet.",
     "Skřetí hlídky chodí mezi hradem a jejich táborem.",
     "Deset mužů by to nezvládlo líp. Kéž bych jich deset měl."),
    ("Rady", "General", "", 10, "Skreti", "Kill", ["OrcFighter"], 12, PLACE["CAMP"], 1.0, 700, "IronHelmet", 2,
     "Zlomit jejich řady", "Zabij skřetí bojovníky",
     "Skřeti jsou jen předvoj. Jádro jejich armády jsou bojovníci s dvojitými sekerami. Udeř přímo na tábor, dokud spí.",
     "Tábor je přímo na severu. Vchod má jediný, z jihu.",
     "Viděl jsem z věže kouř. Dnes ses zapsal do kroniky tohoto hradu."),
    ("Nacelnik", "General", "", 12, "Rady", "Kill", ["OrcChief"], 1, PLACE["CAMP"], 1.4, 1500, "Lion", 2,
     "Hlava hada", "Zabij skřetího náčelníka",
     "Zbývá jejich náčelník. Je dvakrát větší než ostatní a pamatuje si každou prohranou bitvu, protože žádnou neprohrál. Změň to.",
     "Náčelník sedí uprostřed tábora u ohně. Vezmi si lektvary, hodně lektvarů.",
     "Je po všem? Opravdu? Pak přijmi tuhle zbroj. Patřila veliteli hradu a ten ses právě stal ty."),
    ("DenniHlidka", "General", "", 9, "Skreti", "Kill", ORCS, 15, None, 0.6, 400, "", 0,
     "Hlídka na severu", "Zabij skřety",
     "Muže nemám, ale zlato ano. Za každou denní hlídku na severu ti zaplatím.",
     "Patnáct skřetů, veliteli.",
     "Sever je dnes klidný. Zítra nebude."),

    ("Nepokojni", "Duch", "", 12, "Mrtvi", "Kill", ["Samurai"], 12, PLACE["GRAVES"], 1.0, 900, "", 0,
     "Nepokojní vojáci", "Osvoboď padlé samuraje",
     "Kámen jim nedá spát. Bojují dál válku, která dávno skončila. Osvoboď je, prosím. Není to vražda, je to milosrdenství.",
     "Každý z nich měl jméno. Pamatuji si je všechna.",
     "Slyším, jak odcházejí. Děkují ti, i když to neuslyšíš."),
    ("Kamen", "Duch", "", 14, "Nepokojni", "Stone", ["Kámen padlých Yamur"], 1, STONE["Kámen padlých Yamur"], 1.0, 1200, "DragonBoots", 2,
     "Co je drží při zemi", "Rozbij Kámen padlých Yamur",
     "Uprostřed údolí stojí kámen, který je volá zpátky. Dokud stojí, budou se vracet. Rozbij ho mým jménem.",
     "Kámen padlých stojí mezi hroby. Budou ho bránit, neodpustí ti to, dokud nebudou volní.",
     "Ten tlak, který jsem cítil sto let, je pryč. Zbývá už jen on. Můj pán."),
    ("Sogun", "Duch", "", 15, "Kamen", "Kill", ["Shogun"], 1, PLACE["GRAVES"], 1.5, 2500, "DragonHelmet", 3,
     "Rohatý šógun", "Poraz Rohatého šóguna",
     "Náš pán nás zavedl do té bitvy a kameni se upsal jako první. Teď má rohy a žádné srdce. Já proti němu meč pozvednout nemohu. Přísahal jsem. Ty ne.",
     "Šógun čeká na konci údolí. Nebude čekat věčně.",
     "Sto let. A stačil jeden živý člověk. Vezmi si jeho helmu, už nikomu nebude vládnout."),

    ("Zrada", "Vyhnanec", "", 16, "Nacelnik", "Kill", ["Demon"], 12, PLACE["LAVA"], 1.0, 2000, "", 0,
     "Skřet, který odešel", "Zabij lávové démony",
     "Nesahej po meči. Kdybych chtěl bojovat, spíš by ses už neprobudil. Jsem Urgak. Můj kmen uzavřel smlouvu s ohněm a já řekl ne. Démoni ze Spálené země pálí i nás. Pomoz mi.",
     "Spálená země je hned za mnou. Drž se dál od lávy.",
     "Bojuješ jako skřet. To je poklona."),
    ("PanOhne", "Vyhnanec", "", 20, "Zrada", "Kill", ["FireLord"], 1, PLACE["LAVA"], 1.6, 5000, "Dragon", 3,
     "Pán ohně", "Poraz Pána ohně",
     "Tenhle býval můj bratr. Vypil lávu z kamene a ona vypila jeho. Dokud žije, bude oheň růst, až spolkne i tvoji vesnici. Dej mu klid.",
     "Můj bratr stojí tam, kde je žár největší.",
     "Je to pryč. Nebude mi scházet, co se z něj stalo. Ten, kým byl, ano. Vezmi si jeho zbroj, dračí šupiny neshoří."),

    ("Zkouska", "Poustevnik", "", 18, "Brany", "Kill", ["Kirin"], 1, PLACE["TEMPLE"], 1.6, 4000, "DragonShield", 3,
     "Zkouška Kirina", "Obstoj v souboji s Kirinem",
     "Kirin kdysi vyhnal kameny do nebe a umí to znovu. Pomůže ale jen tomu, kdo před ním obstojí. Nevyhraješ, když budeš jen silnější. Musíš být i trpělivější.",
     "Kirin čeká před chrámem. Sleduj, kdy napřahuje, a uhni.",
     "Sklonil hlavu. To za můj život neudělal před nikým. Kameny budou padat dál, ale teď má kraj svého strážce. Tebe."),
]

keys = ("Name", "Giver", "Receiver", "Level", "After", "Kind", "Targets", "Count")
rows, ids, people = [], [q[0] for q in Q], {"Starosta", "Lovec", "Kovar", "Mnich", "Rybar", "Kupec", "Bubenik", "General", "Duch", "Vyhnanec", "Poustevnik"}
for q in Q:
    row = dict(zip(keys, q))
    place, share, yang, item, bonuses, title, task, offer, waiting, thanks = q[8:]
    assert row["Giver"] in people and (not row["Receiver"] or row["Receiver"] in people) and (not row["After"] or row["After"] in ids), q[0]
    assert all(t in STONE for t in row["Targets"]) or row["Kind"] != "Stone", q[0]
    assert (row["Kind"] == "Talk") == (row["Count"] == 0) and (row["Kind"] != "Visit" or place), q[0]
    # odmena je podil zkusenosti potrebnych na dalsi level, viz GetXPToNextLevel
    row.update(XP=round(share * 100 * 1.25 ** (row["Level"] - 1)), Yang=yang, Item=item, ItemBonuses=bonuses, Title=title, Task=task, Offer=offer, Waiting=waiting, Thanks=thanks, bDaily=q[0].startswith("Denni"))
    row["Place"] = dict(zip("XY", (c * 100 for c in place))) if place else {"X": 0, "Y": 0}
    rows.append(row)
assert len(set(ids)) == len(ids)
f = unreal.DataTableFactory()
f.set_editor_property("struct", unreal.QuestRow.static_struct())
table, _ = fresh("DT_Quests", "/Game/Metin/Quests", unreal.DataTable, f)
out("ukoly", len(rows), "chyby", unreal.DataTableFunctionLibrary.fill_data_table_from_json_string(table, json.dumps(rows)))
EAL.save_loaded_asset(table, False)
goods = {str(n) for t in ("/Game/Metin/Armor/DT_Armor", "/Game/Metin/Weapons/DT_Weapons") if EAL.does_asset_exist(t) for n in unreal.DataTableFunctionLibrary.get_data_table_row_names(unreal.load_asset(t))}
out("nezname odmeny", sorted({r["Item"] for r in rows if r["Item"]} - goods))
bp("/Game/Variant_Combat/Blueprints/BP_CombatGameMode", quest_table=table)
out("HOTOVO ukoly")

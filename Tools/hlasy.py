"""Japonske zneni dialogu. Namluvi je namluv.py podle popisu VOICES, zkontroluje a sestriha je strihej_hlasy.py, do hry je da make_voices.py.
LINES[ukol] = (nabidka, cekani, podekovani); podekovani rika ten, komu se ukol odevzdava. Titulky jsou texty z make_quests.py."""

VOICES = dict(
    Starosta="An elderly Japanese village chief, about 75 years old, in a samurai period drama. Warm, slightly hoarse old male voice, unhurried, kind but worried, with natural breaths and small pauses. Realistic film acting.",
    Lovec="A Japanese hunter in his thirties in a samurai period drama. Low, dry, quiet male voice, speaks sparingly and close to the listener as if not to scare animals, tired but trustworthy. Realistic film acting.",
    Kovar="A burly Japanese blacksmith in his fifties in a samurai period drama. Very low, thick, gravelly chest voice of a heavy middle-aged man, hearty and proud, relaxed, normal speaking volume, never shouting, never high. Realistic film acting.",
    Mnich="A Japanese Buddhist monk in his fifties in a samurai period drama. Deep, warm, calm male voice, slow and thoughtful, with gentle natural breathing, like a wise teacher speaking in a temple garden. Realistic film acting.",
    Rybar="A cheerful skinny Japanese fisherman around sixty in a samurai period drama. Slightly nasal, thin, lively male voice, half whispering so the fish do not hear, comical and impatient. Realistic film acting.",
    Kupec="A sly Japanese merchant, a grown man in his forties in a samurai period drama. Smooth medium-low male voice, oily and flattering, confidential, talks quickly and close to the customer, amused, never high, never shouting. Realistic film acting.",
    Bubenik="A huge, heavy, simple-minded but kind Japanese man in his forties, a gentle giant. Very low bass voice from a big chest, slow and content, normal speaking volume, never high, never shouting. Realistic film acting.",
    General="A Japanese castle commander in his forties in a samurai period drama. Strong, stern, resonant baritone male voice, disciplined and clipped, with hidden sorrow and fatigue. Realistic film acting.",
    Duch="The ghost of a noble young Japanese samurai in a period drama. Soft, breathy, melancholic light male voice, distant and sorrowful, speaking slowly with dignity. Realistic film acting.",
    Vyhnanec="An outcast orc warrior in a Japanese fantasy film. Extremely low, raspy bass voice, quiet growl deep in the throat, slow and tired, menacing yet honorable, never high, never shouting. Realistic film acting.",
    Poustevnik="A very old Japanese mountain hermit, about 90 years old, in a samurai period drama. Thin, trembling, high aged male voice, playful and wise, with chuckles and long pauses. Realistic film acting.",
)

GREETINGS = dict(
    Starosta="灯籠の火が消えぬかぎり、この村は生きておる。そばにいてくれて、ありがとうな。",
    Lovec="静かに。森が、聞いている。",
    Kovar="おう、炉はいつでも熱いぞ。何を鍛える？",
    Mnich="風は、誰も読まぬ場所でも、頁をめくる。",
    Rybar="しーっ。今、食いついてるんだ。",
    Kupec="お客さんだけの特別なお値段ですよ。高いですけど、特別です。",
    Bubenik="ドンドン！　ゴロー、今日はいいリズム！",
    General="城は、立っている。今のところはな。",
    Duch="風が胸を吹き抜けていく。それでも、何も感じぬのだ。",
    Vyhnanec="群れを捨てたオーク。恐れを知らぬ人間。妙な二人だ。",
    Poustevnik="急ぐ者は、門をくぐるだけ。急がぬ者は、おのれ自身をもくぐるのじゃ。",
)

# podle teto vety se hlas naklonuje; citoslovce v pozdravu by obra rozkricelo
SAMPLES = {**GREETINGS, "Bubenik": "ゴローは、太鼓が好きだ。太鼓をたたくと、みんなが笑う。だから、今日もたたく。"}

LINES = dict(
    Vlci=("ヤムラスへよう来た、旅の者。空から石が落ちたあの夜から、狼どもが家のそばまで来るようになってな。子供は外へ出られず、米も田に残ったままじゃ。どうか、北の道から追い払ってくれぬか。",
          "狼どもは、赤い門のすぐ向こうをうろついておる。道を外れるな。背中に気をつけるのじゃぞ。",
          "今夜は久しぶりに、村が静かに眠れる。確かな腕じゃ。その腕、これから必要になるぞ。"),
    Kenta=("狼は昔からおった。じゃが、あれほど荒れたことはない。森のことなら、狩人のケンタが一番よう知っておる。塔の下の池におるから、何を見たのか聞いてきておくれ。",
           "ケンタなら池のほとりじゃ。すぐそこじゃよ。",
           "ヒロシの使いか。わかった。森で見たものは、俺自身、まだ信じられん。"),
    VlciKamen=("ケンタの言うとおりじゃ。東の森の石は、心の臓のように脈打ち、まわりの獣を狂わせておる。あれを砕いてくれ。ひびが入れば、獣どもが守りに来る。力を残しておくのじゃぞ。",
               "狼の石は、塔の東の森にある。地図に印をつけておいたぞ。",
               "ここまで音が響いてきたぞ！　石はいずれまた現れる。じゃが、奴らも血を流すとわかった。これを持っていけ。息子の形見じゃ。"),
    Pagoda=("一つは砕いた。じゃが、この地にはまだ何十とある。僧のドウゲンが古い巻物を読んでおる。村の西、竹林の鐘つき堂を訪ねてみよ。",
            "広場から石畳の小道を、社の脇を抜けて西へ、西へ。竹がざわめいたら、そこじゃ。",
            "待っておったぞ。巻物にはこうある。空が石の涙を流すとき、一人の武者が現れる、とな。"),
    Smecka=("ただの狼は逃げる。だが、頭は逃げない。大きくて、黒くて、目があの石のように光る。頭がいなくなれば、群れは散る。",
            "頭はすぐわかる。道を譲らない奴だ。",
            "よくやった。この傷か？　これも、あいつらの一匹にやられた。"),
    Buvoli=("水牛が、商人の荷車を二台ひっくり返した。前は鋤を引いていたのに、今は動くものなら何でも襲う。かわいそうだが、誰かがやらなきゃならん。",
            "水牛は、村から離れた草地にいる。",
            "安らかに眠れ。あの皮なら、いい防具になる。一つ持っていけ。"),
    Tygri=("白い虎は、昔から山の守り神だった。それが谷へ下りてきた。黒い豹を連れてな。気づいた時には、もう遅い。",
           "虎と豹は、城とオークの砦の間で狩りをしている。",
           "本当に、毎回生きて帰ってくるんだな。だんだん慣れてきたよ。"),
    DenniLov=("森には静けさが要る。俺には皮が要る。毎日、二十頭ぶん払う。どの獣でもかまわない。",
              "二十だ。ごまかしはなしだぞ。",
              "ちょうど二十。明日もここにいる。"),
    Ocel=("このかけらが見えるか？　ヤムルの石だ。ゆっくり溶けて、叩けば歌うんだ！　石を二つ砕いて、かけらを持ってこい。誰も持ってねえような刀を打ってやる。",
          "石を二つだ。どれでもかまわねえ。かけらが新しけりゃな。",
          "聞け、この響きを！　ほら、お前のもんだ。覚えとけ、いい刀だって、まだまだ強くできるんだぞ。"),
    DenniUlomky=("この炉はな、俺が飯を食うより早くかけらを食っちまう。毎日、石三つぶん引き取るぞ。払いは弾む。",
                 "一日に三つだ。それ以上は持ちきれねえ。",
                 "見事だ！　明日もまた来い。火を絶やすわけにはいかねえ。"),
    Golemi=("城の裏の谷じゃ、岩が歩いてる。いや、本当だ。ゴーレムの胸には真っ赤に焼けた核がある。それで俺の生涯最高の一振りを打つ。生きて戻ったら、お前のもんだ。",
            "谷は西、城の丘の向こうだ。ゴーレムはのろいが、一発でももらうんじゃねえぞ。",
            "三十年、この熱を待ってたんだ。持っていけ。これ以上の刀は、もう一生打てねえ。"),
    Nemoc=("石は、天のものではない。天は、返しただけのこと。かつて千の門の守り手、キリンが、あれを空へ追いやった。荒ぶる石を砕き、その粉を持ってきてくれ。中に何があるのか、知りたいのだ。",
           "荒ぶる石は北東、狼の森を越えたところにある。",
           "この粉をよく見なさい。顔が見えるか？　石の中に、死者が囚われておる。思っていたより、はるかに悪い。"),
    Mrtvi=("東に、つわものの谷がある。百年前、一つの軍がそこで滅びた。兵たちは、再び立ち上がっておる。だが一人だけ、正気を保つ者がいる。探し出して、話を聞くのだ。",
           "谷への道は、城の先で東へ分かれておる。大地に刺さった剣が目印だ。",
           "私が、見えるのか？　百年の間、誰もが私を通り抜けていった。名はケンシン。ここにいるのは、皆、私の部下だ。"),
    Brany=("答えは北の、忘れられた社にある。千の赤い門をくぐる道が、そこへ続いておる。気をつけなさい。オークの砦のすぐ脇を通るからな。",
           "社への道は、オークの砦の東から始まる。門の下を、上まで登りなさい。",
           "ここまで来る者は、めったにおらん。自分の足で帰る者は、もっと少ない。まあ、座りなされ、旅の人。"),
    Jezero=("しーっ！　魚は音が嫌いなんだ。なのに獣どもが水を飲みに来ちゃあ、けんかばっかりしやがる。静かにさせてくれたら、獲物を分けてやるよ。",
            "あの足音、聞こえるか？　聞こえない？　いやいや、まだ終わっちゃいないよ。",
            "静かだ。やっと静かになった。おっ、来た来た！　ほら、あんたの取り分だ。"),
    Bubnovani=("夜になると、谷じゅうに太鼓が響くんだ。ドン、ドンってな。南西の沼のほうからだ。魚は頭が痛いって言うし、おいらも痛い。誰の仕業か、見てきてくれよ。",
               "沼は村の反対側、南西だ。音のするほうへ行きな。",
               "ゴロー、誰も起こしたくなかった！　ゴローが叩くと、トカゲ、怖がる。ゴローがやめたら、トカゲ、人間のところに行く。"),
    Vuz=("絹に、お茶に、お酒が二箱！　全部消えたんです！　使いの者は裸足で戻ってきて、沼の竜がどうのと言うばかり。わたしの荷車がどうなったか、見てきてくださいよ。",
         "沼ですよ、南西の。それと、もしお酒を見つけても、飲まないでくださいね。",
         "馬みたいに大きなトカゲ？　絹まで引き裂いた？　あれは、わたしの全財産ですよ！　これは、仕返しをしなくては。"),
    Kuze=("商品を食べたのなら、あいつらに商品になってもらいましょう。トカゲの皮は、金と同じ重さで売れるんです。十枚お願いしますよ。一番いい靴は、あなたのものです。",
          "皮を十枚。できれば、穴のないのをね。",
          "これぞ商売！　はい、トカゲ皮の靴です。少し臭いますが、なあに、そのうち消えますよ。"),
    Rytmus=("ゴロー、太鼓は大きい。でも、足は小さい。トカゲ、速い。お前、剣ある。ゴローが叩く、お前がトカゲと踊る。いい考え！",
            "ドンドン！　ゴローが叩く、お前は戦え！",
            "きれいな踊り！　ゴロー、こんなに楽しいの、夏のお祭りのとき以来！"),
    BazinnyKamen=("沼に石がある。その石、太鼓を叩き返す。ドン。そしたら石も、ドン。ゴロー、怖い。ゴロー、何も怖くない。でも、あれだけは怖い。",
                  "聞こえた？　ドン。今の、ゴローじゃない。",
                  "静か。もう、叩くのはゴローだけ。この盾、あげる。ゴロー、お皿にしてた。"),
    Skreti=("この砦の守将、カツロウだ。残った兵は、これで全部だ。オークどもが北に集まっている。夏が来る前に、ここへ攻めてくるだろう。食い止めるのに力を貸してくれ。",
            "オークの見張りは、この城と奴らの砦の間を回っている。",
            "十人の兵でも、これほどの働きはできまい。その十人すら、いないのだがな。"),
    Rady=("あれはただの先陣だ。敵の主力は、二本の斧を持つ戦士たち。奴らが眠っているうちに、砦をまっすぐ叩け。",
          "砦は真北だ。入口は一つ、南にしかない。",
          "櫓から煙が見えた。今日、お前の名は、この城の歴史に刻まれた。"),
    Nacelnik=("残るは首領だ。ほかの者の倍は大きい。負けた戦はすべて覚えているそうだ。つまり、一度も負けたことがない。それを変えてこい。",
              "首領は砦の真ん中、火のそばに座っている。薬を持っていけ。ありったけの薬をな。",
              "終わったのか？　本当に？　ならば、この鎧を受け取れ。城の守将のものだ。そして今、それはお前だ。"),
    DenniHlidka=("兵はいないが、金ならある。北の見回りをしてくれれば、毎日払おう。",
                 "オークを十五体だ。頼むぞ、隊長。",
                 "今日の北は静かだ。明日は、そうはいくまい。"),
    Nepokojni=("石が、彼らを眠らせぬ。とうに終わった戦を、今も戦い続けているのだ。どうか、解き放ってやってくれ。殺すのではない。慈悲なのだ。",
               "一人一人に、名があった。すべて、覚えている。",
               "去っていくのが聞こえる。皆、そなたに礼を言っている。そなたには、聞こえずとも。"),
    Kamen=("谷の中ほどに、彼らを呼び戻す石が立っている。あれがあるかぎり、何度でも戻ってくる。私の名において、砕いてくれ。",
           "つわものの石は、墓の間にある。彼らは石を守るだろう。自由になるまで、そなたを許しはしない。",
           "百年感じてきた重みが、消えた。残るは、ただ一人。我が、主君だ。"),
    Sogun=("我らをあの戦に導いた主君は、真っ先に石に身を捧げた。今や角が生え、心は失われた。私は、あの方に刃を向けられぬ。誓いを立てたのだ。だが、そなたは違う。",
           "将軍は、谷の果てで待っている。いつまでも、待ってはくれぬぞ。",
           "百年。生きた人間が、たった一人いれば足りたのだな。あの方の兜を持っていけ。もう誰も、支配することはない。"),
    Zrada=("剣に手をかけるな。戦う気なら、お前はとっくに目を覚ましていない。俺はウルガク。俺の群れは火と契りを結んだ。俺は、断った。焼け野の悪鬼は、俺たちをも焼く。力を貸せ。",
           "焼け野は、俺のすぐ後ろだ。溶岩に近づくな。",
           "オークのように戦うな。褒めているんだ。"),
    PanOhne=("あれは、かつて俺の弟だった。石から溶岩を飲み、溶岩が弟を飲んだ。生きているかぎり火は広がり、お前の村も飲み込む。あいつを、楽にしてやってくれ。",
             "弟は、一番熱い場所に立っている。",
             "終わったか。あれが成り果てた姿は、惜しくない。だが、昔のあいつは、惜しい。鎧を持っていけ。竜の鱗は、燃えない。"),
    Zkouska=("キリンはかつて、石を空へ追いやった。もう一度、できるはずじゃ。じゃが、力を貸すのは、おのれの前に立ち続けた者だけ。強いだけでは勝てぬぞ。辛抱強くもなくてはな。",
             "キリンは社の前で待っておる。振りかぶるところをよう見て、よけるのじゃ。",
             "頭を下げおった。わしの生涯で、誰にもせなんだことじゃ。石はこれからも降る。じゃが、この地には守り手ができた。おぬしじゃよ。"),
)


def speakers():
    """Kdo co rika: {postava: [(nazev zvuku, text), ...]}. Kdo ukol dava a prebira, se cte z make_quests.py."""
    import os
    import re
    source = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "make_quests.py"), encoding="utf8").read()
    result = {who: [(f"{who}_Pozdrav", text)] for who, text in GREETINGS.items()}
    for quest, giver, receiver in re.findall(r'^    \("(\w+)", "(\w+)", "(\w*)",', source, re.M):
        offer, waiting, thanks = LINES[quest]
        result[giver] += [(f"{quest}_Nabidka", offer), (f"{quest}_Cekani", waiting)]
        result[receiver or giver].append((f"{quest}_Dik", thanks))
    return result

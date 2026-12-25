<div align="center">

![Yamurath](Snimky/uvod.jpg)

**[English](#the-night-the-stones-fell)** · **[Čeština](#noc-kdy-spadly-kameny)**

**[⬇ Download the game / Stáhnout hru](https://github.com/Nortacz/Yamurath/releases/tag/v0.1)** · Windows · 3.8 GB

*Single-player action RPG · Akční RPG pro jednoho hráče · Unreal Engine 5.9 · prototype 0.1*

**by Jakub Linart**

<!-- upoutavka -->
[![Watch the trailer / Pustit upoutávku](Snimky/trailer.gif)](https://github.com/Nortacz/Yamurath/releases/download/v0.1/Yamurath_trailer_EN.mp4)

**▶ Full trailer in 1440p / Celá upoutávka ve 1440p:** [English subtitles](https://github.com/Nortacz/Yamurath/releases/download/v0.1/Yamurath_trailer_EN.mp4) · [české titulky](https://github.com/Nortacz/Yamurath/releases/download/v0.1/Yamurath_upoutavka_CZ.mp4) · MP4, 229 MB
<!-- /upoutavka -->

</div>

---

# The Night the Stones Fell

Black stones crashed out of the night sky and split the land open. They still glow. They still pulse. And whatever lives near them loses its mind.

You are the warrior the old scrolls spoke of. A frightened village needs you first, then a general with hardly any soldiers left, a samurai who has been dead for a hundred years, and a hermit who knows what waits at the end of a thousand red gates.

Take the sword. Break the stones.

![The castle above the valley](Snimky/hrad.jpg)

## What awaits you

**A land worth getting lost in.** Cherry trees shed petals over wet stone paths. Lanterns sway above a village street, mist lies over a swamp, a waterfall thunders into a lake, and a bamboo forest hides a bell and the monk who guards it. Further out, the ground itself is on fire.

| | |
|:---:|:---:|
| ![Bamboo forest](Snimky/bambus.jpg) | ![Waterfall](Snimky/vodopad.jpg) |
| *Bamboo Forest* | *The waterfall above the hamlet* |
| ![A thousand gates](Snimky/brany.jpg) | ![Village](Snimky/vesnice.jpg) |
| *A Thousand Gates* | *The village at dawn* |
| ![Lake](Snimky/jezero.jpg) | ![Swamp](Snimky/bazina.jpg) |
| *The fisherman's pier* | *Something moves in the swamp* |

**Combat that keeps moving.** Hold the attack and carve through a whole pack with a sword combo. Then light up the ground with four skills: Sword Aura, Spinning Slash, Lunge and Ground Slam.

![The Lord of Fire on his field of lava](Snimky/boj.jpg)

**The Yamur Stones.** Thirteen of them are scattered across the land. Strike one and its guardians come running, wave after wave, until the stone cracks and gives up its loot.

![A Yamur Stone](Snimky/kamen.jpg)

**Armor you will want to earn.** From the red Scale Armor you start in, through Obsidian, White Tiger and Lion, to the green-and-gold Dragon Armor. Take your best pieces to the blacksmith and push them all the way to +9, if you dare.

![Five armors](Snimky/zbroje.jpg)

**People with something to say.** Eleven characters, thirty quests and one story that ties them together. Dialogues are voiced in Japanese, with English or Czech subtitles.

![General Katsuro](Snimky/general.jpg)

### In numbers

| | |
|---|---|
| Quests | 30, from level 1 to 20 |
| Characters | 11, all voiced |
| Yamur Stones | 13 |
| Enemies | 15 kinds, from wolves and orcs to fallen samurai, golems and the Lord of Fire |
| Places | village, pagoda, castle, bamboo forest, orc camp, fishing hamlet, swamp, valley, gorge, scorched land, temple |
| Languages | English and Czech |

You also get a picture inventory, a quest journal, a map painted on parchment, four character slots, and keys you can remap one by one.

## How to play

1. Open **[Releases](https://github.com/Nortacz/Yamurath/releases/tag/v0.1)** and download **both** files, `Yamurath-0.1.zip.001` and `Yamurath-0.1.zip.002`, into the same folder.
2. Install the free [7-Zip](https://www.7-zip.org), right-click the file ending in `.001` and extract it. The second part is picked up automatically.
3. Run **`Game.exe`**.
4. The game starts in Czech. For English, choose **Nastavení → Jazyk → English**.

Windows may warn you that it does not recognise the app, because the prototype is not digitally signed. Choose *More info*, then *Run anyway*.

### Controls

| Key | Action |
|---|---|
| `W` `A` `S` `D` | move |
| `Shift` / `Space` | sprint / jump |
| left mouse button | attack, just hold it |
| right mouse button, wheel | turn and zoom the camera |
| `1` `2` `3` `4` | skills |
| `Q` / `R` | health / mana potion |
| `E` | talk, pick up loot |
| `I` / `J` / `M` | inventory / journal / map |
| `O` or `Esc` | settings |

Every key can be changed in the settings.

### What you need

- 64-bit Windows 10 or 11
- a graphics card with DirectX 11 (Shader Model 5) support
- about 8 GB of free space to unpack, 4 GB afterwards

Five quality levels let the game run on older cards and still make newer ones sweat. So far it has been measured on one machine only: a **Radeon RX 580 4 GB** averaged **80 FPS on High** and **49 FPS on Ultra** in the village at Full HD. *Extreme* is meant for much stronger cards.

## What is in this repository

| Folder | Contents |
|---|---|
| `Source` | the game's C++ code |
| `Config` | project and graphics settings |
| `Tools` | scripts that build the world, items, quests, textures, sounds and the trailer |
| `Snimky` | the pictures on this page |

**The 3D models and textures are not here.** Some come from Epic Games and Fab packs that may ship inside a finished game but may not be shared as loose files. The complete game is in Releases; the code alone will not build it.

## Credits

- **Game by Jakub Linart** – idea, design and project lead.
- Models from [fab.com](https://www.fab.com), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), modified for the game: *Japanese Shrine – Traditional Temple* (Aumiella), *Japanese Torii Gate* (FOXYSCA), *pagoda and cherry blossom game scene baked* (RobLi), *Japanese Village House* (tris), *Hyena_A1* and *Hyena_A2* (Animated3D).
- Other models and animations come from Epic Games content packs for Unreal Engine.
- The voices are computer-generated with Qwen3-TTS (Apache 2.0).
- The code was written with the help of Claude Code. Files in `Source` that carry an Epic Games header are based on an Unreal Engine template and fall under [its licence](https://www.unrealengine.com/eula).

Yamurath is a tribute to classic MMORPGs such as Metin2. It is not connected with that game or its publishers and uses none of its files.

---

# Noc, kdy spadly kameny

Z nočního nebe se zřítily černé kameny a rozervaly zem. Pořád žhnou. Pořád tepou. A co žije v jejich blízkosti, přichází o rozum.

Jsi válečník, o kterém mluvily staré svitky. Nejdřív tě potřebuje vyděšená vesnice. Pak generál, kterému zbyla hrstka vojáků, samuraj, který je sto let po smrti, a poustevník, který ví, co čeká na konci tisíce rudých bran.

Vezmi meč. Rozbij kameny.

## Co tě čeká

**Kraj, ve kterém stojí za to se ztratit.** Ze sakur padají květy na mokré kamenné cesty. Nad vesnickou ulicí se houpou lampiony, nad bažinou leží mlha, do jezera duní vodopád a bambusový les skrývá zvon i mnicha, který ho hlídá. A ještě dál hoří sama zem.

**Boj, který se nezastaví.** Podrž útok a prosekej se celou smečkou. Pak rozsviť zem jedním ze čtyř kouzel: Aura meče, Točivý sek, Výpad a Úder do země.

**Kameny Yamur.** Po kraji jich leží třináct. Udeř do jednoho a jeho strážci přiběhnou, vlna za vlnou, dokud kámen nepraskne a nevydá kořist.

**Zbroje, pro které stojí za to bojovat.** Od červené Šupinové, ve které začínáš, přes Obsidiánovou, Bílého tygra a Lví až po zelenozlatou Dračí. To nejlepší odnes ke kováři a vylepši až na +9, pokud si troufneš.

**Lidé, kteří mají co říct.** Jedenáct postav, třicet úkolů a jeden příběh, který je spojuje. Rozhovory jsou namluvené japonsky a mají české nebo anglické titulky.

### V číslech

| | |
|---|---|
| Úkoly | 30, od levelu 1 do 20 |
| Postavy | 11, všechny mluví |
| Kameny Yamur | 13 |
| Nepřátelé | 15 druhů, od vlků a skřetů po padlé samuraje, golemy a Pána ohně |
| Místa | vesnice, pagoda, hrad, bambusový les, skřetí tábor, rybářská osada, bažina, údolí, soutěska, spálená země, chrám |
| Jazyky | čeština a angličtina |

K tomu obrázkový inventář, deník úkolů, mapa malovaná na pergamenu, čtyři místa pro postavy a klávesy, které si můžeš všechny změnit.

## Jak si zahrát

1. Otevři **[Releases](https://github.com/Nortacz/Yamurath/releases/tag/v0.1)** a stáhni **oba** soubory, `Yamurath-0.1.zip.001` a `Yamurath-0.1.zip.002`, do jedné složky.
2. Nainstaluj [7-Zip](https://www.7-zip.org) (je zdarma), klikni pravým tlačítkem na soubor končící `.001` a rozbal ho. Druhý díl se připojí sám.
3. Spusť **`Game.exe`**.

Windows může napsat, že program nezná, protože prototyp není digitálně podepsaný. Zvol *Další informace* a *Přesto spustit*.

### Ovládání

| Klávesa | Co dělá |
|---|---|
| `W` `A` `S` `D` | chůze |
| `Shift` / mezerník | sprint / skok |
| levé tlačítko myši | útok, stačí držet |
| pravé tlačítko myši, kolečko | otáčení a přiblížení kamery |
| `1` `2` `3` `4` | kouzla |
| `Q` / `R` | červený / modrý lektvar |
| `E` | mluvit, sebrat věci |
| `I` / `J` / `M` | inventář / deník / mapa |
| `O` nebo `Esc` | nastavení |

Všechny klávesy jdou změnit v nastavení.

### Co potřebuješ

- 64bitový Windows 10 nebo 11
- grafickou kartu s podporou DirectX 11 (Shader Model 5)
- asi 8 GB volného místa na rozbalení, potom 4 GB

Hra má pět stupňů grafiky, aby běžela i na starších kartách a nové pořádně zaměstnala. Zatím je změřená jen na jednom počítači: **Radeon RX 580 4 GB** měl ve vesnici ve Full HD průměrně **80 FPS na Vysoké** a **49 FPS na Ultra**. Stupeň *Extrém* je pro mnohem silnější karty.

## Co je v tomto úložišti

| Složka | Obsah |
|---|---|
| `Source` | kód hry v C++ |
| `Config` | nastavení projektu a grafiky |
| `Tools` | skripty, které skládají svět, předměty, úkoly, textury, zvuky a upoutávku |
| `Snimky` | obrázky na téhle stránce |

**Modely a textury tu nejsou.** Část pochází z balíčků Epic Games a Fab, které smějí být v hotové hře, ale ne volně ke stažení. Celá hra je v Releases, ze samotného kódu ji nesestavíš.

## Autoři a práva

- **Autor hry: Jakub Linart** – nápad, návrh a vedení projektu.
- Modely z [fab.com](https://www.fab.com), licence [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), upravené pro hru: *Japanese Shrine – Traditional Temple* (Aumiella), *Japanese Torii Gate* (FOXYSCA), *pagoda and cherry blossom game scene baked* (RobLi), *Japanese Village House* (tris), *Hyena_A1* a *Hyena_A2* (Animated3D).
- Další modely a animace jsou z balíčků Epic Games pro Unreal Engine.
- Hlasy vytvořil počítač modelem Qwen3-TTS (licence Apache 2.0).
- Kód vznikal s pomocí Claude Code. Soubory v `Source` s hlavičkou Epic Games vycházejí ze šablony Unreal Engine a platí pro ně [její licence](https://www.unrealengine.com/eula).

Yamurath vzdává poctu klasickým MMORPG, jako je Metin2. S touto hrou ani s jejími vydavateli nijak nesouvisí a nepoužívá žádné její soubory.

---

<sub>Yamurath uses Unreal® Engine. Unreal® is a trademark or registered trademark of Epic Games, Inc. in the United States of America and elsewhere. Unreal® Engine, Copyright 1998 – 2026, Epic Games, Inc. All rights reserved.</sub>

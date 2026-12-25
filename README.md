# Yamurath 夜夢羅

![Úvodní obrazovka](Snimky/uvod.jpg)

Akční RPG pro jednoho hráče ze světa inspirovaného starým Japonskem. Hraješ za válečníka, plníš úkoly pro obyvatele, rozbíjíš Kameny Yamur, kolem kterých se rodí nestvůry, a sbíráš lepší meče a zbroje. Hratelnost vzdává poctu klasickým MMORPG, jako je Metin2. Hra s ním ani s jeho autory nijak nesouvisí a nepoužívá jeho soubory.

Prototyp ve verzi 0.1, vytvořený v **Unreal Engine 5.9** (C++ a datové tabulky).

*English: single-player action RPG prototype set in a Japanese-inspired world, made in Unreal Engine 5.9. Download it under Releases; English is available in the game under Nastavení → Jazyk.*

## Jak si zahrát

1. V části **Releases** stáhni všechny díly `Yamurath-0.1.zip.001`, `.002` atd. do jedné složky.
2. Nainstaluj [7-Zip](https://www.7-zip.org), klikni pravým tlačítkem na díl `.001` a dej rozbalit. Ostatní díly se připojí samy.
3. Spusť `Game.exe`.

Windows může napsat, že program nezná, protože není podepsaný. Pokračuješ přes *Další informace* a *Přesto spustit*.

Hra je pro Windows 10 a 11 (64 bitů), po rozbalení zabere asi 4 GB. Na Radeonu RX 580 4 GB běžela vesnice ve Full HD průměrně na 80 FPS ve stupni Vysoká a na 49 FPS ve stupni Ultra. Pro slabší karty jsou stupně Nízká a Střední.

## Co ve hře je

- otevřený svět: vesnice, hrad, pagoda, bambusový les, osada u jezera, bažina, soutěska a spálená země
- boj s kombem, čtyři kouzla, vlci, orkové, démoni a další nepřátelé
- kameny s vlnami nepřátel, úrovně, kořist a vylepšování u kováře
- obrázkový inventář, deník úkolů a mapa na pergamenu
- čtyři místa pro postavy
- japonsky mluvené rozhovory s titulky, hra v češtině a angličtině

| | |
|---|---|
| ![Hrad](Snimky/hrad.jpg) | ![Vesnice](Snimky/hra.jpg) |
| ![Zbroje](Snimky/zbroje.jpg) | ![Výběr postavy](Snimky/postavy.jpg) |

## Ovládání

| Klávesa | Co dělá |
|---|---|
| W A S D, Shift, mezerník | chůze, sprint, skok |
| levé tlačítko myši (stačí držet) | útok |
| pravé tlačítko myši, kolečko | kamera |
| 1 až 4 | kouzla |
| Q, R | lektvary |
| E | mluvit, sebrat věci |
| I, J, M | inventář, deník, mapa |
| O nebo Esc | nastavení |

Všechny klávesy jdou změnit v nastavení.

## Co je v tomto úložišti

`Source` je kód hry, `Config` nastavení projektu a `Tools` skripty, které kreslí textury a skládají svět, předměty a úkoly.

**Modely a textury (`Content`) tu nejsou.** Část pochází z balíčků Epic Games a Fab, které smějí být v hotové hře, ale ne volně ke stažení. Samotné soubory odsud proto k sestavení hry nestačí.

## Autoři modelů a práva

- Modely z [fab.com](https://www.fab.com), licence [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), upravené pro hru: Japanese Shrine – Traditional Temple (Aumiella), Japanese Torii Gate (FOXYSCA), pagoda and cherry blossom game scene baked (RobLi), Japanese Village House (tris), Hyena_A1 a Hyena_A2 (Animated3D).
- Další modely a animace jsou z balíčků Epic Games pro Unreal Engine.
- Hlasy postav vytvořil počítač modelem Qwen3-TTS (licence Apache 2.0).
- Soubory v `Source` s hlavičkou Epic Games vycházejí ze šablony Unreal Engine a platí pro ně [její licence](https://www.unrealengine.com/eula).
- Kód vznikal s pomocí Claude Code.

Yamurath uses Unreal® Engine. Unreal® is a trademark or registered trademark of Epic Games, Inc. in the United States of America and elsewhere. Unreal® Engine, Copyright 1998 – 2026, Epic Games, Inc. All rights reserved.

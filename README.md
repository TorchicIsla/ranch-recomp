# My Pokemon Ranch recompilation: starter kit

Recompiles My Pokemon Ranch (North America, WBME) from your own WAD.
No game data is included. Do not share the generated code or module: both contain the game.

Research on how the game works, and where each piece of work stands, is in `docs/RESEARCH_HANDOFF.md`, with full
detail in `docs/TECHNICAL_NOTES.md`.

## Tested versions
- Runtime: ExpansionPak/RecompCore at cf8ceb81b47d6172164cd0572f57aa7624719f33
- Recompiler: the DolRecomp submodule pinned by that runtime, 71ce7f97419b1bb1ba9a9596c41507f6629e0fb0
- bzip2 (if gitlab.com is unavailable): github.com/libarchive/bzip2 at 6a8690fc8d26c815e798c588f796eabe9d684cf0

## Steps (RUNTIME is your RecompCore checkout)
1. Apply the patch:
   `git -C RUNTIME apply /path/to/patches/runtime-ranch-android.patch`
2. Unpack the WAD and check every part against its hash:
   `python3 tools/unpack_wad.py ranch.wad RUNTIME/Source/Core/Core/IOS/IOSC.cpp work/wad`
3. Extract the real game. Content 10 is only a loader; content 1 is the compressed game:
   `python3 tools/extract_game_dol.py work/wad/00000001.app work/main.dol`
4. Recompile in 1,024-instruction pieces. The default 4,096 makes Clang extremely slow.
   The title list keeps DolRecomp in Wii mode:
   `DOLRECOMP_GAMETDB_TITLES=titles.txt DOLRECOMP_C_CHUNK_INSTRUCTIONS=1024 dolrecomp -j2 --runtime recompcore work/main.dol WBME01 generated/generated.c`
5. Rename `generated/generated_chunks` to `generated/chunks` and copy `work/main.dol` into `generated/`.
   Then optimize the generated code, which makes the game several times faster:
   `python3 tools/optimize/optimize_generated.py generated optimized`
6. Build `RUNTIME/module-template` with `-DGAME_ID=WBME01 -DGENERATED_DIR=<full path to optimized>`
   and `-DRECOMPCORE_MODULE_ENABLE_IPO=OFF`. For Android, use the NDK's CMake toolchain file with
   `-DANDROID_ABI=arm64-v8a -DANDROID_PLATFORM=android-24`.
   The result is `gWBME01_recomp.so`.

## Android app
GitHub Actions builds the app (`.github/workflows/android.yml`) without any game data.

1. Install `ranch-recomp.apk` from the workflow's artifact.
2. Open the app and choose your WAD, then `gWBME01_recomp.so`.
3. Press **Play**. From then on, the app opens the game by itself.

The app keeps its own copy of both files. Leaving the game returns to the home screen, where
**Game files** replaces either one, for example after rebuilding the module for a new WAD.
**Library** opens the full Dolphin interface.

The icon and home screen art are drawn by `art/make_art.py`:
`python3 art/make_art.py <preview folder> RUNTIME/Source/Android/app/src/main/res/drawable`

"Recompiled code active" appears on screen when the module is in use. If the module is missing or
was built from a different WAD, the app uses the normal emulated CPU. A starter Mii is created when
the virtual console has none.

### Controller

A connected gamepad, including a handheld's built-in one, is set up the first time Ranch starts.

| Gamepad | On the ranch | In menus and questions |
| --- | --- | --- |
| R1 | Opens and closes the menu | |
| D-pad | Swaps Pokémon, or moves through the menu once R1 has opened it | Jumps between the buttons |
| A | Selects, or locks the focus | Picks |
| B | Closes the menu R1 has opened | Goes back |
| X / Y | Take Picture / Look This Way (Wii Remote 1 / 2) | |
| Left stick | Moves the cursor | Moves the cursor |
| L2 (hold) / L3 | Slows the cursor down / centers it | The same |
| Right stick | Turns the camera, in Free Mode | |
| R2 (hold) + right stick | Zooms, in Free Mode | |
| L1 / Start | Wii Remote - / +, which zoom out / in in Free Mode | |
| Select | HOME | HOME |

The game unlocks Free Mode when the ranch reaches level 4. The camera works through a Nunchuk, which the preset attaches, and R1
is that Nunchuk's C button in the settings. A mapping set up by an older version is brought up to date, unless it was
changed by hand: those are never touched.

Touch keeps working, and the stick carries on from wherever you last touched.
The mapping can be changed under Settings, Advanced, in the Wii Remote settings.

The game is drawn at three times its original resolution unless you pick another one.

### Original game and Gen 5
The app can run an unmodified US dump and add the Gen 5 mod while the game runs. Add both WADs on the home screen, in any
order, and it works out which is which. **Gen 5 Pokémon: On/Off** then switches between them. The original stays unmodified,
and one recompiled game file covers both. Both versions share one save, and a copy goes to `RanchBackups` in the app's user
folder each time you switch. Keep Gen 5 on if Gen 5 Pokémon live in your ranch, because the original game doesn't know them.

Without a Gen 5 WAD, **Make Gen 5 files** builds the same files from your original ranch dump and your own decrypted dumps of:

- Pokémon Rumble Blast, for the models (`.cia`, `.3ds` or `.cxi`)
- Pokémon Rumble World, for the icons and newer forms (`.cia`, `.3ds` or `.cxi`)
- Black 2 or White 2, for the cries (`.nds`, optional). Without it, Gen 5 Pokémon are silent.

It also downloads about 19 MB of names and Pokédex text from [PokeAPI](https://github.com/PokeAPI/pokeapi) once. The dumps are
only read, and nothing built from them leaves the device. The code is in `src/main/python/ranchgen5` of the Android app.

### Gen 5 group events
Files from **Make Gen 5 files** add new casts to the ranch's own group events. A Gen 5 WAD does not have them, and files made
with an older version of the app have to be made again.

| Event | Pokémon needed on the ranch |
| --- | --- |
| Dance Party | 10 Ducklett, 10 Swanna |
| Royal Court | 10 Pawniard, 2 Bisharp |
| Unova Express | 10 Venipede, 5 Whirlipede, 2 Scolipede |
| Ice Cream Social | 6 Vanillite, 3 Vanillish, 1 Vanilluxe |
| Musical Harmony | Meloetta, Kricketune, Chatot |
| Circle Dance | 20 of any one species, now including Gen 5 |

The original events are still there. They start by themselves from time to time. After each one, the next can only start once you
have switched to another Pokémon with the D-pad, with Focus Lock off.

### Second screen
On a device with two screens, the second one shows a live map of the ranch: the real fences, every Pokémon where it is, and
where the camera looks. **Menu** opens the buttons that work the game's own menu, which is hidden on the main screen
meanwhile, and a tap on the board there goes back to the map. For pictures in one style, choose your own Pokémon Rumble World
under **Game files**, **Add Rumble World for the map**. Until then the map uses the ranch's own. The pictures and fonts are read from your
own running game. The panel only works with the US version.

### Walking
**Walk** on the second screen's map puts you on the ranch at eye height, as if you were standing there. Your Mii and its
shadow are hidden, the view bobs gently as you walk, and the fences keep you in. The second screen shows the Pokémon in front
of you, the controls, and two settings: **Head bob** and **Clock** (the game's clock in the corner). Walking starts where your
Mii stands, or near the middle of the ranch if that spot is outside the fence.

| Gamepad | While walking |
| --- | --- |
| Left stick | Walks |
| Right stick | Looks around |
| L2 or R2 (hold) | Runs |
| A | Takes a photo, with the game's own camera button, so it goes in the album |
| B | Stops walking |

**Stop** on the second screen does the same as B. While walking, the game gets none of the gamepad's input, and the menu is hidden.
The code is in `RanchWalk.cpp`. The shape of the ground is read from the player's own scenery when the game starts, and nothing is
saved. Walking needs the US version, like the panel.

### Settings

**Settings** on the home screen has the few that matter for the ranch: resolution, smooth edges, FPS, the bottom screen, Gen 5, the
ranch theme, skipping the home screen and Dual Core. All of Dolphin's own settings are behind **Advanced**.

### Ranch themes

**Settings**, **Ranch theme** dresses the ranch for a season or a holiday, and the map on the second screen follows it:

| Theme | The ranch |
| --- | --- |
| Holiday | Snow, lights, wreaths, pine trees, a decorated tree and a snowman |
| Winter | The same snow, icicles and pine trees without the holiday: a plain snowy pine, a soft snowman in a knitted hat and checked scarf, drifts by the barn |
| Spring | Fresh green grass, blossom along the roof, flower boxes, a cherry tree, a picnic, flowers, falling petals |
| Summer | Deep green grass, flags along the roof, a beach umbrella and deck chair, sunflowers, butterflies |
| Fall | Gold grass, orange and red hills, a leaf wreath, a maple tree, hay bales, pumpkins, falling leaves |
| New Year's | A snowy midnight that lasts all day, under dim moonlight with the stars out: fireworks, tinsel and stars on the roof, a glowing clock in the window, a lit ball drop, the coming year in lights over the gate, top hats and confetti, glittering snow |
| Valentine's Day | Pink hills and a rose roof, hearts along the roof, roses round the window, a heart tree, presents and heart balloons, a rose arch over the gate, floating hearts |

At night, lights keep their colours: the holiday's bulbs, tree lights and star, and New Year's clock, ball drop, sign, sparklers and fireworks. They're drawn by an object of their own whose material leaves out the game's lighting.

New Year's and Valentine's Day are picked by hand. **Auto** follows the device's date: spring from March to May, summer from June to August, fall from September to November, the
holiday in December, and winter in January and February. **Off** keeps the plain ranch all year. The choice takes effect
the next time the game starts.

The decorations are added to a copy of the player's own scenery each time the game starts, in `RanchHoliday.cpp`. The save and the
original game stay as they are. The setting keeps its old name and values (`RanchHoliday`: 0 off, 1 auto, 2 holiday), with 3 spring,
4 summer, 5 fall, 6 winter, 7 Valentine's Day and 8 New Year's added.

### Transfer Pokémon

**Transfer** on the home screen, or **DS** in the game's own menu, moves Pokémon between your ranch and a save from Diamond,
Pearl, Platinum, HeartGold, SoulSilver, Black, White, Black 2 or White 2. Close the game in your DS emulator first. Pokémon
are moved, not copied, so both saves are written or neither is, and copies of both old saves go to `RanchBackups` in the
app's user folder. Gen 5 Pokémon need the Gen 5 version of the ranch. Play the game once first: that makes the ranch save,
and keeps the pictures for this screen.

From inside the game, the ranch is saved first and a warning says that the game restarts when the transfer is complete. It's
closed meanwhile, because it would otherwise save the old ranch over the new one.

The screen is drawn with the game's own pictures and lettering, read from your copy while it runs. Until then it's plain.

The rules are in `ranch_core.js`, and `tests/transfer_test.js` checks them against a ranch save of your own.

`ci/debug.keystore` is a throwaway test key with the standard public password. Don't use it for a
real release.

## Linux
`STATICRECOMP_MODULE=/path/gWBME01_recomp.so dolphin-emu-nogui -u <user dir> -e ranch.wad -C Dolphin.Core.CPUCore=6`

Create the Mii first:
`python3 tools/make_starter_mii.py <user dir>/Wii/shared2/menu/FaceLib/RFL_DB.dat`

## Why the optimizer exists
DolRecomp's C lets the game enter at any instruction and returns to the runtime after every call.
On Ranch that made the code 75 times larger than the original and slower than emulation needs to be.
`tools/optimize` fixes that:

- Only instructions the game can reach keep an entry point. Anything else is stepped one
  instruction at a time until it reaches one.
- Game calls are real calls, and code runs until the runtime's next scheduled event.
- Hot memory and floating-point helpers are inlined. `test_fast.c` checks them against the
  originals bit for bit.
- The runtime skips the game's idle loop when no thread is ready.

In ranch scenes on a desktop, this took the game from 51-67% of full speed to 131-273%.
An optimized module needs an app built from the same version of this repo to run at full speed.

## Licence
The patch modifies GPL-2.0-or-later code, and DolRecomp is GPL-3.0.

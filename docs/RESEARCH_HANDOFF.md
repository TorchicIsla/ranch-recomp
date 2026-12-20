# ranch-recomp research handoff

A living summary of the research on the My Pokémon Ranch recomp (repo `TorchicIsla/ranch-recomp`) and its Gen 5 expansion. Read this first, then go to `docs/TECHNICAL_NOTES.md` for addresses and full detail. Update this file when something changes.

Last updated: 2026-12-18.

Marks: **[V]** verified from the code, data or a build. **[G]** a guess from context. **[T]** needs a test on a device.

## 1. The project in one paragraph

ranch-recomp runs My Pokémon Ranch (WiiWare, US, `WBME01`) on Android, mainly for the AYN Thor's two screens. It is built on RecompCore, a modified Dolphin: only the Wii's CPU code is statically recompiled, and Dolphin still does graphics, sound, input, saves, Miis and WAD booting. [V] All of the repo's changes live in one patch, `patches/runtime-ranch-android.patch`, applied to RecompCore at the commit pinned in the README and the workflow (`cf8ceb81…`). [V] The Gen 5 mod (the "v20 WAD") adds Gen 5 Pokémon and transfers from Black/White and Black 2/White 2. [V]

## 2. Where things are

| What | Where |
|---|---|
| Full technical notes (addresses, tables, layouts) | `docs/TECHNICAL_NOTES.md` |
| Analysis scripts | Kept outside the repo, in the owner's project notes (`ranch-recomp-notes/tools/`); `dis2.py` is the reliable disassembler |
| Test file for the Wanted link test | Kept outside the repo because it comes from a save (`ranch-recomp-notes/ds-link-test/ds_link.bin`, made from the owner's Platinum Reforged save) |
| The repo's own notes | `README.md` and `ROADMAP.md` in the repo |
| Gen 5 plan being checked | "My Pokémon Ranch — Generation 5 Expansion, Feature Design & Development Handoff" (uploaded by the owner) |
| Seasons/holiday work | "Seasonal ranch themes: handoff" (uploaded by the owner), and `RanchHoliday.cpp` in the patch |

Game files (WAD, saves, dumps) never go in the repo. The owner supplies them. [rule]

## 3. Branches

| Branch | State | What's left |
|---|---|---|
| `main` | Has this handoff and the technical notes in `docs/`. No code changes from this research. | — |
| `walk-mode` | Pushed (d16baa3): fence-safe start, walk page made ahead of time, map drawn at the screen's refresh rate with smoothing. Walking worked on the Thor in an earlier build. Last build: run 50428412987 (b0b0f85, without the map change). | Merged into `main-merge` with the speed-ups. Try the walk page and the map on the Thor. |
| `wanted-ds-link-test` | Pushed (commit c942236). The Android build passed (run 50389441919). | Not run on a device yet. See section 6. |
| `transfer-speed` | Pushed (commit adb597e). Draws each word's lettering once and copies it, loads fonts and pictures at the same time, and reads the ranch save while the page opens. The Android build passed (run 50397928976). | Merged into `main-merge`. |
| `bottom-screen-speed` | Local only (9dc20d8, on top of `transfer-speed`); a bundle is in the project files. Map made early, picture retry, panel follows the screen's frames. Not built on its own. | Merged into `main-merge`. |
| `walk-tutorial` | Pushed (efb9d7b, on top of `walk-mode`). Shows how to walk the first time walk mode starts. Build passed (run 50432191160). | Merged into `main-merge`. |
| `main-merge` | `main` plus `walk-mode`, `walk-tutorial`, `transfer-speed` and `bottom-screen-speed`. Only `map.js` and `BottomScreen.kt` overlapped, and both sides were kept. The patch applies to RecompCore cf8ceb8. Not built. | Push and build when the owner says so, then fast-forward `main`. |
| `bottom-screen` | Old. Everything on it is already in `main`. | Can be deleted. |

**Merging the branches.** All three feature branches start from `main` at 9286f60 and only change `patches/runtime-ranch-android.patch`. `walk-mode` and `wanted-ds-link-test` both change `RanchPanel.cpp` inside the patch, so whichever merges second conflicts and has to be fixed by hand (rebuild the patch from a RecompCore tree with both changes, rather than editing the patch file's conflict markers). `transfer-speed` merges cleanly with either. [V, checked by a trial merge]

Repo rules the owner set: every commit and push uses the owner's identity (`TorchicIsla`), and nothing in the repo or its history mentions AI tools or providers. Ask before pushing. The Android build only starts by itself on `main`, so a branch build has to be started by hand (`workflow_dispatch`). A build takes about 25 minutes. [V]

## 4. Big findings

### Platform
- **3DS port:** not realistic as built. Everything except the CPU runs on Dolphin, which needs a 64-bit chip and a modern GPU. A 3DS version would need a new runtime, and speed on a New 3DS would likely be a tenth to a quarter of full speed. [G for the speed] The suggested first step if ever wanted: compile the optimized code for the 3DS CPU and measure the game code alone.

### How the game is built
- **No script system.** Events, Hayley's scenes and trades are all C++ and data tables. There are no script files or opcode tables to edit. [V]
- **Group events:** a 17-row table (0x8052D440). Each row has an event id, title, save flag number and factory. Each event is its own C++ class run as a coroutine. New events need a new class plus a row. [V]
- **Hayley's scenes:** one 32-case switch (0x800e022c), one function per scene. The table has 32 slots and a hard-coded range check. [V]
- **Levels:** three 25-entry tables (Pokémon needed, capacity, Mii capacity). The level is a byte at save +0x12 (counted from 0). Level 26 fits with no save change. Hayley's species-by-level table: 5 species per level. [V]
- **Night and music:** night is a play-time timer (5 minutes day, 2.5 minutes night), not the Wii clock. Music picks day or night tracks from the night flag. [V]
- **Toys:** a 27-row item table. The number of toys put out depends on the level. The Palette needs save flag 27. [V]
- **Ranch map:** `FLT_LEVELxx.txt` files are 45×50 grids of the fences per level. [V] The exact rule for where Pokémon are placed wasn't traced. [G]

### Trades (detail in TECHNICAL_NOTES, "Hayley's trades in detail")
- **Trade table:** 16-byte rows at 0x8052ED10. Rows 0–24 hold 20 normal trades (Buneary through Combee), with rows 0, 2, 4, 6 and 24 empty. Row 25 is Phione, the special trade. Mew has no row. [V]
- **Finished trades:** 32 slots at save +0x500. The game has 21 trades (20 normal plus Phione), so finishing all of them fills 21 slots and leaves 11. The owner's save has 2 recorded. More than 24 rows needs a code change. [V]
- **What Hayley asks for:** the first unfinished entry on your **Wanted list**, skipping a 38-species exclusion list (her own trade species, Mew, and Pokémon that evolve by trading). It is not a fixed request per trade. [V]
- **So the recomp likely has no trades today:** with an empty Wanted list she has nothing to ask for, and the recomp never fills that list (see below). This makes the Wanted test (section 6) the most useful next run. [G, strong]
- **What she gives:** one of her trade Pokémon that is already on the ranch, picked at random. She brings it the day after you pick "a Pokémon I'm interested in" in her daily question. [V]
- **The Gen 5 plan's fixed pairings** (like Snivy for Petilil) need either a code change and a new table (fixed requests), or switching to the game's Wanted style. **The owner hasn't chosen yet.**
  - **Wanted style:** less new code and Hayley behaves as she always has, but she would only ask for Gen 1–4 Pokémon (the Wanted loops stop at 493), and it depends on the Wanted test working.
  - **Fixed requests:** matches the plan's pairings, but needs a requested-species table, changes to 0x802e2f50 and scene 27, and new hint text.
  - **Either way,** 20 more trades go past the 24-row limit and the 32 finished-trade slots, so both need code changes and flags 120–130.
  - Suggestion: decide after the Wanted test. If it works, the Wanted style is the cheaper start.

### The Wanted list and DS link
- **Filled only after a DS link.** The game reads the DS game's Pokédex, badges, version and progress, then picks Pokémon you haven't caught. Hayley then plays "Added to Wanted Pokémon!". [V]
- **The recomp's transfer edits the save while the game is closed**, so it never fills the Wanted list. [V]
- **DS link data:** a `CPokemonDeliveryService` object holds a 32-byte trainer record and a 316-byte Pokédex record. The Pokédex record looks like a straight copy of the Gen 4 save's Pokédex block. [G, strong]
- **Hook point:** the DS page in the in-game menu. The recomp already detects it (`RanchPanel::UpdateDS`). A hook can fill both records and flip two "done" bytes, and the game's own Wanted code then runs. [V for the code path, T for the result]

### Save file (`savedata.bin`)
- **Layout:** SHA-1 of the rest at the top, then five sections. Section 0 is the ranch block (8,800 bytes). Section 3 is the Pokémon list (164-byte entries: a Gen 4 PK4 plus trainer info). Gen 5 species are stored directly. [V]
- **Free space:**
  - **Flags:** bits 94–143 have no code users and are the safe choice for new unlocks. 12 more bits are unused but sit among game flags. Bits 72–74 should be left alone. [V for the code check]
  - **Bytes:** only 8 bytes (+0x28 to +0x2F) are spare in the ranch block. [G]
  - **Anything bigger** belongs in a separate file kept by the recomp, the way the holiday setting works. [suggestion]
- **Flag plan sketch** (a proposal): 94–119 for "event seen" (26 new events), 120–130 for trades past the 32-slot list, 131–143 kept spare.

## 5. The Gen 5 plan, feature by feature (short)

| Plan part | How doable | Why |
|---|---|---|
| Level 26 and 1,500 capacity | Doable | Level byte fits. The level tables need a 26th entry and the code that reads them needs to allow it. |
| New level unlocks (18) | Doable, mostly new code | Unlocks key off the level byte. Each feature is its own work. |
| New group events (26) | Doable, larger work | New C++ class per event plus table rows. Gen 5 models come from the owner's Rumble Blast and Rumble World dumps. |
| Gen 5 Hayley trades (20) | Doable | Table rows plus PK4 files in exchange.arc. Past 24 rows and past 32 finished trades needs code changes and flags. The fixed-request choice is open. |
| Victini and Meloetta milestones | Doable | Need a count in the spare bytes or a recomp file. Stopping deposit/withdraw farming needs a recomp file. |
| Seasons and themes | Being done on the recomp side | Holiday, winter, spring, summer and fall themes, plus New Year's and Valentine's Day, in `RanchHoliday.cpp`, picked in Settings, Ranch theme (spring, summer and fall from 20 Dec 2026, `seasonal-themes` branch). |
| Event log, unlock notices | Doable | Event log needs one "seen" flag per event. Notices can use the existing level-up scene byte (+0x13). |

## 6. Wanted list link test (branch `wanted-ds-link-test`)

- **What it does:** when `RanchDebug/ds_link.bin` exists in the app's user folder, pressing the DS icon makes the test answer the "press A" page. It writes the trainer and Pokédex records into the game's delivery service, marks the link finished, and logs the Wanted list to `RanchDebug/ds_link_log.txt` for two minutes. The file is then renamed so the test runs once. Steps are in the README on the branch.
- **`tools/make_ds_link.py`** (on that branch) builds the file from a Diamond, Pearl, Platinum, HeartGold or SoulSilver save. It checks the Pokédex marker and stops if it isn't found.
- **A file is ready** in the owner's project notes (`ds-link-test/`): Platinum layout, 0 badges, 10 caught, 16 seen.
- **The questions it answers:** whether Wanted Pokémon get added when no Pokémon arrive in the link, and whether the guessed trainer-record layout (name, ID, gender, badges at +26, version at +28, flags at +29) is right. [T]
- **If it works:** the real feature is to have the transfer save these two records and replay the link in game.

## 7. Open questions

1. **Fixed requests or Wanted-style requests** for the Gen 5 trades. (The owner decides.)
2. **The Wanted test result** (needs the owner to run it).
3. **What two trainer flags mean** (+29 bits 0x20 and 0x40, probably National Pokédex and Elite Four), and the Pokédex record's byte at +312. [G]
4. **How species are picked for the Wanted list** (the weighting in 0x802e36f0). [G]
5. **The exact rule for placing Pokémon** on the ranch. [G]
6. **Most save fields** in the ranch block beyond those listed in TECHNICAL_NOTES. [G]
7. **Gen 5 saves:** their Pokédex covers 649 species, but the game's record holds 512 bits and its loops stop at 493. Wanted Gen 5 Pokémon would need wider loops and Unova hints in `wanted.bmg`.

## 8. What the owner still needs to supply

- **Results:** a run of the Wanted test on the Thor, with `ds_link_log.txt` and whether Hayley's scene played.
- **A walk-mode try-out** on the Thor.
- **A transfer-speed try-out** on the Thor, once its build passes.
- **A runtime log during a group event** and **saves from before and after a level-up**, to confirm the guesses in TECHNICAL_NOTES.
- **The choice of request style** for Gen 5 trades.

### Suggested order of work
1. Run the Wanted test: Hayley's trades depend on the Wanted list.
2. Try walk-mode: already built.
3. Try transfer-speed once its build passes.
4. Combine the three branches (see "Merging the branches" in section 3), after they work on the Thor.
5. Choose the Gen 5 trade request style, then start the Gen 5 trades.

## 9. Working tips

- **Disassembly:** the analysis scripts' `dol.py` `dis` can drift by 4 bytes after paired-single instructions. Use `dis2.py` for exact addresses.
- **Small-data registers:** r2 = 0x807776c0, r13 = 0x80770ba0. The ranch save block in memory is at `*(0x805FDC2C)`.
- **Messages:** an id with high half 9 means pokemonfarm.bmg, and high half 10 means farm_event.bmg (Hayley's lines).
- **Checking a patch change:** apply the patch to RecompCore at the pinned commit (clean with `git clean -fdx`, since `assets/` is ignored), then do a C++23 syntax check of the changed file before starting a build.

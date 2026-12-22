# ranch-recomp research handoff

A living summary of the research on the My Pokémon Ranch recomp (repo `TorchicIsla/ranch-recomp`) and its Gen 5 expansion. Read this first, then go to `docs/TECHNICAL_NOTES.md` for addresses and full detail. Update this file when something changes.

Last updated: 2026-12-20 (special trades, `wanted-from-transfer`).

Marks: **[V]** verified from the code, data or a build. **[G]** a guess from context. **[T]** needs a test on a device.

## 1. The project in one paragraph

ranch-recomp runs My Pokémon Ranch (WiiWare, US, `WBME01`) on Android, mainly for the AYN Thor's two screens. It is built on RecompCore, a modified Dolphin: only the Wii's CPU code is statically recompiled, and Dolphin still does graphics, sound, input, saves, Miis and WAD booting. [V] All of the repo's changes live in one patch, `patches/runtime-ranch-android.patch`, applied to RecompCore at the commit pinned in the README and the workflow (`cf8ceb81…`). [V] The Gen 5 mod (the "v20 WAD") adds Gen 5 Pokémon and transfers from Black/White and Black 2/White 2. [V]

## 2. Where things are

| What | Where |
|---|---|
| Full technical notes (addresses, tables, layouts) | `docs/TECHNICAL_NOTES.md` |
| Analysis scripts | Kept outside the repo, in the owner's project notes (`ranch-recomp-notes/tools/`); `dis2.py` is the reliable disassembler |
| Test files for the Wanted link test | Kept outside the repo because they come from saves (`ranch-recomp-notes/ds-link-test/`, made from the owner's Platinum, HeartGold and Black saves) |
| The repo's own notes | `README.md` and `ROADMAP.md` in the repo |
| Gen 5 plan being checked | "My Pokémon Ranch — Generation 5 Expansion, Feature Design & Development Handoff" (uploaded by the owner) |
| Seasons/holiday work | Branch `seasonal-themes`, and `RanchHoliday.cpp` in the patch. Mockups are in the owner's notes (`season-mockups/`, `holiday-mockups/`) |
| Day-to-day project state | The owner's own project handoff (outside the repo). Where it and the repo differ, the repo wins. |

Game files (WAD, saves, dumps) never go in the repo. The owner supplies them. [rule]

## 3. Branches

| Branch | State | What's left |
|---|---|---|
| `main` | At 126288c (2026-12-19). Has walk mode with its first-time tutorial, the faster transfer screen, the bottom-screen speed-ups, the 60 Hz map smoothing, the walk page made ahead of time, and the build cache. Build passed (run 50544913128, started by hand, since that commit has `[skip ci]`). | Try the newly merged parts on the Thor. |
| `seasonal-themes` | e4b8e61, 4 commits past `main`. Settings, Ranch theme: Off, Auto, Holiday, Spring, Summer, Fall, Winter, Valentine's Day, New Year's. The map follows the theme, and lights keep their colours at night. Build passed (run 50574406351). | Try on the Thor, then merge on the owner's word. |
| `walk-play` | 6d3fad3, 3 commits past `main`. In walk mode, X plays (holds Wii Remote 2, the game's Look This Way shortcut) and Y picks up and puts down (the game's own Free Mode grab). Build passed (run 50549341724). | Try on the Thor, then merge on the owner's word. |
| `wanted-ds-link-test` | 24b4e09, 12 commits past c942236 and 16 behind `main`. Debug test that feeds the Wanted list from a DS save; see section 6. Build passed (run 50556404566). | Owner runs test 13 and sends the log. Needs a source-tree merge (it overlaps walk mode in `RanchPanel.cpp`). |
| `wanted-from-transfer` | beb677f, 7 commits past `main`. The real version of the Wanted test: after a transfer, the app writes the DS trainer and Pokédex to `Ranch/ds_link.bin`, and on the next DS visit Hayley picks Wanted Pokémon as after a real link (Gen 4 and Gen 5 saves). In the Gen 5 game she can pick #494–649, with Unova hints and a Unova map on the Wanted page. Mew's trade asks for the Gen 5 game's Egg (#650). For a Black or White save, Hayley picks only what that game has by the trainer's badges (see TECHNICAL_NOTES, "Wanted picks for Black and White"). | Try on the Thor, then merge on the owner's word. Probably replaces `wanted-ds-link-test`. |
| `bottom-screen`, `main-merge`, `transfer-speed`, `walk-mode`, `walk-tutorial` | Fully in `main`. | Can be deleted, on the owner's word. |

`seasonal-themes` and `walk-play` haven't been trial-merged with each other. Both change the second-screen pages, so check for overlap when the second one goes in.

**Merging branches.** Every branch only changes `patches/runtime-ranch-android.patch`, so a plain git merge of two branches almost always conflicts in it. Merge the source trees instead: apply each branch's patch to RecompCore at the pinned commit, merge the trees, fix real conflicts in the source, and rebuild the patch. Never hand-edit conflict markers inside the patch file.

**Building.** Pushes to `main` build by themselves, unless the commit message has `[skip ci]`. Any other branch needs a manual run (`workflow_dispatch`). With the ccache and Gradle caches added on 2026-12-19 (126288c), a cached build takes about 3 minutes. [V]

Repo rules the owner set: every commit and push uses the owner's identity (`TorchicIsla`). Push and build only on the owner's word. The repository is public: keep personal names and personal data out of it.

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
- **Trade table:** 16-byte rows at 0x8052ED10. Rows 0–24 hold 20 normal trades (Buneary through Combee), with rows 0, 2, 4, 6 and 24 empty. [V]
- **Special trades:** a separate table of 2 rows of 20 bytes at 0x8052EEA0: Phione and Mew. Each row names the Pokémon she asks for: a **Leafeon** for Phione, an **Egg** for Mew. (Earlier notes read Phione as row 25 of the normal table and said Mew had no row; both were wrong.) [V]
- **Finished trades:** 32 slots at save +0x500. The game has 22 trades (20 normal plus Phione and Mew). Whether the special trades use these slots wasn't checked. [G] The owner's save has 2 recorded. More than 24 rows needs a code change. [V]
- **What Hayley asks for:** for the 20 normal trades, the first unfinished entry on your **Wanted list**, skipping a 38-species exclusion list (her own trade species, Mew, and Pokémon that evolve by trading). The two special trades have fixed requests (above). [V]
- **So the recomp likely has no trades today:** with an empty Wanted list she has nothing to ask for, and the recomp never fills that list (see below). This makes the Wanted test (section 6) the most useful next run. [G, strong]
- **What she gives:** one of her trade Pokémon that is already on the ranch, picked at random. She brings it the day after you pick "a Pokémon I'm interested in" in her daily question. [V]
- **The Gen 5 plan's fixed pairings** (like Snivy for Petilil) need either a code change and a new table (fixed requests), or switching to the game's Wanted style. **The owner hasn't chosen yet.**
  - **Wanted style:** less new code and Hayley behaves as she always has, but she would only ask for Gen 1–4 Pokémon (the Wanted loops stop at 493), and it depends on the Wanted test working.
  - **Fixed requests:** matches the plan's pairings. The special trades already work this way, so their table (0x8052EEA0) is the pattern to copy; more rows need the code that reads it changed, plus new hint text.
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
| Seasons and themes | Being done on the recomp side | The holiday theme is on `main`. Spring, summer, fall, winter, Valentine's Day and New Year's are on `seasonal-themes`. Seasons were left out of this research at the owner's request. |
| Event log, unlock notices | Doable | Event log needs one "seen" flag per event. Notices can use the existing level-up scene byte (+0x13). |

## 5b. Gen 5 trades (branch `wanted-from-transfer`, 2026-12-22)

The owner chose fixed requests, plain trades first, Hayley bringing each one (no new scenes), one at a time. Built into the Gen 5 builder; details in TECHNICAL_NOTES, "Gen 5 trades: how they're built".

- **Tested on desktop** (copies; the owner's v20 Gen 5 WAD with these changes added by a test script, level-25 ranch save): on the first visit Hayley said "I have wonderful news! I brought a special Pokémon!", Snivy arrived with its Pokédex card, "I'll add it to the Ranch", then "By the way, I am trying so hard to catch PETILIL, but with no luck..." and "If you happen to catch PETILIL, will you trade it in return for my SNIVY?", and the Wanted poster read "By Hayley, PETILIL, Trade with SNIVY!". The entry stayed after the game saved. [V]
- Then a Petilil moved by the transfer code and the DS page: "CHRIS succeeded!", Petilil's arrival, "Ah...the PETILIL you just brought to the Ranch... I always wanted one, too! Will you trade it in return for my SNIVY?", Snivy's card (Lv. 10, OT Hayley) and "Trade Pokémon? Yes / No". [V] Answering Yes, and the second trade starting afterwards, weren't run yet.
- **Not tested:** a full app build of the Gen 5 game (the builder change was run on the original program on desktop and gives the expected table and branches), and anything on the Thor.
- **Later, per the plan:** special moves, shiny Snivy and hidden abilities (section 4.2), after checking each is legal.

## 6. Wanted list link test (branch `wanted-ds-link-test`)

- **What it does now:** when `RanchDebug/ds_link.bin` is in the app's user folder, the test skips the DS link scene and hands the save's trainer and Pokédex records straight to the Wanted step (0x802e1254), as a real link would. It logs the Wanted list to `RanchDebug/ds_link_log.txt` for two minutes, then renames the file to `ds_link.bin.used` so it runs once. Steps are in the README on the branch.
- **`tools/make_ds_link.py`** (on that branch) builds the file from a Diamond, Pearl, Platinum, HeartGold or SoulSilver save. `--version`, `--flags` and `--pokedex-byte` change the three values that aren't known yet. The ranch must already hold Pokémon from that save's trainer.
- **Found so far** (from the owner's earlier runs):
  - The game reads the HeartGold Pokédex, and Hayley says the seen and caught counts. [V on device]
  - The Wanted step needs the trainer's Mii flag set (trainer entry +8, bit 0x2). The app's transfer doesn't set it today. [V on device]
  - The Pokédex byte at +312 must be non-zero for Wanted Pokémon to be added; 0 means "none" (0x802e1ad4). The earlier note had it backwards, which explains test 13's puzzle: a file holding 0 there is exactly what stops them. [V by code and desktop run]
- **Desktop run of `wanted-from-transfer` (2026-12-21)**, on copies, with the owner's v20 WAD, a ranch save copy and a Black save copy (trainer withdrawn and deposited so the ranch knows it), driven by a test-only command hook that is not in the repo:
  - Before the fix, Hayley froze the game on "How about this Pokémon?": with this early-game Black trainer, no species 1–493 could be found, every row was -1, and her last-resort pick loops forever. [V]
  - Fix: unfindable species get 0x7F instead of -1 (her weighted pick still skips them), and when nothing at all can be found the link clears +312 so no Wanted entry is added. [V]
  - Same trainer after the fix: Hayley's scene plays through, no entry is added, and the game saves. She still says "How about this Pokémon?" before "Have a good time!" with no poster. [V]
  - Same save with a test link file marking 20 Gen 1–4 species findable: Hayley shows the Wanted poster and "Added to Wanted Pokémon! CHARMANDER" (one of the 20); the list in memory gains that entry. [V]
  - Trade test (2026-12-22, same setup): a save copy with +0x022 set to Buneary made Hayley bring Buneary on the next day's load (it's in the saved ranch with trainer ID 1000). The DS visit then added Gastly to the Wanted list but **made no trade offer**. [V]
  - Why [V by code]: just before the DS scene, the game clears a "brought" flag (object +0x18, bit 0) on every ranch Pokémon (0x802d07c4–0x802d07ec, through 0x802dd7d8); the scene sets it on the Pokémon that arrive. The link step (0x802e1254) collects the flagged ones, keeps those whose species is on the Wanted list (0x80352858), and only then runs the Wanted completion check, the two special-trade checks and the trade offer (gate at 0x802e1888). Each kept Pokémon is also logged to the 24-byte list at save +0x720 (0x802e1790). So with transfers done while the game is closed, Hayley never ticked off a Wanted Pokémon or offered a trade.
  - **Fix (owner chose "the real way", 2026-12-22):** the transfer lists the PIDs of the Pokémon it put on the ranch at the end of `ds_link.bin` ("BRGT", u16 count, PIDs). The hook finds their objects and the routine that stands in for the DS scene sets their brought flag, after the game's clear, as a real link would. They are already on the ranch, so nothing is added twice.
  - **Tested after the fix** (desktop, copies; ranch save given a Wanted Genesect for this trainer and Hayley's Buneary; Genesect withdrawn to the Black save and deposited back by the transfer code): the DS visit showed the Genesect poster with "CHRIS succeeded!", "That's the Wanted Pokémon! Good job!", Genesect's arrival scene, then "Hey, why don't you trade your GENESECT for my BUNEARY?". The Wanted entry was ticked off. [V] The trade itself (bringing it on a later link) wasn't run.
- **If it works:** the real feature is to have the transfer save the trainer and Pokédex records, set the trainer's Mii flag the way the game does after a Mii is chosen, and replay the link in game.

## 7. Open questions

1. ~~Fixed requests or Wanted-style requests~~ for the Gen 5 trades: **fixed requests** (owner, 2026-12-22), plain trades first, special moves and abilities later.
2. **The Wanted test result** (test 13 needs the owner to run it).
3. **What two trainer flags mean** (+29 bits 0x20 and 0x40, probably National Pokédex and Elite Four). [G] (The +312 question is answered: non-zero allows Wanted entries.)
4. **How species are picked for the Wanted list** (the weighting in 0x802e36f0). [G]
5. **The exact rule for placing Pokémon** on the ranch. [G]
6. **Most save fields** in the ranch block beyond those listed in TECHNICAL_NOTES. [G]
7. **Gen 5 saves:** their Pokédex covers 649 species, but the game's record holds 512 bits and its loops stop at 493. Wanted Gen 5 Pokémon would need wider loops and Unova hints in `wanted.bmg`.

## 8. What the owner still needs to supply

- **Test 13** of the Wanted test, with `ds_link_log.txt`.
- **Thor try-outs:** `walk-play` (run 50549341724), `seasonal-themes` (run 50568296125), and the parts newly merged into `main` (walk tutorial, map smoothing, faster transfer screen).
- **A runtime log during a group event** and **saves from before and after a level-up**, to confirm the guesses in TECHNICAL_NOTES.
- **The choice of request style** for Gen 5 trades (suggested: decide after the Wanted test).
- **Word to merge** `seasonal-themes` and `walk-play`, and to delete the old branches.

### Suggested order of work
1. Turn the Wanted test into the real feature, then merge it into `main` with a source-tree merge.
2. Check that Hayley's trades work once the Wanted list fills.
3. Merge `walk-play` and `seasonal-themes` once they work on the Thor.
4. Try the Gen 5 group events in game.
5. Choose the Gen 5 trade request style, then start the Gen 5 expansion work.

## 9. Working tips

- **Disassembly:** the analysis scripts' `dol.py` `dis` can drift by 4 bytes after paired-single instructions. Use `dis2.py` for exact addresses.
- **Small-data registers:** r2 = 0x807776c0, r13 = 0x80770ba0. The ranch save block in memory is at `*(0x805FDC2C)`.
- **Messages:** an id with high half 9 means pokemonfarm.bmg, and high half 10 means farm_event.bmg (Hayley's lines).
- **Checking a patch change:** apply the patch to RecompCore at the pinned commit (clean with `git clean -fdx`, since `assets/` is ignored), then do a C++23 syntax check of the changed file before starting a build.

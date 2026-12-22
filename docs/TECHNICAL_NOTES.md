# Technical notes: script system search (v20 WAD)

Added 2026-12-18. Source: the My Pokémon Ranch Gen 5 v20 WAD (main.dol from content 1, archives from contents 2 to 9). Read only; nothing in the game or the repo was changed.

Marks: **[V]** verified from the code or data. **[G]** a guess from context.

## Verdict

There is no script system with an opcode table. **[V]**

- No script format was found in 4,601 unpacked files and the main.dol (no command bytecode, no table of command names paired with functions).
- The text files (BMG) have only INF1 and DAT1 sections: no flow sections (FLW1/FLI1) and no inline control codes. The only placeholders are printf-style `%ls` and `%d`.
- `FLT_LEVEL00`–`25.txt` are UTF-16 grid maps of the stage layout, not scripts.
- Group events, Hayley's scenes and trades are all built into the program:
  - Group events are C++ classes, one per event, created through factory pointers in a table.
  - Hayley's scenes are one 32-case C++ switch, with a hand-written function per scene.
  - Trades are a plain 16-byte data table.

To add a new event, scene or trade, you add code (a new class or handler) or a table row. There are no script files to edit.

## Switches checked and ruled out

The program has 735 indirect jumps (`bctr`); 228 are jump-table switches, and 35 of those take their index from a loaded byte or halfword. None is a script interpreter.

| Address | Cases | What it is | Mark |
|---|---|---|---|
| 0x8009e740, 0x8009fc94, 0x800a1468, 0x800a29c8 | 84 | C library printf/scanf format parsers (narrow and wide); cases are format letters | [V] |
| 0x80278600, 0x8027ef70, 0x803703cc | 49 | Switch on (return code + 49): error-code handling | [V] |
| 0x80180098, 0x80269108 | small | Read one byte from an object and dispatch once; no loop | [V] |
| 0x80118b94 | 35 | UI mode switch near CFlowAssistant; mode stored at +272, table 0x8057c604 | [V] layout, [G] name |

## Group events

### Event table at 0x8052D440 [V]

17 rows of 20 bytes. It is read by 0x802e3b84 (part of CMain, called from 0x802ce23c). That function checks the cast with 0x801EAD90, then calls the row's factory.

| Offset | Size | Meaning | Mark |
|---|---|---|---|
| +0x00 | 4 | Event id | [V] |
| +0x04 | 4 | Title text: `(9<<16) | msg`, file 9 = pokemonfarm.bmg | [V] |
| +0x08 | 4 | Save flag number for this event (0x1c, 6, 0x1d, 7 … 0x22); see "New group event types" | [V] |
| +0x0C | 4 | Factory function pointer | [V] |
| +0x10 | 4 | Four flag bytes | [V] layout, [G] meaning |

| Row | Title | Factory | Class | Vtable |
|---|---|---|---|---|
| 0 | Attention | 0x801ef4e8 | CXiiCircularlyArranged | 0x80590454 |
| 1 | Zigzag Parade | 0x801efd40 | CPiiZigZag | 0x8059026c |
| 2 | Dash | 0x801f0108 | CPiiDash | 0x80590184 |
| 3 | Sky Parade | 0x801f04b4 | CPiiHentaiHikou | 0x80590098 |
| 4 | Totem Pole | 0x801f0858 | CPiiTouTemu | 0x8058ffa8 |
| 5 | Hop-Hop Dance | 0x801f16cc | CPiiCircleDance | 0x8058fcb8 |
| 6 | Pikachu Party | 0x801f1d80 | CPikaAtumaruto | 0x8058fbc4 |
| 7 | Circle Dance | 0x801f211c | CPiiMaimu | 0x8058fad4 |
| 8 | Ring Dance | 0x801f26e8 | CPiiBon | 0x8058f9f8 |
| 9 | Zigzag Dance | 0x801f2cb4 | CPiiZigZagDance | 0x8058f910 |
| 10 | Slow Waltz | 0x801f3290 | CPiiWaltzDance | 0x8058f81c |
| 11 | Do the Wave | 0x801f0fb4 | CPiiOuen | 0x8058fec0 |
| 12 | Chorus | 0x801f1338 | CPiiUtau | 0x8058fda4 |
| 13 | Carousel | 0x801f386c | CPiiMerryGoRound | 0x8058f724 |
| 14 | Clock | 0x801ef034 | CPiiClock | 0x80590544 |
| 15 | Keyboard | 0x801f3e60 | CPiiKeyboard | 0x8058f614 |
| 16 | (no title) | 0x801ef88c | CPiiPalette | 0x80590354 |

All rows [V]. The class names come from the game's own type info, and they don't always match the English titles (row 5 is CPiiCircleDance, row 7 is CPiiMaimu).

Flag bytes, rows 0–16: `00000100 00000100 00000000 00000000 00000000 00000000 00000100 00000000 00000000 00000000 00000000 00000100 01000100 00000100 01010100 00000100 00010100` [V].

### Cast check at 0x801EAD90 [V]

A compiled switch over the event number (jump table 0x8058E588). The species for each event are constants in the code, not data.

### Class layout

- Each event class derives from `BWOMassGame<CPii>` or `BWOMassGame<CXii>`, which derive from `BMassGame` (with the ICalc and ICalcDraw interfaces). [V]
- Other BMassGame classes not in the table: CXiiParade (0x8058f33c), CWiiconAction (0x8058f42c), CDSConnMassGame (0x8058f520), CPiiDaydream1–6 (0x8058f244, 0x8058f154, 0x8058f064, 0x8058ef74, 0x8058ee84, 0x8058ed94). [V]
- Each vtable has 11 entries. [V]
  - Slot 0 is the class's own destructor. [V]
  - Slot 4 is shared (0x8021d0f0). It creates a **CFiber**, a coroutine (through 0x800a7d1c). Each group event runs as a coroutine, so its steps are plain C++ code with waits, not commands. [V] that it creates the fiber, [G] that this is the event's main loop.
  - Slots 6 and 7 are specific to each class and are probably the event body. [G]

| Class | Slot 6 | Slot 7 |
|---|---|---|
| CPiiWaltzDance | 0x80206368 | 0x802062a0 |
| CPiiZigZag | 0x80210a48 | shared 0x800a8550 |
| CPiiCircleDance | 0x8020a188 | 0x8020a0c0 |
| CPiiUtau | 0x8020b0f0 | 0x8020afb0 |
| CPiiTouTemu | 0x8020d224 | shared 0x800a8550 |
| CPiiBon | 0x80207d90 | 0x80207cc8 |
| CPiiDash | 0x8020f4ac | 0x8020f2d8 |
| CPiiMaimu | 0x8020883c | 0x80208774 |
| CPiiMerryGoRound | 0x80204724 | 0x8020461c |
| CPiiZigZagDance | 0x802072cc | 0x80207204 |
| CXiiParade | 0x801ff4fc | 0x801ff1b4 |
| CPiiClock | 0x80212d30 | shared |
| CPiiHentaiHikou | 0x8020e740 | shared |
| CPiiKeyboard | 0x80203af0 | shared |
| CPiiOuen | 0x8020c230 | shared |
| CPiiPalette | 0x80211898 | shared |
| CPikaAtumaruto | 0x802095ac | shared |
| CXiiCircularlyArranged | 0x80212408 | shared |
| CWiiconAction | 0x80202078 | shared |
| CDSConnMassGame | 0x80202ea0 | shared |
| CPiiDaydream1–6 | 0x801fdf78, 0x801fd578, 0x801fc528, 0x801fb7e0, 0x801fa9e4, 0x801f9d20 | shared |

## Hayley's scenes (CEvent)

### Classes [V]

- **CEvent**: type info 0x80769308, vtable 0x8057b480 (4 entries), second vtable 0x8057b498. Bases: BUI, ICalc, ICalcDraw.
- **CEvent::EventParam** subclasses (the data passed into a scene): AboutZukan, Exchange, ExchangeParam, ExchangeTalent, FriendMii, GuestMii, IntParam, MiteMiteMii, MonsIdxList, MonsNoList, StarMii, WantedList, YesNoMii. They are built in CMain code, about 0x802bc198–0x802fba2c.
- A CEvent is created by 0x800df5e8. Callers include the handlers at 0x800f9b74, 0x800fb034 and 0x80102314.

### Scene dispatcher at 0x800e022c [V]

- Reads the scene number at **CEvent+68**, checks it is 31 or less, then jumps through the table at **0x80576020** (32 entries, 4 bytes each).
- It is called from 0x80118a80, inside 0x80118944 (near CFlowAssistant).
- Each case calls one member function for that scene. The function picks its lines from farm_event.bmg with constants `(10<<16) | msgId`. File 10 = farm_event.bmg (446 lines). File 9 = pokemonfarm.bmg (604 lines).

Handler, message range and count are [V]. The meaning column is my reading of the lines [G].

| Scene | Handler | Lines (count) | Meaning |
|---|---|---|---|
| 0 | 0x800e0bbc | 1–60 (52) | First-visit introduction |
| 1 | 0x800e9e64 | 52–284 (10) | Leaving the ranch |
| 2 | 0x800efad4 | 1–228 (9) | Ranch expansion finished |
| 3 | 0x800eb660 | 154–169 (16) | Bringing Pokémon again |
| 4 | 0x800eaf50 | 146–153 (8) | Pokémon count milestone |
| 5 | 0x800f0f1c | 2–246 (19) | Introduction, another version |
| 6 | 0x800f02e4 | 8–230 (3) | Wanted Pokémon found |
| 7 | 0x800f26e0 | 247–249 (3) | Asks about recent catches and Pokédex |
| 8 | 0x800f19f0 | 1–249 (2) | Goodbye |
| 9 | 0x800f4090 | 251–259 (9) | Long time no see (years away) |
| 10 | 0x800f49ac | file 9 only | Unknown |
| 11 | 0x800f4f70 | file 9 only | Unknown |
| 12 | 0x800f5310 | none | Unknown |
| 13 | 0x800f5480 | none | Unknown |
| 14 | 0x800f5cd4 | 260–266 (7) | Arriving at a friend's ranch |
| 15 | 0x800f69bc | 267–272 (6) | Host's ranch tour |
| 16 | 0x800f55cc | none | Unknown |
| 17 | none | — | Does nothing |
| 18 | 0x800f9b74 | 231–337 (3) | Added to Wanted list |
| 19 | 0x800fb99c | 273–277 (5) | Visitor arrives with a picture |
| 20 | 0x800fc13c | 278–286 (9) | Invitation to another ranch |
| 21 | 0x800fcec0 | 293–334 (29) | Mii visitor conversation |
| 22 | 0x800fc8c0 | 12–292 (7) | Thanks for visiting |
| 23 | 0x800fde14 | 321–334 (14) | Visitor thanks you for the tour |
| 24 | 0x800fe6bc | none | Unknown |
| 25 | 0x800fe8d8 | 338–355 (5) | Sending a Pokémon away |
| 26 | 0x80102314 | 341–366 (10) | A Mii's Wanted trade |
| 27 | 0x801047f4 | 346–366 (12) | **Hayley's trade** |
| 28 | 0x80107170 | 370–380 (11) | Thanks for bringing Pokémon |
| 29 | 0x8010772c | 381–393 (13) | Asks to bring more / Pokédex |
| 30 | 0x800fb034 | 335–337 (3) | Guest is staying |
| 31 | 0x800fb5a8 | 423 (1) | Someone has left |

To add a scene you would add a handler function and a table entry (the table has 32 slots and the range check is hard-coded at 31).

## Trades

Superseded: see "Hayley's trades in detail" below. The earlier reading of +0xA as the species Hayley asks for was wrong.

## Other C++ systems seen

- **Behaviours**: 255 `XA::` action classes (subclasses of `BWorldObj::BAction`), such as walking, sleeping and talking. [V]
- **World objects**: BWorldObj, BXii/CXii, BPii/CPii, BMii/CMii, BItem/CItem. [V]
- **Camera programs**: `CCamera::LookProgram` subclasses (LookAroundFocus, LookAroundInterest, LookAtFocus, LookAtInterest). [V]
- **CMotionProgram** exists in CLayout, CCamera and CModel. [V]
- **Other coroutine (CFiber) users**, placed by nearby code [G]: CPokemonDeliveryService (0x8014c63c), the CButtonA/CCommSetting area (0x8027e7dc), CMain (0x802ccc88), the CUwasa area (0x802f7a60), CParadeInfo (0x8030bbf4), and sound (0x8033ecdc).
- **UI classes** (BUI/BDialog) [V]: CAlbum, CCommSetting, CDetailedHelp, CEvent, CFlowAssistant, CKeijiban, CMiiSelect, CMsgWindow, COptions, CScreenShot, CStrap, CTelopHelp, CTodaysFarm, CUchiwake, CWanted (vtable 0x805a6510), CXiiSelect, CYokoku, CMain.
- **0x80287bdc** builds the "<name>'s <name> Ranch" text from pokemonfarm.bmg lines 316 and 317; it is not the level reader (corrected below). [V]

## File format notes

- ASH0 files in this game use 15-bit distances (other games use 11). [V]
- main.dol has an extra text section at 0x807a2520 (size 0x140), probably the mod's own code. [G]

---

# Feature maps (added 2026-12-18)

Read-only mapping for three parts of the Gen 5 plan: Hayley's trades, ranch levels and unlocks, and new group event types. Same marks as above: **[V]** verified from code or data, **[G]** a guess.

"Save data" below means the block whose address is stored at 0x805fdc2c. 0x800e9708 returns it for save slot 0 (slots are 8,800 bytes apart). [V]

## Hayley's trades in detail

### How a trade is put together

1. **Which trades are open.** 0x800e8ed0 reads the ranch level byte at save data +18 and passes it to 0x802888f0 as the number of trade rows to use. So row *i* only becomes available once that byte is greater than *i*. [V] The byte is the level counted from 0 (see the levels section). [G, strong] Correction: 0x800e8ed0 is the "what should I bring tomorrow?" choice (see "How Hayley picks a trade" below), so the level limits which trade Pokémon she brings, not the trade itself. The trade code passes -1 (every row). [V]
2. **Building the list.** 0x802888f0 copies each non-empty row into a sorted map keyed by the row's species, then removes every species already in the finished-trades list. [V]
3. **Finished-trades list.** 32 slots of 2 bytes at save data +0x500. Scene 27 (0x801047f4, at 0x80106250–0x801062a4) writes the species of the Pokémon you received into the first empty slot after a trade. So each trade can happen once, and at most 32 can ever be recorded. [V]
4. **The Pokémon she asks for.** Corrected: it comes from your Wanted Pokémon list, not from a random pick. See "How Hayley picks a trade" below. [V]
5. **Making the Pokémon she gives.** 0x80288b2c joins `4:/exchange.arc/` with the row's file name, loads the file, and passes it to 0x803312a0 along with the row's other fields. [V]

### Trade row (16 bytes, table 0x8052ED10) — corrected

| Offset | Type | Meaning | Mark |
|---|---|---|---|
| +0x0 | u16 | Species Hayley gives. Matches the species inside the row's file in all 20 rows. | [V] |
| +0x4 | u32 | Pointer to the file name in exchange.arc | [V] |
| +0x8 | u8 | Special flag: when set, the creation flags passed to 0x803312a0 change from 0x0698 to 0x0798. None of the 20 normal rows has it; both special trades do (see below). | [V] effect, [G] meaning (event Pokémon) |
| +0xA | u16 | Location written into the new Pokémon. It replaces the game's default location (3000 plus an offset). Values are Gen 4 location numbers (2000 and 3000 are Gen 4's special locations). | [V] used as location, [G] that it's the met location |
| +0xC | u16 | Second location, used only when not zero (Wynaut row: 4) | [G] egg location |
| +0xE | u8 | Unused in the current rows (always 0) | [G] |
| +0xF | u8 | Written into the Pokémon through a setter when it is 100 or less | [G] met level |

### The Pokémon files (exchange.arc)

- Each `normalNN.dat` / `specialN.dat` is 136 bytes: a standard **encrypted Gen 4 Pokémon (PK4)**. [V] (They decrypt with the normal Gen 4 method and their checksums are valid.)
- All have trainer ID 1000 and the "fateful encounter" bit set, and the normal ones each hold an item. Their location fields are empty; the game fills them from the row at trade time. [V]
- The original trainer name comes from pokemonfarm.bmg line 150. [G]
- `special1.dat` (Phione) and `special2.dat` (Mew) belong to the two special trades below. [V]

### The two special trades (corrected 2026-12-20)

What was read earlier as "row 25, Phione" of the table above is the first row of a **separate table at 0x8052EEA0**: 2 rows of 20 bytes, read by 0x80287b10. The second row is Mew. [V]

| Offset | Type | Phione | Mew | Meaning | Mark |
|---|---|---|---|---|---|
| +0x00 | u16 | 489 | 151 | Species Hayley gives | [V] |
| +0x04 | u32 | special1.dat | special2.dat | File in exchange.arc | [V] |
| +0x08 | u8 | 1 | 1 | Special flag, as in the normal rows | [V] |
| +0x0A | u16 | 3000 | 3000 | Location | [V] value, [G] meaning |
| +0x0C | u16 | 3000 | 0 | Second location | [V] value, [G] meaning |
| +0x0F | u8 | 1 | 50 | Level | [V] value, [G] meaning |
| +0x10 | u16 | 470 (Leafeon) | 494 (Egg) | **The Pokémon she asks for** | [V] |

- 0x802cbf70 reads +0x10 and passes it to 0x803523c0, which adds a Wanted entry for that species. So these two trades have **fixed requests**: a Leafeon for Phione, an Egg for Mew. This matches farm_event.bmg 359, "If you find an Egg, will you trade it in return for my %ls?". [V]
- 0x802e286c, called twice from the Wanted step 0x802e1254, reads these rows by number. The developer text "LV15 250 Piis achieved: want to trade?" and "LV25 1000 Piis achieved: let's trade!" (debug.bmg 290, 291) suggests the two trades open at levels 15 and 25. [V] for the calls, [G] for the levels.
- **Gen 5 game:** eggs are #650 there and #494 is Victini. The Gen 5 builder on `wanted-from-transfer` writes 650 into Mew's +0x10 (`MEW_WANTS_VA` in `code_patch.py`, from beb677f). Before that, Mew's trade would have asked for a Victini. [V] for the value in the built program, [T] for the trade in game.
- **For the Gen 5 plan:** the game already has a fixed-request trade, so new fixed requests can follow this table's pattern instead of inventing one. More rows need the code that reads them by number changed too. [G]

### How the special trades run, start to finish (traced 2026-12-22) [V]

- **Start: a level-up scene.** A 6-row table at 0x80525cd0 pairs a level with a scene: 4, 8, 11, 15 (Phione, 0x800ee888), 20, 25 (Mew, 0x800ef3a0). 0x800ec198 runs every row whose level was just reached. Ranches already past a level never see its scene again.
- **The scene sets the trade up.** Phione's and Mew's scenes call 0x800edc94 with the trade number (1 or 2), which reaches 0x802cbf5c → 0x802cbf70. That makes Hayley's Pokémon from the row's exchange.arc file (0x80288b2c), and adds a Wanted entry for the row's +0x10 species through 0x803523c0, with the **trade number in the Wanted entry's byte 1**. (The owner's save has a Wanted Egg with byte 1 = 2: Mew's request.)
- **The trade.** When a brought Pokémon completes that Wanted entry, it's logged to save +0x720 with the same number in byte 1, and 0x802e286c(mode) looks for a logged entry whose number matches its mode. It then finds Hayley's Pokémon of the row's species on the ranch (object +0xa4: bit 0 clear, bit 2 set) and starts the trade scene (event 0x1e). The link step calls it only for modes 1 and 2 (0x802e18c4, 0x802e18dc).
- **The table is read in two places:** 0x80287b10 (row = number − 1) and 0x802cbfe8–0x802cc010 (its +0x10). Both build 0x8052EEA0 with lis/addi, so a longer table elsewhere needs only those two pairs changed.
- **Text:** farm_event.bmg 353 is already generic: "If you happen to catch %ls, will you trade it in return for my %ls?". 337, 342, 347, 349 and 355 cover the trade itself. Phione's and Mew's scenes also have their own description lines (191, 216, 444, 445).
- **So 20 fixed-request trades need:** a 22-row table (the 2 originals first), the two table addresses moved to it, the link step calling 0x802e286c for modes 3–22, 20 Pokémon files added to exchange.arc, and a way to start each trade, since the level-up scenes only cover 15 and 25 and most ranches are already past the plan's levels.

### Gen 5 trades: how they're built (2026-12-22)

In the Gen 5 builder (`ranchgen5/gen5_trades.py`, Pokémon from `tools/make_gen5_trades.js`):

- **Numbers:** a Wanted entry's byte 1 is its kind. 0 normal, 1 Phione, 2 Mew, and the game also uses 3 and 4 (0x802e1fcc, 0x80352780, 0x80352e28). A first try numbered from 3 lost its Wanted entry at the next save, so the 20 trades are **5–24**, and rows 3–4 of the new table stay empty. [V]
- **Table:** 24 rows of 20 bytes in the builder's data section; 0x80287b14/1c and 0x802cbff4/0x802cc000 point at it. Mew's request (650, the Gen 5 egg) is written into the copy too.
- **Link step:** 0x802e18dc calls a loop that tries modes 2 and 5–24 and stops at the first that starts a trade.
- **Start:** 0x800ebc50 (the greeting's "levelled up?" branch) goes to a routine that runs the level-up scenes as before, then checks for a Gen 5 trade. If no Wanted entry numbered 5 or more is still open, it starts the first trade whose save flag (94 + number − 5) isn't set and whose level the ranch has reached, sets the flag, and runs a copy of Phione's scene (0x800ee888) without Phione's description and the toy-box news, with the trade number passed to 0x800edc94.
- **Lines:** 0x800ee2c0 and 0x800ee650 inside 0x800edc94 now pick Mew's Egg lines only for number 2, so the new trades get Phione's lines (352–354), which name both Pokémon.
- **Pokémon:** special5.dat–special24.dat in exchange.arc. The builder makes each from the player's own special1.dat (Phione's file: name and OT placeholders, PID 1, IVs 0, which the game fills in, as seen: "SNIVY, OT: Hayley"), changing species, level, held item, ability and moves (the last four Black/White level-up moves). `tools/make_gen5_trades.js` makes the list; no game bytes are kept in the repo.
- **Unlock levels** (plan 4.1's groups, one trade at a time in this order): 5 Snivy, Tepig, Oshawott; 8 Munna, Audino, Cottonee, Minccino, Deerling, Joltik; 12 Emolga, Litwick, Cubchoo, Rufflet, Vullaby, Mienfoo, Tynamo; 18 Zorua, Axew; 22 Larvesta, Deino.

### How Hayley picks a trade (traced 2026-12-18)

A trade takes two days and three pieces of code. [V] for the code, [G] where marked.

1. **She asks what to bring.** Each day Hayley asks "What kind of Pokémon should I bring tomorrow?" (farm_event.bmg 54–69: a color, short, tall, light, heavy, and so on). 0x800e8ed0 handles it, called from 0x800e9e64.
   - For a color or size answer, it lists every species 1–492 whose byte in the chosen column of the species table (0x80525d00, 28 bytes per species) is set, and picks one at random.
   - For "a Pokémon I'm interested in" (line 114, mode 1), it builds the trade list for the current level (0x802888f0 with the level byte), removes species already on the ranch, and takes the lowest species number left. So she brings a trade Pokémon you don't have yet.
   - The species is saved at save +0x022.
2. **She brings it.** Next day 0x802d87b8 passes +0x022 to 0x802d60dc, which puts that Pokémon on the ranch as hers (trainer ID 1000). Nothing arrives while the ranch holds 1000 or more Pokémon.
3. **She offers the trade.** 0x802e2f50, called from CMain (0x802e1254), runs at most once per day (it compares against save +0x01c).
   - **When it runs:** only when the DS link brought at least one Pokémon that is on the Wanted list (0x802e1888), and only when that count differs from save +0x01c. [V, corrected 2026-12-22]
   - **What she asks for:** one of the Pokémon you just brought (the history at save +0x720, 24-byte entries, read by 0x80352ad4) that isn't done and isn't on the exclusion list below. Seen in a desktop run: "Hey, why don't you trade your GENESECT for my BUNEARY?" right after Genesect completed a Wanted entry. [V]
   - **The brought flag:** ranch Pokémon object +0x18 bit 0. The game clears it on every ranch Pokémon just before the DS scene (0x802d07c4–0x802d07ec, through 0x802dd7d8) and the scene sets it on arrivals; the link step collects the flagged ones from the list at 0x80616664 (+0 count, +8 first node, node +4 next, node +8 object, object +0x1c the stored PK4). [V]
   - **What she gives:** one of her trade Pokémon on the ranch, picked at random. Candidates are ranch Pokémon whose species is an unfinished trade row (all rows, -1) and that pass two checks (0x802e2dd0 and 0x802e2ddc, [G] that they mean "Hayley's own").
   - It then starts scene 30, which shows line 337: "If you bring X, you can trade it for Y." Scene 27 does the trade when you bring X.
4. **The exclusion list.** 0x802e3350 checks a species against a list of 38 at **0x8052EEC8** (count at r2−27808, 0x80770a20). The list holds the 21 species Hayley trades away, Mew, and 16 Pokémon that evolve by trading (Kadabra, Machoke, Haunter, Graveler, Poliwhirl, Slowpoke, Onix, Scyther, Seadra, Porygon, Porygon2, Clamperl, Rhydon, Electabuzz, Magmar, Dusclops). So she never asks for something she gives away, or for a Pokémon that's hard to get without trading. [V] list, [G] reason.

**The Wanted list** is Hayley's Pokédex help: Pokémon missing from your DS Pokédex, with hints from wanted.bmg on where to catch them (Sinnoh routes, Honey Trees, evolutions). pokemonfarm.bmg 495 describes it. How species are chosen for it wasn't traced. [G]

**What this means for the Gen 5 plan:**

- The plan gives each trade a fixed Pokémon to ask for. The game has no such field: what she asks for is whatever is first on your Wanted list. [V]
- **Option A, keep the game's style:** new trades ask for a Wanted Pokémon like the old ones. Only the trade rows, files and exclusion list change. The Gen 5 trade species must be added to the exclusion list (raise the count at 0x80770a20 and move the list, since it is full). [G]
- **Option B, fixed requests as planned:** add a table of requested species next to the trade rows and change 0x802e2f50 to use it instead of the Wanted entry. Scene 27 would also need to accept that species. Several planned requests are Gen 5 (Petilil, Darumaka, Tympole), and the Wanted hints only cover Sinnoh, so the hint text would need new lines too. [G]

### How the Wanted list is filled (traced 2026-12-18)

The Wanted list (save +0x540, 15 entries) only grows right after a DS connection. [V]

1. **The DS connection scene** is 0x802dd820. When it returns data, CMain (0x802ce23c, at 0x802d0818–0x802d0850) passes the received objects to **0x802e1254**. Nothing else adds Wanted entries from DS data. [V]
2. **What 0x802e1254 reads from the DS** [V for the reads, G for meanings]:
   - A Pokédex object. 0x80313dc8(obj, species) tests bit (species − 1) at obj+4 and at obj+68 (64 bytes each, room for 512 species). This matches the Gen 4 save's Pokédex block: a 4-byte magic, then caught flags, then seen flags. [G, strong]
   - A trainer object: badges as a bit field at +26 (counted by 0x80313d78), game version at +28, two flags at +29 (bits 0x20 and 0x40), and a byte at +312 of the Pokédex record. If that byte is 0, the progress value is -1 and no Wanted entries are added (0x802e1ad4–0x802e1b28, [V] by code and a desktop run on 2026-12-21). Otherwise a "progress" value is 10 if bit 0x20 is set, 9 if bit 0x40 is set, or else the badge count. [G: likely national dex or post-game]
   - Trainer ID and name (8 characters), copied into each new entry.
3. **Picking species** [V for the sets, G for the weighting]: it walks species 1–493 and collects the ones the Pokédex check passes, the species already on the ranch (both Pokémon containers), and the species already Wanted. Then 0x802e36f0 builds weights from those sets and the progress value, and it picks at random by weight. The likely meaning: Pokémon you haven't caught yet that you can reach at your stage of the game.
   - **Freeze trap [V, desktop run 2026-12-21]:** when the weighted pick finds nothing, a last-resort loop (0x802e39fc–0x802e3a9c) draws random species 1–493 until one has progress ≥ 0, isn't marked +2 and isn't already taken. It has no exit, so if every row's progress is -1 the game freezes on Hayley's "How about this Pokémon?" line. The branch's link marks species the trainer can't find with 0x7F instead, and clears +312 when nothing can be found.
4. **Each new entry** (32 bytes, added by 0x803523c0 into the first empty slot) holds: a done flag (byte 0), the species (+2), a date (+4), the trainer ID (+8), the trainer name (+12, 8 × u16), and a 32-bit value (+28). [V layout, G meanings] Scene 18 then shows "Added to Wanted Pokémon!" (farm_event.bmg 231–235). Hints come from wanted.bmg.

**Why the recomp's transfer doesn't fill it:** ranch_core.js edits savedata.bin while the game is closed, so 0x802dd820 never runs and 0x802e1254 never sees a DS. It reads boxes and trainer name and ID from DP, Pt, HGSS, BW and B2W2 saves, but not the Pokédex, badges or game progress. [V]

**Plan for tying it to transfer saves** (proposal):

- **Recommended, let the game do it:** during a transfer, ranch_core.js also reads the Pokédex (caught and seen flags), badges, version and progress from the DS save and stores them in a small file next to the ranch save. On the next start, a recomp hook fills the game's DS objects from that file and makes CMain take the "DS just connected" path, so 0x802e1254, scene 18 and the Wanted checks run exactly as on real hardware. Needed first: find where 0x802dd820 stores the received objects, so the hook can fill them, and get the exact meaning of the trainer fields.
- **Simpler, write entries directly:** ranch_core.js picks Wanted species itself and writes 32-byte entries into +0x540. Quicker, but it copies the game's weighting by guess and skips Hayley's "Added to Wanted" scene.
- **Gen 5 saves:** their Pokédex covers 649 species, but the game's object holds 512 bits and its loops stop at 493. Gen 5 saves can supply the Gen 1–4 part. Wanted Gen 5 species would need wider loops and Unova hints in wanted.bmg.
- **Pokédex offsets** to read: in the Gen 4 general block, DP 0x12DC, Pt 0x1328, HGSS 0x12B8. Gen 5 keeps its own layout. [G: from PKHeX, not checked against a save here]

### Where the DS link keeps its data (traced 2026-12-18)

[V] unless marked.

- **The class** is `CPokemonDeliveryService` (RTTI name; vtable 0x8057F358, 728 bytes). The DS link scene 0x802dd820 creates one through the factory 0x8014be00 (constructor 0x8014beb4). The receive state machine is 0x8014ce10, and 0x8014edd0 (vtable +0x0C) also works on the received data.
- **Its fields:**
  - +640/+644: smart pointer to a **32-byte trainer record** (size from 0x80313d70). Badges are a bit field at +26, version at +28, progress flags at +29.
  - +648/+652: smart pointer to a **316-byte Pokédex record** (size from 0x80313dc0). Caught flags at +4, seen flags at +68 (64 bytes each), and a byte at +312 that must be non-zero for new Wanted entries (getter 0x80313e90; zero stops them). [V] This is the Gen 4 save's Pokédex block, copied over from the DS.
  - +656: a third result, set by 0x8014edd0.
  - +688: "data received" byte, set to 1 by 0x8014ce10 at 0x8014ddd8. The getters below return empty until it is set.
- **Getters:** vtable +0x30 (0x801518d0) returns the trainer pointer, and vtable +0x34 (0x8015188c) returns the Pokédex pointer.
- **Hand-off:** 0x802dd820 takes three output slots from CMain: a list of received Pokémon, the trainer pointer and the Pokédex pointer. It fills the last two from those getters. CMain (0x802ce23c) then calls 0x802e1254 at 0x802d0850 with all three. The scene also writes the link date to save +0x888. [G for "date"]

**Hook plan for the recomp** (proposal, not tested):

1. **During transfer:** ranch_core.js copies the DS save's Pokédex block (the first 316 bytes from the Pokédex offset) and builds the 32-byte trainer record (badges, version, progress flags). It stores both in a small file beside the ranch save, marked "pending".
2. **On the next start:** at the CMain call to 0x802dd820 (0x802d0818), a recomp hook checks for the pending file. If there is one, it skips the DS scene, makes two objects of the right sizes from the file, puts them in CMain's output slots, leaves the received-Pokémon list empty (transfer already moved the Pokémon), and returns "connected". CMain then runs 0x802e1254 by itself. That fills the Wanted list, and Hayley's "Added to Wanted Pokémon!" scene plays as on real hardware. Then the hook deletes the pending file.
3. **Results of the follow-up trace (2026-12-18):**
   - **When the DS link runs.** CMain's frame loop (0x802d0774–0x802d09e8) calls 0x8016944c(menu stack, 2) every frame. That compares the screen in slot 2 of the menu stack with the DS screen's id at `*(r13−8960)`. So the link only runs while the DS page from the in-game menu is open. [V] The recomp already detects that page and the moment the game waits for a DS (`RanchPanel::UpdateDS`, `IsWaitingForDS`). **So the hook belongs there, during the in-game DS wait, rather than at the next start.** That makes "next start" in step 2 unnecessary.
   - **How the scene learns the link finished.** The scene creates a listener, `CMain::PokemonDeliveryServiceNotify` (RTTI name, vtable 0x805A0604, 272 bytes, constructor 0x802df734). Its vtable +0x08 (0x802edf60) sets byte +4 to 1, meaning "finished". Its +0x0C (0x802edda8) adds one received Pokémon to its list (count at +24). Each frame the scene checks listener+4 (0x802ddd2c–0x802ddd3c). Once it's set, the scene writes the link date to save +0x888 (value from 0x80157b78), reads the two records through the service's getters, and returns. [V]
   - **Data pointers.** They are reference-counted pairs {object pointer, control block}. The control block is 20 bytes: a vtable, a use count at +4, another count at +8, the object pointer at +12, and one more word at +16 (constructor code at 0x8014c0e4). [V layout, G meaning of +8 and +16] **A hook doesn't need to make any.** The service already allocates both buffers when it's created, so the hook only writes into `*(service+640)` (trainer, 32 bytes) and `*(service+648)` (Pokédex, 316 bytes), sets service+688 = 1 and listener+4 = 1. Both objects can be found in memory by their vtables (0x8057F358 and 0x805A0604), the way RanchPanel already finds menu pieces. [G until tested]
   - **Order inside 0x802e1254.** First it checks whether a brought Pokémon completes a Wanted entry (0x802e1f8c). Then come two more checks (0x802e286c, modes 1 and 2), then Hayley's trade offer (0x802e2f50, only if none of those fired). Last is the step that adds Wanted entries. That step only adds when this trainer has fewer than 3 open Wanted entries (0x80352534 counts entries by trainer ID) and the overall count is under a limit. [V for the order and the limit of 3]
   - **Empty Pokémon list.** Whether the add step still runs when no Pokémon arrived in this link couldn't be settled from the code. Its on/off value passes through the list of arrivals before the limit check. [G] This needs one test run.
   - **Flags.** The trainer flags at +29 (0x20 → progress 10, 0x40 → progress 9) are probably "national Pokédex" and "beat the Elite Four". The Pokédex byte at +312 turns new Wanted entries off when it is 0, not when set (corrected 2026-12-21). [G for all three] The test run, or PKHeX's Gen 4 Pokédex layout, would confirm them.
4. **Test, built on branch `wanted-ds-link-test` (2026-12-18, CI build passed; not yet run on a device):** see the README section "Wanted list link test (debug)" and `tools/make_ds_link.py`. Original plan:
   - Add a debug option that, during the in-game DS wait, fills both records from a chosen DS save and sets the two "done" bytes, with no Pokémon.
   - Log what 0x802e1254 does: whether the add step runs, and the Wanted entries afterwards.
   - Then quit without saving.

### Wanted picks for Black and White (added 2026-12-20, branch `wanted-from-transfer`)

- **The problem:** Hayley's pick (0x802e36f0) reads a 5-byte row per species at 0x8052E368: +0 the Sinnoh progress needed (badges 0–8, 10 after the story, 11 last resort, −1 never), +1 picked less often, +2 kept out of the random fallback, +3 must be set for a trainer's first picks, +4 Diamond-only (1) or Pearl-only (2). For Gen 5 saves the transfer also said "Gen 4 game, past the story". So a new Black trainer got Shinx and Starly, which Black doesn't have. [V]
- **The fix:** for Black and White saves the link file has 650 more bytes, the progress needed for each species #0–649 in that trainer's game (0xFF: never). `RanchWantedLink.cpp` (`ApplyProgress`) puts them in +0 of Hayley's table (the Gen 5 game's longer copy, or the game's own for #1–493), sets +3 where the species can be found, clears +4, and puts the rows back once the link is over. The record carries the real badges (+26) and sets the story flag (+29, 0x20) only when it is past the story. [V] tests and build, [T] in game.
- **The data:** `UNOVA_WANTED` in `ranch_core.js`, made by `tools/make_wanted_progress.py` from PokeAPI's encounters: the badges held when the earliest place it lives opens (Surf after the 6th badge, Super Rod after the story), evolutions by level after the base and the gym leaders' level, never by trade; gifts, fossils, eggs, in-game trades and one-off meetings left out. Every Pokémon from before Unova waits for the story, as in the games. [V] for the rules, [G] for the place-to-badge list, which was written by hand.
- **The save:** badges at 0x21204 (one bit each, after the money at 0x21200), version at trainer +0x1F (21 Black, 20 White). Checked against a real Black save at 0 badges. [V] The end-of-story flag isn't known, so "past the story" means all 8 badges and a Pokémon seen or caught that only lives in places opened after it. [G]
- **Not done yet:** Black 2 and White 2 (different places and save offsets; waiting for a save), hints for #1–493 still name Sinnoh places, and HeartGold and SoulSilver keep the Sinnoh picks (as the original game does).

### What adding a Hayley trade takes

- **Using an empty row (0, 2, 4, 6 or 24):** write the row and add a matching 136-byte Gen 4 file to exchange.arc. The game's own trade text fills in the Pokémon names. Each empty row opens at a fixed level, because row *i* needs ranch level byte > *i*. [G]
- **More than 24 trades:** the count comes from the level byte (max 24), so extra rows also need code changes in 0x800e8ed0 or 0x802888f0. The finished list caps the total at 32. [V]
- **Gen 5 Pokémon:** the file format is Gen 4, so a Gen 5 species would need the same conversion the transfer code already does. [G]

## Ranch levels and unlocks

### Level tables (25 entries each, 4 bytes per entry)

| Table | Address | Read by | Values | Meaning | Mark |
|---|---|---|---|---|---|
| Pokémon needed | 0x8052DF60 | 0x80287c68 (count → level), 0x80287d14 | 7, 10, 15 … 900, 999, 9999 | Total Pokémon count for each level | [V] |
| Pokémon capacity | 0x8052DFC4 | 0x80287d34 | 20, 25, 30 … 900, then 1000 ×6 | Space at each level | [V] values, [G] meaning |
| Mii capacity | 0x8052E028 | 0x80287d54 | 5, 5, 5, 10 … 20 | Miis at each level | [V] values, [G] meaning |

- 0x80287c68 returns the first level whose "needed" count is above the current total. Past the end it returns 24. [V]
- The three getters clamp any level of 25 or more to 24. [V]

### Level-up

- **The saved level** is the byte at save data +18, counted from 0 (0 = level 1). The byte at +19 is compared against the same value elsewhere. [V] reads, [G] meanings.
- **0x802bbe70** (CMain) returns true when the level computed from your Pokémon count is above the saved level **and below 25**. 0x802bc198 does the same check and then runs the level-up. [V]
- **Scene 2** (0x800efad4, "no longer under construction") is the level-up scene. It reads the capacity and Mii tables. [V]

### Hayley's Pokémon per level

- A byte table at **0x8052E0E8** holds one entry per species (0–461). The value is the level at which Hayley brings that species, 0 meaning never. There are exactly 5 species for each level from 1 to 25. [V]
- 0x80287d74 builds the list of species whose level is at or below the saved level. It is called from the trade code at 0x8028885c. [V]
- Examples: level 1 has Zubat, Abra, Starly, Kricketot and Shinx (species 41, 63, 396, 401, 403); level 25 has Kakuna, Arbok, Sandshrew, Tangela and Eevee (species 14, 24, 27, 114, 133). [V]

### What going past level 25 takes

The limit of 25 is written into the code in several places, so a level 26 needs all of these changed: [V]

- 0x80287c68 (`li r3,24` at 0x80287d0c), the three getters' clamps (0x80287d14, 0x80287d34, 0x80287d54), and the check in 0x802bbe70 (`cmplwi 25` at 0x802bbebc).
- The three tables are packed one after another, so they can't grow where they are; they would have to be moved.
- The trade count (level byte) and the Hayley's Pokémon table (one byte per species, a level value of 26) would then follow automatically. [G]

Correction (2026-12-20): Phione isn't a row of the normal table, so level 26 doesn't open it. It is one of the two special trades above.

## New group event types

### How an event gets picked (0x802e3b84, CMain) [V]

1. Picks a random starting row (0x802e3ea8 asks for a random number from 0 to 15) and walks the first **16 rows** of the event table in a circle. Row 16 (Palette) is outside this loop.
2. Skips a row when its byte at +0x11 is set and its save flag (+0x08) is off. The flag is tested by **0x8015b34c** (bit N of the save data bytes) and set or cleared by **0x8015b37c**. Only rows 14 (Clock) and 16 (Palette) need a flag.
3. Calls the cast check 0x801EAD90 for the row. It is a 17-case switch (table 0x8058E588), with the species written into each case.
4. On a match, calls the row's factory with three shared pointers.

The meaning of the other flag bytes (+0x10, +0x12, +0x13) wasn't traced. [G]

### What an event class is made of [V]

- **Factory**: allocates the object (100–144 bytes depending on the event) with 0x802f73b0, runs the class constructor, and wraps it in a shared pointer (16-byte control block, vtable 0x805904cc).
- **Constructor**: calls the base constructor at **0x800a7b9c** (BMassGame), sets the `BWOMassGame<…>` vtable (0x8059061c), sets up its own fields, then sets the class's own vtable. Example: CPiiClock, factory 0x801ef034, constructor 0x801ef240, 108 bytes.
- **Vtable**: 11 entries. In the base `BWOMassGame` vtable, **slot 6 is empty** (pure virtual), so every event must supply it; it is the event's own body. Slot 0 is the destructor. Slots 1–5 and 7–10 come from the base (slot 4 = 0x8021d0f0 starts the coroutine, and slot 7 is often the shared 0x800a8550).
- **Body (slot 6)**: one large function per event, roughly 1–3 KB of code. It moves and animates the Pokémon by calling shared world and actor code. The most used calls are 0x8010d650 (used by all 17 bodies checked), 0x8011ff64, 0x8011eb90, 0x80220080, 0x802044d4, 0x800d1f4c and 0x800bbda0. What each one does isn't known yet. [V] that they're shared, [G] their purpose.

### What adding a new event type takes

| Part | Where | Effort |
|---|---|---|
| New table row | Table 0x8052D440 is full (17 rows) and the picker loops a fixed 16; the table must move and the loop counts change | Moderate |
| Cast check | New case in the 17-case switch 0x801EAD90 | Moderate |
| Title text | New pokemonfarm.bmg line | Easy |
| Unlock | Pick a free save flag number, or leave +0x11 at 0 | Easy |
| Class, constructor, vtable | Copy an existing event's pattern | Moderate |
| **Body (slot 6)** | New choreography written against the unnamed shared functions above | **Hard: the main unknown** |

**Reusing an existing event's body with a new cast and title** (what the five Gen 5 events already do) avoids the hard part completely. [V for the existing events]

### What would confirm the guesses

A Dolphin or recomp log of which of the shared functions above run, and with what arguments, while one event plays (Clock or Chorus are the shortest). The same for one Hayley trade would confirm the +0xA/+0xC/+0xF meanings.

## Save data layout (savedata.bin)

Mapped from a v20 save the owner supplied (344,064 bytes, plain NAND file, not the encrypted SD copy) plus the code that reads it. No names or personal data from the save are copied here.

### File structure [V]

| File offset | Size | Contents |
|---|---|---|
| 0x00 | 20 | **SHA-1 of everything from 0x14 to the end of the file.** Any edit to the save needs this recomputed. |
| 0x14 | 2 | 0x0003 (format version?) [G] |
| 0x16 | 2 | Number of sections (5) |
| 0x18 | 5 × 8 | Section list: {u32 id, u32 file offset} for ids 0–4 |
| 0x40 | — | Section 0: main ranch block |
| 0x22a8 | 0x30 | Section 1: owner record (8-byte id, record number 3, a UTF-16 name) |
| 0x22d8 | 0x34 | Section 2: DS trainer record (same 8-byte id, record number 4, trainer ID, Gen 4-encoded name) |
| 0x230c | varies | Section 3: Pokémon list |
| 0x9998 | 0x28 | Section 4: unknown, all zero here |

Every section starts with u32 size and u32 1. The rest of the file up to 0x54000 is zero padding. [V] The meaning of the 8-byte id is a guess (console or ranch id).

### Section 0: the main ranch block

The 8,800 bytes from file 0x48 are the block the game keeps in memory at `*(0x805fdc2c)`; 0x800e9708 returns it. Offsets below are from that block's start (add 0x48 for the file offset).

| Offset | Size | Value in this save | Used by | Meaning | Mark |
|---|---|---|---|---|---|
| +0x000 | 18 (bits 0–143) | bits 1, 4, 5, 18, 20, 21, 24–27, 33, 35, 79 | 0x8015b34c (test), 0x8015b37c (set) | Flag bits, low bit first. Bit 18 is the Clock event's unlock flag and is on here. | [V] |
| +0x012 | 1 | 24 | 44 places incl. trades, scenes 1–4, CMain level-up | Ranch level counted from 0 (24 = level 25) | [V] |
| +0x013 | 1 | 24 | Scene 2, 0x802bc198 | Level whose level-up scene was shown | [G] |
| +0x014 | 4 | decodes to Dec 2026 as seconds since 2000 | 0x80157b78 (CWanted), 0x8015851c | A timestamp, probably last play or save | [G] |
| +0x018 | 4 | 4497 | 0x8015851c | Counter | [G] |
| +0x01c–0x022 | 2 each | 6, 9845, 0x1862, 195 | CMain functions | Counters or a packed date | [G] |
| +0x024 | 4 | 0 | 0x802e4ed8 | Unknown | [G] |
| +0x028–0x02f | 8 | 0 | nothing found | **Spare**, see "Free save space" | [G] |
| +0x030 | 1200 (150 × 8) | all 0 | 0x80341a24 (CScreenShot) clears all 1200 bytes and refills up to 100 entries; 0x8033efdc reads them | Photo list, 8 bytes per photo | [V] layout, [G] meaning |
| +0x4e0 | 3 × 8, then 3 × 2 at +0x4f8 | 0 | 0x802e5748, 0x802e5918 | Three 8-byte values with a 16-bit value each | [V] layout, [G] meaning |
| +0x4fe | 2 | 0 | 0x802d9b04, 0x802e1f8c | Unknown | [G] |
| +0x500 | 32 × 2 | 397, 25, then empty | 0x802888f0, scene 27 | **Finished Hayley trades**, by the species she gave (Staravia and Pikachu here) | [V] |
| +0x540 | 15 × 32 bytes, to +0x71f | 2 entries | 0x80351df0–0x80352c98 | Species at +2 marks a used entry; also a 16-bit date-like value. Code sits next to the Wanted screen. The 15 comes from the loops that shift entries (0x80352a08). | [V] size, [G] Wanted list |
| +0x720 | 15 × 24 bytes, to +0x887 | 6 entries | 0x80352a08–0x80353f28 | {?, species, date-like value, ?, 16-byte UTF-16 name} | [V] size, [G] Wanted history |
| +0x888–0x88e | 2 each | | Scene 7, CMain | Unknown | [G] |
| +0x88c | block to +0x1230 | mostly empty here | Scenes 18, 26, 30, CMain | Used together with +0x1230 | [G] visitors or Miis |
| +0x964, +0x968 | 4 each | | Scene 18, CMain | Unknown | [G] |
| +0x1230 | block to the end | | Scenes 18 and 26, CMain | Unknown | [G] |

### Section 3: Pokémon list [V]

- u32 entry size (164), u32 count (185 here), then the entries.
- Each entry is a **136-byte encrypted Gen 4 Pokémon** followed by 28 bytes: u32 (1 or 4), u32 trainer ID, and a 16-byte Gen 4-encoded trainer name matching section 2. [V] layout, [G] meaning of the first u32.
- Gen 5 species numbers (494 onward) are stored directly in the species field, so the mod's Gen 5 Pokémon use this same format. [V]

### What this means for new features

- **Event unlocks** can use spare flag bits at +0x000. The full list of free bits is under "Free save space" below.
- **A level 26** fits the level byte with no layout change. [V]
- **More than 32 Hayley trades** would need more room than the 32 slots at +0x500. [V]
- **Brand-new data**, like a season setting, is safest in a separate file kept by the recomp. Adding a sixth section would need the game's loader changed, and every edit to savedata.bin needs the SHA-1 at the top redone. [G]

## Free save space (added 2026-12-18)

Where new features (event unlocks, milestone counters, extra trades) can keep their data in savedata.bin without changing its layout. Found by listing every call to the flag functions and every read or write of the main ranch block in the v20 main.dol, then checking the owner's save. The game rewrites the SHA-1 at the top of the file itself when it saves, so only edits made outside the game need it redone.

### Flag bits (+0x000 to +0x011)

The flag area is 18 bytes, so it holds bits 0–143. The level byte at +0x012 comes right after it. [V]

Flags are read by 0x8015b34c (test) and written by 0x8015b37c (set or clear). Two small helpers call the writer: 0x800ea818 sets a flag to 1 and 0x8027f8bc clears it. Every caller loads the flag number just before the call. [V]

Flags the game uses [V]:

| Flags | Used for |
|---|---|
| 0, 6–18, 28, 29, 34 | Group event unlocks, from the event table's +0x08 column |
| 1–5, 19–21, 23–27, 30–33, 75–77, 79, 89, 91–93 | Fixed flag numbers in CMain, the level-up and trade scenes, and the save routine 0x8015851c |
| 27 | Palette toy |
| 31, 32 | Special visitor (both needed) |
| 35–71 | A 37-entry rotation in 0x802d76d4: it sets one unused flag in the range at random, and once all 37 are set it clears them and sets flag 75. The count 37 is a constant at 0x8076ff08. [V] code, [G] what the 37 entries are |

Flags no code ever names [V for the code check, G that nothing else uses them]:

| Flags | How safe |
|---|---|
| **94–143** (50 bits) | Best choice. No code touches these bytes, and they are 0 in the owner's save. |
| 22, 78, 80–88, 90 (12 bits) | Also unused, but they sit among game flags, so a later find could claim one. |
| 72–74 | Unused, but they are where the 37-entry rotation would grow if a mod made that list longer. Leave them alone. |

### Bytes in the main ranch block

The block is nearly full. Every range from +0x000 to the end is claimed by some feature (see the table under "Section 0"). [V]

- **+0x028 to +0x02f (8 bytes)** is the only gap with no code access found. It is 0 in the owner's save. It's enough for two 32-bit counters or four 16-bit ones, for example milestone counters. [G]
- The photo list at +0x030 looks half empty, but CScreenShot clears all 1200 bytes every time it rebuilds the list, so anything stored there would be wiped. Not usable. [V]
- The blocks at +0x88c and +0x1230 are mostly zero in the owner's save, but the visitor and Mii code reads them as a whole (flag 31 gates it). Treat them as taken. [G]

### Other places

- **Hayley's finished-trades list** at +0x500 has 32 slots and the trade tables hold 22 trades (20 normal, 2 special; whether the special ones take a slot wasn't checked), so 10 to 12 new trades fit with no layout change. [V]
- **Section 4** (0x28 bytes at file offset 0x9998) is all zero, but its use wasn't traced. Don't use it. [G]
- **The zero padding** after section 4, up to 0x54000, is probably rebuilt from scratch every time the game saves, so data put there would be lost. Not checked at runtime. [G]

### Suggested plan

- Unlock states: flags 94–143.
- One or two small counters: +0x028 to +0x02f.
- Anything bigger (season state, long counters, per-Pokémon extras): a separate file kept by the recomp, as the holiday theme already does with its setting. This keeps savedata.bin loadable by the original game.
- Before relying on any of the above, set the flag or write the bytes with a test build, save, reload and check the value survived. [G until then]

## Flag plan sketch for the Gen 5 expansion (added 2026-12-18)

A proposal, not a finding: which free flags (see "Free save space") each part of the Gen 5 Expansion Handoff could use. It uses only the safe range 94–143 and keeps 13 bits in reserve.

| Flags | Count | Use |
|---|---|---|
| 94–119 | 26 | "Event seen", one per new event, in the order of the handoff: the 5 main Unova events (94–98), the 12 other Unova events (99–110), the 3 legendary events (111–113) and the 6 cross-generation events (114–119). The event log reads these. |
| 120–130 | 11 | "Trade done" for the new Hayley trades that don't fit in the finished-trades list (see below). |
| 131–143 | 13 | Reserve, for example "first Gen 5 Pokémon deposited" or a later event pack. |

What doesn't need a flag:

- **Level unlocks** (Decorations, Weather, Themes and the rest) come from the level byte at +0x012. Hayley's announcement for each one can use the "last level-up scene shown" byte at +0x013, the way the game already does.
- **Event unlocks** can check the level or the Pokémon on the ranch when the event is picked, so they don't need their own flags.
- **The Victini and Meloetta milestones** need a count, which goes in the spare bytes at +0x028 (one 32-bit count). If deposits should only count once per Pokémon, that list belongs in a separate file kept by the recomp.

Trades in detail:

- The finished-trades list at +0x500 has 32 slots. The current trades use 20 to 22 of them (the special ones weren't checked), so 10 to 12 are left.
- The first 11 new regular trades (by level) record themselves in the list, as the game already does.
- The other 9 regular trades, Victini and Meloetta use flags 120–130.
- Either way, more than 24 trade rows needs a code change in 0x800e8ed0 or 0x802888f0 (see "What adding a Hayley trade takes"). That same change can skip the trades whose flag is set.

## Music and night (added 2026-12-18)

### Night is a play-time timer, not the Wii clock [V]

- 0x802e921c runs once a frame from the ranch update (0x802ccc88). It works on the ranch object, the one the pointer at 0x8076eb78 (r13−8232) holds.
- Ranch object +0x12C (300) is the night flag. +0x130 (304) counts frames. +0x134 (308) counts nights.
- During the day the counter runs to **18000 frames** (5 minutes at 60 fps), then the flag is set to 1 and the counter resets. Night lasts **9000 frames** (2.5 minutes), then the flag goes back to 0. [V] for the numbers, [G] that the game runs at 60 fps.
- The flag isn't stored in the save, so every session starts in daytime. [G]
- At each switch, the function:
  - stops the actions of world objects that have bit 0x20 set (0x802c69c8) [G];
  - sends a message to world objects with bit 0x40 set (0x80211f6c, at nightfall) or bit 0x04 (0x801ed52c, at daybreak) [G]. The fences, clouds and stars have __day, __day2night, __night and __night2day animations, so these are most likely the objects that get it;
  - at nightfall, goes through each Pokémon and calls 0x802e94e0, which adds to a float at Pokémon +0x1A4 and checks it against two limits [G]. It may be a sleepiness value;
  - calls 0x802cbe90 to switch the music.
- The event picker uses the real clock for one thing only. At hh:59:50 it forces event 14 (the Clock). 0x802e3d1c compares minute 59 and 0x802e3d28 second 50 [V].

### Stage pieces with day and night versions [V]

- The table at 0x8052cd54 (read by 0x802d4424) lists the stage files: stage_tile_hilly.bsp, then 44-byte entries for stage_tile_hilly, stage_kumo (clouds) and stage_star.
  - +0x00 and +0x04: brres path
  - +0x0C and +0x10: an extra animation (kumo_kage or round)
  - +0x14, +0x18, +0x1C, +0x20: the __day, __day2night, __night and __night2day animation names
- A second list at 0x8052ce08 covers stage_fence_kui, stage_fence and stage_fence_transparency, each with the same four animations.
- **A season theme can follow the same pattern:** each season needs its own set of brres files, or textures swapped inside these ones. The day/night code only picks the animation by name, so a winter tile set with the same four animation names would work without touching that code. [G]

### Music [V]

- The pokemonfarm.brsar sound list (dumped with the analysis scripts' rsar.py):

  | Id | Name |
  |---|---|
  | 546 | SEQ_BGM (daytime ranch) |
  | 547 | SEQ_NIGHT |
  | 548 | SEQ_EVENT |
  | 552 | SEQ_OPENING |
  | 553 | BGM_DS_CONNECT |
  | 554 | SEQ_PARADE |
  | 556 | SEQ_DREAM |
  | 557 | SE_PURIN_SONG (Jigglypuff's song) |

  The mod has already added Gen 5 cries from id 567 (SE_PV494_GEN5 and on).
- 0x802cbe90 (and a copy at 0x802cbdc4 that reads the ranch object through the global pointer) picks 546 if the night flag is 0 and 547 if it isn't. If that track isn't already playing, it switches with a 90-frame fade. Afterwards it may also play sound 261 or 18. [V] for the pick, [G] for what the last part is for.
- Callers of 0x802cbe90 include:
  - the ranch setup (0x802ce23c);
  - the event picker (0x802e3b84);
  - the day/night timer;
  - DS-connect (0x802dd820);
  - 0x802d76d4 and 0x802da5f0, which also play SEQ_EVENT.

  So each event or screen restarts the right track for the time of day when it ends.
- Places that start other tracks:
  - Hayley's scene function (0x800e0bbc) plays SEQ_OPENING, SEQ_EVENT and SEQ_DREAM.
  - Parade: 0x801ff4fc
  - Jigglypuff's song: 0x8020b0f0
  - DS connect: 0x802dd820
- **For new music:**
  - A new track needs a new sequence or stream in the brsar.
  - A season track is easiest added in 0x802cbe90: choose between 546, 547 and a new id from a season setting. That one function covers every place that returns to ranch music. [G]

## Toys and items (added 2026-12-18)

### Item table at 0x8052ABC8 [V]

27 rows of 32 bytes, indexed by item id.

| Offset | Meaning |
|---|---|
| +0x00 | u8 item id, the same as the row number [V] |
| +0x04 | u32 flag, set for Bell, Cushion, Drum, Flag, Smell Ball, Vacuum and Poké Ball [G]: probably "held or carried" rather than placed on the ground |
| +0x08 | u32 message id: high half 9 = pokemonfarm.bmg, low half = message number. 0x9013F is message 319, "Spring Stand" [V] |
| +0x0C | pointer to the model name, for example item_spring [V] |
| +0x10 | float scale; −1.0 means default; Present uses 0.9 [G] |

| Id | Name | Id | Name | Id | Name |
|---|---|---|---|---|---|
| 1 | Poké Balloons | 10 | Fountain | 19 | Snowman |
| 2 | Slippery Peel (banana) | 11 | Ice Block | 20 | Round Rock |
| 3 | Poké Bell | 12 | Poké Microphone | 21 | Spin Ride |
| 4 | Bounce-Back Ball | 13 | Burst Ball | 22 | Spring Stand |
| 5 | Poké Rocket | 14 | Poké Palette | 23 | Attractor (vacuum) |
| 6 | Poké Cushion | 15 | Poké Pendulum | 24 | Challenger (wooden man) |
| 7 | Parade Drum | 16 | Pitfall | 25 | Toy Box (present) |
| 8 | Bonfire | 17 | Training Bag | 26 | Poké Ball |
| 9 | Leader Flag | 18 | Stinky Ball | | |

The game already ships a Snowman (19) and an Ice Block (11), so a winter theme has two fitting toys to start from.

### Which toys appear [V]

- The list at 0x8052E08C holds the 23 toys that can be put out on the ranch: everything except Ice Block, Toy Box and Poké Ball. The count is 23 (r2−27816).
- 0x802c8f4c builds the candidate list from it.
  - The Poké Palette (14) is only included when save flag 27 is set and the caller's third argument is 0. The two ranch callers pass 1, so as far as I can see the Palette is never put out at random. [V] for the check, [G] for the effect.
  - The list is shuffled with the game's random function (0x80517c48).
- **Toys per level** (0x8052E2B8, indexed by the level byte): levels 1–3 get 0, 4–7 get 1, 8–10 get 2, 11–14 get 3, 15–19 get 4, 20–24 get 5, level 25 gets 6. Those levels are counted from 1. [V] for the table, [G] that the index is the level.
- Callers: 0x802c7ddc and 0x802c8694 (they read the level byte from the object at ranch +0x1CC) and 0x802d87b8 (ranch load).

### For new toys

- A new toy needs:
  - a row in the item table (the table is followed by other data, so it would have to move or be rebuilt in the mod's code area);
  - a model in item.arc;
  - a message in pokemonfarm.bmg;
  - an entry in the 23-toy list, with the count at r2−27816 raised.
- How Pokémon play with each toy lives in the XA:: action classes (e.g. XA::funsui_asobu_pii plays with the fountain, XA::taihou_asobu_pii with the cannon). A new toy needs new behaviour code, so it's a large job. Re-skinning an existing toy is a small one. [G]
- A toy that should only appear in winter fits the same check the Palette uses (0x802c8f9c): test a flag before adding it to the list. [G]

## Pokémon on the ranch (added 2026-12-18)

### Ranch fence map per level [V]

- stage/FLT_LEVEL00.txt to FLT_LEVEL25.txt (ASH-packed in content 4) are UTF-16 text grids, 45 cells across and 50 rows down.
- Cell rows alternate with fence rows:
  - 外 = outside the ranch
  - 厩 = the barn
  - │ and ─ = fence pieces
  - 口 = a gate (the same spot at every level)
  - ● = a marker point (same spot at every level; [G] the ranch centre or the spot new Pokémon arrive)
- Open cells inside the fence grow with level: 8 at level 1, 50 at level 7, 98 at level 10, 242 at level 15, 544 at level 20, 1092 at level 25.
- FLT_LEVEL00 is the intro layout.
- Loaded from the path list at 0x8052CFE8 by:
  - 0x802bbee0 and 0x802bc198 (level-up);
  - 0x802cc218;
  - 0x802d87b8 (ranch load).

  CStage (0x80162a38, 0x80162ac4, 0x80162b50) turns the grid into CStage::Area and CStage::Door objects. [G] for which function does which.
- From level 20 the barn uses roof_20 instead of roof (0x802d88f0 compares level+1 with 20; names at 0x8052CCD8). [V]
- **A level 26 or more** needs a FLT_LEVEL26.txt, a 27th entry in the path list, and the level tables already noted.

### Putting the saved Pokémon into the world

- 0x802bf898 goes through the stored Pokémon list (save section 3). It applies a filter mode from the object at ranch +0x1CC, field +8: 1, 2 or 3 [G], probably the "show by trainer or species" choices. For each Pokémon it creates a CPii: 672 bytes, constructor 0x800e65bc, vtable 0x8057DE30. [V] for the creation, [G] for the filter meaning.
  - Callers: ranch setup 0x802ce23c, 0x802cb6c4 and 0x802e040c.
- 0x802c4f3c is called three times from 0x802bf898, and from other places. It compares values against 1000, which is the trainer ID on Hayley's gift Pokémon. [G] It may handle traded or gift Pokémon.
- 0x802c49a8 creates one more CPii only when save flags 31 **and** 32 are both set (neither is set in the owner's save). [V] for the check; [G] that it's a special visitor.
- How many Pokémon fit is the capacity table at 0x8052DFC4, already noted above.
- Wandering and play behaviour come from the XA:: action classes: XA::mainPii, XA::piiBasicMove (vtable 0x80590938), XA::piiAlign, plus about 80 named actions. They are C++ code, not data.
- **Not yet traced:** the exact rule for where each Pokémon is placed when the ranch loads. A runtime log showing the CPii's position after 0x802bf898 would settle it faster than reading it statically.

### For Gen 5 Pokémon on the ranch

- Gen 5 species already go into the saved list as they are (see the save section), so the world-building path above doesn't need changes for them. [G]
- They also need a model in pii.arc and a cry. The cries are already in the brsar from id 567. I haven't checked which Gen 5 models the v20 WAD's pii.arc holds. [G]

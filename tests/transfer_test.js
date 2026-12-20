// Checks the transfer rules against a real ranch save:
//   node tests/transfer_test.js <ranch_core.js> <data.js> <savedata.bin>
// The DS saves are built here to the layouts of each game, so no game files are needed for them.
const fs = require("fs"), path = require("path");
const [corePath, dataPath, ranchPath] = process.argv.slice(2).map(p => path.resolve(p));
const B = require(corePath);
const { G4TABLE, SPECIES } = new Function(fs.readFileSync(dataPath, "utf8") + "; return { G4TABLE, SPECIES };")();
B.init(G4TABLE, SPECIES);

const w16 = B._w16;
const w32 = (b, o, v) => { w16(b, o, v & 0xFFFF); w16(b, o + 2, v >>> 16); };
const same = (a, b) => a.length === b.length && a.every((x, i) => x === b[i]);
const openRanch = () => new B.RanchSave(fs.readFileSync(ranchPath));
const toG4 = c => G4TABLE.indexOf(c.charCodeAt(0));
let failed = 0;
const check = (name, ok) => { console.log(ok ? "ok    " : "FAILED", name); if (!ok) failed++; };

function pokemon(species, isGen5) {
  const d = Uint8Array.from(openRanch().list()[0].dec);
  w32(d, 0, 0x12345678); w16(d, 8, species); w16(d, 0xA, 0); w16(d, 0xC, 12345); w16(d, 0xE, 54321); w32(d, 0x10, 27000);
  d[0x40] = 0; d[0x5F] = isGen5 ? 21 : 12;
  w32(d, 0x38, 0x3FFFFFFF);
  for (const [at, text, size] of [[0x48, "TESTER", 11], [0x68, "TORCH", 8]])
    for (let i = 0; i < size; i++) w16(d, at + 2 * i, i >= text.length ? 0xFFFF : isGen5 ? text.charCodeAt(i) : toG4(text[i]));
  w16(d, 6, B.checksum(d));
  return d;
}

function gen5Save(kind) {
  const d = new Uint8Array(0x80000);
  const [table, length, check, backup] = kind === "BW" ? [0x23F00, 0x8C, 0x23F9A, 0x24000] : [0x25F00, 0x94, 0x25FA2, 0x26000];
  Array.from("TORCH\uFFFF").forEach((c, i) => w16(d, 0x19404 + 2 * i, c.charCodeAt(0)));
  w16(d, 0x19414, 12345); w16(d, 0x19416, 54321);
  for (let box = 0; box < 24; box++)
    for (let slot = 0; slot < 30; slot++) d.set(B.encrypt(new Uint8Array(0x88)), 0x400 + box * 0x1000 + slot * 0x88);
  w16(d, check, B.crc16(d, table, length));
  const save = new B.BWSave(d);
  for (let box = 0; box < 24; box++) save.fixBox(box);
  save.d.copyWithin(backup, 0, backup);
  return B.openDSSave(save.bytes());
}

function gen4Save(kind) {
  const [general, start, size, footer, trainer] = {
    HGSS: [0xF628, 0xF700, 0x12310, 0x10, 0x64], Pt: [0xCF2C, 0xCF2C, 0x121E4, 0x14, 0x68], DP: [0xC100, 0xC100, 0x121E0, 0x14, 0x64],
  }[kind];
  const d = new Uint8Array(0x80000);
  for (const [base, counter] of [[0, 5], [0x40000, 6]]) {
    Array.from("TORCH").forEach((c, i) => w16(d, base + trainer + 2 * i, toG4(c)));
    w16(d, base + trainer + 10, 0xFFFF); w16(d, base + trainer + 16, 12345); w16(d, base + trainer + 18, 54321);
    for (const [at, length] of [[base, general], [base + start, size]]) {
      w32(d, at + length - 20, counter); w32(d, at + length - 16, counter);
      w16(d, at + length - 2, B.crc16(d, at, length - footer));
    }
  }
  return B.openDSSave(d);
}

(async () => {
  check("the ranch save is intact", await openRanch().hashOk());
  for (const kind of ["DP", "Pt", "HGSS", "BW", "B2W2"]) {
    const isGen5 = kind.includes("W");
    const save = isGen5 ? gen5Save(kind) : gen4Save(kind);
    const original = pokemon(isGen5 ? 495 : 448, isGen5);
    save.put(4, 9, original);
    const game = B.openDSSave(save.bytes()), ranch = openRanch();
    const count = ranch.count, others = ranch.list();
    B.deposit(game, ranch, [{ box: 4, slot: 9 }]);
    const moved = new B.RanchSave(await ranch.bytes());
    check(`${kind}: recognised`, game.kind === kind);
    check(`${kind}: moved, not copied`, game.boxes().length === 0 && moved.count === count + 1);
    check(`${kind}: the trainer is known to the ranch`, moved.trainers().some(t => t.tid === 12345 && t.sid === 54321));
    check(`${kind}: everyone else is untouched`, others.every((p, i) => same(p.dec, moved.list()[i].dec) && same(p.extra, moved.list()[i].extra)));
    const back = B.openDSSave(game.bytes());
    B.withdraw(back, moved, [moved.count - 1]);
    check(`${kind}: comes back exactly`, back.boxes().length === 1 && same(back.boxes()[0].dec, original));
  }
  const ranch = openRanch(), black = gen5Save("BW");
  black.put(0, 0, pokemon(495, true));
  B.deposit(black, ranch, [{ box: 0, slot: 0 }]);
  const report = B.withdraw(gen4Save("Pt"), ranch, [ranch.count - 1]);
  check("a Gen 5 Pokémon can't go to Platinum", !!report[0].skipped && ranch.count === openRanch().count + 1);

  // Wanted Pokémon: the transfer marks the trainer as looked after by a Mii and hands over the
  // trainer and Pokédex records. A Gen 5 save's Pokédex is given in the Gen 4 layout, with #494-649
  // in bits after it for the Gen 5 game.
  const dexSave = gen5Save("BW");
  dexSave.d.set([0xFE, 0xCA, 0xEF, 0xBE], 0x21600);
  dexSave.d[0x21600 + 8 + 49] |= 1 << 2;                       // species 395 caught
  dexSave.d[0x21600 + 8 + 0x54 + 62] |= 1 << 4;                // species 501 seen (past 493)
  dexSave.d[0x21600 + 8 + 74] |= 1 << 7;                       // species 600 caught
  dexSave.put(0, 1, pokemon(495, true));
  const dexGame = B.openDSSave(dexSave.bytes()), dexRanch = openRanch();
  B.deposit(dexGame, dexRanch, [{ box: 0, slot: 1 }]);
  const link = B.prepareLink(dexGame, dexRanch);
  check("Wanted: the records are made", !!link && link.length === 388);
  check("Wanted: the trainer ID is in the record", !!link && link[16] === (12345 & 0xFF) && link[18] === (54321 & 0xFF));
  check("Wanted: caught Pokémon carry over", !!link && (link[32 + 4 + 49] & (1 << 2)) !== 0 && (link[32 + 68 + 49] & (1 << 2)) !== 0);
  check("Wanted: only the first 493 species", !!link && (link[32 + 68 + 62] & (1 << 4)) === 0);
  check("Wanted: Gen 5 caught Pokémon go in the Gen 5 bits", !!link && (link[348 + 13] & (1 << 2)) !== 0 && (link[368 + 13] & (1 << 2)) !== 0);
  check("Wanted: Gen 5 seen Pokémon go in the Gen 5 bits", !!link && (link[368] & (1 << 7)) !== 0 && (link[348] & (1 << 7)) === 0);
  check("Wanted: the Pokédex lets Hayley add Wanted Pokémon", !!link && link[32 + 312] !== 0);
  // Black and White: Hayley's picks follow what the trainer's own game has by their badges.
  const blackSave = gen5Save("BW");
  blackSave.d.set([0xFE, 0xCA, 0xEF, 0xBE], 0x21600);
  blackSave.d[0x19400 + 0x1F] = 21;                            // Black
  blackSave.put(0, 1, pokemon(495, true));
  const black0 = B.openDSSave(blackSave.bytes()), black0Ranch = openRanch();
  B.deposit(black0, black0Ranch, [{ box: 0, slot: 1 }]);
  const early = B.prepareLink(black0, black0Ranch);
  check("Black: the progress part is added", !!early && early.length === 388 + 650);
  check("Black: no badges, no story", !!early && early[26] === 0 && early[29] === 0);
  check("Black: Lillipup at once, Shinx never", !!early && early[388 + 506] === 0 && early[388 + 403] === 0xFF);
  check("Black: Haxorus needs 8 badges", !!early && early[388 + 612] === 8);
  check("Black: Pokémon from before Unova wait for the story", !!early && early[388 + 25] === 0xFF);
  blackSave.d[0x21204] = 0xFF;                                  // all 8 badges
  blackSave.d[0x21600 + 8 + 0x54 + ((28 - 1) >> 3)] |= 1 << ((28 - 1) & 7);   // has seen Sandslash
  const black8 = B.openDSSave(blackSave.bytes()), black8Ranch = openRanch();
  B.deposit(black8, black8Ranch, [{ box: 0, slot: 1 }]);
  const late = B.prepareLink(black8, black8Ranch);
  check("Black: 8 badges and a Pokémon from after the story count as past it", !!late && late[26] === 0xFF && late[29] === 0x20);
  check("Black: after the story, Sandslash can be asked for", !!late && late[388 + 28] === 10);
  check("Black: Pokémon not in Black are never asked for", !!late && late[388 + 403] === 0xFF && late[388 + 577] === 0xFF);
  const marked = new B.RanchSave(await dexRanch.bytes());
  check("Wanted: the ranch save is intact", await marked.hashOk());
  check("Wanted: an unknown trainer gets nothing", B.prepareLink(B.openDSSave(gen5Save("B2W2").bytes()), openRanch()) === null);
  process.exit(failed ? 1 : 0);
})();

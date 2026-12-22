// Makes the list of Hayley's 20 Gen 5 trades for the Gen 5 builder (ranchgen5/gen5_trades.json):
// what she gives at what level and held item, what she asks for, the ranch level each opens at, and
// each Pokemon's experience, ability and moves (the last four it learns by level up in Black/White
// at that level). The builder makes the Pokemon files from these on top of the player's own
// exchange.arc/special1.dat, so no game data is kept here.
// Needs: npm install @pkmn/dex @pkmn/data
// node tools/make_gen5_trades.js <transfer folder> > gen5_trades.json
const fs = require("fs");
const { Dex } = require("@pkmn/dex");
const { Generations } = require("@pkmn/data");
const [folder] = process.argv.slice(2);
const { SPECIES } = new Function(fs.readFileSync(`${folder}/data.js`, "utf8") + "; return { SPECIES };")();

// From the Gen 5 expansion plan, section 4.1. unlock: the ranch level it opens at (plan 4.1's
// suggested groups). They open one at a time, in this order.
const TRADES = [
  ["Snivy", 10, "Miracle Seed", "Petilil", 5],
  ["Tepig", 10, "Charcoal", "Darumaka", 5],
  ["Oshawott", 10, "Mystic Water", "Tympole", 5],
  ["Munna", 20, "Moon Stone", "Drowzee", 8],
  ["Audino", 30, "Soothe Bell", "Chansey", 8],
  ["Cottonee", 25, "Sun Stone", "Hoppip", 8],
  ["Minccino", 25, "Silk Scarf", "Skitty", 8],
  ["Deerling", 25, "Miracle Seed", "Stantler", 8],
  ["Joltik", 25, "Magnet", "Spinarak", 8],
  ["Emolga", 30, "Magnet", "Pachirisu", 12],
  ["Litwick", 30, "Dusk Stone", "Shuppet", 12],
  ["Cubchoo", 30, "Never-Melt Ice", "Teddiursa", 12],
  ["Rufflet", 35, "Sharp Beak", "Taillow", 12],
  ["Vullaby", 35, "Black Glasses", "Murkrow", 12],
  ["Mienfoo", 35, "Black Belt", "Meditite", 12],
  ["Tynamo", 30, "Magnet", "Chinchou", 12],
  ["Zorua", 20, "Black Glasses", "Poochyena", 18],
  ["Axew", 30, "Dragon Fang", "Bagon", 18],
  ["Larvesta", 40, "Silver Powder", "Slugma", 22],
  ["Deino", 40, "Dragon Fang", "Gible", 22],
];

// Items the Gen 5 battle data leaves out, with their Gen 4/5 item numbers.
const ITEMS_NOT_IN_BATTLE_DATA = { "Soothe Bell": { num: 218, name: "Soothe Bell" } };

(async () => {
  const g5 = new Generations(Dex).get(5);
  const growth = n => SPECIES.growth[n];
  const exp = (g, n) => {   // same formulas as ranch_core.js growthExp
    if (g === 1) return Math.floor(5 * n ** 3 / 4);
    if (g === 2) return n ** 3;
    if (g === 3) return Math.floor(4 * n ** 3 / 5);
    if (g === 4) return Math.max(0, Math.floor(6 * n ** 3 / 5) - 15 * n * n + 100 * n - 140);
    if (g === 5) return n < 50 ? Math.floor(n ** 3 * (100 - n) / 50) : Math.floor(n ** 3 * (150 - n) / 100);
    return n < 15 ? Math.floor(n ** 3 * (Math.floor((n + 1) / 3) + 24) / 50) : Math.floor(n ** 3 * (n + 14) / 50);
  };
  const out = [];
  for (const [i, [give, level, item, want, unlock]] of TRADES.entries()) {
    const sp = g5.species.get(give), wanted = g5.species.get(want), it = g5.items.get(item) || ITEMS_NOT_IN_BATTLE_DATA[item];
    if (!sp || !wanted || !it || it.num > 327) throw new Error(`bad row ${give}`);
    const learn = (await g5.learnsets.get(sp.id)).learnset;
    const byLevel = [];
    for (const [move, how] of Object.entries(learn))
      for (const h of how) {
        const m = /^5L(\d+)$/.exec(h);
        if (m && +m[1] <= level) byLevel.push([+m[1], g5.moves.get(move)]);
      }
    byLevel.sort((a, b) => a[0] - b[0] || a[1].num - b[1].num);
    const moves = [];
    for (const [, m] of byLevel) { const k = moves.findIndex(x => x.num === m.num); if (k >= 0) moves.splice(k, 1); moves.push(m); }
    const last4 = moves.slice(-4);
    const m = last4.map(x => [x.num, x.pp]);
    out.push({ number: i + 5, give: sp.num, giveName: sp.name, level, item: it.num, itemName: it.name,
      want: wanted.num, wantName: wanted.name, unlock, moves: last4.map(m => m.name),
      file: `special${i + 5}.dat`, exp: exp(growth(sp.num), level),
      ability: g5.abilities.get(sp.abilities[0]).num, genderless: sp.gender === "N",
      moveIds: m.map(x => x[0]), pp: m.map(x => x[1]) });
  }
  process.stdout.write(JSON.stringify(out, null, 1) + "\n");
})();

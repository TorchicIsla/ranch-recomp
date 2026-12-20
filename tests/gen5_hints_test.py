"""Checks the Wanted hints for #494-649 without any game files:
    python3 tests/gen5_hints_test.py <the app's src/main/python folder>
"""
import struct
import sys

sys.path.insert(0, sys.argv[1])
from ranchgen5 import gen5_hints as g  # noqa: E402

failed = 0


def check(name, ok):
    global failed
    print("ok    " if ok else "FAILED", name)
    failed += not ok


hints = g.load()
check("one hint for each of #494-649", [h["dex"] for h in hints] == list(range(494, 650)))
lines = g.new_lines(hints)
check("every line fits the hint box", all(len(l) <= 40 for t in lines for l in t.split("\n"))
      and all(t.count("\n") <= 2 for t in lines))
check("evolutions come from earlier Gen 5 Pokémon",
      all(494 <= h["from"] < h["dex"] for h in hints if "evolve" in h))
check("every item has a note line", all(h["item"] in g.ITEM_NOTES for h in hints if h.get("evolve") == "item"))
old = bytes(range(256)) * (g.OLD_ROWS * g.ROW // 256) + bytes(g.OLD_ROWS * g.ROW % 256)
table = g.build_table(old, hints)
check("the table has a row for every species and the Egg at 650", len(table) == 651 * g.ROW)
check("rows 0-493 and the Egg row are kept", table[:494 * g.ROW] == old[:494 * g.ROW]
      and table[650 * g.ROW:] == old[494 * g.ROW:])
words = [struct.unpack(">9I", table[s * g.ROW:(s + 1) * g.ROW]) for s in range(494, 650)]
check("every Gen 5 row has a hint line", all(w[0] >> 16 == g.FILE and w[0] & 0xFFFF for w in words))
check("new lines are numbered from 291", max(w[0] & 0xFFFF for w in words) < g.FIRST_NEW_LINE + len(lines))
place_rows = [w for w in words if w[0] == g.message(g.CAUGHT_AT)]
check("wild Pokémon get a place on the map", len(place_rows) > 100)
pins = g.build_pins(bytes(g.OLD_PINS * g.PIN), hints)
pin_ids = {struct.unpack(">I", pins[i:i + 4])[0] for i in range(0, len(pins), g.PIN)}
check("every place has a spot on the Unova map", all(w[1] in pin_ids for w in place_rows))
check("the spots are on the map picture", all(
    pins[i + 4] < 216 and pins[i + 5] < 168 for i in range(g.OLD_PINS * g.PIN, len(pins), g.PIN)))
code, entries = g.build_map_cave(0x80800000, 0x807F0000)
check("the map code is run from both lookups of the map", sorted(entries) == sorted(g.MAP_LOOKUPS))
sys.exit(1 if failed else 0)

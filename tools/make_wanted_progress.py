"""Prints the Wanted progress lines for Black and White that ranch_core.js keeps (UNOVA_WANTED).
    python3 tools/make_wanted_progress.py <folder of PokeAPI csv files>
The csv files come from PokeAPI's data/v2/csv at the version pinned in ranchgen5/pokeapi.py:
pokemon, pokemon_species, pokemon_evolution, evolution_triggers, encounters, encounter_slots,
encounter_methods, location_areas, locations.

One character per species #1-649: how many badges a player needs before the Pokemon can be had in
that game, "0"-"8"; "p" after the main story; "x" not at all. It is the earliest of the places it
lives in the wild (Super Rod: after the story, Surf: after the 6th badge) and, for an evolution,
the Pokemon it evolves from, later by level (the badges a player has when their Pokemon reach
that level, going by the gym leaders' strongest Pokemon), never by trade. Gifts, fossils, eggs,
in-game trades and one-off meetings (starters, legendaries) are left out, so those come out "x":
Hayley doesn't ask for them. Black and White keep every Pokemon from before Unova (#1-493) for after
the story, so those are "p" at the earliest.
"""
import collections
import csv
import pathlib
import sys

VERSIONS = {"black": 17, "white": 18}
# The badges a player has when a place opens, in story order. Places opened after the story: 9.
PLACE = {
    "nuvema-town": 0, "unova-route-1": 0, "unova-route-2": 0, "striaton-city": 0,
    "dreamyard": 1, "unova-route-3": 1, "wellspring-cave": 1, "nacrene-city": 1,
    "pinwheel-forest": 2, "castelia-city": 2,
    "unova-route-4": 3, "desert-resort": 3, "relic-castle": 3,
    "unova-route-5": 4, "driftveil-drawbridge": 4, "driftveil-city": 4, "cold-storage": 4,
    "unova-route-16": 4, "lostlorn-forest": 4,
    "unova-route-6": 5, "chargestone-cave": 5, "mistralton-city": 5,
    "unova-route-7": 6, "celestial-tower": 6, "twist-mountain": 6, "mistralton-cave": 6,
    "icirrus-city": 7, "moor-of-icirrus": 7, "dragonspiral-tower": 7, "unova-route-8": 7,
    "unova-route-9": 7, "challengers-cave": 7,
    "unova-route-10": 8, "unova-victory-road": 8,
}
POST_STORY = 9
SURF_BADGES = 6
# Methods that need the Super Rod (after the story) or Surf.
ROD = {"super-rod", "super-rod-spots"}
NOT_WILD = {"gift", "gift-egg", "npc-trade", "static"}
SURF = {"surf", "surf-spots"}
# The level of each gym leader's strongest Pokemon in Black and White, in order.
GYM_ACES = [14, 20, 23, 27, 31, 35, 39, 43]
POST_STORY_LEVEL = 51


def rows(folder, name):
    with open(pathlib.Path(folder) / f"{name}.csv", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def level_badges(level):
    if level >= POST_STORY_LEVEL:
        return POST_STORY
    return sum(1 for ace in GYM_ACES if ace < level)


def main(folder):
    species_of = {int(r["id"]): int(r["species_id"]) for r in rows(folder, "pokemon")}
    place_of = {int(r["id"]): int(r["location_id"]) for r in rows(folder, "location_areas")}
    location = {int(r["id"]): r["identifier"] for r in rows(folder, "locations")}
    method_of_slot = {}
    methods = {int(r["id"]): r["identifier"] for r in rows(folder, "encounter_methods")}
    for r in rows(folder, "encounter_slots"):
        method_of_slot[int(r["id"])] = methods[int(r["encounter_method_id"])]
    parent = {int(r["id"]): int(r["evolves_from_species_id"])
              for r in rows(folder, "pokemon_species") if r["evolves_from_species_id"]}
    triggers = {int(r["id"]): r["identifier"] for r in rows(folder, "evolution_triggers")}
    how = collections.defaultdict(list)
    for r in rows(folder, "pokemon_evolution"):
        how[int(r["evolved_species_id"])].append((triggers[int(r["evolution_trigger_id"])],
                                                  int(r["minimum_level"] or 0)))

    for game, version in VERSIONS.items():
        best = {}
        unknown = set()
        for r in rows(folder, "encounters"):
            if int(r["version_id"]) != version:
                continue
            s = species_of[int(r["pokemon_id"])]
            if s > 649:
                continue
            name = location[place_of[int(r["location_area_id"])]]
            if name not in PLACE:
                unknown.add(name)
            badges = PLACE.get(name, POST_STORY)
            method = method_of_slot[int(r["encounter_slot_id"])]
            if method in NOT_WILD:
                continue
            if method in ROD:
                badges = POST_STORY
            elif method in SURF:
                badges = max(badges, SURF_BADGES)
            best[s] = min(best.get(s, POST_STORY), badges)

        def need(s, seen=()):
            ways = [best[s]] if s in best else []
            if s not in parent or s in seen:
                return min(ways) if ways else None
            for trigger, level in how[s] or [("other", 0)]:
                if trigger == "trade":
                    continue
                base = need(parent[s], seen + (s,))
                if base is not None:
                    ways.append(max(base, level_badges(level)))
            return min(ways) if ways else None

        line = ""
        for s in range(1, 650):
            n = need(s)
            if n is not None and s <= 493:
                n = max(n, POST_STORY)
            line += "x" if n is None else "p" if n >= POST_STORY else str(n)
        print(f"{game}: {line}")
        counts = collections.Counter(line)
        print(f"  {dict(sorted(counts.items()))}  places counted as after the story: {sorted(unknown)}",
              file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv[1])

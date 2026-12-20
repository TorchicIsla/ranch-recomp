"""Writes gen5_hints.json, the Wanted Pokémon hints for #494-649 that the Gen 5 builder adds.

    python3 tools/make_gen5_hints.py <folder of PokeAPI csv files> <gen5_hints.json>

The csv files come from PokeAPI's data/v2/csv at the version pinned in ranchgen5/pokeapi.py:
pokemon_species, pokemon_species_names, pokemon_evolution, evolution_triggers, item_names,
pokemon, encounters, encounter_slots, encounter_methods, location_areas, location_names.

Each hint is one of: a place in Black/White where it lives in the wild (Black 2/White 2 when it
isn't in the first pair), shown on the Unova map with how to find it as a note; an evolution the
game already has a line for (by level, with an item, by trade, by friendship); or a new line for
gifts, fossils and story Pokémon. A few Pokémon that come from gifts, fossils or story events get a line
written here. Where it's only in one version, a note says which.
"""
import collections
import csv
import json
import pathlib
import sys
import textwrap

BW, B2W2 = (17, 18), (21, 22)
VERSION_NAMES = {17: "Black", 18: "White", 21: "Black 2", 22: "White 2"}
GEN5 = range(494, 650)
WIDTH, LINES = 38, 3      # the game's own hint lines run to about 40 characters
STONES = {"Fire Stone", "Water Stone", "Thunder Stone", "Leaf Stone", "Moon Stone", "Sun Stone",
          "Shiny Stone", "Dusk Stone", "Dawn Stone"}

# Wild methods first, from the most ordinary; the rest only when there is no wild one.
METHODS = ["walk", "surf", "super-rod", "dark-grass", "grass-spots", "cave-spots", "surf-spots",
           "super-rod-spots", "bridge-spots", "hidden-grotto", "static", "gift", "gift-egg",
           "npc-trade"]
WILD = set(METHODS[:10])
LINE = {
    "walk": "Find it {on} {place}.",
    "surf": "Find it by surfing {on} {place}.",
    "super-rod": "Fish with the Super Rod {on} {place}.",
    "dark-grass": "Find it in dark grass {on} {place}.",
    "grass-spots": "Look in rustling grass {on} {place}.",
    "cave-spots": "Look in dust clouds {on} {place}.",
    "surf-spots": "Look in rippling water {on} {place}.",
    "super-rod-spots": "Fish in rippling water {on} {place}.",
    "bridge-spots": "Look in bird shadows {on} {place}.",
    "hidden-grotto": "Find it in a Hidden Grotto {on} {place}.",
    "static": "You can meet it {on} {place}.",
    "gift": "You can get it {on} {place}.",
    "gift-egg": "You can get its Egg {on} {place}.",
    "npc-trade": "Trade for it {on} {place}.",
}
# The note under the place for wild Pokémon (walking needs none).
HOW = {"walk": None, "surf": "On the water (Surf)", "super-rod": "Fishing: (Super Rod)",
       "dark-grass": "Dark grass", "grass-spots": "Rustling grass", "cave-spots": "Dust clouds",
       "surf-spots": "Rippling water", "super-rod-spots": "Fishing in rippling water",
       "bridge-spots": "Bird shadows", "hidden-grotto": "Hidden Grotto"}
# Written by hand: starters, fossils, event and story Pokémon, and roaming legendaries.
TEXT = {
    494: "Meet it in Liberty Garden with the\nLiberty Pass from an event.",
    495: "Choose it as your first Pokémon\nfrom Prof. Juniper in Nuvema Town.",
    498: "Choose it as your first Pokémon\nfrom Prof. Juniper in Nuvema Town.",
    501: "Choose it as your first Pokémon\nfrom Prof. Juniper in Nuvema Town.",
    564: "Restore a Cover Fossil at the\nmuseum in Nacrene City.",
    566: "Restore a Plume Fossil at the\nmuseum in Nacrene City.",
    570: "A man in Castelia City gives it if\nyou bring an event CELEBI.",
    636: "Get its Egg from a man on Route 18.",
    641: "It roams around Unova in\nPokémon Black.",
    642: "It roams around Unova in\nPokémon White.",
    643: "You meet it in N's Castle in\nPokémon Black.",
    644: "You meet it in N's Castle in\nPokémon White.",
    645: "Bring TORNADUS and THUNDURUS to\nthe Abundant Shrine.",
}
NOTE = {641: "Black only", 642: "White only", 643: "Black only", 644: "White only"}
UNKNOWN = (647, 648, 649)   # event-only; the game's "How to catch it is unknown." line


def rows(folder, name):
    with open(pathlib.Path(folder) / f"{name}.csv", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def wrap(text):
    lines = textwrap.wrap(text, WIDTH)
    if len(lines) > LINES:
        raise ValueError(f"hint too long: {text}")
    return "\n".join(lines)


def preposition(place):
    return "on" if place.startswith(("Route ", "Victory Road")) or place.endswith(("Bridge", "bridge")) else "in"


def main(folder, out):
    species = {int(r["id"]): r for r in rows(folder, "pokemon_species")}
    triggers = {r["id"]: r["identifier"] for r in rows(folder, "evolution_triggers")}
    items = {r["item_id"]: r["name"] for r in rows(folder, "item_names") if r["local_language_id"] == "9"}
    evolutions = collections.defaultdict(list)
    for r in rows(folder, "pokemon_evolution"):
        evolutions[int(r["evolved_species_id"])].append(r)
    methods = {r["id"]: r["identifier"] for r in rows(folder, "encounter_methods")}
    slots = {r["id"]: methods[r["encounter_method_id"]] for r in rows(folder, "encounter_slots")}
    area_place = {r["id"]: r["location_id"] for r in rows(folder, "location_areas")}
    place_names = {r["location_id"]: r["name"] for r in rows(folder, "location_names")
                   if r["local_language_id"] == "9"}
    pokemon = {int(r["id"]): int(r["species_id"]) for r in rows(folder, "pokemon")}
    found = collections.defaultdict(list)          # species -> (version, method, level, place)
    for r in rows(folder, "encounters"):
        version, dex = int(r["version_id"]), pokemon.get(int(r["pokemon_id"]))
        if version in BW + B2W2 and dex in GEN5:
            method = slots[r["encounter_slot_id"]]
            if method in LINE:
                found[dex].append((version, method, int(r["min_level"]),
                                   place_names[area_place[r["location_area_id"]]]))

    def where(dex, versions, allowed):
        options = [f for f in found[dex] if f[0] in versions and f[1] in allowed]
        if not options:
            return None
        best = min(options, key=lambda f: (METHODS.index(f[1]), f[2], f[3]))
        have = sorted({f[0] for f in found[dex] if f[0] in versions})
        note = f"{VERSION_NAMES[have[0]]} only" if len(have) == 1 else None
        place = best[3]
        if best[1] in WILD:     # shown on the Unova map, with how to find it as a note
            hint = {"place": place}
            if HOW[best[1]]:
                hint["how"] = HOW[best[1]]
            return hint, note
        text = LINE[best[1]].format(on=preposition(place), place=place)
        if len(text) > 30:      # keep the place's name together on the second line
            head = LINE[best[1]].split(" {place}")[0].format(on=preposition(place))
            text = f"{head}\n{place}."
        return {"text": text}, note

    hints = []
    for dex in GEN5:
        hint, note = None, NOTE.get(dex)
        if dex in UNKNOWN:
            hint = {"unknown": True}
        elif dex in TEXT:
            hint = {"text": TEXT[dex]}
        if hint is None:
            wild = where(dex, BW, WILD)
            if wild:
                hint, note = wild
        if hint is None and species[dex]["evolves_from_species_id"]:
            r = next(r for r in evolutions[dex] if r["version_group_id"] == "11")
            trigger, base = triggers[r["evolution_trigger_id"]], int(species[dex]["evolves_from_species_id"])
            if trigger == "level-up" and r["minimum_happiness"]:
                hint = {"evolve": "friendship", "from": base}
            elif trigger == "level-up":
                hint = {"evolve": "level", "from": base, "level": int(r["minimum_level"])}
            elif trigger == "use-item":
                item = items[r["trigger_item_id"]]
                if item not in STONES:
                    raise ValueError(f"#{dex}: no line for the item {item}")
                hint = {"evolve": "item", "from": base, "item": item}
            elif trigger == "trade" and r["trade_species_id"]:
                other = species[int(r["trade_species_id"])]["identifier"].upper()
                hint = {"text": wrap(f"Trade {species[base]['identifier'].upper()} for a {other}.")}
            elif trigger == "trade":
                hint = {"evolve": "trade", "from": base}
        if hint is None:
            hint, note = where(dex, BW, set(METHODS)) or where(dex, B2W2, set(METHODS)) or (None, None)
        if hint is None:
            raise ValueError(f"#{dex}: no hint")
        entry = {"dex": dex, **hint}
        if note:
            entry["note"] = note
        hints.append(entry)
    pathlib.Path(out).write_text(json.dumps(hints, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])

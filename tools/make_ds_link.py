#!/usr/bin/env python3
"""Builds RanchDebug/ds_link.bin for the DS link test from a Gen 4 DS save.

The file holds the two records the ranch keeps from a DS link (see TECHNICAL_NOTES, "Where the DS
link keeps its data"): a 32-byte trainer record and the 316-byte Pokedex record. The Pokedex record
is copied from the save as it is. The trainer record is a guess: the first 28 bytes of the save's
trainer data (name, ID, money, gender, language, badges), then the game version and the progress
flags, which the test is meant to confirm.

Usage: make_ds_link.py SAVE [--out ds_link.bin] [--version N] [--flags N] [--pokedex-byte N]
Saves from Diamond, Pearl, Platinum, HeartGold and SoulSilver are read. The save isn't changed.
"""
import argparse
import struct
import sys

DSV_FOOTER = 0x7A
PART = 0x40000
# General block size, footer size, trainer data and Pokedex offsets in the general block.
# Layout from PKHeX; the Pokedex offset is checked against the block's magic number below.
KINDS = {
    "HGSS": dict(name="HeartGold/SoulSilver", size=0xF628, footer=0x10, trainer=0x64, dex=0x12B8, version=7),
    "Pt": dict(name="Platinum", size=0xCF2C, footer=0x14, trainer=0x68, dex=0x1328, version=12),
    "DP": dict(name="Diamond/Pearl", size=0xC100, footer=0x14, trainer=0x64, dex=0x12DC, version=10),
}
DEX_MAGIC = b"\xfe\xca\xef\xbe"
TRAINER_SIZE = 32
POKEDEX_SIZE = 316


def crc16(data):
    top, bot = 0xFF, 0xFF
    for byte in data:
        x = byte ^ top
        x ^= x >> 4
        top = (bot ^ (x >> 3) ^ (x << 4)) & 0xFF
        bot = (x ^ (x << 5)) & 0xFF
    return (top << 8) | bot


def newer(data, at):
    """0 if the first partition's counters are newer, 1 if the second's are."""
    def cmp(a, b):
        if a == 0xFFFFFFFF and b != 0xFFFFFFFE:
            return 1
        if b == 0xFFFFFFFF and a != 0xFFFFFFFE:
            return 0
        return 0 if a > b else 1 if a < b else 2
    u32 = lambda o: struct.unpack_from("<I", data, o)[0]
    r = cmp(u32(at), u32(at + PART))
    if r != 2:
        return r
    return 1 if cmp(u32(at + 4), u32(at + PART + 4)) == 1 else 0


def open_general(data):
    for kind, k in KINDS.items():
        def ok(start):
            block = data[start:start + k["size"]]
            return crc16(block[:-k["footer"]]) == struct.unpack_from("<H", block, k["size"] - 2)[0]
        valid = [ok(0), ok(PART)]
        if not any(valid):
            continue
        if valid[0] != valid[1]:
            start = 0 if valid[0] else PART
        else:
            start = PART if newer(data, k["size"] - 0x14) else 0
        return kind, k, start
    return None


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("save")
    p.add_argument("--out", default="ds_link.bin")
    p.add_argument("--version", type=int, help="game version byte at +28 (DP 10/11, Pt 12, HG 7, SS 8)")
    p.add_argument("--flags", type=lambda v: int(v, 0), default=0,
                   help="progress flags byte at +29 (0x20 and 0x40 are the two the ranch reads)")
    p.add_argument("--pokedex-byte", type=lambda v: int(v, 0),
                   help="override the Pokedex record's byte at +312 (when set, the ranch adds no Wanted Pokemon)")
    a = p.parse_args()

    data = open(a.save, "rb").read()
    if len(data) == 0x80000 + DSV_FOOTER:
        data = data[:0x80000]
    if len(data) != 0x80000:
        sys.exit(f"{a.save}: {len(data)} bytes, expected a 512 KB Gen 4 save")
    found = open_general(data)
    if not found:
        sys.exit(f"{a.save}: not a Diamond, Pearl, Platinum, HeartGold or SoulSilver save")
    kind, k, g0 = found

    dex_at = g0 + k["dex"]
    if data[dex_at:dex_at + 4] != DEX_MAGIC:
        hits = [i for i in range(g0, g0 + k["size"] - 4, 4) if data[i:i + 4] == DEX_MAGIC]
        sys.exit(f"Pokedex magic not at general+0x{k['dex']:X}; found at "
                 + (", ".join(f"general+0x{h - g0:X}" for h in hits) or "no offset"))
    pokedex = bytearray(data[dex_at:dex_at + POKEDEX_SIZE])
    if a.pokedex_byte is not None:
        pokedex[312] = a.pokedex_byte & 0xFF

    t = g0 + k["trainer"]
    trainer = bytearray(data[t:t + 28]) + bytes([
        (a.version if a.version is not None else k["version"]) & 0xFF, a.flags & 0xFF, 0, 0])
    assert len(trainer) == TRAINER_SIZE

    open(a.out, "wb").write(bytes(trainer) + bytes(pokedex))
    count = lambda bits: sum(bin(b).count("1") for b in bits)
    tid, sid = struct.unpack_from("<HH", trainer, 16)
    print(f"{k['name']} save, partition {g0 // PART}")
    print(f"trainer ID {tid}, secret ID {sid}, badges byte 0x{trainer[26]:02X} ({count(trainer[26:27])}), "
          f"version {trainer[28]}, flags 0x{trainer[29]:02X}")
    print(f"Pokedex: {count(pokedex[4:68])} caught, {count(pokedex[68:132])} seen, byte +312 = {pokedex[312]}")
    print(f"wrote {a.out} ({len(trainer) + len(pokedex)} bytes)")


if __name__ == "__main__":
    main()

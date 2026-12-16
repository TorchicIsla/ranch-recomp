#!/usr/bin/env python3
"""Speeds up DolRecomp's generated C: optimize_generated.py <generated dir> <output dir>

- Game calls and returns become real ones, not trips back through the host.
- Hot floating-point and memory helpers are inlined (see recomp_fast.h).
- Cache maintenance loops stay inside the recompiled code.
- Entry points nothing can reach are dropped (see entry_points.py).
"""
import pathlib
import re
import shutil
import struct
import sys

import entry_points

HELPERS = ["fadds", "fsubs", "fmuls", "fcmp", "frsp", "ps_add_op", "ps_sub_op", "ps_mul_op",
           "ps_muls0", "ps_muls1", "ps_madd_op", "ps_madds0", "ps_madds1", "ps_sum0"]
RENAMES = {f"ppc_{h}": f"rf_{h}" for h in HELPERS}
RENAMES |= {f"mem_{k}{n}": f"rf_{k}{n}" for k in ("read", "write") for n in (8, 16, 32, 64)}
RENAMES |= {"ppc_psq_load_inline": "rf_psq_load", "ppc_psq_store_inline": "rf_psq_store",
            "dolrecomp_f32_from_bits": "rf_from_single", "ppc_mftb": "rf_mftb"}
RENAME = re.compile(r"\b(" + "|".join(sorted(RENAMES, key=len, reverse=True)) + r")\(")

CACHE_OPS = {54, 86, 470}  # dcbst, dcbf, dcbi


def main():
    source, output = map(pathlib.Path, sys.argv[1:3])
    files = sorted((source / "chunks").glob("*.c"))
    chunks = []  # (start, function name) in address order, as in the module's chunk table
    for path in files:
        start = int(re.search(r"^void func_([0-9A-F]{8})\(CPUState", path.read_text(), re.M)[1], 16)
        chunks.append((start, path))
    chunks.sort()
    starts = [c[0] for c in chunks]

    # The main code section is one evenly spaced run of chunks.
    size = max(set(b - a for a, b in zip(starts, starts[1:])),
               key=[b - a for a, b in zip(starts, starts[1:])].count)
    first = last = None
    best = 0
    i = 0
    while i < len(starts):
        j = i
        while j + 1 < len(starts) and starts[j + 1] - starts[j] == size:
            j += 1
        if j - i > best:
            first, last, best = i, j, j - i
        i = j + 1

    def chunk_of(address):
        if starts[first] <= address < starts[last] + size:
            return first + (address - starts[first]) // size
        return None

    idle, idle_load = find_idle_loop(source / "main.dol")
    entries = entry_points.find_in_dol(source / "main.dol") | set(starts)
    for _, path in chunks:
        entries |= entry_points.find_in_code(path.read_text())

    counts = dict(direct=0, indirect=0, returns=0, cache=0, entries=0, removed=0,
                  calls=0)
    counts["indirect calls"] = 0
    (output / "chunks").mkdir(parents=True, exist_ok=True)
    for number, (start, path) in enumerate(chunks):
        original = path.read_text()
        length = entry_points.length(original)
        text = entry_points.trim(original, entries, counts, start)

        # Loop helpers come first in the file and have their own labels, so only the main
        # function's calls can be real calls.
        main_at = re.search(r"^void func_", text, re.M).start()
        helpers, text = text[:main_at], text[main_at:]
        labels = set(re.findall(r"^label_([0-9A-F]{8}):", text, re.M))

        def call(match):
            indent, back, target = match[1], match[2], match[3]
            if back not in labels:
                return match[0]
            head = f"{indent}ctx->lr = 0x{back}u;\n{indent}ctx->pc = {target};\n{indent}"
            if target == "target":
                counts["indirect calls"] += 1
                return head + f"RF_CALL_PC({number}, 0x{back}u, label_{back});\n"
            index = chunk_of(int(target[2:10], 16))
            if index is None:
                return match[0]
            counts["calls"] += 1
            return (head + f"RF_CALL({number}, {index}, func_{starts[index]:08X}, 0x{back}u, "
                    f"label_{back});\n")

        text = re.sub(r"( +)ctx->lr = 0x([0-9A-F]{8})u;\n +ctx->pc = (target|0x[0-9A-F]{8}u);\n"
                      r" +return;\n", call, text)
        text = helpers + text

        def direct(match):
            target = chunk_of(int(match[2], 16))
            # Leaving because the budget ran out: jumping on would fail the same check.
            out_of_budget = match.string[max(0, match.start() - 20):match.start()].endswith("BUDGET) {\n")
            if target is None or out_of_budget:
                return match[0]
            counts["direct"] += 1
            return (f"{match[1]}ctx->pc = 0x{match[2]}u;\n{match[1]}"
                    f"RF_CHAIN({target}, func_{starts[target]:08X});\n")

        # Only branches end in "pc = X; return;" inside braces. Anything after a fallback
        # instruction or an exception keeps its plain return.
        text = re.sub(r"( +)ctx->pc = 0x([0-9A-F]{8})u;\n +return;\n(?= +\})", direct, text)

        def indirect(match):
            counts["indirect"] += 1
            return f"{match[1]}ctx->pc = target;\n{match[1]}RF_CHAIN_PC();\n"

        text = re.sub(r"( +)ctx->pc = target;\n +return;\n", indirect, text)

        # blr: a jump table beats the original's search through every possible return point.
        marker = f"\nreturn_dispatch_{start:08X}:\n"
        if marker in text:
            counts["returns"] += 1
            head, tail = text.split(marker)
            rest = tail[re.search(r"\n    \}\n", tail).end():]
            end = start + size
            text = (head + marker + "    if (!RF_IN_BUDGET(ctx)) return;\n"
                    f"    if (ctx->pc - 0x{start:08X}u < {length}u) "
                    "goto rf_entry;\n    if (rf_depth) return;\n    RF_CHAIN_PC();\n" + rest)

        def cache(match):
            raw, pc = int(match[1], 16), int(match[2], 16)
            if raw >> 26 != 31 or (raw >> 1) & 0x3FF not in CACHE_OPS:
                return match[0]
            label = f"label_{pc + 4:08X}"
            if f"\n{label}:" not in text:
                return match[0]
            counts["cache"] += 1
            return (f"    ppc_fallback_instruction(ctx, 0x{match[1]}u, 0x{match[2]}u);\n"
                    f"    if (ctx->pc == 0x{pc + 4:08X}u && RF_IN_BUDGET(ctx)) goto {label};\n"
                    "    return;\n")

        text = re.sub(r"    ppc_fallback_instruction\(ctx, 0x([0-9A-F]{8})u, 0x([0-9A-F]{8})u\);\n"
                      r"    return;\n", cache, text)
        if start <= idle < start + length:
            register13 = struct.unpack(">h", idle_load)[0]
            spin = f"\nlabel_{idle:08X}:\n"
            assert text.count(spin + f"    loop_{idle:08X}(ctx);\n") == 1
            text = text.replace(
                spin + f"    loop_", spin + f"    /* Nothing to do: let the host skip ahead. */\n"
                f"    if (mem_read32(ctx, ctx->gpr[13] + (u32)({register13})) == 0) {{\n"
                f"        ctx->pc = 0x{idle:08X}u;\n        return;\n    }}\n    loop_")

        text = RENAME.sub(lambda m: RENAMES[m[1]] + "(", text)
        (output / "chunks" / path.name).write_text(text)

    header = (source / "generated.h").read_text()
    settings = (f"\n#define RF_TEXT_START 0x{starts[first]:08X}u\n#define RF_CHUNK_BYTES {size}u\n"
                f"#define RF_TEXT_FIRST_CHUNK {first}u\n#define RF_TEXT_CHUNKS {last - first + 1}u\n"
                '#include "recomp_fast.h"\n')
    at = header.rindex("#endif")
    (output / "generated.h").write_text(header[:at] + settings + header[at:])
    table = ['#include "generated.h"', "",
             '__attribute__((visibility("default"))) '
             f"unsigned char staticrecomp_chunk_ready[{len(chunks)}];",
             "void (*const rf_chunk_table[])(CPUState*) = {"]
    table += [f"    func_{s:08X}," for s in starts[first:last + 1]] + ["};", ""]
    table += ['__attribute__((visibility("default")))',
              f"const unsigned staticrecomp_idle_pc = 0x{idle:08X}u;", ""]
    shutil.copy(pathlib.Path(__file__).with_name("recomp_fast_slow.c"),
                output / "chunks" / "recomp_fast_slow.c")
    (output / "chunks" / "recomp_fast_table.c").write_text("\n".join(table).replace(
        '"generated.h"', '"../generated.h"'))
    for name in ("generated_smc.txt", "main.dol"):
        if (source / name).exists():
            shutil.copy(source / name, output / name)
    shutil.copy(pathlib.Path(__file__).with_name("recomp_fast.h"), output / "recomp_fast.h")
    print(f"{len(chunks)} chunks, {size} bytes each from 0x{starts[first]:08X}; "
          + ", ".join(f"{v} {k}" for k, v in counts.items()) + f"; idle loop 0x{idle:08X}")


def find_idle_loop(dol):
    """Finds the scheduler's idle loop, which spins until an interrupt makes a thread ready:

        bl OSEnableInterrupts;  lwz r0, x(r13);  cmpwi r0, 0;  beq -8
        bl OSDisableInterrupts; lwz r0, x(r13);  cmpwi r0, 0;  beq -28

    Returns its address and x, or 0 unless there's exactly one."""
    data = dol.read_bytes()
    header = struct.unpack(">57I", data[:0xE4])
    is_call = lambda word: word & 0xFC000003 == 0x48000001
    found = []
    for s in range(7):
        offset, address, length = header[s], header[18 + s], header[36 + s]
        for i in range(4, length - 28, 4):
            w = struct.unpack_from(">8I", data, offset + i - 4)
            if (is_call(w[0]) and w[1] >> 16 == 0x800D and w[2] == 0x2C000000
                    and w[3] == 0x4182FFF8 and is_call(w[4]) and w[5] == w[1]
                    and w[6] == 0x2C000000 and w[7] == 0x4182FFE4):
                found.append((address + i, struct.pack(">I", w[1])[2:]))
    return found[0] if len(found) == 1 else (0, b"")


if __name__ == "__main__":
    main()

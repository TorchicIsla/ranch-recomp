"""Works out which instructions the game can really jump to, and drops the other entry points.

DolRecomp lets the game enter at every instruction, which blocks nearly all optimization and makes
the code many times larger. Entering anywhere else still works: rf_step in recomp_fast_slow.c runs
single instructions until it reaches an entry point."""
import re
import struct

CASE = re.compile(r"^    case 0x([0-9A-F]{8})u: goto label_\1;\n", re.M)
LABEL = re.compile(r"label_([0-9A-F]{8}):$")
FP_CHECK = re.compile(r"    if \(!ppc_fp_available_inline\(ctx, 0x([0-9A-F]{8})u\)\) return;$")
STOP = re.compile(r"ctx->pc (?:= 0x([0-9A-F]{8})u;\n +(?:return|goto)|== 0x([0-9A-F]{8})u\))")
PC_NOTE = re.compile(r"((?:^|\n)label_([0-9A-F]{8}):\n(?:    ctx->downcount -= \d+;\n)?)"
                     r"    ctx->pc = 0x[0-9A-F]{8}u;\n")
TABLE = re.compile(r"(^void func_[0-9A-F]{8}\(CPUState\* ctx\) \{\n)    switch \(ctx->pc\) \{\n"
                   r"((?:    case .*\n)+)    default: return;\n", re.M)
FALLBACK = re.compile(r"ppc_fallback_instruction\(ctx, 0x[0-9A-F]{8}u, 0x([0-9A-F]{8})u\)")


def sections_of(dol):
    data = dol.read_bytes()
    h = struct.unpack(">57I", data[:0xE4])
    return [(h[18 + s], s < 7, struct.unpack_from(f">{h[36 + s] // 4}I", data, h[s]))
            for s in range(18) if h[36 + s]]


def find_in_dol(dol):
    """Branch targets, return points, the instruction after an unconditional branch (functions and
    switch cases), and code addresses stored as data or built with lis/addi."""
    sections = sections_of(dol)
    code = [(a, a + 4 * len(words)) for a, is_code, words in sections if is_code]
    in_code = lambda x: x % 4 == 0 and any(a <= x < b for a, b in code)
    found = set()
    for address, is_code, words in sections:
        found.update(w for w in words if in_code(w))
        if not is_code:
            continue
        for i, w in enumerate(words):
            pc, op, xo = address + 4 * i, w >> 26, (w >> 1) & 0x3FF
            if op in (16, 18):
                top, mask = (0x8000, 0xFFFC) if op == 16 else (0x2000000, 0x3FFFFFC)
                found.add(((w & mask) - ((w & top) << 1) + (0 if w & 2 else pc)) & 0xFFFFFFFF)
                if op == 18 or w & 1:
                    found.add(pc + 4)
            elif op == 17 or (op == 19 and xo in (16, 50, 528)) or (op == 31 and xo == 146):
                found.add(pc + 4)  # sc, blr, rfi, bctr, mtmsr
            elif op == 15 and not (w >> 16) & 31:
                register, high = (w >> 21) & 31, (w & 0xFFFF) << 16
                for low in words[i + 1:i + 12]:
                    if low >> 26 == 14 and (low >> 16) & 31 == register:
                        found.add((high + (low & 0xFFFF) - ((low & 0x8000) << 1)) & 0xFFFFFFFF)
                    elif low >> 26 == 24 and (low >> 21) & 31 == register:
                        found.add(high | (low & 0xFFFF))
    return {x for x in found if in_code(x)}


def find_in_code(text):
    """Addresses the generated code itself can stop at."""
    return ({int(a or b, 16) for a, b in STOP.findall(text)}
            | {int(x, 16) + 4 for x in FALLBACK.findall(text)})


def trim(text, entries, counts, start):
    # Every way out of a chunk sets pc itself, so keeping it current in between is wasted work.
    text = PC_NOTE.sub(r"\1", text)
    jumps = {int(x, 16) for x in re.findall(r"goto label_([0-9A-F]{8});", CASE.sub("", text))}
    # First pass: which floating-point checks are still needed. One is enough until something
    # could turn floating point off. Its instruction is retried afterwards, so it's an entry too.
    needed, known = set(), False
    for line in text.split("\n"):
        label, check = LABEL.match(line), FP_CHECK.match(line)
        if label:
            if int(label[1], 16) in entries or int(label[1], 16) in jumps:
                known = False
        elif check:
            if not known:
                needed.add(int(check[1], 16))
            known = True
        elif "ppc_fallback_instruction" in line or "msr" in line or line[:1] in ("}", "v", "s"):
            known = False
    entries = entries | needed

    out = []
    for line in text.split("\n"):
        label, check = LABEL.match(line), FP_CHECK.match(line)
        if label and int(label[1], 16) not in entries and int(label[1], 16) not in jumps:
            continue
        if check and int(check[1], 16) not in needed:
            continue
        out.append(line)
    text = "\n".join(out)

    def case(match):
        kept = int(match[1], 16) in entries
        counts["entries" if kept else "removed"] += 1
        # Numbered by instruction, so the compiler builds a direct jump table and not a search.
        return (f"    case {(int(match[1], 16) - start) // 4}: goto label_{match[1]};\n"
                if kept else "")

    def table(match):
        return (f"{match[1]}rf_entry:\n    switch ((ctx->pc - 0x{start:08X}u) >> 2) {{\n"
                + CASE.sub(case, match[2]) + "    default: rf_step(ctx); return;\n")

    return TABLE.sub(table, text, count=1)


def length(text):
    """Bytes of game code in a chunk."""
    return 4 * len(CASE.findall(TABLE.search(text)[2]))

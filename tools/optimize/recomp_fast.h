/* Faster versions of the runtime helpers the generated code leans on most.
 *
 * Register and memory results are bit-identical to the originals: every unusual case (NaN,
 * rounding ties, denormals) is handed to the original function. The one difference is that
 * arithmetic no longer records result flags in FPSCR, which Dolphin's own JIT also skips. */
#ifndef RECOMP_FAST_H
#define RECOMP_FAST_H

#define RF_INLINE static inline __attribute__((always_inline, unused))
#define RF_LIKELY(x) __builtin_expect(!!(x), 1)
#define RF_UNLIKELY(x) __builtin_expect(!!(x), 0)

/* ---- Jumping straight from one chunk to another ---------------------------------------- */

/* Set by the host while a chunk matches guest memory. Zero means "go through the host". */
extern unsigned char staticrecomp_chunk_ready[];

#define RF_IN_BUDGET(ctx) ((ctx)->downcount + (ctx)->cycle_budget > 0)
#define RF_TAIL __attribute__((musttail)) return
#define RF_CHAIN(index, function)                                                   \
    do {                                                                            \
        if (RF_LIKELY(RF_IN_BUDGET(ctx) && staticrecomp_chunk_ready[index]))        \
            RF_TAIL function(ctx);                                                  \
        return;                                                                     \
    } while (0)

extern void (*const rf_chunk_table[])(CPUState*);
#define RF_CHAIN_PC()                                                               \
    do {                                                                            \
        const u32 rf_index = (ctx->pc - RF_TEXT_START) / RF_CHUNK_BYTES;            \
        if (RF_LIKELY(rf_index < RF_TEXT_CHUNKS && RF_IN_BUDGET(ctx) &&             \
                      staticrecomp_chunk_ready[RF_TEXT_FIRST_CHUNK + rf_index]))    \
            RF_TAIL rf_chunk_table[rf_index](ctx);                                  \
        return;                                                                     \
    } while (0)

/* Game calls are real calls, so the processor can predict where they return to. All game state is
 * in ctx, so it's always safe to give up and return: the host carries on from ctx->pc. A callee
 * that stops early, say because time ran out, leaves pc somewhere else and everything unwinds. */
#define RF_MAX_DEPTH 64
extern unsigned rf_depth;
#define RF_AFTER_CALL(self, return_pc, label)                                       \
    do {                                                                            \
        rf_depth--;                                                                 \
        if (RF_LIKELY(ctx->pc == return_pc && staticrecomp_chunk_ready[self]))      \
            goto label;                                                             \
        return;                                                                     \
    } while (0)
#define RF_CALL(self, index, function, return_pc, label)                            \
    do {                                                                            \
        if (RF_UNLIKELY(!RF_IN_BUDGET(ctx) || !staticrecomp_chunk_ready[index]))    \
            return;                                                                 \
        if (RF_UNLIKELY(rf_depth >= RF_MAX_DEPTH)) RF_TAIL function(ctx);           \
        rf_depth++;                                                                 \
        function(ctx);                                                              \
        RF_AFTER_CALL(self, return_pc, label);                                      \
    } while (0)
#define RF_CALL_PC(self, return_pc, label)                                          \
    do {                                                                            \
        const u32 rf_index = (ctx->pc - RF_TEXT_START) / RF_CHUNK_BYTES;            \
        if (RF_UNLIKELY(rf_index >= RF_TEXT_CHUNKS || !RF_IN_BUDGET(ctx) ||         \
                        !staticrecomp_chunk_ready[RF_TEXT_FIRST_CHUNK + rf_index])) \
            return;                                                                 \
        if (RF_UNLIKELY(rf_depth >= RF_MAX_DEPTH)) RF_TAIL rf_chunk_table[rf_index](ctx); \
        rf_depth++;                                                                 \
        rf_chunk_table[rf_index](ctx);                                              \
        RF_AFTER_CALL(self, return_pc, label);                                      \
    } while (0)

/* Loops run until the host's next event is due, not for a fixed number of cycles. */
#undef DOLRECOMP_C_LOOP_CYCLE_BUDGET
#define DOLRECOMP_C_LOOP_CYCLE_BUDGET (ctx->cycle_budget)

/* The host only updates the time base when it's told about elapsed cycles, so add the rest. */
RF_INLINE u32 rf_mftb(CPUState* cpu, u16 tbr, u32 cia) {
    const u64 at_last_update = cpu->timebase;
    cpu->timebase += (u64)(-cpu->downcount) / 12u;
    const u32 value = ppc_mftb(cpu, tbr, cia);
    cpu->timebase = at_last_update;
    return value;
}

/* Only reachable instructions have an entry point. Anything else, such as a resume point after an
 * interrupt, is run one instruction at a time until it reaches one. */
void rf_step(CPUState* ctx);

/* Rare cases live out of line so the common path stays small. */
#define RF_COLD __attribute__((cold, noinline))

/* ---- Memory ---------------------------------------------------------------------------- */

#define RF_MEM1_SIZE 0x01800000u
#define RF_MEM2_SIZE 0x04000000u

RF_INLINE u8* rf_ram(CPUState* cpu, u32 ea, u32 size) {
    const u32 address = ea & ~0x40000000u;
    if (address - 0x80000000u <= RF_MEM1_SIZE - size) return cpu->ram + (address - 0x80000000u);
    if (address - 0x90000000u <= RF_MEM2_SIZE - size) return cpu->exram + (address - 0x90000000u);
    return 0;
}
RF_INLINE void rf_clear_reservation(CPUState* cpu, u32 ea) {
    if (RF_UNLIKELY(cpu->reserve_valid) &&
        (((cpu->reserve_addr ^ ea) & ~0x40000000u) & ~31u) == 0)
        cpu->reserve_valid = false;
}
#define RF_ACCESS(bits, type, swap)                                                  \
    RF_COLD type rf_slow_read##bits(CPUState* cpu, u32 ea);                          \
    RF_COLD void rf_slow_write##bits(CPUState* cpu, u32 ea, type value);             \
    RF_INLINE type rf_read##bits(CPUState* cpu, u32 ea) {                            \
        const u8* p = rf_ram(cpu, ea, bits / 8);                                     \
        if (RF_UNLIKELY(!p)) return rf_slow_read##bits(cpu, ea);                     \
        type v;                                                                      \
        memcpy(&v, p, sizeof(v));                                                    \
        return swap(v);                                                              \
    }                                                                                \
    RF_INLINE void rf_write##bits(CPUState* cpu, u32 ea, type value) {               \
        u8* p = rf_ram(cpu, ea, bits / 8);                                           \
        if (RF_UNLIKELY(!p)) { rf_slow_write##bits(cpu, ea, value); return; }        \
        rf_clear_reservation(cpu, ea);                                               \
        const type v = swap(value);                                                  \
        memcpy(p, &v, sizeof(v));                                                    \
    }
#define RF_SAME(v) (v)
RF_ACCESS(8, u8, RF_SAME)
RF_ACCESS(16, u16, __builtin_bswap16)
RF_ACCESS(32, u32, __builtin_bswap32)
RF_ACCESS(64, u64, __builtin_bswap64)

/* ---- Floating point -------------------------------------------------------------------- */

RF_INLINE u64 rf_bits(f64 v) { u64 b; memcpy(&b, &v, 8); return b; }
RF_INLINE f64 rf_f64(u64 b) { f64 v; memcpy(&v, &b, 8); return v; }

RF_COLD f64 rf_slow_from_single(u32 bits);
/* Single to double, as a load does it. */
RF_INLINE f64 rf_from_single(u32 bits) {
    const u32 exponent = bits & 0x7F800000u;
    if (RF_LIKELY((exponent != 0 && exponent != 0x7F800000u) || (bits << 1) == 0)) {
        f32 v;
        memcpy(&v, &bits, 4);
        return (f64)v;
    }
    return rf_slow_from_single(bits);
}
RF_COLD f32 rf_slow_round(const CPUState* cpu, f64 v);
/* Double to single, flushing denormals when the game asked for that. */
RF_INLINE f32 rf_round(const CPUState* cpu, f64 v) {
    /* Plain zero is common and needs no special care. */
    if (RF_UNLIKELY(__builtin_fabs(v) < 0x1p-126 && v != 0.0)) return rf_slow_round(cpu, v);
    return (f32)v;
}
RF_INLINE int rf_is_denormal(f64 v) {
    const u64 b = rf_bits(v) & 0x7FFFFFFFFFFFFFFFull;
    return b - 1 < 0x000FFFFFFFFFFFFFull;
}
/* The multiplier's second operand only has 25 bits. Not for denormals. */
RF_INLINE f64 rf_force25(f64 v) {
    const u64 b = rf_bits(v);
    return rf_f64((b & 0xFFFFFFFFF8000000ull) + (b & 0x8000000ull));
}
RF_INLINE int rf_nan(f64 v) { return __builtin_isnan(v); }
#define RF_ODD(v) RF_UNLIKELY(rf_nan(v))
#define RF_SET(d, p0, p1) do { cpu->fpr[d] = (f64)(p0); cpu->ps1[d] = (f64)(p1); } while (0)

#define RF_ARITH_S(name, op)                                                         \
    RF_INLINE void rf_##name(CPUState* cpu, u8 d, u8 a, u8 b) {                      \
        const f64 r = cpu->fpr[a] op cpu->fpr[b];                                    \
        if (RF_ODD(r)) { ppc_##name(cpu, d, a, b); return; }                         \
        const f32 s = rf_round(cpu, r);                                              \
        RF_SET(d, s, s);                                                             \
    }
RF_ARITH_S(fadds, +)
RF_ARITH_S(fsubs, -)
RF_INLINE void rf_fmuls(CPUState* cpu, u8 d, u8 a, u8 c) {
    const f64 vc = cpu->fpr[c];
    const f64 r = cpu->fpr[a] * rf_force25(vc);
    if (RF_ODD(r) || RF_UNLIKELY(rf_is_denormal(vc))) { ppc_fmuls(cpu, d, a, c); return; }
    const f32 s = rf_round(cpu, r);
    RF_SET(d, s, s);
}
RF_INLINE void rf_fcmp(CPUState* cpu, u8 crfd, f64 a, f64 b, bool ordered) {
    if (RF_UNLIKELY(__builtin_isunordered(a, b))) { ppc_fcmp(cpu, crfd, a, b, ordered); return; }
    const u32 compare = a < b ? 8u : a > b ? 4u : 2u;
    const u32 shift = 4u * (7u - crfd);
    cpu->fpscr = (cpu->fpscr & ~(0xFu << 12)) | (compare << 12);
    cpu->cr = (cpu->cr & ~(0xFu << shift)) | (compare << shift);
}
RF_INLINE void rf_frsp(CPUState* cpu, u8 d, u8 b) {
    const f64 v = cpu->fpr[b];
    if (RF_ODD(v)) { ppc_frsp(cpu, d, b); return; }
    const f32 s = rf_round(cpu, v);
    RF_SET(d, s, s);
}

#define RF_ARITH_PS(name, op)                                                        \
    RF_INLINE void rf_##name(CPUState* cpu, u8 d, u8 a, u8 b) {                      \
        const f64 r0 = cpu->fpr[a] op cpu->fpr[b], r1 = cpu->ps1[a] op cpu->ps1[b];  \
        if (RF_ODD(r0) || RF_ODD(r1)) { ppc_##name(cpu, d, a, b); return; }          \
        const f32 s0 = rf_round(cpu, r0), s1 = rf_round(cpu, r1);                    \
        RF_SET(d, s0, s1);                                                           \
    }
RF_ARITH_PS(ps_add_op, +)
RF_ARITH_PS(ps_sub_op, -)

#define RF_MUL_PS(name, C0, C1)                                                      \
    RF_INLINE void rf_##name(CPUState* cpu, u8 d, u8 a, u8 c) {                      \
        const f64 c0 = C0, c1 = C1;                                                  \
        const f64 r0 = cpu->fpr[a] * rf_force25(c0), r1 = cpu->ps1[a] * rf_force25(c1); \
        if (RF_ODD(r0) || RF_ODD(r1) ||                                              \
            RF_UNLIKELY(rf_is_denormal(c0) || rf_is_denormal(c1))) {                 \
            ppc_##name(cpu, d, a, c);                                                \
            return;                                                                  \
        }                                                                            \
        const f32 s0 = rf_round(cpu, r0), s1 = rf_round(cpu, r1);                    \
        RF_SET(d, s0, s1);                                                           \
    }
RF_MUL_PS(ps_mul_op, cpu->fpr[c], cpu->ps1[c])
RF_MUL_PS(ps_muls0, cpu->fpr[c], cpu->fpr[c])
RF_MUL_PS(ps_muls1, cpu->ps1[c], cpu->ps1[c])

/* A fused result exactly halfway between two singles needs the original's extra rounding step. */
RF_INLINE int rf_is_tie(f64 v) { return (rf_bits(v) & 0x1FFFFFFFull) == 0x10000000ull; }
RF_INLINE int rf_madd_odd(f64 r, f64 c) {
    return rf_nan(r) || rf_is_tie(r) || rf_is_denormal(c);
}
RF_INLINE void rf_ps_madd_op(CPUState* cpu, u8 d, u8 a, u8 c, u8 b, bool sub, bool neg) {
    const f64 c0 = cpu->fpr[c], c1 = cpu->ps1[c], b0 = cpu->fpr[b], b1 = cpu->ps1[b];
    const f64 r0 = __builtin_fma(cpu->fpr[a], rf_force25(c0), sub ? -b0 : b0);
    const f64 r1 = __builtin_fma(cpu->ps1[a], rf_force25(c1), sub ? -b1 : b1);
    if (RF_UNLIKELY(rf_madd_odd(r0, c0) || rf_madd_odd(r1, c1))) {
        ppc_ps_madd_op(cpu, d, a, c, b, sub, neg);
        return;
    }
    const f32 s0 = rf_round(cpu, r0), s1 = rf_round(cpu, r1);
    RF_SET(d, neg ? -s0 : s0, neg ? -s1 : s1);
}
#define RF_MADDS_PS(name, C)                                                         \
    RF_INLINE void rf_##name(CPUState* cpu, u8 d, u8 a, u8 c, u8 b) {                \
        const f64 k = C;                                                             \
        const f64 r0 = __builtin_fma(cpu->fpr[a], rf_force25(k), cpu->fpr[b]);       \
        const f64 r1 = __builtin_fma(cpu->ps1[a], rf_force25(k), cpu->ps1[b]);       \
        if (RF_UNLIKELY(rf_madd_odd(r0, k) || rf_madd_odd(r1, k))) {                 \
            ppc_##name(cpu, d, a, c, b);                                             \
            return;                                                                  \
        }                                                                            \
        const f32 s0 = rf_round(cpu, r0), s1 = rf_round(cpu, r1);                    \
        RF_SET(d, s0, s1);                                                           \
    }
RF_MADDS_PS(ps_madds0, cpu->fpr[c])
RF_MADDS_PS(ps_madds1, cpu->ps1[c])
RF_INLINE void rf_ps_sum0(CPUState* cpu, u8 d, u8 a, u8 c, u8 b) {
    const f64 r = cpu->fpr[a] + cpu->ps1[b], keep = cpu->ps1[c];
    if (RF_ODD(r) || RF_ODD(keep)) { ppc_ps_sum0(cpu, d, a, c, b); return; }
    const f32 s0 = rf_round(cpu, r), s1 = rf_round(cpu, keep);
    RF_SET(d, s0, s1);
}

/* Paired loads and stores of plain floats, which is nearly all of them. */
RF_INLINE bool rf_psq_load(CPUState* cpu, u8 d, u32 ea, bool w, u8 q, bool indexed, u32 cia) {
    if (RF_LIKELY(((cpu->gqr[q & 7u] >> 16) & 7u) == 0u &&
                  (indexed || (cpu->hid2 & PPC_HID2_LSQE)))) {
        cpu->fpr[d] = rf_from_single(rf_read32(cpu, ea));
        cpu->ps1[d] = w ? 1.0 : rf_from_single(rf_read32(cpu, ea + 4u));
        return true;
    }
    return ppc_psq_load(cpu, d, ea, w, q, indexed, cia);
}
RF_INLINE bool rf_psq_store(CPUState* cpu, u8 s, u32 ea, bool w, u8 q, bool indexed, u32 cia) {
    if (RF_LIKELY((cpu->gqr[q & 7u] & 7u) == 0u && (indexed || (cpu->hid2 & PPC_HID2_LSQE)))) {
        rf_write32(cpu, ea, convert_to_single_ftz(rf_bits(cpu->fpr[s])));
        if (!w) rf_write32(cpu, ea + 4u, convert_to_single_ftz(rf_bits(cpu->ps1[s])));
        return true;
    }
    return ppc_psq_store(cpu, s, ea, w, q, indexed, cia);
}

#endif /* RECOMP_FAST_H */

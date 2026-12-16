/* The rare cases behind recomp_fast.h. */
#include "../generated.h"

unsigned rf_depth;

#define RF_SLOW(bits, type)                                                            \
    type rf_slow_read##bits(CPUState* cpu, u32 ea) { return mem_read##bits(cpu, ea); } \
    void rf_slow_write##bits(CPUState* cpu, u32 ea, type value) {                      \
        mem_write##bits(cpu, ea, value);                                               \
    }
RF_SLOW(8, u8)
RF_SLOW(16, u16)
RF_SLOW(32, u32)
RF_SLOW(64, u64)

f64 rf_slow_from_single(u32 bits) { return dolrecomp_f32_from_bits(bits); }

f32 rf_slow_round(const CPUState* cpu, f64 v) {
    if (cpu->fpscr & 4u) return rf_bits(v) >> 63 ? -0.0f : 0.0f;
    return (f32)v;
}

#ifdef RF_STATS
#include <stdio.h>
static unsigned long steps, hits[24];
static u32 at[24];
__attribute__((destructor)) static void report(void) {
    fprintf(stderr, "\n[bench] single steps: %lu\n", steps);
    for (int i = 0; i < 24; i++)
        if (hits[i]) fprintf(stderr, "[bench]   %08x %lu\n", at[i], hits[i]);
}
#endif

void rf_step(CPUState* ctx) {
    const u32 pc = ctx->pc;
    const u32 offset = pc - 0x80000000u;
    if ((pc & 3u) || offset > RF_MEM1_SIZE - 4u) return;
#ifdef RF_STATS
    steps++;
    for (int i = 0; i < 24; i++)
        if (at[i] == pc || !hits[i]) { at[i] = pc; hits[i]++; break; }
#endif
    u32 raw;
    memcpy(&raw, ctx->ram + offset, 4);
    ppc_fallback_instruction(ctx, __builtin_bswap32(raw), pc);
}

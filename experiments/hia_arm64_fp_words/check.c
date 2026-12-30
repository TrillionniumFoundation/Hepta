// Copyright 2026 TrillionniumFoundation
// SPDX-License-Identifier: Apache-2.0
// Freestanding AAPCS64 test driver. Static inputs reside in a read-only segment.
typedef unsigned long u64;
typedef unsigned char u8;
extern unsigned hia_residual85_f64_alpha1_v1(const u8 *, u64, u8 *, u64);
__asm__(".pushsection .rodata\n.balign 16\nvectors:\n.incbin \"cases.bin\"\nvectors_end:\n.popsection\n");
extern const u8 vectors[], vectors_end[];
static u8 output[64 + 64 + 512 * 1440 + 64] __attribute__((aligned(64)));

static u64 le(const u8 *p, unsigned n) {
    u64 value = 0;
    for (unsigned i = 0; i < n; ++i) value |= ((u64)p[i]) << (8 * i);
    return value;
}

static void done(u64 result) __attribute__((noreturn));
static void done(u64 result) {
    register u64 status __asm__("x0") = result;
    register u64 number __asm__("x8") = 93;
    __asm__ volatile("svc #0" :: "r"(status), "r"(number) : "memory");
    __builtin_unreachable();
}

static void state(u64 control, u64 flags) {
    __asm__ volatile("msr fpcr, %0\nmsr fpsr, %1" :: "r"(control), "r"(flags) : "memory");
}

static void verify_state(u64 control, u64 flags, u64 failure) {
    u64 observed, status;
    __asm__ volatile("mrs %0, fpcr\nmrs %1, fpsr" : "=r"(observed), "=r"(status) :: "memory");
    if (control != observed || flags != status) done(failure);
}

void _start(void) {
    const u8 *p = vectors;
    u64 n = le(p,4);
    p += 4;
    if (n != 20) done(10);
    for (u64 item = 0; item < n; ++item) {
        if ((u64)vectors_end - (u64)p < 24) done(11);
        u64 len = le(p,8), cap = le(p + 8,8), status = le(p + 16,8);
        p += 24;
        if (len > 760 + 736 * 512 || cap > sizeof(output) - 128 ||
            len + cap > (u64)vectors_end - (u64)p) done(12);
        for (u64 mode = 0; mode < 16; ++mode) {
            const u64 control = (mode & 7) << 22;
            const u64 flags = (mode & 8) ? 0x08000005 : 0;
            for (u64 j = 0; j < cap + 128; ++j) output[j] = 0xa5;
            state(control,flags);
            verify_state(control,flags,13);
            unsigned rc = hia_residual85_f64_alpha1_v1(p,len,output+64,cap);
            verify_state(control,flags,14);
            if (rc != status) done(20 + item);
            for (u64 j = 0; j < cap; ++j)
                if (output[64+j] != p[len+j]) done(50 + item);
            for (u64 j = 0; j < 64; ++j)
                if (output[j] != 0xa5 || output[64+cap+j] != 0xa5) done(80 + item);
        }
        p += len + cap;
    }
    if (p != vectors_end) done(15);
    done(0);
}

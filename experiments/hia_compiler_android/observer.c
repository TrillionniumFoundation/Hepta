/* No libc. The existing platform assembly supplies _start and observe_leaf. */
#if !defined(__linux__) || !defined(__aarch64__) || !defined(__LP64__)
#error "Requires little-endian AArch64 Android/Linux"
#endif
#include "hia_linux_proc_maps.h"
typedef __UINT8_TYPE__ byte;
typedef __UINT32_TYPE__ u32;
typedef __UINT64_TYPE__ u64;
typedef __SIZE_TYPE__ size_t;
typedef u64 (*entry)(const byte *, u64, byte *, u64, byte *, u64);
extern u64 f0(const byte *, u64, byte *, u64, byte *, u64);
struct context { u64 function, arguments[6], observation[16]; };
_Static_assert(sizeof(struct context) == 184, "observer ABI");
struct context *observer_context;
extern void observe_leaf(struct context *);

static long sys(long number, long a, long b, long c) {
    register long x0 __asm__("x0") = a;
    register long x1 __asm__("x1") = b;
    register long x2 __asm__("x2") = c;
    register long x3 __asm__("x3") = 0;
    register long x8 __asm__("x8") = number;
    __asm__ volatile("svc #0" : "+r"(x0) : "r"(x1), "r"(x2), "r"(x3), "r"(x8) : "memory", "cc");
    return x0;
}
static _Noreturn void finish(long code) {
    sys(94, code, 0, 0);
    __builtin_trap();
}
#define CHECK(x, code) do { if (!(x)) finish(code); } while (0)
static void limits(void) {
    const u64 bounds[][3] = {{0, 20, 20}, {3, 8388608, 8388608}, {4, 0, 0}};
    for (int i = 0; i < 3; ++i)
        CHECK(!sys(261, 0, bounds[i][0], (long)&bounds[i][1]), 60);
}
static void io(int write, void *addr, u64 length) {
    unsigned retries = 0;
    while (length) {
        long count = sys(write ? 64 : 63, write, (long)addr, length);
        if (count == -4 && ++retries <= 8) continue;
        CHECK(count > 0 && (u64)count <= length, 61);
        addr = (byte *)addr + count;
        length -= (u64)count;
    }
}
static u64 now(void) {
    long time[2];
    CHECK(!sys(113, 1, (long)time, 0), 62);
    return 1000000000ull * time[0] + time[1];
}
void *memset(void *target, int value, size_t length) {
    volatile byte *p = target;
    while (length--) *p++ = (byte)value;
    return target;
}
static int same(const byte *p, byte value, u64 length) {
    for (u64 i = 0; i < length; ++i) if (p[i] != value) return 0;
    return 1;
}
static char mappings[131072];
static void code(u64 address, size_t length) {
    long fd = sys(56, -100, (long)"/proc/self/maps", 02000000);
    CHECK(fd >= 0, 63);
    size_t used = 0;
    for (;;) {
        CHECK(used < sizeof(mappings), 64);
        long n = sys(63, fd, (long)(mappings + used), sizeof(mappings) - used);
        CHECK(n >= 0 && (size_t)n <= sizeof(mappings)-used, 65);
        if (!n) break;
        used += n;
    }
    struct hia_proc_mapping m;
    CHECK(!sys(57, fd, 0, 0) && hia_proc_maps_rx_private(mappings, used, address, length, &m), 66);
    io(1, (void *)address, length);
}
static u64 invoke(entry fn, const byte *data, u64 len, byte *out, u64 cap, byte *area, u64 size) {
    struct context c = {(u64)fn, {(u64)data, len, (u64)out, cap, (u64)area, size}, {0}};
    observe_leaf(&c);
    u64 *v = c.observation;
    CHECK(v[1] == v[2] && !(v[1] & 15) && v[14] == v[15], 67);
    for (u64 reg = 19; reg <= 29; ++reg)
        CHECK(v[reg - 16] == (0x13579bdf24680000ull | reg), 68);
    return v[0];
}
enum { MAX = 1048576 };
#if DISPATCH_TOOL || JSON_TOOL
static void word(byte *p, u64 n) {
    for (unsigned i = 0; i < 8; ++i) p[i] = (byte)(n >> (i*8));
}
#endif
static byte original[MAX], input[MAX+64], output[MAX+64], workspace[MAX+64];
_Noreturn void abort(void) {
    finish(86);
}
static void readback(void) {
    code((u64)f0 - OFFSET, BYTES);
}
static int intact(const byte *p, u64 offset, u64 n) {
    return same(p, 0xc5, offset) && same(p+offset+n, 0xc5, MAX+64-offset-n);
}
int observer_main(void) {
    limits();
    u32 count = 0;
    io(0, &count, sizeof(count));
    CHECK(count > 0 && count <= 64, 69);
    readback();
    for (unsigned r = 0; r < count; ++r) {
        u32 frame[6] = {0};
        io(0, frame, sizeof(frame));
        u32 n = frame[0], cap = frame[1], size = frame[2];
        CHECK(n <= MAX && cap <= MAX && size <= MAX && frame[3] <= 255, 70);
        CHECK(frame[4] <= 2 && frame[5] <= 2 && (DISPATCH_TOOL || frame[5] == 0)
              && (DISPATCH_TOOL || JSON_TOOL || frame[4] == 0), 75);
        io(0, original, n);
        unsigned a = 1+(r&7), b = 1+((r+3)&7), c = 1+((r+5)&7);
        memset(input, 0xc5, sizeof(input));
        memset(output, 0xc5, sizeof(output));
        memset(output+b, 0xa5, cap);
        memset(workspace, 0xc5, sizeof(workspace));
        memset(workspace+c, frame[3], size);
#if DISPATCH_TOOL || JSON_TOOL
        CHECK(size >= 64, 76);
        word(workspace+c+40, frame[4]);
#if JSON_TOOL
        word(workspace+c+48, MAX);
        word(workspace+c+56, 128);
#else
        word(workspace+c, frame[5]);
#endif
#endif
        for (u32 i = 0; i < n; ++i) input[a+i] = original[i];
        u64 start = now();
        u64 result = invoke(f0, input+a, n, output+b, cap, workspace+c, size);
        u64 end = now();
        CHECK(end > start && (result <= cap || (result >= 0xfffffffbu && result <= 0xffffffffu)), 71);
        CHECK(intact(input, a, n) && intact(workspace, c, size) && intact(output, b, cap), 72);
        for (u32 i = 0; i < n; ++i) CHECK(input[a+i] == original[i], 73);
        u64 row[3] = {result, end-start, same(output+b, 0xa5, cap)};
        io(1, row, sizeof(row));
        if (result <= cap && !(DISPATCH_TOOL && result <= 5)) io(1, output+b, result);
    }
    readback();
    byte extra;
    CHECK(sys(63, 0, (long)&extra, 1) == 0, 74);
    return 0;
}

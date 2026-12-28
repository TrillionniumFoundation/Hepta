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
extern u64 transfer(const byte *, u64, byte *, u64, byte *, u64);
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
enum { MAX = 1048576, OUT = 80000, AREA = 131072 };
static byte original[MAX], source[MAX+64], result[OUT+64], work[AREA+64];
static volatile u32 awaiting_trap;

_Noreturn void abort(void) {
    /* Runtime binding for the trap import. No libc or signal handler.
       A trap is distinguishable from all normal and other error exits. */
    if (awaiting_trap && same(result, 0xcc, sizeof(result)) && work[3] == 165 &&
        same(work, 0xcc, 3) && same(work + 4, 0xcc, sizeof(work) - 4)) finish(87);
    finish(86);
}
static void probe(u64 i, u64 j, u64 length, u64 cap, u32 trap) {
    byte *in = source + 1, *out = result + 2, *mark = work + 3;
    memset(result, 0xcc, sizeof(result));
    memset(work, 0xcc, sizeof(work));
    for (unsigned n = 0; n < 8; ++n) {
        in[n] = (byte)(i >> (8*n));
        in[15-n] = (byte)(j >> (8*n));
    }
    for (unsigned n = 16; n < 32; ++n) in[n] = (byte)(137 + 19*n);
    awaiting_trap = trap;
    u64 value = invoke(transfer, in, length, out, cap, mark, 9);
    CHECK(!trap && same(result, 0xcc, 2+j) && same(out+j+8, 0xcc, sizeof(result)-10-j), 69);
    CHECK(mark[0] == 165 && same(work, 0xcc, 3) && same(mark+9, 0xcc, sizeof(work)-12), 70);
    u32 expected = 0;
    for (unsigned k = 0; k < 8; ++k) {
        expected = expected * 256u + in[i+k];
        CHECK(out[j+7-k] == in[i+k] && mark[1+k] == in[i+k], 71);
    }
    CHECK(value == expected, 72);
}
static void controls(void) {
    for (u64 i = 16; i < 24; ++i)
        for (u64 j = 0; j < 8; ++j) probe(i, j, i+8, j+8, 0);
    memset(result, 0xcc, sizeof(result));
    memset(work, 0xcc, sizeof(work));
    memset(source, 4, 64);
    CHECK(invoke(f0, source, MAX+1, result, OUT, work, AREA) == 1ull << 32, 73);
    CHECK(invoke(f0, 0, 1, result, OUT, work, AREA) == 2ull << 32, 74);
    CHECK(invoke(f0, (byte *)(u64)-1, 2, result, OUT, work, AREA) == 3ull << 32, 75);
    CHECK(invoke(f0, result, 1, result, OUT, work, AREA) == 4ull << 32, 76);
    CHECK(invoke(f0, source, 64, work+1, OUT, work, AREA) == 4ull << 32, 77);
    CHECK(invoke(f0, 0, 0, result, OUT, work, AREA) == 0xffffffffu, 78);
    CHECK(invoke(f0, source, 64, result, OUT-1, work, AREA) == 0xfffffffeu, 79);
    CHECK(invoke(f0, source, 64, result, OUT, work, AREA-1) == 0xfffffffeu, 80);
    CHECK(same(result, 0xcc, sizeof(result)) && same(work, 0xcc, sizeof(work)), 81);
}
static void loaded(void) {
    code((u64)f0 - PLANNER_OFFSET, PLANNER_BYTES);
    code((u64)transfer - WORD_OFFSET, WORD_BYTES);
}
int observer_main(void) {
    limits();
    u32 mode = 0, count = 0;
    io(0, &mode, 4);
    if (mode) {
        CHECK(mode <= 6, 82);
        probe(mode == 1 ? (u64)-1 : 16, mode == 2 ? (u64)-1 : 0,
              mode == 3 ? 7 : mode == 4 ? 23 : 24, mode == 5 ? 7 : mode == 6 ? 0 : 8, 1);
        return 83;
    }
    io(0, &count, 4);
    CHECK(count && count <= 512, 84);
    loaded();
    controls();
    for (u32 r = 0; r < count; ++r) {
        u32 n = 0;
        io(0, &n, 4);
        CHECK(n <= MAX, 85);
        io(0, original, n);
        unsigned a = 1 + r%8, b = 1 + (r+3)%8, c = 1 + (r+5)%8;
        memset(result, 0xcc, sizeof(result));
        memset(work, 0xcc, sizeof(work));
        for (u32 i = 0; i < n; ++i) source[a+i] = original[i];
        u64 start = now();
        u64 rc = invoke(f0, source+a, n, result+b, OUT, work+c, AREA);
        u64 end = now();
        CHECK(end > start && (rc <= OUT || rc == 0xffffffffu), 88);
        for (u32 i = 0; i < n; ++i) CHECK(source[a+i] == original[i], 89);
        CHECK(same(result, 0xcc, b) && same(result+b+OUT, 0xcc, 64-b) &&
              same(work, 0xcc, c) && same(work+c+AREA, 0xcc, 64-c), 90);
        u64 row[2] = {rc, end-start};
        io(1, row, sizeof(row));
        if (rc <= OUT) io(1, result+b, rc);
    }
    loaded();
    byte extra;
    CHECK(sys(63, 0, (long)&extra, 1) == 0, 91);
    return 0;
}

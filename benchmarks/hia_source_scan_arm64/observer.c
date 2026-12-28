// Freestanding AArch64 observer. Read exactly the declared input chunks from
// stdin and return eight 64-bit counts per chunk in the declared symbol order.
typedef unsigned long u64;
typedef unsigned char byte;
typedef u64 (*Counter)(const byte *, u64);
typedef struct {
    Counter call;
    const byte *expected;
    unsigned size;
} Function;
#include "inputs.inc"

enum { LIMIT = 1 << 20 };
static byte buffer[LIMIT + 15];
static u64 answers[CHUNKS][8];

static long io(long number, long fd, void *memory, u64 size) {
    register long x0 __asm__("x0") = fd;
    register void *x1 __asm__("x1") = memory;
    register u64 x2 __asm__("x2") = size;
    register long x8 __asm__("x8") = number;
    __asm__ volatile("svc 0" : "+r"(x0) : "r"(x1), "r"(x2), "r"(x8) : "memory", "cc");
    return x0;
}

static int transfer(int write, void *memory, u64 size) {
    byte *cursor = memory;
    while (size) {
        long n = io(write ? 64 : 63, write, cursor, size);
        if (n == -4) continue;
        if (n <= 0 || (u64)n > size) return 0;
        size -= (u64)n;
        cursor += n;
    }
    return 1;
}

static int loaded(void) {
    for (unsigned i = 0; i < 8; ++i) {
        const volatile byte *live = (const volatile byte *)functions[i].call;
        for (unsigned k = 0; k < functions[i].size; ++k)
            if (live[k] != functions[i].expected[k]) return 0;
    }
    return 1;
}

static int run(void) {
    if (!loaded()) return 10;
    for (unsigned i = 0; i < LIMIT + 15; ++i) buffer[i] = 10;
    static const unsigned lengths[] = {1, 7, 8, 9, 63, 64, 65, 127, 128, 129,
                                        32639, 32640, 32641, 32768, 65280, LIMIT};
    for (unsigned j = 0; j < 8; ++j) {
        Counter fn = functions[j].call;
        if (fn(0, 0) || fn(0, LIMIT + 1) != 1ul << 32 || fn(0, 1) != 2ul << 32 ||
            fn((const byte *)~0ul, 1) != 3ul << 32) return 11;
        for (unsigned k = 0; k < sizeof lengths / sizeof *lengths; ++k)
            if (fn(buffer + k, lengths[k]) != lengths[k]) return 12;
    }
    for (unsigned i = 0; i < CHUNKS; ++i) {
        byte *data = buffer + (i & 15);
        unsigned n = sizes[i];
        if (!n || n > LIMIT || !transfer(0, data, n)) return 13;
        for (unsigned j = 0; j < 8; ++j)
            answers[i][j] = functions[j].call(data, n);
    }
    if (io(63, 0, buffer, 1) != 0 || !loaded()) return 14;
    if (!transfer(1, answers, sizeof answers)) return 15;
    return 0;
}

__attribute__((noreturn, section(".text.start")))
void _start(void) {
    register long status __asm__("x0") = run();
    register long exit_group __asm__("x8") = 94;
    __asm__ volatile("svc 0" :: "r"(status), "r"(exit_group) : "memory");
    __builtin_unreachable();
}

#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <unistd.h>

extern uint64_t context_tokens(const uint8_t *, uint64_t);
extern uint64_t register_tokens(const uint8_t *, uint64_t);

// Force all five allocatable callee-saved registers to carry live values.
// The opaque read/write constraints prohibit folding the post-call checks.
static __attribute__((noinline)) uint64_t guarded(const uint8_t *p, uint64_t n) {
    register uint64_t b asm("rbx") = UINT64_C(0x876543219abcdef0);
    register uint64_t c asm("r12") = UINT64_C(0x1101deadbeef2030);
    register uint64_t d asm("r13") = UINT64_C(0x33112233550022aa);
    register uint64_t e asm("r14") = UINT64_C(0xee1700001234abcd);
    register uint64_t f asm("r15") = UINT64_C(0x99aa77f331fcbb20);
    asm volatile("" : "+r"(b), "+r"(c), "+r"(d), "+r"(e), "+r"(f));
    uint64_t got = register_tokens(p, n);
    asm volatile("" : "+r"(b), "+r"(c), "+r"(d), "+r"(e), "+r"(f));
    if (b != UINT64_C(0x876543219abcdef0) || c != UINT64_C(0x1101deadbeef2030)
            || d != UINT64_C(0x33112233550022aa) || e != UINT64_C(0xee1700001234abcd)
            || f != UINT64_C(0x99aa77f331fcbb20)) abort();
    return got;
}

int main(void) {
    long page = sysconf(_SC_PAGESIZE);
    if (page < 256) return 1;
    uint8_t *guard = mmap(NULL, 3*page, PROT_NONE, MAP_PRIVATE|MAP_ANONYMOUS, -1, 0);
    if (guard == MAP_FAILED) return 2;
    uint8_t *p = guard + page;
    static const char pattern[] = "ABC123:_42->*\n  c0() {\"value\":12345} {\"function\":\"x\"} "
                                  "{\"mode\":\"wrap\"} f0 A.b_cd[4] ";
    unsigned calls = 0;
    for (unsigned mode = 0; mode < 3; ++mode) {
        if (mprotect(p, page, PROT_READ|PROT_WRITE)) return 3;
        for (long i = 0; i < page; ++i)
            p[i] = mode == 0 ? pattern[i % (sizeof(pattern)-1)] : mode == 1 ? 'z' : (i*73u+9u)&255u;
        if (mprotect(p, page, PROT_READ)) return 4;
        for (unsigned n = 0; n <= 256; ++n)
            for (unsigned side = 0; side < 2; ++side) {
                const uint8_t *x = side ? p + page - n : p;
                if (guarded(x, n) != context_tokens(x, n)) return 5;
                ++calls;
            }
        if (guarded(p, page) != context_tokens(p, page)) return 6;
        ++calls;
    }
    if (munmap(guard, 3*page)) return 7;
    printf("%u\n", calls);
    return 0;
}

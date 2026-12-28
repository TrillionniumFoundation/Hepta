// Included by the unchanged Android timing driver and the Apple arm64 caller.
#include <stdlib.h>
#include <sys/mman.h>
#include <unistd.h>
#if defined(__ANDROID__)
#include <asm/hwcap.h>
#include <sys/auxv.h>
#elif defined(__APPLE__) && defined(__aarch64__)
#include <sys/sysctl.h>
#else
#error "physical arm64 Android or macOS required"
#endif

#define VERIFY(x) do { if (!(x)) { dprintf(2, "FAIL %d\n", __LINE__); _exit(92); } } while (0)
#define COUNT(arr) (sizeof(arr)/sizeof((arr)[0]))

static void compare(const volatile uint8_t *live, const uint8_t *expected, unsigned n) {
    for (unsigned i = 0; i < n; ++i) VERIFY(live[i] == expected[i]);
}

static void verify_text(void) {
    for (unsigned i = 0; i < COUNT(functions); ++i)
        compare((const volatile uint8_t *)functions[i].call, functions[i].bytes, functions[i].size);
    for (unsigned i = 0; i < COUNT(extra); ++i)
        compare((const volatile uint8_t *)extra[i].fn, extra[i].text, extra[i].size);
}

static unsigned exercise(Counter fn, unsigned extent, unsigned byte, uint8_t *base) {
    unsigned tests = 0;
    const uint8_t *last = (const uint8_t *)(uintptr_t)UINTPTR_MAX;
    VERIFY(fn(NULL, 0) == 0);
    VERIFY(fn(NULL, 1) == (2ull << 32));
    VERIFY(fn(last, 1) == (3ull << 32));
    VERIFY(fn(NULL, extent+1) == (1ull << 32));
    VERIFY(fn(last, UINT64_MAX) == (1ull << 32));
    tests += 5;
    const unsigned boundaries[] = {32640, 32768, 65280, 65536, 1048576, extent};
    for (unsigned mode = 0; mode < 2; ++mode) {
        VERIFY(!mprotect(base, LIMIT, PROT_READ | PROT_WRITE));
        for (unsigned i = 0; i < LIMIT; ++i)
            base[i] = (uint8_t)(mode ? (i*197 + (i>>8)*3) : (byte == 256 ? 10 : byte));
        VERIFY(!mprotect(base, LIMIT, PROT_READ));
        for (unsigned j = 0; j < 260 + 5*COUNT(boundaries); ++j) {
            unsigned n = j < 260 ? j : boundaries[(j-260)/5] + (j-260)%5 - 2;
            if (n > extent) continue;
            for (unsigned side = 0; side < 2; ++side) {
                const uint8_t *data = base + (side ? LIMIT - n : 0);
                unsigned hits = 0;
                for (unsigned i = 0; i < n; ++i)
                    hits += byte == 256 ? (data[i] & 192) != 128 : data[i] == byte;
                VERIFY(fn(data, n) == hits);
                ++tests;
            }
        }
    }
    return tests;
}

static void __attribute__((constructor)) controls(void) {
#if defined(__ANDROID__)
    VERIFY(getauxval(AT_HWCAP) & HWCAP_ASIMD);
#else
    int neon = 0;
    size_t bytes = sizeof(neon);
    VERIFY(!sysctlbyname("hw.optional.neon", &neon, &bytes, NULL, 0) && bytes == sizeof(neon) && neon);
#endif
    verify_text();
    long page = sysconf(_SC_PAGESIZE);
    VERIFY(page > 0 && LIMIT % page == 0);
    size_t total = LIMIT + 2*page;
    uint8_t *window = mmap(NULL, total, PROT_NONE, MAP_PRIVATE | MAP_ANON, -1, 0);
    VERIFY(window != MAP_FAILED);
    unsigned original = 0, varied = 0;
    for (unsigned i = 0; i < COUNT(calls); ++i) {
        original += exercise(calls[i][0], LIMIT, 10, window + page);
        original += exercise(calls[i][1], LIMIT, 256, window + page);
    }
    for (unsigned i = 0; i < COUNT(extra); ++i)
        varied += exercise(extra[i].fn, extra[i].limit, extra[i].byte, window + page);
    VERIFY(!munmap(window, total));
    verify_text();
    dprintf(2, "ASIMD %ld %zu %u %zu %u\n", page, COUNT(calls)*2, original, COUNT(extra), varied);
}

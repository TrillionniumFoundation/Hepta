#include <stdint.h>
#include <time.h>

typedef uint64_t (*kernel)(uint64_t);

// Inputs share all low bytes and include nonzero upper bits. Compare full RAX.
int check(kernel fn, const uint8_t *expected) {
    const uint64_t upper[] = {0, 0x100, 0xaaaaaaaaaaaaaa00, 0xffffffffffffff00};
    for (unsigned k = 0; k < sizeof(upper) / sizeof(upper[0]); k++)
        for (unsigned x = 0; x < 256; x++)
            if (fn(upper[k] | x) != expected[x])
                return 1 + (int)(k * 256 + x);
    return 0;
}

// One indirect-call site for all implementations, without per-call FFI overhead.
int64_t elapsed(kernel fn, uint64_t count, uint64_t seed, uint64_t *checksum) {
    struct timespec start, end;
    uint64_t sum = 0;
    if (clock_gettime(CLOCK_MONOTONIC_RAW, &start) != 0) return -1;
    for (uint64_t i = 0; i < count; i++)
        sum += fn((i * 197 + seed) & 255);
    if (clock_gettime(CLOCK_MONOTONIC_RAW, &end) != 0) return -1;
    *checksum = sum;
    return (end.tv_sec - start.tv_sec) * INT64_C(1000000000)
         + end.tv_nsec - start.tv_nsec;
}

#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <time.h>
#include <stdlib.h>

static uint64_t nanoseconds(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC_RAW, &t)) abort();
    return (uint64_t)t.tv_sec * 1000000000u + t.tv_nsec;
}

/* Same indirect call, ABI, data dependence and loop for all compilers. */
uint64_t measure(uint64_t (*fn)(uint64_t), uint64_t seed, uint64_t count, uint64_t *out) {
    uint64_t x = seed;
    uint64_t start = nanoseconds();
    for (uint64_t i = 0; i < count; ++i)
        x = fn(x + i);
    uint64_t elapsed = nanoseconds() - start;
    *out = x;
    return elapsed;
}

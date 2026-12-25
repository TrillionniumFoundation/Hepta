#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <stdlib.h>
#include <time.h>

static uint64_t ticks(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC_RAW, &t)) abort();
    return (uint64_t)t.tv_sec * 1000000000u + t.tv_nsec;
}

uint64_t measure_u8(uint8_t (*fn)(uint8_t), uint8_t seed, uint32_t n, uint8_t *result) {
    uint8_t x = seed;
    uint64_t start = ticks();
    for (uint32_t i = 0; i < n; i++)
        x = fn((uint8_t)(x + i));
    uint64_t elapsed = ticks() - start;
    *result = x;
    return elapsed;
}

#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <stddef.h>
#include <time.h>

typedef uint32_t (*pair)(uint32_t, uint32_t);

static uint64_t now(void) {
    struct timespec ts;
    if (clock_gettime(CLOCK_MONOTONIC_RAW, &ts)) return 0;
    return (uint64_t)ts.tv_sec * UINT64_C(1000000000) + ts.tv_nsec;
}

uint64_t measure(pair fn, const uint32_t *x, const uint32_t *y,
                 size_t size, size_t repeat, uint64_t wanted) {
    uint64_t sum = 0, start = now();
    for (size_t j = 0; j < repeat; ++j)
        for (size_t i = 0; i < size; ++i)
            sum += fn(x[i], y[i]);
    uint64_t end = now();
    return start && end > start && sum == wanted ? end - start : 0;
}

int check_all(pair fn, const uint32_t *x, const uint32_t *y, size_t size) {
    for (size_t i = 0; i < size; ++i)
        if (fn(x[i], y[i]) != x[i]) return 0;
    return 1;
}

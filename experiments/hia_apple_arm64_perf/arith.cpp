// Copyright 2026 TrillionniumFoundation
// SPDX-License-Identifier: Apache-2.0
#include <stdint.h>

static inline uint32_t fold(uint32_t a, uint32_t b) { return (a+b) ^ (a-b); }
static inline uint32_t scale(uint32_t x, uint32_t y) { return x*3u+y; }

extern "C" uint32_t step(uint32_t a, uint32_t b) {
    return scale(fold(a,b),a) ^ b;
}

extern "C" uint32_t hot(uint32_t seed, uint32_t n) {
    for (uint32_t i = 0; i < n; ++i) seed = step(seed,i);
    return seed;
}

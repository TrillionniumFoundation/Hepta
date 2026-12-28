/* A caller only. The selector definitions come from the linked HIA objects. */
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>

struct Entry {
    const char *key;
    uint32_t (*calculate)(uint32_t, uint32_t);
    const char *orders;
};
#include "Cases.inc"

static unsigned check(const struct Entry *entry, uint32_t x, uint32_t y) {
    const char picked = entry->orders[x < y ? 0 : (x == y ? 1 : 2)];
    const uint32_t expected = picked == 'y' ? y : x;
    return entry->calculate(x, y) != expected;
}

static uint32_t next_word(uint32_t *state) {
    uint32_t x = *state;
    x ^= x << 13;
    x ^= x >> 17;
    x ^= x << 5;
    return *state = x;
}

int hia_run(char *json, size_t capacity) {
    static const uint32_t edges[] = {
        0, 1, 2, 127, 128, 255, 256, 65535, 65536, 0x7ffffffe,
        0x7fffffff, 0x80000000, 0x80000001, 0xfffffffe, 0xffffffff, 0x55555555
    };
    const unsigned count = sizeof cases / sizeof *cases;
    const unsigned n = sizeof edges / sizeof *edges;
    const unsigned calls = n * n + 256 * 256 + 65536;
    size_t used = 0;
    unsigned errors = 0;
#define APPEND(...) do { \
    int bytes = snprintf(json + used, capacity - used, __VA_ARGS__); \
    if (bytes < 0 || (size_t) bytes >= capacity - used) return 2; \
    used += (size_t) bytes; \
} while (0)
    APPEND("{\"schema\":\"hia.ios.selector12.v1\",\"sdk\":\"%s\","
           "\"manifest_sha256\":\"%s\",\"per_leaf\":%u,\"mismatches\":{", HIA_SDK, HIA_MANIFEST, calls);
    for (unsigned k = 0; k < count; ++k) {
        const struct Entry *entry = cases + k;
        unsigned bad = 0;
        for (unsigned i = 0; i < n; ++i)
            for (unsigned j = 0; j < n; ++j)
                bad += check(entry, edges[i], edges[j]);
        for (uint32_t i = 0; i < 256; ++i)
            for (uint32_t j = 0; j < 256; ++j)
                bad += check(entry, i, j);
        uint32_t state = 0xc001d00d;
        for (unsigned i = 0; i < 65536; ++i) {
            uint32_t x = next_word(&state);
            uint32_t y = next_word(&state);
            bad += check(entry, x, (i % 8) ? y : x);
        }
        APPEND("%s\"%s\":%u", k ? "," : "", entry->key, bad);
        errors += bad;
    }
    APPEND("},\"calls\":%u,\"status\":\"%s\"}", count * calls, errors ? "FAIL" : "PASS");
#undef APPEND
    return errors != 0;
}

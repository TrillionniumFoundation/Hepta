/* One owned arena shared by all comparison arms in one actual process.
 * The timed loops and untimed controls retain the v6/v7 operation counts.
 * Python selects a fixed shuffled arm order outside the timed C regions.
 */
#define _GNU_SOURCE
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <sched.h>
#include <time.h>
#include <unistd.h>

#define ARENA_BYTES 262144u
#define MAX_LENGTH 65536u
#define SEED UINT64_C(0x123456789abcdef)
#define MULTIPLIER UINT64_C(0x9e3779b97f4a7c15)

typedef uint64_t (*scalar_fn)(uint64_t, uint64_t, uint64_t);
typedef uint64_t (*span_fn)(const uint8_t *, uint64_t, uint64_t);
typedef uint64_t (*copy_fn)(uint8_t *, uint64_t, const uint8_t *, uint64_t, uint64_t);

struct comparison {
    uint8_t *arena, *source, *destination;
    uint64_t length, gap;
    unsigned mode, source_high;
    cpu_set_t affinity;
};
struct sample {
    uint64_t elapsed_ns, calls, checksum, source_base, destination_base;
};
static volatile uint64_t observed;

static int affinity_unchanged(const struct comparison *c) {
    cpu_set_t actual;
    CPU_ZERO(&actual);
    return !sched_getaffinity(0, sizeof(actual), &actual) && CPU_EQUAL(&actual, &c->affinity);
}
static uint64_t now(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC_RAW, &t)) abort();
    return (uint64_t)t.tv_sec * UINT64_C(1000000000) + (uint64_t)t.tv_nsec;
}
static void initialize(struct comparison *c) {
    memset(c->arena, 0x5a, ARENA_BYTES);
    uint64_t state = UINT64_C(0x3c79ac492ba7b653);
    for (uint64_t i = 0; i < c->length + 32; ++i) {
        state ^= state >> 12; state ^= state << 25; state ^= state >> 27;
        c->source[i] = c->mode == 2 ? 0 : (uint8_t)((state * UINT64_C(0x2545f4914f6cdd1d)) >> 56);
    }
}

void *hia_compare_create(unsigned mode, uint64_t length, uint64_t gap, unsigned source_high) {
    if (mode > 3 || length > MAX_LENGTH || (mode == 0 && length) || source_high > 1 ||
        (gap != 131072 && gap != 131136) || (mode != 3 && (gap != 131072 || source_high)) ||
        sysconf(_SC_PAGESIZE) != 4096) return NULL;
    struct comparison *c = calloc(1, sizeof(*c));
    if (!c) return NULL;
    CPU_ZERO(&c->affinity);
    if (sched_getaffinity(0, sizeof(c->affinity), &c->affinity) || CPU_COUNT(&c->affinity) != 1) {
        free(c); return NULL;
    }
    void *allocation = NULL;
    if (posix_memalign(&allocation, 4096, ARENA_BYTES)) { free(c); return NULL; }
    c->arena = allocation; c->length = length; c->gap = gap;
    c->mode = mode; c->source_high = source_high;
    uint8_t *lower = c->arena + 4096, *upper = lower + gap;
    c->source = source_high ? upper : lower;
    c->destination = source_high ? lower : upper;
    initialize(c);
    return c;
}

int hia_compare_layout(const void *opaque, uint64_t *out, uint64_t count) {
    if (!opaque || !out || count != 5) return 2;
    const struct comparison *c = opaque;
    if (!affinity_unchanged(c)) return 16;
    out[0] = (uintptr_t)c->arena; out[1] = (uintptr_t)c->source;
    out[2] = (uintptr_t)c->destination; out[3] = c->gap; out[4] = c->length;
    return 0;
}

int hia_compare_batch(void *opaque, void *entry, uint64_t iterations, struct sample *out) {
    if (!opaque || !entry || !iterations || !out) return 2;
    struct comparison *c = opaque;
    if (!affinity_unchanged(c)) return 16;
    scalar_fn sf = (scalar_fn)entry; span_fn rf = (span_fn)entry; copy_fn cf = (copy_fn)entry;
    const uint64_t length = c->length;
    const int scalar = c->mode == 0, zero = c->mode == 2, copy = c->mode == 3;
    initialize(c); /* Same complete prefaulted contents for every arm/batch. */
    uint64_t expected = SEED;
    if (scalar) {
        for (uint64_t i = 0; i < iterations; ++i) expected = expected * MULTIPLIER + i;
        uint64_t actual = SEED, control = SEED;
        for (uint64_t i = 0; i < 257; ++i) {
            actual = sf(actual, MULTIPLIER, i); control = control * MULTIPLIER + i;
            if (actual != control) return 8;
        }
    } else {
        if (copy || zero) expected += iterations * (copy ? length : 1);
        for (uint64_t offset = 1; offset <= 16; ++offset) {
            uint64_t sum = 0;
            if (!copy && !zero) for (uint64_t j = 0; j < length; ++j) sum += c->source[offset + j];
            if (!copy && !zero) expected += sum * (iterations / 16 + (offset <= iterations % 16));
            if (copy) memset(c->destination, 0xa5, length + 32);
            uint64_t value = copy ? cf(c->destination + offset, length, c->source + offset, length, length)
                                  : rf(c->source + offset, length, length);
            if (value != (copy ? length : zero ? 1 : sum)) return 9;
            if (copy) {
                if (memcmp(c->destination + offset, c->source + offset, length)) return 10;
                for (uint64_t j = 0; j < length + 32; ++j)
                    if ((j < offset || j >= offset + length) && c->destination[j] != 0xa5) return 14;
            }
        }
        if (zero && length) {
            const uint64_t positions[] = {1, 1 + length / 2, length};
            for (unsigned j = 0; j < 3; ++j) {
                c->source[positions[j]] = 255;
                if (rf(c->source + 1, length, length)) return 12;
                c->source[positions[j]] = 0;
            }
        }
    }
    if (copy) memset(c->destination, 0xa5, length + 32);
    uint64_t value = SEED, start = now();
    if (scalar) {
        for (uint64_t i = 0; i < iterations; ++i) value = sf(value, MULTIPLIER, i);
    } else if (copy) {
        for (uint64_t i = 0; i < iterations; ++i) {
            uint64_t offset = 1 + (i & 15);
            value += cf(c->destination + offset, length, c->source + offset, length, length);
        }
    } else {
        for (uint64_t i = 0; i < iterations; ++i) value += rf(c->source + 1 + (i & 15), length, length);
    }
    uint64_t elapsed = now() - start;
    observed = value;
    if (!affinity_unchanged(c)) return 16;
    if (!elapsed || value != expected) return 13;
    if (copy) {
        const uint64_t last = 1 + ((iterations - 1) & 15);
        if (length && memcmp(c->destination + last, c->source + last, length)) return 11;
        if (c->destination[0] != 0xa5 || c->destination[length + 31] != 0xa5) return 14;
    }
    *out = (struct sample){elapsed, iterations, value, (uintptr_t)c->source, (uintptr_t)c->destination};
    return 0;
}

void hia_compare_destroy(void *opaque) {
    if (opaque) { struct comparison *c = opaque; free(c->arena); free(c); }
}

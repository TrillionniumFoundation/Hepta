#define _GNU_SOURCE
#include <stdint.h>
#include <stddef.h>
#include <time.h>

typedef uint8_t (*hia_u8_function)(uint8_t);

/* This object never opens a candidate, resolves a name or chooses an arm.
 * Its caller keeps the already bound library and descriptor alive. */
struct hia_u8_timing {
    uint64_t calls;
    uint64_t warmup_calls;
    uint64_t elapsed_ns;
    uint64_t result;
    uint64_t warmup_result;
    uint64_t entry_address;
};
_Static_assert(sizeof(void *) == 8, "This registered loop requires a 64-bit pointer ABI");
_Static_assert(sizeof(hia_u8_function) == sizeof(void *), "Function and object pointer widths must agree");
_Static_assert(sizeof(struct hia_u8_timing) == 48, "Python and C timing records must match");

static int now_ns(uint64_t *out) {
    struct timespec value;
    if (clock_gettime(CLOCK_MONOTONIC_RAW, &value) != 0) return 1;
    *out = (uint64_t)value.tv_sec * UINT64_C(1000000000) + (uint64_t)value.tv_nsec;
    return 0;
}

int hia_time_u8(void *entry, uint64_t warmup, uint64_t calls,
                uint32_t initial, struct hia_u8_timing *out) {
    if (entry == NULL || out == NULL || initial > 255 || calls == 0 ||
        calls > UINT64_C(100000000) || warmup > UINT64_C(10000000)) return 2;
    hia_u8_function function = (hia_u8_function)entry;
    out->calls = calls;
    out->warmup_calls = warmup;
    out->elapsed_ns = 0;
    out->entry_address = (uint64_t)(uintptr_t)entry;
    uint8_t warm = 17;
    for (uint64_t n = 0; n < warmup; ++n) warm = function(warm);
    volatile uint8_t retained_warm = warm;
    out->warmup_result = retained_warm;
    uint8_t value = (uint8_t)initial;
    uint64_t start, finish;
    if (now_ns(&start)) return 3;
    for (uint64_t n = 0; n < calls; ++n) value = function(value);
    if (now_ns(&finish) || finish <= start) return 4;
    out->elapsed_ns = finish - start;
    out->result = value;
    return 0;
}

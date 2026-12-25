/* Apple arm64 harness. Conversion from an expected trap to longjmp is
 * confined to the test callback. Neither the test nor the service installs
 * a signal handler or changes the operating system. */
#include <inttypes.h>
#include <setjmp.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum kind { LOAD, STORE, OVERLAP };
enum outcome { RETURNED, EXTENT, TRAP, AFTER_STORE };
typedef uint64_t (*entry_t)(unsigned char *, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t);
struct case_info {
    const unsigned char *body;
    entry_t entry;
    const unsigned char *marker;
    const unsigned char *text;
    size_t bytes, entry_offset;
    enum kind kind;
    int write_big, read_big;
};
#include "word_data.h"

static jmp_buf escape;
static unsigned char memory[80] __attribute__((aligned(16)));
static uint64_t received;

_Noreturn void hia_test_trap(void) {
    longjmp(escape, 1);
}

static int observed_trap(const struct case_info *row, uint64_t length, uint64_t offset,
                         uint64_t value, uint64_t other, uint64_t compare) {
    received = UINT64_MAX;
    if (setjmp(escape)) return 1;
    uint64_t fourth = row->kind == LOAD ? compare : value;
    received = row->entry(memory, length, offset, fourth, other, compare);
    return 0;
}

static int intact(const struct case_info *row) {
    const uintptr_t base = (uintptr_t)row->body;
    return (uintptr_t)row->entry == base + row->entry_offset
        && (uintptr_t)row->marker == base + 0x40000u
        && memcmp(row->body, row->text, row->bytes) == 0;
}

static int sample(const struct case_info *row, uint64_t length, uint64_t offset,
                  uint64_t other, unsigned invert) {
    const uint64_t value = UINT64_C(0xfedcba9876543210);
    unsigned char expected[80];
    for (unsigned i = 0; i < sizeof(memory); i++)
        expected[i] = memory[i] = (unsigned char)(i * 113u + 23u);
    uint64_t answer = 0, compare = 0;
    int status = RETURNED;
    if (length > 64) {
        status = EXTENT;
        answer = UINT64_C(1) << 32;
    } else if (length < 8 || offset > length - 8) {
        status = TRAP;
    } else {
        if (row->kind != LOAD) {
            for (int i = 0; i < 8; i++)
                expected[offset + i] = (unsigned char)(value >> (8 * (row->write_big ? 7 - i : i)));
        }
        if (row->kind != STORE) {
            if (other > length - 8) {
                status = AFTER_STORE;
            } else {
                for (int i = 0; i < 8; i++)
                    compare |= (uint64_t)expected[other + i] << (8 * (row->read_big ? 7 - i : i));
                compare ^= invert;
                answer = !invert;
            }
        }
    }
    int trap = observed_trap(row, length, offset, value, other, compare);
    if (trap != (status == TRAP || status == AFTER_STORE)
            || (!trap && received != answer) || memcmp(memory, expected, sizeof(memory))) {
        fprintf(stderr, "outcome mismatch at length %" PRIu64 " offset %" PRIu64 " other %" PRIu64 "\n",
                length, offset, other);
        exit(1);
    }
    return status;
}

#define SIZE(a) (sizeof(a) / sizeof((a)[0]))
int main(void) {
    const uint64_t lengths[] = {0, 1, 7, 8, 9, 15, 16, 31, 32, 64, 65};
    const uint64_t offsets[] = {0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,24,56,57,
                                UINT64_C(1) << 63, UINT64_MAX - 6, UINT64_MAX};
    const uint64_t reads[] = {0, 1, 7, 8, 9, 56, UINT64_MAX};
    if (SIZE(cases) != 8) return 2;
    for (size_t n = 0; n < SIZE(cases); n++) {
        const struct case_info *row = cases + n;
        unsigned counts[] = {0, 0, 0, 0};
        if (!intact(row)) return 3;
        for (size_t i = 0; i < SIZE(lengths); i++)
            for (size_t j = 0; j < SIZE(offsets); j++)
                for (size_t k = 0; k < (row->kind == OVERLAP ? SIZE(reads) : 1); k++)
                    for (unsigned flip = 0; flip <= (unsigned)(row->kind != STORE); flip++) {
                        uint64_t other = row->kind == OVERLAP ? reads[k] : offsets[j];
                        int status = sample(row, lengths[i], offsets[j], other, flip);
                        counts[status]++;
                    }
        if (!intact(row)) return 4;
        printf("%zu %u %u %u %u\n", n, counts[0], counts[1], counts[2], counts[3]);
    }
    return 0;
}

/* Copyright 2026 TrillionniumFoundation
 * SPDX-License-Identifier: Apache-2.0
 * Std streams and three disjoint static regions for the four-MiB launcher ABI.
 */
#include <stdint.h>
#include <stdio.h>

#if !defined(__APPLE__) || !defined(__aarch64__)
#error "macOS arm64 only"
#endif

enum { MIB = 1048576 };
static uint8_t input[MIB+1], output[4*MIB], work[4*MIB];
extern uint32_t hia_entry(const uint8_t *, uint64_t, uint8_t *, uint64_t, uint8_t *, uint64_t);

int main(int argc, char **argv) {
    (void)argv;
    if (argc != 1) return 64;
    const size_t n = fread(input, 1, sizeof input, stdin);
    if (ferror(stdin) || n > MIB) return 4;
    const uint32_t used = hia_entry(input, n, output, sizeof output, work, sizeof work);
    if (used == 0 || used > sizeof output) return 2;
    return fwrite(output, 1, used, stdout) == used && fflush(stdout) == 0 ? 0 : 4;
}

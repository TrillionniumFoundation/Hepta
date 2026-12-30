/* Copyright 2026 TrillionniumFoundation
 * SPDX-License-Identifier: Apache-2.0
 * Single request on standard streams. The linker allocates zeroed storage.
 */
#include <stdint.h>
#include <stdio.h>

#if !defined(__APPLE__) || !defined(__aarch64__)
#error "macOS arm64 only"
#endif

enum { MIB = 1u << 20 };
static uint8_t input[MIB+1], output[4*MIB], work[4*MIB];
static _Alignas(16384) uint8_t staging[81*MIB];
extern uint32_t hia_request(const uint8_t *, uint64_t, uint8_t *, uint64_t, uint8_t *, uint64_t, uint8_t *);

int main(int argc, char **argv) {
    (void)argv;
    if (argc != 1) return 64;
    size_t n = fread(input, 1, sizeof input, stdin);
    if (ferror(stdin)) return 4;
    if (n > MIB) return 74;
    uint32_t used = hia_request(input, n, output, sizeof output, work, sizeof work, staging);
    if (!used || used > MIB) return 75;
    return fwrite(output, 1, used, stdout) == used && fflush(stdout) == 0 ? 0 : 4;
}

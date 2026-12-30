/* Copyright 2026 TrillionniumFoundation
 * SPDX-License-Identifier: Apache-2.0
 * Fixed selfhost_exec storage ABI or a single two-buffer fixture invocation.
 */
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#if !defined(__APPLE__) || !defined(__aarch64__)
#error "macOS arm64 only"
#endif

enum { MIB = 1048576, PAD = 64 };
static uint8_t input[MIB + 2*PAD], output[MIB + 2*PAD];

#ifdef HIA_TOOL
static uint8_t work[MIB];
extern uint32_t hia_entry(const uint8_t *, uint64_t, uint8_t *, uint64_t, uint8_t *, uint64_t);
#else
extern uint32_t f0(const uint8_t *, uint64_t, uint8_t *, uint64_t);
static int clean(uint8_t *p, size_t size) {
    for (size_t i = 0; i < PAD; ++i)
        if (p[i] != 0x6c || p[PAD+size+i] != 0x6c)
            return 0;
    return 1;
}
#endif

int main(int argc, char **argv) {
    (void)argv;
    if (argc != 1) return 64;
#ifdef HIA_TOOL
    const size_t n = fread(input, 1, MIB+1, stdin);
    if (ferror(stdin) || n > MIB) return 4;
    const uint32_t used = hia_entry(input, n, output, MIB, work, MIB);
    if (used == 0 || used > MIB) return 2;
    return fwrite(output, 1, used, stdout) == used && fflush(stdout) == 0 ? 0 : 4;
#else
    uint32_t shape[2];
    if (fread(shape, sizeof shape, 1, stdin) != 1 || shape[0] > MIB || shape[1] > MIB)
        return 4;
    memset(input, 0x6c, sizeof input);
    memset(output, 0x6c, sizeof output);
    uint8_t *src = input + PAD, *dst = output + PAD;
    if (fread(src, 1, shape[0], stdin) != shape[0] || fgetc(stdin) != EOF || ferror(stdin))
        return 4;
    memset(dst, 0xa5, shape[1]);
    const uint32_t status = f0(src, shape[0], dst, shape[1]);
    if (!clean(input, shape[0]) || !clean(output, shape[1])) return 5;
    return fwrite(&status, sizeof status, 1, stdout) == 1 &&
           fwrite(dst, 1, shape[1], stdout) == shape[1] &&
           fwrite(src, 1, shape[0], stdout) == shape[0] && fflush(stdout) == 0 ? 0 : 4;
#endif
}

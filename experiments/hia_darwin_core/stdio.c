/* Copyright 2026 TrillionniumFoundation
 * SPDX-License-Identifier: Apache-2.0
 * Shared stdin/stdout and three fixed storage regions for either command.
 */
#include <stdint.h>
#include <stdio.h>

#if !defined(__APPLE__) || !defined(__aarch64__)
#error "macOS arm64 only"
#endif

enum { MIB=1u<<20 };
static uint8_t input[8*MIB+1], output[14*MIB], work[6*MIB];
extern uint32_t hia_entry(const uint8_t *,uint64_t,uint8_t *,uint64_t,uint8_t *,uint64_t);

int main(int argc,char **argv) {
    (void)argv;
    if (argc!=1) return 64;
    const size_t n=fread(input,1,sizeof input,stdin);
    if (ferror(stdin)) return 4;
    const uint32_t used=hia_entry(input,n,output,sizeof output,work,sizeof work);
    if (used>sizeof output) return 2;
    return fwrite(output,1,used,stdout)==used && fflush(stdout)==0 ? 0 : 4;
}

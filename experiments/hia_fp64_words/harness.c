/* Copyright 2026 TrillionniumFoundation
 * SPDX-License-Identifier: Apache-2.0
 * Linux x86-64 test harness for one isolated, already-verified object.
 * No model parameters, file paths or external functions are supplied by stdin.
 */
#define _GNU_SOURCE
#include <fenv.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <xmmintrin.h>

extern uint64_t hia_residual85_f64_alpha1_v1(const void *, uint64_t, void *, uint64_t);

static void expect(int condition, const char *subject) {
    if (!condition) {
        fprintf(stderr, "failed %s\n", subject);
        exit(1);
    }
}

static void read_all(void *ptr, size_t n) {
    expect(fread(ptr, 1, n, stdin) == n, "fixture read");
}

static void run_case(unsigned i, size_t size, size_t n, uint64_t status) {
    unsigned char *input = mmap(NULL, size, PROT_READ|PROT_WRITE, MAP_PRIVATE|MAP_ANONYMOUS, -1, 0);
    unsigned char *storage = mmap(NULL, n+128, PROT_READ|PROT_WRITE, MAP_PRIVATE|MAP_ANONYMOUS, -1, 0);
    unsigned char *expected = malloc(n);
    expect(input != MAP_FAILED && storage != MAP_FAILED && expected, "mappings");
    read_all(input, size);
    read_all(expected, n);
    expect(!mprotect(input, size, PROT_READ), "read-only input");
    unsigned char *output = storage+64;
    const int modes[] = {FE_TONEAREST, FE_DOWNWARD, FE_UPWARD, FE_TOWARDZERO};
    const unsigned initial = _mm_getcsr();
    fenv_t save;
    expect(!fegetenv(&save), "ambient environment");
    for (unsigned j=0; j<8; j++) {
        memset(storage, 0xa5, n+128);
        expect(!fesetround(modes[j&3]), "set rounding");
        /* The second set enables both DAZ and FTZ and seeds sticky flags. */
        const unsigned ambient = 0x1f80 | ((j&3)<<13) | (j>=4 ? 0x8075u : 0u);
        _mm_setcsr(ambient);
        fenv_t before = {0}, after = {0};
        expect(!fegetenv(&before) && _mm_getcsr()==ambient, "set MXCSR");
        const uint64_t rc = hia_residual85_f64_alpha1_v1(input, size, output, n);
        const unsigned active = _mm_getcsr();
        expect(!fegetenv(&after), "read environment");
        expect(active == ambient && !memcmp(&before,&after,sizeof before), "restore fenv/MXCSR");
        if (rc != status || memcmp(output,expected,n)) {
            size_t k = 0;
            while (k < n && output[k] == expected[k]) ++k;
            fprintf(stderr, "case %u mode %u status %lu wanted %lu first difference %zu/%zu\n",
                    i,j,(unsigned long)rc,(unsigned long)status,k,n);
            exit(2);
        }
        for (size_t k=0; k<64; k++)
            expect(storage[k]==0xa5 && output[n+k]==0xa5, "canary");
    }
    expect(!fesetenv(&save) && _mm_getcsr()==initial, "caller restore");
    expect(!munmap(input,size) && !munmap(storage,n+128), "release mappings");
    free(expected);
}

int main(void) {
    /* FXSAVE reports the processor-supported bits in MXCSR_MASK. */
    _Alignas(16) unsigned char state[512] = {0};
    uint32_t mask;
    __builtin_ia32_fxsave(state);
    memcpy(&mask, state+28, sizeof mask);
    expect((mask & 0xffff) == 0xffff, "host SSE2 with DAZ");
    uint32_t count;
    read_all(&count,sizeof count);
    expect(count>=1 && count<=64,"case count");
    for (uint32_t i=0; i<count; i++) {
        uint64_t fields[3];
        read_all(fields,sizeof fields);
        expect(fields[0] && fields[1] && fields[0]<=1048576 && fields[1]<=1048576, "sizes");
        run_case(i,fields[0],fields[1],fields[2]);
    }
    expect(getc(stdin)==EOF && feof(stdin), "fixture extent");
    printf("%u %u\n",count,8*count);
    return 0;
}

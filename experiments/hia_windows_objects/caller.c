/* Copyright 2026 TrillionniumFoundation
 * SPDX-License-Identifier: Apache-2.0
 * The Windows and Apple callers both use explicit canonical carriers. */
typedef unsigned long long U;
extern U add_low(U, U);
extern U invert(U);
extern U last(U, U, U, U, U, U, U, U);
#ifndef _WIN32
extern unsigned length_sum(const unsigned char *, U, unsigned char *, U, unsigned char *, U);
extern unsigned long long test_preserved(void);
#endif

int verify_math(void) {
    for (U i = 0; i < 256; ++i)
        for (U j = 0; j < 256; ++j)
            if (add_low(i, j) != ((i + j) & 255)) return 1;
    for (U bit = 0; bit < 2; ++bit) {
        if (invert(bit) != (bit ^ 1)) return 2;
        for (U i = 0; i < 256; ++i) {
            U value = last(0x8000000000000000ULL, i, 0xffffffffU, 13, bit,
                           0xffffffffffffffffULL, 0x0123456789abcdefULL, 255-i);
            if (value != (bit ? i : 255-i)) return 3;
        }
    }
    /* Check the exact normalization emitted for these three test signatures. */
    if (add_low(~0ULL, 0x1234567800000002ULL) != 1) return 6;
    if (invert(~1ULL) != 1) return 7;
    if (last(0, ~0ULL, 0, 0, 254, 0, 0, 0x1234) != 52) return 8;
    return 0;
}

#ifndef _WIN32
int main(void) {
    unsigned char a[64] = {0}, b[64] = {0}, c[64] = {0};
    if (test_preserved() != 0) return 4;
    for (U i = 0; i <= 64; ++i)
        if (length_sum(a, i, b, 64-i, c, i/2) != 64+i/2) return 5;
    return verify_math();
}
#endif

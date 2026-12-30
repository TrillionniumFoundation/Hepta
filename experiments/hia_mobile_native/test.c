/* SPDX-License-Identifier: Apache-2.0 */
/* Freestanding Linux test code. Both the data loop and the tail in the
 * implementation under test live in HIA-generated code. */
typedef unsigned char byte;
typedef unsigned long long u64;
typedef u64 (*fn)(const byte *, u64);
extern u64 both(const byte *, u64);
extern fn const variants[256];
extern long protect(byte *, u64, unsigned);

enum { SPAN = 65536 };
static byte pages[SPAN * 3] __attribute__((aligned(SPAN)));

static unsigned reference(const byte *p, unsigned n, unsigned k) {
    unsigned hits = 0, starts = 0;
    for (unsigned i = 0; i < n; ++i) {
        hits += p[i] == k;
        starts += (p[i] & 192) != 128;
    }
    return hits | (starts << 16);
}

static int status(fn count) {
    const byte *last = (const byte *)~0ULL;
    return count(0, 0) == 0 && count(0, 1) == (2ULL << 32)
        && count(last, 1) == (3ULL << 32) && count(0, SPAN) == (1ULL << 32)
        && count(last, ~0ULL) == (1ULL << 32);
}

static int agree(fn count, const byte *p, unsigned n, unsigned k) {
    return count(p, n) == (u64)reference(p, n, k);
}

int check_all(void) {
    byte *data = pages + SPAN;
    byte *end = data + SPAN;
    if (protect(pages, SPAN, 0) || protect(end, SPAN, 0)) return 1;
    if (!status(both)) return 2;
    for (unsigned k = 0; k < 256; ++k)
        if (!status(variants[k])) return 3;
    const unsigned lengths[] = {0, 1, 7, 8, 15, 16, 17, 31, 32, 33,
                                255, 256, 257, 4095, 4096, 4097, 32768, 65534, 65535};
    for (unsigned mode = 0; mode < 6; ++mode) {
        if (protect(data, SPAN, 3)) return 4;
        unsigned state = 0x3761ae25u;
        for (unsigned i = 0; i < SPAN; ++i) {
            state = 1664525u * state + 1013904223u;
            data[i] = mode == 0 ? 10 : mode == 1 ? 128 : mode == 2 ? 192 :
                      mode == 3 ? 255 : mode == 4 ? (byte)i : (byte)(state >> 24);
        }
        if (protect(data, SPAN, 1)) return 5;
        for (unsigned j = 0; j < sizeof(lengths) / sizeof(*lengths); ++j) {
            unsigned n = lengths[j];
            if (!agree(both, data, n, 10) || !agree(both, end - n, n, 10)) return 6;
        }
        for (unsigned k = 0; k < 256; ++k) {
            fn count = variants[k];
            for (unsigned n = 0; n <= 64; ++n) {
                if (!agree(count, end - n, n, k)) return 7;
            }
            if (!agree(count, data, 65535, k)) return 8;
        }
    }
    /* Every needle gets a max-length stream of itself. */
    for (unsigned k = 0; k < 256; ++k) {
        if (protect(data, SPAN, 3)) return 9;
        for (unsigned i = 0; i < SPAN; ++i) data[i] = (byte)k;
        if (protect(data, SPAN, 1)) return 10;
        if (!agree(variants[k], data + 1, 65535, k)) return 11;
    }
    return 0;
}

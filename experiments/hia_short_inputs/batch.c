#include <stdint.h>
#include <stddef.h>
#include <string.h>

typedef uint64_t (*kernel)(const uint8_t *, size_t, uint8_t *, size_t, uint32_t);

/* One timed call crosses the host boundary. Every chunk uses the same function
 * pointer and transfers its returned state to the next chunk. */
int batch(kernel run, const uint8_t *p, size_t bytes, uint8_t *q,
          size_t capacity, size_t step, uint32_t state) {
    if (!run || !bytes || !step || state > 2 || step > 1048576 ||
        bytes > (1u << 26) || capacity != bytes + 8*((bytes+step-1)/step)) return 1;
    size_t tail = bytes;
    for (size_t i = 0; i < bytes; i += step) {
        size_t n = bytes-i < step ? bytes-i : step;
        uint64_t result = run(p+i, n, q+i, n, state);
        memcpy(q+tail, &result, 8);
        tail += 8;
        state = (uint32_t)result;
    }
    return 0;
}

static uint8_t mark(uint8_t b, uint32_t *s) {
    if (*s == 2) { *s = 1; return 0; }
    if (*s == 1) {
        if (b == '"') { *s = 0; return 2; }
        *s = b == '\\' ? 2 : 1;
        return 0;
    }
    if (b == '"') { *s = 1; return 1; }
    return b == '{' || b == '}' || b == '[' || b == ']' || b == ':' || b == ',' ? b : 0;
}

/* Independent finite checks precede timing. Deliberately unaligned buffers. */
int validate(kernel run) {
    uint8_t input[96], output[96], expected[96];
    uint8_t *p = input+1, *q = output+3;
    int calls = 0;
    for (uint32_t seed = 0; seed < 3; ++seed) {
        for (unsigned key = 0; key < 65536; ++key) {
            p[0] = (uint8_t)key;
            p[1] = key >> 8;
            uint32_t state = seed;
            uint8_t lo = mark(p[0], &state);
            uint8_t hi = mark(p[1], &state);
            q[-1] = q[2] = 165;
            if (run(p, 2, q, 2, seed) != state || q[0] != lo || q[1] != hi ||
                q[-1] != 165 || q[2] != 165) return -1;
            ++calls;
        }
        for (unsigned n = 0; n <= 64; ++n) {
            for (unsigned k = 0; k < 256; ++k) {
                memset(output, 165, sizeof output);
                memset(expected, 165, sizeof expected);
                uint32_t state = seed;
                for (unsigned j = 0; j < n; ++j) {
                    p[j] = (k + j*17 + j*j) & 255;
                    expected[3+j] = mark(p[j], &state);
                }
                if (run(p, n, q, n, seed) != state || memcmp(output, expected, sizeof output)) return -2;
                ++calls;
            }
        }
    }
    for (size_t n = 1; n <= 16; ++n) {
        memset(output, 165, sizeof output);
        memset(expected, 165, sizeof expected);
        if (run(NULL,n,q,n,0) != (2ull<<32) || run(p,n,NULL,n,0) != (2ull<<32) ||
            run(q,n,q,n,0) != (4ull<<32) || run(p,n,q,n-1,0) != 8 ||
            run(p,n,q,n,3) != 8 || memcmp(output, expected, sizeof output)) return -3;
        calls += 5;
    }
    return calls;
}

/* Independent execution model for the four pinned assembly-time HIA functions. */
#ifndef WITNESS_SPAN_H
#define WITNESS_SPAN_H
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
typedef struct {
    unsigned char *p;
    uint64_t n;
    unsigned writable;
} Span;

static inline void check(int ok) { if (!ok) abort(); }
static inline unsigned char *at(Span b, uint64_t i, uint64_t size, unsigned write) {
    check(i <= b.n && size <= b.n - i && (!write || b.writable));
    return b.p + i;
}
static inline uint8_t byte_at(Span b, uint64_t i) {
    return *at(b, i, 1, 0);
}
static inline void put_byte(Span b, uint64_t i, uint8_t v) {
    *at(b, i, 1, 1) = v;
}
static inline uint64_t word_at(Span b, uint64_t i) {
    const unsigned char *p = at(b, i, 8, 0);
    uint64_t v = 0;
    for (unsigned j = 0; j < 8; ++j) v |= (uint64_t)p[j] << (8*j);
    return v;
}
static inline void put_word(Span b, uint64_t i, uint64_t value) {
    unsigned char *p = at(b, i, 8, 1);
    for (unsigned j = 0; j < 8; ++j) p[j] = (unsigned char)(value >> (8*j));
}
static inline void fill(Span b, uint64_t i, uint64_t size, uint8_t v) {
    memset(at(b, i, size, 1), v, size);
}
static inline uint64_t shl64(uint64_t a, uint64_t b) { check(b < 64); return a << b; }
static inline uint64_t shr64(uint64_t a, uint64_t b) { check(b < 64); return a >> b; }
static inline uint64_t div64(uint64_t a, uint64_t b) { check(b != 0); return a / b; }
static inline uint64_t rem64(uint64_t a, uint64_t b) { check(b != 0); return a % b; }

uint32_t normalize(Span, Span, Span);
uint32_t emit(Span, Span, Span);
uint32_t pack(Span, Span, Span);
uint32_t link_image(Span, Span, Span);
#endif

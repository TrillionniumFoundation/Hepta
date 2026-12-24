/* Test-only independent native MXCSR observer, never part of emitted HIA leaf. */
#include <stdint.h>
#include <xmmintrin.h>
#include <string.h>
struct pair { uint64_t status, bits; };
typedef struct pair (*leaf_fn)(uint64_t, uint64_t);

uint32_t supported_mxcsr_mask(void) {
    unsigned char state[512] __attribute__((aligned(16)));
    __asm__ volatile("fxsave %0" : "=m"(state));
    uint32_t mask;
    memcpy(&mask, state + 28, sizeof(mask));
    return mask ? mask : 0xffbfU;
}

int observe_leaf(leaf_fn leaf, uint64_t a, uint64_t b, uint32_t chosen,
                 uint64_t *status, uint64_t *bits, uint32_t *before, uint32_t *after) {
    uint32_t original = _mm_getcsr();
    if (chosen & ~supported_mxcsr_mask()) return -1;
    _mm_setcsr(chosen);
    *before = _mm_getcsr();
    struct pair answer = leaf(a,b);
    *after = _mm_getcsr();
    _mm_setcsr(original);
    *status = answer.status;
    *bits = answer.bits;
    return _mm_getcsr() == original ? 0 : -2;
}

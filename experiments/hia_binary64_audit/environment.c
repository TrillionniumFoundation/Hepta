/* Observe the floating point environment immediately across one real call. */
#include <stdint.h>
#include <xmmintrin.h>
typedef uint64_t (*scalar)(uint64_t, uint64_t);
uint32_t observe(scalar f, uint64_t a, uint64_t b, uint32_t incoming, uint64_t* y) {
    uint32_t original = _mm_getcsr();
    _mm_setcsr(incoming);
    *y = f(a, b);
    uint32_t result = _mm_getcsr();
    _mm_setcsr(original);
    return result;
}

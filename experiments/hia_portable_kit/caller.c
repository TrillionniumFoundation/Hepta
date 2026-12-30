/* Exercise the same four generated headers and symbols on each target. */
#include "shift.h"
#include "flow_exchange.h"
#include "fold_bytes.h"
#include "copy_slice.h"

int kit_example(void) {
    const uint8_t src[6] = { 0, 'H', 'I', 'A', 255, 0 };
    uint8_t dst[6] = { 85, 85, 85, 85, 85, 85 };
    if (shift(250) != 45 || shift(0) != 51) return 1;
    if (flow_exchange(7, 19, 3) != 19 || flow_exchange(7, 19, 4) != 7) return 2;
    uint32_t value = 17;
    for (unsigned i = 0; i != 6; ++i) value = value * 257u + src[i];
    if (fold_bytes(src, 6, 17, 257) != value || fold_bytes(0, 0, 17, 257) != 17) return 3;
    if (copy_slice(src, 6, dst, 6, 1, 3) != 3) return 4;
    if (dst[0] != 85 || dst[1] != 'H' || dst[2] != 'I' || dst[3] != 'A'
        || dst[4] != 85 || dst[5] != 85) return 5;
    if (copy_slice(src, 65536, dst, 6, 1, 3) != (UINT64_C(1) << 32)) return 6;
    if (copy_slice(0, 6, dst, 6, 1, 3) != (UINT64_C(2) << 32)) return 7;
    if (copy_slice((const uint8_t *)UINTPTR_MAX, 1, dst, 6, 0, 1) != (UINT64_C(3) << 32)) return 8;
    if (copy_slice(dst, 6, dst+1, 5, 1, 3) != (UINT64_C(4) << 32)) return 9;
    if (dst[0] != 85 || dst[1] != 'H' || dst[2] != 'I' || dst[3] != 'A'
        || dst[4] != 85 || dst[5] != 85) return 10;
    return 0;
}

#ifdef HIA_KIT_MAIN
int main(void) { return kit_example(); }
#endif

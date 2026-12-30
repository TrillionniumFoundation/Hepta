// Common loop over previously registered borrowed-buffer kernels.
#include <stdint.h>
#include <stddef.h>
#include <string.h>

typedef uint64_t (*Task)(const uint8_t *, size_t, uint8_t *, size_t, uint32_t);

int batch(Task call, int histogram, const uint8_t *data, size_t size,
          uint8_t *out, size_t capacity, size_t step) {
    if (!call || !data || !out || !size || size > (1u << 30) ||
        !step || step > (1u << 20) || (histogram != 0 && histogram != 1)) return 1;
    size_t chunks = (size+step-1)/step;
    size_t written = histogram ? chunks*2048 : size;
    if (capacity != written+8*chunks) return 2;
    uint32_t state = 0;
    for (size_t i = 0; i < chunks; ++i) {
        size_t offset = i*step;
        size_t n = size-offset < step ? size-offset : step;
        uint8_t *dest = out + (histogram ? i*2048 : offset);
        uint64_t code = call(data+offset, n, dest, histogram ? 2048 : n, state);
        memcpy(out + written + 8*i, &code, 8);
        state = histogram ? 0 : (uint32_t)code;
    }
    return 0;
}

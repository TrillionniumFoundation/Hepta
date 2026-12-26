#include <cstdint>

// The same full-width entry and return as the HIA leaf.
extern "C" std::uint64_t affine(std::uint64_t x) {
    return (3 * (x & 255) + 1) & 255;
}

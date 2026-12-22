#include <cstdint>
extern "C" std::uint8_t affine(std::uint8_t x) {
    return static_cast<std::uint8_t>(3u * static_cast<unsigned>(x) + 1u);
}

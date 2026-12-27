#include <cstdint>
extern "C" std::uint32_t calculate(std::uint32_t x, std::uint32_t y) {
    return x < y ? x : y;
}

#include <cstdint>

extern "C" std::uint64_t cppfast_choose(std::uint64_t value, std::uint64_t flag) {
    auto step = static_cast<std::uint32_t>(value) + 1u;
    return flag & 1 ? step : step + step;
}

extern "C" std::uint64_t cppfast_fold(std::uint64_t value) {
    const std::uint64_t n = static_cast<std::uint32_t>(value);
    const auto half = n * (n + 1) >> 1;
    return half < UINT32_MAX ? half : UINT32_MAX;
}

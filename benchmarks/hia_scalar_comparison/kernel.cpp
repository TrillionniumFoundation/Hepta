#include <cstdint>

extern "C" std::uint64_t calculate(std::uint64_t input) {
    const auto x = static_cast<std::uint8_t>(input);
#if defined(OFFSET)
    return static_cast<std::uint8_t>(x + 7);
#elif defined(AFFINE)
    return static_cast<std::uint8_t>(x * 3 + 1);
#elif defined(MIX)
    return static_cast<std::uint8_t>((((x + 7) ^ 165) & 191) - 19);
#else
#error "Select a kernel"
#endif
}

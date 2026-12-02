// C++20 release baselines for the same valid-input C ABI and workload.
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <numeric>

namespace {
void range(const void* pointer, std::uint64_t extent, std::uint64_t n) {
    const auto address = reinterpret_cast<std::uintptr_t>(pointer);
    if (n > extent || (n != 0 && (pointer == nullptr || address + n < address)))
        std::abort();
}
}

extern "C" {
__attribute__((noinline)) std::uint64_t reference_sum(
        const std::uint8_t* source, std::uint64_t extent, std::uint64_t n) {
    range(source, extent, n);
    if (n == 0) return 0;
    return std::accumulate(source, source + n, std::uint64_t{0});
}

__attribute__((noinline)) std::uint64_t reference_zero(
        const std::uint8_t* source, std::uint64_t extent, std::uint64_t n) {
    range(source, extent, n);
    if (n == 0) return 1;
    const auto bits = std::accumulate(source, source + n, std::uint8_t{0},
        [](std::uint8_t left, std::uint8_t right) {
            return static_cast<std::uint8_t>(left | right);
        });
    return bits == 0;
}

__attribute__((noinline)) std::uint64_t reference_copy(
        std::uint8_t* destination, std::uint64_t destination_extent,
        const std::uint8_t* source, std::uint64_t source_extent, std::uint64_t n) {
    range(destination, destination_extent, n);
    range(source, source_extent, n);
    if (n == 0) return 0;
    const auto dst = reinterpret_cast<std::uintptr_t>(destination);
    const auto src = reinterpret_cast<std::uintptr_t>(source);
    if (dst < src + n && src < dst + n) std::abort();
    std::memcpy(destination, source, n);
    return n;
}
}

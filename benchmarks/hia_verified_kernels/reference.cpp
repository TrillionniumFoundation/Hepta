// Release C++ baseline for the existing C ABI and valid-input workload.
// Pointer lifetime is the caller's obligation, as in the C and Rust baselines.
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <numeric>

static void range(const void* pointer, std::uint64_t extent, std::uint64_t count) {
    const auto address = reinterpret_cast<std::uintptr_t>(pointer);
    if (count > extent || (count && (!pointer || address + count < address))) {
        std::abort();
    }
}

extern "C" __attribute__((noinline)) std::uint64_t
reference_madd(std::uint64_t a, std::uint64_t b, std::uint64_t c) {
    return a * b + c;
}

extern "C" __attribute__((noinline)) std::uint64_t
reference_sum(const std::uint8_t* pointer, std::uint64_t extent, std::uint64_t count) {
    range(pointer, extent, count);
    if (!count) return 0;
    return std::accumulate(pointer, pointer + count, std::uint64_t{0});
}

extern "C" __attribute__((noinline)) std::uint64_t
reference_zero(const std::uint8_t* pointer, std::uint64_t extent, std::uint64_t count) {
    range(pointer, extent, count);
    if (!count) return 1;
    const auto combined = std::accumulate(pointer, pointer + count, std::uint8_t{0},
        [](std::uint8_t left, std::uint8_t right) {
            return static_cast<std::uint8_t>(left | right);
        });
    return combined == 0;
}

extern "C" __attribute__((noinline)) std::uint64_t
reference_copy(std::uint8_t* destination, std::uint64_t destination_extent,
               const std::uint8_t* source, std::uint64_t source_extent,
               std::uint64_t count) {
    range(destination, destination_extent, count);
    range(source, source_extent, count);
    if (!count) return 0;
    const auto d = reinterpret_cast<std::uintptr_t>(destination);
    const auto s = reinterpret_cast<std::uintptr_t>(source);
    if (d < s + count && s < d + count) std::abort();
    std::memcpy(destination, source, count);
    return count;
}

// Strong release C++ standard-library references, not renamed C sources.
// The admitted benchmark domain is the same 0..65536-byte live, nonoverlapping
// foreign-buffer workload as the retained C/Rust references. FFI liveness is
// supplied by the driver; these checks do not establish arbitrary ownership.
#include <algorithm>
#include <cstdint>
#include <cstdlib>
#include <execution>
#include <functional>
#include <limits>
#include <numeric>

static_assert(sizeof(std::uintptr_t) == sizeof(std::uint64_t));

static void range(const void* pointer, std::uint64_t extent, std::uint64_t n) {
    const auto address = reinterpret_cast<std::uintptr_t>(pointer);
    if (n > extent || (n && (!pointer || n > std::numeric_limits<std::uintptr_t>::max() - address)))
        std::abort();
}

extern "C" __attribute__((noinline)) std::uint64_t reference_madd(
    std::uint64_t a, std::uint64_t b, std::uint64_t c) {
    return a * b + c;
}

extern "C" __attribute__((noinline)) std::uint64_t reference_sum(
    const std::uint8_t* pointer, std::uint64_t extent, std::uint64_t n) {
    range(pointer, extent, n);
    if (!n) return 0;
    // Convert each byte before addition: no accidental byte-sized accumulator.
    // Unsigned addition is associative modulo 2^64 under unsequenced reduction.
    return std::transform_reduce(std::execution::unseq, pointer, pointer + n,
        std::uint64_t{0}, std::plus<std::uint64_t>{},
        [](std::uint8_t byte) noexcept { return std::uint64_t{byte}; });
}

extern "C" __attribute__((noinline)) std::uint64_t reference_zero(
    const std::uint8_t* pointer, std::uint64_t extent, std::uint64_t n) {
    range(pointer, extent, n);
    if (!n) return 1;
    const auto combined = std::transform_reduce(std::execution::unseq,
        pointer, pointer + n, std::uint8_t{0}, std::bit_or<std::uint8_t>{},
        [](std::uint8_t byte) noexcept { return byte; });
    return combined == 0;
}

extern "C" __attribute__((noinline)) std::uint64_t reference_copy(
    std::uint8_t* destination, std::uint64_t destination_extent,
    const std::uint8_t* source, std::uint64_t source_extent, std::uint64_t n) {
    range(destination, destination_extent, n);
    range(source, source_extent, n);
    if (!n) return 0;
    const auto d = reinterpret_cast<std::uintptr_t>(destination);
    const auto s = reinterpret_cast<std::uintptr_t>(source);
    if (d < s + n && s < d + n) std::abort();
    std::copy_n(source, n, destination);
    return n;
}

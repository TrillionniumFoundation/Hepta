// Independent C++17 producer for the same valid-input work and C ABI.
// Actual compilation, compiler identity, complete functional checks and
// every timing row are separate required observations. This source is not
// evidence that those operations occurred.
#include <cstdint>
#include <cstdlib>
#include <cstring>

static void range(const void* pointer, std::uint64_t extent, std::uint64_t count) {
    const auto address = reinterpret_cast<std::uintptr_t>(pointer);
    if (count > extent || (count && (!pointer || address + count < address))) {
        std::abort();
    }
}

extern "C" {

__attribute__((noinline))
std::uint64_t reference_madd(std::uint64_t a, std::uint64_t b, std::uint64_t c) {
    return a * b + c;
}

__attribute__((noinline))
std::uint64_t reference_sum(const std::uint8_t* source, std::uint64_t extent,
                          std::uint64_t count) {
    range(source, extent, count);
    std::uint64_t result = 0;
    for (std::uint64_t index = 0; index < count; ++index) {
        result += source[index];
    }
    return result;
}

__attribute__((noinline))
std::uint64_t reference_zero(const std::uint8_t* source, std::uint64_t extent,
                           std::uint64_t count) {
    range(source, extent, count);
    std::uint8_t result = 0;
    for (std::uint64_t index = 0; index < count; ++index) {
        result |= source[index];
    }
    return result == 0;
}

__attribute__((noinline))
std::uint64_t reference_copy(std::uint8_t* destination, std::uint64_t destination_extent,
                           const std::uint8_t* source, std::uint64_t source_extent,
                           std::uint64_t count) {
    range(destination, destination_extent, count);
    range(source, source_extent, count);
    const auto dst = reinterpret_cast<std::uintptr_t>(destination);
    const auto src = reinterpret_cast<std::uintptr_t>(source);
    if (count && dst < src + count && src < dst + count) {
        std::abort();
    }
    if (count) {
        std::memcpy(destination, source, count);
    }
    return count;
}

}  // extern "C"

#include <cstddef>
#include <cstdint>
#include <cstdlib>

extern "C" std::uint8_t affine(std::uint8_t x) {
    return static_cast<std::uint8_t>(3u * static_cast<unsigned>(x) + 1u);
}

extern "C" std::uint64_t affine_buffer(const std::uint8_t* input, std::uint64_t input_size,
                                      std::uint8_t* output, std::uint64_t output_size,
                                      std::uint8_t* workspace, std::uint64_t workspace_size) {
    (void)workspace;
    (void)workspace_size;
    if (input_size < 1 || output_size < 1) std::abort();
    const auto value = static_cast<std::uint8_t>(3u * static_cast<unsigned>(input[0]) + 1u);
    output[0] = value;
    return value;
}

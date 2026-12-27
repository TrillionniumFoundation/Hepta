#include <cstdint>

extern "C" std::uint64_t cpp_choose(std::uint64_t input, std::uint64_t flag) {
    const auto x = static_cast<std::uint32_t>(input);
    const std::uint32_t answer = flag & 1 ? x + 1u : x + x + 2u;
    return answer;
}

extern "C" std::uint64_t cpp_fold(std::uint64_t input) {
    auto k = static_cast<std::uint32_t>(input);
    std::uint32_t total = 0;
    while (k != 0) {
        const std::uint32_t next = total + k;
        total = total < next ? next : total;
        --k;
    }
    return total;
}

#include <cstdint>
#include <limits>

using Byte = std::uint8_t;

static bool name_start(Byte c) {
    return (c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z') || c == '_';
}

static bool digit(Byte c) { return c >= '0' && c <= '9'; }

// The caller owns the readable region. Numeric checks precede all dereferences.
extern "C" std::uint64_t cpp_count_tokens(const Byte *p, std::uint64_t length) {
    static_assert(sizeof(std::uintptr_t) == 8);
    if (length > (1u << 20)) return 1ull << 32;
    if (length == 0) return 0;
    if (p == nullptr) return 2ull << 32;
    if (reinterpret_cast<std::uintptr_t>(p) > UINTPTR_MAX - length) return 3ull << 32;

    const Byte *end = p + length;
    std::uint32_t count = 0;
    while (p != end) {
        const Byte c = *p++;
        if (c == ' ' || c == '\t' || c == '\n' || c == '\r') continue;
        if (name_start(c)) {
            while (p != end && (name_start(*p) || digit(*p) || *p == '.')) ++p;
        } else if (digit(c)) {
            while (p != end && digit(*p)) ++p;
        } else if (c == '"') {
            for (;;) {
                if (p == end) return UINT32_MAX;
                const Byte b = *p++;
                if (b == '"') break;
                if (b == '\\') {
                    if (p == end) return UINT32_MAX;
                    switch (*p++) {
                    case '\\': case '"': case '/': case 'b':
                    case 'f': case 'n': case 'r': case 't': break;
                    default: return UINT32_MAX;
                    }
                } else if (b < 32 || b > 126) {
                    return UINT32_MAX;
                }
            }
        } else {
            switch (c) {
            case '(': case ')': case '{': case '}': case '[': case ']':
            case ',': case ':': case '=': case '-': case '>': break;
            default: return UINT32_MAX;
            }
        }
        ++count;
    }
    return count;
}

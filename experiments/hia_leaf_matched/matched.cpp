#include <cstdint>
#include <cstring>

static constexpr uint64_t LIMIT = 1u << 20;
static inline uint64_t boundary(const uint8_t* p, uint64_t n, uint8_t* q, uint64_t m) {
    const uintptr_t a = reinterpret_cast<uintptr_t>(p), b = reinterpret_cast<uintptr_t>(q);
    if (n > LIMIT) return 1ull << 32;
    if (n && !p) return 2ull << 32;
    if (a > UINTPTR_MAX-n) return 3ull << 32;
    if (m > LIMIT) return 1ull << 32;
    if (m && !q) return 2ull << 32;
    if (b > UINTPTR_MAX-m) return 3ull << 32;
    if (n && m && a < b+m && b < a+n) return 4ull << 32;
    return 0;
}

extern "C" uint64_t histogram(const uint8_t* p, uint64_t n, uint8_t* q, uint64_t m, uint32_t seed) {
    if (auto status = boundary(p, n, q, m)) return status;
    if (m != 2048 || seed) return 8;
    auto inc = [q](uint8_t byte) {
        uint8_t* slot = q + 8u * byte;
        uint64_t value;
        std::memcpy(&value, slot, 8);
        ++value;
        std::memcpy(slot, &value, 8);
    };
    uint64_t i = 0;
    for (; n-i >= 8; i+=8) {
        inc(p[i]); inc(p[i+1]); inc(p[i+2]); inc(p[i+3]);
        inc(p[i+4]); inc(p[i+5]); inc(p[i+6]); inc(p[i+7]);
    }
    for (; i < n; ++i) inc(p[i]);
    return 0;
}

struct Transitions {
    uint16_t table[256][4]{};
    constexpr Transitions() {
        for (unsigned b = 0; b < 256; ++b) {
            bool structural = b == '{' || b == '}' || b == '[' || b == ']' || b == ':' || b == ',';
            table[b][0] = b == 34 ? 257 : structural ? b : 0;
            table[b][1] = b == 34 ? 2 : b == 92 ? 512 : 256;
            table[b][2] = 256;
        }
    }
};
static constexpr Transitions steps;

extern "C" uint64_t json_marks(const uint8_t* p, uint64_t n, uint8_t* q, uint64_t m, uint32_t state) {
    if (auto status = boundary(p, n, q, m)) return status;
    if (m != n || state > 2) return 8;
    for (uint64_t i = 0; i < n; ++i) {
        uint16_t entry = steps.table[p[i]][state];
        q[i] = static_cast<uint8_t>(entry);
        state = entry >> 8;
    }
    return state;
}

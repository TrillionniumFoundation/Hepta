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
    for (uint64_t i = 0; i < n; ++i) {
        uint8_t* slot = q + 8u*p[i];
        uint64_t value;
        std::memcpy(&value, slot, 8);
        ++value;
        std::memcpy(slot, &value, 8);
    }
    return 0;
}

extern "C" uint64_t json_marks(const uint8_t* p, uint64_t n, uint8_t* q, uint64_t m, uint32_t state) {
    if (auto status = boundary(p, n, q, m)) return status;
    if (m != n || state > 2) return 8;
    for (uint64_t i = 0; i < n; ++i) {
        uint8_t byte = p[i], mark = 0;
        if (state == 2) state = 1;
        else if (state == 1) {
            if (byte == '"') { mark = 2; state = 0; }
            else if (byte == '\\') state = 2;
        } else switch (byte) {
            case '"': mark = 1; state = 1; break;
            case '{': case '}': case '[': case ']': case ':': case ',': mark = byte; break;
        }
        q[i] = mark;
    }
    return state;
}

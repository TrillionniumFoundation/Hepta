#include <cstdint>
using std::uint64_t;

extern "C" uint64_t add7(uint64_t x) { return x + 7; }
extern "C" uint64_t quadratic(uint64_t x) { return x * x + 7; }
extern "C" uint64_t iterate(uint64_t x) {
    for (int i = 0; i < 32; ++i)
        x = x * x + 7;
    return x;
}

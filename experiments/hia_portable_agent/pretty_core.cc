// This function receives freshly verified canonical Core bytes, never submitted JSON.
#include <cstddef>
#include <cstring>

using byte = unsigned char;
using std::size_t;

static inline byte* indent(byte* p, unsigned depth) {
    *p++ = '\n';
    std::memset(p, ' ', 2*depth);
    return p+2*depth;
}

extern "C" size_t render(const byte* __restrict src, size_t n,
                         byte* __restrict dst, size_t cap) {
    if (!n || n > 262144 || cap < 132) return 0;
    byte* p = dst;
    const byte* limit = dst+(cap < 1048576 ? cap : 1048576)-132;
    unsigned depth = 0;
    bool quoted = false, escape = false;
    for (size_t i = 0; i < n; ++i) {
        if (p > limit) return 0;
        byte b = src[i];
        if (quoted) {
            *p++ = b;
            if (escape) escape = false;
            else if (b == '"') quoted = false;
            else if (b == '\\') escape = true;
            continue;
        }
        switch (b) {
        case '"':
            quoted = true;
            *p++ = b;
            break;
        case '[': case '{':
            if (i+1 == n || depth == 64) return 0;
            *p++ = b;
            if (src[i+1] == b+2) *p++ = src[++i];
            else p = indent(p, ++depth);
            break;
        case ']': case '}':
            if (depth == 0) return 0;
            p = indent(p, --depth);
            *p++ = b;
            break;
        case ',':
            *p++ = b;
            p = indent(p, depth);
            break;
        case ':':
            *p++ = b;
            *p++ = ' ';
            break;
        default:
            *p++ = b;
        }
    }
    if (depth || quoted) return 0;
    *p++ = '\n';
    return size_t(p-dst);
}

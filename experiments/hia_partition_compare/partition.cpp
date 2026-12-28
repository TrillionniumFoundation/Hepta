// Process one already-admitted HIA assembly frame. The scanner is not a verifier.
#include <algorithm>
#include <array>
#include <bit>
#include <cerrno>
#include <cstdint>
#include <cstring>
#include <string_view>
#include <unistd.h>

namespace {
using std::size_t;
using std::string_view;
using Byte = std::uint8_t;
using Word = std::uint64_t;
constexpr size_t limit = 1u << 20;
constexpr size_t capacity = 256;

struct Function {
    Word weight, begin, end;
    unsigned index, low, component;
    bool active;
    Byte calls[capacity];
};
struct Group { Word weight, owner; };

struct Plan {
    Function functions[capacity];
    Group groups[capacity];
    unsigned stack[capacity];
    unsigned size, depth, sequence, components, parts;

    // Sentinel 256 cannot be a legal rank, argument or call target.
    static unsigned number(string_view text, char terminator) {
        unsigned value = 0;
        for (unsigned j = 0; j < text.size() && j <= 3; ++j) {
            if (text[j] == terminator)
                return j && (j == 1 || text.front() != '0') ? value : 256;
            unsigned digit = static_cast<unsigned>(text[j] - '0');
            if (digit > 9) break;
            value = value * 10 + digit;
        }
        return 256;
    }

    bool operation(Function &fn, string_view line) {
        size_t eq = line.find('=');
        if (eq == string_view::npos) return true;
        ++fn.weight;
        if (line.size() - eq < 7 || line.substr(eq + 2, 5) != "call(") return true;
        size_t f = line.rfind('f', line.size() - 3);
        if (f == string_view::npos || f <= eq || f + 3 >= line.size() || !line.ends_with("\"}"))
            return false;
        unsigned target = number(line.substr(f + 1), '"');
        if (target == 0 || target >= capacity) return false;
        fn.calls[target] = 1;
        return true;
    }

    bool scan(string_view source) {
        size_t at = 0;
        bool open = false;
        while (at != source.size()) {
            size_t end = source.find('\n', at);
            if (end == string_view::npos) return false;
            string_view line = source.substr(at, end - at);
            if (at == 0) {
                if (line.size() < 32 || line.front() != 'h') return false;
            } else if (line.starts_with("fn f")) {
                if (open || size == capacity || number(line.substr(4), '(') != size) return false;
                functions[size++].begin = at;
                open = true;
            } else if (line == "end") {
                if (!open) return false;
                functions[size - 1].end = end + 1;
                open = false;
            } else if (!line.empty() && (!open || !operation(functions[size - 1], line))) {
                return false;
            }
            at = end + 1;
        }
        return !open && size >= parts;
    }

    // Dense rows are also the final call matrix. memchr skips absent edges in bulk.
    bool visit(unsigned v) {
        auto &fn = functions[v];
        fn.low = fn.index = ++sequence;
        fn.active = true;
        stack[depth++] = v;
        const Byte *next = fn.calls, *last = next + capacity;
        while (next != last) {
            const void *one = std::memchr(next, 1, last - next);
            if (!one) break;
            auto target = static_cast<const Byte *>(one);
            unsigned j = target - fn.calls;
            if (j >= size) return false;
            auto &child = functions[j];
            if (child.index == 0) {
                if (!visit(j)) return false;
                fn.low = std::min(fn.low, child.low);
            } else if (child.active) {
                fn.low = std::min(fn.low, child.index);
            }
            next = target + 1;
        }
        if (fn.low == fn.index) {
            unsigned u;
            do {
                u = stack[--depth];
                auto &member = functions[u];
                member.active = false;
                member.component = components;
                groups[components].weight += member.weight;
            } while (u != v);
            ++components;
        }
        return true;
    }

    bool assign() {
        // Calls into f0 were excluded. Starting at its ascending callees visits
        // exactly the same subtrees, leaving f0 for the final singleton.
        for (unsigned i = 1; i < capacity; ++i) {
            if (functions[0].calls[i] && (i >= size || (!functions[i].index && !visit(i))))
                return false;
        }
        for (unsigned i = 1; i < size; ++i)
            if (!functions[i].index && !visit(i)) return false;
        if (!visit(0) || depth || sequence != size || components < parts) return false;
        Word remaining = 0;
        for (unsigned i = 0; i < components; ++i) remaining += groups[i].weight;
        unsigned pos = 0;
        for (unsigned p = 0; p < parts; ++p) {
            unsigned free = parts - p;
            Word target = (remaining + free - 1) / free;
            Word used = 0;
            do {
                auto &g = groups[pos++];
                g.owner = p;
                used += g.weight;
            } while (pos <= components - free && (free == 1 || used < target));
            remaining -= used;
        }
        return remaining == 0 && pos == components;
    }

    size_t serialize(Byte *out) const {
        static_assert(std::endian::native == std::endian::little);
        Byte *cursor = out;
        auto word = [&](Word x) { std::memcpy(cursor, &x, sizeof x); cursor += sizeof x; };
        word(size);
        word(components);
        word(parts);
        for (unsigned i = 0; i < size; ++i) {
            const auto &fn = functions[i];
            word(fn.weight);
            word(fn.begin);
            word(fn.end);
            word(fn.component);
            word(groups[fn.component].owner);
        }
        for (unsigned i = 0; i < size; ++i) {
            const auto &fn = functions[i];
            const Word owner = groups[fn.component].owner;
            const Byte *cursor_edge = fn.calls, *end = cursor_edge + size;
            while (cursor_edge < end) {
                const void *one = std::memchr(cursor_edge, 1, end - cursor_edge);
                if (!one) break;
                auto hit = static_cast<const Byte *>(one);
                if (groups[functions[hit - fn.calls].component].owner > owner) return 0;
                cursor_edge = hit + 1;
            }
            std::memcpy(cursor, fn.calls, size);
            cursor += size;
        }
        return cursor - out;
    }
};

Plan plan{};
char input[limit + 1];
Byte output[24 + 40 * capacity + capacity * capacity];
}

int main() {
    size_t used = 0;
    while (used < sizeof input) {
        auto n = ::read(0, input + used, sizeof input - used);
        if (n == 0) break;
        if (n < 0) {
            if (errno == EINTR) continue;
            return 2;
        }
        used += n;
    }
    if (used < 36 || used > limit) return 2;
    plan.parts = static_cast<Byte>(input[0]);
    if (plan.parts < 2 || plan.parts > 64 || !plan.scan({input + 1, used - 1}) || !plan.assign())
        return 2;
    size_t length = plan.serialize(output);
    if (length == 0) return 2;
    for (size_t at = 0; at < length;) {
        auto n = ::write(1, output + at, length - at);
        if (n <= 0) {
            if (n < 0 && errno == EINTR) continue;
            return 2;
        }
        at += n;
    }
}

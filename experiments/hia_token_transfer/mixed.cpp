        // x86-64 is little-endian. memcpy permits any input alignment.
        constexpr std::uint64_t rep = 0x0101010101010101ull;
        constexpr std::uint64_t high = 128*rep;
        std::uint64_t prior = 0;
        while (end-p >= 8) {
            std::uint64_t x;
            std::memcpy(&x, p, sizeof(x));
            const auto a = x & (127*rep);
            const auto f = x & (95*rep);
            const auto neq = [](std::uint64_t w, std::uint64_t c) { return (w ^ (c*rep)) + 127*rep; };
            const auto heads = ((f+63*rep) ^ (f+37*rep)) | ~neq(a, 95);
            const auto d = a ^ rep;
            const auto names = heads | ((d+81*rep) ^ (d+70*rep));
            const auto continuing = ((names << 8) | prior) & names;
            const auto counted = neq(a, 32) & neq(a, 10) & ~continuing;
            const auto uncommon = neq(x & (58*rep), 40) & neq(a, 58) & neq(x & (63*rep), 61);
            const auto slow = (x | (uncommon & counted & ~heads)) & high;
            const auto first = slow & -slow;
            count += static_cast<std::uint32_t>(((counted & (first-1) & high) >> 7)*rep >> 56);
            if (slow) {
                p += __builtin_ctzll(slow)/8;
                prior = 0;
                if (end-p >= 25 && *p == '{') {
                    ++p;
                    ++count;
                    if (std::memcmp(p, "\"value\":", 8) == 0) {
                        p += 8;
                        count += 2;
                    } else if (std::memcmp(p, "\"function\":\"", 12) == 0) {
                        p += 11;
                        count += 2;
                    } else if (std::memcmp(p, "\"mode\":\"", 8) == 0) {
                        p += 7;
                        count += 2;
                    }
                    continue;
                }
                break;
            }
            prior = names >> 56;
            p += 8;
        }
        if ((prior & 128) != 0)
            while (p != end && (name_start(*p) || digit(*p) || *p == '.')) ++p;
        if (p == end) break;

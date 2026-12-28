        int prior = 0;
        while (end-p >= 16) {
            const __m128i x = _mm_loadu_si128(reinterpret_cast<const __m128i_u *>(p));
            const auto a = _mm_and_si128(x, _mm_set1_epi8(127));
            const auto folded = _mm_and_si128(a, _mm_set1_epi8(95));
            const auto eq = [](__m128i v, char c) { return _mm_cmpeq_epi8(v, _mm_set1_epi8(c)); };
            const auto within = [](__m128i v, char lo, char hi) {
                return _mm_and_si128(_mm_cmpgt_epi8(v, _mm_set1_epi8(lo)),
                                     _mm_cmpgt_epi8(_mm_set1_epi8(hi), v));
            };
            const auto heads = _mm_or_si128(within(folded, 64, 91), eq(a, 95));
            const auto numbers = within(_mm_xor_si128(a, _mm_set1_epi8(1)), 46, 58);
            const auto names = _mm_or_si128(heads, numbers);
            const auto previous = _mm_or_si128(_mm_slli_si128(names, 1), _mm_cvtsi32_si128(prior));
            const auto repeats = _mm_and_si128(previous, names);
            const auto blanks = _mm_or_si128(eq(a, 32), eq(a, 10));
            const auto counted = _mm_andnot_si128(_mm_or_si128(blanks, repeats), _mm_set1_epi8(-1));
            const auto punct = _mm_or_si128(eq(_mm_and_si128(a, _mm_set1_epi8(58)), 40),
                _mm_or_si128(eq(a, 58), eq(_mm_and_si128(a, _mm_set1_epi8(63)), 61)));
            const auto bad = _mm_andnot_si128(_mm_or_si128(heads, punct), counted);
            const unsigned slow = _mm_movemask_epi8(_mm_or_si128(x, bad));
            const unsigned first = slow & -slow;
            const unsigned marks = _mm_movemask_epi8(counted) & (first-1);
            unsigned groups = marks - ((marks >> 1) & 0x5555);
            groups = (groups & 0x3333) + ((groups >> 2) & 0x3333);
            groups = (groups + (groups >> 4)) & 0x0f0f;
            count += (groups + (groups >> 8)) & 31;
            if (slow) {
                p += __builtin_ctz(slow);

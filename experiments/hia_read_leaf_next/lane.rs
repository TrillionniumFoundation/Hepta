        use core::arch::x86_64::*;
        let mut prior = 0;
        while let Some(head) = bytes.get(..16) {
            let x = _mm_loadu_si128(head.as_ptr().cast());
            let a = _mm_and_si128(x, _mm_set1_epi8(127));
            let folded = _mm_and_si128(a, _mm_set1_epi8(95));
            let eq = |v, c| _mm_cmpeq_epi8(v, _mm_set1_epi8(c));
            let within = |v, lo, hi| _mm_and_si128(
                _mm_cmpgt_epi8(v, _mm_set1_epi8(lo)),
                _mm_cmpgt_epi8(_mm_set1_epi8(hi), v));
            let heads = _mm_or_si128(within(folded, 64, 91), eq(a, 95));
            let numbers = within(_mm_xor_si128(a, _mm_set1_epi8(1)), 46, 58);
            let names = _mm_or_si128(heads, numbers);
            let previous = _mm_or_si128(_mm_slli_si128::<1>(names), _mm_cvtsi32_si128(prior));
            let repeats = _mm_and_si128(previous, names);
            let blanks = _mm_or_si128(eq(a, 32), eq(a, 10));
            let counted = _mm_andnot_si128(_mm_or_si128(blanks, repeats), _mm_set1_epi8(-1));
            let punct = _mm_or_si128(eq(_mm_and_si128(a, _mm_set1_epi8(58)), 40),
                _mm_or_si128(eq(a, 58), eq(_mm_and_si128(a, _mm_set1_epi8(63)), 61)));
            let bad = _mm_andnot_si128(_mm_or_si128(heads, punct), counted);
            let slow = _mm_movemask_epi8(_mm_or_si128(x, bad)) as u32;
            let first = slow & slow.wrapping_neg();
            let marks = (_mm_movemask_epi8(counted) as u32) & first.wrapping_sub(1);
            count += marks.count_ones();
            if slow != 0 {
                bytes = &bytes[slow.trailing_zeros() as usize..];

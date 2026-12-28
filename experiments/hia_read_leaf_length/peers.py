"""Port the same guarded, overlapping terminal vector to both optimized controls."""
from model import ports,T


def sources(angle=True):
    refs=ports.sources()
    rs=T.replace(refs["port_rs"],"port_rs_tokens","suffix_rs_tokens")
    cpp=T.replace(refs["port_cpp"],"port_cpp_tokens","suffix_cpp_tokens")
    rbody=rs[rs.index("            let x = _mm_loadu"):rs.index("            if slow != 0")]
    rbody=T.replace(rbody,"let previous = _mm_or_si128(_mm_slli_si128::<1>(names), prior);",
                       "let previous = _mm_slli_si128::<1>(names);")
    rbody=T.replace(rbody,"_mm_or_si128(x, bad)) as u32;","_mm_or_si128(x, bad)) as u32 & mask;")
    rbody=T.replace(rbody,"as u32) & first.wrapping_sub(1);","as u32) & mask & first.wrapping_sub(1);")
    rs=T.replace(rs,"            bytes = &bytes[16..];",'''            let shifted = &bytes[16..];
            if shifted.is_empty() { return count as u64; }
            if shifted.len() < 16 {
                let head = &bytes[bytes.len()-16..];
                let mask = u32::MAX << (16 - shifted.len());
'''+indent(rbody)+'''                if slow == 0 { return count as u64; }
                bytes = &head[slow.trailing_zeros() as usize..];
                prior = _mm_setzero_si128();
                break;
            }
            bytes = shifted;''')
    cbody=cpp[cpp.index("            const __m128i x = "):cpp.index("            if (slow)")]
    cbody=T.replace(cbody,"_mm_or_si128(_mm_slli_si128(names, 1), prior);","_mm_slli_si128(names, 1);")
    cbody=T.replace(cbody,"_mm_or_si128(x, bad));","_mm_or_si128(x, bad)) & mask;")
    cbody=T.replace(cbody,"_mm_movemask_epi8(counted) & (first-1);","_mm_movemask_epi8(counted) & mask & (first-1);")
    cpp=T.replace(cpp,"            p += 16;",'''            p += 16;
            if (p == end) return count;
            if (end-p < 16) {
                const unsigned mask = ~0u << (16-(end-p));
                p = end-16;
'''+indent(cbody)+'''                if (!slow) return count;
                p += __builtin_ctz(slow);
                prior = _mm_setzero_si128();
                break;
            }''')
    if angle:
        for lang in (rs,cpp):
            assert lang.count("eq(a, 58)")==2
        rs=rs.replace("eq(a, 58)","eq(_mm_and_si128(a, _mm_set1_epi8(123)), 58)")
        cpp=cpp.replace("eq(a, 58)","eq(_mm_and_si128(a, _mm_set1_epi8(123)), 58)")
    return dict(suffix_rs=rs,suffix_cpp=cpp)


def indent(s):
    return "".join("    "+line for line in s.splitlines(True))


def transfer():
    out=sources(True)
    for name,src in out.items():
        rust=name.endswith("_rs")
        # Fast count of complete clean words. The two half-counts are
        # nonnegative, with a sum of at most 16.
        if rust:
            src=src.replace("let a = _mm_and_si128(x, _mm_set1_epi8(127));","let a = x;",1)
            a=src.index("            let first = slow")
            b=src.index("            if slow != 0")
            head="""            if slow == 0 {
                let half = _mm_sad_epu8(_mm_and_si128(counted, _mm_set1_epi8(1)), _mm_setzero_si128());
                let both = _mm_add_epi64(half, _mm_srli_si128::<8>(half));
                count += _mm_cvtsi128_si32(both) as u32;
            } else {
"""
        else:
            src=src.replace("const auto a = _mm_and_si128(x, _mm_set1_epi8(127));","const auto a = x;",1)
            a=src.index("            const unsigned first = slow")
            b=src.index("            if (slow)")
            head="""            if (!slow) {
                const auto half = _mm_sad_epu8(_mm_and_si128(counted, _mm_set1_epi8(1)), _mm_setzero_si128());
                const auto both = _mm_add_epi64(half, _mm_srli_si128(half, 8));
                count += _mm_cvtsi128_si32(both);
            } else {
"""
        out[name]=src[:a]+head+indent(src[a:b])+src[src.index("\n",b)+1:]
    return out


def running():
    out={}
    for name,src in transfer().items():
        rust=name.endswith("_rs")
        key=name.replace("suffix_","carry_")
        src=T.replace(src,name+"_tokens",key+"_tokens")
        # Carry the two independent 64-bit subtotals across clean windows.
        if rust:
            src=T.replace(src,"        let mut prior = _mm_setzero_si128();",
                "        let mut prior = _mm_setzero_si128();\n        let mut subtotal = _mm_setzero_si128();")
            src=T.replace(src,"""                let both = _mm_add_epi64(half, _mm_srli_si128::<8>(half));
                count += _mm_cvtsi128_si32(both) as u32;
            } else {""","""                subtotal = _mm_add_epi64(subtotal, half);
            } else {
                let both = _mm_add_epi64(subtotal, _mm_srli_si128::<8>(subtotal));
                count += _mm_cvtsi128_si32(both) as u32;
                subtotal = _mm_setzero_si128();""")
            src=T.replace(src,"            if shifted.is_empty() { return count as u64; }","""            if shifted.len() < 16 {
                let both = _mm_add_epi64(subtotal, _mm_srli_si128::<8>(subtotal));
                count += _mm_cvtsi128_si32(both) as u32;
                if shifted.is_empty() { return count as u64; }
            }""")
        else:
            src=T.replace(src,"        __m128i prior = _mm_setzero_si128();",
                "        __m128i prior = _mm_setzero_si128();\n        __m128i subtotal = _mm_setzero_si128();")
            src=T.replace(src,"""                const auto both = _mm_add_epi64(half, _mm_srli_si128(half, 8));
                count += _mm_cvtsi128_si32(both);
            } else {""","""                subtotal = _mm_add_epi64(subtotal, half);
            } else {
                const auto both = _mm_add_epi64(subtotal, _mm_srli_si128(subtotal, 8));
                count += _mm_cvtsi128_si32(both);
                subtotal = _mm_setzero_si128();""")
            src=T.replace(src,"            if (p == end) return count;","""            if (end-p < 16) {
                const auto both = _mm_add_epi64(subtotal, _mm_srli_si128(subtotal, 8));
                count += _mm_cvtsi128_si32(both);
                if (p == end) return count;
            }""")
        out[key]=src
    return out

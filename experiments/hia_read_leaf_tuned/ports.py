"""Supplementary controls transferring the new SSE2 range and carry strategy."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from common import trial, T


RUST = """            let heads = _mm_or_si128(
                _mm_cmpgt_epi8(_mm_set1_epi8(-102), _mm_add_epi8(folded, _mm_set1_epi8(63))),
                eq(a, 95));
            let numbers = _mm_cmpgt_epi8(_mm_set1_epi8(-117),
                _mm_add_epi8(_mm_xor_si128(a, _mm_set1_epi8(1)), _mm_set1_epi8(81)));
"""
CPP = """            const auto heads = _mm_or_si128(
                _mm_cmpgt_epi8(_mm_set1_epi8(-102), _mm_add_epi8(folded, _mm_set1_epi8(63))),
                eq(a, 95));
            const auto numbers = _mm_cmpgt_epi8(_mm_set1_epi8(-117),
                _mm_add_epi8(_mm_xor_si128(a, _mm_set1_epi8(1)), _mm_set1_epi8(81)));
"""
RCOUNT = """let groups = marks - ((marks >> 1) & 0x5555);
            let groups = (groups & 0x3333) + ((groups >> 2) & 0x3333);
            let groups = (groups + (groups >> 4)) & 0x0f0f;
            count += groups.wrapping_mul(0x01010000) >> 24;"""


def sources():
    lane = trial.lane.sources(T)
    rs = T.replace(lane["lane_rs"],"lane_rs_tokens","port_rs_tokens")
    cpp = T.replace(lane["lane_cpp"],"lane_cpp_tokens","port_cpp_tokens")
    rs = T.replace(rs,rs[rs.index("            let within"):rs.index("            let names")],RUST)
    cpp = T.replace(cpp,cpp[cpp.index("            const auto within"):cpp.index("            const auto names")],CPP)
    rs = T.replace(rs,"let mut prior = 0;","let mut prior = _mm_setzero_si128();")
    cpp = T.replace(cpp,"int prior = 0;","__m128i prior = _mm_setzero_si128();")
    def move_carry(text,shift):
        text = T.replace(text,"_mm_cvtsi32_si128(prior)","prior")
        text = T.replace(text,"prior = 0;","prior = _mm_setzero_si128();")
        return T.replace(text,"prior = (_mm_movemask_epi8(names) >> 8) & 128;",f"prior = {shift};")
    rs = move_carry(rs,"_mm_srli_si128::<15>(names)")
    cpp = move_carry(cpp,"_mm_srli_si128(names, 15)")
    rs = T.replace(rs,"if prior & 128 != 0","if _mm_movemask_epi8(prior) != 0")
    cpp = T.replace(cpp,"if ((prior & 128) != 0)","if (_mm_movemask_epi8(prior) != 0)")
    rs = T.replace(rs,"count += marks.count_ones();",RCOUNT)
    cpp = T.replace(cpp,"count += (groups + (groups >> 8)) & 31;","count += (groups * 0x01010000u) >> 24;")
    return {"port_rs":rs,"port_cpp":cpp}

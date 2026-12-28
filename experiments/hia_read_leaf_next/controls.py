"""Matched baseline transformations and independent cases for the new width."""
from pathlib import Path
import random


HERE = Path(__file__).resolve().parent


def sources(T):
    previous = T.corrected_sources()
    rs = previous["mixed_rs"]
    rs = T.replace(rs, rs[rs.index("        // Eight little-"):rs.index("                prior = 0;")],
                   (HERE/"lane.rs").read_text())
    rs = T.replace(rs, "mixed_rs_tokens", "lane_rs_tokens")
    rs = T.replace(rs, "bytes.len() >= 25", "bytes.len() >= 33")
    rs = T.replace(rs, "prior = names >> 56;\n            bytes = &bytes[8..];",
                   "prior = (_mm_movemask_epi8(names) >> 8) & 128;\n            bytes = &bytes[16..];")
    cpp = "#include <emmintrin.h>\n" + previous["mixed_cpp"]
    cpp = T.replace(cpp, cpp[cpp.index("        // x86-64"):cpp.index("                prior = 0;")],
                    (HERE/"lane.cpp").read_text())
    cpp = T.replace(cpp, "mixed_cpp_tokens", "lane_cpp_tokens")
    cpp = T.replace(cpp, "end-p >= 25", "end-p >= 33")
    cpp = T.replace(cpp, "prior = names >> 56;\n            p += 8;",
                    "prior = (_mm_movemask_epi8(names) >> 8) & 128;\n            p += 16;")
    return {"lane_rs": rs, "lane_cpp": cpp}


def cases():
    # Force each of the 16 lanes after either carry. Include a second
    # clean word before and a scalar suffix after the selected byte.
    for lane in range(16):
        for value in range(256):
            for lead in (b"A", b" "):
                yield lead*(32+lane) + bytes([value]) + b".32name() :{\n  f0\t[]*"
    for n in range(65):
        for cut in range(17):
            for text in (b'{"function":"name_0"}', b'{"value":13}', b'{"mode":"wrap"}'):
                yield b"_"*cut + (text+b" \t*.a9_X" + b" "*64)[:n]
    rng = random.Random(987641)
    for _ in range(2000):
        yield bytes(rng.choices(b'ABab07._:-=(){}[],*>\t\r\n "', k=rng.randrange(1, 193)))

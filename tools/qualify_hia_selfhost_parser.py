"""Static step checks for the remaining original parser subtree."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

import z3 as z

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from tools import qualify_hia_selfhost_passes as passes
from tools.qualify_hia_selfhost_passes import (
    MASK, EXTENT, bv, caller, checkout_identity, compiler, digest, fragments, require, scan)


FILES = tuple(sorted(set(passes.FILES) | {"tools/qualify_hia_selfhost_parser.py",
    "tests/test_hia_selfhost_parser.py", "docs/HIA_SELFHOST_PARSER.md"}))
# Virtual address, byte length, frame bytes, outgoing vector and result,
# instruction count, block count, select count. All fields are checked
# on the original linked bytes by the shared scanner decoder.
BODIES = {
    "f1": (26583, 21707, 4288, -4248, -4256, 3162, 38, 0),
    "f2": (48290, 10081, 2192, -2144, -2152, 1472, 20, 0),
    "f3": (58371, 17216, 3440, -3400, -3408, 2503, 31, 0),
    "f4": (75587, 6385, 1456, -1408, -1416, 931, 14, 0),
    "f5": (81972, 12591, 2832, -2784, -2792, 1835, 22, 0),
    "f6": (94563, 43024, 8752, -8704, -8712, 6248, 64, 0),
    "f7": (137587, 24925, 5408, -5360, -5368, 3636, 47, 15),
    "f8": (162512, 3747, 992, -952, -960, 560, 10, 0),
    "f9": (166259, 3207, 864, -816, -824, 483, 13, 0),
    "f10": (169466, 1991, 576, -536, -544, 300, 6, 0),
    "f11": (171457, 18032, 3872, -3824, -3832, 2608, 23, 0),
    "f14": (200984, 6181, 1424, -1376, -1384, 900, 13, 1),
    "f16": (207656, 1747, 544, -496, -504, 257, 3, 0),
    "f17": (209403, 4258, 1120, -1072, -1080, 628, 9, 0),
    "f18": (213661, 901, 384, -344, -352, 133, 1, 0),
    "f29": (232682, 434, 176, -136, -144, 66, 1, 0),
    "f46": (309463, 9945, 2400, -2352, -2360, 1458, 21, 0),
    "f47": (319408, 4317, 992, -944, -952, 628, 9, 0),
    "f48": (323725, 1005, 320, -272, -280, 147, 1, 0),
    "f49": (324730, 29674, 5856, -5808, -5816, 4306, 59, 0),
    "f50": (354404, 2532, 816, -776, -784, 376, 5, 0),
    "f51": (356936, 1694, 528, -480, -488, 254, 5, 1),
    "f52": (358630, 2898, 736, -696, -704, 431, 12, 0),
    "f53": (361528, 1615, 528, -480, -488, 242, 6, 0),
    "f54": (363143, 4402, 1168, -1120, -1128, 661, 16, 0),
    "f56": (368575, 5416, 1232, -1184, -1192, 797, 16, 0),
    "f57": (373991, 1208, 336, -288, -296, 183, 6, 0),
    "f58": (375199, 6232, 1376, -1328, -1336, 919, 20, 0),
    "f59": (381431, 15677, 3600, -3560, -3568, 2322, 37, 1),
    "f60": (397108, 1303, 416, -368, -376, 196, 6, 0),
    "f61": (398411, 13713, 3072, -3024, -3032, 2025, 37, 0),
    "f62": (412124, 3333, 800, -760, -768, 497, 14, 0),
    "f63": (415457, 1232, 352, -312, -320, 185, 3, 0),
    "f64": (416689, 1839, 512, -464, -472, 276, 7, 0),
    "f65": (418528, 1789, 496, -456, -464, 268, 8, 0),
    "f66": (420317, 292, 144, 0, 0, 47, 1, 1),
    "f67": (420609, 292, 144, 0, 0, 47, 1, 1),
    "f68": (420901, 5607, 1232, -1192, -1200, 822, 16, 0),
    "f69": (426508, 2177, 576, -536, -544, 326, 9, 0),
    "f72": (430861, 547, 256, -216, -224, 82, 1, 0),
    "f74": (433121, 8525, 1600, -1552, -1560, 1226, 11, 0),
    "f75": (441646, 2216, 544, -496, -504, 320, 4, 0),
    "f76": (443862, 675, 256, -208, -216, 101, 1, 0),
    "f77": (444537, 12028, 2864, -2816, -2824, 1769, 34, 0),
    "f80": (468042, 673, 272, -224, -232, 99, 1, 0),
    "f82": (469560, 1331, 336, -296, -304, 194, 1, 0),
    "f83": (470891, 14792, 3312, -3264, -3272, 2170, 36, 0),
    "f84": (485683, 2247, 416, -376, -384, 323, 1, 0),
    "f85": (487930, 2130, 416, -368, -376, 306, 1, 0),
    "f87": (492076, 687, 240, -200, -208, 101, 1, 0),
    "f88": (492763, 436, 224, -176, -184, 65, 1, 0),
    "f89": (493199, 1847, 528, -480, -488, 272, 5, 0),
    "f90": (495046, 4573, 1104, -1056, -1064, 673, 13, 0),
    "f92": (500332, 2179, 672, 0, 0, 338, 11, 0),
    "f93": (502511, 6573, 1504, -1464, -1472, 967, 16, 1),
    "f94": (509084, 14502, 3120, -3080, -3088, 2112, 28, 0),
    "f95": (523586, 10042, 2240, -2200, -2208, 1474, 22, 0),
    "f97": (534061, 292, 144, 0, 0, 47, 1, 1),
    "f99": (534754, 692, 256, 0, 0, 107, 1, 3),
    "f100": (535446, 6513, 1552, -1504, -1512, 969, 23, 0),
    "f101": (541959, 9607, 2128, -2080, -2088, 1400, 23, 0),
    "f102": (551566, 1422, 448, -400, -408, 211, 3, 0),
    "f103": (552988, 10346, 2256, -2208, -2216, 1515, 21, 0),
    "f104": (563334, 2403, 672, -624, -632, 363, 10, 0),
    "f105": (565737, 2349, 656, -608, -616, 352, 9, 0),
    "f106": (568086, 2226, 640, -592, -600, 333, 7, 0),
    "f114": (599114, 7429, 1696, -1656, -1664, 1098, 21, 0),
    "f115": (606543, 3425, 864, -824, -832, 504, 13, 1),
    "f117": (615086, 3382, 880, -832, -840, 503, 13, 0),
    "f119": (622412, 13137, 2752, -2704, -2712, 1903, 23, 0),
    "f125": (690009, 13744, 2944, -2904, -2912, 1995, 31, 1),
}
GRAPH = {
    "f1": {"f103", "f11", "f110", "f114", "f119", "f14", "f2", "f27", "f28", "f29", "f3", "f35", "f36", "f37", "f38", "f39", "f44", "f90", "f93", "memset"},
    "f2": {"f10", "f110", "f27", "f35", "f36", "f37", "f39", "f8"},
    "f3": {"f102", "f110", "f117", "f17", "f2", "f24", "f26", "f27", "f28", "f29", "f30", "f35", "f36", "f37", "f38", "f39", "f44", "f45", "f5", "f59", "f6", "f9", "f94"},
    "f4": {"f110", "f27", "f35", "f36", "f37", "f38", "f39", "f9"},
    "f5": {"f110", "f15", "f16", "f18", "f20", "f21", "f25", "f27", "f28", "f29", "f35", "f36", "f37", "f39", "f4", "f44", "f61", "f9"},
    "f6": {"f100", "f110", "f114", "f15", "f16", "f17", "f18", "f20", "f21", "f25", "f27", "f28", "f29", "f30", "f35", "f36", "f37", "f38", "f39", "f4", "f44", "f46", "f50", "f54", "f55", "f58", "f65", "f66", "f68", "f69", "f77", "f8", "f89", "f9", "f91", "f92", "f95", "f96"},
    "f7": {"f110", "f17", "f19", "f23", "f25", "f35", "f37", "f45", "f47", "f52", "f9", "f96", "f97", "f99"},
    "f8": {"f35", "f36", "f37", "f39"},
    "f9": {"f35", "f37", "f39"},
    "f10": {"f30", "f35", "f39"},
    "f11": {"f3", "f30", "f35", "f36", "f37", "f38", "f39"},
    "f14": {"f15", "f18", "f20", "f21", "f24", "f25", "f36", "f37", "f39", "f45"},
    "f16": {"f15", "f17", "f20"},
    "f17": {"f20", "f23", "f37", "f39", "f45"},
    "f18": {"f20", "f36", "f39"},
    "f29": {"f110", "f39"},
    "f46": {"f101", "f110", "f17", "f19", "f25", "f35", "f45", "f97"},
    "f47": {"f110", "f17", "f37", "f45", "f9", "f98"},
    "f48": {"f17", "f45"},
    "f49": {"f17", "f24", "f25", "f26", "f35", "f37", "f39", "f45", "f48", "f52", "f9"},
    "f50": {"f125", "f49", "f7"},
    "f51": {"f37", "f39", "f66"},
    "f52": {"f35", "f37", "f51"},
    "f53": {"f110", "f37"},
    "f54": {"f35", "f36", "f37", "f52", "f56"},
    "f56": {"f35", "f37", "f51", "f53"},
    "f57": {"f35", "f37"},
    "f58": {"f35", "f37", "f52", "f62", "f66", "f67", "f9"},
    "f59": {"f35", "f36", "f37", "f39", "f66", "f67"},
    "f60": {"f35", "f37"},
    "f61": {"f35", "f36", "f37", "f51", "f60", "f66", "f67", "f9"},
    "f62": {"f35", "f37", "f51", "f67", "f9"},
    "f63": {"f35", "f36", "f37", "f67", "f9"},
    "f64": {"f35", "f36", "f37", "f67", "f9"},
    "f65": {"f37", "f64", "f67", "f9"},
    "f66": set(),
    "f67": set(),
    "f68": {"f10", "f117", "f27", "f30", "f35", "f36", "f39"},
    "f69": {"f37", "f39", "f63", "f8"},
    "f72": {"f18", "f23", "f45"},
    "f74": {"f17", "f18", "f23", "f24", "f45", "f70", "f71", "f72", "f73"},
    "f75": {"f17", "f24", "f45", "f70", "f71", "f73"},
    "f76": {"f17", "f18"},
    "f77": {"f35", "f37", "f39", "f62", "f64", "f74", "f75", "f76", "f80", "f83", "f91"},
    "f80": {"f17", "f21", "f25", "f36"},
    "f82": {"f18", "f45"},
    "f83": {"f17", "f18", "f35", "f37", "f39", "f45", "f56", "f62", "f64", "f72", "f82", "f84", "f85", "f87", "f88", "f9", "f91"},
    "f84": {"f45", "f73"},
    "f85": {"f45", "f73"},
    "f87": {"f45"},
    "f88": {"f45"},
    "f89": {"f19", "f45", "f97"},
    "f90": {"f27", "f30", "f35", "f39", "f44"},
    "f92": set(),
    "f93": {"f10", "f27", "f35", "f36", "f39", "f44", "f66", "f98"},
    "f94": {"f104", "f105", "f17", "f20", "f25", "f27", "f35", "f36", "f37", "f39", "f44", "f57", "f62", "f66", "f67", "f9"},
    "f95": {"f106", "f15", "f18", "f20", "f35", "f37", "f39", "f63", "f66", "f67", "f8", "f98"},
    "f97": set(),
    "f99": set(),
    "f100": {"f27", "f28", "f30", "f35", "f39", "f96", "f97", "f99"},
    "f101": {"f17", "f19", "f23", "f25", "f35", "f45", "f99"},
    "f102": {"f29", "f30", "f35", "f39", "f44", "f45", "f91"},
    "f103": {"f27", "f28", "f29", "f30", "f35", "f36", "f37", "f39", "f44"},
    "f104": {"f35", "f37", "f52"},
    "f105": {"f36", "f37", "f64", "f67", "f9"},
    "f106": {"f35", "f37", "f55", "f56"},
    "f114": {"f111", "f112", "f113", "f115", "f30", "f35", "f36", "f37", "f39"},
    "f115": {"f34"},
    "f117": {"f39"},
    "f119": {"f117", "f118", "f30", "f35", "f36", "f37", "f38", "f39"},
    "f125": {"f17", "f23", "f35", "f37", "f45", "f52", "f9"},
}
LEAVES = passes.LEAVES | {"f15", "f55", "f91"}
RESERVED = 65536
# Header, scalar position, block of strict progress. An open position
# identifies a cut edge for inventory only and confers no termination claim.
RANKS = {
    "f1": [(32, None, 35)],
    "f2": [(1, 1, 23)],
    "f3": [(21, None, 24)],
    "f4": [(1, 1, 10), (8, 4, 12)],
    "f5": [(13, 3, 14), (16, 3, 21)],
    "f6": [(38, 3, 39), (43, 3, 48)],
    "f11": [(1, None, 4), (14, 10, 19), (21, 2, 25)],
    "f14": [(3, 1, 4), (6, 1, 11)],
    "f52": [(5, 2, 11)],
    "f53": [(1, 2, 5)],
    "f56": [(5, 3, 19)],
    "f58": [(3, 1, 23), (11, 2, 22)],
    "f59": [(5, 2, 14), (22, 2, 43)],
    "f60": [(1, 2, 5)],
    "f61": [(3, 3, 16), (17, 2, 28), (29, 2, 41)],
    "f62": [(5, 2, 13)],
    "f65": [(3, 1, 8)],
    "f68": [(5, 0, 11)],
    "f69": [(3, 0, 10)],
    "f90": [(1, 0, 10)],
    "f93": [(1, 1, 12)],
    "f94": [(1, 1, 23), (31, 2, 32)],
    "f95": [(8, 2, 31)],
    "f103": [(4, 2, 23)],
    "f117": [(1, 0, 4)],
    "f119": [(1, None, 23), (17, 7, 20)],
}


def ranks(name, graph):
    declarations = {}
    for hdr, pos, source in RANKS.get(name, ()):
        a = f"b{source}"
        declarations[f"b{hdr}"] = pos, {(a, dst) for dst in graph[a]}
    result = passes.components(graph, declarations)
    for row in result:
        if row["index"] is None:
            row["cut"] = row.pop("strict")
            row["direction"] = "open"
        else:
            row["direction"] = "decrease" if (name, row["header"]) == ("f14", "b3") else "increase"
    return result


def signatures(functions):
    sig = passes.signatures(functions)
    for name in sorted(BODIES.keys() | LEAVES):
        fn = functions[int(name[1:])]
        require(fn["name"] == name and fn["returns"] == ["u64"], "unexpected parser signature")
        sig[name] = tuple(p["type"] for p in fn["params"])
        require(set(sig[name]) <= {"readbuf", "mutbuf", "bool", "u64"}, "unreviewed parser ABI")
    require(sig["f1"] == ("readbuf", "mutbuf", "mutbuf"), "parser entry changed")
    return sig


class ParserStep(passes.PassStep):
    def __init__(self, name, block, sig):
        super().__init__(name, block, sig, bodies=BODIES)

    def check_call(self, target, width):
        require(target in GRAPH[self.name] and target != "memset"
                and width == sum(map(scan.size, self.sig[target])), "parser ABI mismatch")

    def fill(self, i, op, args, memory, words):
        require((self.name, self.key) == ("f1", "b7") and self.descriptor(op["args"][0], True) == 4,
                "unexpected parser fill")
        (p, n), offset, count, data = args
        checks = [p != words[4], n != words[5], count == 0]
        self.guard(z.UGT(offset, n), memory)
        self.guard(z.UGT(count, n - offset), memory)
        self.call_paths.append(self.live)
        at = z.BitVec(f"parser_fill_{i}", 64)
        after = z.Lambda(at, z.If(z.And(z.UGE(at, p + offset), z.ULT(at, p + offset + count)),
                                  z.Extract(7, 0, data), z.Select(memory, at)))
        return ("memset", [p + offset, data, count], None, memory, after), checks


def invariant(name, block, flat, words, sig, loops, entry_count):
    tests = [passes.invariant(name, block, flat, words, sig, (), entry_count)]
    args = passes.scalars(name, flat, sig)
    key = block["id"]
    if name == "f7" and key in ("b36", "b37", "b39", "b40"):
        tests.append(z.Or(args[-1] == 3, args[-1] == 4))
    if name == "f90":
        if key == "b7":
            tests.append(z.And(z.UGE(args[1], 305), z.ULE(args[1], 307)))
        if key in ("b8", "b10"):
            tests.append(args[1] != 0)
        if key == "b10":
            tests.append(args[0] & args[1] == 0)
    for row in loops:
        if row["index"] is None or key not in row["members"] or key == row["header"] or name == "f90":
            continue
        index = args[row["index"]]
        if row["direction"] == "decrease":
            tests.append(index != 0)
            continue
        # Before the upper-bound test or immediately after an increment,
        # no bound is needed. All other increments require headroom.
        if name in {"f2", "f4", "f93", "f94"} and row["header"] == "b1":
            if key in ("b2", "b3", "b4", "b13" if name in ("f4", "f93") else "b24"):
                continue
        if name == "f68" and key != "b11" or name == "f103" and key == "b24":
            continue
        room = z.ULT(index, MASK)
        conditional = {"f103": "b6", "f117": "b3", "f119": "b19", "f61": "b5"}
        tests.append(z.Implies(args[-1] != 0, room) if conditional.get(name) == key else room)
    return z.And(*tests)


def progress(loops, src, dst, before, after):
    for row in loops:
        k = row["index"]
        if k is None or src not in row["members"] or dst not in row["members"]:
            continue
        a, b = before[k], after[k]
        strict = z.ULT(b, a) if row["direction"] == "decrease" else z.UGT(b, a)
        yield strict if (src, dst) in row["strict"] else b == a


def read_body(name, obj, image):
    return scan.read_body(name, obj, image, bodies=BODIES, targets=GRAPH[name])


def prove_body(fn, inputs, words, sig, queries):
    return passes.prove_body(fn, inputs, words, sig, queries, parser=sys.modules[__name__])

def cursor(memory, words):
    return caller.word_effect("f39", memory, words[4], bv(0), None, bv)[0]


def order(index, words):
    # A corrupt out-of-range cursor may reach the 32-bit wrap at f119.b23.
    # Put all such values before every valid position. A continuing scanner
    # returns a valid position, including when the stored cursor wrapped.
    return z.If(z.ULE(index, words[1]), index + 1, bv(0))


def cursor_state(name, key, args, memory, words, floor):
    n, current = words[1], cursor(memory, words)
    if name == "f31":
        j = args[0]
        tests = [z.ULE(floor, j), z.ULE(j, n)]
        if key not in ("b0", "b7"):
            tests.append(args[1] == n)
        if key in {"b2", "b4", "b6"}:
            tests.append(z.ULT(j, n))
        if key in {"b3", "b5"}:
            tests.append(z.Implies(args[-1] != 0, z.ULT(j, n)))
        return z.And(*tests)
    if name == "f30":
        tests = [z.UGE(current, floor)]
        k = int(key[1:])
        if k == 0:
            tests.append(current == floor)
        if 1 <= k <= 7:
            tests.extend([current == floor, z.ULE(floor, args[0]), z.ULE(args[0], (1 << 32) - 1)])
            if k == 6:
                tests.append(args[0] == n)
            else:
                tests.append(args[1] == n)
        if k in (2, 4):
            tests.append(z.ULT(args[0], n))
        if k in (3, 24):
            tests.append(z.Implies(args[-1] != 0, z.ULT(args[0], n)))
        if k >= 8:
            tests.append(z.ULE(current, n))
        if 8 <= k <= 34 and k not in (27, 33):
            tests.extend([z.ULE(floor, args[0]), z.ULE(args[0], n)])
            if k in (9, 10, 12, 13, 16, 17, 19, 22, 23, 24, 25, 26, 28, 29):
                tests.append(args[1] == n)
            if k in (8, 9, 10, 12, 13, 14, 16, 17, 23, 25, 31, 34):
                tests.append(z.ULT(args[0], n))
            if k == 32:
                tests.append(z.Implies(args[-1] == 0, z.ULT(args[0], n)))
        return z.And(*tests)
    if name == "f118" and key == "b8":
        return z.ULT(args[0], 256)
    if name == "f119" and key in {"b17", "b18", "b19", "b20", "b21", "b23"}:
        j = args[7]
        tests = [z.UGE(j, current), z.ULE(j, (1 << 32) - 1),
                 z.Implies(z.ULE(current, n), z.ULE(j, n))]
        if key == "b19":
            tests.append(z.Implies(args[-1] != 0, z.ULT(j, n)))
        if key in ("b18", "b20"):
            tests.append(z.ULT(j, n))
        if key == "b23":
            tests.append(j != n)
        return z.And(*tests)
    return z.BoolVal(True)


def cursor_calls(name, events, words, done):
    requirements = []
    facts = []
    w, n = words[4], words[1]
    for target, incoming, value, before, after in events:
        a, b = cursor(before, words), cursor(after, words)
        if target in caller.PROVED:
            width = caller.PROVED[target]
            offset = incoming[2]
            result, output = caller.word_effect(target, before, w, offset,
                                                incoming[3] if len(incoming) == 4 else None, bv)
            # Only use the word summary at proven in-bounds workspace sites.
            # A dynamic f39 read outside it still preserves all memory.
            if target in ("f37", "f39"):
                facts.append(after == before)
                facts.append(z.Implies(z.ULE(offset, EXTENT - width), value == result))
            else:
                requirements.extend([incoming[0] == w, incoming[1] == EXTENT, z.ULE(offset, EXTENT - width)])
                facts.append(after == output)
        elif target in {"f32", "f33", "f34"}:
            require(target in done, "missing pure body")
            facts.append(before == after)
        elif target == "f31":
            require(name == "f30" and target in done, "unexpected decimal step")
            requirements.append(z.ULE(incoming[4], n))
            facts.append(z.And(z.ULE(incoming[4], b), z.ULE(b, n)))
        elif target == "f30":
            require(target in done, "unproved scanner result")
            facts.append(z.And(z.ULE(a, b), z.ULE(b, n)))
        elif target == "f118":
            require(target in done, "unproved scanner transfer")
            facts.append(z.UGE(order(b, words), order(a, words)))
        else:
            require(target in done, "missing cursor summary " + target)
            facts.append(a == b)
    return facts, requirements


def cursor_rank(checked, words, sig, queries):
    functions = checked.as_dict()["functions"]
    fn, blocks, _, closure = compiler.buffer_reference(checked, "f35", compiler.FOREIGN)
    t = caller._Theory(z, 30000, widths=caller.WIDTHS_V2)
    t.arguments(fn)
    p, n = t.words[:2]
    covered, abort, _, output = t.merge(t.reference(fn, blocks, EXTENT, internal=closure))
    unchanged = [passes.byte(t.memory, p, i) == passes.byte(output, p, i) for i in range(4)]
    queries.prove("f35_cursor", [n == EXTENT, p != 0, z.UGE(p + n, p)],
                  z.Or(z.Not(covered), z.And(z.Not(abort), z.Not(z.And(*unchanged)))))
    done = {"f35"}
    for name in ("f32", "f33", "f34"):
        f = functions[int(name[1:])]
        require("mutbuf" not in sig[name] and all(op["op"] not in {"call", "buffer.store", "buffer.fill_range"}
                for b in f["blocks"] for op in b["ops"]), "impure predicate")
        done.add(name)
    floor = z.BitVec("initial_cursor", 64)
    for name in ("f110", "f31", "f30", "f111", "f112", "f113", "f117", "f118", "f119"):
        f = functions[int(name[1:])]
        graph = passes.control(f["blocks"])
        loops = ranks(name, graph) if name in BODIES else ()
        for block in f["blocks"]:
            key = block["id"]
            label = name + "_" + key + "_cursor"
            step = (ParserStep if name in BODIES else passes.PassStep)(name, block, sig)
            count = sum(scan.size(p["type"]) for p in block["params"])
            flat = [z.BitVec(f"{label}_{i}", 64) for i in range(count)]
            if name in {"f30", "f31", "f110"}:
                inv = scan.invariant(name, block, flat, words)
            else:
                inv = invariant(name, block, flat, words, sig, loops, None)
            memory = caller.byte_array(label + "_bytes")
            args = passes.scalars(name, flat, sig)
            state = cursor_state(name, key, args, memory, words, floor)
            conditions = passes.domain(words) + [inv]
            if key == "b0":
                entry = [floor == cursor(memory, words)] if name != "f31" else [floor == args[0], z.ULE(floor, words[1])]
                queries.prove(name + "_initial_cursor", conditions + entry, z.Not(state))
            events, edges, final, _ = scan.source_step(
                step, block, scan.unpack(block["params"], flat), memory, words, passes=step)
            facts, checks = cursor_calls(name, events, words, done)
            before, after = cursor(memory, words), cursor(final, words)
            for dst, (guard, values) in edges.items():
                post = []
                if dst != "return":
                    actual = passes.scalars(name, values, sig)
                    post.append(cursor_state(name, dst, actual, final, words, floor))
                if name in ("f30", "f31"):
                    if dst == "return":
                        post.extend([z.UGE(after, floor), z.ULE(after, words[1])])
                elif name == "f119":
                    if key != "b9":
                        relation = z.UGT if (key, dst) == ("b23", "b1") else z.UGE
                        post.append(relation(order(after, words), order(before, words)))
                elif name == "f118":
                    post.append(z.UGE(order(after, words), order(before, words)))
                else:
                    post.append(before == after)
                checks.append(z.Implies(z.And(guard, *facts), z.And(*post)))
            queries.prove(label + "_exists", conditions, state, "sat")
            queries.prove(label, conditions + [state], z.Not(z.And(*checks)))
        done.add(name)


def verify(checked, obj, image, earlier, queries):
    require(earlier["open_sites"] == [{"block": "b31", "pc": 17197, "target": "f1"}],
            "unmatched parser call")
    functions = checked.as_dict()["functions"]
    sig = signatures(functions)
    words, _ = scan.scanner_inputs()
    available = LEAVES | passes.BODIES.keys() | scan.BODIES.keys()
    require({f["name"] for f in functions} == available | BODIES.keys() | {"f0"}
            and not available & BODIES.keys(), "incomplete compiler inventory")
    require(not {"f42", "f79", "f122"} & set().union(*GRAPH.values()),
            "callee requires an additional entry invariant")
    bodies = {}
    while len(bodies) != len(BODIES):
        eligible = sorted(name for name in BODIES.keys() - bodies.keys()
                          if GRAPH[name] <= available | bodies.keys() | {"memset"})
        require(eligible, "unproved parser target or cyclic call graph")
        for name in eligible:
            fn = functions[int(name[1:])]
            bodies[name] = prove_body(fn, read_body(name, obj, image), words, sig, queries)
    stack = passes.nested_stack(sig, queries, parser=sys.modules[__name__])
    cursor_rank(checked, words, sig, queries)
    # The separate cursor proof checks progress across the entire outer
    # f119 component, including both arms of the inner line scan.
    outer, inner = bodies["f119"]["ranks"]
    require(outer["header"] == "b1" and outer["cut"] == [("b23", "b1")]
            and "b9" not in outer["members"] and inner["header"] == "b17", "line cursor scope")
    outer.update(direction="line_cursor", strict=outer.pop("cut"))
    ranks = [(name, row) for name, fn in bodies.items() for row in fn["ranks"]]
    pending = sorted([name, row["header"]] for name, row in ranks if row["direction"] == "open")
    require(pending == [["f1", "b32"], ["f11", "b1"], ["f3", "b21"]], "unreviewed parser cycles")
    return {"functions": bodies, "stack": stack,
            "internal_instructions": sum(fn["internal_instructions"] for fn in bodies.values()),
            "source_operations": sum(fn["source_operations"] for fn in bodies.values()),
            "blocks": sum(len(fn["blocks"]) for fn in bodies.values()),
            "ranked_components": len(ranks) - len(pending),
            "open_components": pending, "entry_site": earlier["open_sites"][0],
            "internal_calls": sum(sum(v for k, v in fn["targets"].items() if k != "memset") for fn in bodies.values()),
            "memset_calls": sum(fn["targets"].get("memset", 0) for fn in bodies.values())}


def run(output, expected_head, *, supplied, manifest, pin):
    require(expected_head is not None, "explicit checkout required")
    before = checkout_identity(expected_head, required_sources=FILES)
    parent = passes.run(output, expected_head, supplied=supplied, manifest=manifest, pin=pin)
    require(parent["status"] == "pass_closures_and_conditional_progress_checked"
            and parent["head"] == before["head"] and parent["tree"] == before["tree"]
            and parent["source_inventory_sha256"] == before["file_inventory_sha256"], "pass checkout changed")
    checked = caller.assemble_program((ROOT / fragments.SOURCE).read_text(encoding="ascii"))
    obj = fragments._bounded_original(output / "compiler.o", compiler.OBJECT_SHA256)
    image = fragments._bounded_original(output / "compiler.so", compiler.IMAGE_SHA256)
    queries = caller.Queries(output / "parser-queries")
    shape = verify(checked, obj, image, parent["shape"], queries)
    require(len(queries.results) == 2481 and before == checkout_identity(expected_head, required_sources=FILES),
            "incomplete parser verification or changed checkout")
    result = {"schema": "hepta.hia.selfhost-parser-steps.v1", "status": "parser_steps_and_line_cursor_checked",
              "head": before["head"], "tree": before["tree"],
              "source_inventory_sha256": before["file_inventory_sha256"],
              "core_sha256": checked.sha256, "object_sha256": digest(obj), "final_image_sha256": digest(image),
              "pass_report_sha256": digest((output / "passes.json").read_bytes()),
              "queries": queries.results, "shape": shape,
              "assumptions": ["live initialized data, exclusive mutable loans and 64 KiB disjoint caller stack",
                              *parent["assumptions"][1:]],
              "open_obligations": ["termination of the three remaining parser components",
                                   *parent["open_obligations"][1:]],
              "compiler_executed": False, "execution_authority_granted": False,
              "f1_steps_checked": True, "f1_termination_proved": False, "f0_refinement_proved": False,
              "f0_loop_termination_proved": False, "whole_compiler_semantics_proved": False}
    fragments.write(output / "parser.json", result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expected-head", required=True)
    parser.add_argument("--output", type=Path, required=True)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--encoding-manifest", type=Path)
    inputs.add_argument("--supplied-directory", type=Path)
    parser.add_argument("--encoding-manifest-sha256")
    options = parser.parse_args()
    report = run(options.output, options.expected_head, supplied=options.supplied_directory,
                 manifest=options.encoding_manifest, pin=options.encoding_manifest_sha256)
    shape = report["shape"]
    print(json.dumps({"status": report["status"], "parser_queries_replayed": len(report["queries"]),
                      "blocks": shape["blocks"], "ranked_components": shape["ranked_components"],
                      "open_components": shape["open_components"], "f1_termination_proved": False,
                      "f0_loop_termination_proved": False}))


if __name__ == "__main__":
    main()

"""Frozen inputs and schedule. No timings or profile decisions read here."""
import json
import random
from experiments.hia_leaf_store16 import cases16

ARMS = ("hia_table", "hia_pair", "hia_store16", "hia_short",
        "cpp_table", "cpp_pair", "cpp_loop", "cpp_short",
        "rust_table", "rust_pair", "rust_loop", "rust_short")
ROUNDS = 24
FLAGS = {"cpp": ["g++", "-std=c++17", "-O3", "-march=native", "-flto",
                 "-fno-semantic-interposition", "-shared", "-fPIC"],
         "rust": ["rustc", "--edition=2021", "--crate-type=cdylib", "-Copt-level=3",
                  "-Ctarget-cpu=native", "-Ccodegen-units=1", "-Clto=fat", "-Cpanic=abort"]}


def cases():
    for case in cases16.CASES:
        if case.name in ("tiny", "new-tiny", "small"):
            yield case.name, "prior", case.chunk, 0, cases16.generate(case)
    for width in [*range(1, 16), 16, 31]:
        seed = width % 3
        rng = random.Random(320187 + width)
        rows = []
        for i in range(61):
            text = rng.randbytes(3 + i % 21).hex()
            if width % 4 == 0:
                rows.append([i, rng.randint(-999999, 999999), True, None])
            elif width % 4 == 1:
                rows.append({"label": text, "value": [i, i * 17, False]})
            elif width % 4 == 2:
                rows.append('港☕\\"{' + text + '[]:\t\n')
            else:
                rows.append([{"msg": '"\\' + text + " : ,", "v": i}, text])
        block = json.dumps(rows, ensure_ascii=False, separators=(",", ":")).encode()
        prefix = b'["x\\\"z",'
        count = max(1, (width * 65536 - len(prefix)) // (len(block)+1))
        raw = prefix + b",".join([block]*count) + b"]"
        if not json.loads(raw):
            raise ValueError("fixture")
        # Cuts at a quoted string and just after its escape character exercise
        # legal nonzero initial states. All subsequent states are real returns.
        offset = (0, 2, 4)[seed]
        group = "outside" if width > 15 else "same_size" if width in (7, 11, 13) else "new_size"
        yield f"n{width}", group, width, seed, raw[offset:]


def schedule(names):
    # Even-order Williams design, each ordered adjacency and position twice.
    shifts = list(range(12))*2
    rng = random.Random(217536)
    rng.shuffle(shifts)
    for r, k in enumerate(shifts):
        order = [(k+i) % 12 for i in (0,1,11,2,10,3,9,4,8,5,7,6)]
        tasks = list(names)
        rng.shuffle(tasks)
        for case in tasks:
            yield r, case, order

# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Compare the 192/193 switch across three generations of HIA compilers."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / name) for name in ("six", "five")]
from returns import assemble_program, digest, need, render_assembly, run, verify_program
from six_cases import MIX, ROTATE, VECTORS, expected, generate
from native import transfer

PINS = (
    ("d144296f68de746707b51db655ee7c9dbcfe3fac8f44abcebd0b3d19bb01d69c",
     "2e7f0b78633f88cc14c554435ab4e4d1d885c98de55bd98cf959b0eb360c4588"),
    ("3f63a46e36a07b046df9ec0711aca8f5dc89cb74bd77e43abcd4d9fba3c1b011",
     "c209c03e534402216d572b287cb8f00fd285540660ceb5cc173dfc5b7bdcd88f"),
    ("9e6c78e85059ed5fc09ee5f2b5df79e30c29e76152dca2aca2114149bc0d8d5a",
     "ba2900ee4175a89d0856d7c446e0d8f1dec08a07dae1012b4ff3b42f5ccbdcd2"),
)


def fixture(source, functions):
    count = functions - source.count(b"\nfn ")
    need(count > 0, "function count")
    extra = "".join(f"fn add{i}(a:u64) -> (u64) effects() entry(q)\n"
                    "block q(*)\n  ret(a)\nend\n" for i in range(count))
    v2 = source + extra.encode("ascii")
    checked = assemble_program(v2)
    need(len(checked.as_dict()["functions"]) == functions, "shape")
    core = checked.canonical_bytes
    v1 = render_assembly(checked.as_dict()).encode("ascii")
    need(verify_program(core).canonical_bytes == assemble_program(v1).canonical_bytes == core,
         "hosted round trip")
    need(max(map(len, (v2, v1, core))) < 1048576, "short packet only")
    return v2, v1, core


def compare(tools, forms, large, arity, owner, stats, ledger):
    products = {}
    for stage, compilers in enumerate(tools):
        for width, compiler in enumerate(compilers):
            for ix, form in enumerate(forms):
                denied = (owner or arity > 6 or (large and stage == 0 and arity > 3) or
                          (large and stage < 2 and ix == 2))
                image = run(compiler, form, 2 if denied else 0)
                stats["compiler_calls"] += 1
                ledger.update(sha256(form).digest() + sha256(image).digest())
                if image:
                    stats[f"stage_{stage}_accept"] += 1
                    need(products.setdefault(width, image) == image, (stage, width, ix))
                else:
                    stats[f"stage_{stage}_held"] += 1
    if products:
        need(len(products) == 2, "incomplete products")
        ordinary, wide = products[0], products[1]
        if large:
            need(len(ordinary) == len(wide) and ordinary != wide, "startup profile")
            differences = [i for i, pair in enumerate(zip(ordinary, wide)) if pair[0] != pair[1]]
            need(min(differences) == 244 and max(differences) == 432 and len(differences) == 12,
                 differences)
        else:
            need(ordinary == wide, "small emitter drift")
    return products


def main(paths):
    tools = [[directory/name for name in ("compiler", "wide")] for directory in paths]
    need(tuple(tuple(digest(p.read_bytes()) for p in pair) for pair in tools) == PINS, "identity")
    stats, ledger, calls = Counter(), sha256(), sha256()
    examples = []
    with TemporaryDirectory() as folder:
        for functions in (192, 193):
            for n in range(1, 8):
                types = MIX[:n] if n <= 6 else ("u64",)*7
                order = ROTATE if n == 6 else tuple(reversed(range(n)))
                forms = fixture(generate(types, order), functions)
                products = compare(tools, forms, functions > 192, n, False, stats, ledger)
                if n == 6:
                    examples.append(dict(functions=functions, input_bytes=list(map(len, forms)),
                                         product_bytes=len(products[0]),
                                         hashes=[digest(products[i]) for i in (0, 1)]))
                for image in products.values():
                    program = Path(folder)/"fixture"
                    with program.open("xb") as out:
                        out.write(image)
                    program.chmod(0o500)
                    for x in VECTORS:
                        data = x.to_bytes(8, "little")
                        result = run(program, data, 0)
                        need(result == expected(types, order, x), (functions, n, x))
                        calls.update(data + result)
                        stats["native_calls"] += 1
                    program.unlink()
                stats["scalar_programs"] += 1
        for slot in range(6):
            forms = fixture(transfer(slot), 193)
            need(not compare(tools, forms, True, 6, True, stats, ledger), "resource")
            stats["owner_programs"] += 1
    return dict(schema="hepta.hia.shape.calls.v1", stages=PINS, counts=stats,
                examples=examples, compile_sha256=ledger.hexdigest(), calls_sha256=calls.hexdigest())


if __name__ == "__main__":
    print(json.dumps(main([Path(a).resolve(strict=True) for a in sys.argv[1:]]),
                     indent=2, sort_keys=True))

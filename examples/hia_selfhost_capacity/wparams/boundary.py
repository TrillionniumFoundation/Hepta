# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Cross the size dispatch boundary with complete v9 function and block arguments."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "params"))
from parameters import (VECTORS, assemble_program, cases, digest, expected, module,
                        need, reference_observation, render_assembly, run, verify_program)

PINS = [
    "ac23c200a63897fc6704446d7807ce421219e6014cfd30e096f9f4edd5217362",
    "ecf5b6e1a9529725ed3edb12801c9db224f10c7f215103a54de83edeaaf429d0",
    "6395ba79d3da5bebf3975076a7ffd8f3529c21f406866534e5de2fc0c230d14b",
    "b625f2e0a12b7907b1051745951a836f3099fb78624b1aa4a10e45456b9894e9"
]


def forms_for(src, count):
    need(src.count(b"\nfn ") == 2, "expected main and consume")
    boundary = src.index(b"\nfn consume(") + 1
    blocks = "".join(f"fn pad{i}(a:u64) -> (u64) effects() entry(q)\n"
                     "block q(*)\n  ret(a)\nend\n" for i in range(count - 2))
    source = src[:boundary] + blocks.encode("ascii") + src[boundary:]
    parsed = assemble_program(source)
    obj = parsed.as_dict()
    need(len(obj["functions"]) == count and obj["functions"][-1]["name"] == "consume",
         "consume last")
    v1 = render_assembly(obj).encode("ascii")
    core = parsed.canonical_bytes
    need(verify_program(core).canonical_bytes == assemble_program(v1).canonical_bytes == core,
         "round trip")
    need(max(len(f) for f in (source, v1, core)) < 1048576, "input size")
    return source, v1, core


def evaluate(tools, work):
    need([digest(t.read_bytes()) for t in tools] == PINS, "compiler pins")
    result = {}
    for size in (192, 193):
        stats = Counter()
        ledger, calls = sha256(), sha256()
        for label, types, edge, loan in cases():
            forms = forms_for(module(types, edge, loan), size)
            good = len(types) <= 25 and (loan is None or loan < 16)
            before = good if size == 192 else len(types) <= 16
            programs = []
            for i, tool in enumerate(tools):
                active = before if i < 2 else good
                products = [run(tool, form, 0 if active else 2) for form in forms]
                need(len(set(products)) == 1 and bool(products[0]) == active, "form mismatch")
                programs.append(products[0])
            if before:
                need(programs[:2] == programs[2:], "changed previous output")
            if size == 192:
                need(programs[2] == programs[3], "short profile")
            stats[label] += 1
            stats["attempts"] += 12
            stats["previous"] += int(before)
            stats["accepted"] += int(good)
            stats["held"] += int(not good)
            ledger.update(sha256(forms[-1]).digest())
            files = []
            for i, data in enumerate(programs[2:]):
                ledger.update(sha256(data).digest())
                if good:
                    path = work/str(i)
                    with path.open("xb") as out:
                        out.write(data)
                    path.chmod(0o500)
                    files.append(path)
            for x in VECTORS:
                data = x.to_bytes(8, "little")
                wanted = expected(types, loan, x)
                case = dict(function="main", arguments=[dict(bytes_hex=data.hex()),
                            dict(byte_length=48, fill_byte=165), dict(byte_length=8, fill_byte=90)])
                obs = reference_observation(forms[-1], case, (("main", 48),), steps=4096, heap=65536)
                need(obs["status"] == "returned" and obs["values"] == [48] and
                     obs["buffers"][1]["sha256"] == digest(wanted) and
                     obs["buffers"][2]["sha256"] == digest(b"Z"*8), "reference")
                stats["vm"] += 1
                for exe in files:
                    value = run(exe, data, 0)
                    need(value == wanted, (size, exe.name, label, len(types), loan, edge, x))
                    stats["native"] += 1
                    calls.update(data + value)
            for exe in files:
                exe.unlink()
        result[size] = dict(counts=stats, products=ledger.hexdigest(), calls=calls.hexdigest())
    need(result[192]["calls"] == result[193]["calls"], "shape changed behavior")
    return dict(schema="hepta.hia.large-parameters.v1", compilers=PINS, results=result)


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        result = evaluate([Path(n).resolve(strict=True) for n in sys.argv[1:]], Path(directory))
    print(json.dumps(result, sort_keys=True, indent=2))

# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Generate complete v9 programs with up to 26 declared and actual parameters."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / n) for n in ("six", "five")]
from returns import assemble_program, digest, need, render_assembly, run, verify_program
from hepta.hia_agent_buffers import reference_observation
from six_cases import MASK, SCALARS, VECTORS, values

BASE = "9e6c78e85059ed5fc09ee5f2b5df79e30c29e76152dca2aca2114149bc0d8d5a"
NEXT = "ac23c200a63897fc6704446d7807ce421219e6014cfd30e096f9f4edd5217362"


def module(types, edge, borrowed=None):
    types = list(types)
    if borrowed is not None:
        types[borrowed] = "readbuf"
    args = ",".join("s" if kind == "readbuf" else f"x{i}" for i, kind in enumerate(types))
    names = ",".join(f"p{i}:{t}" for i, t in enumerate(types))
    n = len(types)
    lines = ["hia-asm.v2 hepta.hia.program.v9 selfhost_exec",
             "fn main(s:readbuf,d:mutbuf,w:mutbuf) -> (u32) effects(read,write,trap) entry(a)",
             "block a(*)", "  zero:usize = const 0", "  arg:u64 = buffer.load.u64.le(s,zero)"]
    for i, t in enumerate(types):
        if t == "readbuf":
            continue
        if t == "unit":
            lines.append(f"  x{i}:unit = const null")
            continue
        lines.append(f"  k{i}:u64 = const {67*i+3}")
        if t == "bool":
            lines.append(f"  x{i}:bool = compare.lt(arg,k{i})")
        else:
            name = f"x{i}" if t == "u64" else f"wide{i}"
            lines.append(f"  {name}:u64 = int.add.wrap(arg,k{i})")
            if t != "u64":
                lines.append(f'  x{i}:{t} = int.cast({name}) {{"mode":"wrap"}}')
    effects = "read,trap" if borrowed is not None else ""
    signature = ",".join(["u64"] * 6)
    products = ",".join(f"r{i}:u64" for i in range(6))
    lines.append(f"  {products} = call consume({args})")
    for i in range(6):
        lines += [f"  at{i}:usize = const {8*i}", f"  _ = buffer.store.u64.le(d,at{i},r{i})"]
    lines += ["  size:u32 = const 48", "  ret(size)", "end",
              f"fn consume({names}) -> ({signature}) effects({effects}) entry(b)", "block b(*)"]
    prefix = "p"
    if edge:
        lines += ["  jump combine(" + ",".join(f"p{i}" for i in range(n)) + ")",
                  "block combine(" + ",".join(f"q{i}:{t}" for i,t in enumerate(types)) + ")"]
        prefix = "q"
    out = []
    for i, t in enumerate(types):
        name = f"{prefix}{i}"
        to = f"term{i}"
        if t == "readbuf":
            lines += ["  origin:usize = const 0", f"  {to}:u64 = buffer.load.u64.le({name},origin)"]
        elif t == "unit":
            lines.append(f"  {to}:u64 = const 0")
        elif t == "bool":
            lines += [f"  yes{i}:u64 = const 1", f"  no{i}:u64 = const 0",
                      f"  {to}:u64 = select({name},yes{i},no{i})"]
        elif t == "u64":
            to = name
        else:
            lines.append(f'  {to}:u64 = int.cast({name}) {{"mode":"wrap"}}')
        if i < 6:
            out.append(to)
        else:
            lines.append(f"  a{i}:u64 = int.sub.wrap({out[i%6]},{to})")
            out[i%6] = f"a{i}"
    lines += ["  ret(" + ",".join(out) + ")", "end", ""]
    return "\n".join(lines).encode("ascii")


def expected(types, borrowed, x):
    terms = [0 if t is None else int(t) & MASK for t in values(types, x)]
    if borrowed is not None:
        terms[borrowed] = x
    out = terms[:6]
    for i, word in enumerate(terms[6:], 6):
        out[i%6] = (out[i%6] - word) & MASK
    return b"".join(u.to_bytes(8, "little") for u in out)


def cases():
    for n in range(15, 27):
        for edge in (False, True):
            yield "arity", ("u64",)*n, edge, None
    for offset in range(12):
        row = tuple(SCALARS[(i+offset)%12] for i in range(25))
        for edge in (False, True):
            yield "types", row, edge, None
    for index in range(25):
        yield "borrow", ("u64",)*25, False, index


def suite(parent, compiler, work):
    need(digest(parent.read_bytes()) == BASE and digest(compiler.read_bytes()) == NEXT,
         "compiler pins")
    counts = Counter()
    ledger, calls = sha256(), sha256()
    accepted, declined, cores = set(), set(), set()
    for label, types, edge, loan in cases():
        n = len(types)
        source = module(types, edge, loan)
        parsed = assemble_program(source)
        v1 = render_assembly(parsed.as_dict()).encode("ascii")
        core = parsed.canonical_bytes
        cores.add(digest(core))
        need(verify_program(core).canonical_bytes == assemble_program(v1).canonical_bytes == core,
             "round trip")
        forms = (source, v1, core)
        enabled = n <= 25 and (loan is None or loan < 16)
        old = [run(parent, form, 0 if n <= 16 else 2) for form in forms]
        new = [run(compiler, form, 0 if enabled else 2) for form in forms]
        need(len(set(old)) == len(set(new)) == 1 and (not old[0] or old == new), "products")
        counts[label] += 1
        counts["compiler_calls"] += 6
        counts["programs"] += 1
        counts["prior_accepted"] += int(bool(old[0]))
        counts["accepted"] += int(enabled)
        counts["held"] += int(not enabled)
        ledger.update(sha256(core).digest() + sha256(new[0]).digest())
        if loan is not None:
            (accepted if enabled else declined).add(loan)
        if enabled:
            tool = work/"program"
            with tool.open("xb") as out:
                out.write(new[0])
            tool.chmod(0o500)
        for x in VECTORS:
            data = x.to_bytes(8, "little")
            wanted = expected(types, loan, x)
            case = dict(function="main", arguments=[dict(bytes_hex=data.hex()),
                        dict(byte_length=48, fill_byte=165), dict(byte_length=8, fill_byte=90)])
            vm = reference_observation(core, case, (("main", 48),), steps=4096, heap=65536)
            need(vm["status"] == "returned" and vm["values"] == [48] and
                 vm["buffers"][1]["sha256"] == digest(wanted) and
                 vm["buffers"][2]["sha256"] == digest(b"Z"*8), (n, loan, edge, vm))
            counts["vm_calls"] += 1
            if enabled:
                result = run(tool, data, 0)
                need(result == wanted, (n, loan, edge, x))
                counts["native_calls"] += 1
                calls.update(data + result)
        if enabled:
            tool.unlink()
    need(accepted == set(range(16)) and declined == set(range(16, 25)), "borrow coverage")
    return dict(schema="hepta.hia.parameters.v1", parent=BASE, compiler=NEXT,
                programs=ledger.hexdigest(), shared_calls=calls.hexdigest(), counts=counts,
                distinct_cores=len(cores), accepted_readbuf=sorted(accepted),
                held_readbuf=sorted(declined))


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        result = suite(*(Path(n).resolve(strict=True) for n in sys.argv[1:]), Path(directory))
    print(json.dumps(result, sort_keys=True, indent=2))

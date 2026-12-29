# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Check the small six-result HIA backend on fixed whole programs."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "five")]
from returns import NEW as PARENT, assemble_program, digest, need, render_assembly, run, verify_program
from six_cases import cases, expected, generate

CURRENT = "d144296f68de746707b51db655ee7c9dbcfe3fac8f44abcebd0b3d19bb01d69c"


def transfer(slot):
    types, names = ["u64"] * 6, ["v"] * 6
    types[slot], names[slot] = "buffer", "b"
    return f"""hia-asm.v2 hepta.hia.program.v9 selfhost_exec
fn main(s:readbuf,d:mutbuf,w:mutbuf) -> (u32) effects(alloc,read,write,trap) entry(begin)
block begin(*)
  n:usize = const 8
  owner:buffer,ok:bool = buffer.try_new(n)
  {','.join(f'x{i}:{v}' for i,v in enumerate(types))} = call transfer(owner)
  _ = owner.drop(x{slot})
  size:u32 = const 0
  ret(size)
end
fn transfer(b:buffer) -> ({','.join(types)}) effects() entry(move)
block move(*)
  v:u64 = const 1
  ret({','.join(names)})
end
""".encode("ascii")


def compare(parent, compiler, source, arity, owner=False):
    checked = assemble_program(source)
    v1 = render_assembly(checked.as_dict()).encode("ascii")
    core = checked.canonical_bytes
    need(v1.startswith(b"hia-asm.v1 ") and
         assemble_program(v1).canonical_bytes == verify_program(core).canonical_bytes == core,
         "hosted roundtrip")
    forms = (source, v1, core)
    old = [run(parent, form, 0 if arity <= 5 else 2) for form in forms]
    new = [run(compiler, form, 0 if arity <= 6 and not owner else 2) for form in forms]
    need(len(set(old)) == len(set(new)) == 1 and (not old[0] or old == new), "product comparison")
    return core, new[0]


def replay(parent, compiler, work):
    need(digest(parent.read_bytes()) == PARENT and digest(compiler.read_bytes()) == CURRENT,
         "compiler identity")
    counts = Counter()
    ledger, products = sha256(), sha256()
    orders, outputs, core_ids = set(), set(), set()
    for label, types, order, vectors in cases():
        core, image = compare(parent, compiler, generate(types, order), len(types))
        counts[label] += 1
        counts["programs"] += 1
        core_ids.add(digest(core))
        products.update(sha256(core).digest() + sha256(image).digest())
        ledger.update(sha256(core).digest())
        if not image:
            counts["seven_refused"] += 1
            continue
        counts["unchanged" if len(types) < 6 else "six_accepted"] += 1
        tool = work / "fixture"
        with tool.open("xb") as out:
            out.write(image)
        tool.chmod(0o500)
        for x in vectors:
            data = x.to_bytes(8, "little")
            value = run(tool, data, 0)
            need(value == expected(types, order, x), (types, order, x))
            ledger.update(data + value)
            if label == "order" and x == 0:
                orders.add(order)
                outputs.add(value)
            counts["native_calls"] += 1
        tool.unlink()
    need(len(orders) == len(outputs) == 720, "permutation coverage")
    for slot in range(6):
        core, image = compare(parent, compiler, transfer(slot), 6, True)
        products.update(sha256(core).digest() + sha256(image).digest())
        counts["owner_refused"] += 1
    counts["compiler_calls"] = 6 * (counts["programs"] + counts["owner_refused"])
    return dict(schema="hepta.hia.six.native.v1", parent=PARENT, compiler=CURRENT,
                scalar_cores=len(core_ids), orders_at_zero=len(outputs), counts=counts,
                ordered_scalar_cores_and_outputs=ledger.hexdigest(),
                ordered_cores_and_images=products.hexdigest())


if __name__ == "__main__":
    with TemporaryDirectory() as work:
        result = replay(*(Path(f).resolve(strict=True) for f in sys.argv[1:]), Path(work))
    print(json.dumps(result, sort_keys=True, indent=2))

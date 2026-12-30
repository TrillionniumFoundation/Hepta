# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Reproduce a closed, in-memory language experiment. Never load a target object."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import resource
import subprocess
from struct import unpack_from
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
SEED = "157b4221e22b411d0df81b7f4ab3eddfadf8fad10c9379257bdabfd001b5493e"
SOURCE = "a6deb0e8bdb4df3ede1ee0def073397c301e4b1b9f83e4ae969264c1eabaa4c5"
FRONT = "8f48647acab62f62fd7a3beb27782c06d3972a35258e0726426aee45a8455fcd"
PROOF = "625286b5ffd5f11109f32ae6c7a3dea42227e0e6964e0d4559fb7a26dcbe67b0"
PREVIOUS = "cb805de9504da5265853e8f2e80a635eb084b38b95695c5834c6304f133475cc"


def need(ok, label):
    if not ok:
        raise ValueError(label)


def digest(raw):
    return sha256(raw).hexdigest()


def pin(path, key):
    raw = path.read_bytes()
    need(digest(raw) == key, ("digest", path))
    return raw


def limits():
    for key, cap in [(resource.RLIMIT_CPU, 2), (resource.RLIMIT_AS, 96 << 20),
                     (resource.RLIMIT_STACK, 8 << 20), (resource.RLIMIT_CORE, 0),
                     (resource.RLIMIT_FSIZE, 0), (resource.RLIMIT_NOFILE, 16)]:
        resource.setrlimit(key, (cap, cap))


def translate(frontend, exe, src, reject=False):
    from hepta.hia_program_runtime import _Machine, _Owner, _View
    vm = _Machine(frontend, 3_000_000, 1 << 20, None, 128)
    out = bytearray(65536)
    work = bytearray(1024)
    status, = vm.invoke(vm.functions["f0"], [
        _View(_Owner(-1, bytearray(src)), False), _View(_Owner(-2, out), True),
        _View(_Owner(-3, work), True)])
    proc = subprocess.run([exe], input=src, capture_output=True, env={"LC_ALL": "C"},
                          preexec_fn=limits, timeout=4)
    need(not proc.stderr, "unexpected diagnostics")
    if reject:
        need(status == 0xffffffff and proc.returncode == 2 and not proc.stdout, "rejection")
    else:
        need(0 < status <= len(out) and proc.returncode == 0 and proc.stdout == out[:status],
             ("front end", status, proc.returncode))
    return proc.stdout, vm.steps


def symbolic(fn, args):
    import z3 as z
    from proof import low
    block, = fn["blocks"]
    need(block["params"] == fn["params"] and block["term"]["op"] == "ret" and
         block["id"] == fn["entry"] and not fn["effects"], "shape")
    values = {p["name"]: low(x) if p["type"] == "u8" else x
              for p, x in zip(fn["params"], args, strict=True)}
    for ins in block["ops"]:
        dest, = ins["out"]
        op = ins["op"]
        inputs = [values[v] for v in ins["args"]]
        if op == "const":
            val = z.BitVecVal(ins["attrs"]["value"], {"u8":8, "u32":32}[dest["type"]])
        elif op == "select":
            val = z.If(*inputs)
        else:
            x, y = inputs
            val = {"int.add.wrap": lambda: x+y, "int.sub.wrap": lambda: x-y,
                   "int.mul.wrap": lambda: x*y, "bit.and": lambda: x & y,
                   "bit.or": lambda: x | y, "bit.xor": lambda: x ^ y,
                   "compare.eq": lambda: x == y, "compare.ne": lambda: x != y,
                   "compare.lt": lambda: z.ULT(x,y), "compare.gt": lambda: z.UGT(x,y),
                   "compare.le": lambda: z.ULE(x,y), "compare.ge": lambda: z.UGE(x,y)}[op]()
        values[dest["name"]] = val
    name, = block["term"]["values"]
    return values, values[name]


def semantics(raw, alt, cases, oracle):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_runtime import execute_program
    from proof import widen, require_equal, z
    p, q = assemble_program(raw), assemble_program(alt)
    old, = p.as_dict()["functions"]
    new, = q.as_dict()["functions"]
    typ = [item["type"] for item in old["params"]]
    module = "abi_" + p.as_dict()["module"] + "_from_" + "_".join(typ) + "_to_" + old["returns"][0]
    need(q.as_dict()["module"] == module and new["name"] == "port_"+old["name"]+"_u32"
         and q.as_dict()["exports"] == [new["name"]] and new["returns"] == ["u32"]
         and [a["type"] for a in new["params"]] == ["u32"] * len(typ), "published interface")
    vectors = []
    for full in cases:
        native = tuple(x % 256 if t == "u8" else x for x, t in zip(full, typ, strict=True))
        want = oracle(*native)
        for prog, fn, argv in [(p, old, native), (q, new, full)]:
            result = execute_program(prog, fn["name"], argv, max_steps=256)
            need(result["status"] == "returned" and result["result"] == want,
                 (fn["name"], argv, want, result.get("result")))
        vectors.append([full, native, want])
    args = [z.BitVec("arg"+str(i), 32) for i in range(len(typ))]
    source, ret = symbolic(old, args)
    values, out = symbolic(new, args)
    pairs = [(widen(ret), out)]
    for name, expr in source.items():
        pairs.append((widen(expr), values["v_"+name]))
    require_equal(pairs)
    entry = dict(input=digest(raw), source_core=p.sha256, output=digest(alt),
                 port_core=q.sha256, original=old["name"], symbol=new["name"], module=module,
                 vectors=len(cases), vector_digest=digest(json.dumps(vectors).encode()),
                 symbolic_equalities=len(pairs))
    return entry, new, args, values, out


def products(pre, commands, raw, fn, args, values, out):
    from check import bind
    from objects import expected
    from decode import machine
    def pair(target):
        payload = ("flow " + target + "\n").encode() + raw
        a, b = (pre.invoke(cmd, payload, 0) for cmd in commands)
        need(a == b, "cross-host object bytes")
        return target, a
    observed = {}
    with ThreadPoolExecutor(max_workers=3) as pool:
        for target, obj in pool.map(pair, pre.TARGETS):
            if "windows" in target:
                n, begin = unpack_from("<II", obj, 36)
                text = obj[begin:begin+n]
                need(obj == expected(fn["name"], text), "Win64 frame")
                abi = "win64"
            else:
                text = bind(obj, target, fn["name"])
                abi = "sysv" if target.startswith("x86_64") else "arm64"
            count = machine(text, fn, args, values, out, abi)
            # The lowered entry starts with an explicit mask. Perturb its immediate
            # even when this constant is dead for a u32-only signature.
            mutated = bytearray(text)
            if abi == "arm64":
                start = 4 + 4*len(args)
                mutated[start] ^= 32
            else:
                start = mutated.index(0xb8) + 1
                mutated[start] ^= 1
            try:
                machine(bytes(mutated), fn, args, values, out, abi)
            except ValueError as exc:
                need(str(exc) == "symbolic mismatch", "mutation was not checked semantically")
            else:
                raise ValueError("accepted changed instruction")
            observed[target] = dict(object=digest(obj), size=len(obj), symbolic_text_values=count)
    return observed


def validate(root, matrix, seed, x, a, prior, temp):
    pin(prior/"proof.py", PROOF)
    pin(prior/"replay.py", PREVIOUS)
    sys.path[:0] = [str(HERE), str(prior), str(root)] + [str(root/"experiments"/d) for d in
                    ("hia_win64_source", "hia_win64_coff", "hia_portable_flow")]
    import corpus
    import replay as pre
    from hepta.hia_agent_assembly import assemble_program
    from proof import z
    need(z.get_version_string() == "4.15.4", "solver")
    pin(seed, SEED)
    pin(x, pre.X)
    pin(a, pre.A)
    assembly = pin(HERE/"lower.hepta.inc", SOURCE)
    pin(HERE/"corpus.py", "9129db2dee18762fa4c3d01739c8a94dee76df3b4c4b60351feb1e1b86d92264")
    check = subprocess.check_output([sys.executable, "-IB", HERE/"author.py", root], timeout=60)
    need(assembly == check, "authoring reproducibility")
    image = pre.invoke([seed], assembly, 0)
    need(digest(image) == FRONT, "frontend artifact")
    exe = temp/"lower"
    with exe.open("xb") as f:
        f.write(image)
    exe.chmod(0o500)
    frontend = assemble_program(assembly)
    commands = ([x], ["qemu-aarch64", a])
    rows = [r for r in map(json.loads, pin(matrix, pre.MATRIX).splitlines())
            if r["group"] == "v2" and not r["accepted"]]
    tests = []
    for row, key in zip(rows, pre.KEYS, strict=True):
        raw = pin(root/row["path"], row["source"])
        if key == "root":
            oracle = lambda x,y: 1 if x < y else 4
            vectors = corpus.boundary()
        else:
            oracle = lambda x, k=key: (x + (-1 if k == "added" else 51)) % 256
            vectors = corpus.unary()
        tests.append((row["path"], raw, vectors, oracle))
    tests.extend(corpus.cases())
    accepted = {}
    rejected = {}
    for case, src, vectors, oracle in tests:
        alt, steps = translate(frontend, exe, src)
        report, fn, args, values, out = semantics(src, alt, vectors, oracle)
        report["objects"] = products(pre, commands, alt, fn, args, values, out)
        report["frontend_vm_steps"] = steps
        accepted[case] = report
    for label, src in corpus.negative():
        _, steps = translate(frontend, exe, src, reject=True)
        rejected[label] = dict(input=digest(src), steps=steps)
    objs = [v for r in accepted.values() for v in r["objects"].values()]
    return dict(source=SOURCE, seed=SEED, frontend=FRONT, frontend_core=frontend.sha256,
                originals=len(rows), cases=len(accepted), refusals=len(rejected), pairs=len(objs),
                vectors=sum(r["vectors"] for r in accepted.values()),
                text_proofs=sum(bool(x["symbolic_text_values"]) for x in objs), mutations=len(objs),
                x86_cross=pre.X, arm64_cross=pre.A, accepted=accepted, rejected=rejected)


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        paths = [Path(x).resolve(strict=True) for x in sys.argv[1:]]
        print(json.dumps(validate(*paths, Path(tmp)), indent=2, sort_keys=True))

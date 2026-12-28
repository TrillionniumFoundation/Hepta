"""Check the two HIA record writers against the compiler, Agent and original VM."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import runpy
import signal
import subprocess
import sys

HERE = Path(__file__).resolve().parent
SOURCES = {"bulk": "7d64d248e1a0d40237e3e2b22b7fcdd4d9f85641e8955edbb3727a738ba5c842",
           "strict": "9124daa1d410e99dac71536d80599b59754bd26980c112518a748038b7a5e13b"}
TOOLS = {"bulk": "39eb9f644ca76bced8ea400d74db378e11dbc6ca472180f16c2737946ece5515",
         "strict": "7ca0e53aeee23966c1e1964c7db20b53ebd271a1dd47424c9b82b2f130f65da4"}
GENERATOR = "5e2188d066ef9f384e9c8827df96b31dfed15b16980ac08d3035ac7e6d033f58"
MEASURE = "501e3faea254926b35c39fb58c99cb20a49081336d0576c87f7b1a84832ad771"


def require(test, label):
    if not test:
        raise ValueError(label)


def pin(path):
    return sha256(path.read_bytes()).hexdigest()


def fixtures(m):
    def pack(fn):
        return m["sample"](json.dumps(fn, separators=(",", ":")).encode())
    slot = dict(name="v1", type="u64")
    target = dict(target="b1", args=["v1"])
    attrs = [{}, {"value": True}, {"value": 100}, {"function": "f1"}, {"mode": "wrap"}]
    ops = [dict(out=[slot], op="test", args=["v0", "v2"], attrs=a) for a in attrs]
    terms = [dict(op="branch", cond="v0", then=target, **{"else": target}),
             dict(op="jump", target="b1", args=[]), dict(op="return", values=["v1"])]
    fn = dict(name="f0", params=[slot], returns=["u64"], effects=["read", "write", "trap"], entry="b0",
              blocks=[dict(id="b0", params=[], ops=ops, term=terms[0])])
    raw = pack(fn)
    yield "typed", raw, m["expected"](raw)
    for i in range(len(raw)):
        yield "prefix", raw[:i], None
        yield "nul", raw[:i]+b"\x00"+raw[i+1:], None
    for term in terms:
        fn["blocks"][0]["term"] = term
        for n in range(1, 34):
            slot["type"] = ("x" if n % 2 else "!")*n
            frame = pack(fn)
            yield "typed", frame, m["expected"](frame)
            rev = pack(dict(reversed(fn.items())))
            yield "fallback", rev, m["expected"](rev)
    for i in range(42):
        fn["blocks"][0]["term"] = dict(op="return", values=["v1"], other=i)
        frame = pack(fn)
        yield "late", frame, m["expected"](frame)
        yield "duplicate", frame.replace(b'"other":', b'"op":'), None
    for frame, ref in m["controls"]():
        yield "original", frame, ref


def validate(args):
    root, work = args.root, args.output
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, "use python -IB")
    require(all(v.resolve() == v for v in vars(args).values()) and root not in work.parents
            and HERE not in work.parents, "private output and absolute paths")
    require(pin(args.measure) == MEASURE and pin(HERE/"generate.py") == GENERATOR, "programs")
    m = runpy.run_path(str(args.measure))
    m["validate"](root)
    exp = root/"experiments"
    engine = runpy.run_path(str(exp/"hia_partition_compare/measure.py"))
    frontend = runpy.run_path(str(exp/"hia_workspace_frontend/producer.py"))
    sys.path.insert(0, str(root))
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_runtime import _Machine, _Owner, _View
    signal.signal(signal.SIGALRM, engine["time_limit"])
    work.mkdir(mode=0o700)
    generator = (HERE/"generate.py").read_bytes()
    require(generator.count(b"return batch(s,o,w)") == 1, "single fallback")
    (work/"strict.py").write_bytes(generator.replace(b"return batch(s,o,w)", b"return 4294967295"))
    require(pin(args.compiler) == engine["SEED"] and
            pin(args.agent) == "66f84136964760e1669cd102650e2776aa532d62d8d4e7063dcb138cd5b8c7f2", "builders")
    for name in TOOLS:
        file = HERE/"generate.py" if name == "bulk" else work/"strict.py"
        data = subprocess.check_output([sys.executable, "-IB", file, root], timeout=30)
        require(sha256(data).hexdigest() == SOURCES[name], "different source")
        if name == "bulk":
            require(data == (HERE/"bulk.hepta").read_bytes(), "different reviewed assembly")
        for cmd in ([args.compiler], [args.agent, "assemble"]):
            p = subprocess.run(cmd, input=data, capture_output=True, timeout=25, check=True,
                               env=engine["ENV"], cwd=work)
            require(not p.stderr and sha256(p.stdout).hexdigest() == TOOLS[name], name)
        (work/name).write_bytes(p.stdout)
        (work/name).chmod(0o500)
    require(pin(args.baseline/"hia") == frontend["BATCH"], "original command")
    frames, inv = m["corpus"](root, args.baseline, frontend)
    for frame, ref in frames:
        for name in TOOLS:
            engine["invoke"](work/name, frame, ref)
    print("Both images reproduced all 71 batches", flush=True)
    program = assemble_program((HERE/"bulk.hepta").read_bytes())
    start = program.as_dict()["functions"][0]
    counts, vm, transcript = Counter(), Counter(), sha256()
    for kind, frame, ref in fixtures(m):
        for exe in (work/"bulk", args.baseline/"hia"):
            engine["invoke"](exe, frame, ref)
        if kind in ("typed", "fallback", "late", "duplicate"):
            engine["invoke"](work/"strict", frame, ref if kind == "typed" else None)
        transcript.update(sha256(frame).digest()+sha256(ref or b"").digest()+bytes([0 if ref else 2]))
        if counts[kind] in (0, 1, 10, 40, 90) and len(frame) < 5000:
            owners = [_Owner(-1, bytearray(frame)), _Owner(-2, bytearray(1048576)),
                      _Owner(-3, bytearray(1048576))]
            views = [_View(o, i != 0) for i, o in enumerate(owners)]
            machine = _Machine(program, 10000000, 64 << 20, None, 128)
            size, = machine.invoke(start, views)
            require(owners[0].data == frame and size == (len(ref) if ref else 0xffffffff)
                    and (not ref or owners[1].data[:size] == ref), ("VM", kind, counts[kind]))
            vm[kind] += 1
        counts[kind] += 1
    m["validate"](root)
    require(all(pin(work/k) == h for k, h in TOOLS.items()) and pin(args.baseline/"hia") == frontend["BATCH"],
            "changed executables")
    report = dict(root=m["HEAD_ID"], tools=TOOLS, sources=SOURCES, compiler=pin(args.compiler),
                  agent=pin(args.agent), vm=dict(vm), controls=dict(counts), transcript=transcript.hexdigest(),
                  inventory=sha256(m["wire"](inv)).hexdigest(), frames=len(frames),
                  input_bytes=sum(len(x) for x, _ in frames), output_bytes=sum(len(y) for _, y in frames),
                  script=pin(Path(__file__)), measure=MEASURE, generator=GENERATOR)
    (work/"result.json").write_text(json.dumps(report, sort_keys=True, indent=2)+"\n")
    print("BULK_RECORD_PASS", pin(work/"result.json"), dict(counts), dict(vm))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("root", "output", "measure", "compiler", "agent", "baseline"):
        p.add_argument("--"+key, type=Path, required=True)
    validate(p.parse_args())

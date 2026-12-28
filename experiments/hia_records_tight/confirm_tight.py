"""Exercise normal and specialization-only packers against existing controls and the HIA VM."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import runpy
import signal
import subprocess
import sys


HERE = Path(__file__).resolve().parent
P = runpy.run_path(str(HERE / "measure_tight.py"))
BULK_CHECK = "f0b494ad5c283a1432d543a30fe1702ea85ecc0a9ef86b6acd5b55472e37181b"
WORD_CHECK = "e9c3131ec1608bf3b7d2d7ceccb06388d84b90940c70828edda794927292cbd3"
AGENT = "66f84136964760e1669cd102650e2776aa532d62d8d4e7063dcb138cd5b8c7f2"
MEASURE = "501e3faea254926b35c39fb58c99cb20a49081336d0576c87f7b1a84832ad771"


def require(ok, name):
    if not ok:
        raise ValueError(name)


def digest(raw):
    return sha256(raw).hexdigest()


def pin(path, expected):
    data = path.read_bytes()
    require(digest(data) == expected, "different " + path.name)
    return data


def strict(key, raw):
    pin_source, _ = P["IMAGES"][key]
    require(digest(raw) == pin_source, "original " + key)
    entry, rest = raw.split(b"\nend\n", 1)
    target = 21
    needle = rb'(:u32 = )call\(v\d+,v\d+,v\d+\) \{"function":"f' + str(target).encode() + rb'"\}'
    replaced, n = re.subn(needle, rb'\g<1>const() {"value":4294967295}', entry)
    require(n == 1, "specialization-only mutation")
    return replaced + b"\nend\n" + rest


def execute_vm(program, frame, ref):
    from hepta.hia_program_runtime import _Machine, _Owner, _View
    owners = [_Owner(-1, bytearray(frame)), _Owner(-2, bytearray(b"\xa5") * 1048576),
              _Owner(-3, bytearray(b"\xcc") * 1048576)]
    machine = _Machine(program, 10000000, 64 << 20, None, 128)
    status, = machine.invoke(program.as_dict()["functions"][0], [_View(o, i != 0) for i, o in enumerate(owners)])
    require(owners[0].data == frame and status == (len(ref) if ref else 0xffffffff)
            and (not ref or owners[1].data[:status] == ref), "VM result")


def lexical_controls(m):
    # Exercise the short variable probe with every possible byte in
    # positions that can precede a quote. A backslash followed by a digit
    # cannot stand for an escape or a valid compact token.
    start = (b'{"name":"f","params":[],"returns":[],"effects":[],"entry":"b","blocks":['
             b'{"id":"b","params":[],"ops":[{"out":[{"name":"v0123","type":"u64"}],'
             b'"op":"int.add.wrap","args":["')
    end = b'","v1"],"attrs":{}}],"term":{"op":"ret","values":["v0"]}}]}'
    for lane in range(1, 6):
        for value in range(256):
            token = b"v" + b"3"*(lane-1) + bytes([value]) + b"9"
            raw = m["sample"](start + token + end)
            ok = 33 <= value <= 126 and value not in (34, 92)
            yield raw, m["expected"](raw) if ok else None
    for n in range(11):
        for x in b"09:;<>?":
            raw = m["sample"](start + b"v" + bytes([x])*n + end)
            yield raw, m["expected"](raw)
    for key in [b"0", b"9", b"57", b"true", b"false", b'"vn"', b"", b"00", b"3z", b"9 ", b"\x80"]:
        pre = start.split(b'"op":"int.add.wrap"', 1)[0]
        raw = m["sample"](pre + b'"op":"const","args":[],"attrs":{"value":' + key + end.split(b'"attrs":{', 1)[1])
        yield raw, m["expected"](raw) if key in (b"0", b"9", b"57", b"true", b"false", b'"vn"') else None


def main(args):
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, "isolated Python")
    require(all(p.resolve() == p for p in vars(args).values())
            and all(not args.out.is_relative_to(p) for p in (HERE, args.root, args.records)), "private paths")
    os.umask(0o077)
    args.out.mkdir(mode=0o700)
    pin(args.bulk, BULK_CHECK)
    pin(args.words, WORD_CHECK)
    pin(args.measure, MEASURE)
    pin(args.agent, AGENT)
    word = runpy.run_path(str(args.words))
    bulk = runpy.run_path(str(args.bulk))
    original = runpy.run_path(str(args.measure))
    original["validate"](args.root)
    sys.path.insert(0, str(args.root))
    from hepta.hia_agent_assembly import assemble_program
    tools = runpy.run_path(str(args.root / "experiments/hia_partition_compare/measure.py"))
    front = runpy.run_path(str(args.root / "experiments/hia_workspace_frontend/producer.py"))
    pin(args.compiler, tools["SEED"])
    signal.signal(signal.SIGALRM, tools["time_limit"])
    build = args.records / "build-0"
    report = json.loads((args.records / "report.json").read_bytes())
    candidate = build / "new-2"
    pin(candidate, "1dbd38ab6537df25bb00b195be6033eb05d47ba73575a369ae5b30b395e95f3b")
    frames, inventory = original["corpus"](args.root, build, front)
    require(report["inventory"] == inventory and report["authors"] == P["inputs"](), "inputs")
    pin(build / "hia", front["BATCH"])
    programs, images, noslow = {}, {}, {}
    for key, (src, image) in P["IMAGES"].items():
        data = pin(build / (key + ".hepta"), src)
        pin(build / key, image)
        kind = report["programs"][key]["compiler"]
        driver = candidate if kind == "borrow" else build / (kind + "-2")
        if kind != "borrow":
            pin(driver, P["COMPILERS"][kind][1])
        programs[key] = assemble_program(data)
        images[key] = {}
        for form, payload in (("normal", data), ("specialized", strict(key, data))):
            assemble_program(payload)
            built = []
            for argv in ([args.compiler], [args.agent, "assemble"], [driver]):
                process = subprocess.run(argv, input=payload, capture_output=True, cwd=args.out,
                                         timeout=30, env=tools["ENV"])
                require(process.returncode == 0 and not process.stderr and process.stdout, "compile " + key)
                built.append(process.stdout)
            require(built[0] == built[1], "Agent differs from original compiler")
            if form == "normal":
                require(digest(built[2]) == image, "measured program")
            else:
                path = args.out / (key + "-specialized")
                path.write_bytes(built[2])
                path.chmod(0o500)
                noslow[key] = path
            images[key][form] = dict(source=digest(payload), original=digest(built[0]), candidate=digest(built[2]))
        for exe in (build / key, noslow[key]):
            for raw, expected in frames:
                tools["invoke"](exe, raw, expected)
        print("Rebuilt, including strict path", key, flush=True)
    counts, transcript, vm = Counter(), sha256(), Counter()
    for kind, frame, ref in word["samples"](original, bulk):
        tools["invoke"](build / "hia", frame, ref)
        for key in P["IMAGES"]:
            tools["invoke"](build / key, frame, ref)
            if kind != "original":
                tools["invoke"](noslow[key], frame, None if kind in ("fallback", "late") else ref)
            if counts[kind] in (0, 10, 40) and len(frame) < 5000:
                execute_vm(programs[key], frame, ref)
                vm[key] += 1
        transcript.update(sha256(frame).digest() + sha256(ref or b"").digest() + bytes([0 if ref else 2]))
        counts[kind] += 1
        if sum(counts.values()) % 1000 == 0:
            print("Checked controls", sum(counts.values()), flush=True)
    require(sum(counts.values()) == 4043, "control inventory")
    edge_counts, edge_trace = Counter(), sha256()
    for frame, expected in lexical_controls(original):
        for key in ("hia", "rust", "cpp", *P["IMAGES"]):
            tools["invoke"](build / key, frame, expected)
            if key in noslow:
                tools["invoke"](noslow[key], frame, expected)
        edge_counts["accepted" if expected is not None else "rejected"] += 1
        edge_trace.update(sha256(frame).digest() + sha256(expected or b"").digest()
                          + bytes([2 if expected is None else 0]))
    for key, (_, image) in P["IMAGES"].items():
        pin(build / key, image)
        pin(noslow[key], images[key]["specialized"]["candidate"])
    pin(args.compiler, tools["SEED"])
    pin(args.agent, AGENT)
    pin(candidate, report["new_generations"][-1]["sha256"])
    original["validate"](args.root)
    result = dict(schema="hia.records.tight-controls.v1", source=report["source"], tree=report["tree"],
                  report=digest((args.records / "report.json").read_bytes()), original=front["BATCH"], agent=AGENT,
                  compiler=tools["SEED"], candidate=report["new_generations"][-1]["sha256"], frames=len(frames),
                  lexical=edge_counts, lexical_sha256=edge_trace.hexdigest(),
                  controls=counts, transcript=transcript.hexdigest(), vm=vm, images=images,
                  measure=MEASURE, bulk=BULK_CHECK, words=WORD_CHECK, checker=digest(Path(__file__).read_bytes()))
    dest = args.out / "validation.json"
    dest.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(digest(dest.read_bytes()), dict(vm))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "records", "compiler", "agent", "bulk", "words", "measure", "out"):
        p.add_argument("--" + name, type=Path, required=True)
    main(p.parse_args())

"""Bind the two cold and stdio replays and test disjoint copies in a real HIA program."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import signal
import subprocess
import sys


HERE = Path(__file__).resolve().parent
M = runpy.run_path(str(HERE / "measure_tight.py"))
EMIT = runpy.run_path(str(HERE / "emit.py"))
PIN = {
    "pair": ("30d69f44b3c3682f83fe8ac30ecd8d777a85961c4f40cbb04e021d6276d689bb",
             "a0df3b119b5cdd0ee4b70bb34b1a213ce0f83d4ec9a43d6353c164d209ecb308"),
    "lanes": ("abb7789cbf8f273d899b96adc0ce5bb355e0281286260cfdc53661f93c18ae21",
              "24fb0e3c197196dcedfbfd2a302ecacdd3f36aae84ab5a2b485c126ce61cace1"),
}
PROGRAM = """
def main(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s) < 3 or length(o) < 512:
        return 4294967295
    dest = byte(s,0)
    source = byte(s,1)+3
    count = byte(s,2)
    if source+count > length(s):
        return 4294967295
    fill_range(o,0,512,170)
    transfer(o,s,dest,source,count)
    return 512

"""


def digest(raw):
    return sha256(raw).hexdigest()


def require(value, label):
    if not value:
        raise ValueError(label)


def boundaries():
    for count in [*range(70), 95, 96, 127, 128, 129, 254, 255]:
        for j in range(16):
            start = j if j != 15 else 255
            dest = (j*11+count) % 16 if j != 15 else 255
            prefix = bytes([dest, start, count]) + b"\x17"*start
            data = bytes((i*37+j*31+count) % 256 for i in range(count))
            out = b"\xaa"*dest + data + b"\xaa"*(512-dest-count)
            yield prefix + data, out
        if count:
            yield bytes([19, 2, count]) + b"\x88"*(count+1), None
    for n in (0, 1, 2):
        yield b"\x01"*n, None


def qualify(args):
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, "isolated interpreter")
    os.umask(0o077)
    require(digest((args.borrow / "repeat.py").read_bytes()) ==
            "4ab06adc2b184b6a1a4516d88860ba2d7fceffa2dd567727f9969a7ce7db0930", "cold replay")
    require(digest((args.borrow / "qualification.py").read_bytes()) ==
            "c00602a3007942078e09f18f95606861633dd4f671dd70656a12cdd580813f37", "stdio replay")
    r = runpy.run_path(str(args.borrow / "repeat.py"))
    q = r["Q"]
    result = dict(schema="hia.records.tight-qualification.v1", base=r["BASE"], tree=r["TREE"],
                  verifier=digest(Path(__file__).read_bytes()), profiles={}, authors=M["inputs"]())
    stock, result["stock"] = q["controller"](args.stock, q["STOCK"])
    require(len({row["case"] for row in stock}) == 681, "case ids")
    result["counts"] = Counter(row["role"] for row in stock)
    m = runpy.run_path(str(args.root / "experiments/hia_partition_compare/measure.py"))
    signal.signal(signal.SIGALRM, m["time_limit"])
    require(digest(args.words.read_bytes()) == "c59785494b63f204fc999bc4cf279d09bc8318e3302517dd7d71dbeaaf810ce6",
            "assembler front end")
    sys.argv[1:] = [str(args.root)]
    author = runpy.run_path(str(args.words))
    emit = author["G"]["generate"]
    emit.__globals__.update(PROGRAM=PROGRAM, Builder=author["Bulk"], WORDS={})
    source = emit()
    from hepta.hia_agent_assembly import assemble_program
    assemble_program(source)
    result["copy_test"] = digest(source)
    args.output.mkdir(mode=0o700)
    (args.output / "test.hepta").write_bytes(source)
    for name, (src, cli, flat) in M["COMPILERS"].items():
        folder = args.snapshots / name
        changes = dict(r["CHANGES"])
        changes["examples/hia_bootstrap/selfhost.hepta"] = src
        changes["tools/generate_hia_selfhost.py"], changes["docs/HIA_SELFHOST_CORE_SUPPORT.json"] = PIN[name]
        r["cold"].__globals__["CHANGES"] = changes
        cold = r["cold"](folder)
        require(cold["generations"] == [flat]*3, "flat generations")
        candidate, report = q["controller"](folder / "stdio", flat)
        require(candidate == stock, "controller calls")
        compared = {}
        for kind in ("input", "output"):
            corpus = [args.stock / "cases", folder / "stdio/cases"]
            names = [sorted(str(p.relative_to(d)) for p in d.rglob("*." + kind + ".bin")) for d in corpus]
            require(names[0] == names[1] and len(names[0]) == 1206, "controller inventory")
            rows = []
            for file in names[0]:
                a, b = [(d / file).read_bytes() for d in corpus]
                require(a == b, "controller byte mismatch")
                rows.append((file, digest(a)))
            compared[kind] = dict(pairs=len(rows), inventory_sha256=digest(json.dumps(rows).encode()))
        require(digest((folder / "cmd3").read_bytes()) == cli, "compiler")
        machine = EMIT["payload"](name)
        build = subprocess.run([folder / "cmd3"], input=source, capture_output=True, cwd=args.output,
                               timeout=30, env=m["ENV"])
        require(build.returncode == 0 and not build.stderr and build.stdout.count(machine) == 1, "test image")
        exe = args.output / name
        exe.write_bytes(build.stdout)
        exe.chmod(0o500)
        trace = sha256()
        counts = Counter()
        for raw, out in boundaries():
            m["invoke"](exe, raw, out)
            trace.update(sha256(raw).digest() + sha256(out or b"").digest() + bytes([2 if out is None else 0]))
            counts["refusals" if out is None else "accepted"] += 1
        result["profiles"][name] = dict(changes=changes, cold=cold, stdio=report, compared=compared, cli=cli,
                                        test_image=digest(build.stdout), payload=digest(machine),
                                        transcript=trace.hexdigest(), cases=counts)
    (args.output / "qualification.json").write_text(json.dumps(result, sort_keys=True, indent=2) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for field in ("root", "words", "snapshots", "stock", "borrow", "output"):
        p.add_argument("--" + field, type=Path, required=True)
    qualify(p.parse_args())

"""Check the original reader controls plus compact and fallback list witnesses."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import runpy
import subprocess

HERE = Path(__file__).resolve().parent
SCAN = HERE.parent/"hia_records_scan"
READER = SCAN/"check_reader.py"
LIMITS = "dd8dbb87e31358eaed9cfb73246b3bab232761a9f28e2f0965a1aedef37894a8"
SYNTAX = "77790ba4599c4ec4d7732b7e67b0e45382826688cd37dffd9dabb08e7156772e"
DIRTY = "0fa5333e9ad031fb1bd11ad03c98ca032d296dbd58807033ce8efc967e6f53e4"


def controls():
    if sha256(READER.read_bytes()).hexdigest() != "4fba2d4c442afae697015a4955d097d1bdcc11113ba199194ff3b0a7f6985240":
        raise ValueError("scan controls")
    if sha256((SCAN/"compare_reader.py").read_bytes()).hexdigest() != "f50e48c2b3dfea4ef76060b27a7a8697d92798b813d55fc7d51e6943f4b0868c":
        raise ValueError("scan comparison")
    return runpy.run_path(str(READER))


def extra(simple):
    for n in (0, 1, 2, 7, 8, 9, 127, 128, 129):
        name = b"a" * n
        for text in (name, name+b",z", b"x,"+name, b"x,"+name+b",z", name+b",", b","+name):
            yield simple.replace(b"ret(v0)", b"ret("+text+b")")
        for text in (name+b":u32", b"x:"+name, name+b":u32 ", b"v0 : "+name, name+b":u32\t"):
            yield simple.replace(b"v0:u32", text)
    for token in (b"v1,v2", b"v1, v2", b"v1,\tv2", b"v1,\xc2\xa0v2", b"v1,\xe2\x80\x85v2"):
        yield simple.replace(b"ret(v0)", b"ret("+token+b")")
    for value in (b'-0', b' -0 ', b'"a\\nb"', b'"\\u0061"', b'"a b"', b'"\xc3\xa9"', b'"a\\\\b"'):
        yield simple.replace(b"1234", value)


def run(work, sources, need):
    from hepta.hia_agent_assembly import assemble_program
    check = controls()
    base = check["BASE"]
    paths = [work/key for key in sources]
    programs = {("base" if k=="full" else k):assemble_program(v) for k,v in sources.items()}

    def observe(path, raw):
        out = subprocess.run([path], input=raw, capture_output=True, cwd=work, timeout=8,
                             env={"LANG": "C", "PATH": ""})
        need(not out.stderr and out.returncode in (0, 2, 3)
             and bool(out.stdout) == (out.returncode == 0), "unexpected command status")
        return out.returncode, out.stdout

    def sequence(cases, boundary):
        totals = Counter()
        digest = sha256()
        for item in cases:
            raw = item[1]
            status, reply = observe(paths[0], raw)
            if boundary:
                need(status == item[2], "limit status")
            for path in paths[1:]:
                need(observe(path, raw) == (status, reply), (path.name, item[0]))
            totals[str(status)] += 1
            digest.update(sha256(raw).digest() + sha256(reply).digest() + bytes([status]))
        return dict(counts=dict(totals), transcript=digest.hexdigest())

    dirty = base["compare_vm"](programs, paths, lambda path, raw: observe(path, raw)[1], need)
    need(dirty["transcript"] == DIRTY, "original VM transcript")
    vm = base["vm"]
    digest = sha256()
    count = 0
    # Exercise partial writes before, inside and after the two-element
    # reservation. Source marks force the original path on the same data.
    simple = base["SIMPLE"]
    for raw in (simple.replace(b"ret(v0)", b"ret(v0,v1)"),
                simple.replace(b"ret(v0)", b"ret(v0,)"),
                simple.replace(b"v0:u32", b"v0:u32 "),
                simple.replace(b"1234", b'-0')):
        reply = observe(paths[0], raw)[1]
        edge = reply.find(b'["v0","v1"]') if reply else -1
        caps = {0, 7, 64, 4096, len(reply), max(len(reply)-1, 0)}
        if edge >= 0:
            caps.update(range(edge-1, edge+13))
        for cap in sorted(caps):
            for marks in (False, True):
                expected = vm(programs["base"], raw, cap, 131072, marks)
                for k, p in programs.items():
                    if k != "base":
                        need(vm(p, raw, cap, 131072, marks) == expected, "partial output or scratch")
                status, data, scratch = expected
                digest.update(sha256(raw).digest() + status.to_bytes(8, "little") + sha256(data).digest()
                              + sha256(scratch).digest())
                count += 1
    print("VM controls passed", count, flush=True)
    limits = sequence(check["limits"](), True)
    need(limits["transcript"] == LIMITS, "resource controls")
    extra_cases = sequence((("list", raw) for raw in extra(simple)), False)
    syntax = sequence(check["controls"](), False)
    need(syntax["transcript"] == SYNTAX, "syntax controls")
    return dict(vm=dirty, list_vm=dict(cases=count, transcript=digest.hexdigest()),
                limits=limits, lists=extra_cases, syntax=syntax)

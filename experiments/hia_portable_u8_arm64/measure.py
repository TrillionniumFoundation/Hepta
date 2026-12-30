# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Linux AArch64 build, run and cross-assembly of fixed pure arithmetic cases."""
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import resource
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
BASE = "faf0dfc09d695c875735c3205fb4ac0043b318c3680c5451b19c640d8e2149aa"
KIT = "a71868a1b5cb3cf7f2723ca209c63bfdbbf9bc118f5cb96cc2cfecc93cdb176b"
SRC = ("a6deb0e8bdb4df3ede1ee0def073397c301e4b1b9f83e4ae969264c1eabaa4c5",
       "48075731b3b4f3e029b309ee29f2da6bb782fed686e2b40e14f1bbbdb00bc473")
BIN = ("192f6bcd5a324dfc2b6d100a1ce4024fa9a1bc1ed17d5a6ec91ccc31c0c54501",
       "ce0033aa85eae8ea3e156427cdf3d62bfb3e7dba7d3460f3ea42dbdd332f25fd")
ENV = {"PATH": "/usr/bin:/bin", "LC_ALL": "C"}
MACROS = {
    "corpus.py": "9129db2dee18762fa4c3d01739c8a94dee76df3b4c4b60351feb1e1b86d92264",
    "validate.py": "8b3b222c95d5579ac2fa39290c143f1f952d3adf4a0435c682c7c6647604be62",
    "decode.py": "08ed6d0a276040c5ba3ca85f386b06b587cf2c4789bdeae54352ea1ac8f773ba",
    "results.json": "39ba2f9d4b15a08e88ec4ad3a966de7c2f117093350f943b5dc4a591edef46c5",
}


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
    # The ELF's own entry applies CPU=20, STACK=8 MiB, CORE=0. A lower hard
    # CPU limit makes its prlimit64 fail. Use a shorter external wall timeout.
    for key, cap in [(resource.RLIMIT_CPU, 20), (resource.RLIMIT_AS, 2 << 30),
                     (resource.RLIMIT_STACK, 8 << 20), (resource.RLIMIT_CORE, 0)]:
        resource.setrlimit(key, (cap, cap))


def arm(path, packet, code=0):
    p = subprocess.run(["qemu-aarch64", path], input=packet, capture_output=True,
                       timeout=10, preexec_fn=limits, env=ENV)
    need(p.returncode == code and not p.stderr and bool(p.stdout) == (code == 0),
         (path.name, len(packet), code, p.returncode, p.stderr[:80]))
    return p.stdout


def assemble_frontends(root, region, g3, kit, prev, folder):
    from hepta.hia_agent_assembly import assemble_program
    pin(g3, BASE)
    pin(kit/"hia", KIT)
    paths = [prev/"lower.hepta.inc", HERE/"v1v2.hepta.inc"]
    candidate = subprocess.check_output(
        [sys.executable, "-IB", HERE/"v1.py", root, prev], timeout=30)
    need(candidate == pin(paths[1], SRC[1]), "v1 grammar regeneration")
    executables = []
    for i, path in enumerate(paths):
        raw = pin(path, SRC[i])
        # Both assembly operations run on AArch64. No x64 program builds the ELF.
        first = arm(g3, raw)
        packaged = arm(kit/"hia", raw)
        need(first == packaged and digest(first) == BIN[i]
             and first[16:20] == b"\x02\x00\xb7\x00", "ARM64 ELF")
        exe = folder/("lower-" + str(i))
        with exe.open("xb") as out:
            out.write(packaged)
        executables.append(exe)
    models = json.loads(subprocess.check_output(
        [sys.executable, "-IB", HERE/"check_image.py", root, region, paths[0], executables[0],
         paths[1], executables[1]], timeout=60))
    frozen = []
    for i, exe in enumerate(executables):
        pin(exe, BIN[i])
        exe.chmod(0o500)
        program = assemble_program(paths[i].read_bytes())
        frozen.append((exe, program, dict(source=SRC[i], image=BIN[i], core=program.sha256,
                                          model=models[i], size=exe.stat().st_size)))
    return frozen


def execute(front, packet, negative=False):
    from hepta.hia_program_runtime import _Machine, _Owner, _View
    exe, program, _ = front
    actual = arm(exe, packet, 75 if negative else 0)
    vm = _Machine(program, 3_000_000, 1 << 20, None, 128)
    before = bytearray(packet)
    out = bytearray(b"\xa5" * (1 << 20))
    scratch = bytearray(1 << 20)
    status, = vm.invoke(vm.functions["f0"], [
        _View(_Owner(-1, before), False), _View(_Owner(-2, out), True), _View(_Owner(-3, scratch), True)])
    need(before == packet, "source changed")
    if negative:
        need(status == 0xffffffff and actual == b"", "rejection")
    else:
        need(status == len(actual) and actual == out[:status], "ARM64 result vs Core VM")
    return actual, vm.steps


def more_cases(root, rows, corpus):
    originals = [r for r in rows if not r["accepted"] and r["group"] in ("entry","exports") and
                 ("/mcp-cold-onboarding/" in r["path"] or r["path"].endswith(
                     ("/portable-v1.hepta", "/hia_line_endings/u8.hepta")))]
    need(len(originals) == 5, "additional paths")
    edge = (0, 1, 2, 127, 128, 254, 255, 256, 257, 2**31-1, 2**31, 2**32-1)
    for record in originals:
        path = record["path"]
        if "onboarding" in path:
            extra = 2 if path.endswith("/negative.hepta") else 1
            rule = lambda x, b=extra: (3*x + b) % 256
            vectors = corpus.unary()
        elif "line_endings" in path:
            rule = lambda p, q, r: (p+q+r-255) % 256
            vectors = list(product(edge, repeat=3))
        else:
            rule = lambda x: (x-1) % 256
            vectors = corpus.unary()
        yield path, pin(root/path, record["source"]), vectors, rule


def malformed(portable):
    for label, old, new in [
        ("param-name", b"block entry(p0:u8)", b"block entry(q0:u8)"),
        ("param-type", b"block entry(p0:u8)", b"block entry(p0:u32)"),
        ("param-extra", b"block entry(p0:u8)", b"block entry(p0:u8,x:u8)"),
        ("param-missing", b"block entry(p0:u8)", b"block entry()"),
        ("star", b"block entry(p0:u8)", b"block entry(*)"),
        ("literal", b'const() {"value":255}', b"const 255"),
        ("range", b'{"value":255}', b'{"value":256}'),
        ("key", b'{"value":255}', b'{"other":255}'),
        ("missing-brace", b'{"value":255}', b'{"value":255'),
        ("double-key", b'{"value":255}', b'{"value":255,"value":1}'),
    ]:
        need(old in portable, label)
        yield label, portable.replace(old, new, 1)


def exercise(root, region, g3, kit, matrix, prev, base, xcross, folder):
    for file, pinsha in MACROS.items():
        pin(prev/file, pinsha)
    sys.path[:0] = [str(prev), str(base), str(root)] + [
        str(root/"experiments"/name) for name in ("hia_win64_source", "hia_win64_coff", "hia_portable_flow")]
    import corpus
    import validate
    pin(base/"replay.py", validate.PREVIOUS)
    pin(base/"proof.py", validate.PROOF)
    import replay as pre
    from hepta.hia_agent_assembly import assemble_program, render_assembly
    from proof import z
    need(z.get_version_string() == "4.15.4", "solver")
    rows = [json.loads(l) for l in pin(matrix, pre.MATRIX).splitlines()]
    need(len(rows) == 113, "deferred inventory")
    pin(kit/"hia-cross", pre.A)
    pin(xcross, pre.X)
    old, new = assemble_frontends(root, region, g3, kit, prev, folder)
    # The x86-64 cross command is an independent byte comparison only.
    # The payload is ALWAYS the actual stdout of an AArch64 frontend.
    commands = (["qemu-aarch64", kit/"hia-cross"], [xcross])
    history = json.loads((prev/"results.json").read_bytes())
    tests = []
    for row, key in zip([r for r in rows if r["group"] == "v2" and not r["accepted"]],
                        pre.KEYS, strict=True):
        if key == "root":
            oracle = lambda x, y: 1 if x < y else 4
            vectors = corpus.boundary()
        else:
            oracle = lambda x, k=key: (x + (-1 if k == "added" else 51)) % 256
            vectors = corpus.unary()
        tests.append((row["path"], pin(root/row["path"], row["source"]), vectors, oracle))
    tests.extend(corpus.cases())
    need(len(tests) == len(history["accepted"]) == 17, "frozen scope")
    v1 = list(more_cases(root, rows, corpus))
    accepted = {}
    for label, raw, vectors, rule in tests + v1:
        prior = history["accepted"].get(label)
        metrics = {}
        if prior:
            alt, steps = execute(old, raw)
            need(steps == prior["frontend_vm_steps"] and digest(alt) == prior["output"], label)
            metrics["frozen_v2"] = steps
            from_new, metrics["extended_v2"] = execute(new, raw)
            expanded = render_assembly(assemble_program(raw).as_dict()).encode()
            need(assemble_program(expanded).sha256 == prior["source_core"], "equivalent v1")
            from_v1, metrics["extended_v1"] = execute(new, expanded)
            need(alt == from_new == from_v1, "spelling or compiler disagreement")
        else:
            _, metrics["old_rejection"] = execute(old, raw, True)
            alt, metrics["extended_v1"] = execute(new, raw)
        report, fn, args, values, returned = validate.semantics(raw, alt, vectors, rule)
        objects = validate.products(pre, commands, alt, fn, args, values, returned)
        if prior:
            need(objects == prior["objects"], "objects changed")
            for key, val in report.items():
                need(val == prior[key], ("record changed", label, key))
        accepted[label] = dict(report, steps=metrics,
                               objects={t: info["object"] for t, info in objects.items()})
    rejection = {}
    for label, raw in corpus.negative():
        _, steps = execute(old, raw, True)
        _, also = execute(new, raw, True)
        need(history["rejected"][label] == dict(input=digest(raw), steps=steps), "negative case")
        rejection[label] = [steps, also]
    extra = {}
    portable, = [src for name, src, _, _ in v1 if name.endswith("/portable-v1.hepta")]
    for key, raw in malformed(portable):
        _, extra[key] = execute(new, raw, True)
    # Same observable function for the two affine proposals. The third is
    # intentionally different but perfectly well-typed.
    affine = {Path(k).stem: r["vector_digest"] for k,r in accepted.items()
              if "/mcp-cold-onboarding/" in k}
    need(affine["candidate"] == affine["baseline"] != affine["negative"], "affine control")
    return dict(assembler=BASE, packaged=KIT, cross_arm64=pre.A, cross_control=pre.X,
                old=old[2], new=new[2], frozen_cases=len(tests), extra_paths=len(v1),
                rejects_both=len(rejection), v1_controls=len(extra),
                vectors=sum(r["vectors"] for r in accepted.values()),
                object_pairs=sum(len(r["objects"]) for r in accepted.values()),
                cases=accepted, refusals=rejection, extra_refusals=extra)


if __name__ == "__main__":
    with TemporaryDirectory() as name:
        args = [Path(s).resolve(strict=True) for s in sys.argv[1:]]
        print(json.dumps(exercise(*args, Path(name)), indent=2, sort_keys=True))

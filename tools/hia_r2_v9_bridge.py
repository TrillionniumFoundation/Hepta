# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Reproduce the Linux x86-64 R2, v9 and widened v9 HIA compilers in a fresh directory."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tempfile

from tools.qualify_hia_selfhost import SOURCE, build_seed, compile_stage
from tools.qualify_hia_selfhost_cli import inspect_executable

DATA = Path(__file__).with_name("hia_bridge_data")
R2 = "4bffa72ec892218c1375f2fac9b22fc3e2609a3149e1750179464a742d97ef0d"
V9 = "0970f0d5fecf96f0e8fd206ff269202705760fcd8a484cde2776527b19435df2"
FLAT = {
    "r2": "2a601d7f3ec02eb39112fdb2f9de8d866f44b719f6522292a611511322849605",
    "v9": "6a36d0579215aa5be10caa52c1de632589e5a25003d7ac58dea6936b60d8c2d3",
    "wide": "2996dd47258f4214a94cef40132ae077ef9324ad94d19959724f3396a031c3ce",
}
ELF = {
    "r2": "70dd4b33b09d23bca1d6daacedda76b5c301872b01c458de42abaa253095f612",
    "bridge": "01f344b6135cae7d783bb7330c491ac3926960b1142790e1813bde2c3f956ee5",
    "v9": "b599889cc4fedcc68e68fdc6a5db7de2f7668e1fbb0f5d6bcd3fc4c5825500b0",
    "wide": "c404986ef8f71e51fbeb05ef26b74afd61eef4f1617768950ba510ffc0a61774",
    "return": "dbc5bfd8bc8b745c80542d3405599cad611bec8b5947f217716cae36fd50d65f",
    "hello": "6ff3eed6d5281293d610f8128ee607b9dc8149ab72b11ee644ed54b4d30fe819",
}


def need(condition, label):
    if not condition:
        raise ValueError(label)


def digest(raw):
    return sha256(raw).hexdigest()


def once(raw, before, after):
    need(raw.count(before) == 1, f"ambiguous source site {before!r}")
    return raw.replace(before, after)


def executable(raw):
    return once(raw, b" selfhost\n", b" selfhost_exec\n")


def sources(v9):
    r2 = SOURCE.read_bytes()
    need(digest(r2) == R2 and digest(v9) == V9, "unexpected compiler sources")
    # v8 lacks the single word load in v9's f37. Load bytes in order so the first
    # inaccessible byte still traps. The resulting compiler accepts v9 itself.
    bridge = once(v9, b"program.v9 selfhost\n", b"program.v8 selfhost\n")
    bridge = once(bridge, b"  v3:u64 = buffer.load.u64.le(v0,v2)\n",
                  b'  v3:u64 = call(v0,v2) {"function":"f127"}\n')
    bridge += (DATA / "load64.hia").read_bytes()
    need(digest(executable(bridge)) == "8288edb9550a0a2774ac9f0034177f6c199c5363717db4d2240de80add36cf0d",
         "lowering changed")
    # Keep the widened development compiler distinct from the pinned 8,192-op v9.
    # 8,576 ops plus block, function and fixed relocations fit 12,000 entries.
    need(8576 + 2 * 1536 + 2 * 128 + 2 <= 12000, "relocation budget")
    site = (b'  v4:u64 = call(v2,v3) {"function":"f39"}\n'
            b'  v5:u64 = const() {"value":8192}\n  v6:bool = compare.ge(v4,v5)\n')
    wide = once(v9, site, site.replace(b"8192", b"8576"))
    return dict(r2=r2, bridge=bridge, v9=v9, wide=wide)


def seed(work, source):
    image, _ = build_seed(work, source)
    for label in ("B1", "B2", "B3"):
        image, receipt = compile_stage(work, label, image, source,
                                       image_format="seed-shared" if label == "B1" else "flat-x86-64",
                                       workspace_fill=90 if label == "B3" else 0)
        need(digest(image.read_bytes()) == receipt["produced_sha256"] == FLAT["r2"], label)
    return image


def run(out, v9, base=None):
    src = sources(v9)
    out = out.resolve()
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    rows = []

    def put(name, raw):
        need(digest(raw) == ELF[name], f"unexpected {name} ELF")
        inspect_executable(raw)
        path = out / ("hia-" + name)
        path.write_bytes(raw)
        path.chmod(0o700)
        return path

    def invoke(tool, data, status=0):
        need(digest(tool.read_bytes()) == ELF[tool.name[4:]], "compiler drift")
        result = subprocess.run([tool], env={}, input=data, capture_output=True, timeout=60)
        need(result.returncode == status and not result.stderr, f"{tool.name} status {result.returncode}")
        need(0 < len(result.stdout) <= 1048576 if status == 0 else not result.stdout, "output contract")
        rows.append(dict(tool=tool.name, source=digest(data), status=status, output=digest(result.stdout)))
        return result.stdout

    with tempfile.TemporaryDirectory(dir=out) as tmp:
        work = Path(tmp)
        compiler = base if base is not None else seed(work, src["r2"])
        need(digest(compiler.read_bytes()) == FLAT["r2"], "R2 flat compiler")
        image, receipt = compile_stage(work, "standalone", compiler, executable(src["r2"]))
        need(receipt["produced_sha256"] == ELF["r2"], "R2 compiler receipt")
        r2 = put("r2", image.read_bytes())
    for name, raw in src.items():
        (out / (name + ".hepta")).write_bytes(executable(raw))
    need(invoke(r2, executable(src["r2"])) == r2.read_bytes(), "R2 fixed point")
    bridge = put("bridge", invoke(r2, executable(src["bridge"])))
    original = put("v9", invoke(bridge, executable(src["v9"])))
    wide = put("wide", invoke(original, executable(src["wide"])))
    invoke(original, executable(src["r2"]), 2)
    returning = put("return", invoke(wide, executable(src["r2"])))
    need(invoke(returning, executable(src["r2"])) == r2.read_bytes(), "return to R2")
    need(invoke(wide, executable(src["v9"])) == original.read_bytes(), "return to v9")
    for name, tool in (("r2", r2), ("v9", original), ("wide", wide)):
        raw = src[name]
        need(invoke(tool, executable(raw)) == tool.read_bytes(), name + " fixed point")
        flat = invoke(tool, raw)
        need(digest(flat) == FLAT[name], name + " raw compiler")
        (out / (name + ".bin")).write_bytes(flat)
        invoke(tool, b"", 2)
        invoke(tool, raw.ljust(1048577, b" "), 3)
    hello = put("hello", invoke(original, (DATA / "hello.hia").read_bytes()))
    need(invoke(hello, b"") == b"HIA\n", "sample output")
    result = dict(schema="hepta.hia.r2-v9-bridge.v1", host_seed_built=base is None,
                  images=FLAT, executables=ELF, observations=rows, production_qualified=False)
    (out / "chain.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--v9-source", type=Path, required=True)
    parser.add_argument("--r2-b3", type=Path, help="Use an existing pinned raw R2 B3 compiler")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = run(args.output, args.v9_source.read_bytes(), args.r2_b3)
    print(json.dumps(result["images"], sort_keys=True))


if __name__ == "__main__":
    main()

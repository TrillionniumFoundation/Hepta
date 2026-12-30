"""Native Linux x86-64 replay of three HIA-written AArch64 compiler sources."""

import argparse
from collections import Counter
import json
from pathlib import Path
import platform
import re
import struct
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from compiler import checked, diagnostic, digest, generate, need, once
from cases import controls

SOURCES = {
    "native/native": "4e24190bbe68e2bd6a4d33bfe8913b77f7d7c25f6a06add6bd917db67c3485e5",
    "cold/cold": "ed5306323d1cca630b65e0eee8aef76eb0eb1e14d2dd85c5ca822da76c279dd6",
    "self/compiler": "3a05940f343552c02bade941d58801f74aa63cb844841692a28120409326aced",
}
TOOLS = {
    "seed": "763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60",
    "shim": "25a653359c875911ae311ac1d58ea08ba1acf3ffda9e1b0663b0d0aef17e44d6",
    "wide3": "9febe86a9f15b947bffd0a7a0a758b2e9c748c0fe2a20f20a48b48cca33f5b18",
    "bounded3": "f7fe3276bd5e34ab784c4acd3584c0d747e3b327160e07d5e126057f5d557501",
    "selector": "bd02cb0de4024846b51bfa5511a068c7742fe7317c3511ccf3279a49711dd815",
    "normalizer": "536ff972fee27596831d678fcd90d4426db32d55d837184224ad42e528ef80a7",
    "diagnostic": "c2f934ba8086f11268f6593d629648825dc466203a495983b444d9b32d11f7de",
    "edge18": "6b3c84533b0497f397ebed853622e87313ea42290039503e3b0bfe84fec4b8ba",
}


def inventory(data):
    return {"bytes": len(data), "sha256": digest(data)}


class Workspace:
    def __init__(self, args):
        self.root = args.root.resolve(strict=True)
        self.out = args.out.resolve()
        for tree in (self.root, HERE):
            need(not self.out.is_relative_to(tree), "use a fresh output outside source directories")
        self.out.mkdir(mode=0o700)

    def install(self, name, data, witness=None):
        path = self.out / name
        checked(data, witness or TOOLS[name], name)
        with path.open("xb") as stream:
            stream.write(data)
        path.chmod(0o500)

    def run(self, name, data, *, refuse=False):
        result = subprocess.run([self.out / name], cwd=self.out, capture_output=True,
                                input=data, env={"PATH": "", "LC_ALL": "C"}, timeout=60)
        expected = 2 if refuse else 0
        need(not result.stderr and result.returncode == expected and bool(result.stdout) != refuse,
             f"{name} on {digest(data)} returned {result.returncode}, {len(result.stdout)} bytes")
        return result.stdout

    def bootstrap(self, args):
        self.install("seed", args.seed.read_bytes())
        profile = self.root / "experiments/hia_wide_direct"
        for name, previous, source in (("shim", "seed", "shim"), ("wide3", "shim", "wide"),
                                       ("bounded3", "wide3", "bounded"), ("selector", "seed", "selector")):
            raw = (profile / (source + ".hepta")).read_bytes()
            generated = self.run(previous, raw)
            if args.tools and name in ("wide3", "bounded3", "selector"):
                existing = (args.tools / name).read_bytes()
                need(existing == generated, f"existing {name} differs from reconstruction")
                generated = existing
            self.install(name, generated)
        normal = (self.root / "examples/hia_bootstrap/assembly_v2_frontend.hepta").read_bytes()
        executable = self.run("seed", once(normal, b" assembly_v2_frontend\n", b" selfhost_exec\n"))
        if args.normalizer:
            existing = args.normalizer.read_bytes()
            need(existing == executable, "existing normalizer differs from reconstruction")
            executable = existing
        self.install("normalizer", executable)
        probe = diagnostic((profile / "bounded.hepta").read_bytes())
        self.install("diagnostic", self.run("bounded3", probe))
        source = generate(self.root)
        (self.out / "edge18.hepta").write_bytes(source)
        image = self.run("wide3", source)
        self.install("edge18", image)
        need(self.run("edge18", source) == image, "edge18 fixed point")
        return source


def shorten(source):
    from hepta.hia_agent_assembly import _BLOCK, _FUNCTION

    edits, lines, entry = Counter(), [], None
    for raw in source.decode().splitlines(keepends=True):
        line = out = raw.strip()
        fn, block = _FUNCTION.fullmatch(line), _BLOCK.fullmatch(line)
        if line.startswith("hia-asm.v1 "):
            out = line.replace("hia-asm.v1 ", "hia-asm.v2 ", 1)
        elif fn:
            entry = (fn.group(5), fn.group(2))
        elif block and block.groups() == entry and len(block.group(2)) > 1:
            out = f"block {entry[0]}(*)"
            edits["entry"] += 1
        elif m := re.fullmatch(r'([^=]+) = const\(\) \{"value":(-?[0-9]+|true|false|null)\}', line):
            out = f"{m[1]} = const {m[2]}"
            edits["const"] += 1
        elif m := re.fullmatch(r'([^=]+) = call\(([^()]*)\) \{"function":"([A-Za-z_0-9]+)"\}', line):
            out = f"{m[1]} = call {m[3]}({m[2]})"
            edits["call"] += 1
        if line == "end":
            entry = None
        lines.append(raw if line == out else raw.replace(line, out, 1))
    need(set(edits) == {"entry", "call", "const"}, "all three shorthands")
    return "".join(lines).encode(), edits


def elf_text(obj, machine):
    need(obj[:7] == b"\x7fELF\x02\x01\x01" and struct.unpack_from("<HH", obj, 16) == (1, machine),
         "ELF64 little endian ET_REL machine")
    off, = struct.unpack_from("<Q", obj, 40)
    width, count, names = struct.unpack_from("<HHH", obj, 58)
    need(width == 64 and 0 < names < count and off + width * count <= len(obj), "section table")
    rows = [struct.unpack_from("<IIQQQQIIQQ", obj, off + width * i) for i in range(count)]

    def contents(row):
        start, size = row[4:6]
        need(start + size <= len(obj), "section bounds")
        return obj[start:start + size]

    strings = contents(rows[names])
    text, = [r for r in rows if strings[r[0]:].split(b"\0", 1)[0] == b".text"]
    need(text[1] == 1 and text[2] == 6 and text[5] > 0, "executable PROGBITS")
    return contents(text)


def framed(source, label):
    header, body = source.split(b"\n", 1)
    return header.rsplit(b" ", 1)[0] + b" " + label + b"\n" + body


def diagnose(ws, raw):
    for old in ("wide3", "bounded3"):
        ws.run(old, raw, refuse=True)
    error, offset, phase, count = struct.unpack("<4Q", ws.run("diagnostic", raw))
    edge = raw[raw.rfind(b"(", 0, offset) + 1:offset]
    need(error == 15 and phase == 0 and raw[offset:offset+1] == b")" and edge.count(b",") == 16
         and count == raw[:offset].count(b"\nfn "), "unexpected old refusal")
    return {"error": error, "phase": phase, "offset": offset, "line": 1 + raw[:offset].count(b"\n"),
            "function": f"f{count - 1}", "edge_arity": 17}


def replay(ws, key, original, assemble):
    path = f"experiments/hia_a64_{key}.hepta"
    raw = checked((ws.root / path).read_bytes(), original, path)
    short, edits = shorten(raw)
    need(ws.run("normalizer", raw) == raw, "v1 identity")
    normalized = ws.run("normalizer", short)
    need([x.strip() for x in raw.splitlines()] == [x.strip() for x in normalized.splitlines()],
         "v2 round trip")
    core = assemble(raw)
    need(core.canonical_bytes == assemble(short).canonical_bytes == assemble(normalized).canonical_bytes,
         "canonical Core drift")
    ws.run("edge18", short, refuse=True)  # This backend accepts v1 only.
    arities = Counter(line.count(b",") + 1 for line in raw.splitlines()
                      if line.startswith(b"block ") and line.count(b",") >= 16)
    old = diagnose(ws, raw)
    ws.run("wide3", normalized, refuse=True)
    ws.run("bounded3", normalized, refuse=True)
    products = []
    for source in (raw, normalized):
        flat = ws.run("edge18", source)
        request = ws.run("selector", b"o" + source)
        need(request == framed(source, b"selfhost_elf"), "ELF framing changed body")
        obj = ws.run("edge18", request)
        need(elf_text(obj, 62) == flat, "x86-64 object and original flat text differ")
        products.append((flat, obj))
    need(products[0] == products[1], "v1 and normalized v2 generated different products")
    flat, obj = products[0]
    name = key.split("/")[-1]
    for suffix, data in ((".v2.hepta", short), (".normalized.hepta", normalized),
                         (".flat", flat), (".o", obj)):
        (ws.out / (name + suffix)).write_bytes(data)
    return {"path": path, "original": inventory(raw), "v2": inventory(short), "edits": dict(edits),
            "normalized": inventory(normalized), "core_sha256": core.sha256,
            "blocks_over_16": {str(k): v for k, v in arities.items()}, "original_refusal": old,
            "flat": inventory(flat), "elf_object": inventory(obj)}


def save(ws, name, report):
    data = (json.dumps(report, sort_keys=True, indent=2) + "\n").encode()
    (ws.out / name).write_bytes(data)
    need(data == (HERE / name).read_bytes(), f"{name} changed")
    print(f"{name} {digest(data)}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "seed", "out"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--tools", type=Path, help="compare existing wide3, bounded3 and selector")
    parser.add_argument("--normalizer", type=Path, help="compare existing native normalizer")
    parser.add_argument("--cross", action="store_true", help="run pinned x86-64 cross compilers")
    parser.add_argument("--regression", action="store_true", help="check the previous wide-profile inventory")
    args = parser.parse_args()
    need(sys.platform == "linux" and platform.machine() == "x86_64", "requires Linux x86-64")
    ws = Workspace(args)
    source = ws.bootstrap(args)
    from hepta.hia_agent_assembly import assemble_program

    report = {"schema": "hia.a64.x86.replay.v1", "edge18_source": inventory(source),
              "commands_sha256": TOOLS, "fixed_point": True, "controls": controls(ws.run, assemble_program),
              "products": [replay(ws, key, witness, assemble_program) for key, witness in SOURCES.items()]}
    save(ws, "replay.json", report)
    if args.regression:
        from regression import verify as verify_regression
        save(ws, "regression.json", verify_regression(ws, elf_text))
    if args.cross:
        from cross import verify
        save(ws, "cross.json", verify(ws, source, SOURCES, elf_text, framed))


if __name__ == "__main__":
    main()

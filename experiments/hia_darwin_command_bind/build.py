# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Rebuild from HIA through the signed, locally bootstrapped compiler. No object linker."""
from pathlib import Path
import json
import platform
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from alias import digest, need, tool, pinned, invoke, PINS, TARGETS
from collect import NEXT
from model import layout, model, TEXT

UNSIGNED = "9c7dba91d18542e5e7cbc3ea5fb4f055ce86dba4ff72d3f936c33d57fed0c24a"
COMMAND = b"arm64-apple-macos13.cli\n"
PIN = {
    "coff": "ac43f5ed9ff7302d9e53e8d18d5db4fe4e778c14badd02fdcd1a1356f0c0225c",
    "frontend": "c7ec21721e1c24c3c23a6402ef164a0c5282a80d50fafc023894db34f4a007fe",
    "bind": "5dc8b1e96f0441a37f7372ea2928b901ea63ba693bbc08d6842de6852d4cbb93",
    "check": "e80e6b5fcd467c70eb6d17cec8fc2427e5264ba225f274a316f6243eeadf5d10",
}


def sign(out, label, raw, key):
    need(digest(raw) == key, "reviewed unsigned "+label)
    path = out/label
    with path.open("xb") as fd:
        fd.write(raw)
    path.chmod(0o700)
    subprocess.run(["/usr/bin/codesign", "--sign", "-", "--identifier", "foundation.hepta."+label, path],
                   check=True, timeout=30)
    return tool(out, label)


def build(older, src, origin, out):
    need(platform.system() == "Darwin" and platform.machine() == "arm64", "Apple Silicon")
    sys.path.insert(0, str(older))
    import bootstrap
    import mach
    import replay
    pinned(origin, replay.IMAGE)
    subprocess.run(["/usr/bin/codesign", "--verify", "--strict", origin], check=True, timeout=30)
    seed = bootstrap.load(src/"base")
    stream = pinned(src/"stream", NEXT)
    pieces = re.split(rb"(?<=\n)(?=hia-asm\.v1 )", stream)
    first = invoke(origin, stream)
    need(digest(first) == UNSIGNED, "transition")
    expected, parts = bootstrap.assemble(seed, stream)
    need(first == expected == mach.image(json.loads((older/"entry.json").read_bytes()), parts), "all bytes")
    out.mkdir(mode=0o700)
    compiler = sign(out, "hia-commands", first, UNSIGNED)
    need(invoke(compiler, stream) == first, "rebuilt command compiler")
    need(digest(invoke(compiler, pinned(src/"base/stream", bootstrap.STREAM))) == bootstrap.IMAGE, "reverse")
    need(invoke(compiler, b"targets\n") == b"".join(t+b"\n" for t in TARGETS), "target names")
    tool_layout = layout(older)
    kit = {}
    raw_sources = {"frontend": pieces[6], "bind": (src/"bind.inc").read_bytes(),
                   "check": (src/"check.inc").read_bytes(), "coff": (src/"coff.inc").read_bytes()}
    for name, raw in raw_sources.items():
        cmd = invoke(compiler, COMMAND+raw)
        code = bootstrap.safe_host_code(seed.encode(seed.parse(raw)))
        need(cmd == model(tool_layout, code), "model "+name)
        exe = sign(out, "hia-"+name, cmd, PIN[name])
        signed = exe.read_bytes()
        need(cmd[TEXT:] == signed[TEXT:len(cmd)], "intact payload")
        imports = subprocess.check_output(["/usr/bin/nm", "-u", exe]).decode().split()
        need(sorted(imports) == ["_read", "_write"], "imports")
        kit[name] = dict(source=digest(raw), text=digest(code), length=len(code),
                         unsigned=digest(cmd), signed=digest(signed), bytes=len(signed))
    return dict(tools=kit, compiler=UNSIGNED, signed=PINS["hia-commands"], recovered=bootstrap.IMAGE,
                stream=NEXT, driver=digest(pieces[9]), driver_code=digest(parts[9]),
                bootstrapped_from=replay.IMAGE)


if __name__ == "__main__":
    a, b, c, d = map(Path, sys.argv[1:])
    result = build(a.resolve(strict=True), b.resolve(strict=True), c.resolve(strict=True), d.absolute())
    print(json.dumps(result, indent=2, sort_keys=True))

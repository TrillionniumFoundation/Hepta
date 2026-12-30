# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Verify the static HIA command on fixed programs. Never load its products."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import runpy
import struct
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
HIA = "157b4221e22b411d0df81b7f4ab3eddfadf8fad10c9379257bdabfd001b5493e"
CROSS = "0509d9849004970579408c8db52c07ac2cabf01924055b1827ee94ee96213d60"
TRIPLES = ["x86_64-unknown-linux-gnu", "aarch64-unknown-linux-gnu", "aarch64-linux-android",
           "arm64-apple-macos13", "arm64-apple-ios16.0", "x86_64-pc-windows-msvc"]
PFX = [b"x86_64g\n", b"linux64\n", b"android\n", b"macos13\n", b"ios16.0\n", b""]
BACKENDS = {"flow": ["flow"]*5 + ["win"], "buffer": ["buffer"]*5 + ["wbuf"],
            "mutable": ["mutable"]*5 + ["wmut"], "rollback": ["rollback"]*5 + ["wback"],
            "reg": ["xreg", "areg", None, None, None, "wreg"], "check": ["xcheck", "acheck"]}


def need(condition, detail):
    if not condition:
        raise ValueError(detail)


def digest(data):
    return sha256(data).hexdigest()


def request(mode, idx, data):
    return (mode + " " + TRIPLES[idx] + "\n").encode() + data


def object_format(raw, idx, leaf=False):
    if idx < 3:
        need(raw[:7] == b"\x7fELF\x02\x01\x01" and
             struct.unpack_from("<HH", raw, 16) == (1, (62, 183, 183)[idx]), "ELF")
        # Include the short-symbol regression. Read the text section name via shstrtab.
        table, = struct.unpack_from("<Q", raw, 40)
        width, count, names = struct.unpack_from("<HHH", raw, 58)
        need(width == 64 and 0 < names < count, "sections")
        offset, = struct.unpack_from("<Q", raw, table + names*width + 24)
        text, = struct.unpack_from("<I", raw, table + width)
        need(raw[offset+text:offset+text+6] == b".text\0", "text name")
        return "elf"
    if idx == 5:
        machine, sections = struct.unpack_from("<HH", raw)
        required = [b".text"] if leaf else [b".text", b".xdata", b".pdata"]
        need((machine, sections) == (0x8664, len(required)), "COFF")
        need([raw[20+k*40:28+k*40].rstrip(b"\0") for k in range(sections)] == required,
             "COFF sections")
        return "coff"
    need(struct.unpack_from("<4I", raw) == (0xfeedfacf, 0x100000c, 0, 1), "Mach-O")
    n, = struct.unpack_from("<I", raw, 16)
    at, builds = 32, []
    for _ in range(n):
        cmd, size = struct.unpack_from("<II", raw, at)
        if cmd == 0x32:
            builds.append(struct.unpack_from("<II", raw, at+8))
        at += size
    need(builds == [(1, 13 << 16) if idx == 3 else (2, 16 << 16)], "platform")
    return "mach-o"


def verify(root, seed, work, scratch):
    exp = root / "experiments"
    sys.path[:0] = [str(root), str(exp / "hia_x64_allocator"), str(HERE)]
    from route import MODULES
    from check_link import verify as read_link, parts
    from hepta.hia_agent_assembly import assemble_program, render_assembly
    src, binary = work / "src", work / "bin"
    cross = binary / "hia-cross"
    need(digest(seed.read_bytes()) == HIA and digest(cross.read_bytes()) == CROSS, "command")
    for line in (HERE / "source.sha256").read_text().splitlines():
        pin, name = line.split()
        need(digest((src / name).read_bytes()) == pin, name)
    for module in ("route", "pack"):
        text = subprocess.check_output([sys.executable, "-IBS", HERE / (module+".py"), root],
                                       timeout=60, cwd=scratch)
        need(text == (HERE / (module+".hepta")).read_bytes() ==
             (src / (module+".hepta")).read_bytes(), module)
    obj = binary / "objects"
    objects = [(obj / (m+".o")).read_bytes() for m in ["entry"]+MODULES]
    need(read_link(objects, cross.read_bytes()) == len(MODULES) == 16, "call count")
    need([v for k, v in parts(objects[0])[2]] == ["hia_"+m for m in MODULES], "call targets")
    counts, cases, tools = Counter(), sha256(), {}

    def invoke(command, data, refusal=False):
        result = subprocess.run([command], capture_output=True, input=data, timeout=40,
                                env={"PATH": "", "LC_ALL": "C"}, cwd=scratch)
        need(result.returncode == (2 if refusal else 0) and not result.stderr and
             bool(result.stdout) != refusal, (command.name, data[:90], result.returncode))
        if command == cross:
            counts["refused" if refusal else "accepted"] += 1
            cases.update(sha256(data).digest()+bytes([result.returncode])+sha256(result.stdout).digest())
        return result.stdout

    for name, raw in zip(MODULES, objects[1:]):
        data = (src / (name+".hepta")).read_bytes()
        need(parts(raw)[0] == (obj / (name+".raw")).read_bytes() == invoke(seed, data), name)
        if name != "route":
            standalone = data.replace(b" pipeline_native\n", b" selfhost_exec\n", 1)
            program = scratch / name
            program.write_bytes(invoke(seed, standalone))
            program.chmod(0o500)
            tools[name] = program

    catalog = json.loads(invoke(cross, b"targets"))
    need(catalog["profiles"] == {k: [t for t, tool in zip(TRIPLES, v) if tool]
                                 for k, v in BACKENDS.items()}, "target list")
    need(json.loads(invoke(cross, b"targets\n")) == catalog, "target LF")
    guide = json.loads(invoke(cross, b"help"))
    demo = guide["example"].encode()
    need(len(guide["opcodes"]) == 54, "opcode count")
    for query in ["demo", "find buffer.", "near int.add.warp", "help\n"] + [
            "spec "+op for op in guide["opcodes"]]:
        need(invoke(cross, query.encode()) == invoke(tools["guide"], query.encode()), query)
    need(invoke(cross, b"demo") == demo, "demo")

    corpus = {
        "flow": list(runpy.run_path(str(exp / "hia_portable_flow/cases.py"))["corpus"]()) + [demo],
        "buffer": list(runpy.run_path(str(exp / "hia_portable_buffer/fixtures.py"))["corpus"](root)),
        "mutable": list(runpy.run_path(str(exp / "hia_portable_mutable/fixtures.py"))["corpus"]())
    }
    for mode, samples in corpus.items():
        raw = samples[0]
        old = assemble_program(raw).as_dict()["functions"][0]["name"].encode()
        samples.append(raw.replace(old, b"F"))
    corpus["rollback"] = corpus["mutable"]
    for mode, samples in corpus.items():
        for data in samples:
            checked = assemble_program(data)
            v1 = render_assembly(checked.as_dict()).encode()
            need(v1.startswith(b"hia-asm.v1 ") and data.startswith(b"hia-asm.v2 "), "syntax")
            core = invoke(tools["frontend"], data)
            need(core == invoke(tools["frontend"], v1) and
                 json.loads(core) == checked.as_dict(), "frontend")
            counts[mode+"_cases"] += 1
            for i, name in enumerate(BACKENDS[mode]):
                expected = invoke(tools[name], PFX[i]+core)
                fmt = object_format(expected, i)
                for source in (data, v1):
                    got = invoke(cross, request(mode, i, source))
                    need(got == expected, (mode, name, i, data[:90]))
                    counts[fmt] += 1
                    counts[mode+"_emissions"] += 1
    plan = (exp / "hia_register_x64/saturate.reg").read_bytes()
    header = b"HIAREG01 2 flow_saturate\n"
    need(plan.startswith(header), "interface")
    for i, name in enumerate(BACKENDS["reg"]):
        if not name:
            invoke(cross, request("reg", i, plan), True)
            continue
        got = invoke(cross, request("reg", i, plan))
        need(got == invoke(tools[name], plan), "plan")
        counts[object_format(got, i, leaf=True)] += 1
        counts["reg_emissions"] += 1
        if i <= 1:
            receipt = invoke(cross, request("check", i, header+got))
            need(receipt == invoke(tools[BACKENDS["check"][i]], header+got) and
                 receipt[:8] == b"HIAOKR01" and receipt[64:] == got, "receipt")
            counts["receipts"] += 1
            invoke(cross, request("check", 1-i, header+got), True)
            invoke(cross, request("check", i, b"HIAREG01 1 other\n"+got), True)
    for data in (b"", b"targets ", b"help!", b"spec nonexistent", b"find ", b"unknown",
                 b"flow\n"+demo, b"flow unknown\n"+demo, b"flow "+TRIPLES[0].encode()+b"\n",
                 request("flow", 0, b"incomplete"), request("flow", 0, corpus["buffer"][0]),
                 request("buffer", 0, demo), request("rollback", 1, demo),
                 request("mutable", 5, corpus["buffer"][0]),
                 request("rollback", 5, corpus["buffer"][0]), request("check", 5, header+got)):
        invoke(cross, data, True)
    return dict(sha256=CROSS, executable_bytes=cross.stat().st_size, objects=len(objects),
                calls_read_back=len(MODULES), request_ledger=cases.hexdigest(),
                counts=counts, executes_products=False, device_run=False)


if __name__ == "__main__":
    root, seed, work = (Path(p).resolve(strict=True) for p in sys.argv[1:])
    with tempfile.TemporaryDirectory() as tmp:
        report = verify(root, seed, work, Path(tmp))
    print(json.dumps(report, indent=2, sort_keys=True))

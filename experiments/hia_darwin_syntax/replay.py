# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Replay the closed Linux reference through actual local MCP pipes on Apple Silicon."""
from base64 import b64decode
from collections import Counter
from hashlib import sha256
import json
import lzma
from pathlib import Path
import platform
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from agent import MAC, X64, TARGETS, PINS, compact, digest, parse, need, pin

TRACE = "270c841f122358da3cf495eda93e547358658b0ed82a22ee8360c0a3650ef4c8"
TRANSPORT = "86c100d949c1740f040e2aa3759b2709a0e5fb153a6c9860931fc67720e06dc4"


def invoke(args, data=b""):
    return subprocess.run(args, input=data, check=True, timeout=30, capture_output=True).stdout


def images(kit, portable, source, checker):
    for filename, expected in (
            ("verify.py", "6a33ec385d447cfa0746b744bae6fc28274e727dce400397c95c7fd9a77459d7"),
            ("driver.py", "7f77e2c10e20321378b45581146f539e9237cd07e8b718837b7fc4a30412b449"),
            ("android_elf.py", "9ee19f9b93dc907d8ed68495973848dea47d4ed1f3c3808a8efb62d6f4aee3b7")):
        pin(portable, filename, expected)
    sys.path.insert(0, str(portable))
    from verify import inspect
    hia = pin(source, "hia", "747f003eb2bc72fbb2f55ddb171af2da618444334e0ef1492e5fe7ef6c757345")
    entries = {}
    for name, path, stamp in (
        ("frontend", source/"targets/frontend.hepta",
         "9597f36505d8bf54fd6d6ee72445d00068ccfa85a297da30b74fa5e632ef1867"),
        ("wcheck", checker,
         "2a301ba35abacf3e4c1405357e55a882c53197ef16cbf6e2af6d1b8b82f37ae3")
    ):
        raw = path.read_bytes()
        need(digest(raw) == stamp, name)
        image = pin(kit, name, PINS[name]).read_bytes()
        obj = (kit/(name+".o")).read_bytes()
        syms, meta = inspect(image, "macosx", 2)
        body = inspect(obj, "macosx", 1)[0]["_hia_entry"]
        elf = invoke([hia], raw)
        need(syms["_hia_entry"] == body == elf[8192:8192+len(body)] and
             meta["has_signature_command"] and meta["min_os_major"] == 13, "body or platform")
        entries[name] = dict(source=stamp, image=meta, object=digest(obj), object_bytes=len(obj),
                             raw_elf=digest(elf), text=digest(body), text_bytes=len(body))
    return entries


def check_object(entry):
    raw = b64decode(entry["base64"], validate=True)
    at = entry["text_offset"]
    size = entry["text_bytes"]
    need(0 <= at < at+size <= len(raw) == entry["bytes"] and digest(raw) == entry["sha256"]
         and digest(raw[at:at+size]) == entry["text_sha256"], "readback")


def exercise(kit, transport, blob):
    pin(transport, "hia_agent_native_transport.py", TRANSPORT)
    sys.path.insert(0, str(transport))
    from hia_agent_native_transport import MCPStdio
    dec = lzma.LZMADecompressor(memlimit=64 << 20)
    raw = dec.decompress(blob.read_bytes(), max_length=2 << 20)
    need(dec.eof and not dec.unused_data and digest(raw) == TRACE, "reference trace")
    reference = parse(raw)
    from agent import Syntax
    from wire import replay
    dec2 = lzma.LZMADecompressor(memlimit=64 << 20)
    raw2 = dec2.decompress(blob.with_suffix(".wire.xz").read_bytes(), max_length=65536)
    stamp = "ead45175f772541e1b018b46c6a2221122d62579069ccbe4f9c4df651b758df1"
    need(dec2.eof and not dec2.unused_data and digest(raw2) == stamp, "raw response reference")
    plan_set = parse(raw2)
    direct = replay(Syntax(kit), reference["trace"], plan_set["plans"], MAC)
    need(direct == plan_set["expected"], "native outputs")
    command = [sys.executable, "-IBS", str(HERE/"agent.py"), str(kit)]
    records = sha256()
    counts = Counter()
    targets = Counter()
    modes = Counter()
    with MCPStdio(command+["--stdio"], cwd=kit, timeout=20) as wire:
        version = wire.initialized["protocolVersion"]
        need(version == "2025-03-26", "MCP")
        names = [row["name"] for row in wire.rpc("tools/list", {})["tools"]]
        need(names == ["hia_lookup", "hia_core", "hia_emit", "hia_pair"], "tools")
        for i, (method, args, expected) in enumerate(reference["trace"]):
            request = dict(name=method, arguments=args)
            result = wire.rpc("tools/call", request)
            need(result["isError"] == (expected is None), (i, method, args.get("target")))
            if expected is None:
                counts["rejected"] += 1
                continue
            value = parse(result["content"][0]["text"].encode())
            if args.get("query") == "targets":
                need(value["result"]["host"] == MAC and expected["result"]["host"] == X64, "host")
                expected["result"]["host"] = MAC
                counts["host_field"] += 1
            need(compact(value) == compact(expected), ("difference", i, method, args.get("target")))
            records.update(compact([request, value])+b"\n")
            counts[method] += 1
            if method == "hia_emit":
                check_object(value["artifact"])
                modes[args["profile"]] += 1
            elif method == "hia_pair":
                for key in ("baseline", "candidate"):
                    check_object(value[key])
                need(value["proof"] == value["selection"] == "none" and
                     not value["execution"], "no semantic approval")
                targets[args["target"]] += 1
            if i in (1, 2, 59, 60, 63, 300, 396):
                need(invoke(command, compact(request)) == compact(expected)+b"\n", "one-shot")
                counts["direct"] += 1
        need(not wire.stderr(), "stderr")
    need(wire.process.returncode == 0 and set(targets) == set(TARGETS), "completed")
    return dict(raw=direct, profiles=modes, paired=targets, counts=counts, requests=len(reference["trace"]),
                transcript=records.hexdigest(), transport=TRANSPORT, protocol=version,
                fixtures=reference["corpus"], linux=reference["linux"], reference=TRACE)


def main(kit, transport, portable, source, checker, blob):
    need(platform.system() == "Darwin" and platform.machine() == "arm64", "native Mac")
    report = dict(platform=platform.mac_ver()[0], arch=platform.machine(), python=platform.python_version(),
                  agent=digest((HERE/"agent.py").read_bytes()), tools=PINS,
                  images=images(kit, portable, source, checker),
                  mcp=exercise(kit, transport, blob))
    print(json.dumps(report, sort_keys=True, indent=2))


if __name__ == "__main__":
    main(*(Path(s).resolve() for s in sys.argv[1:]))

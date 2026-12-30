# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Direct pipe comparison with earlier, unmodified Linux agent tool records."""
from base64 import b64decode
from hashlib import sha256
import json
import lzma
from pathlib import Path
from struct import pack
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from alias import digest, invoke, need, tool


def data(file, wanted, capacity):
    dec = lzma.LZMADecompressor(memlimit=64 << 20)
    raw = dec.decompress(file.read_bytes(), max_length=capacity)
    need(dec.eof and not dec.unused_data and digest(raw) == wanted, "trace")
    return json.loads(raw)


def compare(kit, trace):
    record = data(trace, "270c841f122358da3cf495eda93e547358658b0ed82a22ee8360c0a3650ef4c8", 2 << 20)
    wire = data(trace.with_suffix(".wire.xz"),
                "ead45175f772541e1b018b46c6a2221122d62579069ccbe4f9c4df651b758df1", 65536)
    frontend = tool(kit,"hia-frontend")
    emit = tool(kit,"hia-coff")
    checker = tool(kit,"hia-check")
    traces = {"frontend":sha256(), "wcheck":sha256()}
    counts = dict.fromkeys(traces,0)

    def capture(name, exe, blob):
        result = invoke(exe,blob)
        traces[name].update(pack("<QQ",len(blob),len(result))+blob+result)
        counts[name] += 1
        return result

    def coff(plan, reference=None):
        obj = invoke(emit,plan)
        if reference:
            need(obj == b64decode(reference["candidate"]["base64"],validate=True), "COFF")
        head = plan.splitlines(keepends=True)[0]
        receipt = capture("wcheck",checker,head+obj)
        need(receipt[:8] == b"HIAOKR01" and receipt[64:] == obj, "receipt")
        if reference:
            need(digest(receipt) == reference["receipt_sha256"], "reference receipt")

    for method,args,expected in record["trace"]:
        if expected is None or method not in ("hia_core","hia_pair"):
            continue
        src = args["source"].encode()
        core = capture("frontend",frontend,src)
        if method == "hia_core":
            need(digest(core) == expected["raw_sha256"] and json.loads(core) == expected["core"], "Core")
        else:
            need(digest(core) == expected["core_sha256"], "input Core")
            if args["target"] == "x86_64-pc-windows-msvc":
                coff(args["plan"].encode(),expected)
    for plan in wire["plans"]:
        coff(plan.encode())
    for key in counts:
        need(counts[key] == wire["expected"]["calls"][key] and
             traces[key].hexdigest() == wire["expected"]["hashes"][key], "raw pipes")
    invoke(frontend,b"hia-asm.v2\n",75)
    invoke(checker,b"HIAREG01 1 empty\n",75)
    invoke(emit,b"HIAREG01 0 z\nret\n",75)
    invoke(frontend,b"x"*1048577,74)
    return dict(calls=counts, hashes={k:v.hexdigest() for k,v in traces.items()},
                compiler_requests=counts["wcheck"], invalid_requests=4, candidate_executions=0)


if __name__ == "__main__":
    print(json.dumps(compare(*(Path(p).resolve(strict=True) for p in sys.argv[1:])),
                     indent=2, sort_keys=True))

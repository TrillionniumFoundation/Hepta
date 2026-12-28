# Copyright 2026 TrillionniumFoundation. SPDX-License-Identifier: Apache-2.0
"""Reconstruct the phone workloads, observations and paired comparisons from artifacts."""
from pathlib import Path
import argparse
import json
import gzip
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
LEX = HERE.parent/"hia_lex_arm"
sys.path[:0] = [str(HERE),str(LEX)]
from prepare import adapt, corpus, digest, require
from inspect_link import classifier, decode, inspect, resolve
sys.path.insert(0, str(LEX))
from replay import ratios

IMAGE = "23127df7a405b5b3090a516a1cdfed597999e9c15849208c1075db0794cfe07e"


def load(p):
    return json.loads(p.read_bytes())


def images(first, second):
    result = {}
    prior = load(LEX/"results/lex-411-1/build.json")
    current = load(HERE/"round-1/build.json")
    a = inspect(first, prior)
    b = inspect(second, current)
    require(current["sha256"] == IMAGE, "image")
    reference = load(LEX/"results/verified.json")["hia"]["classes_sha256"]
    for name in sorted(a[2]):
        left, right = a[2][name][1], b[2][name][1]
        offsets = [i for i in range(0,len(left),4) if left[i:i+4] != right[i:i+4]]
        require(len(left) == len(right) and offsets == {"cpp_lex":[300], "cpp_table":[68]}.get(name, []),
                "unexpected change")
        result[name] = dict(bytes=len(left), changed_byte_offsets=offsets)
        if not offsets:
            continue
        tables = []
        for raw, loads, symbols in (a,b):
            pc, code = symbols[name]
            row = list(decode(code))[offsets[0]//4]
            require(row.startswith("adr "), "address instruction")
            address = pc + offsets[0] + int(row.split("#")[1])
            table = resolve(raw, loads, address, 256 if name == "cpp_lex" else 128)
            if name == "cpp_lex":
                require(digest(table) == reference, "classes")
                target, = [pc+4*i+int(r.split("#")[1]) for i,r in enumerate(decode(code)) if r.startswith("bl ")]
                require(target == symbols["cpp_table"][0], "counter call target")
            else:
                require(digest(table) == classifier(raw, loads, pc, code, name)["table_sha256"], "table")
            tables.append(table)
        require(tables[0] == tables[1], "changed lookup")
        result[name]["table_sha256"] = digest(tables[0])
    return result


def measure(root, reverse, info, kit, tmp):
    order = list(range(6))
    if reverse:
        order.reverse()
    inputs, build, summary = (load(root/(k+".json")) for k in ("inputs","build","summary"))
    require(inputs == {k:info[k] for k in ("revision","files","bytes","tokens","stream_sha256")} |
            dict(file_bytes=inputs["file_bytes"],file_sha256=inputs["file_sha256"]), "source")
    require(build == load(HERE/"round-1/build.json") and build["sha256"] == IMAGE and
            build["bundle_sha256"] == digest(kit["objects.json"]), "build")
    require(build["sources"] == {k:digest(kit[k]) for k in load(LEX/"results/lex-411-1/build.json")["sources"]},
            "changed input code")
    require(summary["elf"] == {k:build[k] for k in ("sha256","bytes","minimum_load_alignment","linked")},
            "image layout")
    pinned = load(LEX/"results/lex-411-1/build.json")["linked"]
    for name in ("hia_lex","hia_table","rust_lex","rust_table"):
        require(build["linked"][name]["sha256"] == pinned[name]["sha256"], "changed code")
    paths = [root/f"run-{i}.json" for i in order]
    rows = [load(p) for p in paths]
    require([r["rotation"] for r in rows] == order, "process order")
    code = """import sys,json
from copy import deepcopy
sys.path.insert(0,sys.argv[1])
from analyze import summarize,check
from build import fixtures
fixtures()
runs=json.load(sys.stdin)
for field in ("input_checksum","rows_crc32","tokens","chunks","abi_calls","extra_input_bytes","guards"):
    changed=deepcopy(runs)
    changed[1][field]=None
    try:
        summarize(changed)
    except ValueError:
        continue
    raise ValueError(field)
print(json.dumps([summarize(runs),[check(r) for r in runs]]))
"""
    summary2, blocks = json.loads(subprocess.check_output(
        [sys.executable,"-IB","-c",code,str(tmp)],input=json.dumps(rows).encode()))
    require(summary == dict(summary2, elf=summary["elf"], stdout_sha256=[digest(p.read_bytes()) for p in paths]),
            "summary mismatch")
    return {name:ratios(blocks,"hia_lex",name+"_lex",0) for name in ("cpp","rust")}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kit", type=Path)
    parser.add_argument("--images", nargs=2, type=Path)
    args = parser.parse_args()
    raw, info = corpus()
    kit = adapt(args.kit, info)
    require(dict(info, files_sha256={k:digest(v) for k,v in kit.items()}) == load(HERE/"inventory.json"),
            "changed inventory")
    with tempfile.TemporaryDirectory() as name:
        tmp = Path(name)
        for key, data in kit.items():
            (tmp/key).write_bytes(data)
        output = {}
        for i in (1,2):
            root = HERE/f"round-{i}"
            meta = load(root/"inputs.json")
            packed = gzip.compress(raw, compresslevel=6, mtime=0)
            require(len(packed) == meta["file_bytes"] and digest(packed) == meta["file_sha256"],
                    "gzip identity (use the recorded Python and zlib versions)")
            output[str(i)] = measure(root,i==2,info,kit,tmp)
    if args.images:
        output["link"] = images(*args.images)
    print(json.dumps(output, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()

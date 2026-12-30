# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Check five native object results and three explicit alias forms against fixed records."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import platform
from struct import pack, unpack_from
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from alias import digest, need, tool, original, named, invoke, TARGETS, index


def run(kit, previous, binder, bundle, bulk, regions):
    sys.path[:0] = [str(previous), str(binder)]
    import binding
    import replay
    need(platform.system() == "Darwin" and platform.machine() == "arm64", "Apple Silicon")
    exe = tool(kit, "hia-commands")
    bind = tool(kit, "hia-bind")
    ref = replay.checked(bundle/"expected.bin", replay.REFERENCE)
    programs = []
    runtime = replay.corpus(bundle/"runtime.xz", replay.RUNTIME)
    for i, pos in enumerate(unpack_from("<796H", ref)):
        if i in (237, 241):
            for t in TARGETS:
                invoke(exe, t+b"\n"+runtime[pos], 75)
        else:
            programs.append(runtime[pos])
    all_items = replay.corpus(bulk, replay.BULK)
    rows = replay.checked(regions, "bccb4b96002c5418bd3cb95cc5cb07977761613a3c58830b80f4661b5987db12")
    records = list(map(json.loads, rows.splitlines()))
    need(len(records) == len(all_items) == 604, "Hepta bulk")
    programs.extend(src for src, row in zip(all_items, records) if row["group"] == "tree")
    need(len(programs) == 1364, "records")

    def compare(pair):
        i, src = pair
        key = digest(src)
        need(key == index(ref,i)[0], "source")
        objects = []
        for k, target in enumerate(TARGETS):
            obj = original(exe, src, target)
            p = 1592+i*212+32+36*k
            need(bytes.fromhex(digest(obj))+pack("<I",len(obj)) == ref[p:p+36], ("object",i,k))
            objects.append(obj)
        kind = binding.profile(src)
        if not kind:
            return []
        alias = b"hia_test_entry"
        packet, want, demand = binding.proposal(src, objects[0], alias, "f0", binding.STACK)
        linux = invoke(bind, packet)
        need(linux == want, "whole ELF")
        out = [linux]+[named(exe,src,TARGETS[k],alias,objects[k]) for k in (2,3)]
        return [key,digest(objects[0]),kind,demand]+list(map(digest,out))

    with ThreadPoolExecutor(3) as pool:
        results = list(pool.map(compare, enumerate(programs)))
    summary = {}
    for role, rows, count in (("runtime", results[:794], 767), ("hepta",results[794:],451)):
        named_rows = [r for r in rows if r]
        need(len(named_rows) == count, (role, "eligible"))
        summary[role] = dict(inputs=len(rows), eligible=count, arena=sum(r[2]=="owned" for r in named_rows),
                             max_linux_stack=max(r[3] for r in named_rows),
                             distinct=[len({r[i] for r in named_rows}) for i in (4,5,6)],
                             binding_records=digest(json.dumps(named_rows,separators=(",",":")).encode()))
    return dict(groups=summary, originals=6820, explicit=3654, fragments_rejected=10,
                application_executions=0, source_and_object_records=digest(ref[1592:]))


if __name__ == "__main__":
    print(json.dumps(run(*(Path(p).resolve(strict=True) for p in sys.argv[1:])), indent=2, sort_keys=True))

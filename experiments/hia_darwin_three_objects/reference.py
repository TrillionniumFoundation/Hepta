# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Regenerate the writer and bind both Darwin ledgers to the Linux single-command run."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from inspect_three import digest, need, read


def main(root, expanded, region, layout, core, single):
    sys.path[:0] = [str(root), str(expanded), str(layout)]
    from hepta.hia_agent_assembly import assemble_program
    import layout4

    writer = read(HERE/"writer.hepta.inc", "1a76bd256724e5dbaf1ef968ec1255282ae7a295598161b7204acd48e4d471b0")
    need(writer == subprocess.check_output([sys.executable, "-IB", HERE/"generate.py", root, core],
                                           timeout=90), "writer regeneration")
    need(assemble_program(writer).sha256 == "37e01e320bcc71fdf7ed9973a071420a0deabb88854b3133e561783f0a08e203",
         "writer Core")
    _, model, _ = layout4.setup(root, region)
    elf, body = model(writer)
    need(digest(elf) == "bd6e4d1fed41e9bf1cbd899eae356451cab29dcc20cda7831b9e2cb2cb763174" and
         digest(body) == "d1a09f7e167206cc1f2baba557634567327a61a5b889a544550bd480e11b6151", "writer text")
    need(elf == subprocess.check_output(["qemu-aarch64", region/"g3"], input=writer, timeout=90),
         "writer Linux image")
    logs = json.loads(read(single/"results.json",
                           "eb82c01329aa63f038e86069c57a12992d14a3052b9625f3110888428a744725"))
    records = read(region/"result.jsonl", "bccb4b96002c5418bd3cb95cc5cb07977761613a3c58830b80f4661b5987db12")
    rows = [json.loads(s) for s in records.splitlines()]
    cases = {r["path"]: r for r in rows if r["group"] == "tree"}
    need(len(cases) == len(logs["cases"]) == 570 and set(cases) == set(logs["cases"]), "Linux selection")
    out = {}
    for label, state, n in [("three", 0, 457), ("typed", 75, 113), ("all", None, 570)]:
        ledger = sha256()
        functions = 0
        count = 0
        for path, item in sorted(cases.items()):
            if state is None or item["new"] == state:
                record = logs["cases"][path]
                ledger.update(path.encode()+b"\0"+bytes.fromhex(item["source"])+bytes.fromhex(record["object"]))
                functions += record["functions"]
                count += 1
        need(count == n, label)
        out[label] = dict(count=count, functions=functions, linux_reference=ledger.hexdigest())
    print(json.dumps(out, sort_keys=True, indent=2))


if __name__ == "__main__":
    main(*(Path(arg).resolve(strict=True) for arg in sys.argv[1:]))

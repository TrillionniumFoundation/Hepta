"""Host-only, reversible renaming for the private numbered ARM64 encoder profile."""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve(strict=True)
    sys.path.insert(0, str(root / "experiments/hia_a64_assembler"))
from qualify_arm import ASM, asm, checked, need, oracle, pin, record
from arm_source import compose

CANDIDATE = "95150d2e0c89955adbaae24d353cf7b4ba59f8d48af6ebc669573776aa58d75d"
BASE = "6924bb5be8e352b5cede8c52d0a92d78fd51337ef0f09796450619cb25406b29"


def table(names, prefix):
    result = {s: prefix + str(i) for i, s in enumerate(names)}
    need(len(result) == len(names), "ambiguous binding")
    return result


def plan(data):
    need(set(data) == {"module", "schema", "functions"} and
         data["schema"] in ("hepta.hia.program.v8", "hepta.hia.program.v9"), "schema or exports")
    fs = data["functions"]
    need([v["type"] for v in fs[0]["params"]] == ["readbuf", "mutbuf", "mutbuf"] and
         fs[0]["returns"] == ["u32"], "entry ABI")
    maps = [table([f["name"] for f in fs], "f")]
    for f in fs:
        blocks = f["blocks"]
        need("return_loans" not in f and blocks[0]["id"] == f["entry"] and blocks[0]["params"] == f["params"],
             "loan or entry order")
        labels = table([b["id"] for b in blocks], "b")
        values = []
        for b in blocks:
            values.extend(v["name"] for v in b["params"])
            for ins in b["ops"]:
                need(ins["op"] in compose.TAGS[6:], "operation " + ins["op"])
                values.extend(v["name"] for v in ins["out"])
        maps.extend((labels, table(values, "v")))
    return maps


def rename(document, maps):
    doc = deepcopy(document)
    for i, f in enumerate(doc["functions"]):
        labels, ids = maps[1 + 2*i:3 + 2*i]
        f["name"] = maps[0][f["name"]]
        f["entry"] = labels[f["entry"]]

        def params(values):
            for v in values:
                v["name"] = ids[v["name"]]

        def edge(branch):
            branch["target"] = labels[branch["target"]]
            branch["args"] = [ids[x] for x in branch["args"]]

        params(f["params"])
        for block in f["blocks"]:
            block["id"] = labels[block["id"]]
            params(block["params"])
            for ins in block["ops"]:
                ins["args"] = [ids[x] for x in ins["args"]]
                params(ins["out"])
                if ins["op"] == "call":
                    ins["attrs"]["function"] = maps[0][ins["attrs"]["function"]]
            term = block["term"]
            if term["op"] == "ret":
                term["values"] = [ids[x] for x in term["values"]]
            elif term["op"] == "jump":
                edge(term)
            else:
                need(term["op"] == "branch", "terminator")
                term["cond"] = ids[term["cond"]]
                edge(term["then"])
                edge(term["else"])
    return doc


def number(raw):
    original = asm.assemble_program(raw)
    doc = original.as_dict()
    maps = plan(doc)
    normalized = rename(doc, maps)
    result = asm.render_assembly(normalized).encode()
    view = asm.assemble_program(result)
    inverse = [{v: k for k, v in row.items()} for row in maps]
    restored = asm.verify_program(rename(view.as_dict(), inverse))
    need(restored.canonical_bytes == original.canonical_bytes, "inverse changed Core")
    return result, {"original_core": original.sha256, "numbered_core": view.sha256,
                    "changed_bindings": sum(k != v for row in maps for k, v in row.items()),
                    "inverse_core_identical": True, "explicit_selfhost_exec": doc["module"] == "selfhost_exec"}


def trial(root, tool, qemu):
    before = tool.read_bytes()
    digest = pin(before)
    need(digest in (ASM, CANDIDATE), "known assembler")
    emulator = pin(qemu.read_bytes())
    baseline = json.loads(checked(root / "experiments/hia_a64_assembler/corpus.json", BASE))
    inputs = [item for item in baseline["rows"] if item["status"] == "outside_profile"]
    need(len(inputs) == 86, "expected exclusions")
    rows = []
    with TemporaryDirectory(prefix="hia-numbered-view-") as cwd:
        for item in inputs:
            raw = checked(root / item["path"], item["source"]["sha256"])
            row = dict(path=item["path"], source=record(raw), original_reason=item["reason"])
            rows.append(row)
            try:
                view, result = number(raw)
                row.update(result, view=record(view))
                expected = oracle(view)
            except ValueError as error:
                if str(error) == "inverse changed Core":
                    raise
                row.update(status="unsupported", reason=str(error)[:96])
                continue
            need(view != raw and row["changed_bindings"] > 0, "unchanged view")
            p = subprocess.run([qemu, tool], cwd=cwd, input=view, capture_output=True, env={"PATH": ""}, timeout=60)
            need(not p.stderr and p.returncode in (0, 2) and bool(p.stdout) == (p.returncode == 0), "process")
            if p.returncode:
                row.update(status="numbered_refused")
            else:
                need(p.stdout == expected, "different machine output")
                row.update(status="numbered_identical", elf=record(p.stdout))
            print(len(rows), row["path"], row["status"], file=sys.stderr, flush=True)
    need(before == checked(tool, digest) and pin(qemu.read_bytes()) == emulator, "stable tools")
    return dict(schema="hia.experimental.arm64-numbered-view.v1", original_profile_excluded=len(rows),
                assembler_sha256=digest, qemu_sha256=emulator, original_corpus_sha256=BASE,
                driver_sha256=pin(Path(__file__).read_bytes()), execution="QEMU ARM64 on Linux",
                products_executed=False, direct_source_acceptance=False,
                counts=dict(Counter(row["status"] for row in rows)),
                explicit_exec_views=sum(row["status"] == "numbered_identical" and row["explicit_selfhost_exec"]
                                        for row in rows), rows=rows)


if __name__ == "__main__":
    print(json.dumps(trial(root, Path(sys.argv[2]).resolve(strict=True), Path(sys.argv[3]).resolve(strict=True)),
                     indent=2, sort_keys=True))

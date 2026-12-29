# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Exercise literal edits and version diagnostics on every frozen v2 source."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from local_diagnose import diagnose, legacy_sites, marker
from local_edit import IMAGE, preview
from rename import digest, pinned, require, wire
from rename_corpus import BASE, INDEX, inventory


def choose(doc):
    for fn in doc["functions"]:
        for block in fn["blocks"]:
            for op in block["ops"]:
                if op["op"] == "const":
                    old = op["attrs"]["value"]
                    if type(old) not in (bool, int):
                        continue
                    new = not old if type(old) is bool else int(old == 0)
                    yield dict(function=fn["name"], block=block["id"], output=op["out"][0]["name"],
                               changes=dict(attrs=dict(value=new)))


def run_file(job):
    root, inputs, editor, entry = job
    sys.path.insert(0, str(root))
    from hepta import hia_agent_assembly as asm
    from hepta.hia_program_tools import HIAEditRejected
    path, pin = entry[:2]
    raw = pinned(inputs/path, pin)
    program = asm.assemble_program(raw)
    positions = list(legacy_sites(raw, asm))
    legacy = raw.replace(b"hia-asm.v2", b"hia-asm.v1", 1)
    header = marker(legacy)
    require(header and header["before"] == "hia-asm.v1", "header " + path)
    detail = diagnose(legacy)
    if positions:
        require(not detail["original"]["accepted"] and detail["proposal"]["revised_sha256"] == pin and
                detail["proposal"]["revised_core_sha256"] == program.sha256 and
                detail["total"] == len(positions)+1, "header repair " + path)
    else:
        require(detail["original"]["accepted"] and detail["original"]["core_sha256"] == program.sha256,
                "legacy equivalence " + path)
    check = dict(path=path, features=Counter(p["kind"] for p in positions),
                 header_correction=bool(positions), diagnostics=detail["notes_sha256"])
    for index, request in enumerate(choose(program.as_dict())):
        if index == 8:
            break
        try:
            result = preview(editor, raw, pin, [request])
        except HIAEditRejected as error:
            check["batch_refusal"] = str(error)[:200]
            continue
        require(len(result["edits"]) == 1 and result["edits"][0]["field"] == "attrs/value",
                "selected literal only")
        patch = result["edits"][0]
        new = raw[:patch["byte_start"]]+patch["after"].encode()+raw[patch["byte_end"]:]
        require(new == result["source"].encode() and digest(new) == result["source_sha256"] and
                result["exact_inverse"] and result["original_core_sha256"] == program.sha256, "projection")
        check.update(edited=True, selection=request, report_sha256=digest(wire(result)))
        return check
    check.update(edited=False)
    return check


def run(root, inputs, refs, editor, jobs):
    pinned(editor, IMAGE)
    records = [r for r in inventory(refs) if r[2] == "hia-asm.v2"]
    tasks = [(root, inputs, editor, r) for r in records]
    result = []
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        for row in pool.map(run_file, tasks):
            result.append(row)
            if not row["edited"] or len(result) % 10 == 0:
                print(len(result), row["path"], row.get("batch_refusal", ""), file=sys.stderr, flush=True)
    pinned(editor, IMAGE)
    require(len(result) == 72 and [r["path"] for r in result] == [r[0] for r in records], "v2 inventory")
    return dict(schema="hepta.experimental.hia.local-edit-corpus.v1", revision=BASE, pinned_matrix=INDEX,
                editor=IMAGE, v2_sources=len(records), literal_edits=sum(r["edited"] for r in result),
                no_preview=[r for r in result if not r["edited"]], attempts_per_source=8,
                header_corrections=sum(r["header_correction"] for r in result),
                already_v1_compatible=sum(not r["header_correction"] for r in result),
                feature_totals=sum((r["features"] for r in result), Counter()),
                drivers={n: digest((HERE/n).read_bytes()) for n in
                         ("local_edit.py", "local_edit.hepta", "local_edit.sh", "local_diagnose.py",
                          "local_edit_corpus.py", "rename.py", "rename_corpus.py", "bridge.py")},
                ordered_checks=digest(wire(result)), inputs_executed=False, writes_sources=False,
                equivalence_proved=False)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("editor", type=Path)
    cli.add_argument("--inputs", type=Path)
    cli.add_argument("--references", type=Path, default=HERE.parent / "hia_agent_audit")
    cli.add_argument("--jobs", type=int, choices=range(1, 5), default=2)
    options = cli.parse_args()
    paths = (options.root, options.inputs or options.root, options.references, options.editor)
    summary = run(*(p.resolve(strict=True) for p in paths), options.jobs)
    print(json.dumps(summary, indent=2, sort_keys=True))

# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Discover a bounded edit context and apply one test change for each frozen assembly source."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import defuse
from edit_context import prepare
from local_edit import IMAGE, preview
from rename import digest, pinned, require, wire
from rename_corpus import BASE, INDEX, inventory


def options(doc):
    # Prefer a small function to avoid exceeding the published edit-query
    # context limits. Leave every verifier and display limit unchanged.
    order = sorted(doc["functions"], key=lambda f: (len(f["blocks"]), sum(len(b["ops"]) for b in f["blocks"])))
    for f in order:
        for block in f["blocks"]:
            for op in reversed(block["ops"]):
                if op["op"] == "const" and type(op["attrs"]["value"]) in (bool, int):
                    literal = op["attrs"]["value"]
                    value = not literal if type(literal) is bool else int(literal == 0)
                    changes = dict(attrs=dict(value=value))
                elif op["op"] in ("int.add.wrap", "int.mul.wrap") and len(set(op["args"])) == 2:
                    changes = dict(args=op["args"][::-1])
                else:
                    continue
                yield dict(function=f["name"], output=op["out"][0]["name"], fields=list(changes)), changes


def run_file(job):
    root, inputs, refs, editor, entry = job
    sys.path.insert(0, str(root))
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_tools import HIAEditRejected
    path, pin, surface = entry[:3]
    raw = pinned(inputs/path, pin)
    program = assemble_program(raw)
    attempts = []
    for ordinal, (selector, changes) in enumerate(options(program.as_dict())):
        if ordinal == 16:
            break
        try:
            context = prepare(refs, raw, pin, [selector])
        except HIAEditRejected as exc:
            attempts.append([selector, str(exc)])
            continue
        template = context["template"]
        request = [dict(template["edits"][0], changes=changes)]
        report = preview(editor, raw, template["source_sha256"], request)
        require(report["batch"]["query_sha256"] == context["query_sha256"] and
                report["original_core_sha256"] == context["core_sha256"] == program.sha256 and
                report["exact_inverse"] and report["untouched_bytes_preserved"], "context drift " + path)
        kind = selector["fields"][0]
        require(len(report["edits"]) == (1 if kind == "attrs" else 2), "token count " + path)
        site, = context["sites"]
        return dict(path=path, version=surface, selector=selector, prior=attempts, kind=kind,
                    tokens=len(report["edits"]), context_sha256=digest(wire(context)),
                    preview_sha256=digest(wire(report)), uses=site["references"],
                    dependencies=len(site["dependencies"]), consumers=len(site["consumers"]),
                    successors=len(site["downstream"]), calls=len(site["callees"]))
    return dict(path=path, version=surface, kind="unavailable", prior=attempts)


def run(root, inputs, refs, reader, editor, jobs):
    for path, pin in ((reader, defuse.IMAGE), (editor, IMAGE)):
        pinned(path, pin)
    records = inventory(refs)
    tasks = [(root, inputs, reader, editor, record) for record in records]
    result = []
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        for row in pool.map(run_file, tasks):
            result.append(row)
            if row["kind"] == "unavailable" or len(result) % 25 == 0:
                print(len(result), row["path"], row["kind"], file=sys.stderr, flush=True)
    require(len(result) == 555 and [r["path"] for r in result] == [r[0] for r in records], "coverage")
    for path, pin in ((reader, defuse.IMAGE), (editor, IMAGE)):
        pinned(path, pin)
    valid = [row for row in result if row["kind"] != "unavailable"]
    return dict(schema="hepta.experimental.hia.edit-context-corpus.v1", revision=BASE, pinned_matrix=INDEX,
                native_reader=defuse.IMAGE, editor=IMAGE, sources=len(result),
                matched_context_and_preview=len(valid), candidates=Counter(r["version"] for r in valid),
                changes=Counter(r["kind"] for r in valid),
                unavailable=[r for r in result if r["kind"] == "unavailable"],
                skipped_queries=sum(len(r["prior"]) for r in result),
                observations={key:sum(r[key] for r in valid) for key in
                              ("tokens", "uses", "dependencies", "consumers", "successors", "calls")},
                drivers={n:digest((HERE/n).read_bytes()) for n in
                         ("edit_context.py", "context_corpus.py", "local_edit.py", "defuse.py",
                          "rename.py", "rename_corpus.py", "bridge.py")},
                ordered_checks=digest(wire(result)), inputs_executed=False, writes_sources=False,
                equivalence_proved=False)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "defuse", "editor"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--inputs", type=Path)
    cli.add_argument("--references", type=Path, default=HERE.parent / "hia_agent_audit")
    cli.add_argument("--jobs", type=int, choices=range(1, 5), default=2)
    arg = cli.parse_args()
    paths = (arg.root, arg.inputs or arg.root, arg.references, arg.defuse, arg.editor)
    outcome = run(*(p.resolve(strict=True) for p in paths), arg.jobs)
    print(json.dumps(outcome, indent=2, sort_keys=True))

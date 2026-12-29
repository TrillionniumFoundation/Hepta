# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Test source context identity, multi-result selection and downstream control reachability."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import defuse
from edit_context import prepare
from local_edit import IMAGE, preview
from qualify_bindings import PAIR
from qualify_rename import FLOW
from rename import digest, pinned, require, wire


def site(fn, output, *fields):
    return dict(function=fn, output=output, fields=list(fields))


def run(root, reader, editor):
    sys.path.insert(0, str(root))
    from hepta.hia_agent_assembly import canonicalize_assembly
    pinned(reader, defuse.IMAGE)
    pinned(editor, IMAGE)
    original = (HERE/"local-example.hia.inc").read_text()
    requests = json.loads((HERE/"local-example.edits.json").read_bytes())
    selectors = json.loads((HERE/"context-example.sites.json").read_bytes())
    expected = json.loads((HERE/"context-example.json").read_bytes())
    checked, refusals = [], []

    def test(name, source, sites, updates):
        raw = source.encode()
        ctx = prepare(reader, raw, digest(raw), sites)
        changed = [dict(item, changes=values) for item,values in zip(ctx["template"]["edits"], updates, strict=True)]
        report = preview(editor, raw, digest(raw), changed)
        require(report["batch"]["query_sha256"] == ctx["query_sha256"] and report["exact_inverse"],
                "same selected batch")
        after = report["source"].encode()
        revised = prepare(reader, after, digest(after), sites)
        require(revised["template"]["edits"] == changed and revised["query_sha256"] != ctx["query_sha256"],
                "fresh field values")
        for selected in ctx["sites"]:
            row = selected["definition"]
            require(selected["source_line"] == raw[row["line_start"]:row["line_end"]].decode(), "source line")
        checked.append([name, digest(wire(ctx)), digest(wire(report)), digest(wire(revised))])
        return ctx

    for version in range(6,10):
        text = original.replace("v9", "v"+str(version))
        args = [e["changes"] for e in requests]
        v2 = test("author-"+str(version), text, selectors, args)
        v1 = test("canonical-"+str(version), canonicalize_assembly(text)["source"], selectors, args)
        require(v1["query_sha256"] == v2["query_sha256"] and v1["view"] == v2["view"] and
                v1["source_sha256"] != v2["source_sha256"], "Core and source identities")
        require(v2["sites"][0]["dependencies"] == [0,1] and v2["sites"][1]["consumers"] == [1,2]
                and "初始值" in v2["sites"][1]["source_line"], "context details")
        if version == 9:
            require(v2 == expected, "sample")
    flow = test("branch", FLOW, [site("run", "flag", "op")], [dict(op="compare.gt")])
    start = flow["sites"][0]
    require(start["callees"] == ["helper"] and len(start["downstream"]) == 3 and
            all(r["control_reachable"] for r in start["downstream"]), "reachable successors")
    call = test("second-result", PAIR, [site("select_b", "q", "args")], [dict(args=["b", "a"])])
    require(call["sites"][0]["definition"]["item"] == 1 and call["sites"][0]["references"] == 1,
            "result slot")
    ordered = [site("carry", "result", "op"), site("mix", "result", "args")]
    mixed = test("two-functions", original, ordered, [dict(op="int.sub.wrap"), dict(args=["y", "total"])])
    require([r["definition"]["function"] for r in mixed["sites"]] == ["carry", "mix"], "same-name scope")
    for label, text, query in [
            ("stale", original, selectors),
            ("formal", original, [site("mix", "x", "args")]),
            ("unknown", original, [site("mix", "unknown", "op")]),
            ("duplicate", original, selectors[:1]*2),
            ("same-result-op", PAIR, [site("select_b", value, "args") for value in ("p","q")]),
            ("extra-field", original, [site("mix", "total", "out")]),
            ("repeat-field", original, [site("mix", "total", "op", "op")]),
            ("empty", original, []), ("over-count", original, selectors[:1]*17)]:
        raw = text.encode()
        try:
            prepare(reader, raw, "0"*64 if label == "stale" else digest(raw), query)
        except ValueError as exc:
            refusals.append([label, str(exc).partition(":")[0]])
        else:
            raise ValueError("unexpected acceptance " + label)
    return dict(schema="hepta.experimental.hia.edit-context-controls.v1", native_reader=defuse.IMAGE,
                editor=IMAGE, checked_edits=len(checked), refusals=refusals, digest=digest(wire(checked)),
                drivers={n:digest((HERE/n).read_bytes()) for n in
                         ("edit_context.py", "context-example.sites.json", "context-example.json",
                          "qualify_context.py", "qualify_bindings.py", "qualify_rename.py", "local_edit.py",
                          "local-example.hia.inc", "local-example.edits.json", "defuse.py", "rename.py", "bridge.py")},
                inputs_executed=False, writes_sources=False, equivalence_proved=False)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "defuse", "editor"):
        cli.add_argument(name, type=Path)
    arg = cli.parse_args()
    summary = run(arg.root.resolve(strict=True), arg.defuse.resolve(strict=True), arg.editor.resolve(strict=True))
    print(json.dumps(summary, indent=2, sort_keys=True))

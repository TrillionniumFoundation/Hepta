# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Exercise token edits, reversibility, stale selections and diagnostic positions."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from local_diagnose import diagnose
from local_edit import IMAGE, decode, preview, splice
from qualify_bindings import PAIR
from qualify_rename import FLOW, LOAN
from rename import digest, pinned, require, wire


def run(root, editor):
    sys.path.insert(0, str(root))
    from hepta.hia_agent_assembly import assemble_program, canonicalize_assembly, diagnose_assembly
    pinned(editor, IMAGE)
    sample = (HERE/"local-example.hia.inc").read_text()
    edits = decode((HERE/"local-example.edits.json").read_bytes())
    expected_sample = decode((HERE/"local-example.json").read_bytes())
    reports, rejected, notes = [], [], []
    fields = Counter()

    def apply(name, source, requests, expected):
        raw = source.encode()
        result = preview(editor, raw, digest(raw), requests)
        require(result["source"] == expected and result["exact_inverse"] and
                result["untouched_bytes_preserved"] and not result["equivalence_proved"], name)
        require(assemble_program(expected).sha256 == result["core_sha256"], name)
        require(result["batch"]["sites"] == len(requests), "site count")
        fields.update(e["field"] for e in result["edits"])
        reports.append([name, digest(wire(result))])
        return result

    def refuse(name, source, requests, old=None):
        raw = source.encode()
        try:
            preview(editor, raw, old or digest(raw), requests)
        except ValueError as error:
            rejected.append([name, str(error).split(":")[0]])
            return
        raise ValueError("unexpected acceptance " + name)

    def inspect(name, source, expected, repair=False):
        raw = source.encode()
        first = diagnose(raw, limit=2)
        require(first["original"] == diagnose_assembly(raw) and not first["original"]["accepted"],
                "unchanged refusal " + name)
        pages = [first]
        while pages[-1]["next_offset"] is not None:
            pages.append(diagnose(raw, pages[-1]["next_offset"], 2))
        rows = [r for page in pages for r in page["notes"]]
        require(len(rows) == first["total"] and digest(wire(rows)) == first["notes_sha256"], "page identity")
        require(Counter(r["kind"] for r in rows) == Counter(expected), (name, rows))
        for node in rows:
            left, right = node["byte_start"], node["byte_end"]
            line = raw.split(b"\n")[node["line"]-1].decode()
            require(raw[left:right].decode() == line[node["column"]-1:node["end_column"]-1], "UTF-8 span")
        require(bool(first["proposal"]) == repair, "proposal eligibility")
        if repair:
            fix = first["proposal"]
            repaired, inverse = splice(editor, raw, [fix["edit"]])
            restored, _ = splice(editor, repaired, inverse)
            require(restored == raw and digest(repaired) == fix["revised_sha256"] and
                    assemble_program(repaired).sha256 == fix["revised_core_sha256"], "header change")
        notes.append([name, len(rows), digest(wire(first))])

    changed = sample.replace("const 1", "const 19").replace("int.add.wrap( x ", "int.sub.wrap( y ")
    changed = changed.replace("call carry(total,y)", "call carry(y,total)")
    require(apply("sample", sample, edits, changed) == expected_sample, "published example")
    for schema in range(6, 10):
        source = sample.replace("v9", "v"+str(schema))
        expected = changed.replace("v9", "v"+str(schema))
        v2 = apply("v2-"+str(schema), source, edits, expected)
        v1 = apply("v1-"+str(schema), canonicalize_assembly(source)["source"], edits,
                   canonicalize_assembly(expected)["source"])
        require(v1["core_sha256"] == v2["core_sha256"], "surface equivalence")
    for name, spelling in [
            ("crlf", lambda s: s.rstrip("\n").replace("\n", "\r\n")),
            ("tab", lambda s: s.replace("  total:", "\ttotal:")),
            ("explicit", lambda s: s.replace("start(*)", "start(x:u32,y:u32)")),
            ("escaped_key", lambda s: s.replace("const 19", 'const() { "v\\u0061lue" : 19 }').replace(
                "const 1 ", 'const() { "v\\u0061lue" : 1 } ')),
            ("space", lambda s: s.replace("const ", "const\t  ").replace("call carry(", "call  carry("))]:
        apply(name, spelling(sample), edits, spelling(changed))
    base = dict(function="mix", block="start", output="one")
    apply("shape", sample, [dict(base, changes=dict(op="int.add.wrap", args=["x","y"], attrs={}))],
          sample.replace("const 1", "int.add.wrap(x,y)"))
    second = dict(function="select_b", block="first", output="q", changes=dict(args=["b","a"]))
    apply("second-output", PAIR, [second], PAIR.replace("id_pair(a,b)", "id_pair(b,a)"))
    renamed = sample + sample[sample.index("fn carry("):].replace("fn carry(", "fn another(")
    callee = dict(function="mix", block="start", output="result", changes=dict(attrs=dict(function="another")))
    apply("short-callee", renamed, [callee], renamed.replace("call carry(", "call another("))
    canonical = canonicalize_assembly(renamed)["source"]
    apply("explicit-callee", canonical, [callee], canonical.replace('"function":"carry"', '"function":"another"'))
    apply("branch", FLOW, [dict(function="run", block="x", output="flag", changes=dict(op="compare.gt"))],
          FLOW.replace("compare.lt", "compare.gt"))
    for name, requests in [
            ("no-edits", []), ("same-token", [dict(base, changes={"attrs":{"value":1}})]),
            ("same-operation", [second, dict(second, output="p")]),
            ("wrong-type", [dict(base, changes={"attrs":{"value":True}})]),
            ("unbound", [edits[1], dict(edits[0], changes={"args":["x","missing"]})]),
            ("overlap", edits+edits[:1]), ("wrong-block", [dict(edits[0], block="wrong")]),
            ("write-output", [dict(base, changes={"out":[]})]),
            ("stale-text", edits)]:
        refuse(name, PAIR if name == "same-operation" else sample, requests,
               digest(changed.encode()) if name == "stale-text" else None)

    expected = dict(legacy_header=1, v2_entry=2, v2_const=1, v2_call=1, v2_comment=4)
    legacy = sample.replace("hia-asm.v2", "hia-asm.v1")
    inspect("version", legacy, expected, True)
    inspect("leading-comment", "# 旧式版本\r\n\t"+legacy.replace("\n","\r\n"),
            dict(expected, v2_comment=5), True)
    inspect("two-problems", legacy.replace(" x , one ", " z , missing "),
            dict(expected, undefined_operand=2))
    inspect("same-line", sample.replace(" x , one ", " z , missing "), {"undefined_operand":2})
    inspect("repeated", sample.replace("one:u32", "x:u32"), {"duplicate_definition":2,"undefined_operand":1})
    inspect("formal", sample.replace("fn mix(x:u32,y:u32)", "fn mix(x:u32,x:u32)"),
            {"duplicate_formal":2,"duplicate_definition":2,"undefined_operand":1})
    inspect("nonlocal", FLOW.replace("call helper(a)", "call helper(x)"), {"nonlocal_operand":1})
    inspect("forward", sample.replace(" x , one ", " x , result "), {"forward_operand":1})
    inspect("entry", sample.replace("start(*)", "start(x:u32,z:u32)", 1),
            {"entry_mismatch":1,"undefined_operand":1})
    inspect("loan", LOAN.replace(r"\u0078", r"\u0077"), {"unknown_return_origin":1})
    inspect("duplicate-function", sample.replace("fn carry", "fn mix"), {"duplicate_function":2})
    inspect("syntax", sample.replace("block start(*)", "block (?)"), {})
    for source in (sample, canonical, FLOW, LOAN, PAIR):
        status = diagnose(source.encode())
        require(status["original"]["accepted"] and not status["notes"] and not status["proposal"], "clean")
    pinned(editor, IMAGE)
    return dict(schema="hepta.experimental.hia.local-edit-controls.v1", editor=IMAGE,
                previews=len(reports), fields=fields, refusals=rejected, diagnostic_cases=notes,
                checks_sha256=digest(wire([reports, rejected, notes])),
                drivers={n:digest((HERE/n).read_bytes()) for n in
                         ("local_edit.py", "local_edit.hepta", "local_edit.sh", "local_diagnose.py",
                          "qualify_local_edit.py", "local-example.hia.inc", "local-example.edits.json",
                          "local-example.json", "qualify_bindings.py", "qualify_rename.py", "rename.py", "bridge.py")},
                inputs_executed=False, writes_sources=False, equivalence_proved=False)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("editor", type=Path)
    arg = cli.parse_args()
    print(json.dumps(run(arg.root.resolve(strict=True), arg.editor.resolve(strict=True)), sort_keys=True, indent=2))

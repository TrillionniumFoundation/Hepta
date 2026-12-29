# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Check explicit whole-module views, cyclic edits, scope identity, and the precise swap law."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import commute
import defuse
import edit_context
from local_edit import IMAGE, preview
from qualify_bindings import PAIR
from qualify_context import site
from qualify_rename import FLOW
from rename import digest, pinned, require, wire
from whole_context import apply, prepare


def document(name):
    return json.loads((HERE/name).read_bytes())


def run(root, reader, editor, checker):
    sys.path.insert(0, str(root))
    from hepta.hia_agent_assembly import canonicalize_assembly
    for path,pin in [(reader,defuse.IMAGE),(editor,IMAGE),(checker,commute.IMAGE)]:
        pinned(path,pin)
    checked, refusals, swaps, cycles = [], [], [], []
    loop = (HERE/"whole-example.hia.inc").read_text()
    selected = document("whole-example.sites.json")
    request = document("whole-example.edits.json")

    def test(label, text, sites, updates, cycle=None):
        raw = text.encode()
        original = digest(raw)
        view = prepare(reader, raw, original, sites)
        require(view["source"] == text and view["source_sha256"] == original
                and not view["bounded_slice"], "whole source")
        edits = [dict(row, changes=change) for row,change in zip(view["template"]["edits"],updates,strict=True)]
        revised = apply(reader, editor, raw, original, view["query_sha256"], edits)
        after = revised["source"].encode()
        new = prepare(reader, after, digest(after), sites)
        require(revised["receipt"]["claims"]["whole_module_rechecked"] and revised["exact_inverse"] and
                new["template"]["edits"] == edits and new["core_sha256"] == revised["core_sha256"] and
                view["query_sha256"] != new["query_sha256"], "preview")
        if cycle:
            require(view["sites"][0]["cfg_cycle"] == new["sites"][0]["cfg_cycle"] == cycle, "CFG cycle")
            try:
                edit_context.prepare(reader, raw, original, sites)
            except ValueError as exc:
                require(str(exc).startswith("E_HIA_QUERY: cross-block SSA cycle"), "bounded refusal")
                cycles.append(label)
            else:
                raise ValueError("expected bounded view refusal")
            selection = [row["selection"] for row in view["sites"]]
            _, proof = commute.certify(checker, raw, original, selection, after)
            require(proof["candidate_core_sha256"] == revised["core_sha256"] and
                    proof["all_other_core_fields_unchanged"], "swap proof")
            swaps.append(digest(wire(proof)))
        else:
            narrow = edit_context.prepare(reader, raw, original, sites)
            other = preview(editor, raw, original, edits)
            require(all(not row["cfg_cycle"] for row in view["sites"]) and
                    all(other[k] == revised[k] for k in ("source","core_sha256","edits","inverse")) and
                    narrow["query_sha256"] != view["query_sha256"], "bounded projection")
        checked.append([label,digest(wire(view)),digest(wire(revised)),digest(wire(new))])
        return view,revised

    for version in range(6,10):
        text = loop.replace("v9", "v"+str(version))
        author, canonical = text, canonicalize_assembly(text)["source"]
        pair = [test(name+"-"+str(version), value, selected, [dict(args=["one","value"])],
                     ["body","test","body"]) for name,value in (("v2",author),("v1",canonical))]
        (view,revised),(v1,r1) = pair
        require(view["core_sha256"] == v1["core_sha256"] and revised["core_sha256"] == r1["core_sha256"]
                and view["query_sha256"] != v1["query_sha256"], "view binds exact source")
        if version == 9:
            require(view == document("whole-example.view.json") and revised == document("whole-example.preview.json")
                    and request == dict(view["template"],edits=[dict(view["template"]["edits"][0],
                                                                       changes={"args":["one","value"]})]), "example")

    local = (HERE/"local-example.hia.inc").read_text()
    multiple = document("context-example.sites.json")
    updates = [e["changes"] for e in document("local-example.edits.json")]
    combined,_ = test("batch", local, multiple, updates)
    mixed,_ = test("same-name", local, [site("carry","result","op"),site("mix","result","args")],
                   [dict(op="int.sub.wrap"),dict(args=["y","total"])])
    require([s["definition"]["function"] for s in mixed["sites"]] == ["carry","mix"], "result scope")
    second,_ = test("second-result", PAIR, [site("select_b","q","args")],[dict(args=["b","a"])])
    require(second["sites"][0]["definition"]["item"] == 1, "result slot")
    test("branch",FLOW,[site("run","flag","op")],[dict(op="compare.gt")])

    def denied(label, function, *args):
        try:
            function(*args)
        except ValueError as exc:
            refusals.append([label,str(exc).partition(":")[0]])
        else:
            raise ValueError("unexpected acceptance " + label)

    src = loop.encode()
    for label, selectors in [
            ("empty",[]),("too_many",selected*17),("repeated",selected*2),
            ("formal",[site("count","limit","op")]),("unknown",[site("count","missing","op")]),
            ("fields",[site("count","next","out")]),("repeated_field",[site("count","next","args","args")])]:
        denied(label, prepare, reader, src, digest(src), selectors)
    denied("same_operation",prepare,reader,PAIR.encode(),digest(PAIR.encode()),
           [site("select_b",name,"args") for name in ("p","q")])
    step = request["edits"][0]
    for label, edit in [
            ("wrong_block",dict(step,block="start")),
            ("fields_changed",dict(step,changes={"op":"int.sub.wrap"})),
            ("invalid_arg",dict(step,changes={"args":["keep","one"]})),
            ("same_value",dict(step,changes={"args":["value","one"]}))]:
        denied(label,apply,reader,editor,src,digest(src),view["query_sha256"],[edit])
    annotated = src.replace(b"loop increment",b"update")
    denied("source_spelling",apply,reader,editor,annotated,digest(src),view["query_sha256"],[step])
    denied("binding_spelling",apply,reader,editor,annotated,digest(annotated),view["query_sha256"],[step])
    denied("changed_order",apply,reader,editor,local.encode(),digest(local.encode()),combined["query_sha256"],
           list(reversed(document("local-example.edits.json"))))
    bounded = edit_context.prepare(reader,local.encode(),digest(local.encode()),multiple)
    denied("wrong_scope",apply,reader,editor,local.encode(),digest(local.encode()),bounded["query_sha256"],
           document("local-example.edits.json"))
    return dict(schema="hepta.experimental.hia.whole-controls.v1", editor=IMAGE, reader=defuse.IMAGE,
                checker=commute.IMAGE, checked_edits=len(checked), bounded_refusals=len(cycles),
                same_as_bounded=len(checked)-len(cycles), swap_laws_checked=len(swaps), refused=refusals,
                ordered_checks=digest(wire([checked,swaps,cycles])),
                drivers={n:digest((HERE/n).read_bytes()) for n in
                         ("whole_context.py","qualify_whole.py","whole-example.hia.inc","whole-example.sites.json",
                          "whole-example.edits.json","whole-example.preview.json","whole-example.view.json",
                          "qualify_context.py","qualify_bindings.py","qualify_rename.py","local-example.hia.inc",
                          "context-example.sites.json","local-example.edits.json","edit_context.py","local_edit.py",
                          "defuse.py","commute.py","commute_rules.py","rename.py","bridge.py")},
                inputs_executed=False, writes_sources=False, equivalence_proved=False)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("root","reader","editor","checker"):
        cli.add_argument(name,type=Path)
    arg=cli.parse_args()
    result=run(*(p.resolve(strict=True) for p in (arg.root,arg.reader,arg.editor,arg.checker)))
    print(json.dumps(result,indent=2,sort_keys=True))

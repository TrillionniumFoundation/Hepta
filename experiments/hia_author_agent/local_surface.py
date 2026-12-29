# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Replay the 72 one-token header repairs and edit the three sources without literals."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from local_diagnose import marker
from local_edit import IMAGE, preview, splice
from order_compare import representations
from rename import COMPILER, digest, invoke, pinned, require, wire
from rename_corpus import BASE, INDEX, inventory

FIRST = "db0e9f0f0bb7682d07fdd660ccaf7a844f8ea61da62d82328a481be8f30c7afe"


def run(root, inputs, refs, compiler, editor):
    sys.path.insert(0, str(root))
    from hepta.hia_agent_assembly import assemble_program, render_assembly
    previous = json.loads(pinned(HERE/"local-edit-586d7e1.json", FIRST))
    needed = {r["path"] for r in previous["no_preview"]}
    pinned(compiler, COMPILER)
    pinned(editor, IMAGE)
    headers, comparisons = [], []
    for path, pin, surface, status, route, products in inventory(refs):
        if surface != "hia-asm.v2":
            continue
        raw = pinned(inputs/path, pin)
        wrong = raw.replace(b"hia-asm.v2", b"hia-asm.v1", 1)
        fixed, inverse = splice(editor, wrong, [marker(wrong)])
        restored, _ = splice(editor, fixed, inverse)
        require(fixed == raw and restored == wrong, "exact header inverse")
        headers.append([path, digest(wrong), digest(fixed)])
        if path not in needed:
            continue
        before = assemble_program(fixed)
        fn, = before.as_dict()["functions"]
        block, = fn["blocks"]
        op = block["ops"][0]
        require(op["op"] in ("int.add.wrap", "int.mul.wrap") and len(set(op["args"])) == 2, "operand case")
        edit = dict(function=fn["name"], block=block["id"], output=op["out"][0]["name"],
                    changes=dict(args=op["args"][::-1]))
        reports = []
        for text in (fixed, render_assembly(before).encode()):
            result = preview(editor, text, digest(text), [edit])
            require(len(result["edits"]) == 2 and all(r["field"].startswith("args/") for r in result["edits"]),
                    "only operand tokens changed")
            reports.append(result)
        require(reports[0]["core_sha256"] == reports[1]["core_sha256"], "Core across spellings")
        images = []
        for data in (raw, reports[0]["source"].encode()):
            forms = representations(data, assemble_program(data))
            outputs = [invoke(compiler, packet) for packet in forms.values()]
            require(len(outputs) == 3 and all(o == outputs[0] for o in outputs), "three forms")
            images.append(digest(outputs[0]))
        require(route == "plain" and not status and products == [["",images[0]]], "original product")
        comparisons.append(dict(source=path, edit=edit, v2=digest(wire(reports[0])), v1=digest(wire(reports[1])),
                                original_product_sha256=images[0], revised_product_sha256=images[1]))
    pinned(compiler, COMPILER)
    pinned(editor, IMAGE)
    require(len(headers) == previous["header_corrections"] == 72 and
            needed == {row["source"] for row in comparisons} and
            len(comparisons)+previous["literal_edits"] == len(headers), "v2 partition")
    return dict(schema="hepta.experimental.hia.local-surface.v1", revision=BASE, pinned_matrix=INDEX,
                compiler=COMPILER, editor=IMAGE, literal_receipt=FIRST, literal_edits=previous["literal_edits"],
                operand_edits=len(comparisons), edited_v2_sources=len(headers), native_header_inverses=len(headers),
                header_checks=digest(wire(headers)), records=comparisons, compiler_calls=6*len(comparisons),
                drivers={n:digest((HERE/n).read_bytes()) for n in
                         ("local_surface.py", "local_edit.py", "local_diagnose.py", "order_compare.py",
                          "rename.py", "rename_corpus.py", "bridge.py")},
                inputs_executed=False, writes_sources=False, products_loaded=False, equivalence_proved=False)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "compiler", "editor"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--inputs", type=Path)
    cli.add_argument("--references", type=Path, default=HERE.parent / "hia_agent_audit")
    arg = cli.parse_args()
    paths = (arg.root, arg.inputs or arg.root, arg.references, arg.compiler, arg.editor)
    outcome = run(*(p.resolve(strict=True) for p in paths))
    print(json.dumps(outcome, indent=2, sort_keys=True))

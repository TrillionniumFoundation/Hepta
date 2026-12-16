"""Generate only the explicit private-header compiler source; old source stays unchanged."""
from __future__ import annotations
import argparse
import ast
import json
from pathlib import Path
import sys
if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.generate_hia_selfhost import (
    ROOT, Builder, source_program, strip_redundant_store_masks, fold_authoring_literals,
    _source_function_names, total_scalar_functions, fold_single_use_authoring_casts,
    compact_authoring_cfg, render_assembly,
)
from tools.hia_selfhost_private_header_words import specialize_private_header_reads
from hepta.hia_private_header_core_contract import CURRENT_SOURCE
from hepta.hia_admitted_core_projection import _pin


def document(*, compact=True):
    nodes=ast.parse(specialize_private_header_reads(source_program())).body
    strip_redundant_store_masks(nodes)
    fold_authoring_literals(nodes)
    # Source order deliberately contains backward calls. Native signatures
    # admit cycles; private frames enforce the declared runtime budgets.
    # Exact direct tail calls reuse the frame after parallel argument staging.
    ordered=nodes
    names = _source_function_names(ordered)
    sigs={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in ordered}
    total_calls = total_scalar_functions(ordered)
    functions=[]
    for n in ordered:
        b=Builder(n,names,sigs,total_calls)
        b.statements(n.body)
        functions.append({'name':names[n.name],'params':[b.param(x) for x in b.params],'returns':[b.returns], 'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
    doc = {'schema':'hepta.hia.program.v9','module':'selfhost','functions':functions}
    doc = fold_single_use_authoring_casts(doc)
    return (compact_authoring_cfg(doc) if compact else doc), names


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    doc, names = document()
    raw = render_assembly(doc).encode()
    if _pin(raw) != {k: CURRENT_SOURCE[k] for k in ("bytes", "sha256", "git_blob")}:
        raise ValueError("normal private-header author differs from its explicit fixed profile")
    output = ROOT / CURRENT_SOURCE["path"]
    if args.check:
        if output.read_bytes() != raw:
            raise ValueError("private-header output differs from its normal author")
    else:
        output.write_bytes(raw)
    print(json.dumps({"source_profile": "hepta.hia.private-header-compiler-complete-modules.v1",
        "output": CURRENT_SOURCE["path"], "pin": _pin(raw), "functions": len(names),
        "blocks": sum(len(f["blocks"]) for f in doc["functions"]),
        "operations": sum(len(b["ops"]) for f in doc["functions"] for b in f["blocks"]),
        "default_source_changed": False, "native_calls": 0}, sort_keys=True))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())

"""Explicit source-authoring experiment; never the default program optimizer.

Read existing HIA assembly, structurally recheck an empty-decision rewrite, and
write threaded.hepta plus manifest.json into a new, caller-selected directory.
This command does not change the input, installed compiler, generator defaults,
resource ceilings, cold-qualification budgets or native-release selections.
"""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from hepta.hia_agent_assembly import MAX_SOURCE_BYTES, assemble_program, render_assembly
from hepta.hia_program import verify_program
from tools.hia_authoring_cfg import thread_authoring_branches

SCHEMA = "hepta.hia.authoring-empty-decisions.v1"


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")


def _counts(document, raw):
    blocks = [block for function in document["functions"] for block in function["blocks"]]
    opcodes = Counter(operation["op"] for block in blocks for operation in block["ops"])
    return {"functions": len(document["functions"]), "blocks": len(blocks),
            "operations": sum(opcodes.values()), "source_bytes": len(raw),
            "opcodes": dict(sorted(opcodes.items()))}


def _operation_identity(document):
    return sha256(_canonical([
        [function["name"], block["id"], block["ops"]]
        for function in document["functions"] for block in function["blocks"]
        if block["ops"]])).hexdigest()


def _interface_identity(document):
    return sha256(_canonical({
        "document": {key: value for key, value in document.items() if key != "functions"},
        "functions": [{key: value for key, value in function.items() if key != "blocks"}
                      for function in document["functions"]]})).hexdigest()


def generate(source, output):
    """Write a new output directory only after all source checks succeed.

    Existing output directories, files and symlinks are refused by exclusive
    mkdir.  File writes use exclusive creation too.  A storage failure may
    leave an incomplete new directory; it never produces a success receipt.
    The manifest binds the actual read source bytes and rendered result, and
    is an experiment description rather than a native-qualification receipt.
    """
    source, output = Path(source), Path(output)
    with source.open("rb") as stream:
        original_raw = stream.read(MAX_SOURCE_BYTES + 1)
    if len(original_raw) > MAX_SOURCE_BYTES:
        raise ValueError("source exceeds the unchanged assembly byte limit")
    checked = assemble_program(original_raw)
    original = checked.as_dict()
    result = thread_authoring_branches(checked)
    candidate = verify_program(result)
    rendered = render_assembly(candidate).encode("utf-8")
    reparsed = assemble_program(rendered)
    if reparsed.canonical_bytes != candidate.canonical_bytes:
        raise ValueError("rendered assembly differs from the checked rewrite")
    operation_identity = _operation_identity(original)
    interface_identity = _interface_identity(original)
    if (operation_identity != _operation_identity(result)
            or interface_identity != _interface_identity(result)):
        raise ValueError("authoring rewrite changed operations or public/function metadata")
    manifest = {
        "schema": SCHEMA,
        "status": "SOURCE_AUTHORING_EXPERIMENT",
        "transformation": "empty-boolean-decision-edge-composition",
        "input_name": source.name,
        "input_source_sha256": sha256(original_raw).hexdigest(),
        "input_core_sha256": checked.sha256,
        "output_name": "threaded.hepta",
        "output_source_sha256": sha256(rendered).hexdigest(),
        "output_core_sha256": candidate.sha256,
        "before": _counts(original, original_raw),
        "after": _counts(result, rendered),
        "operation_inventory_sha256": operation_identity,
        "interface_and_metadata_sha256": interface_identity,
        "authoring_files_sha256": {
            name: sha256((ROOT / name).read_bytes()).hexdigest()
            for name in ("tools/hia_authoring_cfg.py", "tools/thread_hia_authoring_cfg.py")},
        "structural_admission_before_and_after": True,
        "rendered_assembly_rechecked": True,
        "semantic_equivalence_formally_proved": False,
        "generated_code_executed": False,
        "native_cold_qualification_performed": False,
        "default_generator_changed": False,
        "resource_limits_changed": False,
        "vm_step_counts_preserved": False,
        "whole_product_qualified": False,
        "scope": "explicit compiler-source authoring",
    }
    manifest_raw = json.dumps(manifest, sort_keys=True, indent=2).encode("utf-8") + b"\n"
    output.mkdir(mode=0o700)
    with (output / "threaded.hepta").open("xb") as stream:
        stream.write(rendered)
    with (output / "manifest.json").open("xb") as stream:
        stream.write(manifest_raw)
    return {"schema": SCHEMA, "status": manifest["status"],
            "output": str(output.resolve()), "manifest_sha256": sha256(manifest_raw).hexdigest(),
            "input_source_sha256": manifest["input_source_sha256"],
            "output_source_sha256": manifest["output_source_sha256"],
            "before": manifest["before"], "after": manifest["after"]}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True,
                        help="existing HIA assembly file; read only")
    parser.add_argument("--output", type=Path, required=True,
                        help="new directory for threaded.hepta and manifest.json; must not exist")
    args = parser.parse_args(argv)
    try:
        result = generate(args.source, args.output)
    except (OSError, ValueError) as error:
        print(json.dumps({"schema": SCHEMA, "status": "AUTHORING_REFUSED", "error": str(error)},
                         sort_keys=True), file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

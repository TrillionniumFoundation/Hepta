"""Reproduce the two cold phases that mutate the captured compiler source.

These are development authors for complete HIAQPL01 plans, not a runtime oracle.
All original native calls, comparisons, diagnostics and publications remain in
the existing family composers.  The native plan computes the source length.
"""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import argparse
import json
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from tools.generate_hia_cold_qualification_plan import Plan
from tools.hia_cold_qualification_chain_plan import append_chain
from tools.hia_cold_qualification_names_plan import reference_names
from tools.hia_cold_qualification_plan_parts import call, mutation_frame
from tools.generate_hia_cold_observer_plan import qualify_observer_builds

PLANS = "examples/hia_bootstrap/cold_plans/"
CATALOG = "docs/HIA_COLD_PLAN_CATALOG.json"
METADATA = "docs/HIA_NATIVE_SELFHOST_METADATA.json"


class Imports(dict):
    """Preserve the original first-use import order and native handle lifetime."""
    def __init__(self, plan):
        super().__init__()
        self.plan = plan

    def __missing__(self, name):
        handle = self.plan.imported(name)
        self[name] = handle
        return handle


def names_inputs():
    from hepta.hia_agent_assembly import _parse_assembly_document, assemble_program
    from hepta.hia_program import HIAProgramRejected
    from tools import hia_selfhost_names as names
    from tools.generate_hia_selfhost import function_names

    cases = [*names.cases(), *names.value_cases(), *names.block_cases(),
             *names.entry_order_cases()]
    for row in cases:
        document = _parse_assembly_document(row["source"].encode())
        row["entry"] = document["functions"][0]["name"]
    refusals = [*names.refusals(), *names.value_refusals(), *names.block_refusals(),
                *names.entry_order_refusals()]
    for row in refusals:
        try:
            assemble_program(row["source"].encode())
        except HIAProgramRejected as error:
            if row["general_core_expected"] != "rejected":
                raise ValueError("valid Core profile exclusion changed: " + row["id"]) from error
            row["error_code"] = error.code
        else:
            if row["general_core_expected"] != "accepted":
                raise ValueError("invalid name reference was accepted: " + row["id"])
    return {"cases": cases, "refusals": refusals,
            "function_names": list(function_names())}


def compose_base(root):
    from tools.generate_hia_selfhost import function_names

    plan = Plan()
    handles = Imports(plan)
    sample = (Path(root) / "examples/hia_bootstrap/bytesum.hepta").read_bytes()
    wrapper = function_names()["wrapper"].encode("ascii")
    chain = append_chain(plan, handles, wrapper=wrapper, sample=sample)
    prior = handles["reference-modified-source"]
    plan.compare(chain["modified_source"], prior, label="base:same-pre-B0-causal-source")
    plan.drop(prior)
    qualify_observer_builds(plan, handles, chain["original"], label="original")
    return plan


def compose_names():
    from tools.generate_hia_selfhost import function_names

    plan = Plan()
    handles = Imports(plan)
    wrapper = function_names()["wrapper"].encode("ascii")
    head, request = mutation_frame(plan, handles, wrapper)
    changed = call(plan, handles["mutate"], request,
                   label="names-pre-B0:actual-causal-mutation")
    plan.compare(changed, handles["source"], different=True)
    plan.publish(changed, "modified-selfhost.hepta")
    plan.drop(head, request)
    handles["modified_source"] = changed
    reference_names(plan, handles, names_inputs())
    return plan


def plan_pin(raw):
    if (len(raw) < 32 or raw[:8] != b"HIAQPL01"
            or struct.unpack_from("<2Q", raw, 16) != (0, 0)):
        raise ValueError("invalid cold qualification plan header")
    count = struct.unpack_from("<Q", raw, 8)[0]
    if not 1 <= count <= 65536:
        raise ValueError("invalid cold qualification node count")
    return {"plan_sha256": sha256(raw).hexdigest(), "node_count": count}


def source_outputs(root):
    """Validate the complete existing catalog before changing either phase.

    Only the two named plans and their exact catalog/metadata entries are
    regenerated.  The remaining 58 source plans must retain their original
    hashes and node counts; the normal native admission checks are unchanged.
    """
    from tools.generate_hia_cold_report_admit import validate_catalog
    from tools.generate_hia_cold_toolchain_build import BUNDLE_RECIPE, phase_sources
    from tools.hia_native_worker_source_authority import _object

    root = Path(root)
    catalog = validate_catalog(json.loads((root / CATALOG).read_bytes(), object_pairs_hook=_object))
    if len(catalog) != 60:
        raise ValueError("the complete sixty-phase catalog is required")
    metadata = json.loads((root / METADATA).read_bytes(), object_pairs_hook=_object)
    qualification = metadata["native_cold_qualification"]
    if qualification["phase_plan_catalog"] != catalog:
        raise ValueError("native metadata and phase catalog disagree")
    if (qualification["qualification_wall_limit_seconds"] != 180
            or qualification["cleanup_wall_limit_seconds"] != 3):
        raise ValueError("the original native cold deadlines must be retained")
    paths = phase_sources((root / BUNDLE_RECIPE).read_bytes())
    by_name = {Path(path).stem: path for path in paths}
    if len(by_name) != 60 or set(by_name) != {row["id"] for row in catalog}:
        raise ValueError("bundle recipe and complete phase catalog differ")
    for row in catalog:
        actual = plan_pin((root / by_name[row["id"]]).read_bytes())
        if actual != {key: row[key] for key in actual}:
            raise ValueError("existing phase is not bound by the catalog: " + row["id"])

    plans = {"base": compose_base(root), "reference-names": compose_names()}
    outputs = {}
    updated = deepcopy(catalog)
    for name, plan in plans.items():
        path = PLANS + name + ".hiacases"
        if by_name[name] != path:
            raise ValueError("source phase path differs from its declared composer")
        raw = plan.pack()
        outputs[path] = raw
        outputs[PLANS + name + ".json"] = (
            json.dumps(plan.describe(), separators=(",", ":")) + "\n").encode()
        row = next(row for row in updated if row["id"] == name)
        row.update(plan_pin(raw))
    validate_catalog(updated)
    qualification["phase_plan_catalog"] = updated
    outputs[CATALOG] = (json.dumps(updated, indent=2) + "\n").encode()
    outputs[METADATA] = (json.dumps(metadata, indent=2, sort_keys=True) + "\n").encode()
    return outputs


def generate(root=ROOT, *, check=False):
    root = Path(root)
    outputs = source_outputs(root)
    changed = [name for name, raw in outputs.items()
               if not (root / name).is_file() or (root / name).read_bytes() != raw]
    if check and changed:
        raise ValueError("source phase regeneration required: " + ", ".join(changed))
    if not check:
        for name, raw in outputs.items():
            (root / name).write_bytes(raw)
    return {"mode": "checked" if check else "written", "phase_count": 60,
            "qualification_wall_limit_seconds": 180, "cleanup_wall_limit_seconds": 3,
            "plans": {name: plan_pin(raw) for name, raw in outputs.items()
                      if name.endswith(".hiacases")}, "changed": changed,
            "whole_cold_qualified": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    source = args.source.resolve(strict=True)
    if source != ROOT:
        raise ValueError("phase authors must run from the selected source directory")
    print(json.dumps(generate(source, check=args.check), sort_keys=True))


if __name__ == "__main__":
    main()

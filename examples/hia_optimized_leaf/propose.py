"""Generate an explicit scalar leaf plan from a reviewed Core and caller choices.

Run from a source checkout with python -B -m examples.hia_optimized_leaf.propose.
The CLI reads HIA assembly and JSON context and writes a plan to stdout. Neither
the proposal nor its successful admission authorizes execution or deployment.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program import MAX_BYTES, _decode, verify_program
from hepta.hia_scalar_leaf import (PLAN_SCHEMA, PLAN_SCHEMA_V2, PROFILE, PROFILE_V2,
                                   VALUE_REGISTERS, _plan, _scope, require)
from tools.qualify_hia_selfhost_leaf_plans import propose_assignments


def propose_leaf_plan(candidate, context):
    """Fill only the register map. Keep the caller's version and exact forms."""
    checked = verify_program(candidate)
    fn, block = _scope(checked)
    document = checked.as_dict()
    require(document["schema"] == "hepta.hia.program.v8" and fn["name"] in checked.scalar_entrypoints,
            "a public primitive Core v8 leaf is required")
    choices, _ = _decode(context)
    require(type(choices) is dict and choices.get("plan_schema") in (PLAN_SCHEMA, PLAN_SCHEMA_V2),
            "choose an explicit scalar leaf plan schema")
    immediate = choices["plan_schema"] == PLAN_SCHEMA_V2
    fields = {"constant_forms", "operation_forms"} if immediate else set()
    require(set(choices) == {"plan_schema", "core_sha256", "register_order"} | fields,
            "unexpected or missing context fields for selected plan schema")
    require(choices["core_sha256"] == checked.sha256, "context belongs to a different candidate")
    order = choices["register_order"]
    require(type(order) is list and 0 < len(order) <= len(VALUE_REGISTERS)
            and all(r in VALUE_REGISTERS for r in order) and len(set(order)) == len(order),
            "register_order requires distinct entries from r8, r9 and rdx")

    # The general v3/v4 proposer permits partial placement. This leaf requires
    # every value, including dead outputs and constants embedded in instructions.
    name = fn["name"]
    mapping = propose_assignments(document, [name], order)[name]
    names = [fn["params"][0]["name"], *(op["out"][0]["name"] for op in block["ops"])]
    missing = [value for value in names if value not in mapping]
    require(not missing, "no free register at definition of " + ", ".join(missing))
    plan = {"schema": choices["plan_schema"], "profile": PROFILE_V2 if immediate else PROFILE,
            "core_sha256": checked.sha256, "value_registers": mapping,
            **{key: choices[key] for key in fields}}
    return _plan(checked, plan, block)


def _read(path):
    with path.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    require(len(raw) <= MAX_BYTES, "example input exceeds Core byte budget")
    return raw


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", required=True, type=Path, help="HIA assembly")
    parser.add_argument("--context", required=True, type=Path, help="JSON choices for that candidate")
    args = parser.parse_args()
    try:
        candidate = assemble_program(_read(args.candidate).decode("utf-8"))
        plan = propose_leaf_plan(candidate, _read(args.context))
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(plan, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()

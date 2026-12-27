"""Review one v5 sidecar decision. Never choose a winner, edit inputs or execute code."""
from __future__ import annotations

import argparse
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from hepta.hia_program_native import HIAProgramNativeRejected, _implementation_hash
from hepta.hia_source_map import _machine_elf_text
from tools import hia_plan_text as m

SCHEMA = "hepta.hia.plan-review.v1"
MAX_TRIALS = 8  # includes the unmodified control
METRICS = ("text_bytes", "max_local_frame_bytes", "object_bytes")


def digest(raw):
    return sha256(raw).hexdigest()


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def identity(ok):
    if not ok:
        raise m.Rejected("identity", "inconsistent sidecar, Core, plan or emitted object")


def verified(program, binding, data, checked, limits, exports, raw, receipt):
    """A receipt mismatch is fatal for the entire review, even on the last trial."""
    mapping = receipt["mapping"]
    frames = m.compact_frame_witness(program, checked)["functions"]
    largest = max((r["planned_frame_bytes"] for r in frames.values()), default=0)
    identity(type(raw) is bytes and receipt["sidecar_sha256"] == digest(data)
             and wire(receipt["machine_plan"]) == wire(checked)
             and checked["schema"] == m.MACHINE_V5 and checked["core_sha256"] == program.sha256
             and wire(receipt["limits"]) == wire(limits)
             and wire(receipt["frames"]) == wire(frames)
             and receipt["borrowed_exports"] == exports
             and receipt["caller_owns_allocation_validity"] is bool(exports)
             and receipt["canonical_object_bytes_equal"] is True
             and receipt["executed"] is False and receipt["deployment_authorized"] is False)
    identity(all(mapping[k] == v for k, v in binding.items())
             and mapping["machine_plan_sha256"] == digest(wire(checked))
             and mapping["object_sha256"] == digest(raw)
             and mapping["object_bytes"] == len(raw) and mapping["object_kind"] == "ELF64 ET_REL"
             and mapping["target"] == m.TARGET)
    section = mapping["text_section"]
    start, size = section["file_offset"], section["bytes"]
    identity(type(start) is int and type(size) is int and start >= 0 and size > 0
             and start + size <= len(raw))
    text = raw[start:start + size]
    identity(wire(_machine_elf_text(raw, text)) == wire(section)
             and mapping["machine_text_sha256"] == digest(text)
             and mapping["machine_text_bytes"] == size <= limits["text"]
             and largest <= limits["frame"])
    return dict(machine_plan_sha256=mapping["machine_plan_sha256"],
                implementation_sha256=mapping["implementation_sha256"],
                object_sha256=digest(raw), text_sha256=digest(text),
                object_bytes=len(raw), text_bytes=size, max_local_frame_bytes=largest,
                frame_headroom=limits["frame"]-largest, text_headroom=limits["text"]-size,
                canonical_object_bytes_equal=True)


def review(source, data, *, instruction=None, function=None, value=None,
           expected_sidecar_sha256=None, expected_core_sha256=None):
    """Return changed neighbours and a separate current-row control, all in declaration order."""
    if any(key.startswith(("HEPTA_", "HIA_")) for key in os.environ):
        raise m.Rejected("selector", "review requires the unselected offline backend")
    if type(source) is str and len(source) <= m.MAX_SOURCE_BYTES:
        source = source.encode("utf-8")
    if (type(source) is not bytes or len(source) > m.MAX_SOURCE_BYTES
            or type(data) is not bytes or len(data) > m.LIMIT):
        raise m.Rejected("limit", "bounded source and immutable sidecar bytes required")
    original = digest(data)
    if expected_sidecar_sha256 is not None and (type(expected_sidecar_sha256) is not str
                                                  or original != expected_sidecar_sha256):
        raise m.Rejected("stale_sidecar", "the reviewed input sidecar has changed")
    program, plan, limits, lines, exports = m.parse(source, data)
    if expected_core_sha256 is not None and (type(expected_core_sha256) is not str
                                               or program.sha256 != expected_core_sha256):
        raise m.Rejected("stale_core", "the reviewed Core has changed", 5)
    rows = data[:-1].decode("ascii").split("\n")
    identity(rows[2] == "source " + digest(source) and rows[4] == "core " + program.sha256)
    binding = dict(source_sha256=digest(source), canonical_source_sha256=rows[3].split()[1],
                   core_sha256=program.sha256, implementation_sha256=_implementation_hash())
    if type(instruction) is str and instruction in m.CHOICES and function is None and value is None:
        current = plan["instruction_selection"][instruction]
        key = instruction
        line = rows.index(key + " " + current) + 1
        domain = sorted(m.CHOICES[key])
        field = dict(kind="instruction", instruction=key)
    elif instruction is None and type(function) is str and type(value) is str:
        if (function, value) not in lines:
            raise m.Rejected("value", "unknown function or SSA value")
        current = plan["value_registers"][function].get(value, "stack")
        key = "place " + value
        line, domain = lines[function, value], list(m.LOCATIONS)
        field = dict(kind="place", function=function, value=value)
    else:
        raise m.Rejected("selector", "choose one instruction field or one function and SSA value")
    before = rows[line-1]
    identity(before == key + " " + current and current in domain
             and len(set(domain)) == len(domain) <= MAX_TRIALS)

    def trial(choice):
        after = key + " " + choice
        edited = rows.copy()
        edited[line-1] = after
        sidecar = ("\n".join(edited) + "\n").encode("ascii")
        identity((sidecar == data) == (choice == current))
        result = dict(choice=choice, line=line, before=before, after=after,
                      sidecar_sha256=digest(sidecar), admissible=None, feasible=False)
        if len(sidecar) > m.LIMIT:
            result["error"] = dict(code="limit", line=line, maximum=m.LIMIT, stage="parse")
            return result
        # Build an independent expectation for exactly one plan field. build()
        # reparses the actual replacement bytes and verifies both emission paths.
        draft = deepcopy(plan)
        if instruction is not None:
            draft["instruction_selection"][instruction] = choice
        elif choice == "stack":
            draft["value_registers"][function].pop(value, None)
        else:
            draft["value_registers"][function][value] = choice
        try:
            checked = m.validate_plan(program, draft)
        except m.MachinePlanRejected as exc:
            result.update(admissible=False, error=dict(code="machine_plan", stage="validate_plan",
                                                       line=line, message=str(exc)))
            return result
        identity(wire(checked) == wire(draft))
        result.update(admissible=True, machine_plan_sha256=digest(wire(checked)))
        try:
            obj, receipt = m.build(source, sidecar)
        except m.Rejected as exc:
            code = exc.details["code"]
            if code not in ("frame", "text"):
                raise
            result["error"] = dict(exc.details, stage="budget", limit=limits[code],
                                   excess=exc.details["minimum"]-limits[code])
            return result
        except HIAProgramNativeRejected as exc:
            if not str(exc).startswith("E_HIA_PROGRAM_LIMIT:"):
                raise
            result["error"] = dict(code="backend_limit", stage="build", message=str(exc))
            return result
        result.update(verified(program, binding, sidecar, checked, limits, exports, obj, receipt))
        result.update(feasible=True, object_checked=True, budgets_checked=True)
        return result

    baseline = trial(current)
    candidates, rejected = [], []
    for choice in domain:
        if choice == current:
            continue
        row = trial(choice)
        if row["feasible"]:
            row["delta"] = None
            if baseline["feasible"]:
                row["delta"] = {key: row[key] - baseline[key] for key in METRICS}
                row["same_object"] = row["object_sha256"] == baseline["object_sha256"]
            candidates.append(row)
        else:
            rejected.append(row)
    identity(_implementation_hash() == binding["implementation_sha256"])
    return dict(schema=SCHEMA, target=m.TARGET_LINE, plan=m.MACHINE_V5, **binding,
                input_sidecar_sha256=original, limits=limits, borrowed_exports=exports,
                caller_owns_allocation_validity=bool(exports), field=field, domain=domain,
                baseline=baseline, candidates=candidates, rejected=rejected,
                trials=len(domain), complete=True, selected=None, executed=False,
                linked=False, writes_input=False, deployment_authorized=False)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    modes = parser.add_subparsers(dest="mode", required=True)
    modes.add_parser("profile", allow_abbrev=False)
    for mode in ("instruction", "place"):
        cmd = modes.add_parser(mode, allow_abbrev=False)
        cmd.add_argument("source", type=Path)
        cmd.add_argument("sidecar", type=Path)
        if mode == "instruction":
            cmd.add_argument("instruction")
        else:
            cmd.add_argument("function")
            cmd.add_argument("value")
        cmd.add_argument("--expect-sidecar", dest="expected_sidecar_sha256")
        cmd.add_argument("--expect-core", dest="expected_core_sha256")
    options = vars(parser.parse_args(argv))
    mode = options.pop("mode")
    try:
        if mode == "profile":
            result = dict(schema=SCHEMA, backend=m.profile(), max_trials=MAX_TRIALS,
                          actions=["instruction", "place"], single_row_only=True)
        else:
            source = m.read(options.pop("source"), m.MAX_SOURCE_BYTES)
            data = m.read(options.pop("sidecar"), m.LIMIT)
            result = review(source, data, **options)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        problem = exc.details if isinstance(exc, m.Rejected) else {
            "code": getattr(exc, "code", type(exc).__name__), "message": str(exc),
            "line": getattr(exc, "line", None)}
        print(json.dumps({"error": problem}, sort_keys=True), file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

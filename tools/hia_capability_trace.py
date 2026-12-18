"""Concrete accepted-Core resource traces, prepared for independent Lean replay.

This profile observes the production reference _BlockCheck; it does not prove
Python in general or execute a heap/native image. A preparation receipt never
authorizes execution.
"""
from __future__ import annotations
from hashlib import sha1, sha256
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROFILE = "reference-core-single-block-borrow-trace-v1"
MODEL_BLOBS = {
    "formal/HiaCapabilityRenaming.lean": "d232af6af32137ce8acf91917b2d6f66d80dd347",
    "formal/HiaCapabilityLifecycle.lean": "a9cb37703b32a4f8886ebd80a417bf6ab1267992",
    "formal/HiaCapabilityBorrow.lean": "bcdc9dcc5c3faa9afeaf6fa4b925a8347c499f6b",
}
KINDS = {"buffer": 0, "chain": 1, "readbuf": 2, "mutbuf": 3}
OPERATIONS = frozenset({"const", "int.add.wrap", "int.sub.wrap", "buffer.new",
    "borrow.read", "borrow.mut", "loan.end", "owner.drop", "buffer.load",
    "buffer.store", "buffer.len"})
TRANSITIONS = frozenset({"allocate", "borrow", "end_loan", "drop_owner", "none"})
MAX_OPS, MAX_CAPABILITIES = 64, 16
MODEL = "HiaCapabilityBorrow."


def require(value, message):
    if not value:
        raise ValueError(message)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def identity(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def selected_reference_checker():
    require(not any(key.startswith("HEPTA_HIA_") and key.endswith("_MANIFEST")
                    for key in os.environ), "native selection requires another trace profile")
    from hepta import hia_native_helpers, hia_program
    require(hia_native_helpers._SCOPE_OWNER is None, "a selected owner cannot be replaced")
    require(Path(hia_program.__file__).resolve() == ROOT / "hepta/hia_program.py",
            "production checker source origin differs")
    return hia_program


def capture(raw):
    """Replay actual accepted instructions; retain every before/after state."""
    core = selected_reference_checker()
    from hepta.hia_opcodes import opcode_spec
    require(type(raw) is bytes and 0 < len(raw) <= 1 << 20, "Core input bound differs")
    checked = core.verify_program(raw)
    require(checked.structured_bytes is None, "primitive Core required")
    document = json.loads(checked.canonical_bytes)
    require(document["schema"] == "hepta.hia.program.v6", "explicit primitive v6 required")
    require(len(document["functions"]) == 1, "one function required")
    fn = document["functions"][0]
    require(len(fn["blocks"]) == 1, "one straight-line block required")
    block = fn["blocks"][0]
    require(block["id"] == fn["entry"] and block["params"] == fn["params"],
            "entry parameter binding differs")
    require(all(p["type"] not in KINDS for p in fn["params"])
            and all(t not in KINDS for t in fn["returns"]), "scalar interface required")
    require(block["term"]["op"] == "ret", "normal return required")
    require(1 <= len(block["ops"]) <= MAX_OPS, "instruction bound differs")
    names = [out["name"] for ins in block["ops"] for out in ins["out"] if out["type"] in KINDS]
    require(1 <= len(names) <= MAX_CAPABILITIES and len(names) == len(set(names)),
            "capability inventory bound differs")
    ids = {name: index for index, name in enumerate(names)}
    check = core._BlockCheck(fn, block, {}, core._function_interfaces({fn["name"]: fn}),
                             schema=document["schema"])

    def snapshot():
        result = []
        for name, cap in reversed(tuple(check.caps.items())):
            require(name in ids and cap.root in ids
                    and (cap.parent is None or cap.parent in ids)
                    and cap.typ in KINDS and type(cap.external) is bool and cap.origin is None,
                    "observed capability is outside this initial-state domain")
            result.append({"name": ids[name], "root": ids[cap.root],
                "parent": None if cap.parent is None else ids[cap.parent],
                "kind": KINDS[cap.typ], "external": cap.external, "origin": None})
        return result

    states, rows = [snapshot()], []
    for index, ins in enumerate(block["ops"]):
        require(ins["op"] in OPERATIONS, "opcode is outside the selected trace")
        spec = opcode_spec(ins["op"], document["schema"])
        require(spec.resource_transition in TRANSITIONS
                and all(g.split(":")[0] in {"read", "write", "free", "end_local_loan"}
                        for g in spec.guards), "resource rule is outside the selected trace")
        before = snapshot()
        accesses = [{"name": ids[ins["args"][int(g.split(":")[1])]], "write": g.startswith("write:")}
                    for g in spec.guards if g.startswith(("read:", "write:"))]
        check.instruction(ins)
        after = snapshot()
        row = {"operation_index": index, "instruction": ins, "transition": spec.resource_transition,
               "before": before, "after": after, "accesses": accesses}
        if spec.resource_transition in {"borrow", "end_loan", "drop_owner"}:
            row["source"] = ids[ins["args"][0]]
        if spec.resource_transition in {"allocate", "borrow"}:
            row["output"] = ids[ins["out"][0]["name"]]
        if spec.resource_transition == "borrow":
            row["mutable"] = ins["op"] == "borrow.mut"
        if spec.resource_transition == "none":
            require(before == after, "nonresource operation changed capabilities")
        rows.append(row)
        states.append(after)
    check.finish()
    require(snapshot() == states[-1] == [], "normal return must discharge local resources")
    selected_reference_checker()
    return {"schema": "hepta.hia.actual-checker-borrow-trace.v1", "profile": PROFILE,
            "raw_core": identity(raw), "canonical_core": identity(checked.canonical_bytes),
            "raw_core_text": raw.decode("utf-8"),
            "canonical_core_text": checked.canonical_bytes.decode(), "names": ids,
            "function": fn["name"], "block": block["id"], "states": states, "observations": rows,
            "production_core_admission_completed": True, "actual_block_checker_replayed": True,
            "kernel_checked": False, "python_checker_general_soundness_proved": False,
            "native_checker_or_machine_execution_performed": False,
            "receipt_authorizes_execution": False}


def cap(value):
    optional = lambda n: "none" if n is None else "some " + str(n)
    return ("⟨" + str(value["name"]) + ", " + str(value["root"]) + ", " +
            optional(value["parent"]) + ", " + str(value["kind"]) + ", " +
            str(value["external"]).lower() + ", " + optional(value["origin"]) + "⟩")


def ancestor_path(state, source, ancestor, state_name):
    by_name = {c["name"]: c for c in state}
    parts, visited = [], set()
    while source != ancestor:
        require(source not in visited and source in by_name, "finite parent path required")
        visited.add(source)
        child = by_name[source]
        parent = by_name.get(child["parent"])
        require(parent is not None, "parent path is incomplete")
        parts.append("(ParentPath.edge (child := " + cap(child) + ") (parent := " + cap(parent) +
                     ") (by simp [" + state_name + "]) (by simp [" + state_name + "]) rfl)")
        source = parent["name"]
    require(parts, "strict parent path required")
    result = parts[-1]
    for part in reversed(parts[:-1]):
        result = "(ParentPath.trans " + part + " " + result + ")"
    return result


def guard_proof(state, source, kind, state_name):
    lines = ["by", "    intro other member sameRoot mutable",
             "    simp only [" + state_name + ", List.mem_cons, List.mem_nil_iff, or_false] at member",
             "    rcases member with " + " | ".join("rfl" for _ in state)]
    for other in state:
        if other["root"] != source["root"]:
            proof = "simp at sameRoot"
        elif kind != 3 and other["kind"] != 3:
            proof = "simp at mutable"
        elif other["name"] == source["name"]:
            proof = "exact Or.inl rfl"
        else:
            proof = "exact Or.inr " + ancestor_path(state, source["name"], other["name"], state_name)
        lines.append("    · " + proof)
    return "\n".join(lines)


def model_sources(root=ROOT):
    result = []
    for name, expected in MODEL_BLOBS.items():
        raw = (root / name).read_bytes()
        require(sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == expected,
                "reviewed capability model changed: " + name)
        result.append(raw.decode().replace("import HiaCapabilityRenaming\n", "")
                      .replace("import HiaCapabilityLifecycle\n", ""))
    return "\n".join(result)


def render(trace, root=ROOT):
    """Closed proof text; no caller-provided Lean is evaluated."""
    require(type(trace) is dict and type(trace.get("raw_core_text")) is str,
            "captured raw Core is required")
    require(canonical(trace) == canonical(capture(trace["raw_core_text"].encode("utf-8"))),
            "retained trace differs from the actual captured Core checker states")
    lines = [model_sources(root), "namespace HiaActualBorrowTrace",
             "open HiaCapabilityRenaming HiaCapabilityLifecycle HiaCapabilityBorrow", ""]
    for n, state in enumerate(trace["states"]):
        lines.append("def state_" + str(n) + " : List Capability := [" + ", ".join(map(cap, state)) + "]")
    lines += ["theorem trace_0 : " + MODEL + "Trace [] state_0 := " + MODEL + "Trace.refl []"]
    for index, row in enumerate(trace["observations"]):
        before, after = "state_" + str(index), "state_" + str(index + 1)
        by_name = {c["name"]: c for c in row["before"]}
        current = "trace_" + str(index)
        for n, access in enumerate(row["accesses"]):
            name = "access_" + str(index) + "_" + str(n)
            lines += ["theorem " + name + " : Access " + before + " " + cap(by_name[access["name"]]) +
                      " " + str(access["write"]).lower() + " := by",
                      "  simp [Access, Childless, " + before + "]"]
            current = "(" + MODEL + "Trace.instruction " + current + " (" + MODEL + "Step.access " + name + "))"
        transition = row["transition"]
        if transition == "none":
            lines += ["theorem trace_" + str(index + 1) + " : " + MODEL + "Trace [] " + after + " := by",
                      "  simpa [" + before + ", " + after + "] using " + current]
            continue
        step = "step_" + str(index)
        lines.append("theorem " + step + " : " + MODEL + "Step " + before + " " + after + " := by")
        if transition == "allocate":
            lines += ["  simpa [" + before + ", " + after + ", owner] using",
                      "    (" + MODEL + "Step.allocate (caps := " + before + ") (name := " + str(row["output"]) +
                      ") (kind := 0) (by simp [Fresh, " + before + "]) (by decide))"]
        elif transition == "borrow":
            selected = by_name[row["source"]]
            kind = 3 if row["mutable"] else 2
            lines += ["  have guard : BorrowGuard " + before + " " + cap(selected) + " " + str(kind) +
                      " := " + guard_proof(row["before"], selected, kind, before),
                      "  simpa [" + before + ", " + after + ", loan] using",
                      "    (" + MODEL + "Step." + ("borrowMut" if row["mutable"] else "borrowRead") +
                      " (caps := " + before + ") (source := " + cap(selected) + ") (name := " +
                      str(row["output"]) + ") (by simp [" + before + "]) (by simp [Fresh, " +
                      before + "]) (by decide) guard)"]
        else:
            extra = " (by decide) (by decide)" if transition == "drop_owner" else ""
            lines += ["  simpa [" + before + ", " + after + ", erase] using",
                      "    (" + MODEL + "Step." + ("dropOwner" if transition == "drop_owner" else "endLoan") +
                      " (caps := " + before + ") (c := " + cap(by_name[row["source"]]) + ") (by simp [" +
                      before + "]) (by decide) (by decide)" + extra + " (by simp [Unreferenced, " + before + "]))"]
        lines += ["theorem trace_" + str(index + 1) + " : " + MODEL + "Trace [] " + after + " :=",
                  "  " + MODEL + "Trace.instruction " + current + " " + step]
    count = len(trace["states"])
    lines += ["def observedStates : List (List Capability) := [" +
              ", ".join("state_" + str(n) for n in range(count)) + "]",
              "theorem actual_prefix_safe : ∀ caps ∈ observedStates,",
              "    Closed caps ∧ Unique caps ∧ Compatible caps := by",
              "  intro caps member",
              "  simp only [observedStates, List.mem_cons, List.mem_nil_iff, or_false] at member",
              "  rcases member with " + " | ".join("rfl" for _ in range(count))]
    for n in range(count):
        trace_name = "trace_" + str(n)
        lines += ["  · exact ⟨" + MODEL + "trace_closed " + trace_name + " (by simp [Closed]),",
                  "      " + MODEL + "trace_unique " + trace_name + " (by simp [Unique]),",
                  "      " + MODEL + "trace_compatible " + trace_name +
                  " (by simp [Closed]) (by simp [Unique]) (by simp [Compatible])⟩"]
    lines += ["theorem actual_access_exclusive (caps : List Capability) (member : caps ∈ observedStates)",
              "    (a b : Capability) (writeA writeB : Bool)",
              "    (accessA : Access caps a writeA) (accessB : Access caps b writeB)",
              "    (sameRoot : a.root = b.root) (different : a.name ≠ b.name) :",
              "    a.kind ≠ 3 ∧ b.kind ≠ 3 :=",
              "  accessible_exclusive (actual_prefix_safe caps member).2.2 accessA accessB sameRoot different",
              "theorem actual_all_local_resources_discharged : state_" + str(count - 1) + " = [] := rfl",
              "end HiaActualBorrowTrace",
              "#print axioms HiaActualBorrowTrace.actual_prefix_safe",
              "#print axioms HiaActualBorrowTrace.actual_access_exclusive",
              "#print axioms HiaActualBorrowTrace.actual_all_local_resources_discharged", ""]
    text = "\n".join(lines)
    require(len(text.encode()) <= 1 << 20, "proof input exceeds one MiB")
    return text

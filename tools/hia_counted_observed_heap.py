"""Kernel-checkable selected physical resource/byte witnesses from actual runs."""
from __future__ import annotations
from hashlib import sha256
import json

from tools.hia_capability_trace import ROOT, canonical, cap, guard_proof, identity, require
from tools.hia_capability_cfg_trace import extending_swaps
from tools import hia_counted_resource_witness as witness

MODEL_PATH = "formal/selected/HiaObservedResourceHeap.lean"
MODEL_SHA256 = "d9ac02ff3f36ae8f5c1d228f6819c16bbd48486ba63e1e2e9c0b70d95f2a3ce4"
MODEL_THEOREMS = frozenset({"step_resource_trace", "step_safe", "walk_safe", "walk_resource_trace",
                          "read_byte_bound", "write_preserves_extents", "empty_safe",
                          "fresh_of_check", "free_of_check", "access_of_check"})
THEOREMS = frozenset({"observed_physical_walks", "observed_heap_safety",
                     "observed_checkpoint_bindings", "observed_call_boundaries"})

def model_source():
    raw = (ROOT / MODEL_PATH).read_bytes()
    require(sha256(raw).hexdigest() == MODEL_SHA256, "reviewed physical heap model changed")
    source = raw.decode()
    for imported in ("import Lean.Elab.Tactic.Omega\n", "import HiaCapabilityCallCfg\n"):
        require(source.count(imported) == 1, "physical heap model import changed")
        source = source.replace(imported, "")
    return source

def _caps(caps):
    return "[" + ", ".join(map(cap, caps)) + "]"

def _numbers(values):
    return "[" + ", ".join(map(str, values)) + "]"

def _data(values):
    parts = []
    for value in values:
        if "resource" in value:
            parts.append(".resource " + str(value["resource"]))
        else:
            scalar = value["scalar"]
            require(type(scalar) in (int, bool) and 0 <= scalar < 1 << 64,
                    "physical binding scalar is outside its selected natural projection")
            parts.append(".scalar " + str(int(scalar)))
    return "[" + ", ".join(parts) + "]"

def _action(value):
    kind = value["kind"]
    if kind == "stutter":
        return ".stutter"
    if kind == "allocate":
        return f"(.allocate {value['name']} {value['size']})"
    if kind in {"borrow_read", "borrow_mut"}:
        return f"(.{'borrowRead' if kind == 'borrow_read' else 'borrowMut'} {value['source']} {value['name']})"
    if kind in {"end", "drop"}:
        return f"(.{'endLoan' if kind == 'end' else 'dropOwner'} {value['source']})"
    return f"(.{'readByte' if kind == 'read' else 'writeByte'} {value['source']} {value['index']} {value['value']})"

def _permutation_term(actual, order):
    """Construct the full-list reordering for an arbitrary rename function."""
    require(sorted(order) == list(range(len(actual))), "checkpoint permutation is not a bijection")
    atoms = ["(rename names " + cap(c) + ")" for c in actual]
    listing = lambda indices: "[" + ", ".join(atoms[i] for i in indices) + "]"

    def build(before, after):
        if before == after:
            return "(List.Perm.refl " + listing(before) + ")"
        first = after[0]
        position = before.index(first)
        remaining = before[:position] + before[position + 1:]
        tail = build(remaining, after[1:])
        cons = "(List.Perm.cons " + atoms[first] + " " + tail + ")"
        if position == 0:
            return cons
        middle = ("(List.perm_middle (a := " + atoms[first] + ") (l₁ := " +
                  listing(before[:position]) + ") (l₂ := " + listing(before[position + 1:]) + "))")
        return "(List.Perm.trans " + middle + " " + cons + ")"

    return build(list(range(len(actual))), list(order))


class _Sample:
    def __init__(self, source, observation, index, shared):
        self.source, self.observation, self.index = source, observation, index
        self.checked = witness.validate(source, observation)
        self.stem = "sample_" + str(index)
        self.lines, self.states, self.state_ids, self.steps, self.checkpoints = [], [], {}, [], []
        self.call_bindings = []
        self.shared = shared

    def state(self, state):
        key = canonical(state)
        if key in self.state_ids:
            return self.state_ids[key]
        if key in self.shared["states"]:
            record = self.shared["states"][key]
            self.state_ids[key] = record["name"]; self.states.append(record)
            return record["name"]
        name = self.stem + "_physical_" + str(len(self.states))
        self.state_ids[key] = name
        record = {"name": name, **state}
        self.states.append(record); self.shared["states"][key] = record
        heap = "none"
        for root, data in reversed(state["heap"]):
            heap = f"if root = {root} then some {_numbers(data)} else {heap}"
        binder = "root" if state["heap"] else "_"
        self.lines += [f"def {name}_caps : List Capability := {_caps(state['caps'])}",
                       f"def {name}_heap : H.Heap := fun {binder} => {heap}",
                       f"def {name} : H.State := ⟨{name}_caps, {name}_heap⟩"]
        return name

    def target_equality(self, before, after, expression, row):
        lines = [f"  have target : ({expression} : H.State) = {after} := by",
                 "    apply H.state_ext", "    · rfl", "    · intro root"]
        roots = sorted({root for state in (row["before"], row["after"]) for root, _ in state["heap"]})
        indent = "      "
        for i, root in enumerate(roots):
            lines += [indent + f"by_cases eq_{i} : root = {root}", indent + "· subst root; rfl", indent + "·"]
            indent += "  "
        hypotheses = ", ".join("eq_" + str(i) for i in range(len(roots)))
        names = f"{before}, {after}, {before}_heap, {after}_heap, H.put"
        lines.append(indent + "simp [" + names + (", " + hypotheses if hypotheses else "") + "]")
        return lines + ["  exact H.step_target primitive target"]

    def effect(self, row, index):
        before, after = self.state(row["before"]), self.state(row["after"])
        action, kind = row["action"], row["action"]["kind"]
        theorem = self.stem + "_effect_" + str(index)
        literal = _action(action)
        key = (before, literal, after)
        if key in self.shared["steps"]:
            self.steps.append({**row, "before_name": before, "after_name": after,
                "proof": self.shared["steps"][key], "action_lean": literal})
            return
        self.lines.append(f"theorem {theorem} : H.Step {before} {literal} {after} := by")
        defs = f"{before}, {before}_caps"
        if kind == "stutter":
            self.lines.append("  exact H.Step.stutter")
        elif kind == "allocate":
            self.lines += ["  exact H.Step.allocate (H.fresh_of_check (by decide)) rfl"]
        else:
            c = next(c for c in row["before"]["caps"] if c["name"] == action["source"])
            member = "(by decide)"
            if kind in {"borrow_read", "borrow_mut"}:
                method = "borrowRead" if kind == "borrow_read" else "borrowMut"
                new_kind = 2 if kind == "borrow_read" else 3
                self.lines += [f"  apply H.Step.{method} (c := {cap(c)}) {member}",
                    "  · exact H.fresh_of_check (by decide)", "  · decide", "  ·",
                    f"    change BorrowGuard {before}_caps {cap(c)} {new_kind}"]
                self.lines += [line.replace(f"(by simp [{before}_caps])", "(by decide)")
                    for line in guard_proof(row["before"]["caps"], c, new_kind, before + "_caps").splitlines()[1:]]
            elif kind == "end":
                self.lines += [f"  exact H.Step.endLoan (c := {cap(c)}) {member} rfl (by decide)",
                    "    (H.free_of_check (by decide))"]
            elif kind == "drop":
                expr = f"⟨erase {c['name']} {before}.caps, H.put {before}.heap {c['name']} none⟩"
                self.lines += [f"  have primitive : H.Step {before} {literal} {expr} :=",
                    f"    H.Step.dropOwner (c := {cap(c)}) {member} rfl rfl rfl rfl",
                    "      (H.free_of_check (by decide))"]
                self.lines += self.target_equality(before, after, expr, row)
            else:
                data = next(data for root, data in row["before"]["heap"] if root == c["root"])
                access = "(H.access_of_check (by decide))"
                arguments = f"(c := {cap(c)}) (data := {_numbers(data)}) {access} rfl"
                if kind == "read":
                    self.lines += [f"  exact H.Step.readByte {arguments} rfl"]
                else:
                    expr = f"⟨{before}.caps, H.put {before}.heap {c['root']} (some ({_numbers(data)}.set {action['index']} {action['value']}))⟩"
                    self.lines += [f"  have primitive : H.Step {before} {literal} {expr} :=",
                        f"    H.Step.writeByte {arguments} (by decide) (by decide)"]
                    self.lines += self.target_equality(before, after, expr, row)
        self.steps.append({**row, "before_name": before, "after_name": after, "proof": theorem,
                           "action_lean": literal})
        self.shared["steps"][key] = theorem

    def checkpoint_permutation(self, accepted, actual, renamed, physical):
        # Match full capability values, retaining each occurrence exactly once.
        require(len(actual) == len(renamed) == len(physical), "checkpoint permutation arity differs")
        unused, order = list(range(len(actual))), []
        for value in physical:
            match = next((i for i in unused if renamed[i] == value), None)
            require(match is not None, "checkpoint permutation lost a full capability")
            unused.remove(match); order.append(match)
        require(not unused, "checkpoint permutation omitted a capability")
        shapes = self.shared.setdefault("permutation_shapes", {})
        key = (accepted, canonical(actual), tuple(order))
        if key not in shapes:
            name = "checkpoint_permutation_shape_" + str(len(shapes))
            shapes[key] = name
            target = "[" + ", ".join("(rename names " + cap(actual[i]) + ")" for i in order) + "]"
            self.lines += [f"theorem {name} (names : Nat → Nat) :",
                f"    ({accepted}.map (rename names)).Perm {target} :=",
                "  " + _permutation_term(actual, order)]
        return shapes[key]

    def checkpoint(self, snapshot_index, block, position, event):
        snap = self.observation["snapshots"][snapshot_index]
        physical = self.state(witness.project(snap))
        current = next(f for f in snap["frames"] if f["frame"] == 0)
        names = {block["caller_names"][n]: value for n, value in current["environment"].items()}
        actual = block["caller_checkpoints"][position]["actual"]
        require(set(names) == {c["name"] for c in actual} and len(set(names.values())) == len(names),
                "accepted root checkpoint does not bijectively name the physical live resources")
        renamed = [{**c, "name": names[c["name"]], "root": names[c["root"]],
                    "parent": None if c["parent"] is None else names[c["parent"]]} for c in actual]
        require(sorted(renamed, key=lambda c: c["name"]) == sorted(witness.project(snap)["caps"], key=lambda c: c["name"]),
                "accepted root checkpoint differs from actual physical permissions/parents")
        ordinal = self.source["resource_trace"]["blocks"].index(block)
        accepted = f"HiaActualCallCfgBorrowTrace.O{ordinal}_{position}"
        signature = (accepted, canonical(witness.project(snap)["caps"]))
        old = next((row for row in self.checkpoints if row["signature"] == signature), None)
        if old is not None:
            old["observed_anchors"].append({"event": event, "snapshot": snapshot_index})
            return
        if signature in self.shared["checkpoints"]:
            old = self.shared["checkpoints"][signature]
            self.checkpoints.append({**old, "physical": physical, "observed_anchors": [{"event": event, "snapshot": snapshot_index}]})
            return
        name = self.stem + "_checkpoint_" + str(len(self.checkpoints))
        expression, injection = "n", "equal"
        swaps = extending_swaps(names)
        for a, b in swaps:
            expression = f"HiaActualCallCfgBorrowTrace.swapName {a} {b} ({expression})"
        for a, b in reversed(swaps):
            injection = f"(HiaActualCallCfgBorrowTrace.swapName_injective {a} {b} _ _ {injection})"
        self.lines += [f"def {name}_names : Nat → Nat := fun n => {expression}",
            f"theorem {name}_injective : Injective {name}_names := by",
            "  intro a b equal", f"  exact {injection}"]
        shape = self.checkpoint_permutation(accepted, actual, renamed, witness.project(snap)["caps"])
        checked_permutation = f"{shape} {name}_names"
        permutation = checked_permutation
        if any(position in (c["caller_operation"], c["caller_operation"] + 1) for c in block["contexts"]):
            # Call Bound witnesses reuse this exact checked permutation.
            permutation = name + "_permutation"
            self.lines += [f"theorem {permutation} :",
                f"    ({accepted}.map (rename {name}_names)).Perm {physical}.caps := {checked_permutation}"]
        self.lines += [
            f"theorem {name} : H.Checkpoint {accepted} {physical}.caps := by",
            f"  exact ⟨{name}_names, {name}_injective, {permutation}⟩"]
        record = {"proof": name, "accepted": accepted, "physical": physical, "signature": signature,
            "observed_anchors": [{"event": event, "snapshot": snapshot_index}],
            "name_map": sorted(names.items()), "renaming_swaps": swaps}
        self.checkpoints.append(record); self.shared["checkpoints"][signature] = record

    def call_binding(self, row, index):
        vm = self.observation["original_scalar_observation"]
        child = next(f for f in vm["frames"] if f["call_event"] == row["event"])
        entry = next(e for e in vm["events"] if e["frame"] == child["id"] and e["role"] == "entry")
        entry_snapshot = self.observation["tick_snapshots"][entry["index"]]
        incoming = next(f for f in self.observation["snapshots"][entry_snapshot]["frames"] if f["frame"] == child["id"])["arguments"]
        returned = next(r for r in self.observation["returns"] if r["frame"] == child["id"])
        fn = next(f for f in json.loads(self.source["resource_trace"]["canonical_core_text"])["functions"]
                  if f["name"] == child["function"])
        contracts = [{"result_slot": i, "origin_slot": next(j for j, p in enumerate(fn["params"]) if p["name"] == origin),
                      "mutable": typ == "mutbuf"} for i, (typ, origin) in enumerate(zip(fn["returns"], fn["return_loans"], strict=True))
                     if typ in {"readbuf", "mutbuf"}]
        require(contracts, "selected observed call has no returned-loan contract")
        name = self.stem + "_call_" + str(index)
        state = self.state(witness.project(self.observation["snapshots"][row["after"]]))
        caps = witness.project(self.observation["snapshots"][row["after"]])["caps"]
        self.lines += [f"def {name}_caller_arguments : List H.Datum := {_data(row['arguments'])}",
            f"def {name}_callee_arguments : List H.Datum := {_data(incoming)}",
            f"def {name}_callee_returns : List H.Datum := {_data(returned['values'])}",
            f"def {name}_caller_results : List H.Datum := {_data(row['results'])}",
            f"def {name}_contracts : List H.ReturnContract := [" + ", ".join(
                f"⟨{c['result_slot']}, {c['origin_slot']}, {str(c['mutable']).lower()}⟩" for c in contracts) + "]",
            f"theorem {name}_arguments : {name}_caller_arguments = {name}_callee_arguments := rfl",
            f"theorem {name}_results : {name}_callee_returns = {name}_caller_results := rfl",
            f"theorem {name}_loans : H.CallReturns {name}_callee_arguments {name}_caller_results {state}.caps {name}_contracts := by",
            "  intro contract member", f"  simp only [{name}_contracts, List.mem_cons, List.mem_nil_iff, or_false] at member",
            "  rcases member with " + " | ".join("rfl" for _ in contracts)]
        for contract in contracts:
            parent = incoming[contract["origin_slot"]]["resource"]
            result = row["results"][contract["result_slot"]]["resource"]
            p = next(c for c in caps if c["name"] == parent)
            c = next(c for c in caps if c["name"] == result)
            self.lines += [f"  · refine ⟨{parent}, {result}, rfl, rfl, ?_⟩",
                f"    exact ⟨{cap(p)}, by decide,",
                f"      {cap(c)}, by decide, rfl, rfl, rfl, rfl, by decide⟩"]
        self.call_bindings.append({"name": name, "event": row["event"], "callee_frame": child["id"],
            "entry_snapshot": entry_snapshot, "return_snapshot": returned["snapshot"], "caller_after": row["after"],
            "caller_arguments": row["arguments"], "callee_arguments": incoming,
            "callee_returns": returned["values"], "caller_results": row["results"], "contracts": contracts})

    def render(self):
        initial = self.state(self.checked["effects"][0]["before"])
        self.lines += [f"theorem {self.stem}_initial_safe : H.Safe {initial} := H.empty_safe"]
        for index, row in enumerate(self.checked["effects"]):
            self.effect(row, index)
        previous = self.stem + "_walk_0"
        actions = self.stem + "_actions_0"
        self.lines += [f"def {actions} : List H.Action := []"]
        self.lines += [f"theorem {previous} : H.Walk {initial} [] {initial} := H.Walk.refl _"]
        for index, row in enumerate(self.steps):
            next_proof = self.stem + "_walk_" + str(index + 1)
            next_actions = self.stem + "_actions_" + str(index + 1)
            self.lines += [f"def {next_actions} : List H.Action := {actions} ++ [{row['action_lean']}]",
                           f"theorem {next_proof} : H.Walk {initial} {next_actions} {row['after_name']} :=",
                           f"  H.Walk.next {previous} {row['proof']}"]
            previous, actions = next_proof, next_actions
        self.lines += [f"theorem {self.stem}_heap_safe : H.Safe {self.steps[-1]['after_name']} :=",
            f"  H.walk_safe {previous} {self.stem}_initial_safe",
            f"theorem {self.stem}_resource_trace : HiaCapabilityBorrow.Trace {initial}.caps {self.steps[-1]['after_name']}.caps :=",
            f"  H.walk_resource_trace {previous}"]
        blocks = {b["id"]: b for b in self.source["resource_trace"]["blocks"]}
        vm = self.observation["original_scalar_observation"]
        operations = {r["event"]: r for r in self.observation["effects"] + self.observation["calls"] if r.get("kind") != "forwarded_return"}
        for event in vm["events"]:
            if event["frame"] != 0 or event["role"] == "entry":
                continue
            block = blocks[event["block"]]
            position = event["operation"] if event["role"] == "operation" else len(block["caller_checkpoints"]) - 1
            self.checkpoint(self.observation["tick_snapshots"][event["index"]], block, position, event["index"])
            if event["role"] == "operation":
                self.checkpoint(operations[event["index"]]["after"], block, position + 1, event["index"])
        for index, call in enumerate(self.observation["calls"]):
            self.call_binding(call, index)
        return {"index": self.index, "actual_steps": self.checked["original_steps"],
                "physical_objects": self.checked["physical_objects"], "forwarded_returns": self.checked["forwarded_returns"],
                "states": self.states, "effects": self.steps, "checkpoints": self.checkpoints,
                "call_bindings": self.call_bindings,
                "walk_proof": previous, "original_observation": identity(canonical(self.observation).encode())}

def _checked_group(lines, name, group):
    """Keep the original right-associated proposition with bounded syntax.

    Each named suffix unfolds to the same remaining claims in the same order.
    Only parser nesting is reduced; the original kernel checks every witness.
    """
    following = None
    if len(group) > 8:
        for offset in reversed(range(0, len(group), 8)):
            part = group[offset:offset + 8] + ([] if following is None else [following])
            claim, checked = name + "_claim_" + str(offset), name + "_checked_" + str(offset)
            lines += ["def " + claim + " : Prop := " + " ∧ ".join("(" + kind + ")" for kind, _ in part),
                      "theorem " + checked + " : " + claim + " :=",
                      "  " + (part[0][1] if len(part) == 1 else "⟨" + ", ".join(proof for _, proof in part) + "⟩")]
            following = claim, checked
        lines += ["theorem " + name + " : " + following[0] + " := " + following[1]]
    else:
        proposition = " ∧ ".join("(" + kind + ")" for kind, _ in group) or "True"
        proof = ("⟨" + ", ".join(value for _, value in group) + "⟩") if len(group) > 1 else group[0][1] if group else "True.intro"
        lines += [f"theorem {name} : {proposition} :=", "  " + proof]


def export(source, observations, *, complete_manifest=None):
    require(type(observations) is list and observations, "original physical observations are required")
    lines = [model_source(), "namespace HiaActualObservedHeap",
             "open HiaCapabilityRenaming HiaCapabilityLifecycle HiaCapabilityBorrow"]
    samples, shared = [], {"states": {}, "steps": {}, "checkpoints": {}}
    for index, observation in enumerate(observations):
        sample = _Sample(source, observation, index, shared); samples.append(sample.render()); lines += sample.lines
    groups = {name: [] for name in THEOREMS}
    for sample in samples:
        stem = "sample_" + str(sample["index"])
        first, last = sample["effects"][0]["before_name"], sample["effects"][-1]["after_name"]
        walk = f"H.Walk {first} {stem}_actions_{len(sample['effects'])} {last}"
        groups["observed_physical_walks"].append((walk, sample["walk_proof"]))
        groups["observed_heap_safety"].append((f"H.Safe {last}", stem + "_heap_safe"))
        for checkpoint in sample["checkpoints"]:
            groups["observed_checkpoint_bindings"].append((
                f"H.Checkpoint {checkpoint['accepted']} {checkpoint['physical']}.caps", checkpoint["proof"]))
        for call in sample["call_bindings"]:
            name = call["name"]
            state = next(s["name"] for s in sample["states"] if {k:v for k,v in s.items() if k != "name"}
                         == witness.project(observations[sample["index"]]["snapshots"][call["caller_after"]]))
            proposition = (f"{name}_caller_arguments = {name}_callee_arguments ∧ "
                f"{name}_callee_returns = {name}_caller_results ∧ H.CallReturns {name}_callee_arguments "
                f"{name}_caller_results {state}.caps {name}_contracts")
            groups["observed_call_boundaries"].append((proposition,
                f"⟨{name}_arguments, {name}_results, {name}_loans⟩"))
    if complete_manifest is not None:
        require(len(complete_manifest["samples"]) == len(samples), "same-run Complete sample inventory differs")
        groups["observed_same_run_complete_and_heap"] = []
        for sample, complete, observation in zip(samples, complete_manifest["samples"], observations, strict=True):
            require(complete["observation"] == identity(canonical(observation["original_scalar_observation"]).encode()),
                    "Complete and physical resource witnesses came from different actual VM runs")
            index = sample["index"]
            complete_type = ("HiaCountedMeteredControl.Complete HiaActualCountedLoopControl.observedMeteredProgram "
                f"{1 << 64} HiaObservedVmComplete.{complete['visits'][0]['before']} "
                f"HiaObservedVmComplete.{complete['visits'][-1]['after']} {complete['complete_cycles']} {complete['actual_ticks']}")
            walk_type, walk_proof = groups["observed_physical_walks"][index]
            groups["observed_same_run_complete_and_heap"].append((complete_type + " ∧ " + walk_type,
                f"⟨HiaObservedVmComplete.sample_{index}_complete, {walk_proof}⟩"))
    for name, group in sorted(groups.items()):
        _checked_group(lines, name, group)
    lines += ["end HiaActualObservedHeap"]
    for theorem in sorted(MODEL_THEOREMS):
        lines.append("#print axioms HiaObservedResourceHeap." + theorem)
    for theorem in sorted(groups):
        lines.append("#print axioms HiaActualObservedHeap." + theorem)
    proof = ("\n".join(lines) + "\n").replace("H.", "HiaObservedResourceHeap.")
    require(len(proof.encode()) <= 2 << 20, "physical heap proof exceeds the original two MiB bound")
    return proof, {"schema": "hepta.hia.observed-heap-bridge.v1", "source": source["source"],
        "model": identity((ROOT / MODEL_PATH).read_bytes()), "samples": samples,
        "finite_theorems": sorted(groups), "same_original_scalar_observations_as_complete": complete_manifest is not None,
        "general_evaluator_or_heap_refinement_proved": False,
        "closed_entry_external_origin_annotations_are_not_observed_vm_fields": True}

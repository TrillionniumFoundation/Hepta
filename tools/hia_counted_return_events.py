"""Bind actual forwarded returns to their existing events, contracts and Walk.

This finite certificate retains the ordinary VM observations. The existing
callee/caller boundary definitions and physical Step proofs are referenced,
not replaced by a second simulation of return or borrow semantics.
"""
from __future__ import annotations
from hashlib import sha256
import json

from tools.hia_capability_trace import ROOT, canonical, identity, require
from tools import hia_counted_observed_complete as complete
from tools import hia_counted_observed_heap as heap
from tools import hia_counted_memory_events as memory
from tools import hia_counted_resource_witness as witness

MODEL_PATH = "formal/selected/HiaObservedReturnedLoans.lean"
MODEL_SHA256 = "71906a58cbfe908e34f31a7dba10b83b24b927c6d8254006d79630b24cda4739"
WALK_MODEL_PATH = "formal/selected/HiaObservedMemoryWalk.lean"
WALK_MODEL_SHA256 = "711715fcc0bfb322f04855d3b82ef8c87684db113285f03faa786ba4d3c1c065"
WALK_MODEL_ORIGIN = {
    "repository": "TrillionniumFoundation/Hepta",
    "commit": "fbbb2655bda4938aefc83aaf2a0a459c9a8e6126",
    "blob": "698a7249ec0823ae75672d144ac47c295548478f",
    "path": WALK_MODEL_PATH,
}
MODEL_THEOREMS = frozenset({
    "replace_length", "replace_selected", "replace_other", "coupled_indices",
    "coupled_changes_selected", "coupled_preserves_other", "coupled_preserves_length",
    "coupled_after_prefix", "coupled_before_safe", "coupled_after_safe", "run_length",
    "run_member", "all_calls_append", "all_calls_member", "returned_effects_append",
    "every_returned_effect_coupled", "prefix_of_append_take",
})
WALK_MODEL_THEOREMS = frozenset({
    "take_succ_of_lookup", "take_append_at_length", "take_take_next", "prefix_of_next_take",
    "anchored_of_coupled", "anchored_of_prefix_equation", "all_anchored_append",
    "all_anchored_member", "every_memory_event_anchored", "anchored_before_safe",
    "anchored_after_safe",
})
THEOREMS = frozenset({"observed_returned_loans_coupled", "observed_complete_walk_memory_returns"})
SCHEMA = "hepta.hia.observed-returned-loan-coupling.v1"
FOLD_APPEND_LINES = (
    "theorem fold_append (before segment : List H.Action) :",
    "    segment.foldl (fun acc action => acc ++ [action]) before = before ++ segment := by",
    "  induction segment generalizing before with",
    "  | nil => exact (List.append_nil before).symm",
    "  | cons action rest ih =>",
    "      exact (ih (before ++ [action])).trans (List.append_assoc before [action] rest)",
)


def model_source():
    sources = []
    for path, expected, imported in (
        (WALK_MODEL_PATH, WALK_MODEL_SHA256, "HiaObservedMemoryEvents"),
        (MODEL_PATH, MODEL_SHA256, "HiaObservedMemoryWalk"),
    ):
        raw = (ROOT / path).read_bytes()
        require(sha256(raw).hexdigest() == expected, "reviewed returned-loan dependency changed: " + path)
        source = raw.decode()
        line = "import " + imported + "\n"
        require(source.count(line) == 1, "returned-loan dependency import changed")
        # The original memory layer already emitted this exact Walk model.
        if path == MODEL_PATH:
            sources.append(source.replace(line, ""))
    return "\n".join(sources)


def _qualified(proof):
    for short, full in (("R.", "HiaObservedReturnedLoans."), ("W.", "HiaObservedMemoryWalk."),
                        ("E.", "HiaObservedMemoryEvents."), ("H.", "HiaObservedResourceHeap.")):
        proof = proof.replace(short, full)
    return proof


class _ExistingChunks:
    """Lookup lemmas over the original, already emitted ordered definitions."""
    def __init__(self, lines, name, blocks):
        self.lines, self.name, self.values = lines, name, blocks
        self.blocks = [name + "_chunk_" + str(i) for i in range(len(blocks))]
        self.prefixes = [name + "_prefix_" + str(i) for i in range(len(blocks) + 1)]
        self.offsets, self.lookups = [0], {}
        for block in blocks:
            self.offsets.append(self.offsets[-1] + len(block))

    def at(self, index):
        require(type(index) is int and 0 <= index < self.offsets[-1], "return lookup outside original list")
        if index not in self.lookups:
            chunk = next(i for i in range(len(self.blocks)) if self.offsets[i] <= index < self.offsets[i + 1])
            local = index - self.offsets[chunk]
            proof = (f"E.lookup_append_right_of_length (before := {self.prefixes[chunk]}) "
                     f"(after := {self.blocks[chunk]}) (index := {local}) {self.prefixes[chunk]}_length rfl")
            for later in range(chunk + 1, len(self.blocks)):
                proof = f"E.lookup_append_left_of_some (after := {self.blocks[later]}) ({proof})"
            name = self.name + "_return_at_" + str(index)
            self.lines += [f"theorem {name} : {self.name}[{index}]? = some ({self.values[chunk][local]}) :=", "  " + proof]
            self.lookups[index] = name
        return self.lookups[index]


def _blocks(values, sizes):
    result, offset = [], 0
    for size in sizes:
        result.append(values[offset:offset + size]); offset += size
    require(offset == len(values), "return grouping omitted or added an original event")
    return result


class _Sample:
    def __init__(self, source, observation, physical, coupled, index):
        self.source, self.observation, self.physical, self.coupled = source, observation, physical, coupled
        self.index, self.stem = index, "sample_" + str(index)
        self.lines, self.calls, self.forwards = [], [], []
        self.vm = observation["original_scalar_observation"]
        self.functions = {f["name"]: f for f in json.loads(source["resource_trace"]["canonical_core_text"])["functions"]}
        self.initial = physical["effects"][0]["before_name"]
        self.actions = self.stem + "_actions_" + str(len(physical["effects"]))
        chunks = coupled["checked_list_composition"]
        self.events = _ExistingChunks(self.lines, self.stem + "_events", _blocks(
            [f"⟨{r['frame']}, {r['role_lean']}⟩" for r in coupled["events"]], chunks["event_chunks"]))
        self.anchors = _ExistingChunks(self.lines, self.stem + "_anchors", _blocks(
            [f"⟨{r['event']}, {r['frame']}, {r['phase_lean']}⟩" for r in coupled["anchors"]], chunks["physical_effect_chunks"]))
        self.action_chunks = _ExistingChunks(self.lines, self.stem + "_actions", _blocks(
            [r["action_lean"] for r in physical["effects"]], chunks["physical_effect_chunks"]))

    def prefixes(self):
        """Bind each original snoc prefix through short, named equalities.

        The imported generic prefix theorem is unchanged. Irreducibility is
        only a local elaboration hint: each original action definition is
        explicitly unfolded where it is used, with the ordinary kernel.
        """
        if not any(row["kind"] == "forwarded_return" for row in self.observation["effects"]):
            return
        total = len(self.physical["effects"])
        original = lambda i: self.stem + "_actions_" + str(i)
        length = lambda i: "r" + str(self.index) + "l" + str(i)
        prefix = lambda i: "r" + str(self.index) + "p" + str(i)
        selected = [0] + [i for i, row in enumerate(self.observation["effects"])
                          if row["kind"] == "forwarded_return"] + [total]
        selected = list(dict.fromkeys(selected))
        self.lines += ["attribute [local irreducible] " + " ".join(original(i) for i in selected),
            f"theorem {length(0)} : {original(0)}.length = 0 := by unfold {original(0)}; rfl"]
        for start, stop in zip(selected[:-1], selected[1:], strict=True):
            segment = f"r{self.index}s{start}"
            values = ", ".join(row["action_lean"] for row in self.physical["effects"][start:stop])
            self.lines += [f"def {segment} : List H.Action := [{values}]",
                f"theorem {segment}_eq : {original(stop)} = {original(start)} ++ {segment} := by",
                "  unfold " + " ".join(original(i) for i in reversed(range(start + 1, stop + 1))),
                f"  exact fold_append {original(start)} {segment}",
                f"theorem {length(stop)} : {original(stop)}.length = {stop} := by",
                f"  rw [{segment}_eq]; exact E.length_append_of_eq {length(start)} rfl"]
        self.lines += [f"theorem {prefix(total)} : {self.actions}.take {total} = {original(total)} := by",
            f"  rw [← {length(total)}]; exact List.take_length"]
        for start, stop in reversed(list(zip(selected[1:-1], selected[2:], strict=True))):
            self.lines += [f"theorem {prefix(start)} : {self.actions}.take {start} = {original(start)} :=",
                f"  R.prefix_of_append_take (suffix := r{self.index}s{start}) {length(start)} ({prefix(stop)}.trans r{self.index}s{start}_eq)"]

    def call(self, binding, ordinal):
        frame = binding["callee_frame"]
        returned = next(row for row in self.observation["returns"] if row["frame"] == frame)
        event = self.vm["events"][returned["event"]]
        fn = self.functions[self.vm["frames"][frame]["function"]]
        block_index = next(i for i, block in enumerate(fn["blocks"]) if block["id"] == event["block"])
        term = fn["blocks"][block_index]["term"]
        require(term["op"] == "ret" and event["frame"] == frame, "return site differs from accepted function return")
        snapshot = self.observation["snapshots"][self.observation["tick_snapshots"][returned["event"]]]
        environment = witness._full(next(row for row in snapshot["frames"] if row["frame"] == frame))
        initial_values = [environment[name] for name in term["values"]]
        rows = [(i, row) for i, row in enumerate(self.observation["effects"])
                if row["kind"] == "forwarded_return" and row["frame"] == frame]
        require(all(row["event"] == returned["event"] for _, row in rows), "forwarded return used another event")
        name, original = self.stem + "_returned_call_" + str(ordinal), binding["name"]
        actual_after = witness.project(self.observation["snapshots"][binding["caller_after"]])
        after_name = next(row["name"] for row in self.physical["states"]
                          if canonical({k: row[k] for k in ("caps", "heap")}) == canonical(actual_after))
        self.lines += [f"def {name}_site : R.Site :=",
            f"  ⟨{returned['event']}, {frame}, {block_index}, {len(fn['returns'])}, {original}_callee_arguments,",
            f"    {original}_contracts, {original}_callee_returns, {after_name}⟩"]
        source_lookup = self.events.at(returned["event"])
        forwards, before_values = [], initial_values
        for position, (effect, row) in enumerate(rows):
            contract = next(c for c in binding["contracts"] if c["result_slot"] == row["return_slot"])
            slot, origin, mutable = (contract[k] for k in ("result_slot", "origin_slot", "mutable"))
            require(fn["return_loans"][slot] == fn["params"][origin]["name"]
                    and mutable == (fn["returns"][slot] == "mutbuf"), "forwarded return contract changed")
            parent, child = binding["callee_arguments"][origin]["resource"], row["resource"]
            require(row["return_values_before"] == before_values and before_values[slot] == {"resource": parent},
                    "forwarded return did not originate in the actual current result slot")
            after_values = rows[position + 1][1]["return_values_before"] if position + 1 < len(rows) else returned["values"]
            replaced = list(before_values); replaced[slot] = {"resource": child}
            require(after_values == replaced and returned["values"][slot] == {"resource": child},
                    "forwarded return changed another result slot or lost its actual child")
            physical = self.physical["effects"][effect]
            require(physical["action"] == {"kind": "borrow_mut" if mutable else "borrow_read", "source": parent, "name": child},
                    "forwarded return does not retain the original borrow action and permission")
            forward = name + "_forward_" + str(position)
            anchor_lookup, action_lookup = self.anchors.at(effect), self.action_chunks.at(effect)
            self.lines += [f"def {forward} : R.Forward :=",
                f"  ⟨{effect}, ⟨{slot}, {origin}, {str(mutable).lower()}⟩, {parent}, {child},",
                f"    {heap._data(before_values)}, {heap._data(after_values)}, {physical['before_name']}, {physical['after_name']}⟩",
                f"theorem {forward}_coupled : R.Coupled {self.initial} {self.stem}_events {self.stem}_anchors",
                f"    {self.actions} {name}_site {forward} := by",
                f"  refine ⟨{source_lookup}, {anchor_lookup}, by decide, rfl, rfl, rfl, rfl, rfl, ?_,",
                f"    {physical['proof']}, ?_⟩",
                f"  · change {self.actions}[{effect}]? = some (R.borrowAction {str(mutable).lower()} {parent} {child})",
                f"    rw [{self.stem}_actions_equal]; exact {action_lookup}.trans rfl",
                f"  · change H.Walk {self.initial} ({self.actions}.take {effect}) {physical['before_name']}",
                f"    rw [r{self.index}p{effect}]; exact {self.stem}_walk_{effect}"]
            record = {"name": forward, "coupled_proof": forward + "_coupled", "effect": effect,
                "event": returned["event"], "frame": frame, "contract": contract, "parent": parent, "child": child,
                "before_values": before_values, "after_values": after_values,
                "physical_step_proof": physical["proof"], "physical_prefix_proof": f"r{self.index}p{effect}",
                "before_snapshot": row["before"], "after_snapshot": row["after"]}
            forwards.append(record); self.forwards.append(record); before_values = after_values
        require(before_values == returned["values"], "return-value chain does not reach the existing callee return values")
        self.lines += [f"def {name} : R.Call := ⟨{name}_site, {heap._data(initial_values)}, [" +
                       ", ".join(row["name"] for row in forwards) + "]⟩"]
        run = "(R.Run.nil _)"
        for forward in reversed(forwards):
            run = "(R.Run.cons " + forward["coupled_proof"] + " " + run + ")"
        self.lines += [f"theorem {name}_valid : R.Call.Valid {self.initial} {self.stem}_events {self.stem}_anchors {self.actions} {name} := by",
            f"  refine ⟨{source_lookup}, rfl, {run}, ?_, by decide⟩",
            f"  change H.CallReturns {original}_callee_arguments {original}_callee_returns {after_name}.caps {original}_contracts",
            f"  rw [{original}_results]; exact {original}_loans"]
        self.calls.append({"name": name, "event": returned["event"], "frame": frame, "block": block_index,
            "arity": len(fn["returns"]), "initial_values": initial_values, "forwards": forwards,
            "existing_call_binding": original, "existing_result_equality": original + "_results",
            "existing_loan_contract_proof": original + "_loans", "valid_proof": name + "_valid"})

    def coverage(self):
        ids = memory._Chunks(self.lines, self.stem + "_returned_ids", "Nat", [
            [str(i) for i in range(start, stop) if self.observation["effects"][i]["kind"] == "forwarded_return"]
            for start, stop in zip(self.anchors.offsets[:-1], self.anchors.offsets[1:], strict=True)])
        prior = self.stem + "_returned_scan_0"
        self.lines += [f"theorem {prior} : R.returnedEffectsFrom 0 {self.anchors.prefixes[0]} = {ids.prefixes[0]} := rfl"]
        for i, block in enumerate(self.anchors.blocks):
            local, current = self.stem + "_returned_local_" + str(i), self.stem + "_returned_scan_" + str(i + 1)
            self.lines += [f"theorem {local} : R.returnedEffectsFrom {self.anchors.offsets[i]} {block} = {ids.blocks[i]} := rfl",
                f"theorem {current} : R.returnedEffectsFrom 0 {self.anchors.prefixes[i + 1]} = {ids.prefixes[i + 1]} :=",
                f"  (R.returned_effects_append {self.anchors.prefixes[i]}_length).trans (E.append_equal {prior} {local})"]
            prior = current
        self.lines += [f"def {self.stem}_returned_calls : List R.Call := [" + ", ".join(row["name"] for row in self.calls) + "]",
            f"theorem {self.stem}_returned_map : R.callEffects {self.stem}_returned_calls = {ids.name} := rfl",
            f"theorem {self.stem}_returned_covered : R.Covered {self.stem}_anchors {self.stem}_returned_calls :=",
            f"  {self.stem}_returned_map.trans {prior}.symm",
            f"theorem {self.stem}_returned_coupled : R.AllCalls {self.initial} {self.stem}_events {self.stem}_anchors {self.actions} {self.stem}_returned_calls :=",
            "  " + ("⟨" + ", ".join(row["valid_proof"] for row in self.calls) + ", True.intro⟩" if self.calls else "True.intro")]

    def render(self):
        self.prefixes()
        for ordinal, binding in enumerate(self.physical["call_bindings"]):
            self.call(binding, ordinal)
        expected = [i for i, row in enumerate(self.observation["effects"]) if row["kind"] == "forwarded_return"]
        require([row["effect"] for row in self.forwards] == expected,
                "returned-loan coupling omitted, reordered or duplicated an original physical construction")
        self.coverage()
        return {"index": self.index, "calls": self.calls, "forwarded_effects": expected,
            "all_original_effect_count": len(self.observation["effects"]),
            "original_event_count": len(self.vm["events"]), "original_memory_count": len(self.coupled["memory"]),
            "coverage_proof": self.stem + "_returned_covered", "all_coupled_proof": self.stem + "_returned_coupled",
            "original_observation": identity(canonical(self.observation).encode())}


def export(source, observations, complete_manifest, heap_manifest, memory_manifest):
    require(type(observations) is list and len(observations) == 4,
            "all four original observations remain mandatory for returned-loan coupling")
    regenerated = memory.export(source, observations, complete_manifest, heap_manifest)[1]
    require(canonical(regenerated) == canonical(memory_manifest), "returned-loan memory input manifest changed")
    lines = list(FOLD_APPEND_LINES)
    samples, groups = [], {name: [] for name in THEOREMS}
    for i, (observed, scalar, physical, coupled) in enumerate(zip(
            observations, complete_manifest["samples"], heap_manifest["samples"], memory_manifest["samples"], strict=True)):
        sample = _Sample(source, observed, physical, coupled, i)
        samples.append(sample.render()); lines += sample.lines
        stem = sample.stem
        proposition = (f"R.Covered {stem}_anchors {stem}_returned_calls ∧ "
            f"R.AllCalls {sample.initial} {stem}_events {stem}_anchors {sample.actions} {stem}_returned_calls")
        evidence = f"⟨{stem}_returned_covered, {stem}_returned_coupled⟩"
        groups["observed_returned_loans_coupled"].append((proposition, evidence))
        complete_prop = ("HiaCountedMeteredControl.Complete HiaActualCountedLoopControl.observedMeteredProgram "
            f"{1 << 64} HiaObservedVmComplete.{scalar['visits'][0]['before']} "
            f"HiaObservedVmComplete.{scalar['visits'][-1]['after']} {scalar['complete_cycles']} {scalar['actual_ticks']}")
        same = (complete_prop + f" ∧ H.Walk {sample.initial} {sample.actions} {physical['effects'][-1]['after_name']} ∧ "
            f"{stem}_events.length = {scalar['actual_ticks']} ∧ E.TraceAligned {stem}_events {stem}_anchors {sample.actions} ∧ "
            f"E.Covered {stem}_events {stem}_memory ∧ E.AllCoupled {1 << 64} {stem}_events {stem}_anchors {sample.actions} {stem}_memory ∧ "
            + proposition)
        groups["observed_complete_walk_memory_returns"].append((same,
            f"⟨HiaObservedVmComplete.{stem}_complete, {physical['walk_proof']}, {stem}_event_count, {stem}_trace_aligned, "
            f"{stem}_memory_covered, {stem}_memory_coupled, {stem}_returned_covered, {stem}_returned_coupled⟩"))
    for name, group in sorted(groups.items()):
        lines += ["theorem " + name + " : " + " ∧ ".join("(" + kind + ")" for kind, _ in group) + " :=",
            "  ⟨" + ", ".join(proof for _, proof in group) + "⟩"]
    proof = "\n".join([model_source(), "namespace HiaActualReturnedLoans",
        "open HiaActualObservedHeap HiaActualMemoryEvents", *lines, "end HiaActualReturnedLoans"]) + "\n"
    for namespace, names in (("HiaObservedReturnedLoans", MODEL_THEOREMS), ("HiaActualReturnedLoans", THEOREMS)):
        proof += "\n".join("#print axioms " + namespace + "." + name for name in sorted(names)) + "\n"
    proof = _qualified(proof)
    require(len(proof.encode()) <= 2 << 20, "returned-loan proof exceeds original proof byte budget")
    manifest = {"schema": SCHEMA, "source": source["source"], "model": identity((ROOT / MODEL_PATH).read_bytes()),
        "physical_prefix_model": identity((ROOT / WALK_MODEL_PATH).read_bytes()) | {"origin": WALK_MODEL_ORIGIN},
        "samples": samples, "finite_theorems": sorted(THEOREMS), "kernel_checked": False,
        "all_original_returned_effects_covered": True, "existing_call_arguments_results_and_contracts_used": True,
        "return_value_updates_sequential_and_single_slot": True, "no_new_ticks_or_physical_actions": True,
        "general_evaluator_or_checker_refinement_proved": False, "native_execution_or_abi_refinement_proved": False,
        "receipt_authorizes_execution": False}
    require(len(canonical(manifest).encode()) <= 8 << 20, "returned-loan manifest exceeds original observation bound")
    return proof, manifest

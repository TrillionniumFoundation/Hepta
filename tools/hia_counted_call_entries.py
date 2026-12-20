"""Bind original call-entry events to the same Bound.before whole-State prefix.

The event table, anchors, actions, call inventory and all prior proofs are reused.
Python selects witnesses; the kernel checks event/frame/partition/State equalities.
"""
from __future__ import annotations
from hashlib import sha256

from tools.hia_capability_trace import ROOT, canonical, identity, require
from tools import hia_counted_call_bindings as bindings
from tools import hia_counted_memory_events as memory
from tools import hia_counted_resource_witness as witness

MODEL_PATH = "formal/selected/HiaObservedCallEntries.lean"
MODEL_SHA256 = "b0584856d08d6622c33cc6a84e8c321234fb61127c778fe2f9201d5fb8ae35db"
MODEL_THEOREMS = frozenset({"entry_nil", "entry_cons", "entry_before_endpoint"})
THEOREMS = frozenset({"observed_bound_call_entries"})
SCHEMA = "hepta.hia.observed-call-entry-prefixes.v1"

ENTRY_SYNTAX = """macro "hia_entry " s:num c:num e:num k:num f:num p:num : command => do
  let x := toString s.getNat
  let y := toString c.getNat
  let stem := "sample_" ++ x
  let n (ns suffix : String) := Lean.mkIdent (Lean.Name.str (Lean.Name.mkSimple ns) (stem ++ suffix))
  let id := Lean.mkIdent ∘ Lean.Name.mkSimple
  let group := id ("e" ++ x)
  let length := id ("l" ++ x)
  let proof := id ("p" ++ x ++ "_" ++ y)
  let call := "_call_" ++ y
  let bound := n "HiaActualCallBindings" (call ++ "_resource_bound")
  let reflected := n "HiaActualReturnContracts" (call ++ "_contracts_reflected")
  let selected := n "HiaActualReturnedLoans" ("_returned_call_" ++ y)
  let r (tag : String) (i : Nat) := Lean.mkIdent (Lean.Name.str (Lean.Name.mkSimple "HiaActualReturnedLoans") ("r" ++ x ++ tag ++ toString i))
  let known := r "p" f.getNat
  let suffix := r "s" p.getNat
  let offset := Lean.Syntax.mkNumLit (toString (k.getNat - p.getNat))
  let before := n "HiaActualObservedHeap" ("_actions_" ++ toString k.getNat)
  let defs := (List.range (f.getNat - k.getNat)).reverse.toArray.map fun i =>
    n "HiaActualObservedHeap" ("_actions_" ++ toString (k.getNat + i + 1))
  let walk := n "HiaActualObservedHeap" ("_walk_" ++ toString k.getNat)
  `(theorem $proof {rest} : $group rest → $group ($selected :: rest) :=
    entry_cons (call := $selected) $e $k
      ⟨Eq.mpr (congrArg (fun n => $k ≤ n) $length) (by decide), by decide +kernel, by decide⟩ $reflected $bound
      ((HiaObservedReturnedLoans.prefix_of_append_take (before := $before) (suffix := List.drop $offset $suffix)
        (by decide +kernel) (Eq.trans $known (by unfold $[$defs:ident]*; simp only [List.append_assoc]; rfl))).symm) $walk)
"""


def model_source():
    raw = (ROOT / MODEL_PATH).read_bytes()
    require(sha256(raw).hexdigest() == MODEL_SHA256, "reviewed call-entry model changed")
    source = raw.decode()
    imported = "import HiaObservedCallBindings\n"
    require(source.count(imported) == 1, "call-entry dependency import changed")
    return source.replace(imported, "")


def sample(observation, physical, returned, binding):
    index, calls = physical["index"], []
    require(index == returned["index"] == binding["index"], "call-entry sample identities changed")
    require(len(physical["call_bindings"]) == len(returned["calls"]) == len(binding["calls"]),
            "original call-entry inventory changed")
    effects, vm = observation["effects"], observation["original_scalar_observation"]
    require(len(effects) == len(physical["effects"]), "original call-entry action inventory changed")
    for i, (effect, actual) in enumerate(zip(effects, physical["effects"], strict=True)):
        require(effect["before"] == actual["before_snapshot"] and effect["after"] == actual["after_snapshot"]
                and effect["event"] == actual["event"] and effect["frame"] == actual["frame"]
                and effect["before"] < effect["after"]
                and (i == 0 or effects[i - 1]["after"] <= effect["before"]),
                "call-entry action anchors or original snapshot order changed")
    for ordinal, (original, call, bound) in enumerate(zip(
            physical["call_bindings"], returned["calls"], binding["calls"], strict=True)):
        require(original["name"] == bound["existing_call_binding"] == call["existing_call_binding"]
                and call["name"] == bound["name"], "call-entry selected another original call")
        expected = "sample_" + str(index) + "_call_" + str(ordinal)
        require(original["name"] == expected and bound["binding_proof"] == expected + "_resource_bound"
                and bound["reflection_proof"] == expected + "_contracts_reflected",
                "call-entry syntax does not name the original binding proofs")
        event, frame = bound["event"], bound["callee_frame"]
        observed = [row for row in observation["calls"] if row["event"] == event and row["frame"] == 0]
        require(len(observed) == 1 and observed[0]["instruction"]["op"] == "call"
                and event == original["event"] and frame == original["callee_frame"] == call["frame"],
                "call-entry lost its original caller event or callee frame")
        child = [row for row in vm["frames"] if row["id"] == frame]
        require(len(child) == 1 and child[0]["call_event"] == event and child[0]["parent"] == 0
                and vm["events"][event]["frame"] == 0
                and vm["events"][event + 1]["role"] == "entry"
                and vm["events"][event + 1]["frame"] == frame
                and event + 1 < call["event"] == bound["returned_event"],
                "call-entry event is not the original callee entry before return")
        snapshot = bound["before_snapshot"]
        require(snapshot == observation["tick_snapshots"][event], "call-entry selected another caller snapshot")
        cut = sum(effect["after"] <= snapshot for effect in effects)
        require(cut == observed[0]["effect_start"] and 0 < cut < len(effects)
                and snapshot <= effects[cut]["before"],
                "caller snapshot does not delimit the original action prefix")
        require(all(effect["event"] < event for effect in effects[:cut])
                and all(event <= effect["event"] for effect in effects[cut:]),
                "call-entry event does not partition all original action anchors")
        projected = witness.project(observation["snapshots"][snapshot])
        require(projected == physical["effects"][cut - 1]["after"]
                and physical["effects"][cut - 1]["after_name"] == bound["before_state"],
                "Bound.before is not the complete original prefix State")
        require(call["forwards"] and all(cut <= row["effect"] for row in call["forwards"])
                and cut < bound["original_prefix_length"], "call-entry prefix is not before its return endpoint")
        first = call["forwards"][0]["effect"]
        prior = max([0] + [i for i in returned["forwarded_effects"] if i < first])
        require(prior <= cut < first, "call entry is not inside the original short return segment")
        calls.append({"name": call["name"], "event": event, "callee_entry_event": event + 1,
            "sample_index": index, "ordinal": ordinal, "first_forward": first, "segment_start": prior,
            "callee_frame": frame, "returned_event": call["event"], "cut": cut,
            "before_snapshot": snapshot, "before_state": bound["before_state"],
            "original_walk": "sample_" + str(index) + "_walk_" + str(cut),
            "reflection_proof": bound["reflection_proof"], "binding_proof": bound["binding_proof"],
            "original_binding": bound, "return_prefix": bound["original_prefix_length"],
            "existing_endpoint_proof": bound["existing_endpoint_proof"]})
    stem = "sample_" + str(index)
    proposition = (f"AllEntries {physical['effects'][0]['before_name']} {stem}_events {stem}_anchors "
                   f"{stem}_actions_{len(effects)} {stem}_returned_calls")
    return {"index": index, "calls": calls, "proposition": proposition,
        "original_action_count": len(effects), "original_event_count": len(vm["events"]),
        "forwarded_effects": returned["forwarded_effects"],
        "original_observation": identity(canonical(observation).encode())}


def entry_term(call):
    return (f"hia_entry {call['sample_index']} {call['ordinal']} {call['event']} {call['cut']} "
            f"{call['first_forward']} {call['segment_start']}")


def render(samples):
    header = [model_source(), "namespace HiaActualCallEntries",
        "open HiaObservedCallEntries HiaActualObservedHeap HiaActualReturnedLoans HiaActualMemoryEvents",
        "attribute [local irreducible] AllEntries"]
    header.append(ENTRY_SYNTAX)
    declarations, propositions, terms = [], [], []
    for row in samples:
        group = "e" + str(row["index"])
        relation, calls = row["proposition"].rsplit(" ", 1)
        declarations.append(f"abbrev {group} := {relation}")
        if row["calls"]:
            declarations.append(f"abbrev l{row['index']} := r{row['index']}l{row['original_action_count']}")
        declarations.extend(entry_term(call) for call in row["calls"])
        propositions.append(group + " " + calls)
        term = "entry_nil"
        for call in reversed(row["calls"]):
            term = f"p{call['sample_index']}_{call['ordinal']} ({term})"
        terms.append(term)
    lines = ["theorem observed_bound_call_entries : " + " ∧ ".join(propositions) + " :=",
        "  " + ("⟨" + ", ".join(terms) + "⟩" if len(terms) > 1 else terms[0])]
    body = memory._command_batches(header)
    for start in range(0, len(declarations), 12):
        body.extend(memory._command_batches(declarations[start:start + 12]))
    body += memory._command_batches(lines) + ["end HiaActualCallEntries"]
    for name in sorted(MODEL_THEOREMS):
        body.append("#print axioms HiaObservedCallEntries." + name)
    body.append("#print axioms HiaActualCallEntries.observed_bound_call_entries")
    return "\n".join(body) + "\n"


def export(source, observations, complete_manifest, heap_manifest, memory_manifest,
           returned_manifest, accepted_manifest, endpoint_manifest, binding_manifest):
    regenerated = bindings.export(source, observations, complete_manifest, heap_manifest, memory_manifest,
                                  returned_manifest, accepted_manifest, endpoint_manifest)[1]
    require(canonical(regenerated) == canonical(binding_manifest), "call-entry binding input manifest changed")
    samples = [sample(observation, physical, returned, binding) for observation, physical, returned, binding in
        zip(observations, heap_manifest["samples"], returned_manifest["samples"], binding_manifest["samples"], strict=True)]
    proof = render(samples)
    require(len(proof.encode()) <= 2 << 20, "call-entry append exceeds original proof byte budget")
    manifest = {"schema": SCHEMA, "source": source["source"], "model": identity((ROOT / MODEL_PATH).read_bytes()),
        "samples": samples, "finite_theorems": sorted(THEOREMS), "kernel_checked": False,
        "original_event_and_anchor_tables_retained": True, "original_complete_prefix_proofs_reused": True,
        "existing_kernel_list_composition_equalities_reused": True,
        "existing_return_prefix_and_short_segment_reused": True,
        "ordinary_per_call_constructor_declarations": True,
        "witness_syntax_expands_ordinary_checked_terms": True,
        "same_bound_before_whole_state_obligations_emitted": True,
        "call_event_callee_entry_frame_and_action_partition_obligations_emitted": True,
        "original_return_endpoint_order_obligations_emitted": True,
        "no_new_ticks_or_physical_actions": True, "general_checker_or_exporter_refinement_proved": False,
        "general_evaluator_or_abi_refinement_proved": False, "receipt_authorizes_execution": False}
    require(len(canonical(manifest).encode()) <= 8 << 20, "call-entry manifest exceeds original observation bound")
    return proof, manifest

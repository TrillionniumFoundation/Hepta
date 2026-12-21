"""Bind original call-entry events to the same Bound.before whole-State prefix.

The event table, anchors, actions, call inventory and all prior proofs are reused.
Python selects witnesses; the kernel checks event/frame/partition/State equalities.
The generic segment theorem consumes those same checked entry/return witnesses;
its induction is independent of the number of calls or loop iterations.
"""
from __future__ import annotations
from hashlib import sha256

from tools.hia_capability_trace import ROOT, canonical, identity, require
from tools import hia_counted_call_bindings as bindings
from tools import hia_counted_memory_events as memory
from tools import hia_counted_resource_witness as witness

MODEL_PATH = "formal/selected/HiaObservedCallEntries.lean"
MODEL_SHA256 = "123ecff8797424a8d3bffe331a33aa17482a643d684521f880e1a5c01b2f4fb8"
MODEL_THEOREMS = frozenset({"entry_nil", "entry_cons", "entry_before_endpoint",
    "walk_append", "cut_append", "walk_split", "walk_between_prefixes",
    "all_entries_member", "entry_return_segment", "every_call_segment",
    "partition_left", "partition_right", "located_parts", "partition_chunks"})
THEOREMS = frozenset({"observed_bound_call_entries", "observed_call_segments"})
SCHEMA = "hepta.hia.observed-call-entry-prefixes.v1"

def model_source():
    raw = (ROOT / MODEL_PATH).read_bytes()
    require(sha256(raw).hexdigest() == MODEL_SHA256, "reviewed call-entry model changed")
    source = raw.decode()
    for imported in ("import HiaObservedCallBindings\n", "import HiaObservedHeapDeterminism\n"):
        require(source.count(imported) == 1, "call-entry dependency import changed")
        source = source.replace(imported, "")
    return source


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


def _event_lookup(index, event, chunks):
    """Use the original memory layer's checked short-list lookup lemmas."""
    stem = "sample_" + str(index) + "_events"
    chunk, local = divmod(event, 32)
    require(0 <= chunk < chunks, "call-entry event lies outside original chunks")
    proof = f"({stem}_prefix_{chunk + 1}_lookup_right (index := {local}) rfl)"
    for later in range(chunk + 1, chunks):
        proof = f"({stem}_prefix_{later + 1}_lookup_left {proof})"
    return f"({stem}_lookup {proof})"


def location_terms(row):
    """Compose every original anchor, without reducing its long append prefix.

    The memory exporter groups by 32 original events. An ordinary equality
    binds these existing named chunks to the full original anchor list, and
    partition_chunks checks both sides of every call cut over all its members.
    No anchor literal, state, observation or admission obligation is replaced.
    """
    if not row["calls"]:
        return []
    index = row["index"]
    count = (row["original_event_count"] + 31) // 32
    stem = "sample_" + str(index)
    table = "a" + str(index)
    lines = [f"def {table} : List (List HiaObservedMemoryEvents.Anchor) := [" +
             ", ".join(f"{stem}_anchors_chunk_{i}" for i in range(count)) + "]",
             f"theorem {table}_eq : {stem}_anchors = {table}.flatten := by",
             f"  unfold {stem}_anchors " + " ".join(
                 f"{stem}_anchors_prefix_{i}" for i in reversed(range(count + 1))) + " " + table,
             "  simp only [List.flatten_cons, List.flatten_nil, List.append_assoc, List.nil_append, List.append_nil]",
             "attribute [local irreducible] " + " ".join(
                 f"{stem}_events_prefix_{i}" for i in range(count + 1))]
    for call in row["calls"]:
        ordinal, event, cut = (call[key] for key in ("ordinal", "event", "cut"))
        selected = f"{stem}_returned_call_{ordinal}"
        lines += [f"theorem q{index}_{ordinal} : Located {stem}_events {stem}_anchors {selected} {event} {cut} = true := by",
            f"  apply located_parts {_event_lookup(index, event, count)} {_event_lookup(index, event + 1, count)} (by decide)",
            f"  rw [{table}_eq]",
            f"  exact partition_chunks (event := {event}) (cut := {cut}) (by decide +kernel)"]
    return lines


def entry_term(call):
    index, ordinal, event, cut, first, prior = (call[key] for key in
        ("sample_index", "ordinal", "event", "cut", "first_forward", "segment_start"))
    stem = "sample_" + str(index)
    definitions = " ".join(stem + "_actions_" + str(i)
                           for i in reversed(range(cut + 1, first + 1)))
    selected = stem + "_returned_call_" + str(ordinal)
    length = f"r{index}l{prior}"
    for _ in range(cut - prior):
        length = f"(len_step {length} rfl)"
    return (f"theorem p{index}_{ordinal} {{rest}} : e{index} rest → e{index} ({selected} :: rest) :=\n"
        f"  entry_cons (call := {selected}) {event} {cut}\n"
        f"    ⟨Eq.mpr (congrArg (fun n => {cut} ≤ n) l{index}) (by decide), q{index}_{ordinal}, by decide⟩\n"
        f"    HiaActualReturnContracts.{stem}_call_{ordinal}_contracts_reflected\n"
        f"    HiaActualCallBindings.{stem}_call_{ordinal}_resource_bound\n"
        f"    ((HiaObservedReturnedLoans.prefix_of_append_take (before := {stem}_actions_{cut})\n"
        f"      (suffix := List.drop {cut - prior} r{index}s{prior}) {length}\n"
        f"      (Eq.trans r{index}p{first} (by unfold {definitions}; simp only [List.append_assoc]; rfl))).symm)\n"
        f"    {stem}_walk_{cut}")


def render(samples):
    header = [model_source(), "namespace HiaActualCallEntries",
        "open HiaObservedCallEntries HiaActualObservedHeap HiaActualReturnedLoans HiaActualMemoryEvents",
        "attribute [local irreducible] AllEntries"]
    if any(row["calls"] for row in samples):
        header.append("abbrev len_step := @HiaObservedMemoryEvents.length_append_of_eq HiaObservedResourceHeap.Action")
    declarations, propositions, terms = [], [], []
    segment_propositions, segment_terms = [], []
    for row in samples:
        group = "e" + str(row["index"])
        relation, calls = row["proposition"].rsplit(" ", 1)
        declarations.append(f"abbrev {group} := {relation}")
        if row["calls"]:
            declarations.append(f"abbrev l{row['index']} := r{row['index']}l{row['original_action_count']}")
        declarations.extend(location_terms(row))
        declarations.extend(entry_term(call) for call in row["calls"])
        propositions.append(group + " " + calls)
        term = "entry_nil"
        for call in reversed(row["calls"]):
            term = f"p{call['sample_index']}_{call['ordinal']} ({term})"
        entry_name = f"sample_{row['index']}_entries"
        declarations += [f"theorem {entry_name} : {group} {calls} :=", "  " + term]
        terms.append(entry_name)
        segment = row["proposition"].replace("AllEntries ", "EveryCallSegment ", 1)
        segment_name = f"sample_{row['index']}_call_segment"
        declarations += [f"theorem {segment_name} : {segment} :=",
            f"  every_call_segment HiaActualObservedHeap.sample_{row['index']}_initial_safe {entry_name}",
            f"    HiaActualReturnedLoans.sample_{row['index']}_returned_coupled",
            f"    HiaActualCallEndpoints.sample_{row['index']}_endpoints"]
        segment_propositions.append(segment)
        segment_terms.append(segment_name)
    lines = ["theorem observed_bound_call_entries : " + " ∧ ".join(propositions) + " :=",
        "  " + ("⟨" + ", ".join(terms) + "⟩" if len(terms) > 1 else terms[0])]
    lines += ["theorem observed_call_segments : " + " ∧ ".join(segment_propositions) + " :=",
        "  " + ("⟨" + ", ".join(segment_terms) + "⟩" if len(segment_terms) > 1 else segment_terms[0])]
    body = header + declarations + lines + ["end HiaActualCallEntries"]
    for name in sorted(MODEL_THEOREMS):
        body.append("#print axioms HiaObservedCallEntries." + name)
    for name in sorted(THEOREMS):
        body.append("#print axioms HiaActualCallEntries." + name)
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
        "ordinary_constructor_terms_emitted_directly": True,
        "same_bound_before_whole_state_obligations_emitted": True,
        "call_event_callee_entry_frame_and_action_partition_obligations_emitted": True,
        "original_return_endpoint_order_obligations_emitted": True,
        "generic_walk_segment_induction_applied_to_original_calls": True,
        "same_bound_state_to_return_exact_action_segment_emitted": True,
        "call_segment_safety_derived_from_original_safe_initial": True,
        "no_new_ticks_or_physical_actions": True, "general_checker_or_exporter_refinement_proved": False,
        "general_evaluator_or_abi_refinement_proved": False, "receipt_authorizes_execution": False}
    require(len(canonical(manifest).encode()) <= 8 << 20, "call-entry manifest exceeds original observation bound")
    return proof, manifest


"""Reflect original accepted return witnesses into physical contract slots.

The source-side ContextValid/ReturnsValid witnesses are the existing checker
trace declarations. Shared layouts retain scalar holes and formal positions;
actual equal resource arguments cannot identify two different formals.
"""
from __future__ import annotations
from hashlib import sha256
import json

from tools.hia_capability_trace import ROOT, canonical, identity, require
from tools import hia_counted_memory_events as memory
from tools import hia_counted_return_events as returned

MODEL_PATH = "formal/selected/HiaObservedReturnContracts.lean"
MODEL_SHA256 = "5be6525225b029722fc08340fe8ce307691b9875cbdcaed69a26b697f21551ee"
MODEL_THEOREMS = frozenset({"selected_member", "reflected_contract", "reflected_slots",
    "reflected_arity", "coupled_accepted_origin", "all_declared_member", "every_returned_effect_accepted"})
THEOREMS = frozenset({"observed_return_contracts_reflected", "observed_returned_effects_accepted"})
SCHEMA = "hepta.hia.accepted-return-contract-reflection.v1"
VIEWS = {"readbuf": 2, "mutbuf": 3}


def model_source():
    raw = (ROOT / MODEL_PATH).read_bytes()
    require(sha256(raw).hexdigest() == MODEL_SHA256, "reviewed accepted-return contract model changed")
    source = raw.decode()
    imported = "import HiaObservedReturnedLoans\n"
    require(source.count(imported) == 1, "accepted-return contract dependency import changed")
    return source.replace(imported, "")


def _qualified(proof):
    return proof.replace("D.", "HiaObservedReturnContracts.")


def _contract(contract):
    return f"⟨{contract['result_slot']}, {contract['origin_slot']}, {str(contract['mutable']).lower()}⟩"


class _Reflection:
    def __init__(self, source):
        self.source, self.trace = source, source["resource_trace"]
        self.functions = {fn["name"]: fn for fn in json.loads(self.trace["canonical_core_text"])["functions"]}
        self.lines, self.layouts = [], {}

    def layout(self, block_index, context_index):
        key = (block_index, context_index)
        if key in self.layouts:
            return self.layouts[key]
        context = self.trace["blocks"][block_index]["contexts"][context_index]
        fn = self.functions[context["callee"]]
        names = self.trace["callee_names"][context["callee"]]
        require(context["return_loans"] == fn["return_loans"], "accepted return origins differ from the original declaration")
        label = str(block_index) + "_" + str(context_index)
        original_context = "HiaActualCallCfgBorrowTrace.C" + label
        original_return = "HiaActualCallCfgBorrowTrace.E" + label
        name = "declared_" + label
        parameters, parameter_slots, binding_index = [], [], 0
        for param in fn["params"]:
            if param["type"] in VIEWS:
                require(binding_index < len(context["bindings"]), "accepted parameter binding omitted")
                binding = context["bindings"][binding_index]
                require(binding["formal"] == names[param["name"]] and binding["kind"] == VIEWS[param["type"]],
                        "accepted formal parameter order or permission changed")
                parameters.append(f"{original_context}.bindings[{binding_index}]?")
                parameter_slots.append(binding_index); binding_index += 1
            else:
                parameters.append("none"); parameter_slots.append(None)
        require(binding_index == len(context["bindings"]), "accepted parameter layout added a binding")
        results, result_slots, contracts, witnesses, result_index = [], [], [], [], 0
        for slot, kind in enumerate(fn["returns"]):
            if kind in VIEWS:
                require(result_index < len(context["returns"]), "accepted returned witness omitted")
                row = context["returns"][result_index]
                origin = fn["return_loans"][slot]
                require(row["slot"] == slot and row["formal"] == names[origin] and row["kind"] == VIEWS[kind],
                        "accepted return slot, origin or permission changed")
                origin_slot = next(i for i, p in enumerate(fn["params"]) if p["name"] == origin)
                results.append(f"{original_return}.returns[{result_index}]?")
                result_slots.append(result_index)
                contracts.append({"result_slot": slot, "origin_slot": origin_slot, "mutable": kind == "mutbuf"})
                witnesses.append("HiaActualCallCfgBorrowTrace.R" + label + "_" + str(result_index))
                result_index += 1
            else:
                results.append("none"); result_slots.append(None)
        require(result_index == len(context["returns"]) and contracts,
                "accepted returned layout added a witness or lacks its selected loans")
        self.lines += [f"def {name} : D.Layout :=",
            f"  ⟨{original_return}, [" + ", ".join(parameters) + "],",
            "    [" + ", ".join(results) + "], [" + ", ".join(_contract(c) for c in contracts) + "]⟩",
            f"theorem {name}_valid : D.Valid {name} := by",
            f"  refine ⟨{original_context}_valid, {original_return}_valid, rfl, rfl, rfl, ?_⟩",
            "  intro contract member",
            f"  simp only [{name}, List.mem_cons, List.mem_nil_iff, or_false] at member",
            "  rcases member with " + " | ".join("rfl" for _ in contracts)]
        self.lines += ["  · exact ⟨" + witness + ", rfl, rfl, rfl⟩" for witness in witnesses]
        record = {"name": name, "valid_proof": name + "_valid", "block_index": block_index,
            "context_index": context_index, "caller_operation": context["caller_operation"],
            "callee": context["callee"], "original_context": original_context,
            "original_returns": original_return, "original_witnesses": witnesses,
            "parameter_slots": parameter_slots, "result_slots": result_slots, "contracts": contracts}
        self.layouts[key] = record
        return record

    def sample(self, observation, physical, coupled):
        index, calls = physical["index"], []
        vm = observation["original_scalar_observation"]
        require(len(physical["call_bindings"]) == len(coupled["calls"]), "original call boundary inventory changed")
        for binding, call in zip(physical["call_bindings"], coupled["calls"], strict=True):
            event = vm["events"][binding["event"]]
            require(event["frame"] == 0 and event["role"] == "operation",
                    "accepted return reflection requires the original root call site")
            block_index = next(i for i, block in enumerate(self.trace["blocks"]) if block["id"] == event["block"])
            contexts = self.trace["blocks"][block_index]["contexts"]
            matches = [i for i, context in enumerate(contexts) if context["caller_operation"] == event["operation"]]
            require(len(matches) == 1, "actual call does not select one original accepted checker call")
            layout = self.layout(block_index, matches[0])
            require(vm["frames"][binding["callee_frame"]]["function"] == layout["callee"]
                    and call["existing_call_binding"] == binding["name"], "actual and accepted call identities differ")
            require(binding["contracts"] == layout["contracts"], "physical return contracts differ from accepted static origins")
            for slots, values in ((layout["parameter_slots"], binding["callee_arguments"]),
                                  (layout["result_slots"], binding["callee_returns"])):
                require([slot is not None for slot in slots] == ["resource" in value for value in values],
                        "original view/scalar call layout and actual slot shapes differ")
            original = "HiaActualObservedHeap." + binding["name"]
            proof = binding["name"] + "_contracts_reflected"
            self.lines += [f"theorem {proof} : D.Reflected {layout['name']}",
                f"    {original}_callee_arguments {original}_callee_returns {original}_contracts :=",
                f"  ⟨{layout['valid_proof']}, rfl, rfl, rfl⟩"]
            calls.append({"name": call["name"], "layout": layout["name"], "reflection_proof": proof,
                "original_call_binding": binding["name"], "event": binding["event"],
                "returned_event": call["event"], "frame": call["frame"], "contracts": binding["contracts"]})
        stem = "sample_" + str(index)
        existing = "HiaActualReturnedLoans." + stem
        declared, accepted = stem + "_contracts_declared", stem + "_contracts_accepted"
        self.lines += [f"theorem {declared} : D.AllDeclared {existing}_returned_calls :=",
            "  " + ("⟨" + ", ".join("⟨" + row["layout"] + ", " + row["reflection_proof"] + "⟩" for row in calls)
                    + ", True.intro⟩" if calls else "True.intro")]
        proposition = (f"D.AcceptedEffects HiaActualObservedHeap.{physical['effects'][0]['before_name']} "
            f"HiaActualMemoryEvents.{stem}_events HiaActualMemoryEvents.{stem}_anchors "
            f"HiaActualObservedHeap.{stem}_actions_{len(physical['effects'])} {existing}_returned_calls")
        self.lines += [f"theorem {accepted} : {proposition} :=",
            f"  D.every_returned_effect_accepted {existing}_returned_covered {existing}_returned_coupled {declared}"]
        return {"index": index, "calls": calls, "resource_return_slots": sum(len(c["contracts"]) for c in calls),
            "forwarded_effects": coupled["forwarded_effects"], "declared_proof": declared, "accepted_proof": accepted,
            "declared_proposition": f"D.AllDeclared {existing}_returned_calls", "accepted_proposition": proposition,
            "original_observation": identity(canonical(observation).encode())}


def render_lines(lines, theorems):
    proof = _qualified("\n".join([model_source(), "namespace HiaActualReturnContracts",
        *memory._command_batches(lines), "end HiaActualReturnContracts"])) + "\n"
    for namespace, names in (("HiaObservedReturnContracts", MODEL_THEOREMS),
                             ("HiaActualReturnContracts", theorems)):
        proof += "\n".join("#print axioms " + namespace + "." + name for name in sorted(names)) + "\n"
    return proof


def export(source, observations, complete_manifest, heap_manifest, memory_manifest, returned_manifest):
    regenerated = returned.export(source, observations, complete_manifest, heap_manifest, memory_manifest)[1]
    require(canonical(regenerated) == canonical(returned_manifest), "accepted-return coupling input manifest changed")
    reflection = _Reflection(source)
    samples = [reflection.sample(observation, physical, coupled) for observation, physical, coupled in
        zip(observations, heap_manifest["samples"], returned_manifest["samples"], strict=True)]
    for theorem, proposition, evidence in (("observed_return_contracts_reflected", "declared_proposition", "declared_proof"),
            ("observed_returned_effects_accepted", "accepted_proposition", "accepted_proof")):
        reflection.lines += ["theorem " + theorem + " : " + " ∧ ".join("(" + sample[proposition] + ")" for sample in samples) + " :=",
            "  ⟨" + ", ".join(sample[evidence] for sample in samples) + "⟩"]
    proof = render_lines(reflection.lines, THEOREMS)
    require(len(proof.encode()) <= 2 << 20, "accepted-return reflection exceeds original proof byte budget")
    manifest = {"schema": SCHEMA, "source": source["source"], "model": identity((ROOT / MODEL_PATH).read_bytes()),
        "layouts": list(reflection.layouts.values()), "samples": samples, "finite_theorems": sorted(THEOREMS),
        "kernel_checked": False, "existing_context_and_return_proofs_reused": True,
        "formal_parameter_and_return_slots_retained": True, "all_original_contracts_reflected": True,
        "equal_arguments_do_not_identify_formals": True, "no_new_ticks_or_physical_actions": True,
        "general_checker_or_exporter_refinement_proved": False, "general_evaluator_or_abi_refinement_proved": False,
        "generic_call_after_prefix_equality_proved": False, "receipt_authorizes_execution": False}
    require(len(canonical(manifest).encode()) <= 8 << 20, "accepted-return manifest exceeds original observation bound")
    return proof, manifest

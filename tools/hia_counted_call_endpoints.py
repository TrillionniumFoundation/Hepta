"""Connect each original caller-after State to its last forwarded action.

The accepted contract, call, event, action and physical Step witnesses remain
the previously emitted ones. The new endpoint equality includes heap bytes;
it adds neither a synthetic transition nor a new VM tick.
"""
from __future__ import annotations
from hashlib import sha256

from tools.hia_capability_trace import ROOT, canonical, identity, require
from tools import hia_counted_memory_events as memory
from tools import hia_counted_return_contracts as contracts
from tools import hia_counted_resource_witness as witness

MODEL_PATH = "formal/selected/HiaObservedCallEndpoints.lean"
MODEL_SHA256 = "2b00011e54972983c231db5f718bb0cbf77b4f4b99c2c2910ea32d16bbf1acf0"
MODEL_THEOREMS = frozenset({"endpoint_coupled", "endpoint_walk", "endpoint_safe", "endpoint_returns",
    "all_endpoints_member", "all_endpoints_append", "every_call_returns_at_prefix",
    "every_returned_effect_returns_at_prefix"})
THEOREMS = frozenset({"observed_call_return_endpoints", "observed_accepted_returns_at_prefix"})
SCHEMA = "hepta.hia.observed-call-return-endpoints.v1"


def model_source():
    raw = (ROOT / MODEL_PATH).read_bytes()
    require(sha256(raw).hexdigest() == MODEL_SHA256, "reviewed call-return endpoint model changed")
    source = raw.decode()
    imported = "import HiaObservedReturnedLoans\n"
    require(source.count(imported) == 1, "call-return endpoint dependency import changed")
    return source.replace(imported, "")


def _qualified(proof):
    return proof.replace("P.", "HiaObservedCallEndpoints.")


class _Endpoints:
    def __init__(self):
        self.lines = []

    def sample(self, observation, physical, returned, accepted):
        index, calls = physical["index"], []
        require(index == returned["index"] == accepted["index"], "original endpoint sample identities changed")
        require(len(physical["call_bindings"]) == len(returned["calls"]) == len(accepted["calls"]),
                "original endpoint call inventory changed")
        for binding, call, declaration in zip(physical["call_bindings"], returned["calls"], accepted["calls"], strict=True):
            require(binding["name"] == call["existing_call_binding"] == declaration["original_call_binding"]
                    and declaration["name"] == call["name"], "accepted endpoint selected another original call")
            require(call["forwards"], "selected endpoint requires an original forwarded return")
            last = call["forwards"][-1]
            effect = last["effect"]
            require(type(effect) is int and 0 <= effect < len(physical["effects"]),
                    "endpoint effect is not an original action index")
            selected, observed = physical["effects"][effect], observation["effects"][effect]
            require(selected["kind"] == observed["kind"] == "forwarded_return"
                    and selected["event"] == observed["event"] == call["event"] == last["event"]
                    and selected["frame"] == observed["frame"] == call["frame"] == last["frame"]
                    and selected["after_snapshot"] == observed["after"] == last["after_snapshot"],
                    "endpoint lost the last original forwarded return boundary")
            caller_after = binding["caller_after"]
            require(type(caller_after) is int and last["after_snapshot"] <= caller_after < len(observation["snapshots"]),
                    "caller-after snapshot precedes its forwarded return")
            actual = witness.project(observation["snapshots"][caller_after])
            forward_after = witness.project(observation["snapshots"][last["after_snapshot"]])
            require(canonical(actual) == canonical(forward_after) == canonical(selected["after"]),
                    "full caller return State differs from the last original forwarded action")
            require(not any(last["after_snapshot"] < row["after"] <= caller_after
                            for row in observation["effects"]),
                    "physical action intervenes before the original caller-after snapshot")
            name = call["name"] + "_endpoint"
            original = "HiaActualReturnedLoans." + call["name"]
            earlier = ["HiaActualReturnedLoans." + row["name"] for row in call["forwards"][:-1]]
            last_name = "HiaActualReturnedLoans." + last["name"]
            cut = effect + 1
            self.lines += [f"theorem {name} : P.Endpoint {original} {cut} :=",
                "  ⟨[" + ", ".join(earlier) + f"], {last_name}, rfl, rfl, rfl⟩"]
            calls.append({"name": call["name"], "endpoint_proof": name, "prefix_length": cut,
                "last_forward": last["name"], "last_effect": effect, "returned_event": call["event"],
                "frame": call["frame"], "forward_after_snapshot": last["after_snapshot"],
                "caller_after_snapshot": caller_after, "full_after_state": identity(canonical(actual).encode()),
                "physical_after_name": selected["after_name"], "existing_call_binding": binding["name"],
                "existing_result_equality": call["existing_result_equality"],
                "accepted_reflection_proof": declaration["reflection_proof"],
                "intervening_physical_actions": 0})
        stem = "sample_" + str(index)
        original = "HiaActualReturnedLoans." + stem
        all_endpoints, returns_at_prefix = stem + "_endpoints", stem + "_returns_at_prefix"
        initial = "HiaActualObservedHeap." + physical["effects"][0]["before_name"]
        actions = "HiaActualObservedHeap." + stem + "_actions_" + str(len(physical["effects"]))
        endpoint_proposition = f"P.AllEndpoints {original}_returned_calls"
        returns_proposition = f"P.EveryCallReturns {initial} {actions} {original}_returned_calls"
        self.lines += [f"theorem {all_endpoints} : {endpoint_proposition} :=",
            "  " + ("⟨" + ", ".join("⟨" + str(row["prefix_length"]) + ", " + row["endpoint_proof"] + "⟩"
                                     for row in calls) + ", True.intro⟩" if calls else "True.intro"),
            f"theorem {returns_at_prefix} : {returns_proposition} :=",
            f"  P.every_call_returns_at_prefix {original}_returned_coupled {all_endpoints}"]
        accepted_proposition = accepted["accepted_proposition"].replace("D.", "HiaObservedReturnContracts.")
        joined, joined_proposition = stem + "_accepted_returns_at_prefix", f"({accepted_proposition}) ∧ ({returns_proposition})"
        self.lines += [f"theorem {joined} : {joined_proposition} :=",
            f"  ⟨HiaActualReturnContracts.{accepted['accepted_proof']}, {returns_at_prefix}⟩"]
        return {"index": index, "calls": calls, "forwarded_effects": returned["forwarded_effects"],
            "resource_return_slots": accepted["resource_return_slots"],
            "endpoint_proof": all_endpoints, "endpoint_proposition": endpoint_proposition,
            "returns_at_prefix_proof": returns_at_prefix, "joined_proof": joined,
            "joined_proposition": joined_proposition, "original_observation": identity(canonical(observation).encode())}


def render_lines(lines, theorems):
    proof = _qualified("\n".join([model_source(), "namespace HiaActualCallEndpoints",
        *memory._command_batches(lines), "end HiaActualCallEndpoints"])) + "\n"
    for namespace, names in (("HiaObservedCallEndpoints", MODEL_THEOREMS),
                             ("HiaActualCallEndpoints", theorems)):
        proof += "\n".join("#print axioms " + namespace + "." + name for name in sorted(names)) + "\n"
    return proof


def export(source, observations, complete_manifest, heap_manifest, memory_manifest, returned_manifest, accepted_manifest):
    regenerated = contracts.export(source, observations, complete_manifest, heap_manifest, memory_manifest, returned_manifest)[1]
    require(canonical(regenerated) == canonical(accepted_manifest), "accepted endpoint input manifest changed")
    endpoint = _Endpoints()
    samples = [endpoint.sample(observation, physical, returned, accepted) for observation, physical, returned, accepted in
        zip(observations, heap_manifest["samples"], returned_manifest["samples"], accepted_manifest["samples"], strict=True)]
    for theorem, proposition, evidence in (("observed_call_return_endpoints", "endpoint_proposition", "endpoint_proof"),
            ("observed_accepted_returns_at_prefix", "joined_proposition", "joined_proof")):
        endpoint.lines += ["theorem " + theorem + " : " + " ∧ ".join("(" + sample[proposition] + ")" for sample in samples) + " :=",
            "  ⟨" + ", ".join(sample[evidence] for sample in samples) + "⟩"]
    proof = render_lines(endpoint.lines, THEOREMS)
    require(len(proof.encode()) <= 2 << 20, "call-return endpoint proof exceeds original byte budget")
    manifest = {"schema": SCHEMA, "source": source["source"], "model": identity((ROOT / MODEL_PATH).read_bytes()),
        "samples": samples, "finite_theorems": sorted(THEOREMS), "kernel_checked": False,
        "last_original_forwarded_action_selected": True, "full_state_equality_includes_heap": True,
        "all_original_calls_retained": True, "existing_call_returns_and_accepted_contracts_reused": True,
        "no_new_ticks_or_physical_actions": True, "selected_calls_require_nonempty_forwarded_returns": True,
        "general_checker_or_exporter_refinement_proved": False, "general_evaluator_or_abi_refinement_proved": False,
        "unconditional_generic_call_after_prefix_equality_proved": False, "receipt_authorizes_execution": False}
    require(len(canonical(manifest).encode()) <= 8 << 20, "call-return endpoint manifest exceeds original observation bound")
    return proof, manifest

"""Additional same-run physical heap/loan qualification inside the original gate."""
from __future__ import annotations

from tools.qualify_hia_capability_trace import lean_failure_message
from copy import deepcopy
import json
import re
import time

from hepta import hia_program_runtime as runtime
from tools.hia_capability_trace import ROOT, canonical, cap, require
from tools.hia_counted_call_cfg import capture, render
from tools import hia_counted_vm_observation as vm
from tools import hia_counted_observed_complete as complete
from tools import hia_counted_resource_observation as physical
from tools import hia_counted_observed_heap as heap
from tools import hia_counted_memory_events as memory
from tools import hia_lean_module_replay as modules
from tools import qualify_hia_memory_events as memory_controls
from tools import hia_counted_return_events as return_events
from tools import qualify_hia_return_events as return_controls
from tools import hia_counted_return_contracts as return_contracts
from tools import qualify_hia_return_contracts as contract_controls
from tools import hia_counted_call_endpoints as call_endpoints
from tools import qualify_hia_call_endpoints as endpoint_controls
from tools import hia_counted_call_bindings as call_bindings
from tools import qualify_hia_call_bindings as binding_controls
from tools import hia_counted_call_entries as call_entries
from tools import qualify_hia_call_entries as entry_controls
from tools.qualify_hia_observed_complete import SCALAR_RETURN_CASE

MODEL_SOURCES = (
    "formal/HiaCapabilityRenaming.lean", "formal/HiaCapabilityLifecycle.lean",
    "formal/HiaCapabilityBorrow.lean", "formal/HiaCapabilityCalls.lean", "formal/HiaCapabilityCallCfg.lean",
    "formal/selected/HiaCountedLoopControl.lean", "formal/selected/HiaCountedControlBindings.lean",
    "formal/selected/HiaCountedMeteredControl.lean", "formal/selected/HiaCountedObservedComplete.lean",
    heap.MODEL_PATH, memory.MODEL_PATH, memory.WALK_MODEL_PATH,
    memory.DETERMINISM_MODEL_PATH, memory.ENDPOINT_MODEL_PATH,
    return_events.MODEL_PATH, return_contracts.MODEL_PATH,
    call_endpoints.MODEL_PATH, call_bindings.MODEL_PATH, call_entries.MODEL_PATH,
)
PHYSICAL_REFUSAL_MODELS = (
    "HiaCapabilityRenaming", "HiaCapabilityLifecycle", "HiaCapabilityBorrow",
    "HiaCapabilityCalls", "HiaCapabilityCallCfg", "HiaCountedLoopControl",
    "HiaCountedControlBindings", "HiaCountedMeteredControl", "HiaObservedResourceHeap",
)
SOURCE_FILES = (*MODEL_SOURCES, "tools/hia_counted_resource_observation.py",
    "tools/hia_counted_resource_witness.py", "tools/hia_counted_observed_heap.py",
    "tools/qualify_hia_observed_heap.py", "tests/test_hia_counted_resource_observation.py",
    memory.MODEL_PATH, memory.WALK_MODEL_PATH, "tools/hia_counted_memory_events.py", "tools/qualify_hia_memory_events.py",
    "tests/test_hia_counted_memory_events.py", "tools/hia_lean_module_replay.py",
    "tests/test_hia_lean_module_replay.py",
    "tools/hia_counted_return_events.py", "tools/qualify_hia_return_events.py",
    "tests/test_hia_counted_return_events.py",
    "tools/hia_counted_return_contracts.py", "tools/qualify_hia_return_contracts.py",
    "tests/test_hia_counted_return_contracts.py",
    "tools/hia_counted_call_endpoints.py", "tools/qualify_hia_call_endpoints.py",
    "tests/test_hia_counted_call_endpoints.py",
    "tools/hia_counted_call_bindings.py", "tools/qualify_hia_call_bindings.py",
    "tests/test_hia_counted_call_bindings.py",
    "tools/hia_counted_call_entries.py", "tools/qualify_hia_call_entries.py",
    "tests/test_hia_counted_call_entries.py")

def _prefix(proof, name):
    lines = proof.splitlines()
    found = [i for i, line in enumerate(lines) if line.startswith("theorem " + name + " : ")]
    require(len(found) == 1, "physical refusal does not identify one declaration")
    start = found[0]
    stop = next(i for i in range(start + 1, len(lines))
                if lines[i].startswith(("theorem ", "def ", "end HiaActualObservedHeap")))
    return lines[:stop], start, stop

def negative_controls(proof, manifest):
    sample = manifest["samples"][0]
    effects = sample["effects"]
    controls = []
    for label, selected, changed in (
        ("changed-actual-read-byte", next(r for r in effects if r["action"]["kind"] == "read"), "byte"),
        ("changed-actual-store-byte", next(r for r in effects if r["action"]["kind"] == "write"), "byte"),
        ("omitted-post-ret-physical-loan", next(r for r in effects if r["kind"] == "forwarded_return"), "stutter")):
        lines, start, stop = _prefix(proof, selected["proof"])
        old_action = heap._action(selected["action"])
        altered = deepcopy(selected["action"])
        if changed == "byte":
            altered["value"] = (altered["value"] + 1) % 256
        else:
            altered = {"kind": "stutter"}
        new_action = heap._action(altered)
        require(lines[start].count(old_action) == 1, "physical action mutation site changed")
        lines[start] = lines[start].replace(old_action, new_action)
        controls.append((label, lines, start, stop, {"event": selected["event"], "original": selected["action"], "changed": altered}))

    # Keep two independent boundary observations equal while changing their
    # physical child; rejection must then come from the original origin rule.
    call = sample["call_bindings"][0]; name = call["name"]
    contract = call["contracts"][0]
    parent = call["callee_arguments"][contract["origin_slot"]]["resource"]
    child = call["caller_results"][contract["result_slot"]]["resource"]
    require(parent != child, "returned loan lacks a distinct actual child")
    state = next(r["after"] for r in effects if r["after_snapshot"] < call["caller_after"] and
                 r["after_snapshot"] == max(e["after_snapshot"] for e in effects if e["after_snapshot"] < call["caller_after"]))
    p = next(c for c in state["caps"] if c["name"] == parent)
    c = next(c for c in state["caps"] if c["name"] == child)
    lines, start, stop = _prefix(proof, name + "_loans")
    for suffix, old in (("callee_returns", call["callee_returns"]), ("caller_results", call["caller_results"])):
        new = deepcopy(old); new[contract["result_slot"]] = {"resource": parent}
        target = f"def {name}_{suffix} : List HiaObservedResourceHeap.Datum := {heap._data(old)}"
        replacement = f"def {name}_{suffix} : List HiaObservedResourceHeap.Datum := {heap._data(new)}"
        require(lines.count(target) == 1, "returned-loan value definition changed")
        lines = [replacement if line == target else line for line in lines]
    first_branch = next(i for i in range(start, stop) if lines[i].startswith(f"  · refine ⟨{parent}, {child},"))
    lines[first_branch] = lines[first_branch].replace(f"⟨{parent}, {child},", f"⟨{parent}, {parent},", 1)
    require(cap(c) in lines[first_branch + 2], "returned child witness changed")
    lines[first_branch + 2] = lines[first_branch + 2].replace(cap(c), cap(p), 1)
    controls.append(("changed-physical-return-origin", lines, start, stop,
                     {"event": call["event"], "parent": parent, "original_child": child, "changed_child": parent,
                      "caller_and_callee_values_changed_together": True}))

    # These negative operations retain actual bytes and the actual pre-state.
    # The sole failure is the original model's pre-state lifetime/access guard.
    after_call = next(r for r in effects if r["before_snapshot"] > call["caller_after"] and r["action"]["kind"] == "read")
    first_write = next(r for r in effects if r["action"]["kind"] == "write")
    for label, selected in (("suspended-parent-write", after_call), ("drop-owner-with-live-loan", first_write)):
        lines, start, _ = _prefix(proof, selected["proof"])
        lines = lines[:start]
        before, caps = selected["before_name"], selected["before"]["caps"]
        if label == "suspended-parent-write":
            owner = next(c for c in caps if c["name"] == parent)
            data = next(b for root, b in selected["before"]["heap"] if root == owner["root"])
            target = f"⟨{before}.caps, HiaObservedResourceHeap.put {before}.heap {owner['root']} (some ({heap._numbers(data)}.set 0 {data[0]}))⟩"
            declaration = [f"theorem refused_suspended_parent_write : HiaObservedResourceHeap.Step {before}",
                f"    (.writeByte {parent} 0 {data[0]}) {target} := by",
                f"  exact HiaObservedResourceHeap.Step.writeByte (c := {cap(owner)}) (data := {heap._numbers(data)})",
                f"    (by simp [Access, Childless, {before}, {before}_caps]) rfl (by decide) (by decide)"]
        else:
            owner = next(c for c in caps if c["kind"] == 0)
            target = f"⟨erase {owner['name']} {before}.caps, HiaObservedResourceHeap.put {before}.heap {owner['name']} none⟩"
            declaration = [f"theorem refused_live_owner_drop : HiaObservedResourceHeap.Step {before}",
                f"    (.dropOwner {owner['name']}) {target} := by",
                f"  exact HiaObservedResourceHeap.Step.dropOwner (c := {cap(owner)})",
                f"    (by simp [{before}, {before}_caps]) rfl rfl rfl rfl",
                f"    (by simp [Unreferenced, {before}, {before}_caps])"]
        lines += declaration; stop = len(lines)
        controls.append((label, lines, start, stop, {"event": selected["event"], "original_prestate_retained": True}))
    return [{"label": label, "source": "\n".join(lines) + "\nend HiaActualObservedHeap\n",
             "declaration_start": start + 1, "declaration_stop_exclusive": stop + 1, "mutation": mutation}
            for label, lines, start, stop, mutation in controls]

def _counted_resource_dag(raw, model_sources):
    """Keep the common capability trace before independent control and heap."""
    boundaries, dependencies = modules.resource_declaration_dag(
        raw, model_sources, "HiaObservedVmComplete")

    def position(token):
        require(raw.count(token) == 1, "one original counted declaration marker is required")
        return raw.index(token)

    common = position(b"namespace HiaActualCallCfgBorrowTrace\n")
    common_end = position(b"end HiaActualCallCfgBorrowTrace\n") + len(
        b"end HiaActualCallCfgBorrowTrace\n")
    cut = position(b"namespace HiaActualCountedLoopControl\n")
    observed = position(b"namespace HiaObservedVmCountedControl\n")
    complete_at = position(b"namespace HiaObservedVmComplete\n")
    heap_at = position(b"namespace HiaActualObservedHeap\n")
    bridge = position(b"theorem observed_same_run_complete_and_heap :")
    require(common < common_end <= cut < observed < complete_at < heap_at < bridge,
            "original counted shared/control/heap order differs")
    require(0 < cut < boundaries[1], "counted shared prefix must precede the first control unit")
    old_heap_index = boundaries.index(heap_at)
    require(dependencies[0] == [] and dependencies[old_heap_index] == [],
            "original control and heap roots differ")
    boundaries = [0, cut, *boundaries[1:]]
    dependencies = [[]] + [[dependency + 1 for dependency in row] for row in dependencies]
    dependencies[1] = [0]
    dependencies[old_heap_index + 1] = [0]
    plan = modules.plan_case(raw, model_sources, boundaries=boundaries)
    require(len(plan["units"][0]["after"]) == 1,
            "counted shared prefix must close its original namespace")
    controls = ("HiaActualCountedLoopControl", "HiaObservedVmCountedControl",
                "HiaObservedVmComplete")
    independent = [plan["units"][0]] + [
        unit for unit in plan["units"] if heap_at <= unit["start"] < bridge]
    for unit in independent:
        visible = modules._visible(unit["body"]).decode()
        restored = "".join(text for _, directives in unit["before"] for text in directives)
        require(all(name not in visible and name not in restored for name in controls),
                "shared prefix or heap references independent control declarations")
    prefix_names = re.findall(r"^namespace ([A-Za-z_][A-Za-z0-9_.]*)$",
                              modules._visible(plan["units"][0]["body"]).decode(), re.M)
    require(prefix_names == ["HiaActualCallCfgBorrowTrace"],
            "counted shared prefix contains another case namespace")
    modules.validate_dependencies(dependencies, len(plan["units"]))
    final = len(dependencies) - 1
    ancestors, pending = set(dependencies[final]), list(dependencies[final])
    while pending:
        for dependency in dependencies[pending.pop()]:
            if dependency not in ancestors:
                ancestors.add(dependency)
                pending.append(dependency)
    require(ancestors == set(range(final)),
            "final counted axiom audit must import every original unit")
    return _counted_memory_witness_dag(raw, model_sources, plan, dependencies)


def _counted_declaration_dependencies(plan, fixed_prefix):
    """Conservatively retain every earlier visible case-declaration reference."""
    visible = [modules._visible(unit["body"]).decode() for unit in plan["units"]]
    declaration = r"(?m)^(?:noncomputable )?(?:def|theorem|abbrev)\s+([A-Za-z_][A-Za-z_0-9']*)"
    owners = {}
    for index, text in enumerate(visible):
        require(re.search(r"(?m)^(?:structure|inductive|example)(?:\s|:)", text) is None,
                "counted witness organization requires explicit named scalar declarations")
        for name in re.findall(declaration, text):
            owners.setdefault(name, set()).add(index)
    dependencies, ancestors = [], []
    for index, (unit, text) in enumerate(zip(plan["units"], visible)):
        restored = "".join(line for _, directives in unit["before"] for line in directives)
        names = set(re.findall(r"[A-Za-z_][A-Za-z_0-9']*", text + restored))
        direct = {owner for name in names for owner in owners.get(name, ())
                  if owner < index}
        if index < len(fixed_prefix):
            direct.update(fixed_prefix[index])
        if index == len(plan["units"]) - 1:
            direct.update(range(index))
        complete = set(direct)
        for owner in direct:
            complete.update(ancestors[owner])
        reduced = set(direct)
        for owner in direct:
            reduced.difference_update(ancestors[owner])
        dependencies.append(sorted(reduced))
        ancestors.append(complete)
    modules.validate_dependencies(dependencies, len(plan["units"]))
    require(ancestors[-1] == set(range(len(plan["units"]) - 1)),
            "final counted axiom audit must retain every witness unit")
    return dependencies


def _counted_memory_witness_dag(raw, model_sources, original, dependencies):
    """Separate explicit witness families without rewriting any Lean declaration."""
    if b"namespace HiaActualReturnedLoans\n" not in raw:
        return [unit["start"] for unit in original["units"]] + [len(raw)], dependencies

    visible = modules._visible(b"".join(unit["body"] for unit in original["units"]))
    def position(token):
        require(visible.count(token) == 1, "one original counted witness marker is required")
        return visible.index(token)

    memory = position(b"namespace HiaActualMemoryEvents\n")
    returned = position(b"namespace HiaActualReturnedLoans\n")
    first = position(b"def sample_0_events_prefix_0 :")
    actions = position(b"theorem sample_0_action_length_0 :")
    samples = [int(value) for value in re.findall(
        rb"(?m)^theorem sample_([0-9]+)_action_length_0 :", visible[memory:returned])]
    require(samples == list(range(len(samples))) and len(samples) >= 2,
            "complete ordered counted sample families are required")
    sample = str(samples[-1]).encode()
    last_actions = position(b"theorem sample_" + sample + b"_action_length_0 :")
    aggregate = position(b"def sample_" + sample + b"_memory_prefix_0 :")
    occurrences = [match.start() for match in re.finditer(
        rb"(?m)^theorem sample_" + sample + rb"_events_at_[0-9]+ :", visible)
        if last_actions < match.start() < aggregate]
    require(len(occurrences) >= 3, "counted memory occurrence families are incomplete")
    middle = min(occurrences[2:], key=lambda point: abs(
        2 * point - occurrences[1] - aggregate))
    model = [item for item in original["models"] if item["name"] == "HiaObservedReturnedLoans"]
    require(len(model) == 1, "original returned-loan model is required")
    # The exact model body is masked; its following case namespace is a legal cut.
    suffix = returned
    join = position(b"theorem observed_complete_walk_memory_returns :")
    bridge = position(b"theorem observed_same_run_complete_and_heap :")
    prefix = [unit["start"] for unit in original["units"] if unit["start"] < bridge]
    boundaries = prefix + [bridge, first, actions, last_actions, occurrences[0],
                           occurrences[1], middle, aggregate, suffix, join, len(raw)]
    require(all(a < b for a, b in zip(boundaries, boundaries[1:])),
            "counted witness families are not in original source order")
    planned = modules.plan_case(raw, model_sources, boundaries=boundaries)
    require(planned["models"] == original["models"]
            and planned["queries"] == original["queries"]
            and planned["source_sha256"] == original["source_sha256"]
            and b"".join(raw[a:b] for a, b in zip(boundaries, boundaries[1:])) == raw,
            "counted witness organization changed original proof inventory")
    graph = _counted_declaration_dependencies(planned, dependencies[:len(prefix)])
    return boundaries, graph


def _check_counted_resource_case(kernel_modules, path):
    started = time.monotonic()
    with modules._case_planning():
        raw = path.read_bytes()
        boundaries, dependencies = _counted_resource_dag(raw, kernel_modules.model_sources)
        boundaries, dependencies = modules.refine_declaration_dag(
            raw, kernel_modules.model_sources, boundaries, dependencies)
        return kernel_modules.check_dag_case(
            path, boundaries=boundaries, dependencies=dependencies,
            case_started=started, expected_source=raw)


def qualify(lean, output, sources, retained, *, retain_bytes, retain_json, dependencies,
            overall_deadline, kernel_sha256, support):
    require(len(sources) == 2, "both original counted source cases remain mandatory")
    directory = output / "observed-heap"; directory.mkdir()
    all_sources = list(sources) + [capture(SCALAR_RETURN_CASE.read_bytes())]
    result = {"schema": "hepta.hia.observed-heap-qualification.v1", "cases": [], "negative_controls": [],
        "general_evaluator_refinement_proved": False, "general_heap_refinement_proved": False,
        "native_execution_or_abi_refinement_proved": False, "receipt_authorizes_execution": False}
    # Compile only the exact reviewed model sources in a new private directory.
    # Each complete finite source remains the denominator; its declarations
    # and original axiom queries share one deadline and one output allowance.
    models = [modules.Model((ROOT / name).stem, ROOT / name, modules.digest((ROOT / name).read_bytes()))
              for name in MODEL_SOURCES]
    kernel_modules = modules.DagColdModules(lean, directory / "kernel-modules", models,
        expected_kernel_sha256=kernel_sha256, support=support, overall_deadline=overall_deadline)
    result["cold_models"] = kernel_modules.cold_compile()
    original_observations, original_complete_manifests, original_entry_bases = [], [], []
    for index, source in enumerate(all_sources):
        label = "case_" + str(index) if index < 2 else "scalar_return"
        case = directory / label; case.mkdir()
        raw = source["raw_core_text"].encode()
        fn = next(f for f in json.loads(source["resource_trace"]["canonical_core_text"])["functions"]
                  if f["name"] == source["resource_trace"]["function"])
        require(all(p["type"] in {"usize", "u8"} for p in fn["params"]), "original sample argument domain differs")
        observations, facts = [], []
        for count in (0, 1, 3, 17):
            arguments = [19 if p["type"] == "u8" else 0 for p in fn["params"]]
            arguments[source["control"]["counter_argument_index"]] = count
            ticks = source["ticks"]["base"] + count * source["ticks"]["period"]
            ordinary = runtime.execute_program(raw, fn["name"], arguments, max_steps=ticks)
            observed = physical.observe(raw, source, arguments, max_steps=ticks)
            require(canonical(ordinary) == canonical(observed["original_scalar_observation"]["result"]),
                    "physical hook changed the ordinary public execution result")
            failures = []
            for observed_short in (False, True):
                try:
                    if observed_short:
                        physical.observe(raw, source, arguments, max_steps=ticks - 1)
                    else:
                        runtime.execute_program(raw, fn["name"], arguments, max_steps=ticks - 1)
                except runtime.HIAProgramBudgetExceeded as error:
                    failures.append(error.report)
                else:
                    raise ValueError("original one-tick-short physical run unexpectedly returned")
            require(canonical(failures[0]) == canonical(failures[1])
                    and failures[0]["status"] == "budget_exceeded" and failures[0]["error"]["code"] == "steps",
                    "physical observation obscured the original short-budget failure")
            observation = retain_json(case / ("actual-run-" + str(count) + ".json"), observed, retained)
            public = retain_json(case / ("ordinary-and-short-" + str(count) + ".json"),
                                 {"ordinary": ordinary, "ordinary_short": failures[0], "observed_short": failures[1]}, retained)
            observations.append(observed)
            facts.append({"input_count": count, "ticks": ticks, "observation": observation, "public_results": public})
        original_observations.append(observations)
        scalar = [row["original_scalar_observation"] for row in observations]
        scalar_proof, scalar_manifest = complete.export(source, scalar)
        physical_proof, physical_manifest = heap.export(source, observations, complete_manifest=scalar_manifest)
        memory_proof, memory_manifest = memory.export(source, observations, scalar_manifest, physical_manifest)
        return_proof, return_manifest = return_events.export(source, observations, scalar_manifest, physical_manifest, memory_manifest)
        contract_proof, contract_manifest = return_contracts.export(
            source, observations, scalar_manifest, physical_manifest, memory_manifest, return_manifest)
        endpoint_proof, endpoint_manifest = call_endpoints.export(
            source, observations, scalar_manifest, physical_manifest, memory_manifest, return_manifest, contract_manifest)
        binding_proof, binding_manifest = call_bindings.export(source, observations, scalar_manifest,
            physical_manifest, memory_manifest, return_manifest, contract_manifest, endpoint_manifest)
        entry_proof, entry_manifest = call_entries.export(source, observations, scalar_manifest,
            physical_manifest, memory_manifest, return_manifest, contract_manifest, endpoint_manifest, binding_manifest)
        original_complete_manifests.append(scalar_manifest)
        proof = (render(source) + "\n" + vm.render(source, scalar) + "\n" + scalar_proof + "\n"
                 + physical_proof + "\n" + memory_proof + "\n" + return_proof + "\n" + contract_proof
                 + "\n" + endpoint_proof + "\n" + binding_proof + "\n" + entry_proof)
        require(len(proof.encode()) <= 2 << 20, "same-run heap proof exceeds the original two MiB bound")
        original_entry_bases.append((proof, entry_manifest))
        path = case / "same-run-complete-and-heap.lean"
        proof_fact = retain_bytes(path, proof.encode(), retained)
        complete_fact = retain_json(case / "complete-bridge.json", scalar_manifest, retained)
        heap_fact = retain_json(case / "physical-bridge.json", physical_manifest, retained)
        memory_fact = retain_json(case / "memory-event-bridge.json", memory_manifest, retained)
        return_fact = retain_json(case / "returned-loan-bridge.json", return_manifest, retained)
        contract_fact = retain_json(case / "accepted-return-contract-bridge.json", contract_manifest, retained)
        endpoint_fact = retain_json(case / "call-return-endpoint-bridge.json", endpoint_manifest, retained)
        binding_fact = retain_json(case / "call-resource-binding-bridge.json", binding_manifest, retained)
        entry_fact = retain_json(case / "call-entry-prefix-bridge.json", entry_manifest, retained)
        start = time.monotonic(); process = _check_counted_resource_case(kernel_modules, path); elapsed = time.monotonic() - start
        process_fact = retain_json(case / "process.json", process, retained)
        require(not process["timed_out"],
                lean_failure_message(process, "same-run physical heap replay exhausted its shared case/whole-gate deadline: " + label))
        require(process["returncode"] == 0 and not process["timed_out"] and process["status"] == "PASS" and process.get("axiom_audit_complete", False), lean_failure_message(process, "same-run original kernel refused physical heap witness: " + label))
        log = process["stdout"] + process["stderr"]
        result["cases"].append({"label": label, "source": source["source"], "actual_runs": facts,
            "complete_bridge": complete_fact, "physical_bridge": heap_fact, "memory_event_bridge": memory_fact,
            "returned_loan_bridge": return_fact, "accepted_return_contract_bridge": contract_fact,
            "call_return_endpoint_bridge": endpoint_fact, "call_resource_binding_bridge": binding_fact,
            "call_entry_prefix_bridge": entry_fact, "proof": proof_fact,
            "process": process_fact, "kernel_seconds": elapsed,
            "resource_heap_model_theorems": dependencies(log, prefix="HiaObservedResourceHeap", expected=heap.MODEL_THEOREMS),
            "finite_physical_theorems": dependencies(log, prefix="HiaActualObservedHeap",
                expected=heap.THEOREMS | {"observed_same_run_complete_and_heap"}),
            "memory_event_model_theorems": dependencies(log, prefix="HiaObservedMemoryEvents", expected=memory.MODEL_THEOREMS),
            "memory_walk_model_theorems": dependencies(log, prefix="HiaObservedMemoryWalk", expected=memory.WALK_MODEL_THEOREMS),
            "heap_determinism_model_theorems": dependencies(log, prefix="HiaObservedHeapDeterminism", expected=memory.DETERMINISM_MODEL_THEOREMS),
            "memory_endpoint_model_theorems": dependencies(log, prefix="HiaObservedMemoryEndpoints", expected=memory.ENDPOINT_MODEL_THEOREMS),
            "finite_memory_coupling_theorems": dependencies(log, prefix="HiaActualMemoryEvents", expected=memory.THEOREMS),
            "physical_prefix_model_theorems": dependencies(log, prefix="HiaObservedMemoryWalk", expected=return_events.WALK_MODEL_THEOREMS),
            "returned_loan_model_theorems": dependencies(log, prefix="HiaObservedReturnedLoans", expected=return_events.MODEL_THEOREMS),
            "finite_returned_loan_coupling_theorems": dependencies(log, prefix="HiaActualReturnedLoans", expected=return_events.THEOREMS),
            "accepted_return_contract_model_theorems": dependencies(log, prefix="HiaObservedReturnContracts", expected=return_contracts.MODEL_THEOREMS),
            "finite_accepted_return_contract_theorems": dependencies(log, prefix="HiaActualReturnContracts", expected=return_contracts.THEOREMS),
            "call_return_endpoint_model_theorems": dependencies(log, prefix="HiaObservedCallEndpoints", expected=call_endpoints.MODEL_THEOREMS),
            "finite_call_return_endpoint_theorems": dependencies(log, prefix="HiaActualCallEndpoints", expected=call_endpoints.THEOREMS),
            "call_resource_binding_model_theorems": dependencies(log, prefix="HiaObservedCallBindings", expected=call_bindings.MODEL_THEOREMS),
            "finite_call_resource_binding_theorems": dependencies(log, prefix="HiaActualCallBindings", expected=call_bindings.THEOREMS),
            "call_entry_prefix_model_theorems": dependencies(log, prefix="HiaObservedCallEntries", expected=call_entries.MODEL_THEOREMS),
            "finite_call_entry_prefix_theorems": dependencies(log, prefix="HiaActualCallEntries", expected=call_entries.THEOREMS),
            "kernel_checked": True})
        retain_json(directory / "progress.json", result, retained)

    # A separately checked one-cycle basis isolates physical negative controls.
    # All twelve same-run positive samples above remain mandatory and unchanged.
    basis_added, basis_manifest = heap.export(all_sources[0], [original_observations[0][1]])
    basis = render(all_sources[0]) + "\n" + basis_added
    require(len(basis.encode()) <= 2 << 20, "physical refusal basis exceeds the original proof budget")
    path = directory / "physical-refusal-positive-basis.lean"
    basis_fact = retain_bytes(path, basis.encode(), retained)
    basis_bridge = retain_json(directory / "physical-refusal-positive-basis.json", basis_manifest, retained)
    process = kernel_modules.check_case(path, required_models=PHYSICAL_REFUSAL_MODELS, append_audit=True)
    process_fact = retain_json(directory / "physical-refusal-positive-basis-process.json", process, retained)
    require(process["returncode"] == 0 and not process["timed_out"] and process["status"] == "PASS" and process.get("axiom_audit_complete", False), lean_failure_message(process, "original kernel refused the physical negative-control positive basis"))
    log = process["stdout"] + process["stderr"]
    result["negative_control_positive_basis"] = {"proof": basis_fact, "bridge": basis_bridge, "process": process_fact,
        "model_theorems": dependencies(log, prefix="HiaObservedResourceHeap", expected=heap.MODEL_THEOREMS),
        "finite_theorems": dependencies(log, prefix="HiaActualObservedHeap", expected=heap.THEOREMS)}
    for control in negative_controls(basis, basis_manifest):
        require(len(control["source"].encode()) <= 2 << 20, "physical refusal exceeds the original proof byte budget")
        path = directory / (control["label"] + ".lean")
        proof_fact = retain_bytes(path, control["source"].encode(), retained)
        process = kernel_modules.check_case(path, required_models=PHYSICAL_REFUSAL_MODELS, append_audit=True)
        process_fact = retain_json(directory / (control["label"] + "-process.json"), process, retained)
        errors, locations = modules.original_module_refusal_lines(process, path.read_bytes())
        require(process["returncode"] not in (None, 0) and not process["timed_out"] and errors and all(
            control["declaration_start"] <= line < control["declaration_stop_exclusive"] for line in errors),
            lean_failure_message(process, "original kernel did not refuse the changed physical boundary: " + control["label"]))
        result["negative_controls"].append({k: v for k, v in control.items() if k != "source"} |
            {"proof": proof_fact, "process": process_fact, "observed_error_lines": errors,
              "replay_unit_error_locations": locations,
              "original_axiom_queries_checked": True,
             "original_kernel_rejected_at_changed_boundary": True,
             "complete_physical_positive_prefix_retained_through_changed_declaration": True})
        retain_json(directory / "progress.json", result, retained)
    result["memory_event_refusal_controls"] = memory_controls.qualify_negatives(
        lean, directory / "memory-refusals", all_sources[0], original_observations[0],
        original_complete_manifests[0], retained,
        retain_bytes=retain_bytes, retain_json=retain_json, dependencies=dependencies,
        overall_deadline=overall_deadline, kernel_modules=kernel_modules)
    result["returned_loan_refusal_controls"] = return_controls.qualify_negatives(
        lean, directory / "returned-loan-refusals", all_sources[0], original_observations[0],
        original_complete_manifests[0], retained,
        retain_bytes=retain_bytes, retain_json=retain_json, dependencies=dependencies,
        overall_deadline=overall_deadline, kernel_modules=kernel_modules)
    result["accepted_return_contract_refusal_controls"] = contract_controls.qualify_negatives(
        lean, directory / "accepted-return-contract-refusals", all_sources[0], original_observations[0],
        original_complete_manifests[0], retained,
        retain_bytes=retain_bytes, retain_json=retain_json, dependencies=dependencies,
        overall_deadline=overall_deadline, kernel_modules=kernel_modules)
    result["call_return_endpoint_refusal_controls"] = endpoint_controls.qualify_negatives(
        lean, directory / "call-return-endpoint-refusals", all_sources[0], original_observations[0],
        original_complete_manifests[0], retained,
        retain_bytes=retain_bytes, retain_json=retain_json, dependencies=dependencies,
        overall_deadline=overall_deadline, kernel_modules=kernel_modules)
    result["call_resource_binding_refusal_controls"] = binding_controls.qualify_negatives(
        lean, directory / "call-resource-binding-refusals", all_sources[0], original_observations[0],
        original_complete_manifests[0], retained,
        retain_bytes=retain_bytes, retain_json=retain_json, dependencies=dependencies,
        overall_deadline=overall_deadline, kernel_modules=kernel_modules)
    result["call_entry_prefix_refusal_controls"] = entry_controls.qualify_negatives(
        lean, directory / "call-entry-prefix-refusals", all_sources[0], original_observations[0],
        original_complete_manifests[0], retained, cross_call_basis=original_entry_bases[0],
        retain_bytes=retain_bytes, retain_json=retain_json, dependencies=dependencies,
        overall_deadline=overall_deadline, kernel_modules=kernel_modules,
        check_complete_case=lambda path: _check_counted_resource_case(kernel_modules, path))
    kernel_modules._unchanged()
    for path in sorted(kernel_modules.directory.rglob("*")):
        if path.is_file():
            retained[path] = path.read_bytes()
    require(time.monotonic() <= overall_deadline, "original whole counted gate deadline expired")
    result.update(finite_original_vm_bytes_and_loan_states_kernel_checked=True,
                  selected_resource_heap_walk_preservation_kernel_checked=True,
                  same_run_complete_and_observed_heap_kernel_checked=True,
                  actual_returned_loan_identities_kernel_checked=True,
                  caller_checker_checkpoints_injectively_match_actual_resources=True,
                  all_original_buffer_load_store_events_kernel_coupled=True,
                  every_memory_event_anchored_to_same_physical_walk=True,
                  every_memory_event_has_unique_physical_prefix_endpoints=True,
                  complete_scalar_slots_and_physical_walk_indices_kernel_coupled=True,
                  all_original_forwarded_return_constructions_kernel_coupled=True,
                  finite_accepted_return_contracts_kernel_reflected=True,
                  exact_original_return_prefixes_kernel_checked=True,
                  finite_accepted_parameter_and_result_resource_ids_kernel_bound=True,
                  finite_call_entry_events_action_cuts_and_whole_before_states_kernel_bound=True,
                  finite_call_entry_prefixes_before_original_return_endpoints_kernel_checked=True)
    return result

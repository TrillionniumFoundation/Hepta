"""Finite original nested-frame execution and exact original event costs.

The admitted program and recorded VM are unchanged. Every frame and event
is consumed once; calls retain their recursive bodies, scalar argument and
return bindings, and entry/return costs. Resources are opaque zero slots in
this scalar projection. Physical heap and static resource proofs require
separate explicit coupling and are not implied by these declarations.
"""
from __future__ import annotations

from hashlib import sha256
import json
import re

from tools.hia_capability_trace import ROOT, canonical, identity, require
from tools import hia_counted_control_bindings as bindings
from tools import hia_counted_observed_complete as complete
from tools.hia_counted_observed_complete import _natural as project_natural
from tools import hia_counted_vm_observation as vm
from tools import hia_nested_counted_metered_control as metered
from tools.hia_nested_counted_call_cfg import validate_source

MODULUS = complete.MODULUS
SCHEMA = "hepta.hia.nested-observed-complete.v1"
THEOREMS = frozenset({"observed_metered_completes", "observed_metered_executions",
                      "observed_metered_counts_and_ticks"})


class _Sample(complete._Sample):
    def callee(self, call, parent_before, parent_after, event):
        frame_id = self.children[event["index"]]
        require(frame_id not in self.used_frames, "an original nested frame was reused")
        self.used_frames.add(frame_id)
        lane, frame = self.lanes[frame_id], self.frames[frame_id]
        block = call["source_callee"]["blocks"][0]
        require(len(lane) == len(block["ops"]) + 2 and frame["function"] == call["callee"]
                and frame["parent"] == event["frame"] and frame["call_event"] == event["index"],
                "observed nested frame differs from its original call site")
        self.cover(lane[0], "callee_entry")
        result = self.block(lane[1:], block, call["body"], self.value(parent_before, 0), callee=True)
        entry = self.binding(parent_before, result["before"], call["arguments"], "call_arguments")
        self.cover(lane[-1], "callee_return")
        label = self.stem + "_event_" + str(event["index"])
        name = label + "_call"
        interval = self.states[parent_after]["event"] - event["index"]
        require(interval == 1 + 1 + result["ticks"] + 1,
                "nested call interval omitted original call/entry/body/return ticks")
        footprint = self.scalar_step({"kind": "other", "outputs": call["outputs"]},
                                     parent_before, parent_after, label)
        returned = label + "_returns"
        self.lines += [
            f"theorem {returned} : {bindings.naturals(call['outputs'])}.map {parent_after} =",
            f"    {bindings.naturals(call['returns'])}.map {result['after']} := by decide",
            f"theorem {name} : M.OpRun {MODULUS} ({metered.operation(call)})",
            f"    {parent_before} {parent_after} {interval} := by",
            f"  have callee : M.Run {MODULUS} ({metered.operations(call['body'])})",
            f"      (B.transfer {parent_before} {bindings.naturals(call['arguments'])})",
            f"      {result['after']} {result['ticks']} := by",
            f"    rw [← {entry}]", f"    exact {result['proof']}",
            f"  exact M.OpRun.call callee {footprint} {returned}",
        ]
        return name, {"frame": frame_id, "entry_event": lane[0]["index"],
                      "return_event": lane[-1]["index"], "body_events": [row["index"] for row in lane[1:-1]],
                      "argument_binding": entry, "return_binding": returned,
                      "body_proof": result["proof"], "body_ticks": result["ticks"],
                      "actual_interval_ticks": interval}

    def block(self, lane, block, rows, fallback, *, callee=False, role=None):
        require(len(lane) == len(block["ops"]) + 1 and len(rows) == len(block["ops"]),
                "nested Complete block interval differs")
        defined = list(block["params"])
        states = [self.state(lane[0], defined, fallback)]
        for position, op in enumerate(block["ops"]):
            defined += op["out"]
            states.append(self.state(lane[position + 1], defined, fallback))
        proofs = []
        for position, row in enumerate(rows):
            event, following = lane[position:position + 2]
            label = self.stem + "_event_" + str(event["index"])
            self.cover(event, "callee_operation" if callee else "root_operation")
            extra = None
            if row["kind"] == "scalar":
                scalar = self.scalar_step(row["scalar"], states[position], states[position + 1], label)
                name = label + "_step"
                self.lines += [f"theorem {name} : M.OpRun {MODULUS} ({metered.operation(row)})",
                               f"    {states[position]} {states[position + 1]} {following['index'] - event['index']} :=",
                               f"  M.OpRun.scalar {scalar}"]
            else:
                name, extra = self.callee(row, states[position], states[position + 1], event)
            proofs.append(name)
            self.steps.append({"event": event["index"], "next_event": following["index"],
                               "before": states[position], "after": states[position + 1],
                               "proof": name, "callee": callee, "source_operation": position,
                               "ticks": following["index"] - event["index"], "call": extra})
        proof = "M.Run.nil " + states[-1]
        for name in reversed(proofs):
            proof = "M.Run.cons " + name + " (" + proof + ")"
        label = self.stem + "_block_" + str(lane[0]["index"])
        interval = lane[-1]["index"] - lane[0]["index"]
        operations = "(" + metered.operations(rows) + ")" if callee else "observedMeteredProgram." + role
        proposition = f"M.Run {MODULUS} {operations} {states[0]} {states[-1]} {interval}"
        self.lines += [f"theorem {label} : {proposition} :=", "  " + proof]
        return {"before": states[0], "after": states[-1], "proof": label, "ticks": interval,
                "role": role, "first_event": lane[0]["index"], "term_event": lane[-1]["index"]}

    def build(self):
        function = self.functions[self.frames[0]["function"]]
        blocks = {block["id"]: block for block in function["blocks"]}
        roles = {self.source["control"][role]: role for role in ("setup", "header", "body", "finish")}
        program = self.source["metered_projection"]["program"]
        control = self.source["control_projection"]["program"]
        slots = self.source["control_projection"]["ssa_slots"]
        lane, cursor, fallback, visits = self.lanes[0], 1, 0, []
        self.cover(lane[0], "root_entry")
        while cursor < len(lane):
            block = blocks[lane[cursor]["block"]]
            role = roles[block["id"]]
            count = len(block["ops"])
            current = self.block(lane[cursor:cursor + count + 1], block, program[role], fallback, role=role)
            if visits:
                previous = visits[-1]
                arguments = previous["arguments"]
                current["binding"] = self.binding(previous["after"], current["before"], arguments, "cfg")
            self.cover(lane[cursor + count], "root_terminator")
            visits.append(current)
            term = block["term"]
            if term["op"] != "ret":
                edge = term
                if term["op"] == "branch":
                    taken = lane[cursor + count]["scalars"][term["cond"]]
                    require(type(taken) is bool, "observed branch is not Boolean")
                    edge = term["then"] if taken else term["else"]
                current["arguments"] = [slots[block["id"]][name] for name in edge["args"]]
                fallback = self.value(current["after"], 0)
            cursor += count + 1
        require([row["role"] for row in visits] == ["setup"] +
                [role for _ in range(self.summary["complete_cycles"]) for role in ("header", "body")] +
                ["header", "finish"], "actual Complete path changed the selected loop shape")
        require(self.used_frames == set(self.lanes) and
                sorted(row["event"] for row in self.coverage) == list(range(len(self.events))),
                "finite Complete witness omitted or reused original events")
        inputs = self.states[visits[0]["before"]]["values"]
        require(inputs == [project_natural(value) for value in self.observation["arguments"]],
                "observed root entry does not match the original public arguments")
        after = visits[-1]["after"]
        previous = None
        for position in range(len(visits) - 2, 0, -2):
            header, following = visits[position], visits[position + 1]
            remaining_count = sum(row["role"] == "body" for row in visits[position:])
            ticks = len(self.events) - header["first_event"]
            name = self.stem + "_loop_" + str(header["first_event"])
            self.lines += [f"theorem {name} : M.Loop observedMeteredProgram {MODULUS}",
                           f"    {header['before']} {after} {remaining_count} {ticks} := by"]
            if following["role"] == "finish":
                self.lines += [f"  apply M.Loop.finish (finishTicks := {following['ticks']}) {header['proof']} (by decide)",
                               f"  have finished := {following['proof']}",
                               f"  rw [{following['binding']}] at finished", "  exact finished"]
            else:
                next_ticks = len(self.events) - visits[position + 2]["first_event"]
                self.lines += [f"  apply M.Loop.cycle (count := {remaining_count - 1})"
                               f" (bodyAfter := {following['after']}) (bodyTicks := {following['ticks']})"
                               f" (remainingTicks := {next_ticks}) {header['proof']} (by decide)",
                               f"  · have body := {following['proof']}",
                               f"    rw [{following['binding']}] at body", "    exact body",
                               f"  · have remaining := {previous}",
                               f"    rw [{visits[position + 2]['binding']}] at remaining", "    exact remaining"]
            previous = name
        setup = visits[0]
        complete = self.stem + "_complete"
        count, ticks = self.summary["complete_cycles"], self.summary["actual_ticks"]
        complete_type = f"M.Complete observedMeteredProgram {MODULUS} {setup['before']} {after} {count} {ticks}"
        self.lines += [f"theorem {complete} : {complete_type} := by",
                       f"  apply M.Complete.start (loopTicks := {ticks - visits[1]['first_event']}) {setup['proof']}",
                       f"  have loop := {previous}",
                       f"  rw [{visits[1]['binding']}] at loop", "  exact loop"]
        initial = inputs[control["inputCounter"]]
        base, period = self.source["ticks"]["base"], self.source["ticks"]["period"]
        execution_type = f"HiaCountedLoopControl.Execution {MODULUS} {base} {period} {initial} {ticks}"
        execution = self.stem + "_execution"
        self.lines += [f"theorem {execution} : {execution_type} :=",
                       f"  actual_bound_metered_execution (by decide) {complete}"]
        count_type = f"{count} = {initial} ∧ {ticks} = {base} + {initial} * {period}"
        counts = self.stem + "_counts"
        self.lines += [f"theorem {counts} : {count_type} :=",
                       f"  actual_metered_control_counts_and_ticks (by decide) {complete}"]
        record = {"arguments": self.observation["arguments"], "observation": identity(canonical(self.observation).encode()),
                  "complete_cycles": count, "actual_ticks": ticks, "actual_frames": len(self.frames),
                  "states": list(self.states.values()), "operations": self.steps, "bindings": self.edges,
                  "coverage": sorted(self.coverage, key=lambda row: row["event"]), "visits": visits,
                  "resource_slots_are_opaque_zero_projection": True,
                  "general_evaluator_refinement_proved": False, "heap_refinement_proved": False}
        conclusions = [(complete, complete_type), (execution, execution_type),
                       (counts, count_type)]
        return self.lines, record, conclusions


def export(source, observations):
    validate_source(source)
    require(type(observations) is list and len(observations) == 4,
            "nested Complete requires the four original normal sample counts")
    lines = ["namespace HiaNestedObservedVmComplete", "open HiaCountedObservedComplete"]
    lines += bindings.program_lines(source["control_projection"])
    lines += metered.program_lines(source["metered_projection"], source["ticks"]["base"], source["ticks"]["period"])
    lines += metered.final_theorems(MODULUS, source["ticks"]["base"], source["ticks"]["period"])
    records, conclusions = [], []
    for index, observation in enumerate(observations):
        emitted, record, results = _Sample(source, observation, index).build()
        lines += emitted
        records.append(record)
        conclusions.append(results)
    require([row["arguments"][source["control"]["counter_argument_index"]] for row in records] == [0, 1, 3, 17],
            "nested finite Complete sample counts or order changed")
    labels = ["observed_metered_completes", "observed_metered_executions", "observed_metered_counts_and_ticks"]
    for position, label in enumerate(labels):
        selected = [row[position] for row in conclusions]
        lines += ["theorem " + label + " : " + " ∧ ".join("(" + proposition + ")" for _, proposition in selected) + " :=",
                  "  ⟨" + ", ".join(name for name, _ in selected) + "⟩"]
    lines += ["end HiaNestedObservedVmComplete"]
    proof = ("\n".join(lines) + "\n").replace("B.", "HiaCountedControlBindings.").replace(
        "M.", "HiaNestedCountedMeteredControl.")
    manifest = {"schema": SCHEMA, "source": source["source"], "model_sha256": metered.MODEL_SHA256,
                "samples": records, "finite_witnesses_generated": True, "kernel_checked": False,
                "all_original_call_entry_and_return_ticks_retained": True,
                "general_evaluator_refinement_proved": False, "heap_refinement_proved": False,
                "static_resource_walk_kernel_checked": False, "receipt_authorizes_execution": False}
    require(len(proof.encode()) <= 2 << 20, "nested Complete proof exceeds the original two MiB bound")
    require(len(canonical(manifest).encode()) <= vm.MAX_BYTES, "nested Complete manifest exceeds original observation bound")
    return proof, manifest


MODEL_IDENTITIES = (
    ('formal/HiaCapabilityRenaming.lean', 'HiaCapabilityRenaming', '8b427bae5f716c3a39945df652f63a75351aab12ee5f32a6b848fbec3997f4dc'),
    ('formal/HiaCapabilityLifecycle.lean', 'HiaCapabilityLifecycle', 'e530f7e7bfbfd759a7ac27c81290a5ad1d0b4b524417d185981d47b3fb610020'),
    ('formal/HiaCapabilityBorrow.lean', 'HiaCapabilityBorrow', '9435379c47d31f9d6c5349d2ded92bab5a5c145e0eca66a0479df55445924ae3'),
    ('formal/HiaCapabilityCalls.lean', 'HiaCapabilityCalls', '868938c36dc829537cb69e1b6f40896cda74007e7591c9f9c0a43d3c56a2bdb1'),
    ('formal/HiaCapabilityCallCfg.lean', 'HiaCapabilityCallCfg', 'd89861d9de982662eeda622bdbc8b52d32366b086c3585516364560e105a154e'),
    ('formal/selected/HiaCountedLoopControl.lean', 'HiaCountedLoopControl', '0132ea66ec3fad30717f4f1d87b0c82dabf6ec4ccb105ca7b4ce6d1d7d9ffeeb'),
    ('formal/selected/HiaCountedControlBindings.lean', 'HiaCountedControlBindings', 'a48da5a34b71bbb1657adc79a28463a2a442c093daf93444a89206b9b37242a7'),
    ('formal/selected/HiaCountedMeteredControl.lean', 'HiaCountedMeteredControl', '61741d8749828a881bb86a9c0ee3e2200a501b514936e87b459fdb46559094a6'),
    ('formal/selected/HiaCountedObservedComplete.lean', 'HiaCountedObservedComplete', '2388262aea6f267959690c81282dced8482b9bb9e227725bbebeb88dbf0ad1f5'),
    ('formal/selected/HiaNestedCountedMeteredControl.lean', 'HiaNestedCountedMeteredControl', 'a769181e59afbe5b0a6e845857f8118af63ce669e4693b0701ae0beb900a6788'),
)


def render(source, observations):
    fragment, manifest = export(source, observations)
    lines = ["import Lean.Elab.Tactic.Omega"]
    records, queries, available = [], [], {"Lean.Elab.Tactic.Omega"}
    for relative, name, expected_sha in MODEL_IDENTITIES:
        raw = (ROOT / relative).read_bytes()
        require(sha256(raw).hexdigest() == expected_sha,
                "nested Complete model source identity differs: " + relative)
        text = raw.decode("utf-8")
        imports = re.findall(r"^import ([A-Za-z0-9_.]+)$", text, re.MULTILINE)
        require(all(imported in available for imported in imports),
                "nested Complete model dependency is absent or out of order")
        require(text.count("namespace " + name + "\n") == 1,
                "nested Complete model namespace differs")
        lines.append(re.sub(r"^import [A-Za-z0-9_.]+\n", "", text, flags=re.MULTILINE))
        queries += [name + "." + theorem for theorem in
                    re.findall(r"^theorem ([A-Za-z_][A-Za-z0-9_]*)", text, re.MULTILINE)]
        available.add(name)
        records.append({"path": relative, "name": name, "bytes": len(raw), "sha256": expected_sha})
    lines.append(fragment)
    generated = ["actual_control_bindings_checked", *sorted(metered.ACTUAL_THEOREMS), *sorted(THEOREMS)]
    queries += ["HiaNestedObservedVmComplete." + theorem for theorem in generated]
    require(len(queries) == len(set(queries)), "nested Complete theorem inventory repeats a declaration")
    lines += ["#print axioms " + theorem for theorem in queries]
    proof = "\n".join(lines) + "\n"
    require(len(proof.encode()) <= 2 << 20, "complete nested source exceeds the original two MiB bound")
    manifest.update(models=records, axiom_queries=queries, complete_source=identity(proof.encode()),
                    source_limit_bytes=2 << 20, original_case_deadline_seconds=60,
                    output_limit_bytes=1 << 20)
    return proof, manifest

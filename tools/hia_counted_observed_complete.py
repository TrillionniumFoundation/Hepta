"""Export finite original VM events as normally completed metered witnesses.

Every scalar value is taken from the original observation. Undefined SSA
slots have an explicit total-environment tail; edges and calls transfer that
tail from source slot zero. Resource-bearing slots are abstracted to zero,
not interpreted as concrete identities. The ordinary resource certificates
remain separate, and this exporter is not a general evaluator refinement.
"""
from __future__ import annotations

from hashlib import sha256
import json

from hepta.hia_program_runtime import SCALARS
from tools.hia_capability_trace import ROOT, canonical, identity, require
from tools import hia_counted_control_bindings as bindings
from tools import hia_counted_metered_control as metered
from tools import hia_counted_vm_observation as vm

MODEL_PATH = "formal/selected/HiaCountedObservedComplete.lean"
MODEL_SHA256 = "2388262aea6f267959690c81282dced8482b9bb9e227725bbebeb88dbf0ad1f5"
MODEL_THEOREMS = frozenset({
    "table_tail", "transfer_table", "table_transfer", "table_append_footprint",
    "table_append_write", "table_observed_write",
})
THEOREMS = frozenset({
    "observed_metered_completes", "observed_metered_executions",
    "observed_metered_counts_and_ticks", "observed_metered_resource_returns",
})
SCHEMA = "hepta.hia.counted-observed-complete.v1"
MODULUS = 1 << 64


def model_source():
    raw = (ROOT / MODEL_PATH).read_bytes()
    require(sha256(raw).hexdigest() == MODEL_SHA256, "reviewed observed-complete model changed")
    source = raw.decode("utf-8")
    for imported in ("import Lean.Elab.Tactic.Omega\n", "import HiaCountedMeteredControl\n"):
        require(source.count(imported) == 1, "observed-complete model import differs")
        source = source.replace(imported, "")
    return source


def _natural(value):
    if type(value) is bool:
        return int(value)
    require(type(value) is int and 0 <= value < MODULUS,
            "finite Complete projection requires natural-valued observed scalars")
    return value


class _Sample:
    def __init__(self, source, observation, index):
        self.source, self.observation = source, observation
        self.summary = vm.validate(source, observation)
        require(self.summary == observation["control_summary"], "retained VM control summary changed")
        document = json.loads(source["resource_trace"]["canonical_core_text"])
        self.functions = {fn["name"]: fn for fn in document["functions"]}
        self.frames, self.events = observation["frames"], observation["events"]
        self.lanes = {frame["id"]: [row for row in self.events if row["frame"] == frame["id"]]
                      for frame in self.frames}
        self.children = {frame["call_event"]: frame["id"] for frame in self.frames[1:]}
        self.stem = "sample_" + str(index)
        self.lines, self.states, self.steps, self.edges, self.coverage = [], {}, [], [], []
        self.used_frames = {0}

    def state(self, event, defined, fallback):
        scalar_names = {value["name"] for value in defined if value["type"] in SCALARS}
        require(set(event["scalars"]) == scalar_names, "observed defined scalar prefix differs")
        values = [_natural(event["scalars"][value["name"]]) if value["type"] in SCALARS else 0
                  for value in defined]
        name = self.stem + "_state_" + str(event["index"])
        row = {"name": name, "event": event["index"], "frame": event["frame"],
               "block": event["block"], "defined": list(defined), "values": values,
               "fallback": fallback}
        if name in self.states:
            require(self.states[name] == row, "one original event acquired different scalar completions")
        else:
            self.states[name] = row
            self.lines.append(f"def {name} : B.Env := table {bindings.naturals(values)} {fallback}")
        return name

    def value(self, name, slot):
        state = self.states[name]
        return state["values"][slot] if slot < len(state["values"]) else state["fallback"]

    def cover(self, event, meaning):
        self.coverage.append({"event": event["index"], "frame": event["frame"],
                              "role": event["role"], "meaning": meaning})

    def binding(self, before, after, arguments, role):
        name = after + "_binding"
        self.lines += [f"theorem {name} : {after} = B.transfer {before} {bindings.naturals(arguments)} :=",
                       "  table_transfer (by decide) (by decide)"]
        self.edges.append({"proof": name, "before": before, "after": after,
                           "arguments": arguments, "role": role,
                           "source_slot_zero": self.value(before, 0)})
        return name

    def scalar_step(self, row, before, after, label):
        name = label + "_scalar"
        op = bindings.operation(row)
        self.lines.append(f"theorem {name} : B.OpRun {MODULUS} ({op}) {before} {after} := by")
        if row["kind"] == "other":
            extension = self.states[after]["values"][len(self.states[before]["values"]):]
            self.lines.append("  exact B.OpRun.other (table_append_footprint"
                              f" (extra := {bindings.naturals(extension)}) (by decide) (by decide))")
        else:
            destination = row["destination"]
            if row["kind"] == "literal":
                value = str(row["value"])
                constructor = f"B.OpRun.literal {before} {destination} {value}"
            else:
                left, right = row["left"], row["right"]
                value = (f"B.wrapSub {MODULUS} ({before} {left}) ({before} {right})"
                         if row["kind"] == "subtract" else
                         f"if {before} {left} < {before} {right} then 1 else 0")
                constructor = f"B.OpRun.{row['kind']} {before} {destination} {left} {right}"
            self.lines += [f"  have written : {after} = B.write {before} {destination} ({value}) :=",
                           "    table_observed_write (by decide) (by decide)",
                           "  rw [written]", "  exact " + constructor]
        return name

    def leaf(self, call, parent_before, parent_after, event):
        frame_id = self.children[event["index"]]
        require(frame_id not in self.used_frames, "an original leaf frame was reused")
        self.used_frames.add(frame_id)
        lane, frame = self.lanes[frame_id], self.frames[frame_id]
        block = call["source_leaf"]["blocks"][0]
        require(len(lane) == len(block["ops"]) + 2 and frame["function"] == call["callee"],
                "observed leaf inventory differs from its source projection")
        self.cover(lane[0], "leaf_entry")
        result = self.block(lane[1:], block, call["body"], self.value(parent_before, 0), leaf=True)
        entry = self.binding(parent_before, result["before"], call["arguments"], "call_arguments")
        self.cover(lane[-1], "leaf_return")
        body = "[" + ", ".join(bindings.operation(row) for row in call["body"]) + "]"
        label = self.stem + "_event_" + str(event["index"])
        name = label + "_call"
        interval = self.states[parent_after]["event"] - event["index"]
        footprint = self.scalar_step({"kind": "other", "outputs": call["outputs"]},
                                     parent_before, parent_after, label)
        returned = label + "_returns"
        self.lines += [
            f"theorem {returned} : {bindings.naturals(call['outputs'])}.map {parent_after} =",
            f"    {bindings.naturals(call['returns'])}.map {result['after']} := by decide",
            f"theorem {name} : M.OpRun {MODULUS} ({metered.operation(call)})",
            f"    {parent_before} {parent_after} {interval} := by",
            f"  have leaf : B.Run {MODULUS} {body}",
            f"      (B.transfer {parent_before} {bindings.naturals(call['arguments'])}) {result['after']} := by",
            f"    rw [← {entry}]", f"    exact {result['proof']}",
            f"  exact M.OpRun.call leaf {footprint} {returned}",
        ]
        return name, {"frame": frame_id, "entry_event": lane[0]["index"],
                      "return_event": lane[-1]["index"], "body_events": [r["index"] for r in lane[1:-1]],
                      "argument_binding": entry, "return_binding": returned,
                      "body_proof": result["proof"], "actual_interval_ticks": interval}

    def block(self, lane, block, rows, fallback, *, leaf=False, role=None):
        require(len(lane) == len(block["ops"]) + 1 and len(rows) == len(block["ops"]),
                "finite Complete block interval differs")
        defined = list(block["params"])
        states = [self.state(lane[0], defined, fallback)]
        for position, op in enumerate(block["ops"]):
            defined += op["out"]
            states.append(self.state(lane[position + 1], defined, fallback))
        proofs = []
        for position, row in enumerate(rows):
            event, following = lane[position:position + 2]
            label = self.stem + "_event_" + str(event["index"])
            self.cover(event, "leaf_operation" if leaf else "root_operation")
            extra = None
            if leaf:
                name = self.scalar_step(row, states[position], states[position + 1], label)
            elif row["kind"] == "scalar":
                scalar = self.scalar_step(row["scalar"], states[position], states[position + 1], label)
                name = label + "_step"
                self.lines += [f"theorem {name} : M.OpRun {MODULUS} ({metered.operation(row)})",
                               f"    {states[position]} {states[position + 1]} {following['index'] - event['index']} :=",
                               f"  M.OpRun.scalar {scalar}"]
            else:
                name, extra = self.leaf(row, states[position], states[position + 1], event)
            proofs.append(name)
            record = {"event": event["index"], "next_event": following["index"],
                      "before": states[position], "after": states[position + 1],
                      "proof": name, "leaf": leaf, "source_operation": position,
                      "ticks": following["index"] - event["index"], "call": extra}
            self.steps.append(record)
        proof = ("B" if leaf else "M") + ".Run.nil " + states[-1]
        for name in reversed(proofs):
            proof = ("B" if leaf else "M") + ".Run.cons " + name + " (" + proof + ")"
        label = self.stem + "_block_" + str(lane[0]["index"])
        interval = lane[-1]["index"] - lane[0]["index"]
        if leaf:
            operations = "[" + ", ".join(bindings.operation(row) for row in rows) + "]"
            proposition = f"B.Run {MODULUS} {operations} {states[0]} {states[-1]}"
        else:
            proposition = f"M.Run {MODULUS} observedMeteredProgram.{role} {states[0]} {states[-1]} {interval}"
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
        require(inputs == [_natural(value) for value in self.observation["arguments"]],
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
        self.lines += [f"theorem {counts} : {count_type} := by",
                       f"  have composed := actual_metered_control_ticks_and_resource_return (by decide) {complete}",
                       "  exact ⟨composed.1, composed.2.2.1⟩"]
        paths = self.source["resource_paths"]
        cost = f"({len(paths['prefix'])} + {count} * {len(paths['cycle'])} + {len(paths['suffix'])})"
        ordinals = {block["id"]: i for i, block in enumerate(self.source["resource_trace"]["blocks"])}
        entry_node = "N" + str(ordinals[function["entry"]]) + "_0"
        finish = blocks[self.source["control"]["finish"]]
        final_node = "N" + str(ordinals[finish["id"]]) + "_" + str(len(finish["ops"]))
        resource_type = f"Walk observedGraph {cost} {entry_node} {final_node} ∧ Safe {final_node}.caps ∧ {final_node}.caps = []"
        resource = self.stem + "_resource"
        self.lines += [f"theorem {resource} : {resource_type} :=",
                       f"  (actual_metered_control_ticks_and_resource_return (by decide) {complete}).2.2.2"]
        record = {"arguments": self.observation["arguments"], "observation": identity(canonical(self.observation).encode()),
                  "complete_cycles": count, "actual_ticks": ticks, "actual_frames": len(self.frames),
                  "states": list(self.states.values()), "operations": self.steps, "bindings": self.edges,
                  "coverage": sorted(self.coverage, key=lambda row: row["event"]), "visits": visits,
                  "resource_slots_are_opaque_zero_projection": True,
                  "general_evaluator_refinement_proved": False, "heap_refinement_proved": False}
        conclusions = [(complete, complete_type), (execution, execution_type),
                       (counts, count_type), (resource, resource_type)]
        return self.lines, record, conclusions


def export(source, observations):
    require(type(observations) is list and len(observations) == 4,
            "the original four normal VM samples are required")
    lines = [model_source(), "namespace HiaObservedVmComplete", "open HiaCountedObservedComplete",
             "open HiaActualCountedLoopControl HiaCapabilityCallCfg HiaActualCallCfgBorrowTrace"]
    records, conclusions = [], []
    for index, observation in enumerate(observations):
        emitted, record, results = _Sample(source, observation, index).build()
        lines += emitted
        records.append(record)
        conclusions.append(results)
    require([row["arguments"][source["control"]["counter_argument_index"]] for row in records] == [0, 1, 3, 17],
            "original finite Complete sample counts or order changed")
    labels = ["observed_metered_completes", "observed_metered_executions",
              "observed_metered_counts_and_ticks", "observed_metered_resource_returns"]
    for position, label in enumerate(labels):
        selected = [row[position] for row in conclusions]
        lines += ["theorem " + label + " : " + " ∧ ".join("(" + proposition + ")" for _, proposition in selected) + " :=",
                  "  ⟨" + ", ".join(name for name, _ in selected) + "⟩"]
    lines += ["end HiaObservedVmComplete"]
    lines += ["#print axioms HiaCountedObservedComplete." + name for name in sorted(MODEL_THEOREMS)]
    lines += ["#print axioms HiaObservedVmComplete." + name for name in sorted(THEOREMS)]
    proof = ("\n".join(lines) + "\n").replace("B.", "HiaCountedControlBindings.").replace(
        "M.", "HiaCountedMeteredControl.")
    manifest = {"schema": SCHEMA, "source": source["source"], "model_sha256": MODEL_SHA256,
                "samples": records, "finite_witnesses_generated": True, "kernel_checked": False,
                "general_evaluator_refinement_proved": False, "heap_refinement_proved": False,
                "receipt_authorizes_execution": False}
    require(len(proof.encode()) <= 2 << 20, "finite Complete proof exceeds the original two MiB bound")
    require(len(canonical(manifest).encode()) <= vm.MAX_BYTES, "finite Complete manifest exceeds original observation bound")
    return proof, manifest

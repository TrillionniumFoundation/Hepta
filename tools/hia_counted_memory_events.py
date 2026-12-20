"""Couple actual memory-event operands to the same finite Complete and Walk.

The scalar environments are the existing Complete definitions. Physical
identities use a separate Option table; no opaque scalar zero is interpreted
as a resource. This is finite source/event evidence, not evaluator refinement.
"""
from __future__ import annotations
from hashlib import sha256
import json

from hepta.hia_program_runtime import SCALARS
from tools.hia_capability_trace import ROOT, canonical, identity, require
from tools import hia_counted_observed_complete as complete
from tools import hia_counted_observed_heap as heap

MODEL_PATH = "formal/selected/HiaObservedMemoryEvents.lean"
MODEL_SHA256 = "add67b3ae7017f054479b379050036ee59ca961beb051317a062420e7133b439"
MODEL_THEOREMS = frozenset({
    "resource_table_append_none", "step_scalar", "step_resources", "step_physical", "step_safe",
    "physical_read_value_bound", "physical_read_preserves", "physical_store_value_bound",
    "physical_store_preserves_extents", "load_value_bound", "load_preserves_physical",
    "store_value_bound", "store_preserves_extents", "trace_aligned_of_check",
    "coupled_physical", "lookup_in_range", "coupled_in_range", "all_coupled_member",
    "every_memory_event_coupled", "fits_from_lookup", "memory_events_append",
    "primitive_events_append", "primitive_anchors_append", "length_append_of_eq",
    "lookup_append_left_of_some", "lookup_append_right_of_length", "all_cons_of_true",
    "all_append_of_true", "all_coupled_append", "append_equal",
})
THEOREMS = frozenset({"observed_memory_trace_alignment", "observed_memory_events_coupled",
                      "observed_memory_operand_bounds", "observed_complete_walk_memory"})
SCHEMA = "hepta.hia.observed-memory-event-coupling.v1"

# Lean 4.19's frontend recursively processes top-level commands. The complete
# scalar/heap/event certificate can exhaust that native stack even when every
# individual proof is shallow. Each short batch uses the ordinary command
# elaborator and kernel for every original declaration, with unchanged limits.
COMMAND_BATCH_SOURCE = """namespace HiaMemoryProofBatch
syntax "hia_memory_batch" command* "hia_memory_batch_end" : command
elab_rules : command
  | `(hia_memory_batch $commands:command* hia_memory_batch_end) => do
      for command in commands do
        Lean.Elab.Command.elabCommand command
end HiaMemoryProofBatch
"""


def _command_batches(lines):
    result, current, count = [], [], 0
    for line in lines:
        if line.startswith(("def ", "theorem ", "attribute ")):
            if count == 16:
                result += ["hia_memory_batch", *current, "hia_memory_batch_end"]
                current, count = [], 0
            count += 1
        current.append(line)
    if current:
        result += ["hia_memory_batch", *current, "hia_memory_batch_end"]
    return result


def model_source():
    raw = (ROOT / MODEL_PATH).read_bytes()
    require(sha256(raw).hexdigest() == MODEL_SHA256, "reviewed memory-event model changed")
    source = raw.decode()
    for imported in ("import HiaObservedResourceHeap\n", "import HiaCountedControlBindings\n"):
        require(source.count(imported) == 1, "memory-event model import differs")
        source = source.replace(imported, "")
    return source


def _resources(values):
    return "[" + ", ".join("none" if value is None else "some " + str(value) for value in values) + "]"


def _operation(row):
    return "(." + row["kind"] + " " + " ".join(str(row[k]) for k in ("view", "index", "value")) + ")"


def _resource_values(state, snapshot, frame):
    observed = next(row for row in snapshot["frames"] if row["frame"] == frame)
    names = observed["environment"]
    defined = {value["name"]: value["type"] for value in state["defined"]}
    require(set(names) <= set(defined) and all(defined[n] not in SCALARS for n in names),
            "resource slots do not belong to the Complete source environment")
    # Consumed or unbound resources and scalar slots are all genuinely absent
    # from this resource environment. Their scalar projections are never used.
    return [names.get(value["name"]) for value in state["defined"]]


class _Chunks:
    """Original ordered lists, composed through checked short-list lemmas.

    Every literal remains present. Bounds, lookups and append equalities are
    proved by the kernel; Python's chosen grouping is not proof authority.
    """
    def __init__(self, lines, name, kind, blocks):
        self.lines, self.name, self.kind, self.values = lines, name, kind, blocks
        self.blocks = [name + "_chunk_" + str(i) for i in range(len(blocks))]
        self.prefixes = [name + "_prefix_" + str(i) for i in range(len(blocks) + 1)]
        self.offsets, self.lookups = [0], {}
        lines += [f"def {self.prefixes[0]} : List {kind} := []",
                  f"theorem {self.prefixes[0]}_length : {self.prefixes[0]}.length = 0 := rfl"]
        for i, values in enumerate(blocks):
            self.offsets.append(self.offsets[-1] + len(values))
            block, before, after = self.blocks[i], self.prefixes[i], self.prefixes[i + 1]
            lines += [f"def {block} : List {kind} := [" + ", ".join(values) + "]",
                      f"def {after} : List {kind} := {before} ++ {block}",
                      f"theorem {after}_length : {after}.length = {self.offsets[-1]} :=",
                      f"  E.length_append_of_eq {before}_length rfl"]
        lines += [f"def {name} : List {kind} := {self.prefixes[-1]}",
                  f"theorem {name}_length : {name}.length = {self.offsets[-1]} := {self.prefixes[-1]}_length"]

    def at(self, index):
        require(type(index) is int and 0 <= index < self.offsets[-1], "chunk lookup is outside the original list")
        if index not in self.lookups:
            chunk = next(i for i in range(len(self.blocks)) if self.offsets[i] <= index < self.offsets[i + 1])
            local = index - self.offsets[chunk]
            proof = (f"E.lookup_append_right_of_length (before := {self.prefixes[chunk]}) "
                     f"(after := {self.blocks[chunk]}) (index := {local}) {self.prefixes[chunk]}_length rfl")
            for later in range(chunk + 1, len(self.blocks)):
                proof = f"E.lookup_append_left_of_some (after := {self.blocks[later]}) ({proof})"
            name = self.name + "_at_" + str(index)
            self.lines += [f"theorem {name} : {self.name}[{index}]? = some ({self.values[chunk][local]}) :=",
                           "  " + proof]
            self.lookups[index] = name
        return self.lookups[index]


class _Sample:
    def __init__(self, source, observation, scalar, physical, index, shared=None):
        self.source, self.observation, self.scalar, self.physical = source, observation, scalar, physical
        self.index, self.stem = index, "sample_" + str(index)
        self.vm = observation["original_scalar_observation"]
        self.functions = {f["name"]: f for f in json.loads(source["resource_trace"]["canonical_core_text"])["functions"]}
        self.states = {state["name"]: state for state in scalar["states"]}
        self.operations = {row["event"]: row for row in scalar["operations"]}
        self.lines, self.events, self.anchors, self.records = [], [], [], []
        self.shared = {"steps": {}} if shared is None else shared
        self.positions = {event["index"]: self.source_position(event) for event in self.vm["events"]}

    def source_position(self, event):
        if event["role"] == "entry":
            return None
        function = self.functions[self.vm["frames"][event["frame"]]["function"]]
        ordinal = next(i for i, block in enumerate(function["blocks"]) if block["id"] == event["block"])
        block = function["blocks"][ordinal]
        return ordinal, block, function

    def byte_operation(self, event):
        ordinal, block, _ = self.positions[event["index"]]
        instruction = block["ops"][event["operation"]]
        if instruction["op"] not in {"buffer.load", "buffer.store"}:
            return None
        step = self.operations[event["index"]]
        require(step["source_operation"] == event["operation"] and step["call"] is None,
                "Complete memory event identifies another source instruction")
        before, after = self.states[step["before"]], self.states[step["after"]]
        slots = {value["name"]: i for i, value in enumerate(before["defined"])}
        types = {value["name"]: value["type"] for value in before["defined"]}
        view, index = instruction["args"][:2]
        require(types[view] in {"readbuf", "mutbuf"} and types[index] == "usize",
                "memory operands have different accepted resource/index types")
        if instruction["op"] == "buffer.load":
            require(len(instruction["args"]) == 2 and len(instruction["out"]) == 1
                    and instruction["out"][0]["type"] == "u8"
                    and after["defined"] == before["defined"] + instruction["out"],
                    "load output is not the actual appended Complete scalar slot")
            value, kind = len(before["defined"]), "load"
        else:
            require(len(instruction["args"]) == 3 and instruction["out"] == []
                    and types[instruction["args"][2]] == "u8" and after["defined"] == before["defined"],
                    "store value is not an existing accepted Complete byte slot")
            value, kind = slots[instruction["args"][2]], "store"
        return {"kind": kind, "view": slots[view], "index": slots[index], "value": value,
                "block": ordinal, "position": event["operation"]}

    def event_list(self):
        for event in self.vm["events"]:
            position = self.positions[event["index"]]
            if position is None:
                role = ".entry"
            else:
                ordinal, block, function = position
                if event["role"] == "operation":
                    instruction = block["ops"][event["operation"]]
                    if instruction["op"] == "call":
                        role = f"(.call {ordinal} {event['operation']})"
                    else:
                        byte = self.byte_operation(event)
                        memory = "none" if byte is None else "(some " + _operation(byte) + ")"
                        role = f"(.primitive {ordinal} {event['operation']} {memory})"
                elif block["term"]["op"] == "ret":
                    role = f"(.returned {ordinal} {len(function['returns'])})"
                else:
                    role = f"(.control {ordinal})"
            self.events.append({"event": event["index"], "frame": event["frame"], "role_lean": role})
        for row in self.observation["effects"]:
            phase = ".primitive" if row["kind"] == "operation" else f"(.returnedLoan {row['return_slot']})"
            self.anchors.append({"event": row["event"], "frame": row["frame"], "phase_lean": phase})
        self.actions = f"HiaActualObservedHeap.{self.stem}_actions_{len(self.anchors)}"
        # Chunk by original event position, so all effects of a forwarded
        # return stay together. The flattening equality is checked here and
        # every cross-list equality is subsequently proved in Lean.
        event_blocks = [self.events[i:i + 32] for i in range(0, len(self.events), 32)]
        anchor_indices = [[i for i, row in enumerate(self.anchors)
                           if block[0]["event"] <= row["event"] <= block[-1]["event"]]
                          for block in event_blocks]
        require([i for block in anchor_indices for i in block] == list(range(len(self.anchors))),
                "event grouping changed the original physical effect order")
        self.event_chunks = _Chunks(self.lines, self.stem + "_events", "E.Event",
            [[f"⟨{r['frame']}, {r['role_lean']}⟩" for r in block] for block in event_blocks])
        self.anchor_chunks = _Chunks(self.lines, self.stem + "_anchors", "E.Anchor",
            [[f"⟨{self.anchors[i]['event']}, {self.anchors[i]['frame']}, {self.anchors[i]['phase_lean']}⟩"
              for i in block] for block in anchor_indices])
        self.action_chunks = _Chunks(self.lines, self.stem + "_actions", "H.Action",
            [[self.physical["effects"][i]["action_lean"] for i in block] for block in anchor_indices])
        self.primitive_ids = _Chunks(self.lines, self.stem + "_primitive_ids", "Nat",
            [[str(r["event"]) for r in block if r["role_lean"].startswith("(.primitive ")]
             for block in event_blocks])
        self.memory_ids = _Chunks(self.lines, self.stem + "_memory_ids", "Nat",
            [[str(r["event"]) for r in block
              if r["role_lean"].startswith("(.primitive ") and "(some " in r["role_lean"]]
             for block in event_blocks])
        self.original_action_composition()
        primitive_events = self.event_scan("primitive", self.primitive_ids)
        self.memory_scan_proof = self.event_scan("memory", self.memory_ids)
        anchor_primitives, all_fits = self.anchor_scan(anchor_indices)
        self.lines += [f"theorem {self.stem}_trace_aligned : E.TraceAligned {self.stem}_events {self.stem}_anchors {self.actions} := by",
                       f"  rw [{self.stem}_actions_equal]",
                       f"  exact E.trace_aligned_of_check ({self.stem}_anchors_length.trans {self.stem}_actions_length.symm)",
                       f"    {all_fits} ({anchor_primitives}.trans {primitive_events}.symm)",
                       f"theorem {self.stem}_event_count : {self.stem}_events.length = {self.scalar['actual_ticks']} := {self.stem}_events_length"]

    def original_action_composition(self):
        chunks = self.action_chunks
        original = lambda index: f"HiaActualObservedHeap.{self.stem}_actions_{index}"
        equalities = [self.stem + "_original_actions_prefix_0"]
        # These are the original transparent, kernel-checked definitions.
        # Local elaborator hints stop inference from expanding the complete
        # snoc history at each append. Each required definition is unfolded
        # explicitly below; no new axiom or evaluator/recursion option is used.
        boundaries = list(dict.fromkeys(chunks.offsets))
        self.lines += ["attribute [local irreducible] " + " ".join(original(i) for i in boundaries),
                       f"theorem {equalities[0]} : {original(0)} = {chunks.prefixes[0]} := by",
                       f"  unfold {original(0)}", "  rfl"]
        for i, values in enumerate(chunks.values):
            start = chunks.offsets[i]
            local = chunks.blocks[i] + "_local_0"
            previous = local + "_original"
            self.lines += [f"def {local} : List H.Action := []",
                f"theorem {previous} : {original(start)} = {original(start)} ++ {local} := (List.append_nil _).symm"]
            for j, value in enumerate(values):
                next_local = chunks.blocks[i] + "_local_" + str(j + 1)
                next_proof = next_local + "_original"
                self.lines += [f"def {next_local} : List H.Action := {local} ++ [{value}]",
                    f"theorem {next_proof} : {original(start + j + 1)} = {original(start)} ++ {next_local} := by",
                    f"  unfold {original(start + j + 1)}",
                    f"  exact (congrArg (fun values : List H.Action => values ++ [{value}]) {previous}).trans",
                    f"    (List.append_assoc {original(start)} {local} [{value}])"]
                local, previous = next_local, next_proof
            split = chunks.blocks[i] + "_original"
            name = self.stem + "_original_actions_prefix_" + str(i + 1)
            self.lines += [f"theorem {split} : {original(chunks.offsets[i + 1])} = {original(start)} ++ {chunks.blocks[i]} := {previous}",
                f"theorem {name} : {original(chunks.offsets[i + 1])} = {chunks.prefixes[i + 1]} :=",
                f"  {split}.trans (congrArg (fun values : List H.Action => values ++ {chunks.blocks[i]}) {equalities[-1]})"]
            equalities.append(name)
        self.lines += [f"theorem {self.stem}_actions_equal : {self.actions} = {chunks.name} := {equalities[-1]}"]

    def event_scan(self, kind, destination):
        events = self.event_chunks
        function = "E." + kind + "EventsFrom"
        lemma = "E." + kind + "_events_append"
        previous = self.stem + "_" + kind + "_events_prefix_0"
        self.lines += [f"theorem {previous} : {function} 0 {events.prefixes[0]} = {destination.prefixes[0]} := rfl"]
        for i, block in enumerate(events.blocks):
            local = self.stem + "_" + kind + "_events_chunk_" + str(i)
            name = self.stem + "_" + kind + "_events_prefix_" + str(i + 1)
            self.lines += [f"theorem {local} : {function} {events.offsets[i]} {block} = {destination.blocks[i]} := rfl",
                f"theorem {name} : {function} 0 {events.prefixes[i + 1]} = {destination.prefixes[i + 1]} :=",
                f"  ({lemma} {events.prefixes[i]}_length).trans (E.append_equal {previous} {local})"]
            previous = name
        return previous

    def anchor_scan(self, blocks):
        anchors, ids = self.anchor_chunks, self.primitive_ids
        primitive = self.stem + "_anchor_primitives_prefix_0"
        fits = self.stem + "_anchor_fits_prefix_0"
        predicate = "(E.fits " + self.event_chunks.name + ")"
        self.lines += [f"theorem {primitive} : E.primitiveAnchors {anchors.prefixes[0]} = {ids.prefixes[0]} := rfl",
                       f"theorem {fits} : {anchors.prefixes[0]}.all {predicate} = true := rfl"]
        for i, block in enumerate(blocks):
            fitted = []
            for index in block:
                row = self.anchors[index]
                event_proof = self.event_chunks.at(row["event"])
                name = self.stem + "_anchor_fits_" + str(index)
                literal = f"⟨{row['event']}, {row['frame']}, {row['phase_lean']}⟩"
                self.lines += [f"theorem {name} : E.fits {self.event_chunks.name} {literal} = true :=",
                               f"  E.fits_from_lookup {event_proof} rfl"]
                fitted.append(name)
            tail = "rfl"
            for proof in reversed(fitted):
                tail = "(E.all_cons_of_true " + proof + " " + tail + ")"
            local_fit = self.stem + "_anchor_fits_chunk_" + str(i)
            next_fit = self.stem + "_anchor_fits_prefix_" + str(i + 1)
            local_primitive = self.stem + "_anchor_primitives_chunk_" + str(i)
            next_primitive = self.stem + "_anchor_primitives_prefix_" + str(i + 1)
            self.lines += [f"theorem {local_fit} : {anchors.blocks[i]}.all {predicate} = true := {tail}",
                f"theorem {next_fit} : {anchors.prefixes[i + 1]}.all {predicate} = true := E.all_append_of_true {fits} {local_fit}",
                f"theorem {local_primitive} : E.primitiveAnchors {anchors.blocks[i]} = {ids.blocks[i]} := rfl",
                f"theorem {next_primitive} : E.primitiveAnchors {anchors.prefixes[i + 1]} = {ids.prefixes[i + 1]} :=",
                f"  (E.primitive_anchors_append {anchors.prefixes[i]} {anchors.blocks[i]}).trans",
                f"    (E.append_equal {primitive} {local_primitive})"]
            fits, primitive = next_fit, next_primitive
        return primitive, fits

    def memory(self, row, effect_index):
        event = self.vm["events"][row["event"]]
        op = self.byte_operation(event)
        if op is None:
            return
        step = self.operations[event["index"]]
        require(step["ticks"] == 1 and step["next_event"] == event["index"] + 1,
                "selected memory instruction did not retain its single original tick")
        before, after = self.states[step["before"]], self.states[step["after"]]
        resources = [_resource_values(state, self.observation["snapshots"][row[key]], event["frame"])
                     for state, key in ((before, "before"), (after, "after"))]
        require(resources[1] == resources[0] + ([None] if op["kind"] == "load" else []),
                "memory instruction changed actual resource bindings")
        physical = self.physical["effects"][effect_index]
        name = self.stem + "_memory_" + str(len(self.records))
        source_lookup = self.event_chunks.at(event["index"])
        anchor_lookup = self.anchor_chunks.at(effect_index)
        action_lookup = self.action_chunks.at(effect_index)
        for label, state, resource_values in zip(("before", "after"), (before, after), resources, strict=True):
            self.lines += [f"def {name}_{label}_resources : E.ResourceEnv := E.resourceTable {_resources(resource_values)}",
                f"def {name}_{label} : E.State := ⟨HiaObservedVmComplete.{state['name']}, {name}_{label}_resources,",
                f"  HiaActualObservedHeap.{physical[label + '_name']}⟩"]
        scalar_proof = "HiaObservedVmComplete." + step["proof"]
        if not step["leaf"]:
            scalar_proof = "(HiaCountedMeteredControl.op_erases " + scalar_proof + ")"
        resource_proof = "(E.resource_table_append_none " + _resources(resources[0]) + ")" if op["kind"] == "load" else "rfl"
        signature = canonical({"op": {k: op[k] for k in ("kind", "view", "index", "value")},
            "scalar": [{k: state[k] for k in ("values", "fallback")} for state in (before, after)],
            "resources": resources, "physical": [physical["before_name"], physical["after_name"]]})
        reused = self.shared["steps"].get(signature)
        self.lines += [f"theorem {name}_step : E.Step {1 << 64} {_operation(op)} {name}_before {name}_after := by"]
        if reused is not None:
            # This proof is still checked at the current event's exact State
            # type, including its existing Complete environments. Kernel
            # definitional equality, not the Python cache key, admits reuse.
            self.lines += ["  exact " + reused]
        else:
            self.lines += [f"  exact E.Step.{op['kind']} (name := {physical['action']['source']}) rfl {resource_proof}",
                           f"    {scalar_proof} HiaActualObservedHeap.{physical['proof']}"]
            self.shared["steps"][signature] = name + "_step"
        self.lines += [
            f"def {name} : E.Occurrence := ⟨{event['index']}, {effect_index}, {event['frame']}, {op['block']}, {op['position']},",
            f"  {_operation(op)}, {name}_before, {name}_after⟩",
            f"theorem {name}_coupled : E.Occurrence.Valid {1 << 64} {self.stem}_events {self.stem}_anchors {self.actions} {name} := by",
            f"  refine ⟨{source_lookup}, {anchor_lookup}, ?_, " + name + "_step⟩",
            f"  rw [{self.stem}_actions_equal]", f"  exact {action_lookup}.trans rfl"]
        if op["kind"] == "load":
            bound = f"{name}_after.scalar {op['value']} < 256"
            evidence = (f"E.load_value_bound {name}_step (H.walk_safe "
                f"HiaActualObservedHeap.{self.stem}_walk_{effect_index} HiaActualObservedHeap.{self.stem}_initial_safe)")
        else:
            bound = f"{name}_before.scalar {op['value']} < 256"
            evidence = "E.store_value_bound " + name + "_step"
        self.lines += [f"theorem {name}_value_bound : {bound} :=", "  " + evidence]
        self.records.append({"name": name, "event": event["index"], "effect": effect_index,
            "frame": event["frame"], "source_byte_operation": op,
            "before_complete_state": before["name"], "after_complete_state": after["name"],
            "complete_operation": step, "before_resource_slots": resources[0], "after_resource_slots": resources[1],
            "before_snapshot": row["before"], "after_snapshot": row["after"],
            "physical_action": physical["action"], "physical_step_proof": physical["proof"],
            "step_proof": name + "_step", "coupled_proof": name + "_coupled",
            "step_proof_reused_from": reused,
            "bound_proof": name + "_value_bound", "bound_proposition": bound})

    def render(self):
        self.event_list()
        for index, row in enumerate(self.observation["effects"]):
            if row["kind"] == "operation":
                self.memory(row, index)
        require(self.records, "original sample contains no byte memory operations")
        expected = [event["index"] for event in self.vm["events"] if event["role"] == "operation"
                    and self.byte_operation(event) is not None]
        require([row["event"] for row in self.records] == expected,
                "memory coupling omitted, reordered or duplicated an original source event")
        blocks = [[row for row in self.records if left <= row["event"] < right]
                  for left, right in zip(self.event_chunks.offsets[:-1], self.event_chunks.offsets[1:], strict=True)]
        require([row for block in blocks for row in block] == self.records,
                "memory composition changed the original event order")
        records = _Chunks(self.lines, self.stem + "_memory", "E.Occurrence",
                          [[row["name"] for row in block] for block in blocks])
        mapped, coupled = self.stem + "_memory_map_prefix_0", self.stem + "_memory_coupled_prefix_0"
        predicate = f"E.AllCoupled {1 << 64} {self.stem}_events {self.stem}_anchors {self.actions}"
        self.lines += [f"theorem {mapped} : {records.prefixes[0]}.map E.Occurrence.event = {self.memory_ids.prefixes[0]} := rfl",
                       f"theorem {coupled} : {predicate} {records.prefixes[0]} := True.intro"]
        for i, block in enumerate(blocks):
            local_map = self.stem + "_memory_map_chunk_" + str(i)
            next_map = self.stem + "_memory_map_prefix_" + str(i + 1)
            local_coupled = self.stem + "_memory_coupled_chunk_" + str(i)
            next_coupled = self.stem + "_memory_coupled_prefix_" + str(i + 1)
            checked = "⟨" + ", ".join(row["coupled_proof"] for row in block) + ", True.intro⟩" if block else "True.intro"
            self.lines += [f"theorem {local_map} : {records.blocks[i]}.map E.Occurrence.event = {self.memory_ids.blocks[i]} := rfl",
                f"theorem {next_map} : {records.prefixes[i + 1]}.map E.Occurrence.event = {self.memory_ids.prefixes[i + 1]} :=",
                f"  List.map_append.trans (E.append_equal {mapped} {local_map})",
                f"theorem {local_coupled} : {predicate} {records.blocks[i]} := {checked}",
                f"theorem {next_coupled} : {predicate} {records.prefixes[i + 1]} := E.all_coupled_append {coupled} {local_coupled}"]
            mapped, coupled = next_map, next_coupled
        self.lines += [f"theorem {self.stem}_memory_covered : E.Covered {self.stem}_events {self.stem}_memory :=",
                       f"  {mapped}.trans {self.memory_scan_proof}.symm",
            f"theorem {self.stem}_memory_coupled : {predicate} {self.stem}_memory := {coupled}"]
        return {"index": self.index, "events": self.events, "anchors": self.anchors, "memory": self.records,
            "walk_actions": self.actions, "trace_alignment_proof": self.stem + "_trace_aligned",
            "source_memory_event_coverage_proof": self.stem + "_memory_covered",
            "all_coupled_proof": self.stem + "_memory_coupled",
            "checked_list_composition": {"event_chunk_size": 32,
                "event_chunks": [len(block) for block in self.event_chunks.values],
                "physical_effect_chunks": [len(block) for block in self.action_chunks.values],
                "memory_chunks": [len(block) for block in blocks],
                "all_original_list_members_and_order_retained": True,
                "original_recursion_depth_and_time_limits_unchanged": True},
            "original_observation": identity(canonical(self.observation).encode())}


def export(source, observations, complete_manifest, heap_manifest):
    require(type(observations) is list and len(observations) == 4,
            "all four original observations remain mandatory for memory coupling")
    # The input manifests are capabilities to refer to existing Lean names,
    # not unchecked assertions. Recreate them from the original observations.
    regenerated_complete = complete.export(source, [row["original_scalar_observation"] for row in observations])[1]
    require(canonical(complete_manifest) == canonical(regenerated_complete), "Complete memory input manifest changed")
    regenerated_heap = heap.export(source, observations, complete_manifest=complete_manifest)[1]
    require(canonical(heap_manifest) == canonical(regenerated_heap), "physical memory input manifest changed")
    model, lines = model_source(), []
    samples, groups, shared = [], {name: [] for name in THEOREMS}, {"steps": {}}
    for index, (observation, scalar, physical) in enumerate(zip(
            observations, complete_manifest["samples"], heap_manifest["samples"], strict=True)):
        sample = _Sample(source, observation, scalar, physical, index, shared)
        record = sample.render(); samples.append(record); lines += sample.lines
        stem = sample.stem
        aligned = f"E.TraceAligned {stem}_events {stem}_anchors {sample.actions}"
        coupled = (f"E.Covered {stem}_events {stem}_memory ∧ "
            f"E.AllCoupled {1 << 64} {stem}_events {stem}_anchors {sample.actions} {stem}_memory")
        groups["observed_memory_trace_alignment"].append((aligned, stem + "_trace_aligned"))
        groups["observed_memory_events_coupled"].append((coupled,
            f"⟨{stem}_memory_covered, {stem}_memory_coupled⟩"))
        for row in sample.records:
            groups["observed_memory_operand_bounds"].append((row["bound_proposition"], row["bound_proof"]))
        completed = ("HiaCountedMeteredControl.Complete HiaActualCountedLoopControl.observedMeteredProgram "
            f"{1 << 64} HiaObservedVmComplete.{scalar['visits'][0]['before']} "
            f"HiaObservedVmComplete.{scalar['visits'][-1]['after']} {scalar['complete_cycles']} {scalar['actual_ticks']}")
        walked = (f"H.Walk HiaActualObservedHeap.{physical['effects'][0]['before_name']} {sample.actions} "
                  f"HiaActualObservedHeap.{physical['effects'][-1]['after_name']}")
        proposition = (completed + " ∧ " + walked + f" ∧ {stem}_events.length = {scalar['actual_ticks']} ∧ "
                       + aligned + " ∧ " + coupled)
        groups["observed_complete_walk_memory"].append((proposition,
            f"⟨HiaObservedVmComplete.{stem}_complete, HiaActualObservedHeap.{physical['walk_proof']}, "
            f"{stem}_event_count, {stem}_trace_aligned, {stem}_memory_covered, {stem}_memory_coupled⟩"))
    for name, group in sorted(groups.items()):
        lines += ["theorem " + name + " : " + " ∧ ".join("(" + kind + ")" for kind, _ in group) + " :=",
                  "  ⟨" + ", ".join(proof for _, proof in group) + "⟩"]
    lines = [model, COMMAND_BATCH_SOURCE, "namespace HiaActualMemoryEvents",
             *_command_batches(lines), "end HiaActualMemoryEvents"]
    lines += ["#print axioms HiaObservedMemoryEvents." + name for name in sorted(MODEL_THEOREMS)]
    lines += ["#print axioms HiaActualMemoryEvents." + name for name in sorted(THEOREMS)]
    proof = ("\n".join(lines) + "\n").replace("E.", "HiaObservedMemoryEvents.").replace("H.", "HiaObservedResourceHeap.")
    require(len(proof.encode()) <= 2 << 20, "memory coupling proof exceeds the original two MiB bound")
    manifest = {"schema": SCHEMA, "source": source["source"], "model": identity((ROOT / MODEL_PATH).read_bytes()),
        "samples": samples, "finite_theorems": sorted(THEOREMS),
        "scalar_operands_use_existing_complete_environments": True,
        "resource_slots_are_optional_actual_identities": True, "source_events_and_physical_actions_coupled": True,
        "all_original_memory_events_covered": True, "kernel_checked": False,
        "general_evaluator_or_heap_refinement_proved": False, "receipt_authorizes_execution": False}
    require(len(canonical(manifest).encode()) <= 8 << 20, "memory coupling manifest exceeds original observation bound")
    return proof, manifest

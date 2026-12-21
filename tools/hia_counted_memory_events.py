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
MODEL_SHA256 = "9b5a17452881d37cce2c498c72389ec98ca696472df92dd4649c3f0644f61aaa"
WALK_MODEL_PATH = "formal/selected/HiaObservedMemoryWalk.lean"
WALK_MODEL_SHA256 = "711715fcc0bfb322f04855d3b82ef8c87684db113285f03faa786ba4d3c1c065"
DETERMINISM_MODEL_PATH = "formal/selected/HiaObservedHeapDeterminism.lean"
DETERMINISM_MODEL_SHA256 = "f086f438eb8909bc529da3d8b6ba91be51e8e9c6dcae1c001f13f50e073d1838"
ENDPOINT_MODEL_PATH = "formal/selected/HiaObservedMemoryEndpoints.lean"
ENDPOINT_MODEL_SHA256 = "97ad9cfa7a5547528b608b015196061ee7def7d684bb4b58691ea93efd489f22"
DETERMINISM_MODEL_THEOREMS = frozenset({
    "check_fresh_iff", "check_free_iff", "check_access_iff", "step_deterministic_by_action",
    "step_deterministic", "snoc_injective", "walk_deterministic_by_actions", "walk_deterministic",
    "anchored_before_is_only_endpoint", "anchored_after_is_only_endpoint",
})
ENDPOINT_MODEL_THEOREMS = frozenset({
    "endpoint_uniqueness_of_anchored", "endpoint_uniqueness_of_all_anchored",
    "endpoint_uniqueness_from_safe_initial", "every_memory_event_endpoint_uniqueness",
})
WALK_MODEL_THEOREMS = frozenset({
    "take_succ_of_lookup", "take_append_at_length", "take_take_next", "prefix_of_next_take",
    "anchored_of_coupled", "anchored_of_prefix_equation", "all_anchored_append",
    "all_anchored_member", "every_memory_event_anchored", "anchored_before_safe", "anchored_after_safe",
})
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
    "fits_append_left", "fits_from_chunk", "all_fits_append_left", "all_fits_from_chunk",
    "fits_chunk_before_offset", "fits_chunk_after_end",
})
THEOREMS = frozenset({"observed_memory_trace_alignment", "observed_memory_events_coupled",
                      "observed_memory_operand_bounds", "observed_complete_walk_memory",
                      "observed_memory_walk_anchors", "observed_memory_unique_walk_endpoints"})
SCHEMA = "hepta.hia.observed-memory-event-coupling.v1"
ACTION_FOLD_APPEND_LINES = (
    "theorem action_fold_append (before segment : List H.Action) :",
    "    segment.foldl (fun acc action => acc ++ [action]) before = before ++ segment := by",
    "  induction segment generalizing before with",
    "  | nil => exact (List.append_nil before).symm",
    "  | cons action rest ih =>",
    "      exact (ih (before ++ [action])).trans (List.append_assoc before [action] rest)",
)


def model_source():
    raw = (ROOT / MODEL_PATH).read_bytes()
    require(sha256(raw).hexdigest() == MODEL_SHA256, "reviewed memory-event model changed")
    source = raw.decode()
    for imported in ("import HiaObservedResourceHeap\n", "import HiaCountedControlBindings\n"):
        require(source.count(imported) == 1, "memory-event model import differs")
        source = source.replace(imported, "")
    return source


def walk_model_source():
    raw = (ROOT / WALK_MODEL_PATH).read_bytes()
    require(sha256(raw).hexdigest() == WALK_MODEL_SHA256, "reviewed physical-prefix model changed")
    source = raw.decode()
    imported = "import HiaObservedMemoryEvents\n"
    require(source.count(imported) == 1, "physical-prefix model import differs")
    return source.replace(imported, "")


def determinism_model_source():
    raw = (ROOT / DETERMINISM_MODEL_PATH).read_bytes()
    require(sha256(raw).hexdigest() == DETERMINISM_MODEL_SHA256, "reviewed heap determinism model changed")
    source = raw.decode()
    imported = "import HiaObservedMemoryWalk\n"
    require(source.count(imported) == 1, "heap determinism model import differs")
    return source.replace(imported, "")


def endpoint_model_source():
    raw = (ROOT / ENDPOINT_MODEL_PATH).read_bytes()
    require(sha256(raw).hexdigest() == ENDPOINT_MODEL_SHA256, "reviewed memory endpoint model changed")
    source = raw.decode()
    imported = "import HiaObservedHeapDeterminism\n"
    require(source.count(imported) == 1, "memory endpoint model import differs")
    return source.replace(imported, "")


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
        self.lookups_prepared = False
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

    def _prepare_lookups(self):
        if self.lookups_prepared:
            return
        self.lookups_prepared = True
        # Each lemma is checked with an abstract index, before any concrete
        # lookup can cause the elaborator to normalize the whole long list.
        # Later lookups use these named lemmas. The original prefix equations
        # stay transparent to the kernel and are unfolded explicitly here.
        for i, block in enumerate(self.blocks):
            before, after = self.prefixes[i], self.prefixes[i + 1]
            if i:
                self.lines += [f"theorem {after}_lookup_left {{index : Nat}} {{value : {self.kind}}}",
                    f"    (found : {before}[index]? = some value) : {after}[index]? = some value := by",
                    f"  unfold {after}", "  exact E.lookup_append_left_of_some found"]
            self.lines += [f"theorem {after}_lookup_right {{index : Nat}} {{value : {self.kind}}}",
                f"    (found : {block}[index]? = some value) : {after}[{self.offsets[i]} + index]? = some value := by",
                f"  unfold {after}",
                f"  exact E.lookup_append_right_of_length {before}_length found"]
        # Bridge the final alias with an abstract index as well. Otherwise a
        # concrete goal using the alias must still be compared with the last
        # prefix before the first lookup lemma can apply.
        self.lines += [f"theorem {self.name}_lookup {{index : Nat}} {{value : {self.kind}}}",
            f"    (found : {self.prefixes[-1]}[index]? = some value) : {self.name}[index]? = some value := found",
            "attribute [local irreducible] " + " ".join(self.prefixes)]

    def at(self, index):
        require(type(index) is int and 0 <= index < self.offsets[-1], "chunk lookup is outside the original list")
        if index not in self.lookups:
            self._prepare_lookups()
            chunk = next(i for i in range(len(self.blocks)) if self.offsets[i] <= index < self.offsets[i + 1])
            local = index - self.offsets[chunk]
            name = self.name + "_at_" + str(index)
            self.lines += [f"theorem {name} : {self.name}[{index}]? = some ({self.values[chunk][local]}) := by",
                           f"  apply {self.name}_lookup"]
            # Flat tactic syntax still constructs the original append proof;
            # deeply nested applications can overflow the parser's own stack
            # before the kernel has an opportunity to check the term.
            for later in reversed(range(chunk + 1, len(self.blocks))):
                self.lines += [f"  apply {self.prefixes[later + 1]}_lookup_left"]
            self.lines += [f"  exact {self.prefixes[chunk + 1]}_lookup_right (index := {local}) rfl"]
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
        # The original transparent action definitions remain the subject.
        # The general fold theorem replaces only private construction lemmas;
        # each real action is still unfolded and checked at its chunk boundary.
        boundaries = list(dict.fromkeys(chunks.offsets))
        self.lines += ["attribute [local irreducible] " + " ".join(original(i) for i in boundaries),
                       f"theorem {equalities[0]} : {original(0)} = {chunks.prefixes[0]} := by",
                       f"  unfold {original(0)}", "  rfl"]
        for i, values in enumerate(chunks.values):
            start, stop = chunks.offsets[i], chunks.offsets[i + 1]
            split = chunks.blocks[i] + "_original"
            self.lines += [f"theorem {split} : {original(stop)} = {original(start)} ++ {chunks.blocks[i]} := by"]
            if values:
                self.lines += ["  unfold " + " ".join(original(j) for j in reversed(range(start + 1, stop + 1)))]
            self.lines += [f"  exact action_fold_append {original(start)} {chunks.blocks[i]}"]
            name = self.stem + "_original_actions_prefix_" + str(i + 1)
            self.lines += [f"theorem {name} : {original(stop)} = {chunks.prefixes[i + 1]} :=",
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
        events = self.event_chunks
        # All original anchors are checked once against their original short
        # event chunk. Generic append lemmas lift the complete checked chunk
        # to the original event table, with a kernel-checked offset bound.
        for i, block in enumerate(events.blocks):
            before, after = events.prefixes[i:i + 2]
            self.lines += [
                f"theorem {after}_all_fits {{anchors : List E.Anchor}}",
                f"    (checked : anchors.all (E.fits {before}) = true) :",
                f"    anchors.all (E.fits {after}) = true := by",
                f"  unfold {after}", "  exact E.all_fits_append_left checked",
                f"theorem {after}_chunk_fits {{anchors : List E.Anchor}}",
                f"    (checked : anchors.all (E.fitsChunk {events.offsets[i]} {block}) = true) :",
                f"    anchors.all (E.fits {after}) = true := by",
                f"  unfold {after}", f"  exact E.all_fits_from_chunk {before}_length checked"]
        self.lines += [f"theorem {events.name}_all_fits {{anchors : List E.Anchor}}",
            f"    (checked : anchors.all (E.fits {events.prefixes[-1]}) = true) :",
            f"    anchors.all (E.fits {events.name}) = true := checked"]
        # Later byte and call consumers use these same checked lookup bridges,
        # including a source program whose anchors contain no byte operation.
        events._prepare_lookups()
        primitive = self.stem + "_anchor_primitives_prefix_0"
        fits = self.stem + "_anchor_fits_prefix_0"
        predicate = "(E.fits " + self.event_chunks.name + ")"
        self.lines += [f"theorem {primitive} : E.primitiveAnchors {anchors.prefixes[0]} = {ids.prefixes[0]} := rfl",
                       f"theorem {fits} : {anchors.prefixes[0]}.all {predicate} = true := rfl"]
        for i, _ in enumerate(blocks):
            local_fit = self.stem + "_anchor_fits_chunk_" + str(i)
            next_fit = self.stem + "_anchor_fits_prefix_" + str(i + 1)
            local_primitive = self.stem + "_anchor_primitives_chunk_" + str(i)
            next_primitive = self.stem + "_anchor_primitives_prefix_" + str(i + 1)
            self.lines += [f"theorem {local_fit} : {anchors.blocks[i]}.all {predicate} = true := by"]
            self.lines.append(f"  apply {events.name}_all_fits")
            self.lines += [f"  apply {events.prefixes[later + 1]}_all_fits"
                           for later in reversed(range(i + 1, len(events.blocks)))]
            self.lines += [f"  exact {events.prefixes[i + 1]}_chunk_fits rfl",
                f"theorem {next_fit} : {anchors.prefixes[i + 1]}.all {predicate} = true := E.all_append_of_true {fits} {local_fit}",
                f"theorem {local_primitive} : E.primitiveAnchors {anchors.blocks[i]} = {ids.blocks[i]} := rfl",
                f"theorem {next_primitive} : E.primitiveAnchors {anchors.prefixes[i + 1]} = {ids.prefixes[i + 1]} :=",
                f"  (E.primitive_anchors_append {anchors.prefixes[i]} {anchors.blocks[i]}).trans",
                f"    (E.append_equal {primitive} {local_primitive})"]
            fits, primitive = next_fit, next_primitive
        return primitive, fits

    def physical_prefixes(self):
        """Bind each existing Walk prefix to its index in the final actions.

        Lengths and descending take equalities are named once. They reuse
        the original snoc definitions and Walk witnesses, without reducing
        every complete history separately or trusting a Python list index.
        """
        effects = self.physical["effects"]
        require(effects and len(effects) == len(self.anchors), "physical prefix count differs")
        original = lambda index: f"HiaActualObservedHeap.{self.stem}_actions_{index}"
        length = lambda index: self.stem + "_action_length_" + str(index)
        self.initial = "HiaActualObservedHeap." + effects[0]["before_name"]
        self.action_prefix_proofs = {i: self.stem + "_walk_prefix_" + str(i)
                                    for i in range(len(effects) + 1)}
        # The event/action composition already marked the chunk boundaries.
        # Lean rejects setting an already-irreducible declaration again; add
        # only the remaining original prefixes, without weakening validation.
        marked = set(self.action_chunks.offsets)
        remaining = [original(i) for i in range(len(effects) + 1) if i not in marked]
        if remaining:
            self.lines += ["attribute [local irreducible] " + " ".join(remaining)]
        self.lines += [f"theorem {length(0)} : {original(0)}.length = 0 := by",
            f"  unfold {original(0)}", "  rfl"]
        for index, effect in enumerate(effects):
            self.lines += [f"theorem {length(index + 1)} : {original(index + 1)}.length = {index + 1} := by",
                f"  unfold {original(index + 1)}",
                f"  exact E.length_append_of_eq {length(index)} rfl"]
        end = len(effects)
        self.lines += [f"theorem {self.action_prefix_proofs[end]} : {self.actions}.take {end} = {self.actions} :=",
            f"  (congrArg (fun count => {self.actions}.take count) {length(end)}.symm).trans List.take_length"]
        for index in reversed(range(end)):
            self.lines += [f"theorem {self.action_prefix_proofs[index]} : {self.actions}.take {index} = {original(index)} :=",
                f"  W.prefix_of_next_take {length(index)}",
                f"    ({self.action_prefix_proofs[index + 1]}.trans (by unfold {original(index + 1)}; rfl))"]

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
        self.lines += [f"theorem {name}_anchored : W.PhysicalAnchored {self.initial} {self.actions} {name} :=",
            f"  W.anchored_of_prefix_equation {name}_coupled {self.action_prefix_proofs[effect_index]}.symm",
            f"    HiaActualObservedHeap.{self.stem}_walk_{effect_index}"]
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
            "physical_anchor_proof": name + "_anchored",
            "physical_prefix_equality": self.action_prefix_proofs[effect_index],
            "physical_prefix_walk": "HiaActualObservedHeap." + self.stem + "_walk_" + str(effect_index),
            "step_proof_reused_from": reused,
            "bound_proof": name + "_value_bound", "bound_proposition": bound})

    def render(self):
        self.event_list()
        return self.render_memory()

    def render_memory(self):
        self.physical_prefixes()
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
        anchored = self.stem + "_memory_anchored_prefix_0"
        predicate = f"E.AllCoupled {1 << 64} {self.stem}_events {self.stem}_anchors {self.actions}"
        anchor_predicate = f"W.AllAnchored {self.initial} {self.actions}"
        self.lines += [f"theorem {mapped} : {records.prefixes[0]}.map E.Occurrence.event = {self.memory_ids.prefixes[0]} := rfl",
                       f"theorem {coupled} : {predicate} {records.prefixes[0]} := True.intro",
                       f"theorem {anchored} : {anchor_predicate} {records.prefixes[0]} := True.intro"]
        for i, block in enumerate(blocks):
            local_map = self.stem + "_memory_map_chunk_" + str(i)
            next_map = self.stem + "_memory_map_prefix_" + str(i + 1)
            local_coupled = self.stem + "_memory_coupled_chunk_" + str(i)
            next_coupled = self.stem + "_memory_coupled_prefix_" + str(i + 1)
            local_anchored = self.stem + "_memory_anchored_chunk_" + str(i)
            next_anchored = self.stem + "_memory_anchored_prefix_" + str(i + 1)
            checked = "⟨" + ", ".join(row["coupled_proof"] for row in block) + ", True.intro⟩" if block else "True.intro"
            checked_anchors = "⟨" + ", ".join(row["physical_anchor_proof"] for row in block) + ", True.intro⟩" if block else "True.intro"
            self.lines += [f"theorem {local_map} : {records.blocks[i]}.map E.Occurrence.event = {self.memory_ids.blocks[i]} := rfl",
                f"theorem {next_map} : {records.prefixes[i + 1]}.map E.Occurrence.event = {self.memory_ids.prefixes[i + 1]} :=",
                f"  List.map_append.trans (E.append_equal {mapped} {local_map})",
                f"theorem {local_coupled} : {predicate} {records.blocks[i]} := {checked}",
                f"theorem {next_coupled} : {predicate} {records.prefixes[i + 1]} := E.all_coupled_append {coupled} {local_coupled}",
                f"theorem {local_anchored} : {anchor_predicate} {records.blocks[i]} := {checked_anchors}",
                f"theorem {next_anchored} : {anchor_predicate} {records.prefixes[i + 1]} := W.all_anchored_append {anchored} {local_anchored}"]
            mapped, coupled = next_map, next_coupled
            anchored = next_anchored
        self.lines += [f"theorem {self.stem}_memory_covered : E.Covered {self.stem}_events {self.stem}_memory :=",
                       f"  {mapped}.trans {self.memory_scan_proof}.symm",
            f"theorem {self.stem}_memory_coupled : {predicate} {self.stem}_memory := {coupled}",
            f"theorem {self.stem}_memory_anchored : {anchor_predicate} {self.stem}_memory := {anchored}"]
        self.lines += [f"theorem {self.stem}_memory_endpoints_unique :",
            f"    ∀ occurrence ∈ {self.stem}_memory, U.EndpointUniqueness {self.initial} {self.actions} occurrence :=",
            f"  U.endpoint_uniqueness_from_safe_initial HiaActualObservedHeap.{self.stem}_initial_safe",
            f"    {self.stem}_memory_anchored"]
        return {"index": self.index, "events": self.events, "anchors": self.anchors, "memory": self.records,
            "walk_actions": self.actions, "trace_alignment_proof": self.stem + "_trace_aligned",
            "source_memory_event_coverage_proof": self.stem + "_memory_covered",
            "all_coupled_proof": self.stem + "_memory_coupled",
            "all_anchored_proof": self.stem + "_memory_anchored",
            "all_endpoints_unique_proof": self.stem + "_memory_endpoints_unique",
            "physical_initial_safe_proof": "HiaActualObservedHeap." + self.stem + "_initial_safe",
            "physical_initial_state": self.initial,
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
    lines = [model_source(), walk_model_source(), determinism_model_source(), endpoint_model_source(),
             "namespace HiaActualMemoryEvents",
              "open HiaObservedMemoryEvents HiaObservedMemoryWalk HiaObservedMemoryEndpoints HiaActualObservedHeap",
              *ACTION_FOLD_APPEND_LINES]
    samples, groups, shared = [], {name: [] for name in THEOREMS}, {"steps": {}}
    pending = []
    # Check every event/anchor table before elaborating the byte-state witnesses.
    # These declarations are independent of the per-event scalar/heap terms.
    # Keeping the two phases separate avoids accumulating those terms while
    # checking the longest original table. Every declaration, sample and event
    # remains present; public manifests and final conjunctions keep their order.
    for index, (observation, scalar, physical) in enumerate(zip(
            observations, complete_manifest["samples"], heap_manifest["samples"], strict=True)):
        sample = _Sample(source, observation, scalar, physical, index, shared)
        sample.event_list(); lines += sample.lines
        pending.append((sample, len(sample.lines), scalar, physical))
    for sample, prepared_lines, scalar, physical in pending:
        record = sample.render_memory(); samples.append(record); lines += sample.lines[prepared_lines:]
        stem = sample.stem
        aligned = f"E.TraceAligned {stem}_events {stem}_anchors {sample.actions}"
        coupled = (f"E.Covered {stem}_events {stem}_memory ∧ "
            f"E.AllCoupled {1 << 64} {stem}_events {stem}_anchors {sample.actions} {stem}_memory")
        anchored = f"W.AllAnchored {sample.initial} {sample.actions} {stem}_memory"
        groups["observed_memory_trace_alignment"].append((aligned, stem + "_trace_aligned"))
        groups["observed_memory_events_coupled"].append((coupled,
            f"⟨{stem}_memory_covered, {stem}_memory_coupled⟩"))
        groups["observed_memory_walk_anchors"].append((anchored, stem + "_memory_anchored"))
        unique_endpoints = (f"∀ occurrence ∈ {stem}_memory, "
            f"U.EndpointUniqueness {sample.initial} {sample.actions} occurrence")
        groups["observed_memory_unique_walk_endpoints"].append((unique_endpoints, stem + "_memory_endpoints_unique"))
        for row in sample.records:
            groups["observed_memory_operand_bounds"].append((row["bound_proposition"], row["bound_proof"]))
        completed = ("HiaCountedMeteredControl.Complete HiaActualCountedLoopControl.observedMeteredProgram "
            f"{1 << 64} HiaObservedVmComplete.{scalar['visits'][0]['before']} "
            f"HiaObservedVmComplete.{scalar['visits'][-1]['after']} {scalar['complete_cycles']} {scalar['actual_ticks']}")
        walked = (f"H.Walk HiaActualObservedHeap.{physical['effects'][0]['before_name']} {sample.actions} "
                  f"HiaActualObservedHeap.{physical['effects'][-1]['after_name']}")
        proposition = (completed + " ∧ " + walked + f" ∧ {stem}_events.length = {scalar['actual_ticks']} ∧ "
                       + aligned + " ∧ " + coupled + " ∧ " + anchored)
        groups["observed_complete_walk_memory"].append((proposition,
            f"⟨HiaObservedVmComplete.{stem}_complete, HiaActualObservedHeap.{physical['walk_proof']}, "
            f"{stem}_event_count, {stem}_trace_aligned, {stem}_memory_covered, {stem}_memory_coupled, {stem}_memory_anchored⟩"))
    for name, group in sorted(groups.items()):
        heap._checked_group(lines, name, group)
    lines += ["end HiaActualMemoryEvents"]
    lines += ["#print axioms HiaObservedMemoryEvents." + name for name in sorted(MODEL_THEOREMS)]
    lines += ["#print axioms HiaObservedMemoryWalk." + name for name in sorted(WALK_MODEL_THEOREMS)]
    lines += ["#print axioms HiaObservedHeapDeterminism." + name for name in sorted(DETERMINISM_MODEL_THEOREMS)]
    lines += ["#print axioms HiaObservedMemoryEndpoints." + name for name in sorted(ENDPOINT_MODEL_THEOREMS)]
    lines += ["#print axioms HiaActualMemoryEvents." + name for name in sorted(THEOREMS)]
    # Namespace resolution keeps the exact original constants while avoiding
    # repeated long qualifiers in the bounded certificate source. Public
    # manifest names and the complete axiom audit remain fully qualified.
    proof = ("\n".join(lines) + "\n").replace("E.", "").replace("W.", "").replace("U.", "").replace("H.", "HiaObservedResourceHeap.")
    start, end = proof.index("namespace HiaActualMemoryEvents\n"), proof.index("end HiaActualMemoryEvents\n")
    proof = proof[:start] + proof[start:end].replace("HiaActualObservedHeap.", "") + proof[end:]
    require(len(proof.encode()) <= 2 << 20, "memory coupling proof exceeds the original two MiB bound")
    manifest = {"schema": SCHEMA, "source": source["source"], "model": identity((ROOT / MODEL_PATH).read_bytes()),
        "physical_prefix_model": identity((ROOT / WALK_MODEL_PATH).read_bytes()),
        "heap_determinism_model": identity((ROOT / DETERMINISM_MODEL_PATH).read_bytes()),
        "memory_endpoint_model": identity((ROOT / ENDPOINT_MODEL_PATH).read_bytes()),
        "samples": samples, "finite_theorems": sorted(THEOREMS),
        "scalar_operands_use_existing_complete_environments": True,
        "resource_slots_are_optional_actual_identities": True, "source_events_and_physical_actions_coupled": True,
        "all_original_memory_events_covered": True, "kernel_checked": False,
        "same_walk_prefix_obligations_explicit": True,
        "same_walk_endpoint_uniqueness_obligations_explicit": True,
        "general_evaluator_or_heap_refinement_proved": False, "receipt_authorizes_execution": False}
    require(len(canonical(manifest).encode()) <= 8 << 20, "memory coupling manifest exceeds original observation bound")
    return proof, manifest

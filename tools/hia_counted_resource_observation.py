"""Bounded read-only observation of the original VM's physical resources.

The scalar/tick and resource observations come from one ordinary public run.
Object IDs name retained Python identities, never static SSA names. Inactive
objects remain in the evidence, including their actual cleared owner bytes.
This finite evidence is not a refinement theorem for the Python evaluator.
"""
from __future__ import annotations

import dis
import sys
from types import CodeType, FunctionType

from tools.hia_capability_trace import canonical, identity, require
from tools import hia_counted_vm_observation as scalar

SCHEMA = "hepta.hia.counted-original-resource-observation.v1"
COUNTERS = ("allocations", "frees", "allocation_attempts", "owner_count", "drops",
            "live_bytes", "peak_bytes", "loans_started", "loans_ended")


def _record_classes(runtime):
    """Pin generated dataclass initializers to independent assignment-only code."""
    result = []
    fields = ((runtime._Owner, ("ident", "data", "active")),
              (runtime._View, ("parent", "mutable", "active")))
    for cls, names in fields:
        require(type(cls) is type and cls.__bases__ == (object,)
                and tuple(cls.__dataclass_fields__) == names
                and cls.__getattribute__ is object.__getattribute__
                and cls.__setattr__ is object.__setattr__ and cls.__new__ is object.__new__
                and "__del__" not in cls.__dict__ and cls.__module__ == runtime.__name__,
                "original resource class changed")
        source = "def __init__(self, " + ", ".join(names[:-1]) + ", active=True):\n" + "".join(
            "    self." + name + " = " + name + "\n" for name in names)
        expected = next(c for c in compile(source, "<resource-constructor-shape>", "exec").co_consts
                        if type(c) is CodeType)
        actual = cls.__init__
        def shape(code):
            return tuple(getattr(code, name) for name in ("co_code", "co_consts", "co_names", "co_varnames",
                         "co_argcount", "co_kwonlyargcount", "co_posonlyargcount", "co_freevars", "co_cellvars"))
        require(type(actual) is FunctionType and actual.__defaults__ == (True,)
                and actual.__kwdefaults__ is None and actual.__closure__ is None
                and shape(actual.__code__) == shape(expected), "original resource constructor changed")
        result.append(actual)
    return tuple(result)


def _normal_return(frame):
    return frame.f_code.co_code[frame.f_lasti] in {
        dis.opmap[name] for name in ("RETURN_VALUE", "RETURN_CONST") if name in dis.opmap}


class _Resources:
    def __init__(self, runtime, frame_ids, active_frames):
        self.runtime, self.frame_ids, self.active_frames = runtime, frame_ids, active_frames
        self.objects, self.identities = [], {}
        self.storages, self.storage_identities = [], {}
        self.snapshots, self.effects, self.calls, self.returns, self.ticks = [], [], [], [], []
        self.pending, self.forwarding = {}, {}
        self.byte_count = 0

    def register(self, value, chain=()):
        require(type(value) in (self.runtime._Owner, self.runtime._View), "unselected physical resource kind")
        require(id(value) not in chain, "observed resource parent cycle")
        if id(value) in self.identities:
            index = self.identities[id(value)]
            require(self.objects[index] is value, "retained resource identity changed")
            return index
        if type(value) is self.runtime._View:
            require(set(vars(value)) == {"parent", "mutable", "active"}
                    and type(value.mutable) is type(value.active) is bool, "observed view fields changed")
            self.register(value.parent, chain + (id(value),))
        else:
            require(set(vars(value)) == {"ident", "data", "active"}
                    and type(value.ident) is int and type(value.data) is bytearray
                    and type(value.active) is bool, "observed owner fields changed")
        require(len(self.objects) < scalar.MAX_EVENTS, "observed physical resource inventory exceeds its bound")
        index = len(self.objects)
        self.identities[id(value)] = index
        self.objects.append(value)
        return index

    def scan(self, values):
        for value in values:
            if type(value) in (self.runtime._Owner, self.runtime._View):
                self.register(value)

    def values(self, values):
        return [{"resource": self.register(value)} if type(value) in (self.runtime._Owner, self.runtime._View)
                else {"scalar": value} for value in values]

    def storage(self, data):
        require(type(data) is bytearray, "observed owner storage is not an exact bytearray")
        if id(data) in self.storage_identities:
            index = self.storage_identities[id(data)]
            require(self.storages[index] is data, "retained physical storage identity changed")
            return index
        require(len(self.storages) < scalar.MAX_EVENTS, "physical storage inventory exceeds its bound")
        index = len(self.storages)
        self.storage_identities[id(data)] = index; self.storages.append(data)
        return index

    def snapshot(self, machine, extra=()):
        require(type(machine.owners) is dict and machine.chains == {},
                "physical observation selects non-chain owned buffers")
        self.scan(machine.owners.values()); self.scan(extra)
        frames = []
        for frame in self.active_frames:
            local = frame.f_locals
            self.scan(local["arguments"])
            environment = local.get("env", {})
            self.scan(environment.values()); self.scan(local.get("values", []))
            frames.append({"frame": self.frame_ids[frame], "function": local["fn"]["name"],
                           "block": local.get("current"),
                           "environment": {name: self.register(value) for name, value in environment.items()
                                           if type(value) in (self.runtime._Owner, self.runtime._View)},
                           "scalars": {name: value for name, value in environment.items()
                                       if type(value) not in (self.runtime._Owner, self.runtime._View)},
                           "arguments": self.values(local["arguments"])})
        objects = []
        copied_extent = sum(len(value.data) for value in self.objects if type(value) is self.runtime._Owner)
        # Even the shortest JSON byte list needs at least two characters per
        # byte (apart from an empty-list constant). Refuse before list copies.
        require(2 * copied_extent <= scalar.MAX_BYTES - self.byte_count,
                "physical byte snapshots exceed the remaining original observation bound")
        for index, value in enumerate(self.objects):
            if type(value) is self.runtime._Owner:
                objects.append({"id": index, "kind": "owner", "ident": value.ident,
                                "active": value.active, "storage": self.storage(value.data), "data": list(value.data)})
            else:
                objects.append({"id": index, "kind": "view", "parent": self.register(value.parent),
                                "active": value.active, "mutable": value.mutable})
        row = {"objects": objects, "owner_registry": [{"ident": key, "resource": self.register(value)}
                for key, value in machine.owners.items()], "counters": {name: getattr(machine, name) for name in COUNTERS},
               "frames": frames, "step_counter": machine.steps}
        self.byte_count += len(canonical(row).encode())
        require(self.byte_count <= scalar.MAX_BYTES, "physical snapshots exceed the original observation byte bound")
        self.snapshots.append(row)
        return len(self.snapshots) - 1


def observe(raw, source, arguments, *, max_steps):
    """Observe original entry/ticks/operations/forwarded-return construction."""
    from hepta import hia_program_runtime as runtime
    require(sys.implementation.name == "cpython" and sys.getprofile() is None and sys.gettrace() is None,
            "resource observation needs an otherwise uninstrumented CPython thread")
    require(type(raw) is bytes and identity(raw) == source["source"], "original counted source changed")
    function = source["resource_trace"]["function"]
    path, before, sites = scalar._source_sites(runtime)
    methods = (runtime._Machine.invoke, runtime._Machine.operation, runtime._Machine.tick, runtime.execute_program)
    constructors = _record_classes(runtime)
    invoke_code, operation_code, tick_code = (method.__code__ for method in methods[:3])
    view_init_code = constructors[1].__code__
    frames, events, identities, active = [], [], {}, []
    resources = _Resources(runtime, identities, active)
    selected_machine = None

    def profile(frame, event, argument):
        nonlocal selected_machine
        if frame.f_code is invoke_code and event == "call":
            state = frame.f_locals
            machine, fn = state["self"], state["fn"]
            require(type(machine) is runtime._Machine and machine.functions[fn["name"]] is fn,
                    "observed invocation is not the original machine's function")
            if selected_machine is None:
                selected_machine = machine
                require(machine.program.canonical_json == source["resource_trace"]["canonical_core_text"],
                        "actual interpreter admission differs from the counted source")
            require(machine is selected_machine and len(frames) < scalar.MAX_FRAMES,
                    "original VM frame inventory changed or exceeded its bound")
            parent_frame = frame.f_back
            if parent_frame.f_code is operation_code:
                caller = parent_frame.f_back
                require(caller in identities and events and events[-1]["role"] == "operation",
                        "callee has no original calling instruction")
                parent, call_event = identities[caller], len(events) - 1
            else:
                require(not frames and parent_frame.f_code is methods[3].__code__,
                        "observed entry came from another caller")
                parent = call_event = None
            row = {"id": len(frames), "parent": parent, "call_event": call_event,
                   "function": fn["name"], "depth": state["depth"],
                   "scalar_arguments": scalar._arguments(runtime, fn, state["arguments"])}
            identities[frame] = row["id"]; frames.append(row); active.append(frame)
        elif frame.f_code is tick_code and event == "call":
            caller = frame.f_back
            require(caller.f_code is invoke_code and caller in identities,
                    "selected VM used a tick outside its observed invocation")
            state, machine = caller.f_locals, frame.f_locals["self"]
            require(machine is selected_machine and len(events) < scalar.MAX_EVENTS,
                    "original VM event inventory changed or exceeded its bound")
            role = sites.get(caller.f_lineno)
            require(role is not None, "actual tick has no reviewed source callsite")
            row = {"index": len(events), "frame": identities[caller], "role": role,
                   "source_line": caller.f_lineno, "step_before": machine.steps,
                   "block": None, "operation": None, "scalars": {}}
            if role != "entry":
                block = state["block"]
                require(block["id"] == state["current"], "original block identity changed")
                row.update(block=block["id"], scalars=scalar._scalars(runtime, block, state["env"]))
                if role == "operation":
                    found = [i for i, op in enumerate(block["ops"]) if op is state["ins"]]
                    require(len(found) == 1, "original instruction is not uniquely in its source block")
                    row["operation"] = found[0]
            events.append(row)
            resources.ticks.append(resources.snapshot(machine))
        elif frame.f_code is operation_code and event == "call":
            caller = frame.f_back
            require(caller in identities and events[-1]["frame"] == identities[caller]
                    and events[-1]["role"] == "operation", "resource operation lacks its original tick")
            local = frame.f_locals
            resources.pending[frame] = {"event": len(events) - 1, "frame": identities[caller],
                "block": events[-1]["block"], "operation": events[-1]["operation"],
                "instruction": local["ins"], "arguments": resources.values([local["env"][n] for n in local["ins"]["args"]]),
                "before": resources.snapshot(selected_machine), "effect_start": len(resources.effects)}
        elif frame.f_code is operation_code and event == "return":
            row = resources.pending.pop(frame)
            if not _normal_return(frame):
                return
            row["results"] = resources.values(frame.f_locals["result"])
            row["after"] = resources.snapshot(selected_machine, frame.f_locals["result"])
            if row["instruction"]["op"] == "call":
                row["effect_stop"] = len(resources.effects); resources.calls.append(row)
            else:
                row["kind"] = "operation"; resources.effects.append(row)
        elif frame.f_code is view_init_code and event == "call" and frame.f_back.f_code is invoke_code:
            caller = frame.f_back
            state = caller.f_locals
            require(caller in identities and state["term"]["op"] == "ret"
                    and events[-1]["frame"] == identities[caller] and events[-1]["role"] == "terminator",
                    "forwarded view has no original return terminator")
            resources.forwarding[frame] = {"kind": "forwarded_return", "event": len(events) - 1,
                "frame": identities[caller], "return_slot": state["index"], "source_line": caller.f_lineno,
                "return_values_before": resources.values(state["values"]),
                "before": resources.snapshot(selected_machine)}
        elif frame.f_code is view_init_code and event == "return" and frame in resources.forwarding:
            row = resources.forwarding.pop(frame)
            if not _normal_return(frame):
                return
            value = frame.f_locals["self"]
            row["resource"] = resources.register(value)
            row["after"] = resources.snapshot(selected_machine, [value])
            resources.effects.append(row)
        elif frame.f_code is invoke_code and event == "return":
            if _normal_return(frame):
                require(type(argument) is list, "normal invocation returned a non-list")
                resources.returns.append({"frame": identities[frame], "event": len(events) - 1,
                    "values": resources.values(argument), "snapshot": resources.snapshot(selected_machine, argument)})
            require(active and active[-1] is frame, "original invocation stack changed")
            active.pop()

    try:
        sys.setprofile(profile)
        result = runtime.execute_program(raw, function, arguments, max_steps=max_steps)
    finally:
        sys.setprofile(None)
        active.clear(); identities.clear()
    require((runtime._Machine.invoke, runtime._Machine.operation, runtime._Machine.tick, runtime.execute_program) == methods
            and _record_classes(runtime) == constructors and path.read_bytes() == before,
            "original evaluator or resource constructors changed during observation")
    scalar._source_sites(runtime)
    observation = {"schema": scalar.SCHEMA, "source": identity(raw), "function": function,
        "arguments": list(arguments), "max_steps": max_steps, "runtime_source": identity(before),
        "tick_sites": sites, "frames": frames, "events": events, "result": result,
        "normal_execution_only": True, "evaluator_methods_replaced": False,
        "general_evaluator_refinement_proved": False}
    observation["control_summary"] = scalar.validate(source, observation)
    combined = {"schema": SCHEMA, "original_scalar_observation": observation,
        "snapshots": resources.snapshots, "effects": resources.effects, "calls": resources.calls,
        "returns": resources.returns, "tick_snapshots": resources.ticks,
        "strong_references_retained_until_observation_end": True,
        "evaluator_or_constructor_methods_replaced": False, "general_evaluator_or_heap_refinement_proved": False}
    require(len(canonical(combined).encode()) <= scalar.MAX_BYTES,
            "combined physical observation exceeds the original byte bound")
    return combined

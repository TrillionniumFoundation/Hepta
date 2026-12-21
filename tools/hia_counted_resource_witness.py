"""Same-run physical bytes/loans; closed-entry Capability fields are projections.

external=False and origin=None are mathematical closed-entry annotations, not
pretended VM fields. Physical roots follow the actual observed parent graph.
"""
from __future__ import annotations
from copy import deepcopy
import ast
import json
from hepta import hia_program_runtime as runtime
from tools.hia_capability_trace import canonical, require
from tools import hia_counted_vm_observation as scalar
from tools import hia_counted_resource_observation as observer

SCALAR_OPS = frozenset({"const", "int.add.wrap", "int.sub.wrap", "compare.lt"})
RESOURCE_OPS = frozenset({"buffer.new", "borrow.read", "borrow.mut", "loan.end",
                          "owner.drop", "buffer.load", "buffer.store"})

def _natural(value):
    require(type(value) is int and value >= 0, "observed natural is not an exact nonnegative integer")
    return value

def _reference(value, limit, field):
    require(type(value) is int and 0 <= value < limit,
            "exact physical reference required: " + field)

def _encoded(values, objects, field):
    require(type(values) is list, "physical encoded value list differs: " + field)
    for value in values:
        require(type(value) is dict and set(value) in ({"resource"}, {"scalar"}),
                "physical encoded value shape differs: " + field)
        if "resource" in value:
            _reference(value["resource"], len(objects), field + ".resource")
        else:
            require(type(value["scalar"]) in (int, bool), "physical scalar representation differs: " + field)

def _reference_shapes(snapshots, effects, calls, returns, frames, events):
    """Reject bool/int aliases before equality or list-index comparisons.

    These checks describe the observer's retained JSON, not a changed VM
    acceptance rule. The source-specific scalar/resource type checks below
    remain mandatory; this pass only makes every secondary reference exact.
    """
    for snap in snapshots:
        require(type(snap) is dict and set(snap) == {
            "objects", "owner_registry", "counters", "frames", "step_counter"},
            "physical snapshot shape differs")
        objects = snap["objects"]
        require(type(objects) is list and type(snap["owner_registry"]) is list
                and type(snap["frames"]) is list and type(snap["counters"]) is dict,
                "physical snapshot inventories differ")
        for owner in snap["owner_registry"]:
            require(type(owner) is dict and set(owner) == {"ident", "resource"},
                    "owner registry entry shape differs")
            _reference(owner["ident"], len(objects) + 1, "owner_registry.ident")
            require(owner["ident"] > 0, "owner registry identity is not positive")
            _reference(owner["resource"], len(objects), "owner_registry.resource")
        for frame in snap["frames"]:
            require(type(frame) is dict and set(frame) == {
                "frame", "function", "block", "environment", "scalars", "arguments"},
                "physical frame shape differs")
            _reference(frame["frame"], len(frames), "snapshot.frame")
            require(type(frame["function"]) is str and
                    (frame["block"] is None or type(frame["block"]) is str)
                    and type(frame["environment"]) is dict and type(frame["scalars"]) is dict
                    and all(type(name) is str for name in frame["environment"] | frame["scalars"]),
                    "physical frame environment shape differs")
            for value in frame["environment"].values():
                _reference(value, len(objects), "snapshot.environment")
            _encoded(frame["arguments"], objects, "snapshot.arguments")
    for row in effects + calls:
        require(type(row) is dict, "physical effect shape differs")
        for field, limit in (("event", len(events)), ("frame", len(frames)),
                             ("before", len(snapshots)), ("after", len(snapshots))):
            _reference(row.get(field), limit, "effect." + field)
        before, after = snapshots[row["before"]]["objects"], snapshots[row["after"]]["objects"]
        if row.get("kind") == "forwarded_return":
            require(set(row) == {"kind", "event", "frame", "return_slot", "source_line",
                                "return_values_before", "before", "resource", "after"},
                    "forwarded return shape differs")
            _encoded(row["return_values_before"], before, "forwarded.values")
            _reference(row["return_slot"], len(row["return_values_before"]), "forwarded.return_slot")
            _reference(row["resource"], len(after), "forwarded.resource")
            _natural(row["source_line"])
        else:
            fields = {"event", "frame", "block", "operation", "instruction", "arguments",
                      "before", "effect_start", "results", "after"}
            expected = fields | ({"kind"} if row.get("kind") == "operation" else {"effect_stop"})
            require(set(row) == expected and type(row["block"]) is str,
                    "physical operation shape differs")
            _reference(row["operation"], scalar.MAX_EVENTS, "effect.operation")
            _reference(row["effect_start"], len(effects) + 1, "effect.effect_start")
            if "effect_stop" in row:
                _reference(row["effect_stop"], len(effects) + 1, "call.effect_stop")
            _encoded(row["arguments"], before, "effect.arguments")
            _encoded(row["results"], after, "effect.results")
    for row in returns:
        require(type(row) is dict and set(row) == {"frame", "event", "values", "snapshot"},
                "physical return shape differs")
        for field, limit in (("frame", len(frames)), ("event", len(events)), ("snapshot", len(snapshots))):
            _reference(row[field], limit, "return." + field)
        _encoded(row["values"], snapshots[row["snapshot"]]["objects"], "return.values")

def _full(frame):
    require(not (set(frame["environment"]) & set(frame["scalars"])), "resource/scalar environment overlap")
    return {n: {"resource": v} for n, v in frame["environment"].items()} | {
        n: {"scalar": v} for n, v in frame["scalars"].items()}

def _typed(value, typ, objects):
    require(type(value) is dict, "observed binding is not an exact encoded value")
    if typ in runtime.SCALARS:
        require(set(value) == {"scalar"} and runtime.scalar_value_valid(value["scalar"], typ),
                "observed binding changed scalar type")
        return
    require(set(value) == {"resource"} and type(value["resource"]) is int
            and 0 <= value["resource"] < len(objects), "observed binding lacks an exact physical identity")
    obj = objects[value["resource"]]
    require(obj["active"] and ((typ == "buffer" and obj["kind"] == "owner") or
            (typ in {"readbuf", "mutbuf"} and obj["kind"] == "view" and
             (typ == "readbuf" or obj["mutable"]))), "observed binding violates its accepted resource type")

def _root(objects, name):
    seen = set()
    while True:
        require(type(name) is int and 0 <= name < len(objects) and name not in seen,
                "physical resource path is incomplete or cyclic")
        seen.add(name); value = objects[name]
        require(value["active"], "active resource has an inactive ancestor")
        if value["kind"] == "owner":
            return name
        name = value["parent"]

def project(snapshot):
    caps, heap = [], []
    for obj in reversed(snapshot["objects"]):
        if not obj["active"]:
            continue
        owner = obj["kind"] == "owner"
        caps.append({"name": obj["id"], "root": _root(snapshot["objects"], obj["id"]),
                     "parent": None if owner else obj["parent"],
                     "kind": 0 if owner else 3 if obj["mutable"] else 2,
                     "external": False, "origin": None})
        if owner:
            heap.append([obj["id"], list(obj["data"])])
    return {"caps": caps, "heap": heap}

def _primitive(row, snapshots):
    before, after = (snapshots[row[key]]["objects"] for key in ("before", "after"))
    expected = deepcopy(before)
    next_storage = 1 + max((obj["storage"] for obj in before if obj["kind"] == "owner"), default=-1)
    if row["kind"] == "forwarded_return":
        fresh = after[row["resource"]]
        require(row["resource"] == len(before) and fresh["kind"] == "view",
                "forwarded return did not create one fresh physical view")
        _root(before, fresh["parent"]); expected.append(fresh)
        action = {"kind": "borrow_mut" if fresh["mutable"] else "borrow_read",
                  "source": fresh["parent"], "name": fresh["id"]}
    else:
        op, args, result = row["instruction"]["op"], row["arguments"], row["results"]
        require(op in SCALAR_OPS | RESOURCE_OPS, "operation is outside the selected byte/loan witness")
        def resource(index):
            require(set(args[index]) == {"resource"}, "resource argument is not an observed object")
            name = _natural(args[index]["resource"]); _root(before, name)
            return name
        def number(index):
            require(set(args[index]) == {"scalar"}, "resource argument is not an observed scalar")
            return _natural(args[index]["scalar"])
        if op in SCALAR_OPS:
            action = {"kind": "stutter"}
        elif op == "buffer.new":
            size = number(0)
            require(size <= scalar.MAX_BYTES and result == [{"resource": len(before)}],
                    "allocated owner identity or bounded observed extent differs")
            expected.append({"id": len(before), "kind": "owner", "ident": 1 + sum(
                obj["kind"] == "owner" for obj in before), "active": True,
                "storage": next_storage, "data": [0] * size})
            action = {"kind": "allocate", "name": len(before), "size": size}
        elif op in {"borrow.read", "borrow.mut"}:
            name = resource(0)
            require(result == [{"resource": len(before)}], "borrowed view has another physical identity")
            expected.append({"id": len(before), "kind": "view", "parent": name,
                             "active": True, "mutable": op == "borrow.mut"})
            action = {"kind": "borrow_mut" if op == "borrow.mut" else "borrow_read",
                      "source": name, "name": len(before)}
        elif op in {"loan.end", "owner.drop"}:
            name = resource(0)
            require(before[name]["kind"] == ("view" if op == "loan.end" else "owner") and result == [],
                    "resource consumption selected another physical kind")
            expected[name]["active"] = False
            if op == "owner.drop":
                expected[name]["data"] = []
                expected[name]["storage"] = next_storage
            action = {"kind": "end" if op == "loan.end" else "drop", "source": name}
        else:
            name, index = resource(0), number(1)
            root = _root(before, name); data = before[root]["data"]
            require(before[name]["kind"] == "view" and index < len(data),
                    "byte access lacks a live view or an in-bounds observed index")
            if op == "buffer.load":
                require(result == [{"scalar": data[index]}], "actual load differs from observed heap byte")
                action = {"kind": "read", "source": name, "index": index, "value": data[index]}
            else:
                value = number(2)
                require(before[name]["mutable"] and value < 256 and result == [],
                        "byte store lacks observed mutability or a valid byte")
                expected[root]["data"][index] = value
                action = {"kind": "write", "source": name, "index": index, "value": value}
    require(after == expected, "actual physical delta differs from the selected operation")
    return {"event": row["event"], "frame": row["frame"], "kind": row["kind"],
            "before_snapshot": row["before"], "after_snapshot": row["after"],
            "before": project(snapshots[row["before"]]), "after": project(snapshots[row["after"]]), "action": action}

def _objects(vm, snapshots, primitive_changes, constructor_after):
    owners, sizes, previous, peak, storages = {}, {}, [], 0, set()
    for index, current in enumerate(snapshots):
        objects = current["objects"]
        require(type(objects) is list and len(previous) <= len(objects) <= scalar.MAX_EVENTS
                and type(current["step_counter"]) is int and 0 <= current["step_counter"] <= vm["max_steps"]
                and (index == 0 or snapshots[index - 1]["step_counter"] <= current["step_counter"]),
                "physical object/step inventory decreased")
        for name, obj in enumerate(objects):
            require(type(obj) is dict and type(obj["id"]) is int and obj["id"] == name
                    and type(obj["active"]) is bool, "physical identity/liveness is malformed")
            if obj["kind"] == "owner":
                require(set(obj) == {"id", "kind", "ident", "active", "storage", "data"}
                        and type(obj["ident"]) is int and obj["ident"] > 0 and type(obj["data"]) is list
                        and type(obj["storage"]) is int and obj["storage"] >= 0
                        and all(type(b) is int and 0 <= b < 256 for b in obj["data"])
                        and (obj["active"] or obj["data"] == []), "observed owner fields differ")
                if name not in owners:
                    require(obj["active"] and obj["ident"] == len(owners) + 1, "owner allocation inventory changed")
                    owners[name] = obj["ident"]; sizes[name] = len(obj["data"])
                require(obj["ident"] == owners[name] and (not obj["active"] or len(obj["data"]) == sizes[name]),
                        "owner identity/allocated extent changed")
                if obj["storage"] not in storages:
                    require(obj["storage"] == len(storages), "physical bytearray identity inventory changed")
                    storages.add(obj["storage"])
            else:
                require(obj["kind"] == "view" and set(obj) == {"id", "kind", "parent", "active", "mutable"}
                        and type(obj["parent"]) is int and 0 <= obj["parent"] < name
                        and type(obj["mutable"]) is bool, "observed view fields differ")
            if name < len(previous):
                old = previous[name]
                require(obj["kind"] == old["kind"] and (old["active"] or not obj["active"])
                        and (obj["kind"] == "owner" or (obj["parent"], obj["mutable"]) == (old["parent"], old["mutable"])),
                        "resource resurrected or changed parent/permission")
            if obj["active"]:
                _root(objects, name)
        if index not in primitive_changes:
            require(objects == previous, "unaccounted resource/heap mutation between original operations")
        registry = [{"ident": o["ident"], "resource": o["id"]} for o in objects if o["kind"] == "owner" and o["active"]]
        require(current["owner_registry"] == registry, "owner registry is not the complete observed live heap")
        live_storage = [o["storage"] for o in objects if o["kind"] == "owner" and o["active"]]
        require(len(live_storage) == len(set(live_storage)), "distinct live owners alias one physical bytearray")
        live = sum(len(o["data"]) for o in objects if o["kind"] == "owner" and o["active"]); peak = max(peak, live)
        counters = {"allocations": sum(n > 0 for n in sizes.values()),
            "frees": sum(sizes[o["id"]] > 0 for o in objects if o["kind"] == "owner" and not o["active"]),
            "allocation_attempts": sum(n > 0 for n in sizes.values()), "owner_count": len(owners),
            "drops": sum(o["kind"] == "owner" and not o["active"] for o in objects),
            "live_bytes": live, "peak_bytes": peak,
            "loans_started": sum(o["kind"] == "view" for o in objects) - int(index in constructor_after),
            "loans_ended": sum(o["kind"] == "view" and not o["active"] for o in objects)}
        require(current["counters"] == counters and all(type(v) is int for v in current["counters"].values()),
                "actual counters disagree with objects/constructor timing")
        previous = objects

def _frames(vm, functions, snapshots, effects, calls, returned, ticks, operations, forwarded):
    frames, events = vm["frames"], vm["events"]
    anchors, spans = {}, {}
    descendants = {frame["id"]: {frame["id"]} for frame in frames}
    # scalar.validate already checked exact parent identities, depth, call sites,
    # complete intervals and strict parent-before-child frame order.
    for frame in reversed(frames[1:]):
        descendants[frame["parent"]].update(descendants[frame["id"]])
    for frame in frames:
        fid = frame["id"]; fn = functions[frame["function"]]
        lane = [e for e in events if e["frame"] == fid]
        entry, ret = ticks[lane[0]["index"]], returned[fid]
        require(ret["event"] == lane[-1]["index"] and lane[-1]["role"] == "terminator",
                "normal physical return lacks the actual final terminator")
        require(len(ret["values"]) == len(fn["returns"]), "physical return type arity differs")
        for typ, value in zip(fn["returns"], ret["values"], strict=True):
            _typed(value, typ, snapshots[ret["snapshot"]]["objects"])
        spans[fid] = (entry, ret["snapshot"])
        require(entry <= ret["snapshot"], "physical frame span is reversed")
        arguments = ([{"scalar": v} for v in vm["arguments"]] if fid == 0
                     else operations[frame["call_event"]]["arguments"])
        require(len(arguments) == len(fn["params"]), "physical entry argument arity differs")
        current = fn["entry"]
        environment = {p["name"]: v for p, v in zip(fn["params"], arguments, strict=True)}
        anchors[fid] = {entry: (None, {}, arguments)}
        blocks = {block["id"]: block for block in fn["blocks"]}
        cursor = 1
        while cursor < len(lane):
            block = blocks[current]
            for position, ins in enumerate(block["ops"]):
                event = lane[cursor]; row = operations[event["index"]]
                require(event["block"] == current and event["operation"] == position,
                        "physical replay left its accepted block/op")
                anchors[fid][ticks[event["index"]]] = (current, deepcopy(environment), arguments)
                require(row["arguments"] == [environment[n] for n in ins["args"]],
                        "actual arguments differ from simultaneous resource/scalar bindings")
                types = scalar._types(block)
                for name, value in zip(ins["args"], row["arguments"], strict=True):
                    _typed(value, types[name], snapshots[row["before"]]["objects"])
                require(snapshots[row["before"]]["step_counter"] == event["index"] + 1,
                        "physical operation lacks its original tick")
                if ins["op"] in {"loan.end", "owner.drop"}:
                    del environment[ins["args"][0]]
                if ins["op"] == "call":
                    callee = functions[ins["attrs"]["function"]]
                    require(all(p["type"] not in runtime.OWNERS for p in callee["params"]),
                            "selected resource witness has an owner-consuming call")
                    child = next(f for f in frames if f["call_event"] == event["index"])
                    require(row in calls and row["results"] == returned[child["id"]]["values"],
                            "actual call changed its child's physical/scalar returns")
                    inside = [i for i, effect in enumerate(effects)
                              if row["before"] < effect["before"] < effect["after"] < row["after"]]
                    child_effects = [i for i, effect in enumerate(effects)
                                     if effect["frame"] in descendants[child["id"]]]
                    require(inside == list(range(row["effect_start"], row["effect_stop"]))
                            and inside == child_effects,
                            "actual call effect span is incomplete or belongs to another frame tree")
                else:
                    require(row in effects and snapshots[row["after"]]["step_counter"] == event["index"] + 1,
                            "primitive resource operation gained an unaccounted tick")
                require(len(row["results"]) == len(ins["out"]), "physical/scalar result arity differs")
                for out, value in zip(ins["out"], row["results"], strict=True):
                    _typed(value, out["type"], snapshots[row["after"]]["objects"])
                environment.update({out["name"]: v for out, v in zip(ins["out"], row["results"], strict=True)})
                anchors[fid][row["after"]] = (current, deepcopy(environment), arguments)
                cursor += 1
            event = lane[cursor]
            require(event["role"] == "terminator" and event["block"] == current,
                    "physical block lacks its original terminator")
            anchors[fid][ticks[event["index"]]] = (current, deepcopy(environment), arguments)
            term = block["term"]
            if term["op"] == "ret":
                values = [environment[n] for n in term["values"]]
                by_slot = {r["return_slot"]: r for r in forwarded.get(fid, [])}
                require(len(by_slot) == len(forwarded.get(fid, [])), "duplicate forwarded return slot")
                for slot, (typ, origin) in enumerate(zip(fn["returns"], fn.get("return_loans", [None] * len(values)), strict=True)):
                    if typ not in {"readbuf", "mutbuf"}:
                        require(slot not in by_slot, "scalar return created a physical view")
                        continue
                    parent = arguments[next(i for i, p in enumerate(fn["params"]) if p["name"] == origin)]
                    if values[slot] == parent:
                        require(slot in by_slot, "forwarded return omitted its actual new loan")
                        row = by_slot[slot]; created = snapshots[row["after"]]["objects"][row["resource"]]
                        require(row["event"] == event["index"] and row["return_values_before"] == values
                                and created["parent"] == parent["resource"] and created["mutable"] == (typ == "mutbuf")
                                and created["active"] is True, "forwarded-return actual origin/permission differs")
                        for actual_type, value in zip(fn["returns"], row["return_values_before"], strict=True):
                            _typed(value, actual_type, snapshots[row["before"]]["objects"])
                        values[slot] = {"resource": row["resource"]}
                    else:
                        require(slot not in by_slot, "already-derived returned view was forwarded again")
                        obj = snapshots[ret["snapshot"]]["objects"][values[slot]["resource"]]
                        require(obj["active"] and obj["kind"] == "view" and obj["parent"] == parent["resource"]
                                and (typ != "mutbuf" or obj["mutable"]), "returned loan has another actual origin")
                require(ret["values"] == values and cursor == len(lane) - 1,
                        "normal physical return values/event inventory differ")
                break
            edge = term if term["op"] == "jump" else term["then"] if environment[term["cond"]]["scalar"] else term["else"]
            target = blocks[edge["target"]]
            values = [environment[n] for n in edge["args"]]
            environment = {p["name"]: v for p, v in zip(target["params"], values, strict=True)}
            current = target["id"]; cursor += 1
    for index, snap in enumerate(snapshots):
        active = [fid for fid, (start, stop) in spans.items() if start <= index <= stop]
        require([f["frame"] for f in snap["frames"]] == active, "snapshot omitted/added a live original frame")
        for frame in snap["frames"]:
            fid = frame["frame"]; anchor = max(k for k in anchors[fid] if k <= index)
            block, environment, arguments = anchors[fid][anchor]
            require(frame["function"] == frames[fid]["function"] and frame["block"] == block
                    and _full(frame) == environment and frame["arguments"] == arguments,
                    "physical snapshot changed an actual simultaneous frame binding")
            fn = functions[frame["function"]]
            for parameter, value in zip(fn["params"], frame["arguments"], strict=True):
                _typed(value, parameter["type"], snap["objects"])
            if block is not None:
                types = scalar._types(next(b for b in fn["blocks"] if b["id"] == block))
                for name, value in _full(frame).items():
                    require(name in types, "physical snapshot has an undeclared register")
                    _typed(value, types[name], snap["objects"])
    for event, index in zip(events, ticks, strict=True):
        snap = snapshots[index]
        require(snap["step_counter"] == event["index"] and snap["frames"][-1]["frame"] == event["frame"]
                and snap["frames"][-1]["scalars"] == event["scalars"],
                "resource state and scalar/tick observation have different actual boundaries")

def validate(source, observation):
    require(type(observation) is dict and observation.get("schema") == observer.SCHEMA
            and observation.get("strong_references_retained_until_observation_end") is True
            and observation.get("evaluator_or_constructor_methods_replaced") is False
            and observation.get("general_evaluator_or_heap_refinement_proved") is False
            and len(canonical(observation).encode()) <= scalar.MAX_BYTES,
            "physical observation scope or original byte budget differs")
    vm = observation["original_scalar_observation"]
    require(scalar.validate(source, vm) == vm["control_summary"], "same-run scalar/control validation changed")
    functions = {f["name"]: f for f in json.loads(source["resource_trace"]["canonical_core_text"])["functions"]}
    frames, events = vm["frames"], vm["events"]
    path, raw_runtime, _ = scalar._source_sites(runtime)
    parsed = ast.parse(raw_runtime, filename=str(path))
    machine = next(n for n in parsed.body if isinstance(n, ast.ClassDef) and n.name == "_Machine")
    invoke = next(n for n in machine.body if isinstance(n, ast.FunctionDef) and n.name == "invoke")
    constructor_sites = [n.lineno for n in ast.walk(invoke) if isinstance(n, ast.Call)
                         and isinstance(n.func, ast.Name) and n.func.id == "_View"]
    require(len(constructor_sites) == 1, "original forwarded-view source location changed")
    fn = functions[vm["function"]]
    require(all(p["type"] in runtime.SCALARS for p in fn["params"])
            and all(t in runtime.SCALARS for t in fn["returns"]), "physical witness needs a closed scalar interface")
    snapshots, effects, calls, returns, ticks = (observation[k] for k in
        ("snapshots", "effects", "calls", "returns", "tick_snapshots"))
    require(all(type(v) is list for v in (snapshots, effects, calls, returns, ticks))
            and len(ticks) == len(events) and snapshots and len(effects) <= scalar.MAX_EVENTS,
            "physical event inventory differs")
    _reference_shapes(snapshots, effects, calls, returns, frames, events)
    referenced = set()
    def snapshot(index):
        require(type(index) is int and 0 <= index < len(snapshots), "physical snapshot reference is out of range")
        referenced.add(index)
        return snapshots[index]
    for index in ticks:
        snapshot(index)
    changes, operations, forwarded = {}, {}, {}
    for row in effects + calls:
        require(type(row) is dict and type(row.get("event")) is int and 0 <= row["event"] < len(events),
                "physical effect lacks its actual original event")
        snapshot(row["before"]); snapshot(row["after"])
        require(row["before"] < row["after"] and row["frame"] == events[row["event"]]["frame"],
                "physical effect ordering/frame differs")
        if row.get("kind") == "forwarded_return":
            require(events[row["event"]]["role"] == "terminator", "forwarded loan lacks its original return tick")
            require(row["source_line"] == constructor_sites[0], "forwarded loan used another runtime source site")
            forwarded.setdefault(row["frame"], []).append(row)
        else:
            event = events[row["event"]]
            require(event["role"] == "operation" and event["block"] == row["block"]
                    and event["operation"] == row["operation"] and row["event"] not in operations,
                    "original operation acquired missing/duplicate resource effects")
            fn = functions[frames[row["frame"]]["function"]]
            block = next(b for b in fn["blocks"] if b["id"] == row["block"])
            require(canonical(row["instruction"]) == canonical(block["ops"][row["operation"]]),
                    "physical instruction differs from accepted original source")
            operations[row["event"]] = row
        if row in effects:
            require(row["after"] == row["before"] + 1 and row["after"] not in changes,
                    "primitive effect is not one contiguous actual observation")
            changes[row["after"]] = row
    require(set(operations) == {e["index"] for e in events if e["role"] == "operation"},
            "resource effects omitted an original instruction")
    require([r["after"] for r in effects] == sorted(changes), "primitive effects are out of order")
    returned = {}
    for row in returns:
        require(type(row) is dict and type(row["frame"]) is int and 0 <= row["frame"] < len(frames)
                and row["frame"] not in returned, "normal invocation return is duplicated/missing")
        snapshot(row["snapshot"]); returned[row["frame"]] = row
    require(set(returned) == set(range(len(frames))), "physical observation omitted a normal invocation return")
    require(referenced == set(range(len(snapshots))), "physical observation has extra unbound snapshots")
    _objects(vm, snapshots, changes, {r["after"] for r in effects if r["kind"] == "forwarded_return"})
    _frames(vm, functions, snapshots, effects, calls, returned, ticks, operations, forwarded)
    for index, row in enumerate(effects):
        if row["kind"] == "operation":
            require(row["effect_start"] == index, "primitive effect index differs from actual creation order")
    require(returned[0]["values"] == [{"scalar": v} for v in vm["result"]["values"]]
            and project(snapshots[0]) == project(snapshots[-1]) == {"caps": [], "heap": []},
            "normal scalar entry/return did not have an empty actual resource boundary")
    physical = [_primitive(r, snapshots) for r in effects]
    require(physical and physical[0]["before"] == project(snapshots[0])
            and physical[-1]["after"] == project(snapshots[-1])
            and all(a["after"] == b["before"] for a, b in zip(physical, physical[1:])),
            "actual physical walk has an unobserved gap")
    final = snapshots[-1]["counters"]
    mapping = {"allocations": "allocations", "frees": "frees", "allocation_attempts": "allocation_attempts",
        "owners_created": "owner_count", "owners_dropped": "drops", "live_bytes": "live_bytes",
        "peak_bytes": "peak_bytes", "loans_started": "loans_started", "loans_ended": "loans_ended"}
    require(all(vm["result"]["resources"][n] == final[k] for n, k in mapping.items())
            and vm["result"]["resources"]["live_owners"] == vm["result"]["resources"]["live_local_loans"] == 0,
            "final actual VM resource report differs")
    return {"schema": "hepta.hia.selected-physical-witness.v1", "effects": physical,
        "original_steps": len(events), "original_frames": len(frames), "snapshots": len(snapshots),
        "physical_objects": len(snapshots[-1]["objects"]), "forwarded_returns": sum(map(len, forwarded.values())),
        "closed_scalar_entry_projection": True, "external_and_origin_are_projection_annotations": True,
        "general_evaluator_or_heap_refinement_proved": False}

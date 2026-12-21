"""Observe the original interpreter's finite counted executions.

The CPython profile hook reads the original invocation frames at each existing
tick. It does not replace an evaluator method or choose an instruction result.
Retained observations are finite execution evidence, not a general proof that
the Python interpreter implements the mathematical model.
"""
from __future__ import annotations

import ast
from pathlib import Path
import sys
from types import CodeType, FunctionType

from tools.hia_capability_trace import ROOT, canonical, identity, require

SCHEMA = "hepta.hia.counted-original-vm-observation.v1"
MAX_EVENTS = 16384
MAX_FRAMES = 512
MAX_BYTES = 8 << 20
MODEL_THEOREMS = frozenset({
    "observed_counter_traces", "observed_complete_cycle_counts",
    "observed_execution_traces", "observed_execution_tick_counts",
})


def _default_value(node):
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mult):
        left, right = _default_value(node.left), _default_value(node.right)
        require(type(left) is type(right) is int and 0 <= left * right < 1 << 64,
                "original evaluator default expression changed")
        return left * right
    return ast.literal_eval(node)


def _original_functions(runtime, tree, raw, path):
    """Compare loaded code/defaults with compilation of the retained source bytes.

    Compilation does not execute the source. Imported helpers, CPython and the
    surrounding process remain part of the source qualification's trusted base.
    """
    require(sys.flags.optimize == 0, "original VM observation refuses optimized Python")
    code = compile(raw, str(path), "exec", dont_inherit=True, optimize=0)
    def children(parent):
        return {child.co_name: child for child in parent.co_consts if type(child) is CodeType}
    top = children(code)
    class_node = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "_Machine")
    class_code = children(top["_Machine"])
    require(type(runtime._Machine) is type and runtime._Machine.__bases__ == (object,),
            "original VM machine class changed")
    nodes = [(node, runtime.__dict__.get(node.name), top.get(node.name))
             for node in tree.body if isinstance(node, ast.FunctionDef)]
    methods = [node for node in class_node.body if isinstance(node, ast.FunctionDef)]
    require({name for name, value in runtime._Machine.__dict__.items() if type(value) is FunctionType}
            == {node.name for node in methods}, "original VM method inventory changed")
    nodes += [(node, runtime._Machine.__dict__.get(node.name), class_code.get(node.name)) for node in methods]
    for node, actual, original in nodes:
        defaults = tuple(_default_value(value) for value in node.args.defaults) or None
        keywords = {arg.arg: _default_value(value) for arg, value in zip(
            node.args.kwonlyargs, node.args.kw_defaults, strict=True) if value is not None} or None
        require(type(actual) is FunctionType and actual.__code__ == original
                and Path(actual.__code__.co_filename).resolve() == path.resolve()
                and actual.__globals__ is runtime.__dict__ and actual.__closure__ is None
                and type(actual.__defaults__) is type(defaults) and canonical(actual.__defaults__) == canonical(defaults)
                and type(actual.__kwdefaults__) is type(keywords) and canonical(actual.__kwdefaults__) == canonical(keywords),
                "loaded original evaluator code or defaults changed: " + node.name)


def _source_sites(runtime):
    path = ROOT / "hepta/hia_program_runtime.py"
    raw = path.read_bytes()
    require(Path(runtime.__file__).resolve() == path.resolve(), "VM module comes from another source")
    tree = ast.parse(raw, filename=str(path))
    _original_functions(runtime, tree, raw, path)
    machine = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "_Machine")
    invoke = next(node for node in machine.body if isinstance(node, ast.FunctionDef) and node.name == "invoke")
    require(runtime._Machine.invoke.__code__.co_firstlineno == invoke.lineno,
            "original invocation code does not match its source location")
    sites = sorted(node.lineno for node in ast.walk(invoke)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
        and isinstance(node.func.value, ast.Name) and node.func.value.id == "self"
        and node.func.attr == "tick")
    require(len(sites) == len(set(sites)) == 3,
            "the original entry, instruction and terminator tick sites changed")
    return path, raw, dict(zip(sites, ("entry", "operation", "terminator"), strict=True))


def _types(block):
    return {value["name"]: value["type"] for value in block["params"]
            + [value for op in block["ops"] for value in op["out"]]}


def _scalars(runtime, block, environment):
    require(type(environment) is dict, "original VM environment is not an exact dictionary")
    kinds = _types(block)
    require(set(environment) <= set(kinds), "original VM has an undeclared live register")
    values = {name: value for name, value in environment.items() if kinds[name] in runtime.SCALARS}
    require(all(runtime.scalar_value_valid(value, kinds[name]) for name, value in values.items()),
            "original VM observation contains an untyped scalar")
    return values


def _arguments(runtime, function, arguments):
    require(type(arguments) in (list, tuple) and len(arguments) == len(function["params"]),
            "original invocation arity changed")
    values = {p["name"]: value for p, value in zip(function["params"], arguments, strict=True)
              if p["type"] in runtime.SCALARS}
    require(all(runtime.scalar_value_valid(values[p["name"]], p["type"])
                for p in function["params"] if p["type"] in runtime.SCALARS),
            "original invocation contains an untyped scalar")
    return values


def observe(raw, source, arguments, *, max_steps):
    """Run the ordinary public evaluator with a bounded, read-only profile hook."""
    from hepta import hia_program_runtime as runtime
    require(sys.implementation.name == "cpython" and sys.getprofile() is None and sys.gettrace() is None,
            "original VM observation needs an otherwise uninstrumented CPython thread")
    require(type(raw) is bytes and identity(raw) == source["source"], "original counted source changed")
    function = source["resource_trace"]["function"]
    path, before, sites = _source_sites(runtime)
    methods = (runtime._Machine.invoke, runtime._Machine.operation, runtime._Machine.tick,
               runtime.execute_program)
    invoke_code, operation_code, tick_code = (method.__code__ for method in methods[:3])
    frames, events, identities = [], [], {}
    selected_machine = None

    def profile(frame, event, _argument):
        nonlocal selected_machine
        if event != "call":
            return
        if frame.f_code is invoke_code:
            state = frame.f_locals
            machine, fn = state["self"], state["fn"]
            require(type(machine) is runtime._Machine and machine.functions[fn["name"]] is fn,
                    "observed invocation is not the original machine's function")
            if selected_machine is None:
                selected_machine = machine
                require(machine.program.canonical_json == source["resource_trace"]["canonical_core_text"],
                        "actual interpreter admission differs from the counted source")
            require(machine is selected_machine and len(frames) < MAX_FRAMES,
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
                   "scalar_arguments": _arguments(runtime, fn, state["arguments"])}
            identities[frame] = row["id"]
            frames.append(row)
        elif frame.f_code is tick_code:
            caller = frame.f_back
            require(caller.f_code is invoke_code and caller in identities,
                    "selected counted VM used a tick outside its observed invocation")
            state, machine = caller.f_locals, frame.f_locals["self"]
            require(machine is selected_machine and len(events) < MAX_EVENTS,
                    "original VM event inventory changed or exceeded its bound")
            role = sites.get(caller.f_lineno)
            require(role is not None, "actual tick has no reviewed source callsite")
            row = {"index": len(events), "frame": identities[caller], "role": role,
                   "source_line": caller.f_lineno, "step_before": machine.steps,
                   "block": None, "operation": None, "scalars": {}}
            if role != "entry":
                block = state["block"]
                require(block["id"] == state["current"], "original block identity changed")
                row.update(block=block["id"], scalars=_scalars(runtime, block, state["env"]))
                if role == "operation":
                    found = [i for i, op in enumerate(block["ops"]) if op is state["ins"]]
                    require(len(found) == 1, "original instruction is not uniquely in its source block")
                    row["operation"] = found[0]
            events.append(row)

    try:
        sys.setprofile(profile)
        result = runtime.execute_program(raw, function, arguments, max_steps=max_steps)
    finally:
        sys.setprofile(None)
        identities.clear()
    require((runtime._Machine.invoke, runtime._Machine.operation, runtime._Machine.tick,
             runtime.execute_program) == methods and path.read_bytes() == before,
            "original evaluator code changed during its observation")
    _source_sites(runtime)
    observation = {"schema": SCHEMA, "source": identity(raw), "function": function,
        "arguments": list(arguments), "max_steps": max_steps, "runtime_source": identity(before),
        "tick_sites": sites, "frames": frames, "events": events, "result": result,
        "normal_execution_only": True, "evaluator_methods_replaced": False,
        "general_evaluator_refinement_proved": False}
    require(len(canonical(observation).encode()) <= MAX_BYTES, "original VM observation exceeds its byte bound")
    observation["control_summary"] = validate(source, observation)
    return observation


def _normal_step(runtime, block, op, before, after):
    kinds = _types(block)
    outputs = {out["name"] for out in op["out"] if out["type"] in runtime.SCALARS}
    require(set(after) == set(before) | outputs
            and all(after[name] == value and type(after[name]) is type(value)
                    for name, value in before.items() if name not in outputs),
            "actual normal operation changed a scalar outside its output footprint")
    concrete = None
    if op["op"] == "const" and len(op["out"]) == 1 and op["out"][0]["type"] == "usize":
        concrete = op["attrs"]["value"]
    elif (op["op"] in {"int.sub.wrap", "compare.lt"} and len(op["args"]) == 2
          and all(kinds[name] == "usize" for name in op["args"])):
        left, right = (before[name] for name in op["args"])
        concrete = (left - right) % (1 << 64) if op["op"] == "int.sub.wrap" else left < right
    if concrete is not None:
        actual = after[op["out"][0]["name"]]
        require(actual == concrete and type(actual) is type(concrete),
                "actual normal scalar operation differs from its reflected semantics")


def validate(source, observation):
    """Check complete observed events against their original instructions/edges."""
    import json
    from hepta import hia_program_runtime as runtime
    if type(source) is dict and source.get("profile") == "reference-core-v8-nested-counted-call-cfg-control-v1":
        from tools.hia_nested_counted_call_cfg import validate_source
        validate_source(source)
    elif type(source) is dict and source.get("profile") == "reference-core-v8-balanced-branch-callee-counted-call-cfg-control-v1":
        from tools.hia_branch_callee_call_cfg import validate_source
        validate_source(source)
    elif type(source) is dict and source.get("profile") == "reference-core-v8-linear-callee-counted-call-cfg-control-v1":
        from tools.hia_linear_callee_call_cfg import validate_source
        validate_source(source)
    else:
        from tools.hia_counted_call_cfg import capture
        require(type(source) is dict and type(source.get("raw_core_text")) is str
                and canonical(source) == canonical(capture(source["raw_core_text"].encode("utf-8"))),
                "counted source observations no longer match the original checker")
    require(observation.get("schema") == SCHEMA and observation.get("source") == source["source"]
            and observation.get("function") == source["resource_trace"]["function"]
            and observation.get("normal_execution_only") is True
            and observation.get("evaluator_methods_replaced") is False
            and observation.get("general_evaluator_refinement_proved") is False,
            "original VM observation changed its source or scope")
    _, runtime_raw, sites = _source_sites(runtime)
    require(observation["runtime_source"] == identity(runtime_raw)
            and canonical(observation["tick_sites"]) == canonical(sites),
            "original VM source or tick locations changed")
    document = json.loads(source["resource_trace"]["canonical_core_text"])
    functions = {fn["name"]: fn for fn in document["functions"]}
    frames, events, result = (observation[key] for key in ("frames", "events", "result"))
    require(type(frames) is list and 0 < len(frames) <= MAX_FRAMES
            and type(events) is list and 0 < len(events) <= MAX_EVENTS
            and type(observation["max_steps"]) is int and 1 <= observation["max_steps"] <= 10_000_000
            and result.get("status") == "returned" and type(result.get("steps")) is int
            and result["steps"] == len(events) <= observation["max_steps"],
            "original VM normal result or complete event count differs")
    require(result["program_sha256"] == source["resource_trace"]["canonical_core"]["sha256"]
            and result["input_sha256"] == source["resource_trace"]["canonical_core"]["sha256"]
            and result["function"] == observation["function"]
            and type(result["word_bits"]) is int and result["word_bits"] == 64
            and result["schema"] == "hepta.hia.program-execution.v1" and result["source_used"] is False
            and canonical(result["claims"]) == canonical({"finite_core_execution": True,
                "whole_language_soundness_proved": False, "backend_refinement_proved": False}),
            "actual VM result belongs to another admitted program")
    lanes = {i: [] for i in range(len(frames))}
    children = {}
    for index, row in enumerate(events):
        require(type(row) is dict and set(row) == {"index", "frame", "role", "source_line", "step_before",
                "block", "operation", "scalars"} and type(row["index"]) is int and row["index"] == index
                and type(row["frame"]) is int and row["frame"] in lanes
                and type(row["step_before"]) is int and row["step_before"] == index
                and type(row["source_line"]) is int and sites.get(row["source_line"]) == row["role"]
                and type(row["scalars"]) is dict,
                "original VM event order, frame or tick identity differs")
        lanes[row["frame"]].append(row)
    for index, frame in enumerate(frames):
        require(type(frame) is dict and set(frame) == {"id", "parent", "call_event", "function", "depth", "scalar_arguments"}
                and type(frame["id"]) is int and frame["id"] == index and frame["function"] in functions
                and type(frame["depth"]) is int and type(frame["scalar_arguments"]) is dict
                and lanes[index] and lanes[index][0]["role"] == "entry"
                and lanes[index][0]["block"] is None and lanes[index][0]["operation"] is None
                and lanes[index][0]["scalars"] == {}, "original VM frame entry changed")
        parameters = functions[frame["function"]]["params"]
        scalar_parameters = {p["name"]: p["type"] for p in parameters if p["type"] in runtime.SCALARS}
        require(set(frame["scalar_arguments"]) == set(scalar_parameters)
                and all(runtime.scalar_value_valid(value, scalar_parameters[name])
                        for name, value in frame["scalar_arguments"].items()),
                "original VM frame arguments contain an untyped scalar")
        if index == 0:
            require(frame["parent"] is None and frame["call_event"] is None and frame["depth"] == 0
                    and lanes[0][0]["index"] == 0 and frame["function"] == observation["function"]
                    and frame["scalar_arguments"] == _arguments(runtime, functions[frame["function"]], observation["arguments"]),
                    "original public entry arguments changed")
        else:
            parent, at = frame["parent"], frame["call_event"]
            require(type(parent) is int and 0 <= parent < index and type(at) is int and 0 <= at < len(events)
                    and frame["depth"] == frames[parent]["depth"] + 1
                    and events[at]["frame"] == parent and events[at]["role"] == "operation"
                    and lanes[index][0]["index"] == at + 1 and at not in children,
                    "original callee is not tied to its actual call event")
            children[at] = index
    returned = {}
    for frame in reversed(frames):
        fn, lane = functions[frame["function"]], lanes[frame["id"]]
        blocks = {block["id"]: block for block in fn["blocks"]}
        for row in lane[1:]:
            require(row["block"] in blocks and all(name in _types(blocks[row["block"]])
                    and _types(blocks[row["block"]])[name] in runtime.SCALARS
                    and runtime.scalar_value_valid(value, _types(blocks[row["block"]])[name])
                    for name, value in row["scalars"].items()),
                    "original VM state contains an untyped or undeclared scalar")
        current, incoming, cursor = fn["entry"], frame["scalar_arguments"], 1
        while cursor < len(lane):
            block = blocks[current]
            require(lane[cursor]["scalars"] == incoming,
                    "actual simultaneous edge or entry scalar arguments changed")
            for position, op in enumerate(block["ops"]):
                require(cursor + 1 < len(lane), "original VM instruction has no following state")
                row, following = lane[cursor], lane[cursor + 1]
                require(row["role"] == "operation" and row["block"] == current
                        and type(row["operation"]) is int and row["operation"] == position,
                        "actual VM instruction order differs from its source block")
                before, after = row["scalars"], following["scalars"]
                _normal_step(runtime, block, op, before, after)
                child = children.get(row["index"])
                if op["op"] == "call":
                    require(child is not None and frames[child]["function"] == op["attrs"]["function"]
                            and following["index"] == lanes[child][-1]["index"] + 1,
                            "actual call did not retain its complete original callee interval")
                    callee = functions[frames[child]["function"]]
                    require(frames[child]["scalar_arguments"] == {
                        parameter["name"]: before[name] for parameter, name in zip(callee["params"], op["args"], strict=True)
                        if parameter["type"] in runtime.SCALARS}, "actual callee scalar binding changed")
                    for i, output in enumerate(op["out"]):
                        if output["type"] in runtime.SCALARS:
                            require(after[output["name"]] == returned[child][i]
                                    and type(after[output["name"]]) is type(returned[child][i]),
                                    "actual scalar call result differs from its original return")
                else:
                    require(child is None and following["index"] == row["index"] + 1,
                            "an ordinary operation acquired an unrelated nested execution")
                cursor += 1
            row, term = lane[cursor], block["term"]
            require(row["role"] == "terminator" and row["block"] == current and row["operation"] is None,
                    "actual terminator differs from its source block")
            cursor += 1
            if term["op"] == "ret":
                require(cursor == len(lane), "original VM continued after its return")
                returned[frame["id"]] = [row["scalars"][name] if typ in runtime.SCALARS else None
                    for typ, name in zip(fn["returns"], term["values"], strict=True)]
                break
            require(term["op"] in {"jump", "branch"} and cursor < len(lane),
                    "normal VM path trapped or lost its successor")
            if term["op"] == "branch":
                require(type(row["scalars"].get(term["cond"])) is bool, "actual branch condition is not Boolean")
                edge = term["then"] if row["scalars"][term["cond"]] else term["else"]
            else:
                edge = term
            current = edge["target"]
            incoming = {parameter["name"]: row["scalars"][name]
                for parameter, name in zip(blocks[current]["params"], edge["args"], strict=True)
                if parameter["type"] in runtime.SCALARS}
            require(lane[cursor]["index"] == row["index"] + 1,
                    "actual control edge acquired an unrelated execution")
        require(frame["id"] in returned, "original VM frame has no observed normal return")
    expected_values = returned[0]
    expected_result = expected_values[0] if len(expected_values) == 1 else expected_values
    require(type(result["values"]) is list and canonical(result["values"]) == canonical(expected_values)
            and type(result["result"]) is type(expected_result)
            and canonical(result["result"]) == canonical(expected_result),
            "ordinary VM public values or summary differ from the observed return")
    control = source["control"]
    headers = [row for row in lanes[0] if row["role"] == "terminator" and row["block"] == control["header"]]
    counters = [row["scalars"][control["header_counter"]] for row in headers]
    require(counters and all(type(value) is int and 0 <= value < 1 << 64 for value in counters)
            and counters[0] == observation["arguments"][control["counter_argument_index"]]
            and counters[-1] == 0 and all(left > 0 and right == (left - 1) % (1 << 64)
                for left, right in zip(counters, counters[1:])),
            "actual header counters do not establish the selected decreasing trace")
    return {"header_counters": counters, "complete_cycles": len(counters) - 1,
            "actual_ticks": len(events), "actual_frames": len(frames),
            "all_original_operations_edges_and_call_intervals_checked": True,
            "scalar_normal_projection_observed": True, "general_evaluator_refinement_proved": False}


def render(source, observations):
    """Bind original counter traces and exact observed ticks to normal executions."""
    require(type(observations) is list and len(observations) == 4,
            "the original four normal VM samples are required")
    lines = ["namespace HiaObservedVmCountedControl", "open HiaCountedLoopControl"]
    names, propositions, counts = [], [], []
    execution_names, executions, tick_counts = [], [], []
    for index, observation in enumerate(observations):
        summary = validate(source, observation)
        require(summary == observation["control_summary"], "retained VM control summary changed")
        values, count = summary["header_counters"], summary["complete_cycles"]
        require(values[0] == (0, 1, 3, 17)[index], "original four VM sample counts or order changed")
        name = "sample_" + str(index)
        proposition = f"Trace {1 << 64} {count} {values[0]} 0"
        proof = "Trace.empty 0"
        for before, after in reversed(list(zip(values, values[1:]))):
            proof = f"Trace.next (by unfold Step; decide : Step {1 << 64} {before} {after}) ({proof})"
        lines += [f"theorem {name} : {proposition} := {proof}"]
        names.append(name)
        propositions.append(proposition)
        counts.append(f"{count} = {values[0]}")
        base, period = source["ticks"]["base"], source["ticks"]["period"]
        ticks = summary["actual_ticks"]
        execution_name = name + "_execution"
        execution = f"Execution {1 << 64} {base} {period} {values[0]} {ticks}"
        execution_proof = "Execution.finish"
        for before, after in reversed(list(zip(values, values[1:]))):
            execution_proof = (
                f"Execution.cycle (by unfold Step; decide : Step {1 << 64} {before} {after}) "
                f"({execution_proof})")
        lines += [f"theorem {execution_name} : {execution} := {execution_proof}"]
        execution_names.append(execution_name)
        executions.append(execution)
        tick_counts.append(f"{ticks} = {base} + {values[0]} * {period}")
    lines += ["theorem observed_counter_traces : " + " ∧ ".join(propositions) + " :=",
              "  ⟨" + ", ".join(names) + "⟩",
              "theorem observed_complete_cycle_counts : " + " ∧ ".join(counts) + " :=",
              "  ⟨" + ", ".join("completed_iterations " + name for name in names) + "⟩",
              "theorem observed_execution_traces : " + " ∧ ".join(executions) + " :=",
              "  ⟨" + ", ".join(execution_names) + "⟩",
              "theorem observed_execution_tick_counts : " + " ∧ ".join(tick_counts) + " :=",
              "  ⟨" + ", ".join("execution_ticks " + name for name in execution_names) + "⟩",
              "end HiaObservedVmCountedControl"]
    lines += ["#print axioms HiaObservedVmCountedControl." + name for name in sorted(MODEL_THEOREMS)]
    return "\n".join(lines) + "\n"

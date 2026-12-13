"""Independent all-input proof for a bounded pure, acyclic native call closure.

Each actual internal function and the public SysV wrapper are proved separately.
The Core model evaluates original calls; the byte model executes actual calls
with a shadow call stack and the declared vector ABI. No producer summary,
canonical re-emission or finite input enumeration is a semantic premise.

This separate hosted checker does not widen the installed native proof service.
That service must keep its existing unsupported/adoption refusal until an owned
implementation and its fresh wire certificates are independently integrated.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
import importlib
import json
from pathlib import Path
import time

from . import hia_safe_core as core
from .hia_loaded_source import loaded_checker_identity
from .hia_program import verify_program
from .hia_safe_core_calls_elf import bind_call_artifact, CallELFRejected
from .hia_safe_core_x64 import Executor, State, SafeCoreMachineRejected


PROFILE = "hia.safe-core.pure-acyclic-direct-calls.supplied-native-owned-elf.x86_64.v1"
SCHEMA = "hepta.hia.safe-core-call-machine-validation.v1"
LIMITS = {"functions": 8, "blocks_per_function": 16, "operations_per_function": 64,
          "operations_total": 256, "call_sites": 32, "call_depth": 8, "call_expansions": 64,
          "abi_argument_words": 6, "return_words": 1, "machine_text_bytes": 65536,
          "stack_bytes": 16384, "machine_steps_across_paths": 65536,
          "machine_paths": 4096, "core_paths": 1024, "total_timeout_ms": 60000}
ASSUMPTIONS = [
    "The public caller obeys SysV AMD64 and provides a live aligned nonwrapping stack with 16 KiB below RSP.",
    "Internal entries use canonical unsigned input words via RDI and one output word via RSI; each declared range is live, disjoint and not a return-address slot.",
    "The inspected loader resolves the immediately bound abort GOT slot to nonreturning libc abort, with no hostile interposition or concurrent code mutation.",
    "The identified independent Core, x86, ELF and call-stack models, Core verifier and pinned Z3 are trusted; complete ISA and host soundness are not kernel-proved.",
    "Traps are nonreturning abort; no distinction among source trap codes, concurrency, signals, faults, timing or side channels is promised.",
]
SOURCE_FILES = ("hia_safe_core_calls.py", "hia_safe_core_calls_elf.py", *core.CHECKER_SOURCE_FILES)
OPERATIONS = core.OPERATIONS - {"buffer.len", "buffer.load", "buffer.store"}


class CallProofRejected(ValueError):
    def __init__(self, message, *, validation=None, counterexample=None):
        super().__init__("E_HIA_CALL_PROOF: " + message)
        self.validation, self.counterexample = validation, counterexample


def require(value, message):
    if not value:
        raise CallProofRejected(message)


def _profile(document, export):
    checked = verify_program(document)
    data = checked.as_dict()
    require(checked.structured_bytes is None
            and data["schema"] in {"hepta.hia.program.v" + str(i) for i in range(1, 9)},
            "explicit primitive Core v1-v8 required")
    functions = {fn["name"]: fn for fn in data["functions"]}
    require(2 <= len(functions) <= LIMITS["functions"] and data.get("exports") == [export]
            and export in functions, "one explicit public entry and 2..8 primitive functions required")
    edges, count, sites = {}, 0, 0
    for name, fn in functions.items():
        require(set(fn["effects"]) <= {"trap"} and len(fn["params"]) <= 6
                and len(fn["returns"]) == 1 and fn["returns"][0] in core.WIDTHS_V2
                and all(row["type"] in core.WIDTHS_V2 for row in fn["params"]),
                "pure unsigned scalar vector ABI required")
        blocks = {row["id"]: row for row in fn["blocks"]}
        operations = [op for block in blocks.values() for op in block["ops"]]
        require(len(blocks) <= 16 and len(operations) <= 64, "per-function Core budget exceeded")
        require(all(row["type"] in core.WIDTHS_V2 for block in blocks.values()
                    for row in block["params"]), "non-scalar block argument")
        count += len(operations)
        require(count <= LIMITS["operations_total"], "call-closure operation budget exceeded")
        core._reference_core_graph(blocks)
        edges[name] = []
        for op in operations:
            require(all(row["type"] in core.WIDTHS_V2 for row in op["out"]),
                    "non-scalar operation result")
            require(op["op"] == "call" or op["op"] in OPERATIONS, "operation is outside the pure-call profile")
            if op["op"] == "call":
                target = op["attrs"]["function"]
                require(target in functions and len(op["out"]) == 1, "closed single-result direct call required")
                edges[name].append(target)
                sites += 1
                require(sites <= LIMITS["call_sites"], "call-site budget exceeded")
    require(sites > 0, "this separate profile requires a real internal call")
    active, done, order = set(), set(), []
    def visit(name):
        require(name not in active, "recursive call graph is outside the profile")
        if name in done:
            return
        require(len(active) < LIMITS["call_depth"], "call depth exceeds the explicit bound")
        active.add(name)
        for target in sorted(set(edges[name])):
            visit(target)
        active.remove(name)
        done.add(name)
        order.append(name)
    visit(export)
    require(done == set(functions), "unreachable source functions are outside the complete closure")
    return checked, functions, edges, order


class CallTheory(core._Theory):
    def __init__(self, z, timeout_ms, functions, *, native_model=None):
        super().__init__(z, timeout_ms, widths=core.WIDTHS_V2, core_model=native_model)
        self.functions, self.expansions = functions, 0
        self.incomplete = []

    def evaluate(self, name, values):
        self.expansions += 1
        require(self.expansions <= LIMITS["call_expansions"], "Core call expansion budget exceeded")
        fn = self.functions[name]
        saved = self.inputs
        self.inputs = {row["name"]: value for row, value in zip(fn["params"], values)}
        try:
            return self.reference(fn, {row["id"]: row for row in fn["blocks"]}, None)
        finally:
            self.inputs = saved

    def scalar_operation(self, name, attrs, args, typ, input_type=None):
        if name != "call":
            return super().scalar_operation(name, attrs, args, typ, input_type)
        outcomes = self.evaluate(attrs["function"], args)
        coverage, aborted, value, memory = self.merge(outcomes)
        self.incomplete.append(self.z.Not(coverage))
        require(self.z.eq(self.z.simplify(memory), self.memory), "pure Core call changed caller memory")
        return value, aborted


@dataclass(frozen=True)
class Frame:
    symbol: str
    entry_sp: int
    inputs: tuple | None
    output: tuple | None
    saved_registers: dict
    return_pc: int | None
    caller_visits: frozenset


@dataclass
class CallState(State):
    frames: tuple = ()

    def fork(self, pc, path):
        return CallState(pc, path, dict(self.registers), dict(self.flags), dict(self.stack),
                         dict(self.stack_words), self.memory, self.visited, self.frames)


class CallExecutor(Executor):
    """Exact byte execution with a separate frame contract for every activation."""
    def __init__(self, theory, binding, functions, edges, *, root_symbol, native_model=None):
        selected = dict(binding, entry=binding["functions"][root_symbol]["value"])
        super().__init__(theory, selected, theory.words, None, native_model=native_model)
        self.binding, self.functions, self.edges = binding, functions, edges
        self.root_symbol = root_symbol
        self.export = binding["binding"]["entry_symbol"]
        self.symbols = binding["functions"]
        self.owner = {}
        self.call_count = 0
        for symbol, row in self.symbols.items():
            for pc in self.code:
                if row["value"] <= pc < row["value"] + row["size"]:
                    require(pc + self.code[pc].size <= row["value"] + row["size"],
                            "instruction crosses an actual function extent")
                    require(pc not in self.owner, "overlapping function instruction ownership")
                    self.owner[pc] = symbol
        require(set(self.owner) == set(self.code), "complete machine instruction ownership is missing")
        self._review_graph()
        self.internal_root = root_symbol != self.export
        if self.internal_root:
            self.initial[7] = self.sp + self.value(32)
            self.initial[6] = self.sp + self.value(96)

    def _review_graph(self):
        actual = {name: [] for name in self.symbols}
        for pc, target in self.calls.items():
            symbol = self.owner[pc]
            if target == "abort":
                continue
            chosen = [name for name, row in self.symbols.items() if row["value"] == target]
            require(len(chosen) == 1 and chosen[0] != self.export, "call target is not one exact internal function entry")
            actual[symbol].append(self.symbols[chosen[0]]["core_function"])
        for symbol, row in self.symbols.items():
            expected = [self.export] if symbol == self.export else self.edges[row["core_function"]]
            require(Counter(actual[symbol]) == Counter(expected),
                    "actual internal call targets differ from the source closure")
            pcs = [pc for pc in self.code if self.owner[pc] == symbol]
            successors, indegree = {}, {pc: 0 for pc in pcs}
            for pc in pcs:
                ins = self.code[pc]
                next_pc = pc + ins.size
                if ins.op in ("ret", "ud2") or ins.op == "call" and self.calls[pc] == "abort":
                    targets = []
                elif ins.op == "jmp":
                    targets = [ins.args[0]]
                elif ins.op == "jcc":
                    targets = list(set((ins.args[1], next_pc)))
                else:
                    targets = [next_pc]
                require(all(target in indegree for target in targets),
                        "branch or fallthrough leaves its actual function")
                successors[pc] = targets
                for target in targets:
                    indegree[target] += 1
            pending = [pc for pc in pcs if indegree[pc] == 0]
            removed = 0
            while pending:
                pc = pending.pop()
                removed += 1
                for target in successors[pc]:
                    indegree[target] -= 1
                    if indegree[target] == 0:
                        pending.append(target)
            require(removed == len(pcs), "machine function contains a cycle")

    def _initial_state(self):
        original = super()._initial_state()
        row = self.symbols[self.root_symbol]
        fn = self.functions[row["core_function"]]
        frame = Frame(self.root_symbol, 0, (32, 8 * len(fn["params"])) if self.internal_root else None,
                      (96, 8) if self.internal_root else None, dict(original.registers), None, frozenset())
        state = CallState(original.pc, original.path, original.registers, original.flags,
                          original.stack, original.stack_words, original.memory, original.visited, (frame,))
        if self.internal_root:
            for index, word in enumerate(self.words):
                start = 32 + index * 8
                for byte in range(8):
                    state.stack[start + byte] = self.z.Extract(byte * 8 + 7, byte * 8, word)
                state.stack_words[start] = word
        return state

    def _range_allowed(self, state, offset, size, writing):
        if offset is None:
            return False
        frame = state.frames[-1]
        low = self.stack_offset(state)
        if low <= offset and offset + size <= frame.entry_sp + (0 if writing else 8):
            return True
        if frame.output is not None:
            begin, extent = frame.output
            if begin <= offset and offset + size <= begin + extent:
                return True
        if not writing and frame.inputs is not None:
            begin, extent = frame.inputs
            if begin <= offset and offset + size <= begin + extent:
                return True
        return False

    def memory(self, state, address, size, value=None):
        offset = self.offset(address)
        if not self._range_allowed(state, offset, size, value is not None):
            self.faults.append(state.path)
            state.path = self.z.BoolVal(False, ctx=self.ctx)
            return None if value is not None else self.z.BitVecVal(0, size * 8, ctx=self.ctx)
        # This model has no caller heap. Read/write the independently tracked
        # stack bytes, including only the declared ancestor vector ranges.
        if value is not None:
            for start in list(state.stack_words):
                if offset < start + 8 and start < offset + size:
                    del state.stack_words[start]
            for index in range(size):
                state.stack[offset + index] = self.z.Extract(8 * index + 7, 8 * index, value)
            if size == 8:
                state.stack_words[offset] = value
            return None
        if size == 8 and offset in state.stack_words:
            return state.stack_words[offset]
        result = []
        for index in range(size):
            at = offset + index
            if at not in self.unknown_stack:
                self.unknown_stack[at] = self.z.BitVec("initial_stack_byte_" + str(at), 8, ctx=self.ctx)
            result.append(state.stack.get(at, self.unknown_stack[at]))
        return self.z.Concat(*reversed(result)) if size > 1 else result[0]

    def run(self):
        pending = [self._initial_state()]
        states = 0
        while pending:
            state = pending.pop()
            states += 1
            require(states <= LIMITS["machine_paths"], "machine path budget exceeded")
            while self._path_live(state):
                self.t.check_time()
                self.steps += 1
                require(self.steps <= LIMITS["machine_steps_across_paths"], "machine execution budget exceeded")
                require(state.pc in self.code and state.pc not in state.visited
                        and self.owner[state.pc] == state.frames[-1].symbol,
                        "machine instruction cycle or wrong function activation")
                state.visited = state.visited | {state.pc}
                finished, fork = self._instruction_step(state)
                if fork is not None:
                    pending.append(fork)
                if finished:
                    break
        if not self.outcomes:
            # Represent the empty terminal set without inventing a reachable
            # outcome. Bounds/ABI and total coverage must still be proved.
            self.outcomes.append({"kind": "abort", "path": self.z.BoolVal(False, ctx=self.ctx),
                                  "value": self.value(0), "memory": self.t.memory})
        return self.outcomes

    def _instruction_step(self, state):
        instruction = self.code[state.pc]
        if instruction.op == "call" and self.calls[state.pc] != "abort":
            return self._call(state, instruction)
        if instruction.op == "ret":
            return self._return(state)
        return super()._instruction_step(state)

    def _call(self, state, instruction):
        z, regs = self.z, state.registers
        target = self.calls[state.pc]
        symbol = self.owner[target]
        fn = self.functions[self.symbols[symbol]["core_function"]]
        self.call_count += 1
        require(self.call_count <= LIMITS["call_expansions"] * LIMITS["machine_paths"],
                "machine call expansion budget exceeded")
        require(len(state.frames) <= LIMITS["call_depth"]
                and symbol not in {frame.symbol for frame in state.frames}, "recursive or excessive machine call depth")
        input_offset, output_offset = self.offset(regs[7]), self.offset(regs[6])
        input_size = len(fn["params"]) * 8
        require(input_offset is not None and output_offset is not None
                and input_offset % 8 == output_offset % 8 == 0,
                "internal argument/result pointers are not exact aligned stack displacements")
        allowed = self._range_allowed(state, input_offset, input_size, False) and self._range_allowed(state, output_offset, 8, True)
        require(allowed and (input_size == 0 or input_offset + input_size <= output_offset
                            or output_offset + 8 <= input_offset),
                "internal ABI vectors escape authority or overlap")
        require(all(not (input_size and input_offset < frame.entry_sp + 8
                         and frame.entry_sp < input_offset + input_size)
                    and not (output_offset < frame.entry_sp + 8
                             and frame.entry_sp < output_offset + 8)
                    for frame in state.frames),
                "internal ABI vectors overlap an active return-address slot")
        words = [self.memory(state, regs[7] + self.value(i * 8), 8) for i in range(len(fn["params"]))]
        canonical = z.And(*[word == self.t.normalized(word, param["type"])
                             for word, param in zip(words, fn["params"])], z.BoolVal(True, ctx=self.ctx))
        self.abi_faults.append(z.And(state.path, z.Not(canonical)))
        saved = dict(regs)
        regs[4], fault = self.stack_adjustment("call", regs[4])
        self.abi_faults.append(z.And(state.path, fault))
        return_pc = state.pc + instruction.size
        self.memory(state, regs[4], 8, self.return_site(return_pc))
        entered = self.stack_offset(state)
        frame = Frame(symbol, entered, (input_offset, input_size), (output_offset, 8),
                      saved, return_pc, state.visited)
        state.frames += (frame,)
        state.visited = frozenset()
        state.pc = target
        return False, None

    def _return(self, state):
        z, regs = self.z, state.registers
        frame = state.frames[-1]
        address = z.simplify(self.memory(state, regs[4], 8))
        before = regs[4]
        regs[4], _ = self.stack_adjustment("ret", regs[4])
        expected_address = self.return_address if frame.return_pc is None else self.return_site(frame.return_pc)
        restored = z.And(address == expected_address, before == self.sp + self.value(frame.entry_sp),
                         regs[4] == self.sp + self.value(frame.entry_sp + 8),
                         *[regs[index] == frame.saved_registers[index] for index in (3, 5, 12, 13, 14, 15)])
        self.abi_faults.append(z.And(state.path, z.Not(restored)))
        value = regs[0]
        if frame.symbol != self.export:
            value = self.memory(state, self.sp + self.value(frame.output[0]), 8)
            typ = self.functions[self.symbols[frame.symbol]["core_function"]]["returns"][0]
            self.abi_faults.append(z.And(state.path, value != self.t.normalized(value, typ)))
        if frame.return_pc is None:
            self.outcomes.append({"kind": "return", "path": state.path, "value": value, "memory": state.memory})
            return True, None
        state.path = z.simplify(z.And(state.path, restored))
        state.pc = frame.return_pc
        state.visited = frame.caller_visits
        state.frames = state.frames[:-1]
        return False, None


def _identity(native_model):
    helpers = (("x64_decoder", "hia_safe_core_x64_decode_native.py", native_model),)
    return loaded_checker_identity(__name__, SOURCE_FILES, helpers)


def validate_call_artifact(document, object_bytes, final_bytes, *, export, timeout_ms=15000, query_directory=None):
    """Prove every real function and the public wrapper from supplied bytes.

    There is no compiler invocation, producer summary or serialized proof input.
    Non-vacuity and all four violation obligations run for every function.
    """
    require(type(timeout_ms) is int and 100 <= timeout_ms <= LIMITS["total_timeout_ms"],
            "timeout must be 100..60000 ms")
    started = time.monotonic()
    deadline = started + timeout_ms / 1000
    checked, functions, edges, order = _profile(document, export)
    binding = bind_call_artifact(object_bytes, final_bytes, tuple(functions), export)
    from .hia_safe_core_x64_decode_native import selected_safe_core_x64_decode
    native_model = selected_safe_core_x64_decode()
    identity = _identity(native_model)
    try:
        z = importlib.import_module("z3")
    except ImportError as error:
        raise CallProofRejected("pinned Z3 is unavailable; no proof") from error
    solver_identity = core._solver_identity(z)
    retained = None
    if query_directory is not None:
        retained = Path(query_directory).absolute()
        retained.mkdir(parents=False, exist_ok=False)
    report = {"schema": SCHEMA, "profile": PROFILE, "status": "unknown", "ok": False, "complete": False,
              "subject": {"core_sha256": checked.sha256, "input_sha256": checked.input_sha256,
                          "object_sha256": binding["binding"]["object_sha256"],
                          "final_image_sha256": binding["binding"]["final_image_sha256"], "entry_symbol": export},
              "image_binding": binding["binding"], "source_identity": identity, "solver": solver_identity,
              "functions": [], "obligations": [], "assumptions": ASSUMPTIONS, "limits": LIMITS,
              "claims": {"all_input_refinement_per_function_and_entry": False,
                         "exact_actual_callee_bytes_and_targets_bound": False,
                         "internal_vector_ABI_and_call_return_stack_checked": False,
                         "whole_language_soundness_proved": False, "execution_authority_granted": False,
                         "installed_native_service_qualified": False, "loaded_bytes_observed": False},
              "hosted_checker": True, "producer_reemission_used": False,
              "producer_summary_consumed": False, "finite_input_enumeration_used": False}
    indices = {name: index for index, name in enumerate(functions)}
    roots = [("__hia_native_fn_" + str(indices[name]), name) for name in order] + [(export, export)]

    def remaining():
        left = int((deadline - time.monotonic()) * 1000)
        require(left > 0, "total call validation deadline exhausted")
        return left

    try:
        for symbol, name in roots:
            t = CallTheory(z, remaining(), functions, native_model=native_model)
            t.deadline = deadline
            t.arguments(functions[name])
            reference = t.evaluate(name, [t.inputs[row["name"]] for row in functions[name]["params"]])
            machine = CallExecutor(t, binding, functions, edges, root_symbol=symbol, native_model=native_model)
            observed = machine.run()
            assumptions = [z.UGE(machine.sp, 16384), z.ULE(machine.sp, (1 << 64) - 128),
                           machine.sp & t.bv(15) == 8]
            if machine.internal_root:
                assumptions += [word == t.normalized(word, param["type"])
                                for word, param in zip(t.words, functions[name]["params"])]
            rc, ra, rv, rm = t.merge(reference)
            mc, ma, mv, mm = t.merge(observed)
            false = z.BoolVal(False, ctx=t.ctx)
            violations = [
                z.BoolVal(True, ctx=t.ctx), z.Or(*machine.faults, false),
                z.Or(*machine.abi_faults, false),
                z.Or(z.Not(rc), z.Not(mc), *t.incomplete, false),
                z.Or(ra != ma, z.And(z.Not(ra), rv != mv), rm != mm)]
            report["functions"].append({
                "symbol": symbol, "core_function": name, "root_ABI": "internal_vector" if machine.internal_root else "SysV_AMD64",
                "core_expansions": t.expansions, "machine_calls": machine.call_count,
                "decoded_instructions": len(machine.code), "machine_steps": machine.steps,
                "machine_paths": len(observed), "core_paths": len(reference),
                "maximum_stack_bytes": -machine.minimum_stack_offset})
            for (obligation, expected), violation in zip(core.ARTIFACT_OBLIGATIONS, violations):
                remaining()
                solver = z.Solver(ctx=t.ctx)
                solver.add(*assumptions, violation)
                solver.set(timeout=remaining())
                raw = (solver.sexpr() + "\n(check-sat)\n").encode()
                require(len(raw) <= 16 << 20, "SMT query byte budget exceeded")
                filename = str(len(report["obligations"])).zfill(3) + "-" + symbol + "-" + obligation + ".smt2"
                if retained is not None:
                    with (retained / filename).open("xb") as stream:
                        stream.write(raw)
                before = time.monotonic()
                decision = str(solver.check())
                row = {"symbol": symbol, "core_function": name, "name": obligation, "expected": expected,
                       "result": decision, "query_sha256": sha256(raw).hexdigest(),
                       "elapsed_seconds": time.monotonic() - before}
                if retained is not None:
                    row["query_file"] = filename
                    (retained / (filename + ".result.json")).write_text(json.dumps(row, sort_keys=True, indent=2) + "\n")
                report["obligations"].append(row)
                remaining()
                if decision != expected:
                    counterexample = None
                    if decision == "sat":
                        model = solver.model()
                        counterexample = {"symbol": symbol, "obligation": obligation,
                            "abi_words": [model.eval(word, model_completion=True).as_long() for word in t.words],
                            "initial_rsp": model.eval(machine.sp, model_completion=True).as_long()}
                    if counterexample is not None:
                        report["counterexample"] = counterexample
                        row["counterexample"] = counterexample
                        if retained is not None:
                            (retained / (filename + ".result.json")).write_text(json.dumps(row, sort_keys=True, indent=2) + "\n")
                    report["status"] = "refuted" if counterexample is not None else "unknown"
                    raise CallProofRejected(obligation + ": " + decision,
                                            validation=report, counterexample=counterexample)
        require(identity == _identity(native_model) and solver_identity == core._solver_identity(z),
                "checker or solver changed during call validation")
        require(len(report["obligations"]) == len(roots) * len(core.ARTIFACT_OBLIGATIONS),
                "complete per-function proof inventory differs")
        remaining()
        report.update(status="smt_validated", ok=True, complete=True)
        report["claims"].update(all_input_refinement_per_function_and_entry=True,
                               exact_actual_callee_bytes_and_targets_bound=True,
                               internal_vector_ABI_and_call_return_stack_checked=True)
        return report
    except (CallProofRejected, SafeCoreMachineRejected, core.SafeCoreRejected) as error:
        if isinstance(error, CallProofRejected) and error.validation is not None:
            raise
        raise CallProofRejected(str(error), validation=report) from error
    finally:
        report["elapsed_seconds"] = time.monotonic() - started


from .hia_loaded_source import register_loaded_module as _register_loaded_source
_register_loaded_source(__name__)

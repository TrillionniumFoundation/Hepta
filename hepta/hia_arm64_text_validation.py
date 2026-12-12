"""Pure Core-to-supplied-A64-text model equivalence, not execution authority.

The Core reader, byte decoder and arithmetic model are independent of the
producer. Success is sufficient syntactic equality after sound finite-width
rewrites, not a complete decision procedure for equivalent programs.
"""
from __future__ import annotations
from dataclasses import dataclass
import hashlib
import json
import re
from .hia_arm64_text_decode import Arm64TextRejected, decode_text

PROFILE = "hepta.hia.arm64.unsigned-scalar-xor-text-model.v1"
MAX_CORE_BYTES = 65536
_WIDTHS = {"u8": 8, "u32": 32, "u64": 64}
_OPS = {"int.add.wrap": "add", "int.sub.wrap": "sub",
        "int.mul.wrap": "mul", "bit.xor": "xor"}
_NAME = re.compile(r"[A-Za-z_][A-Za-z_0-9]{0,127}\Z")
_RESERVED = frozenset({"main", "start", "_start", "_init", "_fini",
    "__gmon_start__", "__cxa_finalize", "__dso_handle", "abort", "calloc",
    "malloc", "free", "memcpy", "memmove", "memset"})
ASSUMPTIONS = (
    "A64 little-endian integer instruction semantics as specified by Arm.",
    "The entry stack pointer is 16-byte aligned and a nonwrapping, readable/"
    "writable private stack interval of 16+frame_bytes is available.",
    "The stack interval is disjoint from the supplied instruction bytes; "
    "no concurrent modification, signals or architectural faults are modeled.",
    "Incoming X0..X5 values are arbitrary 64-bit words; each Core argument "
    "denotes the low bits of its declared unsigned width.",
    "The ordinary AAPCS64/Darwin integer call contract permits caller-saved "
    "register and NZCV changes; pointer authentication and arm64e are excluded.",
    "The supplied text begins at this function's entry and is interpreted "
    "in full; no object, relocation, final-image or loaded-byte binding is made.",
)


def _need(condition, message):
    if not condition:
        raise Arm64TextRejected(message)


@dataclass(frozen=True)
class _Node:
    op: str
    width: int
    children: tuple[int, ...] = ()
    value: int | None = None


class _Arena:
    """Hash-consed exact terms. Node identity, never a hash digest, decides equality."""
    def __init__(self):
        self.nodes = []
        self.depths = []
        self.index = {}
        self.projected = {}

    def make(self, op, width, children=(), value=None):
        _need(type(width) is int and 1 <= width <= 64, "invalid model width")
        node = _Node(op, width, children, value)
        found = self.index.get(node)
        if found is not None:
            return found
        depth = 1 + max((self.depths[c] for c in children), default=0)
        _need(len(self.nodes) < 8192 and depth <= 128,
              "bounded symbolic DAG required")
        ident = len(self.nodes)
        self.nodes.append(node); self.depths.append(depth); self.index[node] = ident
        return ident

    def const(self, width, value):
        return self.make("const", width, value=value & ((1 << width) - 1))

    def input(self, index):
        return self.make("input", 64, value=index)

    def extend(self, value, width):
        n = self.nodes[value]
        _need(width >= n.width, "zero-extension cannot narrow")
        if width == n.width:
            return value
        if n.op == "const":
            return self.const(width, n.value)
        if n.op == "zext":
            return self.extend(n.children[0], width)
        return self.make("zext", width, (value,))

    def project(self, value, width):
        n = self.nodes[value]
        _need(width <= n.width, "projection cannot widen")
        if width == n.width:
            return value
        key = (value, width)
        if key in self.projected:
            return self.projected[key]
        if n.op == "const":
            result = self.const(width, n.value)
        elif n.op == "zext":
            child = n.children[0]
            result = (self.extend(child, width) if width >= self.nodes[child].width
                      else self.project(child, width))
        elif n.op == "low":
            result = self.project(n.children[0], width)
        elif n.op in {"add", "sub", "mul", "xor"}:
            # Reduction modulo 2^w commutes with these operations for w<=n.width.
            result = self.binary(n.op, width,
                                 self.project(n.children[0], width),
                                 self.project(n.children[1], width))
        else:
            result = self.make("low", width, (value,))
        self.projected[key] = result
        return result

    def binary(self, operation, width, left, right):
        a, b = self.nodes[left], self.nodes[right]
        _need(a.width == b.width == width, "mixed-width model operation")
        if a.op == b.op == "const":
            value = {"add": lambda: a.value + b.value,
                     "sub": lambda: a.value - b.value,
                     "mul": lambda: a.value * b.value,
                     "xor": lambda: a.value ^ b.value}[operation]()
            return self.const(width, value)
        return self.make(operation, width, (left, right))

    def shift(self, operation, value, count):
        n = self.nodes[value]
        _need(n.width == 64 and type(count) is int and 0 <= count < 64,
              "64-bit immediate shift required")
        if count == 0:
            return value
        if n.op == "const":
            return self.const(64, n.value << count if operation == "lsl"
                              else n.value >> count)
        if operation == "lsr" and n.op == "lsl" and n.value == count:
            # ((x << k) mod 2^64) >> k = zero_extend(low_(64-k)(x)).
            return self.extend(self.project(n.children[0], 64 - count), 64)
        return self.make(operation, 64, (value,), count)

    def digest(self, root):
        reachable, pending = set(), [root]
        while pending:
            node = pending.pop()
            if node in reachable:
                continue
            reachable.add(node); pending.extend(self.nodes[node].children)
        order = sorted(reachable); mapping = {old: i for i, old in enumerate(order)}
        rows = [(self.nodes[i].op, self.nodes[i].width,
                 tuple(mapping[c] for c in self.nodes[i].children),
                 self.nodes[i].value) for i in order]
        data = json.dumps({"nodes": rows, "root": mapping[root]},
                          sort_keys=True, separators=(",", ":")).encode()
        return hashlib.sha256(data).hexdigest()


@dataclass(frozen=True)
class _Core:
    raw_sha256: str
    canonical_sha256: str
    export: str
    parameter_widths: tuple[int, ...]
    return_width: int
    operations: int
    result: int


def _keys(value, fields, where):
    _need(type(value) is dict and set(value) == set(fields),
          "exact " + where + " fields required")


def _name(value):
    _need(type(value) is str and _NAME.fullmatch(value) is not None
          and not value.startswith("__hia_"), "ordinary bounded identifier required")
    return value


def _parameters(value):
    _need(type(value) is list, "parameter list required")
    result = []
    for row in value:
        _keys(row, {"name", "type"}, "parameter")
        name = _name(row["name"])
        _need(type(row["type"]) is str and row["type"] in _WIDTHS,
              "only u8/u32/u64 scalar types")
        _need(name not in {p[0] for p in result}, "duplicate parameter")
        result.append((name, _WIDTHS[row["type"]]))
    return tuple(result)


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        _need(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def _number(text):
    _need(len(text) <= 21, "bounded integer literal required")
    return int(text)


def _no_float(text):
    raise Arm64TextRejected("floating/nonfinite JSON number is not in this subset")


def _read_core(raw, arena):
    _need(type(raw) is bytes and 0 < len(raw) <= MAX_CORE_BYTES,
          "bounded immutable Core JSON bytes required")
    try:
        core = json.loads(raw.decode("utf-8"), object_pairs_hook=_pairs,
                          parse_int=_number, parse_float=_no_float,
                          parse_constant=_no_float)
    except (UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise Arm64TextRejected("invalid bounded Core JSON") from exc
    fields = {"schema", "module", "functions"}
    if type(core) is dict and "exports" in core:
        fields.add("exports")
    _keys(core, fields, "program")
    _need(core["schema"] == "hepta.hia.program.v8", "only primitive v8 Core")
    _name(core["module"])
    _need(type(core["functions"]) is list and len(core["functions"]) == 1,
          "one scalar function required")
    fn = core["functions"][0]
    fields = {"name", "params", "returns", "effects", "entry", "blocks"}
    if type(fn) is dict and "return_loans" in fn:
        fields.add("return_loans")
    _keys(fn, fields, "function")
    export = _name(fn["name"])
    _need(export not in _RESERVED and not export.startswith("__"),
          "reserved external function")
    if "exports" in core:
        _need(type(core["exports"]) is list and core["exports"] == [export],
              "exact sole scalar export required")
    if "return_loans" in fn:
        _need(type(fn["return_loans"]) is list and fn["return_loans"] == [None],
              "no resource-return origin")
    params = _parameters(fn["params"])
    _need(len(params) <= 6, "at most six scalar parameters")
    _need(type(fn["returns"]) is list and len(fn["returns"]) == 1
          and type(fn["returns"][0]) is str and fn["returns"][0] in _WIDTHS,
          "exactly one unsigned result")
    width = _WIDTHS[fn["returns"][0]]
    _need(type(fn["effects"]) is list and not fn["effects"], "no effects")
    _name(fn["entry"])
    _need(type(fn["blocks"]) is list and len(fn["blocks"]) == 1, "one block")
    block = fn["blocks"][0]
    _keys(block, {"id", "params", "ops", "term"}, "block")
    _need(_name(block["id"]) == fn["entry"] and
          _parameters(block["params"]) == params, "entry/signature mismatch")
    _need(type(block["ops"]) is list and len(block["ops"]) <= 64,
          "at most 64 scalar operations")
    values = {name: (bits, arena.project(arena.input(i), bits))
              for i, (name, bits) in enumerate(params)}
    for op in block["ops"]:
        _keys(op, {"op", "args", "attrs", "out"}, "operation")
        opcode = op["op"]
        _need(type(opcode) is str and opcode in set(_OPS) | {"const"},
              "operation outside explicit scalar XOR subset")
        outputs = _parameters(op["out"])
        _need(len(outputs) == 1 and outputs[0][0] not in values,
              "exactly one fresh SSA result")
        name, bits = outputs[0]
        _need(type(op["args"]) is list, "argument list required")
        args = []
        for arg in op["args"]:
            _name(arg)
            _need(arg in values, "undefined or forward SSA use")
            _need(values[arg][0] == bits, "mixed-width operation")
            args.append(values[arg][1])
        if opcode == "const":
            _keys(op["attrs"], {"value"}, "constant")
            constant = op["attrs"]["value"]
            _need(not args and type(constant) is int and 0 <= constant < (1 << bits),
                  "bounded exact unsigned constant required")
            result = arena.const(bits, constant)
        else:
            _keys(op["attrs"], set(), "arithmetic attributes")
            _need(len(args) == 2, "binary scalar arity")
            result = arena.binary(_OPS[opcode], bits, *args)
        values[name] = (bits, result)
    term = block["term"]
    _keys(term, {"op", "values"}, "return")
    _need(term["op"] == "ret" and type(term["values"]) is list
          and len(term["values"]) == 1, "one explicit return")
    name = _name(term["values"][0])
    _need(name in values and values[name][0] == width, "return type/value mismatch")
    canonical = json.dumps(core, sort_keys=True, separators=(",", ":")).encode()
    return _Core(hashlib.sha256(raw).hexdigest(), hashlib.sha256(canonical).hexdigest(),
                 export, tuple(p[1] for p in params), width,
                 len(block["ops"]), values[name][1])


@dataclass(frozen=True)
class _Address:
    below_fp: int


def _machine_result(instructions, core, arena):
    _need(len(instructions) >= 6 and
          tuple(x.kind for x in instructions[:3]) ==
          ("save_fp_lr", "set_fp", "allocate") and
          tuple(x.kind for x in instructions[-3:]) ==
          ("restore_sp", "restore_fp_lr", "return_lr"),
          "complete single private frame and sole final return required")
    frame = instructions[2].operands[0]
    registers = {i: arena.input(i) for i in range(len(core.parameter_widths))}
    slots = {}
    zero = arena.const(64, 0)

    def value(register):
        if register == 31:
            return zero  # Called only for data-processing sources, never an address.
        result = registers.get(register)
        _need(type(result) is int, "uninitialized integer register or pointer-as-data")
        return result

    for ins in instructions[3:-3]:
        op, fields = ins.kind, ins.operands
        if op == "move":
            rd, rn = fields
            registers[rd] = value(rn)
        elif op in {"movz", "movk"}:
            rd, immediate, shift = fields
            if op == "movz":
                result = immediate << shift
            else:
                prior = arena.nodes[value(rd)]
                _need(prior.op == "const", "MOVK requires an initialized constant")
                mask = 65535 << shift
                result = (prior.value & ~mask) | (immediate << shift)
            registers[rd] = arena.const(64, result)
        elif op in {"lsl", "lsr"}:
            rd, rn, shift = fields
            registers[rd] = arena.shift(op, value(rn), shift)
        elif op in {"add", "sub", "mul", "xor"}:
            rd, rn, rm = fields
            registers[rd] = arena.binary(op, 64, value(rn), value(rm))
        elif op == "address":
            distance = fields[0]
            _need(distance <= frame, "slot lies outside allocated private frame")
            # Frame slots are [FP-frame,FP-8], disjoint from saved FP/LR
            # at [FP,FP+15]. No register arithmetic can forge this token.
            registers[16] = _Address(distance)
        elif op in {"load", "store"}:
            address = registers.get(16)
            _need(type(address) is _Address and 8 <= address.below_fp <= frame,
                  "missing checked private-slot address")
            rd = fields[0]
            if op == "load":
                _need(address.below_fp in slots, "read of unwritten private slot")
                registers[rd] = slots[address.below_fp]
            else:
                slots[address.below_fp] = value(rd)
        else:
            # Frame changes, a second return, or frame record accesses cannot
            # be hidden in the body. All bytes were decoded, including suffix.
            raise Arm64TextRejected("control/frame instruction inside scalar body")
    result = value(0)
    # The exact final SP<-FP; LDP post-index restores entry SP, saved FP and LR.
    # Protected save slots cannot be modified by any admitted body memory op.
    return result, frame, len(slots)


@dataclass(frozen=True)
class TextEquivalence:
    """Immutable model observation. It is not an Agent proof or executable receipt."""
    core_sha256: str
    canonical_core_sha256: str
    text_sha256: str
    export: str
    parameter_widths: tuple[int, ...]
    return_width: int
    core_operations: int
    instructions: int
    frame_bytes: int
    written_slots: int
    result_expression_sha256: str
    symbolic_nodes: int

    def evidence(self):
        return {
            "schema": PROFILE,
            "status": "matched_under_explicit_model",
            "core_sha256": self.core_sha256,
            "canonical_core_sha256": self.canonical_core_sha256,
            "text_sha256": self.text_sha256,
            "export": self.export,
            "parameter_widths": list(self.parameter_widths),
            "return_width": self.return_width,
            "core_operations": self.core_operations,
            "instructions": self.instructions,
            "frame_bytes": self.frame_bytes,
            "written_slots": self.written_slots,
            "result_expression_sha256": self.result_expression_sha256,
            "symbolic_nodes": self.symbolic_nodes,
            "assumptions": list(ASSUMPTIONS),
            "object_binding": False,
            "final_image_binding": False,
            "loaded_bytes_binding": False,
            "producer_reemission_used": False,
            "solver_used": False,
            "native_execution_observed": False,
            "formal_model_proof_checked": False,
            "execution_authority": False,
            "global_safety_claim": False,
        }


def validate_scalar_text(core_bytes, text_bytes, *, profile):
    """Establish equality of two model terms for all admitted argument words.

    A rejected term comparison means this checker did not establish the claim.
    It is not a counterexample or a proof that the programs differ.
    This function never compiles, links, loads, solves or executes instructions.
    """
    _need(type(profile) is str and profile == PROFILE, "explicit reviewed text profile")
    arena = _Arena()
    core = _read_core(core_bytes, arena)
    instructions = decode_text(text_bytes)
    observed, frame, slots = _machine_result(instructions, core, arena)
    expected = arena.extend(core.result, 64)
    _need(observed == expected,
          "equivalence not established by the closed structural model")
    return TextEquivalence(
        core.raw_sha256, core.canonical_sha256, hashlib.sha256(text_bytes).hexdigest(),
        core.export, core.parameter_widths, core.return_width, core.operations,
        len(instructions), frame, slots, arena.digest(expected), len(arena.nodes))

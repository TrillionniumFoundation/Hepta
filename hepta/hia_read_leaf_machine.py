"""Opt-in x86-64 register lowering for one verified read-only Core leaf.

The ordinary v5 plan and image are checked first. This separate research
profile accepts neither executable bytes nor caller-supplied copy sequences.
The profile does not extend standard artifact publication or installed owners.
"""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

from . import hia_machine_plan as plans
from . import hia_program_native as native
from .hia_program import VerifiedProgram, _decode, verify_program

SCHEMA = "hepta.hia.read-leaf-plan.v1"
PROFILE = "hepta.hia.program.direct-linux-x86_64-read-leaf.v1"
# The prologue consumes the input and output-array pointers before any
# scalar definition. No admitted operation or returning call uses these.
EXTRA = ("r8", "r9", "rdi", "rsi")
_TYPES = {"bool", "u8", "u32", "u64", "usize"}
_BINARY = {"int.add.wrap": "add", "int.sub.wrap": "sub", "int.mul.wrap": "imul_rr",
           "bit.and": "and_", "bit.or": "or_", "bit.xor": "xor",
           "bool.and": "and_", "bool.or": "or_"}
_COMPARE = {"compare.eq": "e", "compare.ne": "ne", "compare.lt": "b",
            "compare.le": "be", "compare.gt": "a", "compare.ge": "ae"}
_SHIFT = {"int.shl.checked": "shl", "int.shr.checked": "shr"}
IN_PLACE = frozenset(_BINARY) | frozenset(_SHIFT) | {"int.cast", "bit.not"}
_OPS = set(_BINARY) | set(_COMPARE) | set(_SHIFT) | {
    "const", "bit.not", "bool.not", "int.cast", "select",
    "buffer.load", "buffer.load.u64.le", "buffer.len"}


@dataclass(frozen=True)
class ReadLeafImage:
    object_bytes: bytes
    text_bytes: bytes
    sha256: str
    core_sha256: str
    implementation_sha256: str
    machine_plan_sha256: str
    canonical_object_sha256: str
    function_frames: tuple[tuple[str, int], ...]
    foreign_buffer_exports: tuple[tuple[str, int], ...]
    profile: str = PROFILE
    target: str = native.TARGET


def _require(condition, reason):
    if not condition:
        raise plans.MachinePlanRejected("E_HIA_MACHINE_PLAN: read leaf " + reason)


def _check_leaf(fn, base, extra):
    _require([p["type"] for p in fn["params"]] == ["readbuf"] and fn["returns"] == ["u32"]
             and set(fn["effects"]) <= {"read", "trap"}, "requires one readbuf and one u32 result")
    _require(base["schema"] == plans.MACHINE_V5 and
             base["instruction_selection"]["scalar_select"] == "cmov_scalar", "requires v5 and cmov_scalar")
    assigned = base["value_registers"].get(fn["name"], {})
    _require(set(assigned.values()) <= set(plans.VALUE_REGISTERS), "base may only use saved registers")
    _require(type(extra) is dict and not set(assigned).intersection(extra)
             and all(type(v) is str and v in EXTRA for v in extra.values()), "invalid transient registers")
    seen = set()
    # Scan backwards so that every output, including a dead write, conflicts
    # with all live inputs. Block parameters occupy the same definition point.
    for block in fn["blocks"]:
        active = set(plans._terminal_arguments(block["term"])) & extra.keys()

        def disjoint(names):
            _require(len({extra[n] for n in names}) == len(names), "interfering transient registers")

        disjoint(active)
        for op in reversed(block["ops"]):
            _require(op["op"] in _OPS and len(op["out"]) == 1, "unsupported operation")
            if op["op"] == "int.cast":
                _require(op["attrs"] == {"mode": "wrap"}, "requires wrapping casts")
            out, = op["out"]
            _require(out["type"] in _TYPES, "unsupported result type")
            value = out["name"]
            if value in extra:
                _require(op["op"] != "const", "literals do not need transient registers")
                active.add(value)
                seen.add(value)
            active.update(set(op["args"]) & extra.keys())
            disjoint(active)
            active.discard(value)
        for param in block["params"]:
            _require(param["type"] in _TYPES | {"readbuf"}, "unsupported block parameter")
            value = param["name"]
            if value in extra:
                _require(param["type"] in _TYPES, "loan register")
                active.add(value)
                seen.add(value)
        disjoint(active)
    _require(seen == set(extra), "unknown transient definition")


def _realize(fn, base, extra, requests):
    """Tie a dead first input to the result of a reviewed two-address op."""
    _require(type(requests) is list and all(type(n) is str for n in requests)
             and len(requests) == len(set(requests)), "invalid in-place choices")
    pending = set(requests)
    homes = {**base["value_registers"].get(fn["name"], {}), **extra}
    result = dict(homes)
    for block in fn["blocks"]:
        # Read backwards independently of the allocating Agent. Interference
        # has already been checked on the original inclusive allocation.
        active = set(plans._terminal_arguments(block["term"]))
        ties = {}
        for op in reversed(block["ops"]):
            dst = op["out"][0]["name"]
            if dst in pending:
                _require(op["op"] in IN_PLACE and dst in homes, "invalid tie destination")
                src = op["args"][0]
                _require(src in homes and src not in active and homes[dst] != homes[src],
                         "tie requires the final use of a distinct register")
                ties[dst] = src
                pending.remove(dst)
            active.discard(dst)
            active.update(op["args"])
        # A swap changes only future assignments in this closed block.
        # Neither home can contain any other value live across this op.
        perm = {r: r for r in (*plans.VALUE_REGISTERS, *EXTRA)}
        for op in block["ops"]:
            dst = op["out"][0]["name"]
            if dst in homes:
                reg = homes[dst]
                if dst in ties:
                    other = homes[ties[dst]]
                    perm[reg], perm[other] = perm[other], perm[reg]
                result[dst] = perm[reg]
        # Forward replay: check every actual machine operand and terminator
        # source against the last definition stored in that location.
        state = {result[p["name"]]: p["name"] for p in block["params"] if p["name"] in result}
        def inspect(args):
            for name in args:
                if name in result:
                    _require(state.get(result[name]) == name, "physical register collision")
        for op in block["ops"]:
            inspect(op["args"])
            dst = op["out"][0]["name"]
            if dst in result:
                for src in op["args"]:
                    if src in result and result[src] == result[dst]:
                        _require(ties.get(dst) == src, "unreviewed overlapping operand")
                state[result[dst]] = dst
        inspect(plans._terminal_arguments(block["term"]))
    _require(not pending, "unknown tie destination")
    return result


def _copies(pairs):
    """Order parallel assignments and replay each source identity symbolically."""
    pending = dict(pairs)
    _require(len(pending) == len(pairs), "duplicate destination")
    pending = {dst: src for dst, src in pending.items() if dst != src}
    cycle = ("reg", "rdx")
    moves = []
    while pending:
        needed = set(pending.values())
        ready = [dst for dst in pending if dst not in needed]
        if ready:
            for dst in ready:
                moves.append((dst, pending.pop(dst)))
        else:
            # Only cycles remain. Preserve one source and consume every
            # reference to it before reusing rdx for a different cycle.
            _require(cycle not in needed, "occupied copy temporary")
            source = next(iter(pending.values()))
            moves.append((cycle, source))
            for dst in pending:
                if pending[dst] == source:
                    pending[dst] = cycle
    state = {}
    for dst, src in moves:
        state[dst] = state.get(src, src)
    _require(all(state.get(dst, dst) == src for dst, src in pairs), "edge permutation mismatch")
    return moves


class _ReadLeaf(native._Function):
    def __init__(self, parent, fn, index):
        super().__init__(parent, fn, index)
        # Add the checked caller-clobbered locations only after the ordinary
        # v5 frame was allocated. Their old stack slots stay reserved.
        self.value_registers = parent.homes
        self.constants = {op["out"][0]["name"]: int(op["attrs"]["value"])
                          for b in fn["blocks"] for op in b["ops"] if op["op"] == "const"
                          and (op["out"][0]["name"] not in self.value_registers
                               or int(op["attrs"]["value"]) < 1 << 31)}

    def load(self, name, reg="rax", word=0):
        if name in self.constants:
            self.c.mov_imm(reg, self.constants[name])
        elif self.value_registers.get(name) != reg:
            super().load(name, reg, word)

    def _source(self, name, scratch):
        if name in self.value_registers and name not in self.constants:
            return self.value_registers[name]
        self.load(name, scratch)
        return scratch

    def _place(self, name, word):
        if name in self.constants:
            return ("literal", self.constants[name])
        if name in self.value_registers:
            return ("reg", self.value_registers[name])
        return ("slot", self.slots[name]+word*8)

    def edge(self, target, arguments):
        pairs = []
        for arg, param in zip(arguments, self.blocks[target]["params"], strict=True):
            _require(self.types[arg] == param["type"], "edge type mismatch")
            for i in range(native._words(param["type"])):
                pairs.append((self._place(param["name"], i), self._place(arg, i)))
        # rax is available even while rdx holds a saved cycle value.
        for (dst_type, dst), (src_type, src) in _copies(pairs):
            target_reg = dst if dst_type == "reg" else "rax"
            if src_type == "slot":
                self.c.load(target_reg, "rbp", src)
            elif src_type == "literal":
                self.c.mov_imm(target_reg, src)
            elif dst_type == "reg":
                self.c.mov_rr(dst, src)
            else:
                target_reg = src
            if dst_type == "slot":
                self.c.store("rbp", dst, target_reg)
        self.c.jmp(self.block_label(target))

    def operation(self, ins):
        op, args = ins["op"], ins["args"]
        out = ins["out"][0]
        name, typ = out["name"], out["type"]
        dst = self.value_registers.get(name, "rax")
        c = self.c
        if op == "const":
            if name not in self.constants:
                c.mov_imm(dst, int(ins["attrs"]["value"]))
            return
        if op in _BINARY:
            self.load(args[0], dst)
            action = _BINARY[op]
            imm = self.constants.get(args[1])
            if action == "imul_rr" and imm and imm & (imm-1) == 0:
                # Unsigned low product by 2**k, then canonical narrowing.
                c.shift_imm("shl", dst, imm.bit_length()-1)
            elif action != "imul_rr" and imm is not None and 0 <= imm < 1 << 31:
                c.alu_imm(action.rstrip("_"), dst, imm)
            else:
                getattr(c, action)(dst, self._source(args[1], "rcx"))
            if not op.startswith("bool."):
                native._normalize(c, dst, typ)
        elif op in _COMPARE:
            first = self._source(args[0], "rax")
            imm = self.constants.get(args[1])
            if imm is not None and 0 <= imm < 1 << 31:
                c.alu_imm("cmp", first, imm)
            else:
                c.cmp(first, self._source(args[1], "rcx"))
            c.setcc(_COMPARE[op], dst)
        elif op == "int.cast":
            self.load(args[0], dst)
            native._normalize(c, dst, typ)
        elif op in _SHIFT:
            amount = self.constants.get(args[1])
            if amount is None or not 0 <= amount < native.WIDTHS[typ]:
                # Preserve the checked trap, including invalid literal shifts.
                return super().operation(ins)
            self.load(args[0], dst)
            c.shift_imm(_SHIFT[op], dst, amount)
            native._normalize(c, dst, typ)
        elif op == "bit.not":
            self.load(args[0], dst)
            c.bitnot(dst)
            native._normalize(c, dst, typ)
        elif op == "buffer.len":
            self.load(args[0], dst, word=1)
        elif op == "select":
            cond = self._source(args[0], "rax")
            c.test(cond, cond)
            self.load(args[2], dst)
            c.cmov("ne", dst, self._source(args[1], "rcx"))
        else:
            # Byte and little-endian word loads keep all original guards.
            return super().operation(ins)
        if name not in self.value_registers:
            self.store(name, dst)


def _identity():
    return sha256(native._implementation_hash().encode()+b"\0"+Path(__file__).read_bytes()).hexdigest()


def emit_read_leaf_machine(program, *, plan, foreign_buffer_exports):
    """Emit a separate research object only after full ordinary v5 admission."""
    from . import hia_machine_x64 as x64, hia_machine_elf as elf, hia_native_byte_abi as abi
    from . import hia_core_lowering_selection as lowering, hia_core_emitter_selection as emitter
    from . import hia_byte_wrapper_selection as wrapper, hia_machine_object_selection as obj
    _require(type(program) is VerifiedProgram and type(plan) is dict, "requires verified Core and plain plan")
    snap, raw = _decode(plan)
    _require(set(snap) == {"schema", "base", "transient_registers", "in_place"} and snap["schema"] == SCHEMA
             and type(snap["base"]) is dict, "unknown plan")
    with (x64.native_encoding_scope(), lowering.native_core_lowering_scope(vars(native)),
          emitter.native_core_emitter_scope(vars(native)), wrapper.native_byte_wrapper_scope(vars(abi)),
          obj.native_machine_object_scope(vars(elf))):
        _require(not any((lowering.active_core_lowering(), emitter.active_core_emitter(),
                          wrapper.active_byte_wrapper(), obj.active_machine_object(),
                          x64.native_implementation_identity(), plans.native_implementation_identity())),
                 "incompatible with selected installed owners")
        before = _identity()
        checked = verify_program(program)
        baseline = native.emit_program_machine(program, machine_plan=snap["base"],
                                               foreign_buffer_exports=foreign_buffer_exports)
        base = plans.validate_plan(checked, snap["base"])
        document = checked.as_dict()
        _require(checked.sha256 == baseline.core_sha256 and document["schema"] == "hepta.hia.program.v9"
                 and len(document["functions"]) == 1 and len(baseline.foreign_buffer_exports) == 1,
                 "requires one primitive v9 borrowed-byte export")
        fn, = document["functions"]
        _check_leaf(fn, base, snap["transient_registers"])
        backend = native._Emitter(document, checked.scalar_entrypoints, base["block_order"],
                                  baseline.foreign_buffer_exports, base)
        backend.homes = _realize(fn, base, snap["transient_registers"], snap["in_place"])
        backend.c.align(backend.function_alignment)
        _ReadLeaf(backend, fn, 0).render()
        backend.c.align(backend.function_alignment)
        backend.wrapper(fn)
        _require(tuple(backend.frames) == baseline.function_frames and
                 tuple(backend.exports) == baseline.exports, "changed frame or ABI")
        text, relocations = backend.c.finalize()
        _require(len(text) <= native.MAX_TEXT_BYTES and all(r["symbol"] in {"abort", "__hia_native_fn_0"}
                 for r in relocations), "invalid text or relocation")
        image = native.write_elf_object(text, backend.symbols, relocations,
                                        text_alignment=max(16, backend.function_alignment))
        _require(len(image) <= native.MAX_ARTIFACT_BYTES, "artifact too large")
        native._inspect_object(image, baseline.exports)
        _require(_identity() == before, "emitter changed")
        return ReadLeafImage(image, text, sha256(image).hexdigest(), checked.sha256, before,
                             sha256(raw).hexdigest(), baseline.sha256, tuple(backend.frames),
                             baseline.foreign_buffer_exports)

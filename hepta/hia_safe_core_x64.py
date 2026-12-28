"""Independent, closed x86-64 byte semantics used by Safe Core validation.

This module intentionally imports neither the encoder nor the lowering module.
It decodes the final linked bytes, models integer flags and SysV stack effects,
and rejects unreviewed encodings.  These Python semantics are in the proof's
trust base; they are not an independently machine-checked Intel ISA model.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import struct


class SafeCoreMachineRejected(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise SafeCoreMachineRejected("E_HIA_SAFE_CORE_MACHINE: " + message)


@dataclass(frozen=True)
class Instruction:
    op: str
    args: tuple
    size: int


def decode(data, *, selfhost_scalar_forms=False, word_memory_forms=False, selfhost_u32_forms=False,
           selfhost_u32_arithmetic_forms=False, _compiler_shift=False, _compiler_buffer=False):
    """Decode complete bytes, including unreachable code, with exact boundaries."""
    require(type(data) is bytes and 0 < len(data) <= 65536, "machine text budget exceeded")
    require(type(selfhost_scalar_forms) is bool, "explicit instruction profile required")
    require(type(word_memory_forms) is bool, "explicit word-memory instruction profile required")
    require(type(selfhost_u32_forms) is bool and (not selfhost_u32_forms or selfhost_scalar_forms),
            "u32 normalization requires its explicit selfhost instruction profile")
    require(type(selfhost_u32_arithmetic_forms) is bool and
            (not selfhost_u32_arithmetic_forms or selfhost_u32_forms),
            "u32 arithmetic requires its separate explicit normalization and arithmetic profiles")
    require(type(_compiler_buffer) is bool and (not _compiler_buffer or _compiler_shift is True),
            "compiler buffer forms need their own compiler decoder")
    require(type(_compiler_shift) is bool and not (_compiler_shift and (selfhost_scalar_forms or word_memory_forms)),
            "explicit independent compiler instruction selection required")
    result, pc = {}, 0
    while pc < len(data):
        begin, rex = pc, None

        def take(count):
            nonlocal pc
            require(pc + count <= len(data), "truncated machine instruction")
            value = data[pc:pc + count]
            pc += count
            return value

        opcode = take(1)[0]
        if 0x40 <= opcode <= 0x4f:
            rex = opcode
            require(not rex & 2, "indexed memory addressing is outside the profile")
            opcode = take(1)[0]
        wide = rex is not None and bool(rex & 8)
        high_b = 8 if rex is not None and rex & 1 else 0
        high_r = 8 if rex is not None and rex & 4 else 0

        def modrm():
            value = take(1)[0]
            mode, group, low = value >> 6, (value >> 3) & 7, value & 7
            reg, rm = group + high_r, low + high_b
            require(mode in (2, 3), "only register or explicit base/disp32 addressing is admitted")
            if mode == 2:
                if low == 4:
                    require(take(1) == b"\x24", "unknown SIB addressing")
                disp = struct.unpack("<i", take(4))[0]
                return mode, reg, rm, disp, group
            return mode, reg, rm, None, group

        if 0x50 <= opcode <= 0x5f:
            require(rex is None or rex == 0x41, "unreviewed stack instruction prefix")
            op, args = ("push" if opcode < 0x58 else "pop"), ((opcode & 7) + high_b,)
        elif 0xb8 <= opcode <= 0xbf:
            require(rex is None or rex in (0x41, 0x48, 0x49), "unreviewed immediate prefix")
            value = int.from_bytes(take(8 if wide else 4), "little")
            op, args = "imm", ((opcode & 7) + high_b, value)
        elif opcode in (0xc3, 0xc9, 0x90):
            require(rex is None, "unreviewed single-byte prefix")
            op, args = {0xc3: "ret", 0xc9: "leave", 0x90: "nop"}[opcode], ()
        elif opcode in (0xe8, 0xe9):
            require(rex is None, "unreviewed direct branch prefix")
            displacement = struct.unpack("<i", take(4))[0]
            op, args = ("call" if opcode == 0xe8 else "jmp"), (pc + displacement,)
        elif opcode == 0x0f:
            extension = take(1)[0]
            if 0x80 <= extension <= 0x8f:
                require(rex is None, "unreviewed conditional branch prefix")
                displacement = struct.unpack("<i", take(4))[0]
                op, args = "jcc", (extension & 15, pc + displacement)
            elif 0x90 <= extension <= 0x9f:
                mode, reg, rm, disp, group = modrm()
                require(not wide and mode == 3 and group == 0 and high_r == 0 and rex is not None,
                        "unreviewed SETcc byte register")
                op, args = "setcc", (extension & 15, rm)
            elif extension == 0x45:
                mode, reg, rm, disp, group = modrm()
                require(wide and mode == 3,
                        "only 64-bit register-register CMOVNE is admitted")
                # Register-only selection has no conditional memory access.
                # REX.R extends the destination; REX.B extends the source.
                op, args = "cmovne", (reg, rm)
            elif extension == 0xaf:
                mode, reg, rm, disp, group = modrm()
                require(wide and mode == 3,
                        "only 64-bit register-register IMUL is admitted")
                op, args = "imul", (reg, rm)
            elif extension == 0xb6:
                mode, reg, rm, disp, group = modrm()
                require(wide and mode == 2, "unreviewed zero-extending byte load")
                op, args = "load8", (reg, rm, disp)
            elif word_memory_forms and 0xc8 <= extension <= 0xcf:
                # Only the reviewed 64-bit register BSWAP form is admitted.
                # The opcode's low bits select the register; only REX.B
                # extends it.  BSWAP preserves all condition flags.
                require(rex in (0x48, 0x49), "unreviewed BSWAP width or prefix")
                op, args = "bswap", ((extension & 7) + high_b,)
            elif extension == 0x0b:
                require(rex is None, "unreviewed UD2 prefix")
                op, args = "ud2", ()
            else:
                raise SafeCoreMachineRejected("unsupported 0F opcode")
        elif (selfhost_scalar_forms and rex == 0x48 and opcode == 0x8b
              and data[pc:pc + 2] == b"\x04\x24"):
            # The selfhost scalar body probes its newly allocated stack frame.
            # Admit only MOV RAX,[RSP], without changing the ordinary ModRM
            # profile. The existing memory model retains arbitrary initial
            # bytes and still proves this read lies within the active stack.
            take(2)
            op, args = "load", (0, 4, 0)
        elif selfhost_scalar_forms and rex == 0x48 and opcode == 0x25:
            # AND RAX,sign-extended imm32 has the same modeled ALU semantics
            # as the admitted register ModRM spelling. Only this exact REX.W
            # accumulator form is added to the explicit selfhost profile.
            immediate = int.from_bytes(take(4), "little", signed=True)
            op, args = "immediate_alu", ("and", 0, immediate)
        elif (selfhost_u32_forms and rex is None and opcode == 0x89
              and data[pc:pc + 1] == b"\xc0"):
            # Only the actual HIA u32 normalization spelling MOV EAX,EAX.
            # A 32-bit GPR write clears RAX[63:32] and MOV preserves flags.
            # It is neither a 64-bit self-copy nor an AND (which changes flags).
            # No other narrow move, register pair or memory form is added.
            take(1)
            op, args = "normalize_rax_u32", ()
        elif (selfhost_u32_arithmetic_forms and rex is None and opcode in (0x01, 0x29)
              and data[pc:pc + 1] == b"\xc8"):
            # The actual HIA source producer uses exactly ADD/SUB EAX,ECX.
            # Both inputs are low 32 bits; the destination write zero-extends.
            # This separate gate does not widen the MOV-only u32 profile.
            take(1)
            op, args = "alu_rax_u32", ("add" if opcode == 0x01 else "sub",)
        elif opcode in (0x89, 0x8b, 0x8d, 0x88):
            mode, reg, rm, disp, group = modrm()
            if opcode == 0x88:
                require(not wide and rex is not None and mode == 2, "unreviewed byte store")
                op, args = "store8", (rm, disp, reg)
            else:
                require(wide, "non-64-bit ordinary move is outside the profile")
                if opcode == 0x89 and mode == 3:
                    op, args = "mov", (rm, reg)
                elif opcode == 0x89:
                    op, args = "store", (rm, disp, reg)
                else:
                    require(mode == 2, "unreviewed move/LEA register form")
                    op, args = ("load" if opcode == 0x8b else "lea"), (reg, rm, disp)
        elif opcode in (0x01, 0x29, 0x21, 0x09, 0x31, 0x39, 0x85):
            mode, reg, rm, disp, group = modrm()
            require(wide and mode == 3, "unreviewed ALU memory or narrow operand")
            op = {0x01: "add", 0x29: "sub", 0x21: "and", 0x09: "or", 0x31: "xor",
                  0x39: "cmp", 0x85: "test"}[opcode]
            args = (rm, reg)
        elif opcode in (0x81, 0x83):
            mode, reg, rm, disp, group = modrm()
            require(wide and mode == 3 and high_r == 0 and group in (0, 1, 4, 5, 6, 7),
                    "unreviewed immediate ALU instruction")
            immediate = int.from_bytes(take(4 if opcode == 0x81 else 1), "little", signed=True)
            op, args = "immediate_alu", ({0: "add", 1: "or", 4: "and", 5: "sub", 6: "xor", 7: "cmp"}[group], rm, immediate)
        elif opcode == 0xd3 and _compiler_shift:
            form = take(1)
            require(rex == 0x48 and (form == b"\xe8" or (_compiler_buffer and form == b"\xe0")),
                    "only selected compiler RAX, CL forms are admitted")
            op, args = ("shr_rax_cl" if form == b"\xe8" else "shl_rax_cl"), ()
        elif opcode == 0xc1:
            mode, reg, rm, disp, group = modrm()
            count = take(1)[0]
            require(wide and mode == 3 and high_r == 0 and group in (4, 5) and count < 64,
                    "unreviewed shift instruction")
            op, args = ("shl" if group == 4 else "shr"), (rm, count)
        elif opcode == 0xf7:
            mode, reg, rm, disp, group = modrm()
            require(wide and mode == 3 and high_r == 0 and group == 2,
                    "unreviewed unary instruction")
            op, args = "not", (rm,)
        else:
            raise SafeCoreMachineRejected(f"unsupported machine opcode at byte {begin}")
        result[begin] = Instruction(op, args, pc - begin)
        require(len(result) <= 8192, "decoded instruction budget exceeded")
    for pc, instruction in result.items():
        if instruction.op in ("jmp", "jcc"):
            require(instruction.args[-1] in result, "branch is not an exact instruction boundary")
        if instruction.op in ("jcc", "setcc"):
            require(instruction.args[0] in (2, 3, 4, 5, 6, 7),
                    "only reviewed unsigned/equality conditions are admitted")
    return result


def _decode_compiler_ranges(data, ranges, *, internal=False):
    """Decode complete symbol bodies at their actual PCs in the original linked text."""
    require(type(data) is bytes and len(data) <= 8 * 1024 * 1024 and type(ranges) is tuple
            and (1 <= len(ranges) <= 5 if internal else 2 <= len(ranges) <= 3), "invalid compiler body count")
    code, last, total = {}, 0, 0
    for start, end in ranges:
        require(type(start) is int and type(end) is int and last <= start < end <= len(data),
                "overlapping or out-of-bounds compiler body")
        total += end - start
        require(total <= 65536, "selected text exceeds the ordinary machine budget")
        # decode() rejects branch targets outside this exact function. Relative
        # calls can cross these intervals only at independently bound targets.
        body = decode(data[start:end], _compiler_shift=True, _compiler_buffer=internal)
        for off, insn in body.items():
            args = insn.args
            if insn.op in ("jmp", "jcc", "call"):
                args = (*args[:-1], args[-1] + start)
            code[off + start] = Instruction(insn.op, args, insn.size)
        require(len(code) <= 8192 and body[next(reversed(body))].op in ("ret", "ud2", "jmp"),
                "compiler function exceeds instruction budget or permits fallthrough")
        last = end
    return code


@dataclass
class State:
    pc: int
    path: object
    registers: dict
    flags: dict
    stack: dict
    stack_words: dict
    memory: object
    visited: frozenset = field(default_factory=frozenset)
    call_frames: tuple = ()
    backedges: int = 0
    output_word: object = None

    def fork(self, pc, path):
        return State(pc, path, dict(self.registers), dict(self.flags), dict(self.stack),
                     dict(self.stack_words), self.memory, self.visited, self.call_frames, self.backedges, self.output_word)


class Executor:
    """Symbolically execute exact decoded bytes under an explicit caller contract."""

    def __init__(self, theory, binding, words, loan, *, selfhost_scalar_forms=False,
                 word_memory_forms=False, acyclic_scalar_calls=False, selfhost_u32_forms=False,
                 selfhost_u32_arithmetic_forms=False, borrowed_ranges=(), ranges_admitted=None,
                 _compiler_ranges=None, _buffer_backedges=None):
        self.t, self.z, self.ctx = theory, theory.z, theory.ctx
        self.internal = _buffer_backedges is not None
        if self.internal:
            require(_compiler_ranges is not None and type(_buffer_backedges) is int and 0 <= _buffer_backedges <= 24
                    and loan is not None and loan[2] == "mutbuf" and 2 <= len(words) <= 4,
                    "invalid internal buffer compiler call contract")
            self.backedge_limit = _buffer_backedges
            self.max_backedges = 0
        if _compiler_ranges is None:
            self.code = decode(binding["text"], selfhost_scalar_forms=selfhost_scalar_forms,
                               word_memory_forms=word_memory_forms, selfhost_u32_forms=selfhost_u32_forms,
                               selfhost_u32_arithmetic_forms=selfhost_u32_arithmetic_forms)
        else:
            require(acyclic_scalar_calls is True and (self.internal or loan is None) and not borrowed_ranges
                    and not (selfhost_scalar_forms or word_memory_forms or selfhost_u32_forms
                             or selfhost_u32_arithmetic_forms), "mixed compiler fragment profiles")
            self.code = _decode_compiler_ranges(binding["text"], _compiler_ranges, internal=self.internal)
            if self.internal:
                back = [op.op for pc, op in self.code.items() if op.op in ("jmp", "jcc") and op.args[-1] <= pc]
                require(back == (["jmp"] if self.backedge_limit else []), "unexpected compiler machine backedge")
        self.word_memory_forms = word_memory_forms or self.internal
        require(type(acyclic_scalar_calls) is bool, "explicit scalar-call instruction profile required")
        self.acyclic_scalar_calls = acyclic_scalar_calls
        self.calls, self.entry = binding["calls"], binding["entry"]
        require({pc for pc, op in self.code.items() if op.op == "call"} == set(self.calls),
                "call instruction inventory differs from checked relocations")
        for pc, target in self.calls.items():
            if target != "abort":
                require(target in self.code and self.code[pc].args == (target,),
                        "call target is not an admitted function boundary")
        self.loan = loan
        self.borrowed_ranges = borrowed_ranges
        self.ranges_admitted = ranges_admitted
        if borrowed_ranges:
            require(word_memory_forms and loan is None and len(borrowed_ranges) in (2, 3)
                    and self.z.is_bool(ranges_admitted), "explicit word ranges need a complete ABI guard")
        self.words = words
        self.initial = {i: self.z.BitVec("native_register_" + str(i), 64, ctx=self.ctx) for i in range(16)}
        self.sp = self.z.BitVec("initial_rsp", 64, ctx=self.ctx)
        self.codebase = self.z.BitVec("loaded_text_base", 64, ctx=self.ctx)
        self.return_address = self.z.BitVec("caller_return_address", 64, ctx=self.ctx)
        self.initial[4] = self.sp
        if self.internal:
            # RDI/RSI point to private caller storage, independent of the data
            # loan and of this frame. Additional registers stay unconstrained.
            self.inptr, self.outptr = self.initial[7], self.initial[6]
        for reg, value in zip((7, 6, 2, 1, 8, 9), () if self.internal else words):
            self.initial[reg] = value
        self.unknown_stack = {}
        self.outcomes, self.faults, self.abi_faults = [], [], []
        self.steps = 0
        self.minimum_stack_offset = 0

    def value(self, n):
        return self.z.BitVecVal(n & ((1 << 64) - 1), 64, ctx=self.ctx)

    def offset(self, address):
        delta = self.z.simplify(address - self.sp)
        if not self.z.is_bv_value(delta):
            return None
        return delta.as_signed_long()

    def stack_offset(self, state):
        offset = self.offset(state.registers[4])
        require(offset is not None and -16384 <= offset <= 8,
                "stack pointer is not a bounded displacement of the caller stack")
        self.minimum_stack_offset = min(self.minimum_stack_offset, offset)
        return offset

    def _compiler_access(self, address, size):
        # For a nonwrapping loan the modular displacement is in [0,length)
        # exactly for addresses inside it. An address below pointer has
        # displacement >= 2^64-pointer. A separate SMT obligation checks
        # this predicate against absolute bounds for every address.
        require(self.internal and size in (1, 8), "unexpected compiler data access")
        pointer, length, _ = self.loan
        delta = self.z.simplify(address - pointer)
        return (self.z.ULT(delta, length) if size == 1 else
                self.z.And(self.z.ULE(delta, length), self.z.UGE(length - delta, size)))

    def memory(self, state, address, size, value=None):
        write = value is not None
        offset = self.offset(address)
        if offset is not None:
            low = self.stack_offset(state)
            allowed = low <= offset and offset + size <= (0 if write else 8)
            if not allowed:
                self.faults.append(state.path)
                state.path = self.z.BoolVal(False, ctx=self.ctx)
            if write:
                # Preserve exact aligned word values without asking the SMT
                # simplifier to reconstruct concatenated byte-extract additions.
                # Every overlapping write invalidates the cache first; bytes
                # remain authoritative for partial or unaligned reads.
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
        if self.internal:
            # Recognize only an exact offset from an ABI pointer. No heuristic
            # conversion of a symbolic data address to an argument or result.
            for pointer, is_output in ((self.inptr, False), (self.outptr, True)):
                delta = self.z.simplify(address - pointer)
                if not self.z.is_bv_value(delta):
                    continue
                disp = delta.as_signed_long()
                require(size == 8 and write == is_output and disp >= 0 and disp % 8 == 0,
                        "invalid internal compiler argument or result access")
                if is_output:
                    require(disp == 0 and state.output_word is None, "unexpected internal result store")
                    state.output_word = value
                    return None
                require(disp // 8 < len(self.words), "internal compiler argument overread")
                return self.words[disp // 8]
        sizes = (1, 8) if self.word_memory_forms else (1,)
        ranges = self.borrowed_ranges or (() if self.loan is None else (self.loan,))
        permitted = []
        for pointer, length, typ in ranges:
            if size not in sizes or write and typ != "mutbuf":
                continue
            if self.internal:
                permitted.append(self._compiler_access(address, size))
            elif self.word_memory_forms:
                end = pointer + length
                # A single permitted range must cover every byte. Adjacent
                # ranges cannot jointly authorize a crossing word access.
                permitted.append(self.z.And(self.z.UGE(length, size), self.z.UGE(end, pointer),
                    self.z.UGE(address, pointer), self.z.ULE(address, end),
                    self.z.UGE(end - address, size)))
            else:
                permitted.append(self.z.And(length != 0, self.z.UGE(address, pointer),
                                            self.z.ULT(address, pointer + length)))
        if not permitted:
            self.faults.append(state.path)
            state.path = self.z.BoolVal(False, ctx=self.ctx)
            return self.z.BitVecVal(0, size * 8, ctx=self.ctx)
        allowed = permitted[0] if len(permitted) == 1 else self.z.Or(*permitted)
        if self.borrowed_ranges:
            allowed = self.z.And(self.ranges_admitted, allowed)
        self.faults.append(self.z.And(state.path, self.z.Not(allowed)))
        state.path = self.z.simplify(self.z.And(state.path, allowed))
        if write:
            for index in range(size):
                state.memory = self.z.Store(state.memory, address + self.value(index),
                                           self.z.Extract(8 * index + 7, 8 * index, value))
            return None
        values = [self.z.Select(state.memory, address + self.value(index)) for index in range(size)]
        return self.z.Concat(*reversed(values)) if size > 1 else values[0]

    def condition(self, state, code):
        zf, cf = state.flags["zf"], state.flags["cf"]
        return {2: lambda: cf, 3: lambda: self.z.Not(cf), 4: lambda: zf,
                5: lambda: self.z.Not(zf), 6: lambda: self.z.Or(cf, zf),
                7: lambda: self.z.And(self.z.Not(cf), self.z.Not(zf))}[code]()

    def alu(self, state, action, destination, right):
        left = state.registers[destination]
        if action in ("add", "sub", "cmp"):
            result = left + right if action == "add" else left - right
            cf = self.z.ULT(result, left) if action == "add" else self.z.ULT(left, right)
        else:
            result = left & right if action in ("and", "test") else left | right if action == "or" else left ^ right
            cf = self.z.BoolVal(False, ctx=self.ctx)
        state.flags = {"zf": result == 0, "cf": cf}
        if action not in ("cmp", "test"):
            state.registers[destination] = self.z.simplify(result)

    def run(self):
        z = self.z
        stack = {i: z.Extract(8 * i + 7, 8 * i, self.return_address) for i in range(8)}
        initial = State(self.entry, z.BoolVal(True, ctx=self.ctx), dict(self.initial),
                        {f: z.Bool("initial_" + f, ctx=self.ctx) for f in ("zf", "cf")},
                        stack, {0: self.return_address}, self.t.memory)
        pending = [initial]
        states = 0
        while pending:
            state = pending.pop()
            states += 1
            require(states <= 4096, "machine path budget exceeded")
            while not z.is_false(z.simplify(state.path)):
                self.t.check_time()
                self.steps += 1
                require(self.steps <= 65536, "machine execution budget exceeded")
                visit = (state.pc, state.call_frames) if self.acyclic_scalar_calls else state.pc
                if self.internal:
                    visit = (visit, state.backedges)
                require(state.pc in self.code and visit not in state.visited,
                        "unknown instruction entry, machine cycle or recursion")
                state.visited = state.visited | {visit}
                instruction = self.code[state.pc]
                op, args, nextpc = instruction.op, instruction.args, state.pc + instruction.size
                regs = state.registers
                if op == "imm":
                    regs[args[0]] = self.value(args[1])
                elif op == "mov":
                    regs[args[0]] = regs[args[1]]
                elif op == "normalize_rax_u32":
                    regs[0] = z.ZeroExt(32, z.Extract(31, 0, regs[0]))
                elif op == "alu_rax_u32":
                    left, right = z.Extract(31, 0, regs[0]), z.Extract(31, 0, regs[1])
                    result = left + right if args[0] == "add" else left - right
                    state.flags = {"zf": result == 0,
                        "cf": z.ULT(result, left) if args[0] == "add" else z.ULT(left, right)}
                    regs[0] = z.simplify(z.ZeroExt(32, result))
                elif op == "bswap":
                    register = args[0]
                    old = regs[register]
                    regs[register] = z.simplify(z.Concat(
                        *[z.Extract(8 * byte + 7, 8 * byte, old) for byte in range(8)]))
                elif op == "cmovne":
                    destination, source = args
                    # Both operands and ZF belong to the pre-instruction state;
                    # this also preserves self-aliases. CMOV never changes flags.
                    regs[destination] = z.simplify(z.If(z.Not(state.flags["zf"]),
                        regs[source], regs[destination]))
                elif op == "imul":
                    destination, source = args
                    # Two-operand IMUL keeps the low product. CF (and OF,
                    # outside this decoder's condition set) reports signed
                    # truncation, not unsigned overflow. Read both operands
                    # before writing, including self-aliases.
                    full = z.SignExt(64, regs[destination]) * z.SignExt(64, regs[source])
                    product = z.Extract(63, 0, full)
                    regs[destination] = z.simplify(product)
                    # ZF is architecturally undefined. A fresh arbitrary value
                    # overapproximates every allowed result; preserving the old
                    # ZF or deriving it from the product could prove false code.
                    state.flags = {"cf": full != z.SignExt(64, product),
                        "zf": z.Bool("imul_undefined_zf_step_" + str(self.steps), ctx=self.ctx)}
                elif op in ("load", "load8", "lea"):
                    dst, base, disp = args
                    address = z.simplify(regs[base] + self.value(disp))
                    regs[dst] = (address if op == "lea" else self.memory(state, address, 8) if op == "load"
                                 else z.ZeroExt(56, self.memory(state, address, 1)))
                elif op in ("store", "store8"):
                    base, disp, src = args
                    self.memory(state, z.simplify(regs[base] + self.value(disp)), 8 if op == "store" else 1, regs[src])
                elif op in ("add", "sub", "and", "or", "xor", "cmp", "test"):
                    self.alu(state, op, args[0], regs[args[1]])
                elif op == "immediate_alu":
                    self.alu(state, args[0], args[1], self.value(args[2]))
                elif op == "not":
                    regs[args[0]] = ~regs[args[0]]
                elif op in ("shr_rax_cl", "shl_rax_cl"):
                    # x86 reads the low six count bits. A zero effective
                    # count preserves both flags observed by this model.
                    old, count = regs[0], regs[1] & self.value(63)
                    left = op == "shl_rax_cl"
                    regs[0] = z.simplify(old << count if left else z.LShR(old, count))
                    carry_bit = self.value(64) - count if left else count - 1
                    state.flags = {
                        "zf": z.If(count == 0, state.flags["zf"], regs[0] == 0),
                        "cf": z.If(count == 0, state.flags["cf"],
                                   z.Extract(0, 0, z.LShR(old, carry_bit)) == 1)}
                elif op in ("shl", "shr"):
                    register, count = args
                    if count:
                        old = regs[register]
                        regs[register] = z.simplify(old << count if op == "shl" else z.LShR(old, count))
                        state.flags = {"zf": regs[register] == 0,
                                       "cf": z.Extract(64 - count if op == "shl" else count - 1,
                                                       64 - count if op == "shl" else count - 1, old) == 1}
                elif op == "setcc":
                    condition, register = args
                    regs[register] = z.simplify((regs[register] & self.value(~255)) |
                                               z.If(self.condition(state, condition), self.value(1), self.value(0)))
                elif op == "push":
                    value = regs[args[0]]
                    regs[4] = z.simplify(regs[4] - self.value(8))
                    self.memory(state, regs[4], 8, value)
                elif op in ("pop", "leave"):
                    register = args[0] if op == "pop" else 5
                    if op == "leave":
                        regs[4] = regs[5]
                    value = self.memory(state, regs[4], 8)
                    regs[4] = z.simplify(regs[4] + self.value(8))
                    regs[register] = value
                elif op == "call":
                    self.abi_faults.append(z.And(state.path, (regs[4] & self.value(15)) != 0))
                    target = self.calls[state.pc]
                    # CALL writes its return address before entering either a
                    # local function or a nonreturning external one.  Modelling
                    # abort as terminal must not erase this stack memory access.
                    regs[4] = z.simplify(regs[4] - self.value(8))
                    self.memory(state, regs[4], 8, self.codebase + self.value(nextpc))
                    if target == "abort":
                        require(not self.internal or state.output_word is None, "internal output written before abort")
                        self.outcomes.append(dict(kind="abort", path=state.path, value=self.value(0), memory=state.memory))
                        break
                    if self.acyclic_scalar_calls:
                        require(target not in {self.entry, *(frame[1] for frame in state.call_frames)},
                                "recursive machine call is outside the scalar-call profile")
                        require(len(state.call_frames) < 4, "scalar-call machine depth exceeds four functions")
                        state.call_frames += ((nextpc, target),)
                    state.pc = target
                    continue
                elif op == "ret":
                    address = z.simplify(self.memory(state, regs[4], 8))
                    regs[4] = z.simplify(regs[4] + self.value(8))
                    if self.acyclic_scalar_calls and state.call_frames:
                        expected, _ = state.call_frames[-1]
                        require(z.eq(address, z.simplify(self.codebase + self.value(expected))),
                                "scalar-call return does not match its exact active call site")
                        state.call_frames = state.call_frames[:-1]
                        state.pc = expected
                        continue
                    if z.eq(address, self.return_address):
                        restored = z.And(regs[4] == self.sp + self.value(8),
                                         *[regs[r] == self.initial[r] for r in (3, 5, 12, 13, 14, 15)])
                        self.abi_faults.append(z.And(state.path, z.Not(restored)))
                        result = state.output_word if self.internal else regs[0]
                        require(result is not None, "internal compiler return without result store")
                        self.outcomes.append(dict(kind="return", path=state.path, value=result, memory=state.memory))
                        break
                    require(not self.internal, "unexpected internal compiler return address")
                    displacement = z.simplify(address - self.codebase)
                    if not z.is_bv_value(displacement) or displacement.as_long() not in self.code:
                        self.faults.append(state.path)
                        break
                    state.pc = displacement.as_long()
                    continue
                elif op == "jmp":
                    if self.internal and args[0] <= state.pc:
                        state.backedges += 1
                        require(state.backedges <= self.backedge_limit, "compiler machine backedge budget exhausted")
                        self.max_backedges = max(self.max_backedges, state.backedges)
                    state.pc = args[0]
                    continue
                elif op == "jcc":
                    condition = self.condition(state, args[0])
                    pending.append(state.fork(args[1], z.simplify(z.And(state.path, condition))))
                    state.path = z.simplify(z.And(state.path, z.Not(condition)))
                elif op == "ud2":
                    self.faults.append(state.path)
                    break
                elif op != "nop":
                    raise SafeCoreMachineRejected("instruction has no reviewed semantics")
                state.pc = nextpc
        return self.outcomes

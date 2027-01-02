"""Independent bounded validation of actual Win64 scalar COFF machine bytes.

The checker does not import the emitter, x64 Code encoder or COFF writer.
It decodes the actual records/instructions, checks every stack access and
nonvolatile-register restriction, and compares a bounded symbolic expression
DAG with admitted Core. Equality is sufficient for this finite arithmetic
domain, not a decision procedure for arbitrary machine-code equivalence or a
formal proof of the decoder, ISA, language checker, OS loader or hardware.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import struct

from .hia_arm64_scalar import MacOSArm64ScalarRejected, _checked_scalar

SCHEMA = "hepta.hia.windows-x64-scalar-translation-validation.v1"
MAX_INSTRUCTIONS = 1024
MAX_SYMBOLIC_NODES = 8192
MAX_SYMBOLIC_DEPTH = 256
_WIDTHS = {"u8": 8, "u32": 32, "u64": 64}


class WindowsX64VerificationRejected(ValueError):
    """Actual object bytes failed the finite independent translation check."""


def _require(condition, message):
    if not condition:
        raise WindowsX64VerificationRejected("E_HIA_WINDOWS_X64_VERIFY: " + message)


def _coff_sections(data):
    """Parse actual finite records without consulting the producer's metadata."""
    _require(type(data) is bytes and 140 <= len(data) <= 65536, "bounded immutable COFF")
    machine, count, stamp, symbols, symbol_count, optional, flags = struct.unpack_from("<HHIIIHH", data)
    _require((machine, count, stamp, symbol_count, optional, flags) == (0x8664, 3, 0, 7, 0, 0),
            "exact scalar COFF header")
    _require(140 <= symbols and symbols + 7 * 18 + 4 <= len(data), "complete symbol table")
    strings = symbols + 7 * 18
    _require(strings + struct.unpack_from("<I", data, strings)[0] == len(data), "exact string-table extent")
    result = {}
    extents = [(0, 140), (symbols, len(data))]
    for index, expected in enumerate((b".text", b".xdata", b".pdata")):
        name, virtual, address, length, pointer, reloc, line, nreloc, nline, characteristics = \
            struct.unpack_from("<8sIIIIIIHHI", data, 20 + 40 * index)
        _require(name.rstrip(b"\0") == expected and virtual == address == line == nline == 0,
                "exact scalar section identity")
        _require(characteristics == (0x60500020 if index == 0 else 0x40300040),
                "read-only sections with text-only execution")
        _require(140 <= pointer and 0 < length <= 32768 and pointer + length <= symbols,
                "bounded nonempty section payload")
        _require(pointer % (16 if index == 0 else 4) == 0, "section file alignment")
        _require((nreloc, reloc) == (0, 0) if index < 2 else nreloc == 3 and reloc > 0,
                "only pdata carries its three relocations")
        extents.append((pointer, pointer + length))
        result[expected.decode()] = data[pointer:pointer + length]
        if index == 2:
            _require(reloc + 30 <= symbols, "complete pdata relocation table")
            _require([struct.unpack_from("<IIH", data, reloc + i * 10) for i in range(3)]
                    == [(0, 0, 3), (4, 0, 3), (8, 2, 3)], "exact pdata RVA relocations")
            extents.append((reloc, reloc + 30))
        # Section symbols, including auxiliary length/relocation records, must
        # bind the section that the pdata relocations actually reference.
        symbol = struct.unpack_from("<8sIhHBB", data, symbols + 36 * index)
        _require(symbol == (name, 0, index + 1, 0, 3, 1), "exact static section symbol")
        auxiliary = struct.unpack_from("<IHHIhBBH", data, symbols + 36 * index + 18)
        _require(auxiliary == (length, nreloc, 0, 0, 0, 0, 0, 0), "exact section auxiliary record")
    extents.sort()
    _require(all(left[1] <= right[0] for left, right in zip(extents, extents[1:])),
            "nonoverlapping object records")
    _require(all(not any(data[left[1]:right[0]]) for left, right in zip(extents, extents[1:])),
            "only zero alignment padding outside records")
    _require(result[".pdata"] == struct.pack("<III", 0, len(result[".text"]), 0),
            "complete function extent and unwind RVA addends")
    _require(len(result[".xdata"]) == 8, "one bounded unwind record")
    unwind, text = result[".xdata"], result[".text"]
    _require(unwind[:2] == b"\x01\x07" and unwind[3:5] == b"\0\x07",
            "version-one handler-free seven-byte allocation prolog")
    if unwind[2] == 1:
        _require(unwind[5] & 15 == 2 and unwind[6:] == b"\0\0", "small allocation unwind code")
        frame = ((unwind[5] >> 4) + 1) * 8
    else:
        _require(unwind[2] == 2 and unwind[5] == 1, "large allocation unwind code")
        frame = struct.unpack_from("<H", unwind, 6)[0] * 8
        _require(frame > 128, "shortest unwind allocation encoding")
    _require(8 <= frame <= 568 and frame % 16 == 8, "finite 16-byte-aligned body stack")
    immediate = struct.pack("<I", frame)
    _require(text.startswith(b"\x48\x81\xec" + immediate)
            and text.endswith(b"\x48\x81\xc4" + immediate + b"\xc3"),
            "unwind allocation matches actual instruction bytes")
    return result, frame


def _function_symbol(data, expected):
    table = struct.unpack_from("<I", data, 8)[0]
    name, value, section, typ, storage, auxiliary = struct.unpack_from("<8sIhHBB", data, table + 6 * 18)
    _require((value, section, typ, storage, auxiliary) == (0, 1, 0x20, 2, 0),
             "exact public function at the beginning of text")
    encoded = expected.encode("ascii")
    strings = data[table + 7 * 18:]
    if len(encoded) <= 8:
        _require(name == encoded.ljust(8, b"\0") and strings == struct.pack("<I", 4),
                 "exact short public export and empty string table")
    else:
        _require(name == struct.pack("<II", 0, 4)
                 and strings == struct.pack("<I", 5 + len(encoded)) + encoded + b"\0",
                 "exact long public export and string table")


def _decode(text):
    """Decode only reviewed 64-bit integer forms; all bytes must be consumed."""
    cursor, instructions = 0, []

    def take(length):
        nonlocal cursor
        _require(cursor + length <= len(text), "complete x64 instruction")
        value = text[cursor:cursor + length]
        cursor += length
        return value

    while cursor < len(text):
        _require(len(instructions) < MAX_INSTRUCTIONS, "bounded instruction count")
        prefix = take(1)[0]
        if prefix == 0xc3:
            instructions.append(("ret",))
            continue
        _require(prefix in (0x48, 0x49, 0x4c, 0x4d), "reviewed REX.W encoding required")
        opcode = take(1)[0]
        if 0xb8 <= opcode <= 0xbf:
            _require(prefix & 4 == 0, "no unused REX.R on immediate move")
            instructions.append(("const", opcode - 0xb8 + ((prefix & 1) << 3),
                                 struct.unpack("<Q", take(8))[0]))
            continue
        if opcode == 0x0f:
            _require(take(1)[0] == 0xaf, "only two-operand integer multiply in 0F family")
            opcode = 0x0faf
        _require(opcode in (0x89, 0x8b, 0x01, 0x29, 0x0faf, 0x81, 0xc1),
                 "instruction outside the closed integer decoder")
        modrm = take(1)[0]
        mode = modrm >> 6
        register = ((modrm >> 3) & 7) | ((prefix & 4) << 1)
        operand = (modrm & 7) | ((prefix & 1) << 3)
        if opcode in (0x81, 0xc1):
            _require(mode == 3 and prefix & 4 == 0, "register-only arithmetic/shift immediate")
            if opcode == 0x81:
                _require(register in (0, 5), "only add/sub immediate forms")
                instructions.append(("addi" if register == 0 else "subi", operand,
                                     struct.unpack("<i", take(4))[0]))
            else:
                _require(register in (4, 5), "only logical left/right immediate shifts")
                count = take(1)[0]
                _require(count in (32, 56), "only declared unsigned-width normalization shifts")
                instructions.append(("shl" if register == 4 else "shr", operand, count))
            continue
        if mode == 2:
            _require(opcode in (0x89, 0x8b) and operand == 4 and take(1) == b"\x24",
                     "only unindexed RSP-relative word memory")
            displacement = struct.unpack("<i", take(4))[0]
            instructions.append(("store" if opcode == 0x89 else "load", register, displacement))
            continue
        _require(mode == 3 and opcode != 0x8b, "reviewed register instruction form")
        if opcode == 0x89:
            instructions.append(("move", operand, register))
        elif opcode == 0x0faf:
            instructions.append(("mul", register, operand))
        else:
            instructions.append(("add" if opcode == 0x01 else "sub", operand, register))
    return instructions


class _Expressions:
    """Hash-consed modular integer expressions with explicit finite bounds.

    A mask may move through add/sub/mul because reducing modulo 2**w is a
    ring homomorphism. No identities for division, shifts, pointers, undefined
    values or unbounded control flow are assumed. Node IDs keep comparison and
    storage bounded even when source values are reused many times.
    """
    def __init__(self):
        self.nodes = []
        self.depths = []
        self.interned = {}
        # One validation owns this cache. A shared expression can occur on both
        # sides of every operation; node interning alone does not bound repeated
        # mask traversal. Only two narrowing widths exist, so this table has at
        # most twice MAX_SYMBOLIC_NODES entries and never crosses object/Core
        # boundaries.
        self.masked = {}

    def intern(self, key, operands=()):
        if key in self.interned:
            return self.interned[key]
        _require(len(self.nodes) < MAX_SYMBOLIC_NODES, "bounded symbolic node count")
        depth = 1 + max((self.depths[value] for value in operands), default=0)
        _require(depth <= MAX_SYMBOLIC_DEPTH, "bounded symbolic expression depth")
        value = len(self.nodes)
        self.interned[key] = value
        self.nodes.append(key)
        self.depths.append(depth)
        return value

    def constant(self, value):
        return self.intern(("constant", value & ((1 << 64) - 1)))

    def argument(self, index):
        return self.intern(("argument", index))

    def mask(self, width, value):
        _require(width in (8, 32, 64), "declared scalar bit width")
        if width == 64:
            return value
        key = (width, value)
        if key in self.masked:
            return self.masked[key]
        node = self.nodes[value]
        if node[0] == "constant":
            result = self.constant(node[1] & ((1 << width) - 1))
        elif node[0] == "mask":
            result = value if node[1] <= width else self.mask(width, node[2])
        elif node[0] in ("add", "sub", "mul"):
            result = value if node[1] <= width else self.binary(node[0], width, node[2], node[3])
        else:
            result = self.intern(("mask", width, value), (value,))
        self.masked[key] = result
        return result

    def binary(self, operation, width, left, right):
        left, right = self.mask(width, left), self.mask(width, right)
        a, b = self.nodes[left], self.nodes[right]
        if a[0] == b[0] == "constant":
            value = {"add": lambda: a[1] + b[1], "sub": lambda: a[1] - b[1],
                     "mul": lambda: a[1] * b[1]}[operation]()
            return self.constant(value & ((1 << width) - 1))
        return self.intern((operation, width, left, right), (left, right))


def _core_result(expressions, function, block):
    values = {parameter["name"]: expressions.mask(_WIDTHS[parameter["type"]], expressions.argument(index))
              for index, parameter in enumerate(block["params"])}
    for operation in block["ops"]:
        result = operation["out"][0]
        width = _WIDTHS[result["type"]]
        if operation["op"] == "const":
            value = expressions.constant(operation["attrs"]["value"])
        else:
            opcode = {"int.add.wrap": "add", "int.sub.wrap": "sub", "int.mul.wrap": "mul"}[operation["op"]]
            value = expressions.binary(opcode, width, values[operation["args"][0]], values[operation["args"][1]])
        values[result["name"]] = value
    return expressions.mask(_WIDTHS[function["returns"][0]], values[block["term"]["values"][0]])


def _machine_result(expressions, instructions, frame, parameter_count):
    _require(len(instructions) >= 4 and instructions[0] == ("subi", 4, frame)
             and instructions[-2:] == [("addi", 4, frame), ("ret",)],
             "one allocation, matching restoration and terminal return")
    argument_registers = (1, 2, 8, 9)
    registers = {argument_registers[i]: expressions.argument(i) for i in range(min(4, parameter_count))}
    incoming = {frame + 40 + 8 * (i - 4): expressions.argument(i) for i in range(4, parameter_count)}
    stack = {}
    accesses = []

    def read(register):
        _require(register in registers, "no undefined or nonvolatile register read")
        return registers[register]

    def write(register, value):
        _require(register in (0, 10), "only RAX/R10 may be written in the scalar body")
        registers[register] = value

    cursor = 1
    while cursor < len(instructions) - 2:
        instruction = instructions[cursor]
        opcode = instruction[0]
        _require(opcode in ("const", "move", "load", "store", "add", "sub", "mul", "shl"),
                 "no control flow, syscall, extra RSP mutation or unmatched shift in body")
        if opcode == "const":
            write(instruction[1], expressions.constant(instruction[2]))
        elif opcode == "move":
            write(instruction[1], read(instruction[2]))
        elif opcode in ("load", "store"):
            register, displacement = instruction[1:]
            local = 0 <= displacement <= frame - 8 and displacement % 8 == 0
            if opcode == "store":
                _require(local, "stack write must remain wholly inside the allocated frame")
                stack[displacement] = read(register)
            else:
                _require((local and displacement in stack) or displacement in incoming,
                         "stack read requires initialized frame slot or exact fifth/sixth parameter")
                write(register, stack[displacement] if local else incoming[displacement])
            accesses.append((opcode, displacement))
        elif opcode == "shl":
            register, count = instruction[1:]
            _require(cursor + 1 < len(instructions) - 2
                     and instructions[cursor + 1] == ("shr", register, count),
                     "paired logical shifts must normalize one declared width")
            write(register, expressions.mask(64 - count, read(register)))
            cursor += 1
        else:
            write(instruction[1], expressions.binary(opcode, 64, read(instruction[1]), read(instruction[2])))
        cursor += 1
    return read(0), tuple(accesses)


@dataclass(frozen=True)
class WindowsX64ScalarVerification:
    core_sha256: str
    input_sha256: str
    object_sha256: str
    text_sha256: str
    export: str
    frame_bytes: int
    instructions: int
    stack_accesses: int
    symbolic_nodes: int
    schema: str = SCHEMA
    backend_refinement_proved: bool = False
    whole_native_delivery_qualified: bool = False


def verify_windows_x64_scalar_object(program, object_bytes):
    """Check actual COFF and a sufficient finite arithmetic translation relation.

    The ABI assumes a valid caller with its return address/shadow space and the
    declared stack parameters. Every body memory access is checked; the return
    instruction is the sole implicit return-address read. The result is bound
    to these bytes and this admitted Core, not an execution/publication permit.
    """
    try:
        checked, function, block = _checked_scalar(program)
    except MacOSArm64ScalarRejected as error:
        raise WindowsX64VerificationRejected("E_HIA_WINDOWS_X64_VERIFY: finite current Core required") from error
    sections, frame = _coff_sections(object_bytes)
    _function_symbol(object_bytes, function["name"])
    instructions = _decode(sections[".text"])
    expressions = _Expressions()
    expected = _core_result(expressions, function, block)
    actual, accesses = _machine_result(expressions, instructions, frame, len(function["params"]))
    _require(actual == expected, "machine result differs from the admitted unsigned Core expression")
    return WindowsX64ScalarVerification(checked.sha256, checked.input_sha256,
        sha256(object_bytes).hexdigest(), sha256(sections[".text"]).hexdigest(), function["name"],
        frame, len(instructions), len(accesses), len(expressions.nodes))



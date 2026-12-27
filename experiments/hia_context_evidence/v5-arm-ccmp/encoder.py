"""AArch64 register plan parser and narrow extensions to the actual HIA emitter."""

import re
from hepta.hia_machine_aarch64_direct import A64Code
from hepta.hia_machine_aarch64_elf import write_elf_object
from hepta.hia_machine_aarch64_macho import write_macho_object
from hepta.hia_arm64_object_format import bind_supplied_arm64_scalar_object, _elf
from core import need, Reject, sha

LINUX = "aarch64-unknown-linux-gnu"
ANDROID = "aarch64-linux-android"
APPLE = {
    "arm64-apple-macos13": "macos",
    "arm64-apple-ios16": "ios",
    "arm64-apple-ios16-simulator": "ios-simulator",
}
TARGETS = (LINUX, ANDROID, *APPLE)
REGS = tuple(f"x{i}" for i in (*range(8), *range(9, 14)))
CONDITION = {"eq": "e", "ne": "ne", "hs": "ae", "lo": "b", "hi": "a", "ls": "be"}


class Leaf(A64Code):
    """No user-provided word interface. Each admitted instruction emits one word."""

    def instruction(self, src, fields):
        op = fields[0]
        args = fields[1:]
        support = "A64Code"
        constant = None

        def register(i, zero=False):
            token = args[i]
            if zero and token == "xzr":
                return 31
            need(token in REGS, "register", "plan")
            return self._reg(token)

        def number(i, maximum):
            s = args[i]
            need(
                re.fullmatch(r"0|[1-9][0-9]?", s) and int(s) <= maximum,
                "numeric_range",
                "plan",
            )
            return int(s)

        def literal(i):
            nonlocal constant
            value = args[i]
            need(
                value.startswith("@") and value[1:] in src.constants, "literal", "plan"
            )
            constant = value[1:]
            return src.constants[constant]

        def count(n):
            need(len(args) == n, "arity", "plan")

        def condition(tag):
            need(self.flags == "subtract" and tag in CONDITION, "flags", "plan")
            return CONDITION[tag]

        if op == "ret":
            count(0)
            self.ret()
        elif op in ("cmp", "ands", "subs"):
            count(2)
            register(0)
            register(1)
            if op == "cmp":
                self.cmp(*args)
            elif op == "ands":
                self.and_(*args)
                self.flags = None
            else:
                self.sub(*args)
                self.flags = None
        elif op.startswith("cset."):
            count(1)
            register(0)
            self.setcc(condition(op[5:]), args[0])
        else:
            support = "explicit_extension"
            if op == "movz":
                count(3)
                d = register(0)
                value, shift = literal(1), number(2, 48)
                need(
                    shift % 16 == 0
                    and 0 <= value < 2**64
                    and value & ~(0xFFFF << shift) == 0,
                    "halfword",
                    "plan",
                )
                self._word(
                    0xD2800000 | ((shift // 16) << 21) | ((value >> shift) << 5) | d
                )
                args[1] = str(value)
            elif op.startswith("ccmp."):
                count(3)
                if args[1] in REGS:
                    c = self._condition(condition(op[5:]))
                    self._word(0xFA400000 | (register(1) << 16) | (c << 12)
                               | (register(0) << 5) | number(2, 15))
                    self.flags = "subtract"
                    return dict(form=[op, *args], producer=support, constant=None)
                imm = literal(1)
                need(0 <= imm < 32, "imm5", "plan")
                c = self._condition(condition(op[5:]))
                self._word(
                    0xFA400800
                    | (imm << 16)
                    | (c << 12)
                    | (register(0) << 5)
                    | number(2, 15)
                )
                args[1] = str(imm)
                self.flags = "subtract"
            elif op == "cmp.i":
                count(2)
                imm = literal(1)
                need(0 <= imm < 4096, "imm12", "plan")
                self._word(0xF100001F | (imm << 10) | (register(0) << 5))
                self.flags = "subtract"
                args[1] = str(imm)
            elif op == "sub.i":
                count(3)
                imm = literal(2)
                need(0 <= imm < 4096, "imm12", "plan")
                self._word(0xD1000000 | (imm << 10) | (register(1) << 5) | register(0))
                args[2] = str(imm)
            elif op.startswith("csel."):
                count(3)
                c = self._condition(condition(op[5:]))
                self._word(
                    0x9A800000
                    | (register(2, True) << 16)
                    | (c << 12)
                    | (register(1, True) << 5)
                    | register(0)
                )
            elif op == "bic":
                count(3)
                self._word(
                    0x8A200000 | (register(2) << 16) | (register(1) << 5) | register(0)
                )
            elif op == "orr":
                count(4)
                self._word(
                    0xAA000000
                    | (register(2) << 16)
                    | (number(3, 63) << 10)
                    | (register(1) << 5)
                    | register(0)
                )
            elif op == "madd":
                count(4)
                self._word(
                    0x9B000000
                    | (register(2) << 16)
                    | (register(3) << 10)
                    | (register(1) << 5)
                    | register(0)
                )
            else:
                raise Reject("unknown_instruction", "plan")
        return dict(form=[op, *args], producer=support, constant=constant)


def emit(src, plan):
    need(
        type(plan) is str
        and 0 < len(plan) <= 16384
        and plan.endswith("\n")
        and re.fullmatch(r"[\x20-\x7e\n]+", plan),
        "ascii_lf",
        "plan",
    )
    lines = plan.splitlines()
    n = len(src.header)
    need(lines[:n] == src.header, "identity", "plan")
    need(n + 2 <= len(lines) <= n + 128 and lines[-1] == "ret", "terminal", "plan")
    code = Leaf()
    steps = []
    for i, line in enumerate(lines[n:], n + 1):
        try:
            if i == len(lines):
                form = ["ret"]
                anchor = None
            else:
                lhs, marker, anchor = line.partition(" => ")
                form = lhs.split(" ")
                need(
                    marker
                    and all(form)
                    and form[0] != "ret"
                    and (anchor == "-" or anchor in src.paths),
                    "anchor",
                    "plan",
                )
            before = code.offset()
            step = code.instruction(src, form)
            need(code.offset() == before + 4, "hidden_expansion", "plan")
            step.update(line=i, anchor=anchor)
            steps.append(step)
        except Reject as e:
            e.details["plan_line"] = i
            raise
    raw, relocs = code.finalize()
    need(not relocs and not code.fixups and len(raw) == 4 * len(steps), "relocation")
    return raw, steps


def wrap(text, name, target):
    need(target in TARGETS, "target", "object")
    symbols = [{"name": name, "global": True, "offset": 0, "size": len(text)}]
    if target in APPLE:
        return write_macho_object(text, symbols, [], platform=APPLE[target])
    return write_elf_object(text, symbols, [], text_alignment=16)


def bind(blob, name, target):
    """The shared ELF layout has no Android discriminator. Never invent one."""
    need(target in TARGETS, "target", "object")
    if target == LINUX:
        text, binding = _elf(blob, name)
        evidence = "closed_elf_layout_only"
    else:
        obj = bind_supplied_arm64_scalar_object(blob, name, target)
        text, binding = obj.text, obj.binding
        evidence = "closed_elf_layout_only" if target == ANDROID else "LC_BUILD_VERSION"
    start = binding["text_file_offset"]
    need(blob[start : start + len(text)] == text, "section")
    return text, dict(
        target=target,
        entry=name,
        object_sha256=sha(blob),
        object_bytes=len(blob),
        text_sha256=sha(text),
        text_bytes=len(text),
        text_offset=start,
        layout=binding["layout"],
        platform_evidence=evidence,
        relocations=0,
        runtime_mapping_checked=False,
    )

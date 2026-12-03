"""Independent finite byte-access oracle and exact original helper observers."""
import ast
from dataclasses import dataclass

from tools.hia_reference_word_access import ORIGINALS, helper_source

MASK = (1 << 64) - 1
VALUES = (0, 1, MASK, 0x0807060504030201)
WIDTHS = (0, 1, 2, 7, 8, 9, 15, 16, 63, 64, MASK)


class Shift(Exception):
    def __init__(self, count):
        super().__init__(count)
        self.count = count


def checked_shift(value, count, left):
    # Core int.shl.checked/int.shr.checked trap for a count outside [0, 64).
    if not 0 <= count < 64:
        raise Shift(count)
    return ((value << count) & MASK) if left else value >> count


class Bounds(Exception):
    def __init__(self, index):
        super().__init__(index)
        self.index = index


@dataclass(frozen=True)
class Case:
    name: str
    data: bytes
    at: int
    size: int
    value: int

    def identity(self):
        return (self.name, len(self.data), self.at, self.size, self.value)


def cases():
    for n in (*range(17), 23, 24, 31, 32, 63, 64):
        data = bytes((i * 37 + 11) & 255 for i in range(n))
        offsets = sorted({0, 1, max(0, n - 8), max(0, n - 7),
                          max(0, n - 1), n, n + 1, MASK - 7, MASK})
        for at in offsets:
            yield Case("get", data, at, 8, 0)
            for size in WIDTHS:
                yield Case("uint", data, at, size, 0)
                for value in VALUES:
                    yield Case("write", data, at, size, value)


def oracle(case):
    data = bytearray(case.data)
    value = 0
    count = 8 if case.name == "get" else case.size
    # Reads check the byte before shifting; a write computes its shifted value
    # before the store checks its destination. The original Core shifts are
    # checked, so any ninth byte reaches a count of 64 and traps.
    for i in range(min(count, len(data) + 1, 9)):
        at = (case.at + i) & MASK
        shift = i * 8
        if case.name == "write" and shift >= 64:
            return ("shift", shift, bytes(data))
        if at >= len(data):
            return ("trap", at, bytes(data))
        if case.name == "write":
            data[at] = (case.value >> shift) & 255
        else:
            if shift >= 64:
                return ("shift", shift, bytes(data))
            value = (value | (data[at] << shift)) & MASK
    if count > min(len(data) + 1, 9):
        raise AssertionError("the bounded oracle should already have trapped")
    return ("return", 0 if case.name == "write" else value, bytes(data))


class UnsignedExpressions(ast.NodeTransformer):
    NAMES = {
        ast.Add: "_add", ast.Sub: "_sub", ast.Mult: "_mul",
        ast.LShift: "_shl", ast.RShift: "_shr", ast.BitOr: "_or",
        ast.BitAnd: "_and",
    }

    def visit_BinOp(self, node):
        node = self.generic_visit(node)
        name = self.NAMES.get(type(node.op))
        if name is None:
            raise ValueError("unexpected original helper arithmetic")
        return ast.copy_location(ast.Call(func=ast.Name(id=name, ctx=ast.Load()),
                                          args=[node.left, node.right], keywords=[]), node)


class Observer:
    """Execute the exact authored helper AST with u64 arithmetic and bounded bytes."""
    def __init__(self, name, *, current=False, unsafe_extent=False, big_endian=False):
        self.name = name
        self.word_calls = 0
        self.big_endian = big_endian
        source = helper_source(name) if current else ORIGINALS[name]
        tree = ast.parse(source)
        if unsafe_extent:
            if not current or name != "write":
                raise ValueError("extent mutant is only the current write guard")
            tree.body[0].body[0].test = ast.parse("size == 8", mode="eval").body
        tree = ast.fix_missing_locations(UnsignedExpressions().visit(tree))
        namespace = {
            "readbuf": object, "mutbuf": object, "u64": int,
            "length": len, "byte": self.byte, "store": self.store,
            "_add": lambda a, b: (a + b) & MASK,
            "_sub": lambda a, b: (a - b) & MASK,
            "_mul": lambda a, b: (a * b) & MASK,
            "_shl": lambda a, b: checked_shift(a, b, True),
            "_shr": lambda a, b: checked_shift(a, b, False),
            "_or": lambda a, b: (a | b) & MASK,
            "_and": lambda a, b: a & b,
        }
        exec(compile(tree, "<reference-word-helper-observer>", "exec"), namespace)
        namespace["wide_read"] = self.wide_read
        namespace["wide_write"] = self.wide_write
        self.fn = namespace[name]

    @staticmethod
    def byte(data, at):
        if not 0 <= at < len(data):
            raise Bounds(at)
        return data[at]

    @staticmethod
    def store(data, at, value):
        if not 0 <= at < len(data):
            raise Bounds(at)
        data[at] = value & 255

    def wide_read(self, data, at):
        self.word_calls += 1
        if not 0 <= at <= len(data) - 8:
            raise Bounds(at)
        return int.from_bytes(data[at:at + 8], "big" if self.big_endian else "little")

    def wide_write(self, data, at, value):
        self.word_calls += 1
        if not 0 <= at <= len(data) - 8:
            raise Bounds(at)
        data[at:at + 8] = value.to_bytes(8, "little")
        return 0

    def observe(self, case):
        if case.name != self.name:
            raise ValueError("observer helper differs")
        data = bytearray(case.data)
        self.word_calls = 0
        try:
            if case.name == "get":
                result = self.fn(data, case.at)
            elif case.name == "uint":
                result = self.fn(data, case.at, case.size)
            else:
                result = self.fn(data, case.at, case.value, case.size)
            return ("return", result, bytes(data))
        except Bounds as error:
            return ("trap", error.index, bytes(data))
        except Shift as error:
            return ("shift", error.count, bytes(data))

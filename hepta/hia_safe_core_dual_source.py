"""Independent finite Core model for a NEW dual-borrow Q32 proof profile.

This module admits only a separate explicit primitive-v9 contract. It does not
register an Agent owner or replace the existing single-borrow profile.
"""
from .hia_safe_core import (
    LOANS, OPERATIONS_V3, WIDTHS_V2, WORD_MEMORY, SafeCoreRejected, _Theory, require,
)
from .hia_safe_core_dual_arithmetic import checked_mul_u64, checked_shr_u64
from .hia_safe_core_dual_memory import BorrowedRange, DualBorrowedMemory


ARTIFACT_PROFILE = "hia.safe-core.unsigned-acyclic-dual-borrow-q32.supplied-elf.x86_64.v1"
LIMITS = {
    "functions": 1, "blocks": 24, "operations": 256, "abi_argument_words": 4,
    "borrowed_ranges": 2, "foreign_extent": 88, "machine_text_bytes": 65536,
    "stack_bytes": 16384, "machine_steps_across_paths": 65536,
    "machine_paths": 4096, "core_paths": 1024,
}
OPERATIONS = OPERATIONS_V3 | {"int.mul.checked", "int.shr.checked"}


def dual_profile(checked, *, foreign_buffer_exports):
    """Gate verified primitive Core before building any dual-range formulas."""
    require(checked.structured_bytes is None, "dual Q32 requires explicit primitive Core")
    document = checked.as_dict()
    require(document["schema"] == "hepta.hia.program.v9"
            and len(document["functions"]) == 1, "dual Q32 admits one primitive-v9 function")
    fn = document["functions"][0]
    require([p["type"] for p in fn["params"]] == ["readbuf", "mutbuf"]
            and fn["returns"] == ["u32"], "dual Q32 requires exact readbuf, mutbuf -> u32")
    require(document.get("exports", [fn["name"]]) == [fn["name"]],
            "dual Q32 export must exactly name its single function")
    require(set(fn["effects"]) <= {"read", "write", "trap"}, "unreviewed dual Q32 effects")
    require(type(foreign_buffer_exports) is tuple and len(foreign_buffer_exports) == 1
            and type(foreign_buffer_exports[0]) is tuple
            and len(foreign_buffer_exports[0]) == 2
            and foreign_buffer_exports[0][0] == fn["name"]
            and type(foreign_buffer_exports[0][1]) is int
            and foreign_buffer_exports[0][1] == LIMITS["foreign_extent"],
            "dual Q32 requires the explicit exact 88-byte foreign extent")
    blocks = {block["id"]: block for block in fn["blocks"]}
    require(len(blocks) <= LIMITS["blocks"]
            and sum(len(block["ops"]) for block in blocks.values()) <= LIMITS["operations"],
            "dual Q32 block/operation budget exceeded")
    types = [p["type"] for p in fn["params"]] + fn["returns"]
    for block in blocks.values():
        types.extend(p["type"] for p in block["params"])
        for operation in block["ops"]:
            require(operation["op"] in OPERATIONS, "operation outside dual Q32")
            if operation["op"] in {"int.mul.checked", "int.shr.checked"}:
                require(len(operation["out"]) == 1
                        and operation["out"][0]["type"] in {"u64", "usize"},
                        "new checked multiply/shift semantics require unsigned 64-bit operands")
            types.extend(p["type"] for p in operation["out"])
    require(all(typ in WIDTHS_V2 or typ in LOANS for typ in types),
            "type outside unsigned dual Q32")
    visiting, done = set(), set()

    def visit(name):
        require(name not in visiting, "dual Q32 excludes loops and recursion")
        if name in done:
            return
        visiting.add(name)
        term = blocks[name]["term"]
        require(term["op"] in {"ret", "trap", "jump", "branch"}, "unreviewed dual Q32 terminator")
        edges = ([term] if term["op"] == "jump" else
                 [term["then"], term["else"]] if term["op"] == "branch" else [])
        for edge in edges:
            visit(edge["target"])
        visiting.remove(name)
        done.add(name)

    for name in blocks:
        visit(name)
    return fn, blocks


class DualTheory(_Theory):
    """Both input loans share one arbitrary caller array, including rejects."""

    def __init__(self, z, timeout_ms):
        super().__init__(z, timeout_ms, widths=WIDTHS_V2)

    def arguments(self, fn, *, extent):
        require(not self.words and not self.inputs, "dual arguments may only be bound once")
        require([p["type"] for p in fn["params"]] == ["readbuf", "mutbuf"]
                and type(extent) is int and extent == LIMITS["foreign_extent"],
                "explicit dual argument order and extent required")
        ranges = []
        for param in fn["params"]:
            first = self.z.BitVec("abi_word_" + str(len(self.words)), 64, ctx=self.ctx)
            self.words.append(first)
            length = self.z.BitVec("abi_word_" + str(len(self.words)), 64, ctx=self.ctx)
            self.words.append(length)
            self.inputs[param["name"]] = (first, length, param["type"])
            ranges.append(BorrowedRange(first, length, param["type"] == "mutbuf"))
        self.dual_memory = DualBorrowedMemory(self.z, self.ctx, tuple(ranges), extent=extent)

    def reference(self, fn, blocks):
        z = self.z
        outcomes, path = [], z.BoolVal(True, ctx=self.ctx)

        def outcome(kind, path, memory, value=None):
            outcomes.append(dict(kind=kind, path=z.simplify(path), memory=memory,
                                 value=self.bv(0) if value is None else value))

        for row in self.dual_memory.partition.rejections:
            outcome("return", row.condition, self.memory, self.bv(row.status << 32))
        path = self.dual_memory.partition.accepted
        pending = [(fn["entry"], dict(self.inputs), self.memory, path)]
        paths = 0
        while pending:
            ident, env, memory, path = pending.pop()
            self.check_time()
            paths += 1
            require(paths <= LIMITS["core_paths"], "dual Core path budget exceeded")
            block = blocks[ident]
            types = {p["name"]: p["type"] for p in block["params"]}
            for operation in block["ops"]:
                self.check_time()
                name, attrs = operation["op"], operation["attrs"]
                args = [env[p] for p in operation["args"]]
                out = operation["out"]
                typ = out[0]["type"] if out else None
                value, trap = None, None
                if name == "const":
                    value = self.bv(int(attrs["value"]))
                elif name.startswith("int.add.") or name.startswith("int.sub."):
                    a, b = args
                    value = self.normalized(a + b if name.startswith("int.add.") else a - b, typ)
                    if name.endswith("checked"):
                        trap = z.ULT(value, a) if name.startswith("int.add.") else z.ULT(a, b)
                elif name == "int.mul.wrap":
                    value = self.normalized(args[0] * args[1], typ)
                elif name in {"int.mul.checked", "int.shr.checked"}:
                    require(typ in {"u64", "usize"}, "unsigned 64-bit checked result required")
                    operation_model = checked_mul_u64 if name == "int.mul.checked" else checked_shr_u64
                    result = operation_model(z, self.ctx, args[0], args[1])
                    value, trap = result.value, result.abort
                elif name in ("bit.and", "bool.and", "bit.or", "bool.or", "bit.xor"):
                    a, b = args
                    value = a & b if name.endswith("and") else a | b if name.endswith("or") and name != "bit.xor" else a ^ b
                elif name in ("bit.not", "bool.not"):
                    value = self.normalized(~args[0], typ)
                elif name == "int.cast":
                    value = self.normalized(args[0], typ)
                    if attrs["mode"] == "checked":
                        # Normalized unsigned inputs must fit the target before
                        # narrowing. Equal-width and widening casts never fail.
                        trap = z.UGT(args[0], self.bv((1 << self.widths[typ]) - 1))
                elif name.startswith("compare."):
                    a, b = args
                    relation = {"eq": lambda: a == b, "ne": lambda: a != b, "lt": lambda: z.ULT(a, b),
                                "le": lambda: z.ULE(a, b), "gt": lambda: z.UGT(a, b), "ge": lambda: z.UGE(a, b)}[name.split(".")[1]]()
                    value = z.If(relation, self.bv(1), self.bv(0))
                elif name == "select":
                    value = z.If(args[0] != 0, args[1], args[2])
                elif name == "buffer.len":
                    value = args[0][1]
                elif name in WORD_MEMORY:
                    pointer, length, permission = args[0]
                    index = args[1]
                    write, order = WORD_MEMORY[name]
                    # Never validate an access by computing index + 8 in a
                    # wrapping word.  The entire range is admitted before any
                    # byte is read or written, including an unaligned access.
                    trap = z.Or(z.UGT(index, length), z.ULT(length - index, self.bv(8)))
                    outcome("abort", z.And(path, trap), memory)
                    path = z.simplify(z.And(path, z.Not(trap)))
                    trap = None
                    if write:
                        require(permission == "mutbuf", "reference cannot write a read-only loan")
                        for byte in range(8):
                            shift = byte if order == "little" else 7 - byte
                            memory = z.Store(memory, pointer + index + self.bv(byte),
                                             z.Extract(8 * shift + 7, 8 * shift, args[2]))
                    else:
                        values = [z.Select(memory, pointer + index + self.bv(byte)) for byte in range(8)]
                        value = z.Concat(*(reversed(values) if order == "little" else values))
                elif name in ("buffer.load", "buffer.store"):
                    pointer, length, permission = args[0]
                    index = args[1]
                    trap = z.UGE(index, length)
                    outcome("abort", z.And(path, trap), memory)
                    path = z.simplify(z.And(path, z.Not(trap)))
                    trap = None
                    if name == "buffer.load":
                        value = z.ZeroExt(56, z.Select(memory, pointer + index))
                    else:
                        require(permission == "mutbuf", "reference cannot write a read-only loan")
                        memory = z.Store(memory, pointer + index, z.Extract(7, 0, args[2]))
                else:
                    raise SafeCoreRejected("missing independent Core semantics")
                if trap is not None:
                    outcome("abort", z.And(path, trap), memory)
                    path = z.simplify(z.And(path, z.Not(trap)))
                if out:
                    require(len(out) == 1 and value is not None, "unsupported Core result shape")
                    env[out[0]["name"]], types[out[0]["name"]] = z.simplify(value), typ
            term = block["term"]
            if term["op"] == "ret":
                outcome("return", path, memory, env[term["values"][0]])
            elif term["op"] == "trap":
                outcome("abort", path, memory)
            else:
                edges = [(term, path)] if term["op"] == "jump" else [
                    (term["then"], z.And(path, env[term["cond"]] != 0)),
                    (term["else"], z.And(path, env[term["cond"]] == 0))]
                for edge, guard in edges:
                    values = [env[name] for name in edge["args"]]
                    incoming = {p["name"]: value for p, value in zip(blocks[edge["target"]]["params"], values)}
                    pending.append((edge["target"], incoming, memory, z.simplify(guard)))
        return outcomes


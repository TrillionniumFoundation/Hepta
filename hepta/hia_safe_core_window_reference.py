"""Explicit internal Core reference for the fixed three-region ABI.

The existing public Safe Core admission and receipt consumers never select
this component. It interprets only the original bounded acyclic operation
inventory after the existing Core verifier; calls and loops remain refused.
Machine interval predicates are not used for Core ABI or access semantics.
"""
from __future__ import annotations

from dataclasses import dataclass

from .hia_program import verify_program
from .hia_safe_core_window_regions import WindowRegions


CORE_LOAN_TYPES = ("readbuf", "mutbuf", "mutbuf")
WORD_OPERATIONS = {
    "buffer.load.u64.le": (False, "little"),
    "buffer.load.u64.be": (False, "big"),
    "buffer.store.u64.le": (True, "little"),
    "buffer.store.u64.be": (True, "big"),
}
MEMORY_OPERATIONS = frozenset({"buffer.len", "buffer.load", "buffer.store",
                               *WORD_OPERATIONS})


class WindowCoreReferenceRejected(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise WindowCoreReferenceRejected("E_HIA_WINDOW_CORE_REFERENCE: " + message)


@dataclass(frozen=True)
class WindowCoreReference:
    """Canonical Core and immutable loan origins bound to one fresh Theory.

    Loan values stay ordinary immutable triples so the existing Core CFG
    transfer can carry them unchanged. Their object identities, not a
    caller-provided permission string, determine the retained origin.
    """

    theory: object
    regions: WindowRegions
    checked: object
    names: tuple
    loans: tuple
    initial_memory: object
    scalar_widths: tuple

    memory_operations = MEMORY_OPERATIONS

    @classmethod
    def bind(cls, theory, document, regions):
        # This import is reached only after the original Theory module has
        # loaded and the explicit internal entry point is selected.
        from .hia_safe_core import LIMITS, LOANS, OPERATIONS_V3, WIDTHS, WIDTHS_V2

        require(cls is WindowCoreReference and type(regions) is WindowRegions,
                "the exact internal reference and region descriptor are required")
        require(theory._window_core_reference is None and theory.loan is None and
                type(theory.inputs) is dict and not theory.inputs and
                type(theory.words) is list and not theory.words,
                "window arguments require a fresh, unbound Theory")
        require(theory.z is regions.z and theory.ctx == regions.ctx,
                "Core and region theory identities differ")
        require(theory.widths == WIDTHS or theory.widths == WIDTHS_V2,
                "only the original unsigned scalar widths are supported")

        # A supplied VerifiedProgram is rechecked by this original entry point.
        # Its class, a source hash or a producer claim is not an admission token.
        checked = verify_program(document)
        require(checked.structured_bytes is None,
                "an explicit primitive Core is required")
        program = checked.as_dict()
        require(program["schema"] == "hepta.hia.program.v9" and
                len(program["functions"]) == 1,
                "this internal component requires one primitive v9 function")
        fn = program["functions"][0]
        require(tuple(p["type"] for p in fn["params"]) == CORE_LOAN_TYPES and
                fn["returns"] == ["u32"],
                "expected plan readbuf, window mutbuf, receipt mutbuf and u32")
        require(set(fn["effects"]) <= {"read", "write", "trap"},
                "unreviewed resource effects")
        require("exports" not in program or program["exports"] == [fn["name"]],
                "the exact single function must be the only declared export")
        blocks = {block["id"]: block for block in fn["blocks"]}
        require(len(blocks) <= LIMITS["blocks"] and
                sum(len(b["ops"]) for b in blocks.values()) <= LIMITS["operations"],
                "original Core block/operation budget exceeded")
        require(blocks[fn["entry"]]["params"] == fn["params"],
                "entry parameters must equal the exact ABI signature")
        types = [p["type"] for p in fn["params"]] + fn["returns"]
        for block in blocks.values():
            types.extend(p["type"] for p in block["params"])
            for operation in block["ops"]:
                require(operation["op"] in OPERATIONS_V3,
                        "operation lies outside the original independent Core inventory")
                types.extend(p["type"] for p in operation["out"])
        require(all(typ in theory.widths or typ in LOANS for typ in types),
                "type lies outside the original unsigned/borrowed inventory")

        visiting, done = set(), set()

        def visit(name):
            require(name not in visiting, "loops remain outside this internal reference")
            if name in done:
                return
            visiting.add(name)
            term = blocks[name]["term"]
            require(term["op"] in {"ret", "trap", "jump", "branch"},
                    "unreviewed Core terminator")
            edges = ([term] if term["op"] == "jump" else
                     [term["then"], term["else"]] if term["op"] == "branch" else [])
            for edge in edges:
                visit(edge["target"])
            visiting.remove(name)
            done.add(name)

        for name in blocks:
            visit(name)

        names = tuple(p["name"] for p in fn["params"])
        loans = tuple((regions.words[2 * index], regions.words[2 * index + 1], typ)
                      for index, typ in enumerate(CORE_LOAN_TYPES))
        result = cls(theory, regions, checked, names, loans, theory.memory,
                     tuple(sorted(theory.widths.items())))
        result._memory(theory.memory)
        return result

    @property
    def words(self):
        return self.regions.words

    def inputs(self):
        return dict(zip(self.names, self.loans))

    def body(self):
        """Return fresh views of the same originally reverified canonical bytes."""
        fn = self.checked.as_dict()["functions"][0]
        return fn, {block["id"]: block for block in fn["blocks"]}

    def bind_reference(self, theory, fn, blocks, extent):
        require(type(self) is WindowCoreReference and theory is self.theory and
                theory._window_core_reference is self,
                "reference is not the explicitly retained Theory binding")
        require(theory.z is self.regions.z and theory.ctx == self.regions.ctx and
                theory.words is self.words and theory.loan is None,
                "Core ABI words, context or legacy loan changed after binding")
        require(type(theory.inputs) is dict and set(theory.inputs) == set(self.names) and
                all(theory.inputs[name] is loan
                    for name, loan in zip(self.names, self.loans)),
                "Core input loan origins changed after binding")
        require(type(extent) is int and extent == self.regions.extent,
                "reference extent must exactly match the retained wrapper extent")
        require(type(theory.widths) is dict and theory.widths == dict(self.scalar_widths),
                "scalar widths changed after the explicit binding")
        self._memory(theory.memory)
        require(theory.z.eq(theory.memory, self.initial_memory),
                "initial caller byte Array changed after binding")
        expected_fn, expected_blocks = self.body()
        require(fn == expected_fn and blocks == expected_blocks,
                "reference function/blocks differ from the reverified canonical Core")
        # Consume a fresh private view of retained canonical bytes, not the
        # caller-owned views that were just compared.
        return expected_fn, expected_blocks

    def _word(self, value, label):
        z, ctx = self.theory.z, self.theory.ctx
        require(z.is_bv(value) and value.size() == 64 and value.ctx == ctx,
                label + " must be BV64 in the original Theory context")

    def _memory(self, memory):
        z, ctx = self.theory.z, self.theory.ctx
        require(z.is_array(memory) and memory.ctx == ctx and
                z.is_bv_sort(memory.domain()) and memory.domain().size() == 64 and
                z.is_bv_sort(memory.range()) and memory.range().size() == 8,
                "the existing BV64-to-BV8 caller byte Array is required")

    def _loan(self, value):
        for index, loan in enumerate(self.loans):
            if value is loan:
                pointer, length, permission = loan
                return index, pointer, length, permission
        raise WindowCoreReferenceRejected(
            "E_HIA_WINDOW_CORE_REFERENCE: loan is not a retained formal origin")

    def _abi_failures(self):
        """Independent wide arithmetic, in the original native wrapper order."""
        z, ctx = self.theory.z, self.theory.ctx
        wide = tuple(z.ZeroExt(1, word) for word in self.words)
        limit = z.BitVecVal(self.regions.extent, 65, ctx=ctx)
        maximum = z.BitVecVal((1 << 64) - 1, 65, ctx=ctx)
        failures = []
        for index in (0, 2, 4):
            pointer, length = wide[index:index + 2]
            failures.extend((
                (1, z.UGT(length, limit)),
                (2, z.And(length != 0, pointer == 0)),
                (3, z.UGT(pointer + length, maximum)),
            ))
        for left, right in ((0, 2), (0, 4), (2, 4)):
            lp, ll, rp, rl = wide[left], wide[left + 1], wide[right], wide[right + 1]
            failures.append((4, z.And(
                ll != 0, rl != 0, z.ULT(lp, rp + rl), z.ULT(rp, lp + ll))))
        return tuple(failures)

    def wrapper_prefix(self, memory):
        """Refusal outcomes and the surviving body path, with no caller writes."""
        self._memory(memory)
        z = self.theory.z
        require(z.eq(memory, self.initial_memory),
                "ABI refusal must begin with the original caller Array")
        path, outcomes = z.BoolVal(True, ctx=self.theory.ctx), []
        for code, bad in self._abi_failures():
            outcomes.append({
                "kind": "return",
                "path": z.simplify(z.And(path, bad)),
                "memory": memory,
                "value": self.theory.bv(code << 32),
            })
            path = z.simplify(z.And(path, z.Not(bad)))
        return outcomes, path

    def access(self, memory, loan, index, size, *, write=False, order="little", value=None):
        """Core index bounds and byte effects; consume only under the body path.

        The wrapper-prefix path is a required caller premise. ABI failure is
        a packed return, whereas an out-of-bounds admitted Core access aborts.
        Syntactic post-state terms on a trapped path are not committed effects.
        """
        self._memory(memory)
        _origin, pointer, length, permission = self._loan(loan)
        self._word(index, "Core byte index")
        require(type(size) is int and size in (1, 8),
                "only the original byte and u64 memory operations are supported")
        require(type(write) is bool and type(order) is str and order in ("little", "big") and
                (size == 8 or order == "little"),
                "exact permission and supported byte order are required")
        if write:
            require(permission == "mutbuf", "Core cannot write the retained readonly plan")
            self._word(value, "Core stored scalar")
        else:
            require(value is None, "a read cannot carry a stored value")
        z, ctx = self.theory.z, self.theory.ctx
        wide_end = z.ZeroExt(1, index) + z.BitVecVal(size, 65, ctx=ctx)
        trap = z.UGT(wide_end, z.ZeroExt(1, length))
        if write:
            result = memory
            for byte in range(size):
                significance = byte if order == "little" else size - 1 - byte
                result = z.Store(result, pointer + index + self.theory.bv(byte),
                                 z.Extract(8 * significance + 7, 8 * significance, value))
            return None, result, trap
        values = [z.Select(memory, pointer + index + self.theory.bv(byte))
                  for byte in range(size)]
        loaded = (z.ZeroExt(56, values[0]) if size == 1 else
                  z.Concat(*(reversed(values) if order == "little" else values)))
        return loaded, memory, trap

    def operation(self, name, args, memory):
        require(type(name) is str and name in MEMORY_OPERATIONS and type(args) in (list, tuple),
                "only the original closed Core memory inventory is supported")
        self._memory(memory)
        if name == "buffer.len":
            require(len(args) == 1, "buffer.len requires one retained loan")
            _origin, _pointer, length, _permission = self._loan(args[0])
            return length, memory, None
        if name in WORD_OPERATIONS:
            write, order = WORD_OPERATIONS[name]
            size = 8
        else:
            write, order, size = name == "buffer.store", "little", 1
        require(len(args) == (3 if write else 2), "Core memory arity mismatch")
        return self.access(memory, args[0], args[1], size, write=write, order=order,
                           value=args[2] if write else None)

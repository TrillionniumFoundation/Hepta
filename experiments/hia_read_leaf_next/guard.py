"""Research-only read-leaf lowering with an invariant loan and local branch fusion."""
from dataclasses import replace
from hashlib import sha256
from pathlib import Path

from hepta import hia_read_leaf_machine as leaf
from hepta.hia_read_leaf_machine import _require, native

PROFILE = "hepta.hia.program.direct-linux-x86_64-guarded-read-leaf.v1"
_INVERSE = {"e": "ne", "ne": "e", "b": "ae", "ae": "b", "a": "be", "be": "a"}


def _predicates(ops, term):
    if term["op"] != "branch" or not ops:
        return ()
    final = ops[-1]
    carried = set(term["then"]["args"]+term["else"]["args"])
    if final["out"][0]["name"] != term["cond"] or term["cond"] in carried:
        return ()
    if final["op"] in leaf._COMPARE:
        return (final,)
    if final["op"] != "bool.and" or len(ops) < 3:
        return ()
    a, b = ops[-3:-1]
    if a["op"] not in leaf._COMPARE or b["op"] not in leaf._COMPARE:
        return ()
    left, right = a["out"][0]["name"], b["out"][0]["name"]
    if final["args"] != [left, right] or left in b["args"] or {left, right} & carried:
        return ()
    return a, b


class Guarded(leaf._ReadLeaf):
    def _place(self, name, word):
        # Readbuf has exactly one possible origin in this admitted inventory.
        if self.types[name] == "readbuf":
            return "reg", ("r10", "r11")[word]
        return super()._place(name, word)

    def compare_imm(self, register, value):
        # Neither logical scratch register may be used for an immediate.
        _require(0 <= value < 1 << 31, "unreviewed immediate")
        self.c.alu_imm("cmp", register, value)

    def operation(self, ins):
        op, args = ins["op"], ins["args"]
        if op not in {"buffer.len", "buffer.load", "buffer.load.u64.le"}:
            return super().operation(ins)
        _require(self.types[args[0]] == "readbuf", "wrong load source")
        name = ins["out"][0]["name"]
        dst = self.value_registers.get(name, "rax")
        c = self.c
        if op == "buffer.len":
            c.mov_rr(dst, "r11")
        else:
            idx = self._source(args[1], "rcx")
            if op == "buffer.load":
                c.cmp(idx, "r11")
                self.fail_if("ae")
            else:
                # Form n-8 only in scratch, testing borrow before using it.
                c.mov_rr("rdx", "r11")
                c.alu_imm("sub", "rdx", 8)
                self.fail_if("b")
                c.cmp(idx, "rdx")
                self.fail_if("a")
            c.mov_rr(dst, "r10")
            c.add(dst, idx)
            if op == "buffer.load":
                c.load_u8(dst, dst)
            else:
                c.load(dst, dst)
        if name not in self.value_registers:
            self.store(name, dst)

    def _jump_false(self, comparison, label):
        first, second = comparison["args"]
        lhs = self._source(first, "rax")
        imm = self.constants.get(second)
        if imm == 0:
            self.c.test(lhs, lhs)
        elif imm is not None and 0 <= imm < 1 << 31:
            self.c.alu_imm("cmp", lhs, imm)
        else:
            self.c.cmp(lhs, self._source(second, "rcx"))
        self.c.jcc(_INVERSE[leaf._COMPARE[comparison["op"]]], label)

    def prologue(self):
        pass

    def body(self, block, ops):
        for op in ops:
            self.operation(op)

    def render(self):
        c = self.c
        start = len(c.data)
        native._prologue(c, self.frame)
        for reg, slot in self.saved_registers.items():
            c.store("rbp", slot, reg)
        c.store("rbp", -8, "rsi")
        c.load("r10", "rdi", 0)
        c.load("r11", "rdi", 8)
        self.prologue()
        c.jmp(self.block_label(self.fn["entry"]))
        for block in self.parent.ordered_blocks(self.fn):
            c.label(self.block_label(block["id"]))
            ops, term = block["ops"], block["term"]
            preds = _predicates(ops, term)
            suffix = (0, 1, 3)[len(preds)]
            self.body(block, ops[:len(ops)-suffix])
            if term["op"] == "jump":
                self.edge(term["target"], term["args"])
            elif term["op"] == "branch":
                other = self.label("else")
                if preds:
                    for comparison in preds:
                        self._jump_false(comparison, other)
                else:
                    reg = self._source(term["cond"], "rax")
                    c.test(reg, reg)
                    c.jcc("e", other)
                self.edge(term["then"]["target"], term["then"]["args"])
                c.label(other)
                self.edge(term["else"]["target"], term["else"]["args"])
            elif term["op"] == "ret":
                result, = term["values"]
                reg = self._source(result, "rax")
                c.load("rdx", "rbp", -8)
                c.store("rdx", 0, reg)
                for saved, slot in self.saved_registers.items():
                    c.load(saved, "rbp", slot)
                c.leave()
                c.ret()
            else:
                _require(term["op"] == "trap", "unknown terminator")
                c.jmp(self.trap)
            _require(len(c.data) <= native.MAX_TEXT_BYTES, "text budget")
        c.label(self.trap)
        c.call("abort")
        c.ud2()
        self.parent.symbols.append({"name": self.parent.function_symbol(self.fn["name"]),
                                    "offset": start, "size": len(c.data)-start, "global": False})
        self.parent.frames.append((self.fn["name"], self.frame))


def _emit(program, *, plan, foreign_buffer_exports, function):
    from hepta import hia_machine_x64 as x64, hia_machine_elf as elf, hia_native_byte_abi as abi
    from hepta import hia_core_lowering_selection as lowering, hia_core_emitter_selection as emitter
    from hepta import hia_byte_wrapper_selection as wrapper, hia_machine_object_selection as obj
    _require(type(plan) is dict, "expected an explicit register plan")
    snap, _ = leaf._decode(plan)
    with (x64.native_encoding_scope(), lowering.native_core_lowering_scope(vars(native)),
          emitter.native_core_emitter_scope(vars(native)), wrapper.native_byte_wrapper_scope(vars(abi)),
          obj.native_machine_object_scope(vars(elf))):
        before = leaf._identity()
        source = Path(__file__).read_bytes()
        baseline = leaf.emit_read_leaf_machine(program, plan=snap, foreign_buffer_exports=foreign_buffer_exports)
        checked = leaf.verify_program(program)
        _require(checked.sha256 == baseline.core_sha256 and before == baseline.implementation_sha256, "stale baseline")
        doc = checked.as_dict()
        fn, = doc["functions"]
        base = leaf.plans.validate_plan(checked, snap["base"])
        leaf._check_leaf(fn, base, snap["transient_registers"])
        for block in fn["blocks"]:
            _require(sum(p["type"] == "readbuf" for p in block["params"]) <= 1, "multiple loans in one block")
        backend = native._Emitter(doc, checked.scalar_entrypoints, base["block_order"], baseline.foreign_buffer_exports, base)
        backend.homes = leaf._realize(fn, base, snap["transient_registers"], snap["in_place"])
        backend.c.align(backend.function_alignment)
        function(backend, fn, 0).render()
        backend.c.align(backend.function_alignment)
        backend.wrapper(fn)
        _require(tuple(backend.frames) == baseline.function_frames and backend.exports == [fn["name"]],
                 "changed frame or ABI")
        text, relocations = backend.c.finalize()
        _require(len(text) <= native.MAX_TEXT_BYTES and all(r["symbol"] in {"abort", "__hia_native_fn_0"}
                 for r in relocations), "invalid text or relocation")
        image = native.write_elf_object(text, backend.symbols, relocations,
                                        text_alignment=max(16, backend.function_alignment))
        _require(len(image) <= native.MAX_ARTIFACT_BYTES, "artifact too large")
        native._inspect_object(image, tuple(backend.exports))
        _require(before == leaf._identity() and source == Path(__file__).read_bytes(), "changed emitter")
        return replace(baseline, profile=PROFILE, object_bytes=image, text_bytes=text, sha256=sha256(image).hexdigest(),
                       implementation_sha256=sha256(before.encode()+b"\0"+source).hexdigest())

def emit(program, *, plan, foreign_buffer_exports):
    return _emit(program, plan=plan, foreign_buffer_exports=foreign_buffer_exports, function=Guarded)

"""Single guarded foreign entry for this verified read-only u32 leaf.

This experiment uses guard.Guarded's block renderer and validation sequence.
Keep the complete frame, probes, save set and failure codes in both builds.
"""
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from guard import native,leaf,_predicates,_require

PROFILE="hepta.hia.program.direct-linux-x86_64-single-entry.v1"


class FusedEntry:
    def render(self):
        c = self.c
        start = len(c.data)
        # The incoming registers follow the same SysV ABI as the old wrapper.
        _require(self.fn["name"]=="context_tokens","different entry")
        err=[self.label("status") for _ in range(4)]
        c.alu_imm("cmp","rsi",1<<20)
        c.jcc("a",err[1])
        c.test("rsi","rsi")
        c.jcc("e",err[0])
        c.test("rdi","rdi")
        c.jcc("e",err[2])
        c.mov_rr("rax","rdi")
        c.add("rax","rsi")
        c.jcc("b",err[3])
        native._prologue(c, self.frame)
        for reg, slot in self.saved_registers.items():
            c.store("rbp", slot, reg)
        c.mov_rr("r10","rdi")
        c.mov_rr("r11","rsi")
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
                _require(self.types[result]=="u32","unexpected result")
                if reg!="rax":
                    c.mov_rr("rax",reg)
                c.emit(b"\x89\xc0")    # mov eax,eax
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
        for i,label in enumerate(err):
            c.label(label)
            c.mov_imm("rax",i<<32)
            c.ret()
        _require(self.replaced==self.indexed==self.last==1,"absent specialized block")
        self.parent.symbols.append({"name": self.fn["name"],"offset": start,
                                    "size": len(c.data)-start,"global":True})
        self.parent.exports.append(self.fn["name"])
        self.parent.frames.append((self.fn["name"], self.frame))


def _emit(program, *, plan, foreign_buffer_exports, function):
    from hepta import hia_machine_x64 as x64, hia_machine_elf as elf, hia_native_byte_abi as abi
    from hepta import hia_core_lowering_selection as lowering, hia_core_emitter_selection as emitter
    from hepta import hia_byte_wrapper_selection as wrapper, hia_machine_object_selection as obj
    _require(type(plan) is dict, "expected an explicit register plan")
    _require(foreign_buffer_exports==(("context_tokens",1<<20),),"changed numeric contract")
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
        _require(tuple(backend.frames) == baseline.function_frames and backend.exports == [fn["name"]],
                 "changed frame or ABI")
        text, relocations = backend.c.finalize()
        _require(len(text) <= native.MAX_TEXT_BYTES and all(r["symbol"] in {"abort"}
                 for r in relocations), "invalid text or relocation")
        image = native.write_elf_object(text, backend.symbols, relocations,
                                        text_alignment=max(16, backend.function_alignment))
        _require(len(image) <= native.MAX_ARTIFACT_BYTES, "artifact too large")
        native._inspect_object(image, tuple(backend.exports))
        _require(before == leaf._identity() and source == Path(__file__).read_bytes(), "changed emitter")
        return replace(baseline, profile=PROFILE, object_bytes=image, text_bytes=text, sha256=sha256(image).hexdigest(),
                       implementation_sha256=sha256(before.encode()+b"\0"+source).hexdigest())

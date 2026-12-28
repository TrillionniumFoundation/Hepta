"""SSE2 masks for a checked, two-word HIA region."""
from dataclasses import replace
from hashlib import sha256
from pathlib import Path

import packed
from packed import source, guard, _require, move, op, REG, ONES, HEAD, AFTER_SHIFT, assemble_program

PROFILE = "hepta.hia.program.direct-linux-x86_64-packed-pair.v1"


def fragment():
    p = assemble_program(source.wide())
    block, = (b for b in p.as_dict()["functions"][0]["blocks"] if b["id"] == "bulk")
    end = next(i+1 for i, ins in enumerate(block["ops"]) if ins["out"][0]["name"] == "candidate_flags")
    return block["params"], block["ops"][:end]


def twice(c, reg):
    # PUNPCKLQDQ xmm, xmm
    rex = [0x45] if reg >= 8 else []
    c.emit(bytes([0x66, *rex, 0x0f, 0x6c, 0xc0 | (reg & 7)*9]))


def gather(c, dest, vector):
    # PMOVMSKB r32,xmm
    _require(dest in ("rax", "rcx", "rdx") and 0 <= vector < 8, "mask register")
    c.emit(bytes([0x66, 0x0f, 0xd7, 0xc0 | c._reg(dest)*8 | vector]))


class Wide(guard.Guarded):
    def prologue(self):
        self.expected = fragment()
        self.replaced = 0
        for value, reg in REG.items():
            self.c.mov_imm("rax", value*ONES)
            move(self.c, reg, "rax")
            twice(self.c, reg)

    def body(self, block, ops):
        params, head = self.expected
        if block["params"] != params or ops[:len(head)] != head:
            return super().body(block, ops)
        defined = {i["out"][0]["name"] for i in head}
        used = {n for i in block["ops"][len(head):] for n in i["args"]}
        used.update(guard.leaf.plans._terminal_arguments(block["term"]))
        _require(defined & used == {"zv_next_prior", "candidate_flags", "stop_flags"}, "different live outputs")
        self.replaced += 1
        c = self.c
        idx = self._source("pidx", "rcx")
        c.mov_rr("rdx", "r11")
        c.alu_imm("sub", "rdx", 16)
        self.fail_if("b")
        c.cmp(idx, "rdx")
        self.fail_if("a")
        c.mov_rr("rax", "r10")
        c.add("rax", idx)
        c.emit(b"\xf3\x0f\x6f\x00")  # MOVDQU xmm0,[rax]
        gather(c, "rdx", 0)
        c.mov_imm("rax", 127*ONES)
        move(c, 3, "rax")
        twice(c, 3)
        op(c, "pand", 0, 3)
        self.load("prior", "rax")
        c.alu_imm("and", "rax", 128)
        move(c, 4, "rax")
        for instruction in HEAD:
            op(c, *instruction)
        gather(c, "rax", 2)
        c.shift_imm("shr", "rax", 8)
        c.alu_imm("and", "rax", 128)
        self.store("zv_next_prior")
        c.emit(b"\x66\x0f\x73\xfb\x01")  # PSLLDQ xmm3,1
        for instruction in AFTER_SHIFT:
            op(c, *instruction)
        gather(c, "rax", 2)
        gather(c, "rcx", 1)
        c.or_("rcx", "rdx")
        self.store("candidate_flags")
        self.store("stop_flags", "rcx")
        super().body(block, ops[len(head):])

    def render(self):
        super().render()
        _require(self.replaced == 1, "required pair classifier missing")


def emit(program, *, plan, foreign_buffer_exports):
    def identity():
        return b"\0".join(Path(p).read_bytes() for p in (__file__, packed.__file__, source.__file__))
    before = identity()
    image = guard._emit(program, plan=plan, foreign_buffer_exports=foreign_buffer_exports, function=Wide)
    _require(before == identity(), "changed pair backend")
    return replace(image, profile=PROFILE,
                   implementation_sha256=sha256(image.implementation_sha256.encode()+b"\0"+before).hexdigest())

"""Recognize a total HIA least-set-bit idiom and use baseline BSF."""
from dataclasses import replace
from hashlib import sha256
from pathlib import Path

import wide
from wide import source, guard, _require, assemble_program, packed

PROFILE = "hepta.hia.program.direct-linux-x86_64-packed-bounded.v1"


def matcher():
    p = assemble_program(source.bounded())
    block, = (b for b in p.as_dict()["functions"][0]["blocks"] if b["id"] == "first_bad")
    end = next(i+1 for i, ins in enumerate(block["ops"]) if ins["out"][0]["name"] == "first_index")
    return block["params"], block["ops"][:end]


class Bounded(wide.Wide):
    def prologue(self):
        super().prologue()
        self.index_shape = matcher()
        self.indexed = 0

    def body(self, block, ops):
        params, head = self.index_shape
        if block["params"] != params or ops[:len(head)] != head:
            return super().body(block, ops)
        defined = {i["out"][0]["name"] for i in head}
        used = {n for i in block["ops"][len(head):] for n in i["args"]}
        used.update(guard.leaf.plans._terminal_arguments(block["term"]))
        _require(defined & used == {"first_index"}, "unexpected index live output")
        self.indexed += 1
        self.load("all_stops", "rax")
        self.c.alu_imm("and", "rax", 65535)
        self.c.alu_imm("or", "rax", 65536)
        self.c.emit(b"\x48\x0f\xbc\xc0")  # BSF rax,rax on guaranteed nonzero input
        self.store("first_index")
        super().body(block, ops[len(head):])

    def render(self):
        super().render()
        _require(self.indexed == 1, "index region missing")


def emit(program, *, plan, foreign_buffer_exports):
    def identity():
        return b"\0".join(Path(p).read_bytes() for p in (__file__, packed.__file__, wide.__file__, source.__file__))
    before = identity()
    image = guard._emit(program, plan=plan, foreign_buffer_exports=foreign_buffer_exports, function=Bounded)
    _require(before == identity(), "changed bounded backend")
    return replace(image, profile=PROFILE,
                   implementation_sha256=sha256(image.implementation_sha256.encode()+b"\0"+before).hexdigest())

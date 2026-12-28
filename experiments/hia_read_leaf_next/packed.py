"""Direct SSE2 lowering of one bounded, pure HIA packed classification region."""
from dataclasses import replace
from hashlib import sha256
from pathlib import Path

from hepta.hia_agent_assembly import assemble_program
import source
import guard
from guard import _require

PROFILE = "hepta.hia.program.direct-linux-x86_64-packed-classifier.v1"
ONES = 0x0101010101010101
MASKS = (95, 91, 64, 1, 46, 58, 40, 63, 61, 32, 10)
REG = {n: i+5 for i, n in enumerate(MASKS)}
OP = {"movdqa": 0x6f, "pand": 0xdb, "pandn": 0xdf, "por": 0xeb, "pxor": 0xef,
      "pcmpeqb": 0x74, "pcmpgtb": 0x64}


def move(c, vector, scalar, *, read=False):
    # MOVQ zeroes the top half on general-to-vector transfers.
    g = c._reg(scalar)
    rex = 0x48 | ((vector >> 3) << 2) | (g >> 3)
    c.emit(bytes([0x66, rex, 0x0f, 0x7e if read else 0x6e, 0xc0 | ((vector & 7) << 3) | (g & 7)]))


def op(c, name, dst, src):
    rex = 0x40 | ((dst >> 3) << 2) | (src >> 3)
    prefix = [0x66, rex] if rex != 0x40 else [0x66]
    c.emit(bytes([*prefix, 0x0f, OP[name], 0xc0 | ((dst & 7) << 3) | (src & 7)]))


# xmm0 holds the seven-bit projection of eight bytes, xmm4 the carry.
# Signed byte compares are valid on the seven-bit lanes, including xor 1.
HEAD = (
    ("movdqa", 1, 0), ("pand", 1, REG[95]),
    ("movdqa", 2, REG[91]), ("pcmpgtb", 2, 1), ("pcmpgtb", 1, REG[64]), ("pand", 1, 2),
    ("movdqa", 2, 0), ("pcmpeqb", 2, REG[95]), ("por", 1, 2),
    ("movdqa", 2, 0), ("pxor", 2, REG[1]),
    ("movdqa", 3, REG[58]), ("pcmpgtb", 3, 2), ("pcmpgtb", 2, REG[46]), ("pand", 2, 3),
    ("por", 2, 1), ("movdqa", 3, 2),
)
AFTER_SHIFT = (
    ("por", 4, 3), ("pand", 4, 2),
    ("movdqa", 2, 0), ("pand", 2, REG[58]), ("pcmpeqb", 2, REG[40]), ("por", 1, 2),
    ("movdqa", 2, 0), ("pcmpeqb", 2, REG[58]), ("por", 1, 2),
    ("movdqa", 2, 0), ("pand", 2, REG[63]), ("pcmpeqb", 2, REG[61]), ("por", 1, 2),
    ("movdqa", 2, 0), ("pcmpeqb", 2, REG[32]), ("pcmpeqb", 0, REG[10]),
    ("por", 2, 0), ("por", 2, 4), ("pcmpeqb", 3, 3), ("pxor", 2, 3),
    ("pandn", 1, 2),
)


def fragment():
    program = assemble_program(source.packed())
    block, = (b for b in program.as_dict()["functions"][0]["blocks"] if b["id"] == "bulk")
    ops = block["ops"]
    end = next(i+1 for i, ins in enumerate(ops) if ins["out"][0]["name"] == "v_stops")
    return block["params"], ops[:end]


class Packed(guard.Guarded):
    def prologue(self):
        self.expected = fragment()
        self.replaced = 0
        for value, reg in REG.items():
            self.c.mov_imm("rax", value*ONES)
            move(self.c, reg, "rax")

    def body(self, block, ops):
        params, head = self.expected
        if block["params"] != params or ops[:len(head)] != head:
            return super().body(block, ops)
        # The region is closed except for the three masks and literals.
        defined = {i["out"][0]["name"] for i in head if i["op"] != "const"}
        used = {n for i in block["ops"][len(head):] for n in i["args"]}
        used.update(guard.leaf.plans._terminal_arguments(block["term"]))
        _require(defined & used <= {"v_next_prior", "v_candidates", "v_stops"}, "additional live outputs")
        self.replaced += 1
        self.operation(head[0])
        c = self.c
        self.load("v_word", "rdx")
        c.mov_imm("rax", 127*ONES)
        c.and_("rax", "rdx")
        move(c, 0, "rax")
        self.load("prior", "rax")
        c.alu_imm("and", "rax", 128)
        move(c, 4, "rax")
        for instruction in HEAD:
            op(c, *instruction)
        move(c, 2, "rax", read=True)
        c.shift_imm("shr", "rax", 56)
        c.alu_imm("and", "rax", 128)
        self.store("v_next_prior")
        c.emit(b"\x66\x0f\x73\xf3\x08")  # PSLLQ xmm3,8
        for instruction in AFTER_SHIFT:
            op(c, *instruction)
        move(c, 2, "rax", read=True)
        move(c, 1, "rcx", read=True)
        c.or_("rcx", "rdx")
        c.mov_imm("rdx", 128*ONES)
        c.and_("rax", "rdx")
        c.and_("rcx", "rdx")
        self.store("v_candidates")
        self.store("v_stops", "rcx")
        for ins in head:
            if ins["op"] == "const" and ins["out"][0]["name"] in used:
                self.operation(ins)
        super().body(block, ops[len(head):])

    def render(self):
        super().render()
        _require(self.replaced == 1, "required classifier region missing")


def emit(program, *, plan, foreign_buffer_exports):
    before = Path(__file__).read_bytes() + Path(source.__file__).read_bytes()
    image = guard._emit(program, plan=plan, foreign_buffer_exports=foreign_buffer_exports, function=Packed)
    _require(before == Path(__file__).read_bytes()+Path(source.__file__).read_bytes(), "changed packed backend")
    return replace(image, profile=PROFILE,
                   implementation_sha256=sha256(image.implementation_sha256.encode()+b"\0"+before).hexdigest())

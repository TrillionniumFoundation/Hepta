"""Fused addressing and a loop-local extent and carry in a measured SSE2 profile."""
from dataclasses import replace
from hashlib import sha256
from pathlib import Path

import bounded
import packed
import wide
import guard
import source
from guard import _require
from packed import ONES, op

PROFILE = "hepta.hia.program.direct-linux-x86_64-sse2-loop.v1"
CHOICES = ("indexed","loop","carry","ranges","align","fall","stops","narrow")
CONSTANTS = (95,154,81,1,139,58,40,63,61,32,10)
MAP = {n:5+i for i,n in enumerate(CONSTANTS)}
# For folded letters, adding 63 maps [65,90] to signed [-128,-103].
# For (ASCII XOR 1), adding 81 maps [47,57] to [-128,-118].
RANGE = (
    ("movdqa",1,0), ("pand",1,MAP[95]), ("paddb",1,MAP[63]),
    ("movdqa",2,MAP[154]), ("pcmpgtb",2,1),
    ("movdqa",1,0), ("pcmpeqb",1,MAP[95]), ("por",1,2),
    ("movdqa",3,0), ("pxor",3,MAP[1]), ("paddb",3,MAP[81]),
    ("movdqa",2,MAP[139]), ("pcmpgtb",2,3), ("por",2,1), ("movdqa",3,2),
)


def vector(c, name, dst, src):
    if name == "paddb":
        _require(dst in (1,3) and 0<=src<16, "bad byte addition")
        c.emit(bytes([0x66,*([0x41] if src>=8 else []),0x0f,0xfc,0xc0|dst*8|(src&7)]))
    else:
        op(c,name,dst,src)


def indexed(c, kind, dst, idx):
    """Encode an unaligned read at immutable base r10 plus unsigned index."""
    i = c._reg(idx)
    _require(i!=4 and kind in ("byte","word","pair"),"bad index")
    base = c._reg("r10")
    _require(base in (10,11),"unreviewed physical loan")
    sib = (i&7)*8+(base&7)
    if kind=="pair":
        _require(dst=="xmm0","unexpected SIMD destination")
        c.emit(bytes([0xf3,0x41|((i>>3)<<1),0x0f,0x6f,0x04,sib]))
    else:
        d = c._reg(dst)
        rex = 0x49 | ((i>>3)<<1) | ((d>>3)<<2)
        opcode = [0x0f,0xb6] if kind=="byte" else [0x8b]
        c.emit(bytes([rex,*opcode,0x04|(d&7)*8,sib]))


def gather(c, reg, vector):
    d = c._reg(reg)
    _require(0<=vector<8 and d<8,"unexpected extraction")
    c.emit(bytes([0x66,0x0f,0xd7,0xc0|(d*8)|vector]))


def compact_count(c):
    # Count bits of the valid sixteen-bit prefix. Each intermediate fits
    # 32 bits except wrapping subtraction and the final low product.
    # RCX and RAX are temporary. R12 returns the first stop marker.
    c.mov_rr("r12","rbx")
    c.neg("r12")
    c.and_("r12","rbx")
    c.emit(b"\x41\x8d\x44\x24\xff")    # lea eax,[r12-1]
    c.emit(b"\x21\xf0")                # and eax,esi
    c.emit(b"\x89\xc1\xd1\xe9")       # mov ecx,eax / shr ecx,1
    c.emit(b"\x81\xe1\x55\x55\x00\x00")
    c.emit(b"\x29\xc8")                # sub eax,ecx
    c.emit(b"\x89\xc1\xc1\xe9\x02")
    c.emit(b"\x25\x33\x33\x00\x00")    # and eax,0x3333
    c.emit(b"\x81\xe1\x33\x33\x00\x00")
    c.emit(b"\x01\xc8")                # add eax,ecx
    c.emit(b"\x89\xc1\xc1\xe9\x04")
    c.emit(b"\x01\xc8")
    c.emit(b"\x25\x0f\x0f\x00\x00")
    c.emit(b"\x69\xc0\x00\x00\x01\x01") # imul eax,eax,0x01010000
    c.emit(b"\xc1\xe8\x18")            # shr eax,24
    c.add("r9","rax")
    c.alu_imm("add","r8",16)


class Tuned(bounded.Bounded):
    def prologue(self):
        self.replaced = self.indexed = 0
        self.expected = wide.fragment()
        self.index_shape = bounded.matcher()
        self.hot = False
        self.loop_label = self.label("checked_pair")
        self.ref, = (b for b in bounded.assemble_program(source.advanced()).as_dict()["functions"][0]["blocks"]
                     if b["id"]=="bulk")
        _require(self.ref in self.fn["blocks"],"different word loop")
        for b,reg in (MAP if self.ranges else packed.REG).items():
            self.c.mov_imm("rax",b*ONES)
            packed.move(self.c,reg,"rax")
            wide.twice(self.c,reg)

    def operation(self, ins):
        if not self.use_index or ins["op"] not in ("buffer.load","buffer.load.u64.le"):
            return super().operation(ins)
        src,ix = ins["args"]
        name = ins["out"][0]["name"]
        _require(self.types[src]=="readbuf","loan required")
        reg = self.value_registers.get(name,"rax")
        idx = self._source(ix,"rcx")
        byte = ins["op"]=="buffer.load"
        if byte:
            self.c.cmp(idx,"r11")
            self.fail_if("ae")
        else:
            self.c.mov_rr("rdx","r11")
            self.c.alu_imm("sub","rdx",8)
            self.fail_if("b")
            self.c.cmp(idx,"rdx")
            self.fail_if("a")
        indexed(self.c,"byte" if byte else "word",reg,idx)
        if name not in self.value_registers:
            self.store(name,reg)

    def body(self, block, ops):
        if block["id"]!="bulk":
            params,head = self.expected
            _require(block["params"]!=params or ops[:len(head)]!=head,"unexpected classifier alias")
            return super().body(block,ops)
        # The complete verified block, including all outputs and the back-edge,
        # and the physical operand locations are part of the local contract.
        _require(block==self.ref and ops==block["ops"][:-3],"different word loop")
        fixed = dict(pidx="r8",ptotal="r9",prior="rdi",candidate_flags="rsi",stop_flags="rbx",
                     v_next_count="r9",v_next_offset="r8",zv_next_prior="rdi",first_marker="r12")
        _require(all(self.value_registers.get(k)==reg for k,reg in fixed.items()),"unexpected word homes")
        self.replaced += 1
        c = self.c
        c.mov_rr("rdx","r11")
        c.alu_imm("sub","rdx",16)
        self.fail_if("b")
        c.cmp("r8","rdx")
        self.fail_if("a")
        c.mov_rr("rax","rdi")
        c.alu_imm("and","rax",128)
        packed.move(c,4,"rax")
        if self.align:
            c.align(self.align)
        c.label(self.loop_label)
        if self.use_index:
            indexed(c,"pair","xmm0","r8")
        else:
            c.mov_rr("rax","r10")
            c.add("rax","r8")
            c.emit(b"\xf3\x0f\x6f\x00")
        gather(c,"rbx",0)
        op(c,"movdqa",3,packed.REG[95])
        op(c,"por",3,packed.REG[63])
        op(c,"pand",0,3)
        for step in (RANGE if self.ranges else packed.HEAD):
            vector(c,*step)
        if not self.carry:
            gather(c,"rdi",2)
            c.shift_imm("shr","rdi",8)
            c.alu_imm("and","rdi",128)
        c.emit(b"\x66\x0f\x73\xfb\x01")  # PSLLDQ xmm3,1
        if self.carry:
            op(c,"por",3,4)
            op(c,"pand",3,2)
            op(c,"movdqa",4,2)
            c.emit(b"\x66\x0f\x73\xdc\x0f")  # PSRLDQ xmm4,15
        else:
            for step in packed.AFTER_SHIFT[:2]:
                op(c,*step)
        for step in packed.AFTER_SHIFT[2:]:
            if self.carry and step==("por",2,4):
                step = ("por",2,3)
            op(c,*step)
        gather(c,"rsi",2)
        gather(c,"rcx",1)
        c.or_("rbx","rcx")
        self.hot = True
        # The two dropped values below occur only in the compare against 16.
        # The preserved rdx already holds length minus 16.
        if self.narrow:
            compact_count(c)
            return
        rest = ops[len(self.expected[1]):-2]
        for ins in rest:
            _require(ins["op"]=="const" or ins["out"][0]["name"] in self.value_registers,
                     "unexpected spill in word count")
            self.operation(ins)

    def _jump_false(self, comparison, label):
        if self.hot and comparison["out"][0]["name"]=="v_can_reload":
            if self.stops:
                self.c.test("rbx","rbx")
                self.c.jcc("ne",label)
            else:
                self.c.cmp("r8","rdx")
                self.c.jcc("a",label)
        elif self.hot and self.fall:
            if not self.carry:
                packed.move(self.c,4,"rdi")
            if self.stops:
                self.c.cmp("r8","rdx")
                self.c.jcc("be",self.loop_label)
            else:
                self.c.test("rbx","rbx")
                self.c.jcc("e",self.loop_label)
        else:
            super()._jump_false(comparison,label)

    def edge(self,target,arguments):
        if self.hot and target=="bulk":
            if self.fall:
                return
            if not self.carry:
                packed.move(self.c,4,"rdi")
            self.c.jmp(self.loop_label)
            return
        if self.hot:
            _require(target=="partial","wrong exit")
            if self.carry:
                gather(self.c,"rdi",4)
                self.c.shift_imm("shl","rdi",7)
            self.hot = False
        super().edge(target,arguments)


def emit(program, *,plan,foreign_buffer_exports,choices):
    def identity():
        return b"\0".join(Path(p).read_bytes() for p in
                           (__file__,bounded.__file__,wide.__file__,packed.__file__,source.__file__))
    before = identity()
    _require(type(choices) is tuple and 1<=len(choices)<=len(CHOICES)
             and all(type(k) is str and k in CHOICES for k in choices)
             and len(set(choices))==len(choices) and "loop" in choices,"invalid profile")
    _require("stops" not in choices or "fall" in choices, "invalid fall-through")
    class Selected(Tuned):
        fall = "fall" in choices
        stops = "stops" in choices
        narrow = "narrow" in choices
        use_index = "indexed" in choices
        carry = "carry" in choices
        ranges = "ranges" in choices
        align = 32 if "align" in choices else 0
    image = guard._emit(program,plan=plan,foreign_buffer_exports=foreign_buffer_exports,function=Selected)
    _require(before==identity(),"changed lowering")
    return replace(image,profile=PROFILE,implementation_sha256=sha256(image.implementation_sha256.encode()
                   +b"\0"+before+b"\0"+repr(choices).encode()).hexdigest())

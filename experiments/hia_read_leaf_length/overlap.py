"""Experimental lowering for a final HIA word with a live suffix mask."""
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
import model
import entry
import tuned
from tuned import guard,packed,op,gather,_require

PROFILE="hepta.hia.program.direct-linux-x86_64-sse2-suffix.v1"


class Suffix(tuned.Tuned):
    fall=carry=narrow=use_index=ranges=True
    stops=False
    align=32
    raw=False
    running=False

    def prologue(self):
        super().prologue()
        self.last=0

    def body(self,block,ops):
        if block["id"]!="nonempty_tail":
            return super().body(block,ops)
        _require(ops==block["ops"][:-1],"suffix predicate differs")
        fixed=dict(last_cursor="r8",last_pidx="rdi",last_ptotal="r9",last_prior="rsi",
                   last_v_next_count="r8",last_first_marker="r12")
        _require(all(self.value_registers.get(name)==r for name,r in fixed.items()),"suffix homes differ")
        self.last+=1
        c=self.c
        c.mov_rr("rdi","r11")
        c.alu_imm("sub","rdi",16)
        self.fail_if("b")
        c.mov_rr("rcx","r8")
        c.sub("rcx","rdi")
        # The verified incoming path leaves strictly 1..15 bytes.
        c.alu_imm("cmp","rcx",15)
        self.fail_if("a")
        c.test("rcx","rcx")
        self.fail_if("e")
        c.mov_imm("r8",(1<<64)-1)
        c.emit(b"\x49\xd3\xe0")          # shl r8,cl
        # Lane zero is excluded. A lane i >= 1 uses its in-word predecessor.
        self.classify("rdi",False)
        c.and_("rbx","r8")
        c.and_("rsi","r8")
        tuned.compact_count(c)
        c.mov_rr("r8","r9")

    def classify(self,idx,carry):
        c=self.c
        tuned.indexed(c,"pair","xmm0",idx)
        gather(c,"rbx",0)
        if not self.raw or not carry:
            op(c,"movdqa",3,packed.REG[95])
            op(c,"por",3,packed.REG[63])
            op(c,"pand",0,3)
        for step in tuned.RANGE:
            tuned.vector(c,*step)
        c.emit(b"\x66\x0f\x73\xfb\x01")   # pslldq xmm3,1
        if carry:
            op(c,"por",3,4)
        op(c,"pand",3,2)
        if carry:
            op(c,"movdqa",4,2)
            c.emit(b"\x66\x0f\x73\xdc\x0f")
        for i,step in enumerate(packed.AFTER_SHIFT[2:]):
            if self.running and step==("pcmpeqb",0,tuned.MAP[10]):
                c.emit(b"\x66\x0f\x74\x05")
                c.emit((self.newline-c.offset-4).to_bytes(4,"little",signed=True))
                continue
            if i==4 and isinstance(self,Extended):
                # Replace the MOVDQA before equality to 58. Mask 123
                # admits both ':' and '>' as one punctuation token.
                _require(step==("movdqa",2,0),"different punctuation sequence")
                if self.raw and self.pool:
                    op(c,"movdqa",2,0)
                    c.emit(b"\x66\x0f\xdb\x15")   # pand xmm2,[rip+mask]
                    c.emit((self.extra_mask-c.offset-4).to_bytes(4,"little",signed=True))
                else:
                    op(c,"movdqa",2,tuned.MAP[81])
                    op(c,"por",2,tuned.MAP[58])
                    op(c,"pand",2,0)
                continue
            op(c,*(("por",2,3) if step==("por",2,4) else step))
        gather(c,"rsi",2)
        gather(c,"rcx",1)
        c.or_("rbx","rcx")

    def render(self):
        super().render()
        _require(self.last==1,"suffix missing")


class Extended(Suffix):
    pool=False
    fast=False
    ahead=False

    def edge(self,target,arguments):
        if self.ahead and self.hot and target=="partial":
            # The only path reaching this edge is the stop path. Preserve
            # its pre-increment position and live count for first_bad.
            self.hot=False
            self.c.alu_imm("sub","r8",16)
            return guard.Guarded.edge(self,"first_bad",["psrc","v_next_offset","v_next_count","first_marker"])
        return super().edge(target,arguments)

    def start(self):
        if not self.ahead:
            return
        c=self.c
        c.alu_imm("cmp","r11",16)
        c.jcc("b",self.block_label("entry"))
        c.mov_imm("r8",0)
        c.mov_imm("r9",0)
        c.jmp(self.block_label("bulk"))

    def check_zero(self):
        # Every external edge to bulk resets the carry to zero.
        pred=[]
        for block in self.fn["blocks"]:
            term=block["term"]
            for edge in (term,term.get("then",{}),term.get("else",{})):
                if edge.get("target")=="bulk" and block["id"]!="bulk":
                    pred.append(block["id"])
                    _require(self.constants.get(edge["args"][-1])==0,"nonzero carry")
        _require(sorted(pred)==["decimal","morekeys","step","string_span"],"predecessor drift")


    def prologue(self):
        self.replaced=self.indexed=self.last=0
        self.check_zero()
        self.expected=tuned.wide.fragment()
        self.index_shape=tuned.bounded.matcher()
        self.hot=False
        self.loop_label=self.label("guarded_pair")
        if self.pool:
            # A local, immutable vector pool reached only by RIP-relative loads.
            # Skip it on entry, and use only the emitter's closed constants.
            c=self.c
            self.label_pool=self.label("after_vectors")
            c.jmp(self.label_pool)
            c.align(16)
            offsets={}
            for b,reg in tuned.MAP.items():
                offsets[reg]=c.offset
                c.emit(bytes([b])*16)
            if self.raw:
                self.extra_mask=c.offset
                _require(c.offset%16==0,"unaligned mask")
                c.emit(bytes([123])*16)
            c.label(self.label_pool)
            for reg,pos in offsets.items():
                if self.running and reg==tuned.MAP[10]:
                    self.newline=pos
                    continue
                c.emit(bytes([0xf3,*([0x44] if reg>=8 else []),0x0f,0x6f,(reg&7)*8+5]))
                c.emit((pos-c.offset-4).to_bytes(4,"little",signed=True))
            return self.start()
        for b,reg in tuned.MAP.items():
            self.c.mov_imm("rax",b*packed.ONES)
            packed.move(self.c,reg,"rax")
            tuned.wide.twice(self.c,reg)
        self.start()

    def body(self,block,ops):
        if block["id"]!="bulk":
            return super().body(block,ops)
        _require(ops==block["ops"][:-3],"bulk predicate differs")
        fixed=dict(pidx="r8",ptotal="r9",prior="rdi",candidate_flags="rsi",stop_flags="rbx",
                   v_next_count="r9",v_next_offset="r8",zv_next_prior="rdi",first_marker="r12")
        _require(all(self.value_registers.get(k)==r for k,r in fixed.items()),"bulk homes differ")
        self.replaced+=1
        c=self.c
        c.mov_rr("rdx","r11")
        c.alu_imm("sub","rdx",16)
        self.fail_if("b")
        c.cmp("r8","rdx")
        self.fail_if("a")
        if self.ahead:
            op(c,"pxor",4,4)
        else:
            c.mov_rr("rax","rdi")
            c.alu_imm("and","rax",128)
            packed.move(c,4,"rax")
        if self.running:
            op(c,"pxor",15,15)
        if self.align:
            c.align(self.align)
        c.label(self.loop_label)
        self.classify("r8",True)
        self.hot=True
        if not self.fast:
            return tuned.compact_count(c)
        self.stop_path=self.label("partial_mask")
        c.test("rbx","rbx")
        c.jcc("ne",self.stop_path)
        op(c,"pxor",1,1)
        op(c,"pand",2,tuned.MAP[1])
        c.emit(b"\x66\x0f\xf6\xd1")       # psadbw xmm2,xmm1
        if self.running:
            c.emit(b"\x66\x44\x0f\xd4\xfa") # paddq xmm15,xmm2
        else:
            self.sum_pair()
        c.alu_imm("add","r8",16)

    def sum_pair(self):
        c=self.c
        if self.running:
            op(c,"movdqa",2,15)
        op(c,"movdqa",1,2)
        c.emit(b"\x66\x0f\x73\xd9\x08") # psrldq xmm1,8
        c.emit(b"\x66\x0f\xd4\xd1")       # paddq xmm2,xmm1
        packed.move(c,2,"rax",read=True)
        c.add("r9","rax")

    def _jump_false(self,comparison,label):
        if not (self.fast and self.hot):
            return super()._jump_false(comparison,label)
        c=self.c
        if comparison["out"][0]["name"]=="v_can_reload":
            c.cmp("r8","rdx")
            c.jcc("be",self.loop_label)
            if self.running:
                self.sum_pair()
            if self.ahead:
                c.cmp("r8","r11")
                c.jcc("b",self.block_label("nonempty_tail"))
                guard.Guarded.edge(self,"done",["v_next_count"])
            else:
                c.mov_imm("r12",0)
                c.jmp(label)
            c.label(self.stop_path)
            if self.running:
                self.sum_pair()
            tuned.compact_count(c)
        else:
            _require(comparison["out"][0]["name"]=="v_complete","unexpected bulk control")


def emit(program,*,plan,mode="suffix"):
    _require(type(mode) is str,"mode must be text")
    fused=mode.startswith("entry_")
    profile=mode.removeprefix("entry_")
    mode=profile
    expected,conf=model.plan(mode!="suffix")
    _require(program.as_dict()==expected.as_dict() and program.sha256==expected.sha256,"unexpected program")
    _require(model.run.json_bytes(plan)==model.run.json_bytes(conf),"unexpected register schedule")
    _require(mode in ("suffix","angle","pool","sad","both","direct","direct_pool","unaligned","staged","plain","strip","stripu","sum","sumu"),"unknown layout")
    class Selected(Extended):
        running=mode in ("sum","sumu")
        raw=running or mode in ("plain","strip","stripu")
        pool=running or mode in ("pool","both","direct_pool","staged","strip","stripu")
        fast=raw or mode in ("sad","both","direct","direct_pool","unaligned","staged")
        ahead=raw or mode in ("direct","direct_pool","unaligned","staged")
        align=0 if mode in ("unaligned","staged","stripu","sumu") else 32
    def snap():
        return b"\0".join(Path(f).read_bytes() for f in (__file__,model.__file__,entry.__file__,tuned.__file__,
                           tuned.bounded.__file__,tuned.wide.__file__,packed.__file__,tuned.source.__file__))
    before=snap()
    if fused:
        _require(Selected.ahead,"entry requires the checked direct profile")
        class Joined(entry.FusedEntry,Selected):
            pass
        fn=Joined
        emit_impl=entry
    else:
        fn=Suffix if mode=="suffix" else Selected
        emit_impl=guard
    obj=emit_impl._emit(program,plan=plan,foreign_buffer_exports=(("context_tokens",model.run.LIMIT),),function=fn)
    _require(before==snap(),"changed implementation")
    return replace(obj,profile=PROFILE,implementation_sha256=sha256(
        obj.implementation_sha256.encode()+before+b"\0"+repr((mode,fused)).encode()).hexdigest())

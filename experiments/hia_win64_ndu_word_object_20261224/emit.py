"""Exact original selected NDU v9, direct Win64 COFF experimental owner.

Shared x86 primitive selection, not an ELF conversion. Public Microsoft x64
eight-word C ABI and closed C imports only; explicit private RDI/RSI slot ABI
is preserved across all private calls via platform nonvolatile saves. Fixed
frames include 32-byte shadow area, probe before one subtraction, and supply
ordinary Windows x64 unwind metadata. No PE loader or Windows execution claim.
"""
from __future__ import annotations
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
import json,os,re,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
if __package__ in {None,""}:sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program import verify_program
from hepta.hia_program_native import _Function,_implementation_hash,_words,_normalize,MAX_FRAME_BYTES,MAX_TEXT_BYTES,SUPPORTED_OPCODES
from hepta.hia_machine_x64 import Code
from hepta.hia_native_byte_abi import normalize_exports
from tools.qualify_hia_aarch64_ndu_word_object import SOURCE_SHA,CORE_SHA,MANIFEST_SHA,EXPORTS
if __package__ in {None,""}:from coff import write_coff,need
else:from .coff import write_coff,need

TARGET="x86_64-pc-windows-msvc"
PROFILE="hepta.hia.experimental.win64-ndu-v9-coff.v1"
PARAMS=["readbuf","mutbuf","readbuf","u64","u64"]
IMPORTS={"abort":0,"free":1,"calloc":2,"memcpy":3,"memset":3}
WIN_REGS=("rcx","rdx","r8","r9")


def sha(b):return sha256(b).hexdigest()


class WinCode(Code):
    def call(self,symbol):
        if symbol in IMPORTS:
            n=IMPORTS[symbol]
            if n>=3:self.mov_rr("r8","rdx")
            if n>=2:self.mov_rr("rdx","rsi")
            if n>=1:self.mov_rr("rcx","rdi")
        else:
            need(re.fullmatch(r"__hia_win_fn_[0-9]+",symbol) is not None,"closed private/core Win64 call")
        self.emit(b"\xe8")
        self.relocations.append({"offset":len(self.data),"symbol":symbol,"coff_type":4,"addend":0})
        self.emit(bytes(4))


class Producer:
    def __init__(self,p,exports):
        self.document=p.as_dict();self.c=WinCode()
        self.machine_plan=None;self.symbols=[];self.frames=[];self.exports=[]
        self.indices={f["name"]:i for i,f in enumerate(self.document["functions"])}
        self.serial=0;self.manifest=dict(exports)
        self.rows=[];self.calls_by_kind=Counter()
    def label(self,s):
        self.serial+=1;return s+"_"+str(self.serial)
    def function_symbol(self,name):return "__hia_win_fn_"+str(self.indices[name])
    def ordered_blocks(self,fn):return fn["blocks"]
    def prologue(self,local):
        # Private RBP holds the post-push stack cursor, not a registered
        # Windows frame register. No RSP changes through the body.
        c=self.c;begin=len(c.data);frame=local+32
        need(frame%16==0 and 32<=frame<=MAX_FRAME_BYTES,"fixed frame+home within original 64KiB bound")
        for reg in ("rdi","rsi","rbp"):c.push(reg)
        c.mov_rr("rbp","rsp")
        # Each successive page is probed before the single fixed allocation.
        # Values read are discarded; no below-RSP store or semantic use.
        for offset in range(4096,frame,4096):c.load("r11","rsp",-offset)
        c.load("r11","rsp",-frame)
        c.alu_imm("sub","rsp",frame)
        prolog=len(c.data)-begin
        need(prolog<=255,"unwind v1 prologue range")
        return begin,frame,prolog
    def epilogue(self,frame):
        c=self.c;c.alu_imm("add","rsp",frame)
        for reg in ("rbp","rsi","rdi"):c.pop(reg)
        c.ret()
    def finish(self,name,begin,frame,prolog,public):
        self.rows.append((name,begin,len(self.c.data)-begin,public,frame,prolog,prolog))
    def wrapper(self,name):
        c=self.c;local=80;begin,frame,prolog=self.prologue(local)
        # Entry RSP+40 is fifth incoming Microsoft integer argument. Three
        # nonvolatile pushes put the private RBP 24 bytes below entry RSP.
        input_slot,result_slot=-local,-8
        for i in range(8):
            if i<4:c.mov_rr("rax",WIN_REGS[i])
            else:c.load("rax","rbp",64+8*(i-4))
            c.store("rbp",input_slot+8*i,"rax")
        failures={status:self.label("abi_refuse_"+str(status)) for status in (1,2,3,4)}
        def load(i,r):c.load(r,"rbp",input_slot+8*i)
        extent=self.manifest[name]
        for word in (0,2,4):
            load(word+1,"rcx");c.mov_imm("rdx",extent);c.cmp("rcx","rdx");c.jcc("a",failures[1])
            load(word,"rax");ok=self.label("range")
            c.test("rcx","rcx");c.jcc("e",ok);c.test("rax","rax");c.jcc("e",failures[2])
            c.add("rax","rcx");c.jcc("b",failures[3]);c.label(ok)
        # Only pairs involving the exclusive output loan require disjointness.
        for left,right in ((0,2),(2,4)):
            separate=self.label("disjoint")
            load(left+1,"rcx");c.test("rcx","rcx");c.jcc("e",separate)
            load(right+1,"rdx");c.test("rdx","rdx");c.jcc("e",separate)
            load(left,"rax");c.add("rax","rcx")
            load(right,"rcx");c.cmp("rax","rcx");c.jcc("be",separate)
            c.add("rcx","rdx");load(left,"rax");c.cmp("rcx","rax");c.jcc("be",separate)
            c.jmp(failures[4]);c.label(separate)
        c.lea("rdi","rbp",input_slot);c.lea("rsi","rbp",result_slot)
        c.call(self.function_symbol(name));c.load("rax","rbp",result_slot);_normalize(c,"rax","u32")
        self.epilogue(frame)
        for status,label in failures.items():
            c.label(label);c.mov_imm("rax",status<<32);self.epilogue(frame)
        self.finish(name,begin,frame,prolog,True)

class Function(_Function):
    """Original primitive operations, explicit separate fixed Win64 frame."""
    def render(self):
        c=self.c;parent=self.parent;begin,frame,prolog=parent.prologue(self.frame)
        need(not self.saved_registers and not self.value_registers,"no machine plan register allocation")
        c.store("rbp",-8,"rsi")
        n=0
        for param in self.fn["params"]:
            for word in range(_words(param["type"])):
                c.load("rax","rdi",n*8);self.store(param["name"],word=word);n+=1
        c.jmp(self.block_label(self.fn["entry"]))
        for block in parent.ordered_blocks(self.fn):
            c.label(self.block_label(block["id"]))
            for op in block["ops"]:self.operation(op)
            term=block["term"]
            if term["op"]=="jump":self.edge(term["target"],term["args"])
            elif term["op"]=="branch":
                other=self.label("branch_else")
                self.load(term["cond"]);c.test("rax","rax");c.jcc("e",other)
                self.edge(term["then"]["target"],term["then"]["args"])
                c.label(other);self.edge(term["else"]["target"],term["else"]["args"])
            elif term["op"]=="trap":c.jmp(self.trap)
            elif term["op"]=="ret":
                c.load("r10","rbp",-8)
                n=0
                for arg in term["values"]:
                    for word in range(_words(self.types[arg])):
                        self.load(arg,word=word);c.store("r10",n*8,"rax");n+=1
                parent.epilogue(frame)
            else:raise ValueError("unsupported term")
            need(len(c.data)<=MAX_TEXT_BYTES,"retained text bound")
        c.label(self.trap);c.call("abort");c.ud2()
        parent.finish(parent.function_symbol(self.fn["name"]),begin,frame,prolog,False)

@dataclass(frozen=True)
class WinObject:
    object_bytes:bytes
    text_bytes:bytes
    rows:tuple
    calls:tuple
    implementation_sha256:str


def _hosted_owner_guard():
    # Reject ambient owner selections before assembly, verification or machine
    # helpers can enter them. Even an empty manifest variable can select a
    # non-hosted assembly route; an empty native worker is a distinct owner.
    need(__debug__, "independent source assertions must be enabled")
    need(not any(k.startswith("HEPTA_HIA_") and k.endswith("_MANIFEST") for k in os.environ),
         "explicit hosted reference source owner only: native helper selections")
    from hepta.hia_native_helpers import native_helpers_scope_active
    from hepta.hia_producer_scope_state import (COMPILER_PRODUCER, HOSTED_SCALAR_PRODUCER,
        MODULE_CORE_JSON_OWNER, MODULE_CORE_JSON_INTAKE)
    need(not native_helpers_scope_active(), "explicit hosted reference source owner only: native helper scope")
    need(all(v.get() is None for v in (COMPILER_PRODUCER, HOSTED_SCALAR_PRODUCER,
        MODULE_CORE_JSON_OWNER, MODULE_CORE_JSON_INTAKE)),
        "explicit hosted reference source owner only: private producer state")
    from hepta.hia_core_lowering_selection import active_core_lowering
    from hepta.hia_core_emitter_selection import active_core_emitter
    from hepta.hia_byte_wrapper_selection import active_byte_wrapper
    from hepta.hia_machine_object_selection import active_machine_object
    from hepta.hia_machine_x64 import _selected_owner, _selected_state_owner, _selected_instruction_owner
    need(all(f() is None for f in (active_core_lowering, active_core_emitter,
        active_byte_wrapper, active_machine_object, _selected_owner))
        and _selected_state_owner(None) is None and _selected_instruction_owner(None,None) is None,
        "explicit hosted reference source owner only: selected native machine owner")


def emit(source,manifest,*,target=TARGET):
    need(target==TARGET and type(source) is bytes and type(manifest) is bytes and sha(source)==SOURCE_SHA
         and sha(manifest)==MANIFEST_SHA,"exact selected Win64 source/manifest/target")
    _hosted_owner_guard()
    before=_implementation_hash();own=Path(__file__).read_bytes();writer=(HERE/"coff.py").read_bytes()
    m=json.loads(manifest);need(m["core_sha256"]==CORE_SHA and tuple(tuple(x) for x in m["public"])==EXPORTS,"original selected manifest")
    p=assemble_program(source);q=verify_program(p)
    need(p.sha256==CORE_SHA and p.canonical_bytes==q.canonical_bytes,"whole exact Core v9 source")
    doc=q.as_dict();need(doc["schema"]=="hepta.hia.program.v9" and len(doc["functions"])==201,"exact 201 primitive functions")
    selected={f["name"]:f for f in doc["functions"] if f["name"] in dict(EXPORTS)}
    need(set(selected)==set(dict(EXPORTS)) and all([v["type"] for v in f["params"]]==PARAMS and
         f["returns"]==["u32"] and sorted(f["effects"])==["alloc","read","trap","write"] for f in selected.values()),
         "exact selected Microsoft x64 eight-word signature")
    for f in doc["functions"]:
        need(all(o["op"] in SUPPORTED_OPCODES for b in f["blocks"] for o in b["ops"]),"existing supported primitive opcode only")
    builder=Producer(q,normalize_exports(EXPORTS,q))
    for f in doc["functions"]:Function(builder,f,builder.indices[f["name"]]).render()
    for name,_ in EXPORTS:builder.wrapper(name)
    text,relocations=builder.c.finalize()
    need(all(r["coff_type"]==4 and r["addend"]==0 for r in relocations),"explicit COFF REL32 only")
    calls=[(r["offset"],r["symbol"]) for r in relocations]
    need(len(builder.rows)==203 and len(calls)==1207,"exact original function/call count")
    artifact=write_coff(text,builder.rows,calls)
    _hosted_owner_guard()
    need(before==_implementation_hash() and own==Path(__file__).read_bytes() and writer==(HERE/"coff.py").read_bytes(),"declared source identity changed")
    impl=sha(json.dumps({"shared":before,"emitter":sha(own),"coff_writer":sha(writer)},sort_keys=True).encode())
    return WinObject(artifact,text,tuple(builder.rows),tuple(calls),impl)

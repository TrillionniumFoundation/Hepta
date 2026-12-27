"""Independent validation of a supplied object and final ELF. No planner or emitter imports."""
from hashlib import sha256
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
import time

from hepta.hia_program_native import IMPORTS, _LOADER_HOOKS
from hepta.hia_safe_core import ARTIFACT_OBLIGATIONS, PINNED_Z3_VERSION, _Theory, _profile
from hepta.hia_safe_core_leaf_elf import _bind_zero_import_scalar_artifact
from hepta.hia_safe_core_x64 import Executor
import z3 as z

LAYOUT = "hia.external.sysv-u64-zero-import.elf.v1"
ABI = (7,6,2,1,8,9)
WORDS = {0:"rax",1:"rcx",2:"rdx",6:"rsi",7:"rdi",8:"r8",9:"r9",10:"r10",11:"r11"}
LOW = {0:"eax",1:"ecx",2:"edx",6:"esi",7:"edi",8:"r8d",9:"r9d",10:"r10d",11:"r11d"}


def require(ok, why):
    if not ok:
        raise ValueError(why)


class Refuted(ValueError):
    def __init__(self, witness):
        super().__init__("counterexample to Core / final ELF equality")
        self.witness = witness


def digest(data):
    return sha256(data).hexdigest()


def source(program):
    schema = program.as_dict()["schema"]
    require(schema in ("hepta.hia.program.v8","hepta.hia.program.v9"),"primitive v8/v9 only")
    fn,blocks = _profile(program, profile_version=3 if schema.endswith("9") else 1)
    require(fn["name"] not in IMPORTS | _LOADER_HOOKS and not fn["name"].startswith("__hia_"),
            "reserved native entry")
    require(1<=len(fn["params"])<=6 and all(p["type"]=="u64" for p in fn["params"])
            and fn["returns"]==["u64"] and fn["effects"]==[] and len(blocks)==1
            and program.as_dict().get("exports",[fn["name"]])==[fn["name"]],"pure u64 signature")
    b = blocks[fn["entry"]]
    require(b["params"]==fn["params"] and b["term"]["op"]=="ret" and len(b["term"]["values"])==1,
            "one straight-line scalar return")
    for op in b["ops"]:
        require(op["op"] in ("const","int.add.wrap","int.sub.wrap","int.mul.wrap") and
                len(op["out"])==1 and op["out"][0]["type"]=="u64","unreviewed operation or type")
    return fn,blocks


def disassemble(text):
    """Second disassembler over the actual final bytes. Never map a candidate as code."""
    with TemporaryDirectory(prefix="u64-disassembly-") as tmp:
        (Path(tmp)/"code.bin").write_bytes(text)
        proc = subprocess.run(["/usr/bin/objdump","-D","-z","-w","-b","binary","-m","i386:x86-64",
                               "-M","intel","code.bin"],env={"LC_ALL":"C","PATH":"/usr/bin:/bin"},
                              cwd=tmp,check=True,timeout=5,text=True,capture_output=True)
    rows = {}
    offset = 0
    for line in proc.stdout.splitlines():
        if not re.match(r"^\s*[0-9a-f]+:",line):
            continue
        at,raw,ins = line.split("\t",2)
        data = bytes.fromhex(raw)
        require(int(at.strip()[:-1],16)==offset and data==text[offset:offset+len(data)] and
                data,"GNU disassembly does not cover exact bytes")
        rows[offset] = (len(data)," ".join(ins.split()))
        offset += len(data)
    require(offset==len(text) and not proc.stderr,"incomplete disassembly")
    return rows


def restrict(machine, text, arity):
    """Admit only straight-line, initialized volatile-register dataflow and a final RET."""
    gnu = disassemble(text)
    require(list(gnu)==list(machine.code) and 1<=len(gnu)<=130,"instruction boundaries")
    initialized = set(ABI[:arity])
    for pc,ins in machine.code.items():
        kind, args = ins.op, ins.args
        if kind=="ret":
            require(pc==len(text)-1 and 0 in initialized,"final RAX required")
            name = "ret"
        elif kind=="imm":
            dst,constant = args
            require(dst in WORDS,"constant touches nonvolatile state")
            if text[pc] in (0x48,0x49):
                name = f"movabs {WORDS[dst]},0x{constant:x}"
            else:
                name = f"mov {LOW[dst]},0x{constant:x}"
            initialized.add(dst)
        elif kind=="immediate_alu":
            op,dst,value = args
            require(op in ("add","sub") and dst in initialized,"immediate destination")
            name = f"{op} {WORDS[dst]},0x{value % (1<<64):x}"
        else:
            require(kind in ("mov","add","sub","imul"),"unreviewed instruction")
            dst,src = args
            require(dst in WORDS and src in initialized and (kind=="mov" or dst in initialized),
                    "uninitialized input or nonvolatile write")
            name = f"{kind} {WORDS[dst]},{WORDS[src]}"
            initialized.add(dst)
        require(gnu[pc]==(ins.size,name),"GNU objdump and Hepta decode disagree")
    require(text[-1]==0xc3 and list(machine.code)[-1]==len(text)-1,"unique final RET")
    return [line for _,line in gnu.values()]


def prove(program, obj, shared):
    """Five Safe Core obligations, on this external, zero-import u64 profile only."""
    require(z.get_version_string()==PINNED_Z3_VERSION,"pinned Z3 required")
    fn,blocks = source(program)
    bound = _bind_zero_import_scalar_artifact(obj,shared,fn["name"],layout=LAYOUT)
    require(bound["entry"]==0 and not bound["calls"],"whole code body with no calls")
    t = _Theory(z,15000)
    t.arguments(fn)
    reference = t.reference(fn,blocks,None)
    machine = Executor(t,bound,t.words,None)
    instructions = restrict(machine,bound["text"],len(t.words))
    outcomes = machine.run()
    require(machine.steps==len(instructions) and machine.minimum_stack_offset==0 and
            len(outcomes)==1 and outcomes[0]["kind"]=="return","all bytes must lead to one return")
    rc,ra,rv,rm = t.merge(reference)
    mc,ma,mv,mm = t.merge(outcomes)
    assumptions = [z.UGE(machine.sp,16384),z.ULE(machine.sp,(1<<64)-16),machine.sp & t.bv(15)==8]
    false = z.BoolVal(False,ctx=t.ctx)
    tests = [z.BoolVal(True,ctx=t.ctx),z.Or(*machine.faults,false),z.Or(*machine.abi_faults,false),
             z.Or(z.Not(rc),z.Not(mc)),z.Or(ra!=ma,z.And(z.Not(ra),rv!=mv),rm!=mm)]
    checks,queries = [],[]
    for index,((label,expected),violation) in enumerate(zip(ARTIFACT_OBLIGATIONS,tests,strict=True)):
        t.check_time()
        solver = z.Solver(ctx=t.ctx)
        solver.set(timeout=max(1,int((t.deadline-time.monotonic())*1000)))
        solver.add(*assumptions,violation)
        query = (solver.sexpr()+"\n(check-sat)\n").encode()
        require(len(query)<=16*1024*1024,"query size limit")
        answer = solver.check()
        t.check_time()
        if answer==z.sat and index==4:
            model = solver.model()
            def value(expr):
                return model.eval(expr,model_completion=True).as_long()
            raise Refuted({"arguments":list(map(value,t.words)), "core":value(rv),"elf":value(mv)})
        require(str(answer)==expected,"failed or incomplete obligation "+label)
        checks.append(dict(name=label,result=str(answer),query_sha256=digest(query)))
        queries.append(query)
    return {"schema":"hia.external.u64-register-proof.v1","core_sha256":program.sha256,
            "entry":fn["name"],"arguments":len(t.words),"text_bytes":len(bound["text"]),
            "image_binding":bound["binding"],"instructions":instructions,"checks":checks,
            "solver":z.get_version_string(),"stack_frame_bytes":0,"executed":False,
            "runtime_authority":False,"release_qualified":False}, queries

"""Additional all-input proofs against hand-written ABI and byte specifications.

This pass imports no Hepta modules. The fixed artifact report binds the exact GNU
disassembly, direct relocatable object and linked bytes to the official replay.
"""
from argparse import ArgumentParser
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from profile_v5 import CASES,HEAD,HERE,SOURCES,bundle,decode,digest,read,require,scripts,source
from elf_bytes import code,compare,disassembly
from model import Inputs,equations,paths

ARTIFACT = "9d6f7265249a2bc5c86366f4c9b014b7963b9112aaa9424d00139e0eb82fd0ff"


def obligation_set(z,name,meta,ops):
    extent,_,_ = CASES[name]
    env = Inputs(z)
    u,mem,regs = env.u,env.initial,env.regs
    ptr,n,index,delta,active,sp = (regs[k] for k in ("rdi","rsi","rdx","rcx","r8","rsp"))
    # Separate, specification-first arithmetic in 65 bits, independent of instruction flags.
    def wide(v):
        return z.ZeroExt(1,v)
    limit = z.BitVecVal(1<<64,65,ctx=env.ctx)
    endpoint = wide(ptr)+wide(n)
    status = z.If(z.UGT(n,u(extent)),u(1),z.If(z.And(n!=0,ptr==0),u(2),
                  z.If(z.UGE(endpoint,limit),u(3),u(0))))
    good = status==0
    address = ptr+index
    width = 8 if name=="word_access" else 1
    fits = z.ULE(wide(index)+width,wide(n))
    view = z.Select(mem,address)
    wanted = [ptr,n]
    if name!="length":
        wanted.append(index)
    if name=="update_byte":
        wanted.extend((delta & u(255),active & u(1)))
    if name=="word_access":
        wanted.append(delta)
    false = z.BoolVal(False,ctx=env.ctx)
    read_ok = z.And(good,fits)
    write_ok = false
    abort = false
    final_mem = mem
    if name=="length":
        answer = n
        read_ok = false
    elif name=="read_byte":
        answer = z.ZeroExt(56,view)
        abort = z.And(good,z.Not(fits))
    elif name=="lookup":
        answer = z.If(fits,z.ZeroExt(56,view),u(256))
    elif name=="update_byte":
        write_ok = read_ok = z.And(good,fits,(active & u(1))==1)
        next_byte = view+z.Extract(7,0,delta)
        answer = z.If(write_ok,z.ZeroExt(56,next_byte),u(0))
        final_mem = z.If(write_ok,z.Store(mem,address,next_byte),mem)
    else:
        require(name=="word_access","closed specification")
        # LE numeric value using weighted bytes instead of the instruction model's CONCAT.
        le = sum(z.ZeroExt(56,z.Select(mem,address+i))<<(8*i) for i in range(8))
        answer = z.If(le==delta,u(1),u(0))
        abort = z.And(good,z.Not(fits))
    result = z.If(good,answer,status<<32)
    routes,unused = paths(ops,meta["entry"])
    rows = [equations(env,ops,r) for r in routes]
    disjoint = z.Or(n==0,z.ULE(endpoint,wide(sp)-16384),z.UGE(ptr,sp+8))
    assumptions = [z.UGE(sp,16384),z.ULE(sp,u(-16)),sp & 15==8,z.Implies(good,disjoint)]
    checks = []
    def ask(label,term,want="unsat"):
        s = z.Solver(ctx=env.ctx)
        s.set(timeout=10000)
        s.add(*assumptions,term)
        raw = (s.sexpr()+"\n(check-sat)\n").encode()
        result = str(s.check())
        require(result==want,label+" "+result)
        checks.append(dict(name=label,result=result,query_sha256=digest(raw)))
    def claim(label,*facts):
        require(facts,"empty theorem")
        ask(label,z.Not(z.And(*facts)))
    def when(pred):
        return z.Or(*[r["path"] for r in rows if pred(r)],false)
    def under(fn):
        return [z.Implies(row["path"],fn(row)) for row in rows]
    def accesses(row,kind):
        return [event for event in row["access"] if event[1]==kind]
    entered,aborted = when(lambda r:r["entered"]),when(lambda r:r["abort"])
    load = when(lambda r:accesses(r,"read"))
    store = when(lambda r:accesses(r,"write"))
    returned = z.Or(*[r["path"] for r in rows if not r["abort"]])
    claim("unique_terminal",z.PbEq([(r["path"],1) for r in rows],1))
    claim("admission_before_core",entered==good)
    claim("normalized_slot_words",*(z.Implies(r["path"],z.And(
        *[v==w for v,w in zip(r["words"],wanted,strict=True)])) for r in rows if r["entered"]))
    claim("abi_rejection_precedence_no_touch",z.Implies(z.Not(good),z.And(z.Not(entered),z.Not(load),z.Not(store),
          z.Not(aborted),returned)),*under(lambda r:z.Implies(z.Not(good),r["rax"]==status<<32)))
    claim("exact_return_abort_partition",aborted==abort,returned==z.Not(abort))
    claim("full_packed_result",*(z.Implies(r["path"],r["rax"]==result) for r in rows if not r["abort"]))
    claim("every_caller_byte",*under(lambda r:r["memory"]==final_mem))
    claim("when_exactly_one_access",load==read_ok,store==write_ok,
          *under(lambda r:z.And(*(z.If(expected,len(accesses(r,k))==1,len(accesses(r,k))==0)
               for k,expected in (("read",read_ok),("write",write_ok))))))
    interval,events = [],[]
    for r in rows:
        for pc,kind,size,addr in r["access"]:
            interval.append(z.Implies(r["path"],z.And(good,size==width,wide(addr)==wide(ptr)+wide(index),
                            z.UGE(addr,ptr),z.ULE(wide(addr)+size,endpoint),z.ULT(endpoint,limit))))
            events.append((pc,kind,size))
    if interval:
        claim("full_access_intervals",*interval)
    else:
        require(name=="length","missing data operations")
    claim("sysv_call_stack_and_saved_state",*under(lambda r:z.And(*r["abi"])))
    depth = -min(off for r in rows for _,_,off,_ in r["stack"])
    require(all(-depth<=low<=off<=0 and off%8==low%8==0 and (off<0 or mode=="R")
                for r in rows for _,low,off,mode in r["stack"]),"frame bounds and alignment")
    pos = env.word("active_stack_displacement")
    claim("runtime_stack_nonwrapping",z.Implies(z.And(pos>=-depth,pos<=0,pos & 7==0),
          z.And(z.UGE(sp+pos,sp-16384),z.ULE(sp+pos+8,sp+8),z.UGT(sp+pos+8,sp+pos), (sp+pos)&7==0)))
    ask("witness_empty_null",z.And(n==0,ptr==0,entered),"sat")
    ask("witness_max_extent",z.And(n==extent,entered,ptr==0x4001,index==extent-width,active==1,returned),"sat")
    ask("witness_over_limit_first",z.And(n==extent+1,ptr==0,status==1,returned),"sat")
    ask("witness_nonempty_null",z.And(n==1,ptr==0,status==2,returned),"sat")
    ask("witness_address_wrap",z.And(n==1,ptr==u(-1),status==3,returned),"sat")
    ask("negative_wrong_plus_one",z.And(good,returned,*under(lambda r:r["rax"]!=result+1)),"sat")
    if name!="length":
        ask("witness_odd_address_read",z.And(load,address & 7==1),"sat")
        ask("negative_past_end_read",z.And(good,n==extent,index==n,active==1,z.Not(load)),"sat")
        ask("negative_overflowing_index",z.And(good,n==extent,index==u(-1),active==1,z.Not(load)),"sat")
    if name=="word_access":
        ask("negative_wrong_endian",z.And(load,delta==1,view==1,*[z.Select(mem,address+i)==0 for i in range(1,8)],
             *under(lambda r:r["rax"]!=0)),"sat")
        ask("witness_short_word_aborts",z.And(good,n==7,index==0,aborted,z.Not(load)),"sat")
    elif name=="lookup":
        ask("witness_miss_no_abort",z.And(good,index==n,returned,*under(lambda r:r["rax"]==256)),"sat")
    elif name=="read_byte":
        ask("witness_index_abort",z.And(good,index==n,aborted,z.Not(load)),"sat")
    elif name=="update_byte":
        ask("witness_update_wrap",z.And(store,active==u(-1),delta==257,view==255,
            *under(lambda r:z.And(r["rax"]==0,z.Select(r["memory"],address)==0))),"sat")
        ask("witness_inactive_no_read",z.And(good,fits,active==2,z.Not(load),z.Not(store)),"sat")
    return dict(name=name,queries=checks,path_count=len(rows),unused_instruction_offsets=unused,
                maximum_structural_stack_bytes=depth,caller_operations=sorted(set(events)),
                trace_sha256=digest(bundle([[a,b,abort,r["stack"]] for (a,b,abort),r in zip(routes,rows,strict=True)])))


def run(solver):
    require(__debug__ and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode,"use -I -B -S")
    sys.path.append(str(solver.resolve(strict=True)))
    import z3
    items = decode(read(HERE/"artifacts.json",ARTIFACT))
    require(items["sources"]==SOURCES and items["checkout"]["head"]==HEAD and
            not any(items[k] for k in ("invoked","loaded","production_authority")),"artifact origin")
    for name in CASES:
        source(name)
    rows = []
    for item in items["records"]:
        name = item["name"]
        obj,final = bytes.fromhex(item["obj_hex"]),bytes.fromhex(item["final_hex"])
        body,meta = compare(name,obj,final)
        require(meta==item["meta"] and disassembly(final,meta,body)==item["listing"],"actual linked text")
        ops = code(meta,body,item["listing"])
        result = obligation_set(z3,name,meta,ops)
        rows.append(dict(**result,variant=item["variant"],text_sha256=digest(body)))
    root = Path(z3.__file__).parent
    h = __import__("hashlib").sha256()
    for path in sorted(root.glob("*.py")):
        h.update(path.name.encode()+b"\0"+path.read_bytes()+b"\0")
    fn = z3.z3core.Z3_get_version.__defaults__[0].f
    library, = [x for x in fn._objects.values() if hasattr(x,"_name")]
    solver_info = dict(name="Z3",version=z3.get_version_string(),binding_sha256=h.hexdigest(),
                       library_sha256=digest(Path(library._name).read_bytes()))
    require(solver_info["version"]=="4.15.4" and all(i["official"]["solver"]==solver_info
            for i in items["records"]),"solver identity")
    return dict(schema="hia.external.v5.borrow.projection.v1",artifact_sha256=ARTIFACT,
                scripts=scripts("profile_v5.py","elf_bytes.py","model.py","prove.py"),records=rows,
                loaded=False,invoked=False,production_authority=False,solver=solver_info)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--solver-dir",required=True,type=Path)
    sys.stdout.buffer.write(bundle(run(cli.parse_args().solver_dir)))

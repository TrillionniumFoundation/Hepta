"""Verify both runtime paths over all 64-bit argc values in six exact HIA images."""
from argparse import ArgumentParser
from pathlib import Path
import re
from struct import unpack_from
import subprocess
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0,str(Path(__file__).resolve().parent))
from contract import (ARGS,BASE,CALL,CHECKOUT,CORE,END,ENTRY,EXIT,HERE,PAGE,REGS,REJECT,RETURN,
                      SYSCALL,TEXT,TRAP,bundle,capture,checkout,corpus,decode,digest,layout,manual,
                      negatives,read,require,setup,subjects)
from audit import joined
from model import equations

VM = "23f747f2da31d2f75213897b01f2a105e673ea46c6a8ecdf0ad983852fc45ba3"


def decode_gnu(meta,image):
    """The files have no section headers. Extract only the two independently known code intervals."""
    listing = []
    with TemporaryDirectory(dir=HERE) as tmp:
        file = Path(tmp)/"candidate.data"
        file.write_bytes(image)
        file.chmod(0o400)
        def command(*args):
            p = subprocess.run([*args,file.name],cwd=tmp,text=True,check=True,capture_output=True,timeout=8,
                               env={"PATH":"/usr/bin:/bin","LC_ALL":"C"})
            require(not p.stderr,"unexpected static reader diagnostic")
            return p.stdout
        header = command("/usr/bin/readelf","-W","-h","-l")
        require(re.search(r"Entry point address:\s+0x4000e8\b",header) and "EXEC (Executable file)" in header
                and "X86-64" in header.upper() and re.search(r"Number of section headers:\s+0\b",header),
                "GNU ET_EXEC entry")
        segments = [line.split() for line in header.splitlines()
                    if line.strip().startswith(("LOAD ","GNU_STACK "))]
        actual = [(s[0],*[int(v,0) for v in s[1:6]],"".join(s[6:-1]),int(s[-1],0)) for s in segments]
        end = TEXT+meta["text_bytes"]
        require(actual==[("LOAD",0,BASE,BASE,end,end,"RE",PAGE),
                         ("LOAD",PAGE,BASE+PAGE,BASE+PAGE,0,0,"RW",PAGE),
                         ("GNU_STACK",0,0,0,0,0,"RW",16)],"GNU segment map")
        listing_hashes = []
        for begin,limit in ((ENTRY,END),(TEXT,end)):
            output = command("/usr/bin/objdump","-D","-z","-w","-b","binary","-m","i386:x86-64",
                             "-M","intel",f"--adjust-vma={BASE}",f"--start-address={BASE+begin}",
                             f"--stop-address={BASE+limit}")
            cursor = begin
            for line in output.splitlines():
                if not re.match(r"^\s*[0-9a-f]+:",line):
                    continue
                addr,data,asm = line.split("\t",2)
                raw = bytes.fromhex(data)
                require(int(addr[:-1],16)==BASE+cursor and raw and image[cursor:cursor+len(raw)]==raw,
                        "GNU raw-byte partition")
                listing.append([cursor,len(raw)," ".join(asm.split())])
                cursor += len(raw)
            require(cursor==limit,"incomplete disassembly")
            listing_hashes.append(digest(output.encode()))
        require(file.read_bytes()==image,"static input changed")
    return listing,dict(readelf_sha256=digest(header.encode()),objdump_sha256=listing_hashes)


def verify(c,subject,image,listing):
    import z3 as z
    from hepta.hia_safe_core import _Theory,WIDTHS_V2,_scalar_call_profile
    from hepta.hia_safe_core_x64 import Executor
    from hepta.hia_program_runtime import execute_program
    meta,body,_,old_proof,_ = subject
    source = joined(capture(),c["module"])
    require(source.sha256==old_proof["joined_core_sha256"],"original combined Core")
    t = _Theory(z,15000,widths=WIDTHS_V2)
    u = t.bv
    normal = equations(t,meta,image,listing,True)
    refused = equations(t,meta,image,listing,False)
    initial = normal["initial"]
    argc = normal["argc"]
    require(z.eq(argc,refused["argc"]) and all(z.eq(initial[k],refused["initial"][k]) for k in REGS)
            and normal["inputs"]==refused["inputs"]==[(234,0,8)],"same initial process state")
    values = [argc,*map(u,c["constants"])]
    fn,blocks,_ = _scalar_call_profile(source)
    require(len(fn["params"])==meta["arity"]==len(values) and
            all(arg["type"]=="u64" for arg in fn["params"]),"original typed entry")
    # The source oracle receives the specification's arguments. The image model starts
    # separately with every GPR unconstrained and only a readable argc word at RSP.
    t.inputs = {param["name"]:v for param,v in zip(fn["params"],values,strict=True)}
    rc,ra,rv,rm = t.merge(t.reference(fn,blocks,None))
    calls = {pc-TEXT:to-TEXT for pc,to in normal["targets"].items() if pc>=TEXT}
    machine = Executor(t,dict(text=body,entry=meta["entry"],calls=calls),values,None,
                       acyclic_scalar_calls=True,selfhost_scalar_forms=True)
    require([(pc+TEXT,ins.size) for pc,ins in machine.code.items()]==[(pc,n) for pc,n,_ in listing if pc>=TEXT],
            "Hepta and GNU instruction boundaries")
    outcomes = machine.run()
    require(len(outcomes)==1 and outcomes[0]["kind"]=="return","machine outcome")
    mc,ma,mv,mm = t.merge(outcomes)
    require(machine.steps==old_proof["machine_steps"]==len(normal["path"])-14 and
            8-machine.minimum_stack_offset==normal["aligned_stack_bytes"],"body identity and stack depth")
    sp,anchor = initial["rsp"],normal["anchor"]
    entry,expected = normal["entry"],normal["expected"]
    depth = normal["aligned_stack_bytes"]
    # Low canonical stack. Require the initial qword and disjoint 16 KiB below it.
    domain = [z.UGE(sp,u(BASE+PAGE+16384)),z.ULE(sp,u((1<<47)-8))]
    # Relate only unbound registers to the independent wrapper model. Equality for
    # every argument-carrying register is proved, never assumed.
    domain.extend((machine.codebase==u(BASE+TEXT),machine.return_address==u(BASE+RETURN)))
    domain.extend(machine.initial[i]==entry[reg] for i,reg in enumerate(REGS) if reg not in ARGS[:len(values)])
    ok,deny = normal["branch"],refused["branch"]
    under = z.ULE(argc,u(c["limit"]))
    good,bad = normal["syscall"],refused["syscall"]
    arg = z.If(ok,good["rdi"],bad["rdi"])
    nr = z.If(ok,good["rax"],bad["rax"])
    kernel = z.Bool("exit_never_returns",ctx=t.ctx)
    exits = z.And(kernel,nr==60)
    status = (z.Extract(31,0,arg) & 255)<<8
    projected = z.Extract(15,8,status)
    oracle = z.If(under,rv,u(125))
    checks = []
    def ask(name,term,want="unsat"):
        solver = z.Solver(ctx=t.ctx)
        solver.set(timeout=10000)
        solver.add(*domain,term)
        smt = (solver.sexpr()+"\n(check-sat)\n").encode()
        result = str(solver.check())
        require(result==want,name+" "+result)
        t.check_time()
        checks.append(dict(name=name,result=result,query_sha256=digest(smt)))
    def claim(name,*facts):
        ask(name,z.Not(z.And(*facts)))
    aligned = (sp & u(15))==0
    ask("ordinary_entry",z.And(aligned,kernel,ok,argc==1,initial["rdi"]!=1),"sat")
    ask("exact_inclusive_max",z.And(kernel,ok,argc==c["limit"]),"sat")
    ask("max_plus_one_refused",z.And(kernel,deny,argc==c["limit"]+1),"sat")
    ask("unsigned_max_refused",z.And(kernel,deny,argc==u(-1)),"sat")
    claim("stack_word_range",z.UGT(sp+8,sp),z.ULE(sp+8,u(1<<47)),z.UGE(sp-16384,u(BASE+PAGE)))
    claim("total_unsigned_partition",ok==under,deny==z.Not(under),z.Xor(ok,deny))
    padded = values+[u(0)]*(len(ARGS)-len(values))
    # Stronger than guarded: the success-path equations deliver the arguments for
    # all possible words, regardless of the branch condition.
    claim("six_defined_sysv_registers",*(entry[reg]==val for reg,val in zip(ARGS,padded,strict=True)))
    claim("wrapper_setup",entry["rbp"]==0,entry["rsp"]==anchor-8,(anchor & u(15))==0,
          z.ULE(anchor,sp),z.ULE(sp-anchor,u(15)),z.Implies(aligned,anchor==sp),
          machine.sp==entry["rsp"],z.UGE(machine.sp,u(16384)),z.ULE(machine.sp,u((1<<64)-16)),
          (machine.sp & u(15))==8,machine.codebase+u(meta["entry"])==expected["wrapper"],
          machine.return_address==expected["return_address"],
          *(machine.initial[i]==entry[r] for i,r in enumerate(REGS)))
    require(len(normal["memory"])==len(normal["accesses"]) and
            all(-depth<=low<=off<=-8 for low,off in normal["memory"]),"active stack displacements")
    low,off = z.BitVecs("active_frame_low word_displacement",64,ctx=t.ctx)
    interval = z.And(low>=-depth,low<=off,off<=-8)
    addr = anchor+off
    ask("deepest_word",z.And(interval,low==-depth,off==-depth,sp & u(15)==15),"sat")
    claim("stack_below_argc",z.UGE(anchor-u(depth),sp-u(16384)),z.UGE(anchor-u(depth),sp-u(depth+15)),
          z.Implies(interval,z.And(z.UGE(addr,anchor+low),z.UGE(addr,sp-u(16384)),z.ULT(addr,sp),
                    z.ULE(addr+8,sp),z.UGT(addr+8,addr))))
    claim("nested_abi",*normal["alignment"],*normal["returns"],*normal["restored"],
          expected["restored_sp"]==anchor,good["rsp"]==anchor)
    slots = [values,values]+([values[::-1]] if c["module"]=="spread" else [])
    claim("wrapper_application_and_provider_slots",
          *(term==v for key in ("sent","received") for row,reference in zip(normal[key],slots,strict=True)
            for term,v in zip(row,reference,strict=True)))
    ask("machine_fault",z.Or(*machine.faults,*machine.abi_faults,z.BoolVal(False,ctx=t.ctx)))
    claim("core_machine_formula",rc,mc,z.Not(ra),z.Not(ma),rm==mm,rv==mv,
          expected["returned_rax"]==mv,mv==manual(c["module"],values))
    claim("normal_exit",good["rax"]==60,good["rdi"]==rv)
    claim("oversized_bypasses_code",bad["rax"]==60,bad["rdi"]==125,bad["rsp"]==sp)
    claim("combined_exit",arg==oracle,nr==60,z.Implies(kernel,z.And(exits,
          projected==z.Extract(7,0,oracle),status==z.ZeroExt(24,z.Extract(7,0,oracle))<<8)))
    require(next((pc+n) for pc,n,_ in listing if pc==SYSCALL)==TRAP and
            [TRAP,2,"ud2"] in listing,"syscall return terminal")
    ask("kernel_may_return",z.And(z.Not(kernel),z.Not(exits)),"sat")
    claim("no_normal_return_terminal",z.Implies(z.Not(kernel),z.Not(exits)))
    ask("negative_initial_register",z.And(under,normal["received"][0][0]!=initial["rdi"]),"sat")
    ask("negative_signed_check",z.And(argc==u(-1),argc<=u(c["limit"]),deny),"sat")
    ask("negative_wrong_exit",z.And(exits,ok,projected!=z.Extract(7,0,rv+1)),"sat")
    ask("negative_stack_one_byte_short",z.And(aligned,ok,z.ULT(anchor-depth,sp-(depth-1))),"sat")
    def evaluate(term,count):
        value = z.simplify(z.substitute(term,(argc,u(count))))
        require(z.is_bv_value(value),"initial-register or stack residue")
        return value.as_long()
    examples,points = [],[]
    high = c["limit"]
    for count in [*range(high+2),1<<63,(1<<64)-1]:
        args = [count,*c["constants"]]
        if count<=high:
            raw = manual(c["module"],args)%(1<<64)
            vm = execute_program(source,"entry",args,max_steps=1000,max_heap_bytes=0)
            require(vm["status"]=="returned" and vm["values"]==[raw],"accepted argc Core oracle")
        else:
            raw = 125
        outcomes = [evaluate(v,count) for v in (arg,projected,status)]
        require(outcomes==[raw,raw%256,(raw%256)<<8],"Linux exit projection")
        points.append([count,*outcomes])
        if count in (0,1,2,high,high+1,(1<<64)-1):
            examples.append(dict(argc=count,application_call=count<=high,raw_rdi=raw,exit_code=raw%256))
    require(points[1][2]!=points[2][2],"two runtime counts must yield distinct projected exits")
    return dict(checks=checks,joined_core_sha256=source.sha256,body_steps=machine.steps,
                accepted_path=normal["path"],rejected_path=refused["path"],
                input_word_reads=normal["inputs"],ordinary_stack_events=len(normal["accesses"]),
                stack_trace_sha256=digest(bundle(normal["accesses"])),lane_offsets=normal["lanes"],
                fresh_frame_probe_offsets=normal["arbitrary_words"],aligned_stack_bytes=depth,
                stack_bytes_with_alignment=depth+15,all_accepted_vm_points=high+1,
                transcript_sha256=digest(bundle(points)),examples=examples)


def run(root):
    import z3 as z
    from hepta.hia_safe_core import _solver_identity
    require(z.get_version_string()=="4.15.4","solver build")
    report = decode(read(HERE/"vm.json",VM))
    require(report["core_sha256"]==CORE and report["target_invoked"] is False,"VM scope")
    old = subjects()
    rows = []
    for c,r in zip(corpus(),report["records"],strict=True):
        require(r["name"]==c["name"] and r["core_status"]==c["status"],"case binding")
        if c["status"]:
            continue
        subject = old[c["module"]]
        image = bytes.fromhex(r["image_hex"])
        meta = layout(c,subject,image)
        require(meta==r["metadata"],"page binding")
        listing,gnu = decode_gnu(subject[0],image)
        proof = verify(c,subject,image,listing)
        rows.append(dict(metadata=meta,listing=listing,gnu=gnu,proof=proof,refusals=negatives(c,subject,image)))
    checkout(root)
    return dict(schema="hia.external.argc.proof.v1",checkout=CHECKOUT,vm_sha256=VM,solver=_solver_identity(z),
                records=rows,loaded_target=False,target_invoked=False,hardware_exit_observed=False,
                loader_or_kernel_proved=False,whole_controller_proved=False,
                scripts={k:digest(read(HERE/k)) for k in ("prove_argc.py","model.py","contract.py")},
                tools={k:digest(Path("/usr/bin",k).read_bytes()) for k in ("readelf","objdump")})


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--checkout",type=Path,required=True)
    cli.add_argument("--solver-dir",type=Path)
    sys.stdout.buffer.write(bundle(run(setup(cli.parse_args()))))

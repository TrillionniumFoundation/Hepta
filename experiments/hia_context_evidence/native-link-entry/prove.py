"""Independent static handoff model for six exact HIA ET_EXEC files. Never map or run them."""
from argparse import ArgumentParser
from pathlib import Path
from struct import unpack_from
from tempfile import TemporaryDirectory
import re
import subprocess
import sys
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from binding import (ARGS,BASE,CHECKOUT,ENTRY,FAIL,FIXED,PAGE,REGS,RETURN,SYSCALL,TEXT,
                     artifacts,bundle,capture,controls,digest,layout,read,require)
from handoff import equations
from audit import joined,manual,vectors
from run import checkout,setup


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
        for begin,limit in ((ENTRY,255),(TEXT,end)):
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


def proof(meta,body,image,prior,source,listing):
    import z3 as z
    from hepta.hia_program_runtime import execute_program
    from hepta.hia_safe_core import _Theory,WIDTHS_V2,_scalar_call_profile
    from hepta.hia_safe_core_x64 import Executor
    t = _Theory(z,15000,widths=WIDTHS_V2)
    fn,blocks,_ = _scalar_call_profile(source)
    t.arguments(fn)
    rc,ra,rv,rm = t.merge(t.reference(fn,blocks,None))
    require(source.sha256==prior["joined_core_sha256"] and len(t.words)==meta["arity"],"original Core binding")
    trace = equations(t,meta,image,listing)
    calls = {pc-TEXT:dst-TEXT for pc,dst in trace["targets"].items() if pc>=TEXT}
    machine = Executor(t,dict(text=body,entry=meta["entry"],calls=calls),t.words,None,
                       acyclic_scalar_calls=True,selfhost_scalar_forms=True)
    require([(pc+TEXT,ins.size) for pc,ins in machine.code.items()]==[(pc,n) for pc,n,_ in listing if pc>=TEXT],
            "Hepta / GNU decoding boundaries")
    outcomes = machine.run()
    require(len(outcomes)==1 and outcomes[0]["kind"]=="return","wrapper outcome")
    mc,ma,mv,mm = t.merge(outcomes)
    require(machine.steps==prior["machine_steps"]==len(trace["path"])-6 and
            8-machine.minimum_stack_offset==trace["aligned_stack_bytes"],"independent stack depth")
    u = t.bv
    process_sp = trace["initial"]["rsp"]
    entry,expected,exit_regs = trace["entry"],trace["expected"],trace["syscall"]
    anchor,depth = trace["anchor"],trace["aligned_stack_bytes"]
    # User-mode 48-bit low canonical addresses, fixed RX image, and 16 KiB of writable stack.
    # Misaligned hypothetical inputs are admitted for a stronger alignment check.
    domain = [z.UGE(process_sp,u(BASE+PAGE+16384)),z.ULT(process_sp,u(1<<47))]
    # Independent machine variables are initialized only at the exact SysV entry.
    domain.extend([machine.codebase==u(BASE+TEXT),machine.return_address==expected["return_address"]])
    domain.extend(machine.initial[i]==entry[reg] for i,reg in enumerate(REGS))
    sp_aligned = (process_sp & u(15))==0
    nr,arg = exit_regs["rax"],exit_regs["rdi"]
    # Explicit Linux process contract. A syscall return continues at the checked UD2.
    accepted = z.Bool("linux_exit_does_not_return",ctx=t.ctx)
    success = z.And(nr==60,accepted)
    continuation = z.Not(success)
    kernel_status = z.Extract(31,0,arg)
    wait_word = (kernel_status & 255)<<8
    exit_code = z.Extract(15,8,wait_word)
    manual_result = manual(meta["name"],t.words)
    false = z.BoolVal(False,ctx=t.ctx)
    checks = []
    def ask(label,formula,want="unsat"):
        solver = z.Solver(ctx=t.ctx)
        solver.set(timeout=10000)
        solver.add(*domain,formula)
        query = (solver.sexpr()+"\n(check-sat)\n").encode()
        actual = str(solver.check())
        require(actual==want,label+" "+actual)
        t.check_time()
        checks.append(dict(name=label,result=actual,query_sha256=digest(query)))
    def claim(label,*facts):
        ask(label,z.Not(z.And(*facts)))
    ask("ordinary_aligned_entry",z.And(sp_aligned,accepted),"sat")
    ask("most_alignment_slack",z.And((process_sp & u(15))==15,accepted),"sat")
    claim("initial_setup",entry["rbp"]==0,entry["rsp"]==anchor-8,(anchor & u(15))==0,
          z.ULE(anchor,process_sp),z.ULE(process_sp-anchor,u(15)),z.Implies(sp_aligned,anchor==process_sp),
          *(entry[r]==trace["initial"][r] for r in ARGS))
    claim("wrapper_assumptions",z.UGE(machine.sp,u(16384)),z.ULE(machine.sp,u((1<<64)-16)),
          (machine.sp & u(15))==8,machine.codebase+u(meta["entry"])==expected["wrapper"],
          machine.return_address==u(BASE+RETURN))
    # Verify one stronger lemma over all word addresses in any active frame.
    # No address is assumed in range. Every actual displacement pair must instantiate the lemma.
    require(len(trace["memory"])==len(trace["accesses"]) and
            all(-depth<=low<=off<=-8 for low,off in trace["memory"]),"stack interval instantiation")
    low,off = z.BitVecs("active_frame_low access_displacement",64,ctx=t.ctx)
    interval = z.And(low>=-depth,low<=off,off<=-8)
    addr = anchor+off
    ask("deepest_access_domain",z.And(interval,low==-depth,off==-depth),"sat")
    claim("active_stack_only",z.UGE(process_sp-u(16384),u(BASE+PAGE)),
          z.UGE(anchor-u(depth),process_sp-u(16384)),z.UGE(anchor-u(depth),process_sp-u(depth+15)),
          z.Implies(interval,z.And(z.UGE(addr,anchor+low),z.UGE(addr,process_sp-u(16384)),
                    z.ULT(addr,process_sp),z.ULE(addr+8,process_sp),z.UGT(addr+8,addr))))
    claim("all_nested_calls_returns",*trace["alignment"],*trace["returns"],*trace["restored"],
          expected["restored_sp"]==anchor,exit_regs["rsp"]==anchor)
    ask("wrapper_fault_or_abi_violation",z.Or(*machine.faults,*machine.abi_faults,false))
    claim("source_machine_and_startup",rc,mc,z.Not(ra),z.Not(ma),rm==mm,rv==mv,
          expected["returned_rax"]==mv,expected["returned_rax"]==manual_result)
    claim("exit_number_and_argument",nr==60,arg==expected["returned_rax"],arg==rv,
          kernel_status==z.Extract(31,0,rv))
    claim("normal_wait_projection",z.Implies(accepted,z.And(success,z.Not(continuation),
          exit_code==z.Extract(7,0,rv),wait_word==z.ZeroExt(24,z.Extract(7,0,rv))<<8)))
    ask("syscall_return_possible_under_alternate_contract",z.And(sp_aligned,continuation),"sat")
    # The static partition fixes this as SYSCALL's sole successor. UD2 has no normal continuation.
    next_pc = next(pc+n for pc,n,_ in listing if pc==SYSCALL)
    require(next((n,op) for pc,n,op in listing if pc==next_pc)==(2,"ud2"),"mandatory failure terminal")
    claim("unexpected_return_reaches_ud2",z.Implies(z.Not(accepted),z.And(continuation,
          z.Not(success),u(BASE+next_pc)==u(BASE+FAIL))))
    ask("negative_stack_one_byte_short",z.And(sp_aligned,z.ULT(anchor-u(depth),process_sp-u(depth-1))),"sat")
    ask("negative_status_plus_one",z.And(success,exit_code!=z.Extract(7,0,rv+u(1))),"sat")
    transcripts = []
    for values in vectors(meta["arity"]):
        pairs = list(zip(t.words,[u(v) for v in values],strict=True))
        def value(expr):
            term = z.simplify(z.substitute(expr,*pairs) if pairs else expr)
            require(z.is_bv_value(term),"residual process-state dependency")
            return term.as_long()
        projected = [value(v) for v in (arg,kernel_status,exit_code,wait_word)]
        reference = execute_program(source,"entry",values,max_steps=1000,max_heap_bytes=0)
        full = manual(meta["name"],values)%(1<<64)
        require(reference["status"]=="returned" and reference["values"]==[full] and
                projected==[full,full%(1<<32),full%256,(full%256)<<8],"VM to Linux handoff")
        transcripts.append([values,*projected])
    def outcome(row):
        return dict(initial_arguments=row[0],raw_rdi=row[1],low32=row[2],exit_code=row[3],wait_word=row[4])
    examples = [outcome(transcripts[0])]
    if t.words:
        second = next(row for row in transcripts if row[3]!=transcripts[0][3])
        examples.append(outcome(second))
        expanded = next(row for row in transcripts if row[1]>=(1<<32))
        examples.append(outcome(expanded))
    else:
        claim("launch_is_42",arg==42,exit_code==42,wait_word==10752)
    return dict(checks=checks,vm_cases=len(transcripts),vm_sha256=digest(bundle(transcripts)),examples=examples,
                aligned_stack_bytes=depth,worst_stack_bytes_including_rounding=depth+15,
                initial_stack_reads_at_offsets=trace["arbitrary_words"],stack_events=len(trace["accesses"]),
                stack_trace_sha256=digest(bundle(trace["accesses"])),successor_on_syscall_return=next_pc,
                instruction_path_through_syscall=trace["path"])


def run(root):
    import z3 as z
    from hepta.hia_safe_core import _solver_identity
    require(z.get_version_string()=="4.15.4","solver build")
    rows = []
    sources = capture()
    for meta,body,image,prior in artifacts():
        layout_rows = layout(meta,body,image)
        listing,gnu = decode_gnu(meta,image)
        source = joined(sources,meta["name"])
        checked = proof(meta,body,image,prior,source,listing)
        rows.append(dict(name=meta["name"],arity=meta["arity"],image_sha256=digest(image),source_sha256=source.sha256,
            layout=layout_rows,listing=listing,static_readers=gnu,checks=checked,refusals=controls(meta,body,image)))
    checkout(root)
    return dict(schema="hia.external.link-entry.static.v1",checkout=CHECKOUT,predecessor=FIXED,
                records=rows,solver=_solver_identity(z),generated_target_invoked=False,loaded_target=False,
                hardware_exit_observed=False,loader_or_kernel_proved=False,production_authority=False,
                scripts={k:digest(read(HERE/k)) for k in ("prove.py","handoff.py","binding.py")},
                static_tools={k:digest(Path("/usr/bin",k).read_bytes()) for k in ("objdump","readelf")})


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--checkout",type=Path,required=True)
    cli.add_argument("--solver-dir",type=Path)
    root = setup(cli.parse_args())
    sys.stdout.buffer.write(bundle(run(root)))

"""Proof at exact e_entry for frozen declared-value images and separately their literal templates."""
from argparse import ArgumentParser
from io import BytesIO
from pathlib import Path
import re
from struct import unpack_from
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from inputs import (INPUTS,PAIRS,bound_packet,bundle,capture,corpus,decode,digest,manual,read,require)
from build_start import CHECKOUT,CORE,checkout,setup
from binding import ARGS,BASE,ENTRY,FAIL,PAGE,REGS,RETURN,SYSCALL,TEXT,controls,layout
from audit import joined
from cases import tests
from structure import split
from start_structure import inspect
from start_model import equations
NATIVE = "ee6db0e49fb6d99a09873928bbb28953272f08dc3292f6deac6cc33a38ff20a5"


def gnu_link(packet,meta,body):
    """Check two GNU link policies. Default NOPs may differ only in the unreachable gap."""
    from elftools.elf.elffile import ELFFile
    script = b"SECTIONS { .text : { FILL(0x00) *(.text) } }\nINSERT BEFORE .fini;\n"
    lo,hi = meta["gap_begin"],meta["gap_end"]
    with TemporaryDirectory(dir=HERE) as d:
        app,lib = split(packet)
        for name,raw in (("app.o",app),("lib.o",lib),("fill.ld",script)):
            (Path(d)/name).write_bytes(raw)
        def cmd(*args):
            result = subprocess.run(args,cwd=d,text=True,check=True,capture_output=True,timeout=8,
                                    env={"PATH":"/usr/bin:/bin","LC_ALL":"C"})
            require(not result.stderr,"unexpected GNU diagnostic")
            return result.stdout
        before = cmd("/usr/bin/readelf","-Wr","app.o")
        rows = [line.split() for line in before.splitlines() if "R_X86_64" in line]
        for row,r in zip(rows,meta["cross_calls"],strict=True):
            require(int(row[0],16)==r["offset"] and int(row[1],16)==(4<<32)|4 and row[2]=="R_X86_64_PLT32"
                    and int(row[3],16)==0 and row[4:]==[r["symbol"],"-","4"],"GNU relocation inventory")
        def link(*extra):
            cmd("/usr/bin/ld","-shared","--build-id=none","-z","defs","-z","noexecstack",
                    *extra,"-o","test.so","app.o","lib.o")
            path = Path(d)/"test.so"
            path.chmod(0o600)
            require("There are no relocations in this file." in cmd("/usr/bin/readelf","-Wr","test.so"),
                    "GNU relocations")
            elf = ELFFile(BytesIO(path.read_bytes()))
            section = elf.get_section_by_name(".text")
            base = section["sh_addr"]
            rx, = [p for p in elf.iter_segments() if p["p_type"]=="PT_LOAD" and p["p_flags"]&1]
            stack, = [p for p in elf.iter_segments() if p["p_type"]=="PT_GNU_STACK"]
            require(elf.header.e_type=="ET_DYN" and elf.header.e_machine=="EM_X86_64" and rx["p_flags"]==5
                and section["sh_flags"]==6 and rx["p_vaddr"]==base and rx["p_offset"]==section["sh_offset"]
                and rx.data()==section.data() and rx["p_memsz"]==len(body) and stack["p_flags"]&1==0
                and not any(s["sh_type"] in ("SHT_RELA","SHT_REL","SHT_RELR") or
                    s.name.startswith((".got",".plt",".init",".fini")) for s in elf.iter_sections())
                and not any(v.entry.d_tag=="DT_NEEDED" for v in elf.get_section_by_name(".dynamic").iter_tags()),
                "GNU segment or dependency")
            for table in (".dynsym",".symtab"):
                entries = [s for s in elf.get_section_by_name(table).iter_symbols() if s.name]
                require(not any(s["st_shndx"]=="SHN_UNDEF" for s in entries),"undefined GNU symbol")
                actual = sorted((s.name,s["st_value"]-base,s["st_size"],s["st_info"]["bind"]=="STB_GLOBAL")
                                for s in entries if s["st_info"]["type"]=="STT_FUNC")
                expected = sorted((s["symbol"],start+s["offset"],s["size"],not s["hidden"])
                          for start,obj in zip((0,hi),meta["objects"],strict=True) for s in obj["symbols"]
                          if s["section"] and (not s["hidden"] or table==".symtab"))
                require(actual==expected,"GNU function map")
            return section.data()
        default = link()
        zero = link("-T","fill.ld")
    diff = [j for j,(x,y) in enumerate(zip(default,body,strict=True)) if x!=y]
    require(all(lo<=j<hi for j in diff) and zero==body,"GNU .text bytes outside alignment")
    return dict(relocations_sha256=digest(before.encode()),zero_text_sha256=digest(zero),
                default_text_sha256=digest(default),gnu_default_fill_hex=default[lo:hi].hex(),
                default_differing_offsets=diff,fill_script_sha256=digest(script))


def source_pair(case,bound):
    from hepta.hia_scalar_modules import module_packet
    from hepta.hia_program_runtime import execute_program
    name,values = case["module"],case["values"]
    files = capture()
    before = joined(files,name)
    require(bound==bound_packet(case["arguments"][0],values),"literal rendering")
    size, = unpack_from("<Q",bound,40)
    files[f"fixtures/{name}.app.hepta"] = bound[-size:]
    after = joined(files,name)
    n,symbol = PAIRS[name]
    require(bound==module_packet("app",[dict(alias="use",module="lib",symbol=symbol,params=["u64"]*n,
            returns=["u64"])],[dict(local="entry",symbol="entry")],bound[-size:]),"official bound module packet")
    # Re-derive the entire new Core from the original one. Only the entry binders move.
    model = before.as_dict()
    fn = model["functions"][0]
    block, = fn["blocks"]
    params = fn["params"]
    require(fn["name"]=="entry" and len(params)==n and block["params"]==params
            and all(v["type"]=="u64" for v in params),"original parameter mapping")
    fn["params"],block["params"] = [],[]
    block["ops"][:0] = [dict(op="const",args=[],attrs=dict(value=value),out=[param])
                        for param,value in zip(params,values,strict=True)]
    require(after.as_dict()==model,"unexpected Core change")
    expected = manual(name,values)%(1<<64)
    for core,args in ((before,values),(after,[])):
        sample = execute_program(core,"entry",args,max_steps=1000,max_heap_bytes=0)
        require(sample["status"]=="returned" and sample["values"]==[expected],"VM handoff")
    return before,after,expected


def decode_gnu(meta,image):
    """The files have no section headers. Extract only startup, application and library."""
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
        for begin,limit in ((ENTRY,255),(TEXT,TEXT+meta["gap_begin"]),(TEXT+meta["gap_end"],end)):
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


def transfers(trace,rows):
    return [term==want for role in ("sent","received")
            for actual,expected in zip(trace[role],rows,strict=True)
            for term,want in zip(actual,expected,strict=True)]


def slot_order(module,values):
    return [values,values[::-1]] if module=="spread" else [values]


def solve(t,domain,label,condition,want="unsat"):
    solver = t.z.Solver(ctx=t.ctx)
    solver.set(timeout=10000)
    solver.add(*domain,condition)
    query = (solver.sexpr()+"\n(check-sat)\n").encode()
    actual = str(solver.check())
    require(actual==want,label+" "+actual)
    t.check_time()
    return dict(name=label,result=actual,query_sha256=digest(query))


def literal_template(meta,image,original,listing,fixed):
    """A separate theorem conditional on this exact opcode layout. No emitter-correctness assumption."""
    import z3 as z
    from hepta.hia_safe_core import _Theory,WIDTHS_V2,_scalar_call_profile
    t = _Theory(z,15000,widths=WIDTHS_V2)
    fn,blocks,_ = _scalar_call_profile(original)
    t.arguments(fn)
    require(len(t.words)==meta["import_arity"] and t.loan is None,"original arity")
    covered,aborted,result,memory = t.merge(t.reference(fn,blocks,None))
    trace = equations(t,meta,image,listing,parameters=t.words)
    require(all(trace[k]==fixed[k] for k in ("literals","lanes","path","accesses","targets","aligned_stack_bytes")),
            "same instructions, stack displacements and control")
    sp = trace["initial"]["rsp"]
    domain = [z.UGE(sp,t.bv(BASE+PAGE+16384)),z.ULT(sp,t.bv(1<<47))]
    slots = slot_order(meta["module"],t.words)
    arg = trace["syscall"]["rdi"]
    formula = manual(meta["module"],t.words)
    checks = [
        solve(t,domain,"free_immediates_and_distinct_initial_registers",
              z.And(*(v!=trace["initial"][r] for r,v in zip(ARGS,t.words))),"sat"),
        solve(t,domain,"all_immediates_typed_delivery",z.Not(z.And(*transfers(trace,slots)))),
        solve(t,domain,"all_immediates_stack_control",z.Not(z.And(*trace["alignment"],*trace["returns"],
              *trace["restored"],trace["syscall"]["rsp"]==trace["anchor"]))),
        solve(t,domain,"all_immediates_core_to_exit",z.Not(z.And(covered,z.Not(aborted),memory==t.memory,
              trace["syscall"]["rax"]==60,arg==result,arg==formula))),
        solve(t,domain,"negative_first_slot_from_process_register",
              trace["received"][0][0]!=trace["initial"]["rdi"],"sat")]
    return checks


def secondary_machine(t,meta,body,calls,listing):
    # The closed Executor cannot decode zero alignment as instructions. Check the two actual
    # byte intervals individually. Its additional proof uses unreachable NOPs only in the gap.
    from hepta.hia_safe_core_x64 import Executor,decode as x64
    lo,hi = meta["gap_begin"],meta["gap_end"]
    actual = x64(body[:lo],selfhost_scalar_forms=True)
    actual.update({pc+hi:i for pc,i in x64(body[hi:],selfhost_scalar_forms=True).items()})
    require([(pc+TEXT,i.size) for pc,i in actual.items()]==[(pc,n) for pc,n,_ in listing if pc>=TEXT],
            "Hepta and GNU exact boundaries")
    require(not any(i.op in ("jmp","jcc","ud2") for i in actual.values()) and
            sum(i.op=="ret" for i in actual.values())==3 and
            {pc:i.args[0] for pc,i in actual.items() if i.op=="call"}==calls,"exact control inventory")
    shadow = body[:lo]+b"\x90"*(hi-lo)+body[hi:]
    machine = Executor(t,dict(text=shadow,entry=meta["entry"],calls=calls),t.words,None,
                       acyclic_scalar_calls=True,selfhost_scalar_forms=True)
    require(set(machine.code)-set(actual)==set(range(lo,hi))
            and all(machine.code[pc]==i for pc,i in actual.items())
            and all(machine.code[p].op=="nop" and machine.code[p].size==1 for p in range(lo,hi)),
            "only alignment bytes in additional proof")
    return machine,digest(shadow)


def proof(meta,body,image,declared,original,source,full,listing):
    import z3 as z
    from hepta.hia_safe_core import _Theory,WIDTHS_V2,_scalar_call_profile
    t = _Theory(z,15000,widths=WIDTHS_V2)
    fn,blocks,_ = _scalar_call_profile(source)
    t.arguments(fn)
    rc,ra,rv,rm = t.merge(t.reference(fn,blocks,None))
    require(len(t.words)==meta["arity"]==0 and not fn["params"],"direct entry may not consume process registers")
    trace = equations(t,meta,image,listing)
    calls = {pc-TEXT:dst-TEXT for pc,dst in trace["targets"].items() if pc>=TEXT}
    require([v for _,v in trace["literals"]]==declared,"manifest and actual imm64 fields")
    machine,shadow = secondary_machine(t,meta,body,calls,listing)
    outcomes = machine.run()
    require(len(outcomes)==1 and outcomes[0]["kind"]=="return","wrapper outcome")
    mc,ma,mv,mm = t.merge(outcomes)
    require(machine.steps==len(trace["path"])-6 and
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
    manual_result = u(full)
    false = z.BoolVal(False,ctx=t.ctx)
    checks = []
    def ask(label,formula,want="unsat"):
        checks.append(solve(t,domain,label,formula,want))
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
    rows = slot_order(meta["module"],declared)
    claim("typed_slot_inputs",*transfers(trace,rows))
    claim("declared_result",arg==u(full),exit_code==full%256,wait_word==(full%256)<<8)
    ask("negative_wrong_first_slot",trace["received"][0][0]!=u(declared[0]+1),"sat")
    def value(expr):
        term = z.simplify(expr)
        require(z.is_bv_value(term),"residual process-state dependency")
        return term.as_long()
    projected = [value(term) for term in (arg,kernel_status,exit_code,wait_word)]
    require(projected==[full,full%(1<<32),full%256,(full%256)<<8],"full and projected exits")
    template = literal_template(meta,image,original,listing,trace)
    return dict(checks=checks,template_checks=template,literal_fields=trace["literals"],
                declared=declared,slot_offsets=trace["lanes"],provider_reads=rows,
                projection=dict(zip(("raw_rdi","low32","exit_code","wait_word"),projected,strict=True)),
                aligned_stack_bytes=depth,worst_stack_bytes_including_rounding=depth+15,
                initial_stack_reads_at_offsets=trace["arbitrary_words"],stack_events=len(trace["accesses"]),
                stack_trace_sha256=digest(bundle(trace["accesses"])),successor_on_syscall_return=next_pc,
                secondary_gap_nop_text_sha256=shadow,secondary_machine_steps=machine.steps,
                instruction_path_through_syscall=trace["path"])


def audit_case(case,bound,packet,image):
    meta,body = inspect(case,packet,image)
    listing,readers = decode_gnu(meta,image)
    linked = gnu_link(packet,meta,body)
    before,after,expected = source_pair(case,bound)
    model = proof(meta,body,image,case["values"],before,after,expected,listing)
    return dict(meta=meta,original_core_sha256=before.sha256,bound_core_sha256=after.sha256,
                bound_sha256=digest(bound),layout=layout(meta,body,image),listing=listing,static_readers=readers,
                gnu_link=linked,proof=model,refusals=controls(meta,body,image))


def run(root):
    import z3 as z
    from hepta.hia_safe_core import _solver_identity
    from hepta.hia_scalar_modules import module_packet
    require(z.get_version_string()=="4.15.4","solver build")
    native = decode(read(HERE/"controlled.json",NATIVE))
    require(native["core_sha256"]==CORE and native["checkout"]==CHECKOUT and native["controlled_child"] is True
            and native["generated_target_invoked"] is False,"controller identity")
    original = {r["name"]:r for r in tests(capture(),module_packet)}
    rows = []
    for case,r in zip(corpus(),native["records"],strict=True):
        require(r["name"]==case["name"] and r["core_status"]==case["status"]
                and r["input_sha256"]==list(map(digest,case["arguments"])),"frozen case")
        if case["status"]:
            continue
        require(original[case["module"]]["arguments"][:2]==case["arguments"][:2],"production framing")
        rows.append(audit_case(case,*(bytes.fromhex(r[k+"_hex"]) for k in ("bound","packet","image"))))
    require([r["meta"]["name"] for r in rows]==list(INPUTS),"all successes")
    checkout(root)
    return dict(schema="hia.external.link-start.proof.v1",checkout=CHECKOUT,controlled_sha256=NATIVE,
                records=rows,solver=_solver_identity(z),generated_target_invoked=False,loaded_target=False,
                hardware_exit_observed=False,loader_or_kernel_proved=False,production_authority=False,
                controller_universally_proved=False,argv_supported=False,
                scripts={k:digest(read(HERE/k)) for k in ("start_model.py","start_structure.py","audit_start.py")},
                static_tools={k:digest(Path("/usr/bin",k).read_bytes()) for k in ("ld","objdump","readelf")})


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--checkout",type=Path,required=True)
    cli.add_argument("--solver-dir",type=Path)
    cli.add_argument("--elf-dir",type=Path)
    sys.stdout.buffer.write(bundle(run(setup(cli.parse_args()))))

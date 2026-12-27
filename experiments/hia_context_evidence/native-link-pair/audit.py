"""GNU static-byte comparison and independent symbolic evaluation of each exact HIA payload."""
from argparse import ArgumentParser
from io import BytesIO
import json
from pathlib import Path
import re
import subprocess
from struct import unpack_from
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from run import CHECKOUT,CORE,checkout,setup
from cases import PAIRS,bundle,capture,digest,read,require,tests,unique
from structure import resolve,split


def gnu(packet,meta,text):
    from elftools.elf.elffile import ELFFile
    app,lib = split(packet)
    with TemporaryDirectory(dir=HERE) as d:
        (Path(d)/"app.o").write_bytes(app)
        (Path(d)/"lib.o").write_bytes(lib)
        def command(*args):
            p = subprocess.run(args,cwd=d,text=True,env={"PATH":"/usr/bin:/bin","LC_ALL":"C"},
                               check=True,capture_output=True,timeout=8)
            require(not p.stderr,"unexpected GNU diagnostic")
            return p.stdout
        before = command("/usr/bin/readelf","-Wr","app.o")
        command("/usr/bin/ld","-shared","--build-id=none","-z","defs","-z","noexecstack",
                "-o","image.so","app.o","lib.o")
        after = command("/usr/bin/readelf","-Wr","image.so")
        listing = command("/usr/bin/objdump","-d","-w","-z","-M","intel","image.so")
        raw = (Path(d)/"image.so").read_bytes()
    rows = [line.split() for line in before.splitlines() if "R_X86_64" in line]
    for row,r in zip(rows,meta["cross_calls"],strict=True):
        require(int(row[0],16)==r["offset"] and int(row[1],16)==(4<<32)|4 and row[2]=="R_X86_64_PLT32"
                and int(row[3],16)==0 and row[4:]==[r["symbol"],"-","4"],"GNU relocation inventory")
    elf = ELFFile(BytesIO(raw))
    require(elf.header.e_type=="ET_DYN" and elf.header.e_machine=="EM_X86_64","GNU ELF")
    body = elf.get_section_by_name(".text")
    codebase = body["sh_addr"]
    rx, = [p for p in elf.iter_segments() if p["p_type"]=="PT_LOAD" and p["p_flags"]&1]
    stack, = [p for p in elf.iter_segments() if p["p_type"]=="PT_GNU_STACK"]
    require(rx["p_flags"]==5 and body["sh_flags"]==6 and rx["p_vaddr"]==codebase
            and rx["p_offset"]==body["sh_offset"] and rx.data()==body.data()==text
            and rx["p_memsz"]==len(text) and stack["p_flags"]&1==0,"GNU executable segment")
    require("There are no relocations in this file." in after and
            not any(s["sh_type"] in ("SHT_RELA","SHT_REL","SHT_RELR") or
                    s.name.startswith((".got",".plt",".init",".fini")) for s in elf.iter_sections())
            and not any(v.entry.d_tag=="DT_NEEDED" for v in elf.get_section_by_name(".dynamic").iter_tags()),
            "unresolved GNU dependencies")
    starts = [0,meta["objects"][0]["text_bytes"]]
    for table in (".dynsym",".symtab"):
        entries = [s for s in elf.get_section_by_name(table).iter_symbols() if s.name]
        require(not any(s["st_shndx"]=="SHN_UNDEF" for s in entries),"undefined GNU symbol")
        actual = sorted((s.name,s["st_value"]-codebase,s["st_size"],s["st_info"]["bind"]=="STB_GLOBAL")
                        for s in entries if s["st_info"]["type"]=="STT_FUNC")
        expected = sorted((s["symbol"],start+s["offset"],s["size"],not s["hidden"])
                          for start,obj in zip(starts,meta["objects"],strict=True) for s in obj["symbols"]
                          if s["section"] and (not s["hidden"] or table==".symtab"))
        require(actual==expected,"GNU function map")
    cursor,calls,widths = 0,{},[]
    for line in listing.splitlines():
        if not re.match(r"^\s*[0-9a-f]+:",line):
            continue
        address,data,asm = line.split("\t",2)
        chunk = bytes.fromhex(data)
        require(int(address[:-1],16)==codebase+cursor and chunk and chunk==text[cursor:cursor+len(chunk)],
                "GNU instruction partition")
        op = asm.split()
        if op[0]=="call":
            calls[cursor] = int(op[1],16)-codebase
        widths.append((cursor,len(chunk)))
        cursor += len(chunk)
    planned = {r["offset"]-1:r["target"] for r in meta["cross_calls"]}
    planned[meta["wrapper_call"]] = 0
    require(cursor==len(text) and calls==planned,"GNU direct call targets")
    return widths,calls,dict(image_sha256=digest(raw),listing_sha256=digest(listing.encode()),
                             relocations_sha256=digest(before.encode()),text_sha256=digest(text))


def joined(inputs,name):
    # Rebind the lone explicit alias to its one real provider for the independent full-Core oracle.
    from hepta.hia_agent_assembly import assemble_program
    _,symbol = PAIRS[name]
    app = inputs[f"fixtures/{name}.app.hepta"]
    lib = inputs[f"fixtures/{name}.lib.hepta"]
    library = assemble_program(lib)
    require(app.count(b'"function":"use"')==(2 if name=="spread" else 1)
            and lib.startswith(b"hia-asm.v1 hepta.hia.program.v8 lib\n"),"source interface")
    raw = app.replace(b'"function":"use"',b'"function":"'+symbol.encode()+b'"')+lib.split(b"\n",1)[1]
    checked = assemble_program(raw)
    d = checked.as_dict()
    require(d["exports"]==["entry"] and d["functions"][1:]==library.as_dict()["functions"]
            and d["functions"][1]["name"]==symbol,"actual provider Core")
    return checked


def manual(name,args):
    if name=="launch":
        return 42
    x = args[0]
    if name=="one":
        return (x*x+x)*x
    g = args[1]
    if name=="spread":
        return (x-g)-(g-x)+x
    b = args[2]
    if name=="weighted":
        return x*g+b
    c = args[3]
    if name=="pricing":
        return x*g+b-c+7+x
    require(name=="six","unknown formula")
    d,e = args[4:]
    return (x*g+b-c)*d+e+7-x+g-b+c+d


def vectors(n):
    if not n:
        return [[]]
    edges = [0,1,2,127,128,(1<<31)-1,1<<31,(1<<32)-1,1<<32,(1<<63)-1,1<<63,(1<<64)-1]
    values = [[x]*n for x in edges]+[[edges[(i+j)%12] for j in range(n)] for i in range(12)]
    values.extend([[int.from_bytes(bytes.fromhex(digest(f"pair-{i}-{j}".encode()))[:8],"little")
                   for j in range(n)] for i in range(40)])
    return values


def symbolic(program,name,meta,text,widths,calls):
    import z3 as z
    from hepta.hia_program_runtime import execute_program
    from hepta.hia_safe_core import ARTIFACT_OBLIGATIONS,_Theory,WIDTHS_V2,_scalar_call_profile
    from hepta.hia_safe_core_x64 import Executor
    fn,blocks,_ = _scalar_call_profile(program)
    t = _Theory(z,15000,widths=WIDTHS_V2)
    t.arguments(fn)
    require(len(t.words)==meta["arity"],"SysV arity")
    reference = t.reference(fn,blocks,None)
    binding = dict(text=text,entry=meta["entry"],calls=calls)
    machine = Executor(t,binding,t.words,None,acyclic_scalar_calls=True,selfhost_scalar_forms=True)
    require([(addr,op.size) for addr,op in machine.code.items()]==widths,"Hepta / GNU instruction boundaries")
    require(sum(op.op=="ret" for op in machine.code.values())==3 and
            not any(op.op in ("jmp","jcc","ud2") for op in machine.code.values()),"straight-line functions")
    observed = machine.run()
    require(len(observed)==1 and observed[0]["kind"]=="return","single return")
    rc,ra,rv,rm = t.merge(reference)
    mc,ma,mv,mm = t.merge(observed)
    guard = [z.UGE(machine.sp,16384),z.ULE(machine.sp,(1<<64)-16),(machine.sp & t.bv(15))==8]
    false = z.BoolVal(False,ctx=t.ctx)
    terms = [z.BoolVal(True,ctx=t.ctx),z.Or(*machine.faults,false),z.Or(*machine.abi_faults,false),
             z.Or(z.Not(rc),z.Not(mc)),z.Or(ra!=ma,z.And(z.Not(ra),rv!=mv),rm!=mm),
             mv!=manual(name,t.words),mv!=manual(name,t.words)+1]
    obligations = list(ARTIFACT_OBLIGATIONS)+[("handwritten_mod_u64_formula","unsat"),("wrong_plus_one","sat")]
    checks = []
    for (label,expect),condition in zip(obligations,terms,strict=True):
        solver = z.Solver(ctx=t.ctx)
        solver.set(timeout=10000)
        solver.add(*guard,condition)
        query = (solver.sexpr()+"\n(check-sat)\n").encode()
        answer = str(solver.check())
        t.check_time()
        require(answer==expect,label+" "+answer)
        checks.append(dict(name=label,result=answer,query_sha256=digest(query)))
    concrete = []
    for args in vectors(meta["arity"]):
        reference = execute_program(program,"entry",args,max_steps=1000,max_heap_bytes=0)
        term = z.substitute(mv,*[(var,t.bv(value)) for var,value in zip(t.words,args,strict=True)]) if args else mv
        result = z.simplify(term)
        expected = manual(name,args)%(1<<64)
        require(z.is_bv_value(result) and reference["status"]=="returned" and
                reference["values"]==[result.as_long()]==[expected],"independent sample")
        concrete.append([args,expected])
    return dict(joined_core_sha256=program.sha256,checks=checks,instructions=len(widths),
                machine_steps=machine.steps,minimum_stack_offset=machine.minimum_stack_offset,
                vm_cases=len(concrete),vm_transcript_sha256=digest(bundle(concrete)))


def audit(raw):
    import z3 as z
    from hepta.hia_safe_core import _solver_identity
    from hepta.hia_scalar_modules import module_packet
    require(z.get_version_string()=="4.15.4","solver version")
    inputs = capture()
    controlled = json.loads(raw,object_pairs_hook=unique)
    require(controlled["controller"]["core_sha256"]==CORE and controlled["controlled_official_child"] is True
            and controlled["checkout"]==CHECKOUT and controlled["generated_target_invoked"] is False,"scope")
    results = []
    for c,row in zip(tests(inputs,module_packet),controlled["records"],strict=True):
        name = c["name"]
        require(row["name"]==name and c["status"]==row["core_status"]
                and row["inputs_sha256"]==list(map(digest,c["arguments"])),"frozen inputs")
        if c["status"]:
            require(row["output_unchanged"] and "packet_hex" not in row and "image_hex" not in row,"refusal")
            continue
        packet,image = bytes.fromhex(row["packet_hex"]),bytes.fromhex(row["image_hex"])
        meta,text = resolve(name,packet,image)
        widths,calls,gnu_receipt = gnu(packet,meta,text)
        program = joined(inputs,name)
        proof = symbolic(program,name,meta,text,widths,calls)
        results.append(dict(**meta,gnu=gnu_receipt,proof=proof))
    require([r["name"] for r in results]==list(PAIRS),"complete successful set")
    return dict(schema="hia.external.typed-pair.audit.v1",records=results,checkout=CHECKOUT,
                solver=_solver_identity(z),controlled_sha256=digest(raw),generated_target_invoked=False,
                production_artifact_profile=False,models_start_at_sysv_wrapper=True,
                scripts={f:digest(read(HERE/f)) for f in ("structure.py","audit.py")},
                toolchain={f:digest(Path("/usr/bin",f).read_bytes()) for f in ("ld","objdump","readelf")})


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--checkout",required=True,type=Path)
    cli.add_argument("--elf-dir",type=Path)
    cli.add_argument("--solver-dir",type=Path)
    root = setup(cli.parse_args())
    result = audit(read(HERE/"controlled.json","fa287a6d781bfe6b2c3108abdebb7e2869c175e5bf38be6659ab1a883e6eb11f"))
    checkout(root)
    sys.stdout.buffer.write(bundle(result))

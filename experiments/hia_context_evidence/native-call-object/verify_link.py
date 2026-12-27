"""Static link and symbolic review only. Generated images never enter a loader."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
from struct import pack,unpack_from
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from binding import bundle,digest,read,require,unique
from elf_check import inspect_elf
from fixtures import capture,fixed
from run import CHECKOUT,CORE,SHARED,checkout,setup

OBJECTS = {"pricing":"f355dc6d0cff28d0ae3d42ced520d37c8d9a6b65b6bb9f094aa35fcc0a9eba1b",
           "cascade":"0e888bdae0b2455da18d680a5938b87d0dbdec1abea05d3327c62e500466b846",
           "dispatch":"ebe573e571278a3a12f37a5234c5d147d289c00f9df9d44646da411d512d96bf",
           "six":"c3d4709191e22813c382492e66409d9c4e3d62f2d32da6ccc7c9b85860e46243",
           "plain":"641fc809232f913b28a1f595a98bf79f03e7ec813ecc1d291be8dd55649042a4"}


def link_checked(obj,functions,links,expected):
    from elftools.elf.elffile import ELFFile
    # Always use the same basename. LD retains that basename in its local STT_FILE record.
    with TemporaryDirectory(dir=HERE) as d:
        (Path(d)/"unit.o").write_bytes(obj)
        def run(*args):
            p = subprocess.run(args,cwd=d,text=True,env={"PATH":"/usr/bin:/bin","LC_ALL":"C"},
                               check=True,capture_output=True,timeout=8)
            require(not p.stderr,"unexpected tool diagnostic")
            return p.stdout
        before = run("/usr/bin/readelf","-Wr","unit.o")
        fields = [line.split() for line in before.splitlines() if "R_X86_64" in line]
        for parts,rel in zip(fields,links,strict=True):
            require(int(parts[0],16)==rel["offset"] and int(parts[1],16)==(rel["symbol_index"]<<32)|4
                    and parts[2]=="R_X86_64_PLT32" and int(parts[3],16)==rel["target_offset"]
                    and parts[4:]==[rel["target"],"-","4"],"GNU relocation record")
        run("/usr/bin/ld","-shared","--build-id=none","-z","defs","-z","noexecstack",
            "-o","image.so","unit.o")
        after = run("/usr/bin/readelf","-Wr","image.so")
        require("There are no relocations in this file." in after,"unresolved relocation")
        linked = (Path(d)/"image.so").read_bytes()
        asm = run("/usr/bin/objdump","-d","-w","-M","intel","image.so")
    elf = ELFFile(BytesIO(linked))
    require(elf.elfclass==64 and elf.little_endian and elf.header.e_type=="ET_DYN"
            and elf.header.e_machine=="EM_X86_64","linked ELF")
    text = elf.get_section_by_name(".text")
    addr = text["sh_addr"]
    code = text.data()
    rx, = [p for p in elf.iter_segments() if p["p_type"]=="PT_LOAD" and p["p_flags"]&1]
    stack, = [p for p in elf.iter_segments() if p["p_type"]=="PT_GNU_STACK"]
    require(text["sh_flags"]==6 and rx["p_flags"]==5 and stack["p_flags"]&1==0 and
            rx["p_vaddr"]==addr and rx["p_offset"]==text["sh_offset"] and
            rx.data()==code==expected and rx["p_memsz"]==len(code),"resolved RX bytes")
    require(not any(s["sh_type"] in ("SHT_RELA","SHT_REL","SHT_RELR") or
                    s.name.startswith((".plt",".got",".init",".fini")) for s in elf.iter_sections()),
            "unexpected dynamic mechanism")
    require(not any(tag.entry.d_tag=="DT_NEEDED" for tag in elf.get_section_by_name(".dynamic").iter_tags()),
            "dependency")
    for table in (".symtab",".dynsym"):
        symbols = [s for s in elf.get_section_by_name(table).iter_symbols() if s.name]
        require(not any(s["st_shndx"]=="SHN_UNDEF" for s in symbols),"undefined symbol")
        expected_entries = sorted((f["name"],addr+f["offset"],f["size"],"STB_GLOBAL" if f["global"] else "STB_LOCAL",
                                   "STV_DEFAULT" if f["global"] else "STV_HIDDEN") for f in functions
                                   if table==".symtab" or f["global"])
        actual = sorted((s.name,s["st_value"],s["st_size"],s["st_info"]["bind"],s["st_other"]["visibility"])
                        for s in symbols if s["st_info"]["type"]=="STT_FUNC")
        require(actual==expected_entries,"function binding")
    pc,gnu_calls,listing = 0,{},[]
    for line in asm.splitlines():
        if not re.match(r"^\s*[0-9a-f]+:",line):
            continue
        loc,raw,ins = line.split("\t",2)
        data = bytes.fromhex(raw)
        require(int(loc.strip()[:-1],16)==addr+pc and data==code[pc:pc+len(data)] and data,
                "GNU disassembly partition")
        ins = " ".join(ins.split())
        if ins.startswith("call "):
            gnu_calls[pc] = int(ins.split()[1],16)-addr
        listing.append([pc,len(data),ins])
        pc += len(data)
    require(pc==len(code) and gnu_calls=={r["offset"]-1:r["target_offset"] for r in links},
            "GNU call destinations")
    return code,dict(image_sha256=digest(linked),image_bytes=len(linked),text_sha256=digest(code),
                     linked_text_hex=code.hex(),text_vaddr=addr,instructions=listing,
                     object_readelf=before,linked_readelf=after)


def reference(module,entry):
    """Preserve exact reachable function bodies for Hepta's single-entry reference evaluator."""
    from hepta.hia_program import verify_program
    from hepta.hia_safe_core import _scalar_call_profile
    doc = module.as_dict()
    by_name = {f["name"]:f for f in doc["functions"]}
    names = set()
    def visit(name):
        if name in names:
            return
        names.add(name)
        for op in by_name[name]["blocks"][0]["ops"]:
            if op["op"]=="call":
                visit(op["attrs"]["function"])
    require(entry in doc["exports"],"unknown public entry")
    visit(entry)
    reachable = [f for f in doc["functions"] if f["name"] in names]
    view = verify_program({**doc,"exports":[entry],"functions":reachable})
    require(view.as_dict()["functions"]==reachable,"reachable Core bodies")
    if len(reachable)==1:
        f, = reachable
        return view,f,{f["entry"]:f["blocks"][0]},sorted(names)
    f,blocks,_ = _scalar_call_profile(view)
    return view,f,blocks,sorted(names)


def vectors(arity):
    edges = [0,1,2,127,128,(1<<31)-1,1<<31,(1<<32)-1,1<<32,(1<<63)-1,1<<63,(1<<64)-1]
    result = [[k]*arity for k in edges]
    result.extend([[edges[(i+j)%len(edges)] for j in range(arity)] for i in range(len(edges))])
    for i in range(40):
        result.append([int.from_bytes(sha256(f"call-test-{i}-{j}".encode()).digest()[:8],"little")
                       for j in range(arity)])
    return result


def symbolic(module,code,records,links,listing,entry,*,negative=None):
    import z3 as z
    from hepta.hia_program_runtime import execute_program
    from hepta.hia_safe_core import ARTIFACT_OBLIGATIONS,_Theory,WIDTHS_V2
    from hepta.hia_safe_core_x64 import Executor
    view,fn,blocks,names = reference(module,entry["name"])
    t = _Theory(z,15000,widths=WIDTHS_V2)
    t.arguments(fn)
    reference_outcomes = t.reference(fn,blocks,None)
    binding = dict(text=code,entry=entry["offset"],calls={r["offset"]-1:r["target_offset"] for r in links})
    machine = Executor(t,binding,t.words,None,acyclic_scalar_calls=True)
    require([(p,op.size) for p,op in machine.code.items()]==[(p,w) for p,w,_ in listing],
            "official decoder and objdump disagree")
    outcomes = machine.run()
    require(len(outcomes)==1 and outcomes[0]["kind"]=="return","single return")
    rc,ra,rv,rm = t.merge(reference_outcomes)
    mc,ma,mv,mm = t.merge(outcomes)
    guard = [z.UGE(machine.sp,16384),z.ULE(machine.sp,(1<<64)-16),(machine.sp & t.bv(15))==8]
    false = z.BoolVal(False,ctx=t.ctx)
    tests = [z.BoolVal(True,ctx=t.ctx),z.Or(*machine.faults,false),z.Or(*machine.abi_faults,false),
             z.Or(z.Not(rc),z.Not(mc)),z.Or(ra!=ma,z.And(z.Not(ra),rv!=mv),rm!=mm)]
    checks = []
    for j,((label,expect),condition) in enumerate(zip(ARTIFACT_OBLIGATIONS,tests,strict=True)):
        if negative is not None and j!=negative:
            continue
        s = z.Solver(ctx=t.ctx)
        s.set(timeout=10000)
        s.add(*guard,condition)
        query = (s.sexpr()+"\n(check-sat)\n").encode()
        answer = str(s.check())
        t.check_time()
        require(answer==("sat" if negative is not None else expect),label)
        record = dict(name=label,result=answer,query_sha256=digest(query))
        if negative is not None:
            model = s.model()
            evaluate = lambda v:model.eval(v,model_completion=True).as_long()
            record["arguments"] = [evaluate(v) for v in t.words]
            record["source_u64"],record["machine_u64"] = evaluate(rv),evaluate(mv)
            return record
        checks.append(record)
    # The original multi-export module is interpreted independently of the reachable view.
    samples = vectors(len(t.words))
    transcript = sha256()
    for args in samples:
        actual = execute_program(module,entry["name"],args,max_steps=1000,max_heap_bytes=0)
        result = z.simplify(z.substitute(mv,*[(w,t.bv(x)) for w,x in zip(t.words,args,strict=True)]))
        require(z.is_bv_value(result) and actual["status"]=="returned"
                and actual["values"]==[result.as_long()],"original Core VM vs linked text")
        transcript.update(bundle([args,actual["values"][0]]))
    return dict(entry=entry["name"],reachable=names,reference_view_sha256=view.sha256,
                original_module_sha256=module.sha256,checks=checks,vm_cases=len(samples),
                vm_results_sha256=transcript.hexdigest(),machine_steps=machine.steps,
                minimum_stack_offset=machine.minimum_stack_offset)


def negative_controls(obj,items,code,functions,links,listing,module):
    # Unlinked data edits must fail prelink binding. Never pass any mutation to GNU ld.
    table = unpack_from("<Q",obj,40)[0]
    pos = unpack_from("<Q",obj,table+128+24)[0]
    errors = []
    for label,offset,data in (("wrong_place",pos,pack("<Q",6)),("wrong_type",pos+8,pack("<I",2)),
            ("wrong_symbol",pos+12,pack("<I",2)),("wrong_addend",pos+16,pack("<q",0)),
            ("nonempty_operand",64+5,b"\x01"),("wrong_opcode",64+4,b"\xe9")):
        altered = obj[:offset]+data+obj[offset+len(data):]
        require(altered!=obj,"unchanged mutation")
        try:
            inspect_elf(altered,items)
        except ValueError as error:
            errors.append(dict(case=label,refused=str(error)))
        else:
            raise ValueError("negative control admitted")
    # Separate arithmetic and ABI model controls, on private byte copies only.
    first = functions[0]
    destination = next(f["offset"] for f in functions if f["name"]=="identity")
    edited = code[:5]+pack("<i",destination-9)+code[9:]
    retargeted = [{**links[0],"target_offset":destination},*links[1:]]
    wrong_target = symbolic(module,edited,functions,retargeted,listing,first,negative=4)
    misaligned = bytearray(code)
    misaligned[3] = misaligned[12] = 16
    bad_alignment = symbolic(module,bytes(misaligned),functions,links,listing,first,negative=2)
    return dict(prelink=errors,postlink_different_target=wrong_target,postlink_bad_alignment=bad_alignment)


def verify(report):
    import z3 as z
    from hepta.hia_safe_core import _solver_identity
    require(z.get_version_string()=="4.15.4" and report["controller"]["core_sha256"]==CORE
            and report["controller"]["artifact_sha256"]==SHARED and report["checkout"]==CHECKOUT and
            report["generated_target_invoked"] is False,"controller record")
    aggregate,negative = [],None
    for case,row in zip(fixed(capture()),report["records"],strict=True):
        require(row["name"]==case["name"] and row["core_status"]==case["expected"]
                and row["frame_sha256"]==digest(case["inputs"][0]),"case")
        if row["core_status"]:
            require("object_hex" not in row and row["output_unchanged"],"rejected output")
            continue
        obj = bytes.fromhex(row["object_hex"])
        require(digest(obj)==row["object_sha256"]==OBJECTS[case["name"]]
                and row["core_sha256"]==case["module"].sha256,"unreviewed object")
        _,functions,links,expected = inspect_elf(obj,case["items"])
        require(links==row["relocations"] and functions==row["functions"],"independent symbol review")
        code,composed = link_checked(obj,functions,links,expected)
        entries = [symbolic(case["module"],code,functions,links,composed["instructions"],f)
                   for f in functions if f["global"]]
        require(set().union(*(set(entry["reachable"]) for entry in entries))=={f["name"] for f in functions},
                "unreached procedure")
        if row["name"]=="dispatch":
            negative = negative_controls(obj,case["items"],code,functions,links,composed["instructions"],case["module"])
        aggregate.append(dict(name=case["name"],object_sha256=digest(obj),relocations=links,
                              linked=composed,proofs=entries))
    require(len(aggregate)==5 and negative and len(negative["prelink"])==6,"scope")
    return dict(schema="hia.external.local-call-link-review.v1",cases=aggregate,controls=negative,
                solver=_solver_identity(z),checkout=CHECKOUT,checker_sha256=digest(read(Path(__file__))),
                generated_target_invoked=False,production_artifact_profile=False,whole_loop_smt_proved=False,
                tools={name:digest(Path("/usr/bin",name).read_bytes()) for name in ("ld","objdump","readelf")})


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--checkout",type=Path,required=True)
    cli.add_argument("--emulator-dir",type=Path)
    cli.add_argument("--solver-dir",type=Path)
    args = cli.parse_args()
    root = setup(args)
    retained = read(HERE/"controlled.json")
    report = verify(json.loads(retained,object_pairs_hook=unique))
    report["controlled_sha256"] = digest(retained)
    checkout(root)
    sys.stdout.buffer.write(bundle(report))

"""Explicit six-case phase timing diagnostic; no compiler body/default/gate is changed."""
import argparse,gzip,hashlib,io,json,os,re,signal,stat,struct,sys,time,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).absolute().parent))
import run_opcode_source as c
import opcode_process_owner as own
import original_outer as outer
import wrapper_profile as p
import wrapper_probe_harness as harness
import wrapper_support as w
START_NS=time.monotonic_ns()
SOURCE_ASSEMBLY="tools/hia_core_edit_import_assembly.S"
SOURCE_PACKER="examples/hia_bootstrap/seed_backend_assembly_packer.hepta"
CALL_NAMES=("syntax_call_hole","core_call_hole","canonical_call_hole","presentation_images_hole")
INSTRUCTIONS=(b"\xe8",b"\xe8",b"\xe8",b"\x48\x8d\x05")

def timeout(signum,frame):
    signal.signal(signal.SIGTERM,signal.SIG_IGN);signal.signal(signal.SIGALRM,signal.SIG_IGN)
    raise TimeoutError("same diagnostic180 shared work deadline")

def main():
    ap=argparse.ArgumentParser()
    for name in ("source","inputs","output"):ap.add_argument("--"+name,type=Path,required=True)
    ap.add_argument("--construction",type=Path)
    ap.add_argument("--mode",choices=("construct","diagnose"),required=True)
    ap.add_argument("--self-sha256",required=True);ap.add_argument("--owner-sha256",required=True)
    ap.add_argument("--deadline-ns",required=True)
    a=ap.parse_args();c.need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,"LinuxPython-I-B")
    deadline_ns=int(a.deadline_ns);deadline=deadline_ns/1e9
    c.need(0<deadline_ns-START_NS<=180_000_000_000,"same native180 shared budget")
    c.DEADLINE=deadline;own.START_NS=START_NS;own.START=START_NS/1e9;own.DEADLINE_NS=deadline_ns;own.DEADLINE=deadline
    os.environ["LC_ALL"]="C";os.environ["LANG"]="C"
    signal.signal(signal.SIGTERM,timeout);signal.signal(signal.SIGALRM,timeout)
    signal.setitimer(signal.ITIMER_REAL,max(.001,deadline-time.monotonic()))
    source=a.source.absolute();inputs=a.inputs.absolute();out=a.output.absolute();out.mkdir(mode=0o700)
    physical={};owners={};calls=[];members=[];tool_rows=[]
    report={"schema":"hepta.qualification-assembly-explicit-phase-diagnostic.v1","passed":False,"mode":a.mode,
            "default_changed":False,"original_cold_qualified":False,"original_native_qualification_inherited":False,
            "original_failures_retained":True,"work_seconds":180,"per_native_call_seconds":20,"cleanup_seconds":3,
            "assembler_tool_seconds":10,"native_calls":calls,"assembler_commands":tool_rows}
    take=lambda path,expected=None,maximum=64<<20:w.held_take(path,physical,expected,maximum)
    def keep(z,name,raw):
        if not isinstance(raw,bytes):raw=c.encoded(raw)
        c.check();zi=zipfile.ZipInfo(name);zi.external_attr=0o100600<<16;zi.compress_type=zipfile.ZIP_DEFLATED
        z.writestr(zi,raw);members.append({"path":name,**c.pin(raw)});c.check()
    def invoke(z,label,image,stdin,argv):
        c.check();key=str(image)
        if key not in owners:owners[key]=own.Owner(image)
        stdout,stderr,row=owners[key].call(stdin,argv=argv)
        ordinal=len(calls);row.update(label=label,ordinal=ordinal,image=c.pin(owners[key].before[0]),argv_hex=[v.hex() for v in argv])
        prefix="call-"+str(ordinal).rjust(3,"0")+"-"+label
        keep(z,prefix+".stdin",stdin);keep(z,prefix+".stdout",stdout)
        keep(z,prefix+".stderr",stderr);keep(z,prefix+".owner.json",row);calls.append(row)
        c.need(row["error"] is None and row["cleanup_error"] is None and row["streams_complete"]
               and not row["timed_out"] and row["leader_reaped"] and row["owned_group_absent"]
               and row["cleanup_seconds"]<=3,"actual owned diagnostic child incomplete")
        c.need(row["work_ended_monotonic_ns"] is not None
               and int(row["work_ended_monotonic_ns"])<=int(row["work_deadline_monotonic_ns"]),
               "actual child exceeded its original20/shared180 deadline")
        c.check();return stdout,stderr,row
    def tool(label,argv):
        c.check();limit=min(deadline,time.monotonic()+10)
        row=outer.run(argv,out,"tool-"+label,limit)
        row["name"]=label;row["original_tool_budget_seconds"]=10;tool_rows.append(row)
        c.check()
        for stream in ("stdout","stderr"):take(out/("tool-"+label+"."+stream),row[stream])
        return (out/("tool-"+label+".stdout")).read_bytes()
    def assemble(label,raw,holes):
        text=w.publish(out,label+".S",raw)
        obj=out/(label+".o");flat=out/(label+".flat")
        tool(label+"-as",["/usr/bin/as","--64","-o",str(obj),str(text)])
        take(obj)
        header=tool(label+"-readelf",["/usr/bin/readelf","-W","-h","-r",str(obj)]).decode("ascii")
        c.need("ELF64" in header and "Advanced Micro Devices X86-64" in header
               and "REL (Relocatable file)" in header and "There are no relocations in this file." in header,
               "exact ELF64 x86-64 relocatable object with no unresolved relocation")
        names={}
        table=tool(label+"-nm",["/usr/bin/nm","--target=elf64-x86-64","--defined-only","--format=posix",str(obj)]).decode("ascii")
        for line in table.splitlines():
            fields=line.split()
            c.need(len(fields) in (3,4) and re.fullmatch(r"[0-9a-fA-F]+",fields[2]),"complete nm object row")
            name,kind,address=fields[:3]
            c.need(name not in names,"unique assembler symbol")
            names[name]=(kind,int(address,16))
        c.need(names.get("_start")==("T",0),"entry is exact start of .text")
        offsets=[]
        for name in holes:
            c.need(name in names and names[name][0] in ("t","T"),"actual named code relocation")
            offsets.append(names[name][1])
        tool(label+"-objcopy",["/usr/bin/objcopy","-O","binary","--only-section=.text",str(obj),str(flat)])
        raw_flat=take(flat)
        c.need(raw_flat and len(raw_flat)<1<<20,"bounded actual GNU assembly bytes")
        for offset in offsets:c.need(0<offset<=len(raw_flat)-4 and raw_flat[offset:offset+4]==bytes(4),"actual zero relocation slot")
        return raw_flat,tuple(offsets)
    try:
        selfraw=take(Path(__file__).absolute());c.need(c.pin(selfraw)["sha256"]==a.self_sha256,"native diagnostic script fullpin")
        ownerraw=take(Path(own.__file__).absolute());c.need(c.pin(ownerraw)["sha256"]==a.owner_sha256,"original native Owner fullpin")
        for module,expected in ((c,{"bytes":12517,"sha256":"c2d66eac2308d68a80bf42d769047e39d581363231a67016bd69288f567d2fd4"}),
          (p,{"bytes":10418,"sha256":"1f552ec220f47ffcead49ba94bb97c2a43227e63df56066f7da5ac468f1a1a12"}),
          (outer,{"bytes":7157,"sha256":"6cb4eafd34aebf1a9c529d327f075bdb749d4a633a0a9ef69b585216f6d83624"})):
            take(Path(module.__file__).absolute(),expected)
        for module in (w,harness):take(Path(module.__file__).absolute())
        rows,identity=c.authority(source);before=c.snapshot(source,rows)
        c.save(out,"source-before.json.gz",gzip.compress(c.encoded(before),mtime=0))
        restoration_raw=take(inputs/"report.json");restoration=w.strict(restoration_raw)
        c.need(restoration["passed"] and restoration["source_identity"]==identity
               and restoration["full_original_members"]==80 and restoration["case_count"]==170
               and restoration["case_members"]==1191 and restoration["selected_cases"]==list(w.SELECTED)
               and not (inputs/"failure.json").exists(),"actual complete diagnostic input restoration")
        original=take(inputs/"target.elf",w.TARGET)
        report.update(source_identity=identity,restoration_report=c.pin(restoration_raw),original_image=w.TARGET)
        with zipfile.ZipFile(out/"native-exchanges.zip","x",compression=zipfile.ZIP_DEFLATED,compresslevel=3) as z:
            if a.mode=="construct":
                sys.path.insert(0,str(source))
                from tools.generate_hia_native_filter import elf_header,read_adapter_binding,verify_adapter
                original_assembly=take(source/SOURCE_ASSEMBLY,{"bytes":p.ORIGINAL[0],"sha256":p.ORIGINAL[1]})
                packer=take(source/SOURCE_PACKER)
                binding=read_adapter_binding(packer.decode(),original_assembly,calls=4)
                header=elf_header();c.need(len(header)==176,"original ELF envelope")
                size=binding[1];original_code=original[len(header)+size:]
                entries=tuple(hole+4+struct.unpack_from("<i",original,len(header)+hole)[0]-size for hole in binding[2])
                c.need(entries==(0,117264,402405,462307) and len(original_code)==1168048,"actual original four section offsets")
                verify_adapter(original,original_code,binding,entries=entries,instructions=INSTRUCTIONS)
                ends=(*entries[1:],len(original_code));parts=[original_code[a:b] for a,b in zip(entries,ends)]
                offsets=struct.unpack_from("<6Q",parts[3])
                c.need(offsets[0]==48 and tuple(sorted(set(offsets)))==offsets and offsets[-1]<len(parts[3]),"original six-part linked header")
                inner_ends=(*offsets[1:],len(parts[3]))
                nine=parts[:3]+[parts[3][a:b] for a,b in zip(offsets,inner_ends)]
                c.need([c.pin(raw) for raw in nine]==p.ORIGINAL_SECTIONS,"all nine original HIA bodies remain exact")
                for i,raw in enumerate(nine):keep(z,"original-body-"+str(i)+".flat",raw)
                def image(stub,holes,code):
                    length=len(header)+len(stub)+len(code);h=bytearray(header)
                    struct.pack_into("<2Q",h,96,length,length);patched=bytearray(stub)
                    for hole,entry,instruction in zip(holes,entries,INSTRUCTIONS,strict=True):
                        c.need(stub[hole-len(instruction):hole]==instruction,"original relocation instruction")
                        struct.pack_into("<i",patched,hole,len(stub)+entry-hole-4)
                    value=bytes(h)+bytes(patched)+code
                    verify_adapter(value,code,(hashlib.sha256(stub).digest(),len(stub),holes),
                                   entries=entries,instructions=INSTRUCTIONS)
                    return value
                stub,holes=assemble("baseline",original_assembly,CALL_NAMES)
                c.need(holes==binding[2] and len(stub)==binding[1] and hashlib.sha256(stub).digest()==binding[0],
                       "actual original adapter source and admitted packer binding")
                baseline=image(stub,holes,original_code)
                c.need(baseline==original,"entire1172649 original baseline was actually rebuilt")
                baseline_path=w.publish(out,"baseline.elf",baseline,0o500)
                diagnostic_source=p.source(original_assembly)
                c.need(take(Path(__file__).absolute().parent/"diagnostic-wrapper.S",
                            {"bytes":p.CANDIDATE[0],"sha256":p.CANDIDATE[1]})==diagnostic_source,
                       "full authored diagnostic source equals frozen source")
                diagnostic_stub,diagnostic_holes=assemble("diagnostic",diagnostic_source,CALL_NAMES)
                diagnostic=image(diagnostic_stub,diagnostic_holes,original_code)
                diagnostic_path=w.publish(out,"diagnostic.elf",diagnostic,0o500)
                c.need(diagnostic[len(header)+len(diagnostic_stub):]==original_code,"all original HIA body bytes unchanged")
                checks=[]
                for ordinal in (0,11):
                    harness_source=harness.source(ordinal)
                    body,noholes=assemble("probe-"+str(ordinal),harness_source,())
                    c.need(noholes==(),"probe has no original image relocations")
                    h=bytearray(header);struct.pack_into("<2Q",h,96,len(h)+len(body),len(h)+len(body))
                    probe_path=w.publish(out,"probe-"+str(ordinal)+".elf",bytes(h)+body,0o500)
                    stdout,stderr,row=invoke(z,"probe-"+str(ordinal),probe_path,b"",(b"child",))
                    c.need(row["return_code"]==0 and not stderr,"actual standalone probe control")
                    checks.append(harness.validate(stdout,ordinal))
                c.need(len(tool_rows)==16 and len(calls)==2,"exact sixteen10s tools and two20s real probe controls")
                report.update(products={"baseline":c.pin(baseline),"diagnostic":c.pin(diagnostic)},
                  whole_original_baseline_exact=True,original_nine_sections=[c.pin(v) for v in nine],
                  all_nine_bodies_unchanged=True,original_stub_bytes=len(stub),diagnostic_stub_bytes=len(diagnostic_stub),
                  original_holes=list(holes),diagnostic_holes=list(diagnostic_holes),
                  diagnostic_source=c.pin(diagnostic_source),probe_controls=checks,
                  private_page_bytes=4096,additional_initial_stack_bytes=16,native_body_recompilations=0)
            else:
                c.need(a.construction is not None,"complete actual construct required")
                construction=a.construction.absolute();built_raw=take(construction/"report.json");built=w.strict(built_raw)
                c.need(built["passed"] and built["mode"]=="construct" and built["source_identity"]==identity
                       and built["whole_original_baseline_exact"] and built["all_nine_bodies_unchanged"]
                       and len(built["probe_controls"])==2 and not (construction/"failure.json").exists(),
                       "actual diagnostic construction and both real probe controls")
                images={name:construction/(name+".elf") for name in ("baseline","diagnostic")}
                for name,path in images.items():take(path,built["products"][name])
                case_raw=take(inputs/"original-cases.zip",w.CASES)
                cases,case_inventory=w.zip_cases(case_raw,restoration["case_index"])
                results=[]
                for case,stdin,wanted_out,wanted_err,argv in cases:
                    if case["ordinal"] not in w.SELECTED:continue
                    c.check();ordinal=case["ordinal"]
                    baseline_out,baseline_err,baseline_row=invoke(z,"baseline-"+str(ordinal),images["baseline"],stdin,argv)
                    c.need(baseline_row["return_code"]==case["exit_code"] and baseline_out==wanted_out and baseline_err==wanted_err,
                           "complete actual baseline stdout/stderr/exit equals original signed case")
                    diagnostic_out,diagnostic_err,diagnostic_row=invoke(z,"diagnostic-"+str(ordinal),images["diagnostic"],stdin,argv)
                    c.need(diagnostic_row["return_code"]==case["exit_code"] and diagnostic_out==wanted_out,
                           "complete diagnostic stdout/exit equals original signed case")
                    decoded=p.decode_frame(diagnostic_err,wanted_err,case["exit_code"],argv)
                    keep(z,"case-"+str(ordinal)+".diagnostic-frame.json",decoded)
                    results.append({"original_case":ordinal,"original_record":case["record"],"stdin":c.pin(stdin),
                       "original_stdout":c.pin(wanted_out),"original_stderr":c.pin(wanted_err),"original_exit":case["exit_code"],
                       "argv_hex":[v.hex() for v in argv],"baseline_owner_ordinal":baseline_row["ordinal"],
                       "diagnostic_owner_ordinal":diagnostic_row["ordinal"],"instrumented_fixture_only":True,
                       "full_original_stdout_exit_equal":True,"full_original_stderr_prefix_equal":True,
                       "diagnostic_stderr_suffix_bytes":832,"stage_diagnostics":decoded})
                c.need(len(calls)==12 and [r["original_case"] for r in results]==list(w.SELECTED),"exact original6 cases once per arm")
                report.update(products=built["products"],construction_report=c.pin(built_raw),cases=results,
                   complete_original_cases_read=170,complete_case_members_read=1191,actual_case_calls=12,
                   whole_original_stderr_equal=False,diagnostic_prefix_relation_only=True,
                   wall_or_CPU_speedup_claimed=False,statistical_claim=False,adoption_claim=False)
        for owner in owners.values():owner.close()
        owners.clear()
        with zipfile.ZipFile(out/"native-exchanges.zip") as z:
            c.need(z.namelist()==[r["path"] for r in members],"entire new exchange inventory")
            for row in members:c.check();c.need(c.pin(z.read(row["path"]))=={k:row[k] for k in ("bytes","sha256")},"complete actual new exchange")
        rows_after,identity_after=c.authority(source);after=c.snapshot(source,rows_after)
        c.need(rows_after==rows and identity_after==identity and after==before,"entire8591 physical/Git/mode source beforeafter")
        c.save(out,"source-after.json.gz",gzip.compress(c.encoded(after),mtime=0))
        w.reread(physical);archive=take(out/"native-exchanges.zip",maximum=128<<20)
        report.update(passed=True,status="EXPLICIT_DIAGNOSTIC_FIXTURE_PASS_NOT_ORIGINAL_NATIVE_QUALIFICATION",
          source_before_after_equal=True,source_files=8591,source_bytes=562972600,
          raw_exchange_archive=c.pin(archive),raw_exchange_members=members,
          complete_inputs={name:c.pin(value[0]) for name,value in physical.items()},
          elapsed_seconds=(time.monotonic_ns()-START_NS)/1e9)
        c.check();rp=c.save(out,"report.json",report);c.check()
        print("WRAPPER_DIAGNOSTIC_PHASE_PASS "+json.dumps({"mode":a.mode,"passed":True,"report":rp,
            "calls":len(calls),"tools":len(tool_rows),"products":report["products"],
            "seconds":(time.monotonic_ns()-START_NS)/1e9}),flush=True);c.check()
    except BaseException as error:
        signal.setitimer(signal.ITIMER_REAL,0)
        for owner in owners.values():
            if owner.fd>=0:
                try:owner.close()
                except BaseException as close_error:report.setdefault("owner_close_errors",[]).append(str(close_error))
        w.hold(out,report,error);raise
    finally:signal.setitimer(signal.ITIMER_REAL,0)

if __name__=="__main__":main()

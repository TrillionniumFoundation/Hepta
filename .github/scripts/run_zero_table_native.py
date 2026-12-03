"""Rebuild exact Core/canonical zero-table variants and compare every original170 case."""
from __future__ import annotations
import argparse,base64,gzip,hashlib,io,json,os,signal,stat,struct,sys,time,traceback,zipfile
from pathlib import Path
START_NS=time.monotonic_ns();START=START_NS/1e9;DEADLINE_NS=START_NS+180_000_000_000;DEADLINE=DEADLINE_NS/1e9
sys.path.insert(0,str(Path(__file__).absolute().parent))
import run_opcode_source as c
import opcode_process_owner as own
import zero_table_support as w
c.DEADLINE=DEADLINE;own.START_NS=START_NS;own.START=START;own.DEADLINE_NS=DEADLINE_NS;own.DEADLINE=DEADLINE
BASELINES={"core":{"bytes":464026,"sha256":"68ea794f201e19ca118536085fe4261323fce1fd79783bd3a71a4eed39b1018c"},
           "canonical":{"bytes":113768,"sha256":"531e090f776f9b39a722fe64269e947672f334c0a20efeff217ae3b4fa83439d"}}
CANDIDATES={"core":{"bytes":463452,"sha256":"79cc9309040f3d48e840b313bfed75673f4b082fd23cd95c3bb9c399ba4eb4e2"},"canonical":{"bytes":113194,"sha256":"5911f2842c10822306f30c27b1b279d28510d736b3a382f0c2b27473dad7f82e"}}
SELECTED=tuple(range(170))
TARGET={"bytes":1172649,"sha256":"0f1533c963f8a71840ab0afc8e3182c6ac682d221d5c5509404d147b861c8ae0"}
SOURCE_FILES=("examples/hia_bootstrap/seed_backend_filter_packer.hepta",
 "examples/hia_bootstrap/seed_cold_bulk_word_backend.hepta",
 "examples/hia_bootstrap/seed_backend_assembly_packer.hepta",
 "tools/hia_core_edit_import_assembly.S")
def timeout(signum,frame):
    signal.signal(signal.SIGTERM,signal.SIG_IGN);signal.signal(signal.SIGALRM,signal.SIG_IGN)
    raise TimeoutError("actual native component shared 180-second deadline")
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--source",type=Path,required=True);ap.add_argument("--inputs",type=Path,required=True);ap.add_argument("--output",type=Path,required=True)
    ap.add_argument("--construction",type=Path);ap.add_argument("--mode",choices=("construct","compare"),required=True);ap.add_argument("--self-sha256",required=True);ap.add_argument("--owner-sha256",required=True);ap.add_argument("--deadline-ns",required=True)
    a=ap.parse_args();assert sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize
    global DEADLINE_NS,DEADLINE
    DEADLINE_NS=int(a.deadline_ns);DEADLINE=DEADLINE_NS/1e9
    c.need(0<DEADLINE_NS-START_NS<=180_000_000_000,"shared original native phase deadline")
    c.DEADLINE=DEADLINE;own.DEADLINE_NS=DEADLINE_NS;own.DEADLINE=DEADLINE
    source=a.source.absolute();inputs=a.inputs.absolute();out=a.output.absolute();out.mkdir(mode=0o700)
    signal.signal(signal.SIGTERM,timeout);signal.signal(signal.SIGALRM,timeout);signal.setitimer(signal.ITIMER_REAL,max(.001,DEADLINE-time.monotonic()))
    report={"schema":"hepta.preflight-zero-table-native.v1","mode":a.mode,"passed":False,"whole_cold_qualified":False,
            "default_profile_changed":False,"prior_failures_reclassified":False,"work_budget_seconds":180,"per_call_seconds":20,"cleanup_seconds":3}
    physical={};owners={};members=[];calls=[];arms=[]
    def take(path,expected=None,maximum=64<<20):
        path=path.absolute();raw,version=c.held(path,maximum)
        if expected is not None:c.need(c.pin(raw)==expected,"complete native input "+str(path))
        if str(path) in physical:c.need(physical[str(path)]==(raw,version),"native input changed between reads")
        physical[str(path)]=(raw,version);return raw
    def publish(name,raw):
        path=out/(name+".elf")
        with path.open("xb") as f:os.fchmod(f.fileno(),0o500);f.write(raw);f.flush();os.fsync(f.fileno())
        c.need(c.held(path)[0]==raw,"native product full file readback")
        return path
    def get_owner(path):
        key=str(path)
        if key not in owners:owners[key]=own.Owner(path)
        return owners[key]
    def keep(z,name,raw):
        if not isinstance(raw,bytes):raw=c.encoded(raw)
        c.check();zi=zipfile.ZipInfo(name);zi.external_attr=0o100600<<16;zi.compress_type=zipfile.ZIP_DEFLATED
        z.writestr(zi,raw);members.append({"path":name,"mode":0o600,**c.pin(raw)})
    def invoke(z,label,image,stdin,argv=(b"child",),expected=None):
        c.check();ordinal=len(calls);started=time.monotonic_ns()
        stdout,stderr,row=get_owner(image).call(stdin,argv=argv)
        row.update(label=label,ordinal=ordinal,image=c.pin(get_owner(image).before[0]),original_argv_hex=[v.hex() for v in argv])
        prefix=f"call-{ordinal:04d}-{label}"
        # Retain real complete or partial exchanges before any semantic assertion.
        keep(z,prefix+".stdin",stdin);keep(z,prefix+".stdout",stdout);keep(z,prefix+".stderr",stderr);keep(z,prefix+".owner.json",row)
        calls.append(row)
        c.need(row["error"] is None and row["cleanup_error"] is None and row["streams_complete"]
               and not row["timed_out"] and row["leader_reaped"] and row["owned_group_absent"]
               and row["cleanup_seconds"]<=3,"actual owned native call did not close")
        c.need(row["work_ended_monotonic_ns"] is not None and int(row["work_ended_monotonic_ns"])<=int(row["work_deadline_monotonic_ns"]),
               "actual native call exceeded its original deadline")
        c.need(len(stdout)<=16<<20 and len(stderr)<=16<<20,"original stdout/stderr capture extent")
        if expected is None:c.need(row["return_code"]==0 and not stderr,"native construction refused")
        else:
            wanted_exit,wanted_out,wanted_err=expected
            c.need(row["return_code"]==wanted_exit and stdout==wanted_out and stderr==wanted_err,
                   "complete actual output/stderr/exit differs from original signed case")
            row["entire_original_output_stderr_and_exit_equal"]=True
        c.check();return stdout,row
    try:
        self_before=take(Path(__file__).absolute());c.need(c.pin(self_before)["sha256"]==a.self_sha256,"native script full pin")
        owner_source=take(Path(own.__file__).absolute());c.need(c.pin(owner_source)["sha256"]==a.owner_sha256,"owner full pin")
        helper_before=take(Path(c.__file__).absolute(),{"bytes":12517,"sha256":"c2d66eac2308d68a80bf42d769047e39d581363231a67016bd69288f567d2fd4"})
        rows,identity=c.authority(source);before=c.snapshot(source,rows);c.save(out,"source-before.json.gz",gzip.compress(c.encoded(before),mtime=0))
        restoration_raw=take(inputs/"report.json");restoration=json.loads(restoration_raw)
        c.need(restoration["passed"] and restoration["case_count"]==170 and restoration["positive_cases"]==152
               and restoration["negative_cases"]==18 and restoration["source_identity"]==identity,"actual complete input restoration")
        c.need(not (inputs/"failure.json").exists(),"restoration must not have a failure marker")
        source_paths={"core":"examples/hia_bootstrap/seed_front_bulk/core_admission.hepta",
                      "canonical":"examples/hia_bootstrap/seed_front_bulk/json_canonical.hepta"}
        baseline_sources={k:take(inputs/(k+"-baseline.hepta"),v) for k,v in BASELINES.items()}
        candidate_sources={k:take(inputs/(k+"-candidate.hepta"),v) for k,v in CANDIDATES.items()}
        c.need(set(CANDIDATES)==set(BASELINES) and restoration["baseline_sources"]==BASELINES
               and restoration["candidate_sources"]==CANDIDATES,"actual exact two-module source proof")
        for name,path in source_paths.items():
            c.need(take(source/path,BASELINES[name])==baseline_sources[name],"original actual D93 "+name)
        original_image=take(inputs/"target.elf",TARGET)
        report.update(source_identity=identity,input_restoration=c.pin(restoration_raw),candidate_sources=CANDIDATES,baseline_sources=BASELINES,
                      actual_original_image=TARGET,calls=calls,arms=arms)
        with zipfile.ZipFile(out/"native-exchanges.zip","x",compression=zipfile.ZIP_DEFLATED,compresslevel=3) as z:
            if a.mode=="construct":
                sys.path.insert(0,str(source))
                from tools.generate_hia_native_filter import read_adapter_binding,verify_adapter,elf_header
                selected={path:take(source/path) for path in SOURCE_FILES}
                binding=read_adapter_binding(selected[SOURCE_FILES[2]].decode(),selected[SOURCE_FILES[3]],calls=4)
                stub_size=binding[1];holes=binding[2];header_size=len(elf_header())
                entries=tuple(hole+4+struct.unpack_from("<i",original_image,header_size+hole)[0]-stub_size for hole in holes)
                code=original_image[header_size+stub_size:]
                c.need(len(entries)==4 and entries[0]==0 and tuple(sorted(set(entries)))==entries and entries[-1]<len(code),
                       "actual wrapper section offsets")
                verify_adapter(original_image,code,binding,entries=entries,instructions=(b"\xe8",b"\xe8",b"\xe8",b"\x48\x8d\x05"))
                ends=(*entries[1:],len(code));sections=[code[start:end] for start,end in zip(entries,ends)]
                offsets=struct.unpack_from("<6Q",sections[3]);c.need(offsets[0]==48 and tuple(sorted(set(offsets)))==offsets and offsets[-1]<len(sections[3]),"six original linked sections")
                inner_ends=(*offsets[1:],len(sections[3]))
                inner=[sections[3][start:end] for start,end in zip(offsets,inner_ends)]
                c.need(len(inner)==6 and all(inner),"all original inner sections")
                for i,section in enumerate((*sections[:3],*inner)):keep(z,f"original-section-{i}.flat",section)
                roots={name:inputs/(name+".elf") for name in ("assembly","projector","seed","generic")}
                for name,path in roots.items():take(path,restoration["roots"][name])
                assembled={}
                def compile_flat(label,text,seed):
                    core,_=invoke(z,label+"-assembly",roots["assembly"],text,(b"hia-seed-assembly",b"--agent-compact"))
                    assembled[label]=core
                    projection,_=invoke(z,label+"-project",roots["projector"],b"["+core+b',\"f0\",1]')
                    flat,_=invoke(z,label+"-emit",seed,projection)
                    keep(z,label+".flat",flat)
                    return flat
                def wrap(label,packer,magic,parts):
                    wire=magic+struct.pack("<"+"Q"*len(parts),*[len(v) for v in parts])+b"".join(parts)
                    raw,_=invoke(z,label,packer,wire)
                    c.need(raw[:4]==b"\x7fELF","actual native packer output")
                    return publish(label,raw),raw
                seedpacker_flat=compile_flat("seedpacker",selected[SOURCE_FILES[0]],roots["seed"])
                seedpacker,_=wrap("seedpacker-image",roots["generic"],b"HIAFLT01",[seedpacker_flat])
                cold_flat=compile_flat("cold-seed",selected[SOURCE_FILES[1]],roots["seed"])
                cold_seed,_=wrap("cold-seed-image",seedpacker,b"HIAFLT01",[cold_flat])
                baseline_flat=compile_flat("baseline-core",baseline_sources["core"],cold_seed)
                c.need(baseline_flat==sections[1],"fresh baseline Core must reproduce entire original section")
                candidate_flat=compile_flat("candidate-core",candidate_sources["core"],cold_seed)
                baseline_canonical=compile_flat("baseline-canonical",baseline_sources["canonical"],cold_seed)
                c.need(baseline_canonical==sections[2],"fresh baseline canonical must reproduce entire original section")
                candidate_canonical=compile_flat("candidate-canonical",candidate_sources["canonical"],cold_seed)
                asm_packer_flat=compile_flat("assembly-packer",selected[SOURCE_FILES[2]],roots["seed"])
                asm_packer,_=wrap("assembly-packer-image",roots["generic"],b"HIAFLT01",[asm_packer_flat])
                baseline_path,baseline=wrap("baseline",asm_packer,b"HIASBA01",sections)
                c.need(baseline==original_image,"fresh complete baseline must reproduce actual original qualification assembly")
                new_sections=[sections[0],candidate_flat,candidate_canonical,sections[3]]
                candidate_path,candidate=wrap("candidate",asm_packer,b"HIASBA01",new_sections)
                new_code=b"".join(new_sections)
                new_entries=tuple(sum(map(len,new_sections[:i])) for i in range(4))
                verify_adapter(candidate,new_code,binding,entries=new_entries,instructions=(b"\xe8",b"\xe8",b"\xe8",b"\x48\x8d\x05"))
                c.need(len(calls)==26 and all(r["return_code"]==0 for r in calls),"entire two-stage image construction inventory")
                # Project four explicit preflight roots from this run's exact
                # already-assembled Core/canonical documents. No old native image
                # or previous source pass substitutes for this actual code.
                abi_images={}
                for module in ("core","canonical"):
                    function=restoration["preflight_functions"][module]
                    c.need(function.startswith("f") and function[1:].isdigit(),"actual preflight root spelling")
                    for variant in ("baseline","candidate"):
                        label=module+"-"+variant
                        root_request=b"["+assembled[variant+"-"+module]+b","+json.dumps(function).encode()+b",1]"
                        projection,_=invoke(z,"preflight-"+label+"-project",roots["projector"],root_request)
                        flat,_=invoke(z,"preflight-"+label+"-emit",cold_seed,projection)
                        flat_path=out/("preflight-"+label+".flat");c.save(out,flat_path.name,flat)
                        take(flat_path,c.pin(flat));abi_images[label]={"path":str(flat_path),"pin":c.pin(flat)}
                callback_path=Path(__file__).absolute().parent/"native_preflight_alias.py"
                callback_raw=take(callback_path,{"bytes":7604,"sha256":"3f44eec4516ea5d38d523b232d2935ffe45879dca52ec5935afc5798273a9b65"})
                take(Path(w.__file__).absolute(),{"bytes":4732,"sha256":"645435bd30eda6e12c7e69f271836bdb1a4ee09cb6f905004179d45a34c8581e"})
                # Copy only this observer's actual interpreter executable.
                # /proc/self/exe intentionally resolves this process, never a
                # foreign PID or an unowned executable supplied by an input.
                fd=os.open("/proc/self/exe",os.O_RDONLY|os.O_CLOEXEC)
                try:
                    py_stat=os.fstat(fd);c.need(stat.S_ISREG(py_stat.st_mode) and 0<py_stat.st_size<=32<<20,"actual current Python executable extent")
                    py_parts=[];py_size=0
                    while True:
                        c.check();part=os.read(fd,65536)
                        if not part:break
                        py_size+=len(part);c.need(py_size<=32<<20,"actual Python executable bound");py_parts.append(part)
                    python_raw=b"".join(py_parts)
                    c.need(len(python_raw)==py_stat.st_size and c.stamp(py_stat)==c.stamp(os.fstat(fd)),"entire actual Python executable before-after")
                finally:os.close(fd)
                python_image=publish("native-ABI-python",python_raw);take(python_image,c.pin(python_raw))
                keep(z,"native-ABI-python.elf",python_raw)
                abi_deadline=min(DEADLINE_NS,time.monotonic_ns()+20_000_000_000)
                abi_request=c.encoded({"source":str(source),"images":abi_images,
                    "self_pin":c.pin(callback_raw),"deadline_monotonic_ns":str(abi_deadline)})
                abi_stdout,abi_owner=invoke(z,"native-ABI-full-overlap-controls",python_image,abi_request,
                    (b"python3",b"-I",b"-B",os.fsencode(callback_path)))
                abi=w.strict(abi_stdout)
                c.need(abi["passed"] and abi["fixture_cases"]==36 and abi["modules"]==2
                       and abi["actual_native_function_calls"]==144 and len(abi["calls"])==72
                       and abi["image_pins"]=={k:v["pin"] for k,v in abi_images.items()},"actual complete ABI control result")
                seen=set()
                for row in abi["calls"]:
                    key=(row["module"],row["case"])
                    c.need(row["module"] in ("core","canonical") and key not in seen,"unique actual ABI control")
                    seen.add(key);old=row["baseline"];new=row["candidate"]
                    c.need(old["status"]==new["status"]==row["expected_status"],"actual ABI status")
                    abi_before=[base64.b64decode(v,validate=True) for v in old["all_backing_with_canaries_base64"]]
                    abi_after=[base64.b64decode(v,validate=True) for v in new["all_backing_with_canaries_base64"]]
                    c.need(abi_before==abi_after and len(abi_before)==len(row["initial_groups_base64"])
                           and all(v[:32]==bytes(range(32)) and v[-32:]==bytes(range(32)) for v in abi_before),
                           "whole native backing buffers and canaries")
                c.need({v[1] for v in seen if v[0]=="core"}=={v[1] for v in seen if v[0]=="canonical"}
                       and len(calls)==35,"34 actual compiler calls plus one owned native ABI child")
                c.save(out,"native-ABI-full-report.json",abi_stdout)
                report.update(native_ABI_passed=True,native_ABI_calls=144,native_ABI_pairs=72,
                    native_ABI_report=c.pin(abi_stdout),actual_ABI_python=c.pin(python_raw),
                    native_ABI_image_pins=abi["image_pins"])
                c.need(new_sections[0]==sections[0] and new_sections[3]==sections[3],
                       "all seven other original sections including every linked table byte unchanged")
                report.update(products={"baseline":c.pin(baseline),"candidate":c.pin(candidate),
                    "baseline_core":c.pin(baseline_flat),"candidate_core":c.pin(candidate_flat),
                    "baseline_canonical":c.pin(baseline_canonical),"candidate_canonical":c.pin(candidate_canonical)},
                    original_sections=[c.pin(v) for v in (*sections[:3],*inner)],new_sections=[c.pin(v) for v in (new_sections[0],candidate_flat,candidate_canonical,*inner)],
                    unchanged_original_sections=7,original_wrapper_source=c.pin(selected[SOURCE_FILES[3]]),wrapper_binding_verified=True,
                    whole_original_baseline_exact=True,native_construction_calls=35,compiler_invocations=34,native_ABI_child_invocations=1,image_bytes_delta=len(candidate)-len(baseline))
            else:
                c.need(a.construction is not None,"complete construction required")
                construction=a.construction.absolute();built_raw=take(construction/"report.json");built=json.loads(built_raw)
                c.need(built["passed"] and built["mode"]=="construct" and built["source_identity"]==identity
                       and built["candidate_sources"]==CANDIDATES and built["baseline_sources"]==BASELINES and built["whole_original_baseline_exact"]
                       and built["native_ABI_passed"] and built["native_ABI_calls"]==144,"actual new construction report")
                c.need(not (construction/"failure.json").exists(),"construction failure is not admitted")
                abi_raw=take(construction/"native-ABI-full-report.json",built["native_ABI_report"]);abi=w.strict(abi_raw)
                c.need(abi["passed"] and abi["actual_native_function_calls"]==144 and len(abi["calls"])==72,
                       "complete actual native ABI report before measured comparison")
                images={name:construction/(name+".elf") for name in ("baseline","candidate")}
                for name,path in images.items():take(path,built["products"][name])
                case_archive=take(inputs/"original-cases.zip",restoration["case_archive"],128<<20)
                with zipfile.ZipFile(io.BytesIO(case_archive)) as archived:
                    c.need(len(archived.namelist())==restoration["case_members"] and len(set(archived.namelist()))==len(archived.namelist()),"original exact case archive")
                    index_raw=archived.read("case-index.json");c.need(c.pin(index_raw)==restoration["case_index"],"actual complete case index")
                    cases=json.loads(index_raw);c.need(len(cases)==170 and [r["ordinal"] for r in cases]==list(range(170)),"all original case order")
                    expected_names={"case-index.json"};case_data=[]
                    for case in cases:
                        parts={}
                        for name,wanted in case["members"].items():
                            raw=archived.read(name);c.need(c.pin(raw)==wanted,"complete actual original case member")
                            parts[name]=raw;expected_names.add(name)
                        prefix=case["prefix"];stdin=parts[prefix+".stdin"];stdout=parts[prefix+".stdout"];stderr=parts[prefix+".stderr"]
                        argv=tuple(bytes.fromhex(v) for v in case["argv_hex"])
                        c.need(case["environment_hex"]==[v.hex() for v in (b"PATH=",b"LANG=C.UTF-8",b"LC_ALL=C.UTF-8",b"TZ=UTC")],"actual original environment")
                        case_data.append((case,stdin,stdout,stderr,argv))
                    c.need(set(archived.namelist())==expected_names,"all raw original case parts consumed")
                c.need(sum(r[0]["exit_code"]==0 for r in case_data)==152 and
                       sum(r[0]["exit_code"]!=0 for r in case_data)==18,"all original positive/refusal input records")
                case_data=[r for r in case_data if r[0]["ordinal"] in SELECTED]
                c.need(tuple(r[0]["ordinal"] for r in case_data)==SELECTED,"exact original all170 measured case IDs")
                for arm,which in (("warm-A1","baseline"),("warm-A2","baseline"),("A1","baseline"),("B1","candidate"),("B2","candidate"),("A2","baseline")):
                    c.check();began=time.monotonic_ns();first=len(calls)
                    for case,stdin,stdout,stderr,argv in case_data:
                        _,row=invoke(z,arm+"-case-"+str(case["ordinal"]).rjust(3,"0"),images[which],stdin,argv,
                                     (case["exit_code"],stdout,stderr))
                        row.update(arm=arm,original_record=case["record"],original_case_ordinal=case["ordinal"])
                    subset=calls[first:]
                    result={"arm":arm,"image":which,"calls":len(subset),"actual_child_wall_ns_sum":str(sum(int(r["actual_child_wall_ns"]) for r in subset)),
                        "actual_child_user_cpu_seconds":sum(r["child_user_cpu_seconds"] for r in subset),
                        "actual_child_system_cpu_seconds":sum(r["child_system_cpu_seconds"] for r in subset),
                        "elapsed_with_complete_exchange_archive_ns":str(time.monotonic_ns()-began)}
                    arms.append(result);print("ZERO_TABLE_NATIVE_ARM "+json.dumps(result,sort_keys=True),flush=True)
                c.need(len(calls)==1020 and len(arms)==6 and all(r["calls"]==170 for r in arms),"six arms of all170 original cases")
                report.update(construction_report=c.pin(built_raw),products=built["products"],case_archive=restoration["case_archive"],
                    all_original_case_inputs_read=170,selected_case_ids=list(SELECTED),complete_original_cases_per_arm=170,
                    positive_cases_per_arm=sum(r[0]["exit_code"]==0 for r in case_data),
                    negative_cases_per_arm=sum(r[0]["exit_code"]!=0 for r in case_data),
                    all_complete_outputs_stderr_exit_equal=True,timed_comparison_sample_pairs=2,
                    cpu_scope="RUSAGE_CHILDREN before/after differences from the unchanged original owner, not direct wait4 values.",
                    performance_scope="All170 original cases (152 positive and18 refusals); two warm A/A and A/B/B/A passes. Not whole cold, Slot/bootstrap or statistical stability.")
        for value in owners.values():value.close()
        owners.clear()
        with zipfile.ZipFile(out/"native-exchanges.zip") as z:
            c.need(z.namelist()==[r["path"] for r in members],"complete raw actual native archive inventory")
            for row in members:
                c.check();c.need(c.pin(z.read(row["path"]))=={k:row[k] for k in ("bytes","sha256")},"entire native exchange CRC/bytes")
        rows_after,identity_after=c.authority(source);after=c.snapshot(source,rows_after)
        c.need(rows_after==rows and identity_after==identity and before==after,"complete D93 source before/after")
        c.save(out,"source-after.json.gz",gzip.compress(c.encoded(after),mtime=0))
        for path,old in physical.items():c.need(c.held(Path(path),max(64<<20,len(old[0])))==old,"complete native input before/after")
        rawzip=c.held(out/"native-exchanges.zip",256<<20)[0]
        report.update(passed=True,status="NATIVE_COMPONENT_PASS_NOT_WHOLE_COLD",source_before_after_equal=True,
                      raw_exchange_archive=c.pin(rawzip),raw_exchange_members=members,full_exchange_readback=True,
                      full_input_pins={path:c.pin(v[0]) for path,v in physical.items()},elapsed_seconds=time.monotonic()-START)
        c.check();rp=c.save(out,"report.json",report);c.check()
        print("ZERO_TABLE_NATIVE_PASS "+json.dumps({"mode":a.mode,"report":rp,"calls":len(calls),"arms":arms,"products":report.get("products"),
             "raw_archive":c.pin(rawzip),"elapsed_seconds":time.monotonic()-START},sort_keys=True),flush=True);c.check()
    except BaseException as e:
        report.update(passed=False,status="HOLD",error_type=type(e).__name__,error=str(e),traceback=traceback.format_exc(),elapsed_seconds=time.monotonic()-START)
        errors=[]
        for key,value in owners.items():
            if value.fd>=0:
                try:value.close()
                except BaseException as close:errors.append({"path":key,"type":type(close).__name__,"error":str(close)})
        report["terminal_image_errors"]=errors
        raw=c.encoded(report)
        with (out/"failure.json").open("xb") as f:f.write(raw);f.flush();os.fsync(f.fileno())
        print("ZERO_TABLE_NATIVE_HOLD "+json.dumps({"mode":a.mode,"calls":len(calls),"error_type":type(e).__name__,"error":str(e)}),flush=True)
        raise
    finally:signal.setitimer(signal.ITIMER_REAL,0)
if __name__=="__main__":main()

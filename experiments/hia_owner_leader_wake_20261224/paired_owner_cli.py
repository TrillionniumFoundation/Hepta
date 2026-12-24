"""Exact actual 59 original CLI owner controls, AB/BA original vs optional wake candidate."""
import argparse,hashlib,importlib.util,json,os,resource,sys,time,zipfile
from pathlib import Path
def sha(b):return hashlib.sha256(b).hexdigest()
def need(x,m):
    if not x:raise ValueError(m)
def jw(p,x):p.write_text(json.dumps(x,indent=2,sort_keys=True)+"\n")
def load_owner(path):
    spec=importlib.util.spec_from_file_location("owner_"+path.parent.parent.name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def cpu():
    r=resource.getrusage(resource.RUSAGE_CHILDREN);return r.ru_utime+r.ru_stime
def semantic(r):
    qual=r["qualification_pid"]
    return {"status":r["status"],"returncode":r["returncode"],"exit_observed_before_deadline":r["exit_observed_before_deadline"],
            "timed_out":r["timed_out"],"interrupted_signals":r["interrupted_signals"],"subreaper_enabled":r["subreaper_enabled"],
            "qualification_started":r["qualification_started"],"qualification_seconds":r["qualification_seconds"],"cleanup_seconds":r["cleanup_seconds"],
            "event_overflow":r["event_overflow"],"historical_descendant_inventory_complete":r["historical_descendant_inventory_complete"],
            "child_enumeration":r["child_enumeration"],"cleanup":{k:r["cleanup"][k] for k in ("attempted","complete","observed_echild","deadline_exceeded","leader_reaped","errors","remaining_direct_children")},
            "owned_child_count":len(r["direct_and_adopted_children"]),"events":[{k:v for k,v in x.items() if k in ("kind","si_code","si_status","returncode")} for x in r["events"]]}
def interval(r):
    start=next(x["monotonic_ns"] for x in r["events"] if x["kind"]=="qualification_started")
    exit=next(x["monotonic_ns"] for x in r["events"] if x["kind"]=="qualification_exit_observed")
    need(exit>=start,"native owner observed interval")
    return exit-start
def original_controls(a,inputs):
    evidence=a.evidence.resolve();report=(evidence/"phase-cli-original.json").read_bytes();doc=json.loads(report)
    phase_process=json.loads((evidence/"phase-cli-original.process.json").read_bytes())
    need(doc["status"]=="PASS" and all(doc["checks"].values()) and sha(report)==phase_process["report_sha256"],"exact completed first #1888 CLI phase")
    archive=Path(phase_process["raw_artifacts"]["archive"]);need(sha(archive.read_bytes())==phase_process["raw_artifacts"]["archive_sha256"],"exact original archive")
    controls=[]
    with zipfile.ZipFile(archive) as z:
        rawmanifest=z.read("HIA_ARCHIVE_MANIFEST.json");need(sha(rawmanifest)==phase_process["raw_artifacts"]["manifest_sha256"],"exact original archive manifest")
        mapping=json.loads(rawmanifest)["files"]
        def member(name):
            raw=z.read(name);entry=mapping[name];need(sha(raw)==entry["sha256"] and len(raw)==entry["bytes"],("exact original member",name));return raw
        lookup={}
        for name in mapping:
            if name.endswith("/owner.json"):lookup[sha(member(name))]=name.removesuffix("/owner.json")
        for o in doc["observations"]:
            expected=o.get("native",{})
            if expected.get("schema")!="hepta.hia.selfhost-process-owner.v1":continue
            case=o["case"];path=lookup[expected["receipt_sha256"]]
            request=json.loads(member(path+"/request.json"));launch=json.loads(member(path+"/owner.json.request.json"))
            # Match the original child request and its exact original inputs.
            ownerraw=member(path+"/owner.json");need(sha(ownerraw)==expected["receipt_sha256"],"actual original owner raw")
            need(semantic(json.loads(ownerraw))==semantic(expected),"actual original owner semantic identity")
            exepath=Path(request["executable"]).relative_to(Path(archive).with_suffix("")).as_posix()
            exe=member(exepath);source=member(path+"/stdin.raw")
            stdout=member(path+"/stdout.raw");stderr=member(path+"/stderr.raw")
            need(sha(exe)==request["executable_sha256"]==expected["executable_sha256"] and sha(source)==request["input_sha256"]==expected["input_sha256"]
                 and sha(stdout)==expected["output_sha256"] and stderr.hex()==expected["stderr_hex"],"exact original native input/output custody")
            original_command=launch["command"];need(original_command[:4]==[sys.executable,"-I","-S","-B"] and Path(original_command[4]).read_bytes()==a.child.read_bytes(),"exact original child executable setup bytes")
            exe_file=inputs/(sha(exe)+".elf")
            if not exe_file.exists():exe_file.write_bytes(exe);exe_file.chmod(0o700)
            else:need(exe_file.read_bytes()==exe,"duplicate actual ELF custody")
            controls.append({"case":case,"request":request,"launch":launch,"executable":exe_file,"source":source,"stdout":stdout,"stderr":stderr,"expected":expected,"original_owner_receipt_sha256":sha(ownerraw)})
    need(len(controls)==59,"exact actual original CLI owner inventory")
    return controls
def run_case(owner,d,control):
    d.mkdir(mode=0o700);source=d/"stdin.raw";source.write_bytes(control["source"])
    request=dict(control["request"],executable=str(control["executable"]),input=str(source))
    raw=json.dumps(request,sort_keys=True).encode();path=d/"request.json";path.write_bytes(raw)
    original=control["launch"];cmd=list(original["command"])
    cmd[cmd.index("--request")+1]=str(path);cmd[cmd.index("--sha256")+1]=sha(raw)
    env=dict(original["env"],HOME=str(d))
    need(env["PATH"]==original["env"]["PATH"] and original["qualification_seconds"]<=15 and original["cleanup_seconds"]==3,"original CLI owner budgets/env")
    t=time.monotonic_ns();c=cpu()
    r=owner.run_owned(cmd,cwd=d,env=env,stdout_path=d/"stdout.raw",stderr_path=d/"stderr.raw",receipt_path=d/"owner.json",
                      qualification_seconds=original["qualification_seconds"],cleanup_seconds=original["cleanup_seconds"])
    elapsed=time.monotonic_ns()-t;cost=cpu()-c
    need(semantic(r)==semantic(control["expected"]),("exact owner status/cleanup/event semantic difference",control["case"],semantic(r),semantic(control["expected"])))
    need((d/"stdout.raw").read_bytes()==control["stdout"] and (d/"stderr.raw").read_bytes()==control["stderr"] and source.read_bytes()==control["source"] and
         sha(control["executable"].read_bytes())==request["executable_sha256"] and path.read_bytes()==raw,
         ("actual original CLI input/output bytes differ",control["case"]))
    return {"case":control["case"],"owner_receipt_sha256":r["receipt_sha256"],"original_owner_receipt_sha256":control["original_owner_receipt_sha256"],
            "implementation_sha256":r["implementation_sha256"],"input_sha256":request["input_sha256"],"executable_sha256":request["executable_sha256"],
            "output_sha256":sha(control["stdout"]),"stderr_sha256":sha(control["stderr"]),"output_bytes":len(control["stdout"]),
            "wall_ns":elapsed,"reaped_tree_CPU_seconds":cost,"owner_start_to_exit_observed_ns":interval(r),"cleanup_ns":r["cleanup"]["elapsed_ns"],"semantic":semantic(r)}
def child(a):
    a.output.mkdir(mode=0o700);inputs=a.output/"retained-inputs";inputs.mkdir(mode=0o700)
    owners={side:load_owner(a.projection/side/"tools/hia_selfhost_process_owner.py") for side in ("original","candidate")}
    controls=original_controls(a,inputs);rows=[]
    for arm,side in enumerate(("original","candidate","candidate","original")):
        d=a.output/f"arm-{arm}-{side}";d.mkdir(mode=0o700);rs=[]
        for i,control in enumerate(controls):
            row=run_case(owners[side],d/f"{i:02d}",control);rs.append(row)
        doc={"side":side,"arm":arm,"rows":rs,
             "total_wall_ns":sum(x["wall_ns"] for x in rs),"total_reaped_tree_CPU_seconds":sum(x["reaped_tree_CPU_seconds"] for x in rs),
             "total_owner_start_to_exit_observed_ns":sum(x["owner_start_to_exit_observed_ns"] for x in rs),"total_cleanup_ns":sum(x["cleanup_ns"] for x in rs)}
        jw(d/"arm.json",doc);rows.append(doc)
    pairs=[]
    for i,j in ((0,1),(3,2)):
        old,new=rows[i],rows[j]
        paired=[{"case":x["case"],"candidate_minus_original_wall_ns":y["wall_ns"]-x["wall_ns"],"candidate_minus_original_CPU_seconds":y["reaped_tree_CPU_seconds"]-x["reaped_tree_CPU_seconds"],
                 "candidate_minus_original_owner_interval_ns":y["owner_start_to_exit_observed_ns"]-x["owner_start_to_exit_observed_ns"]}
                for x,y in zip(old["rows"],new["rows"])]
        pairs.append({"case_count":len(paired),"original_arm":i,"candidate_arm":j,"candidate_over_original_wall":new["total_wall_ns"]/old["total_wall_ns"],
                      "candidate_over_original_CPU":new["total_reaped_tree_CPU_seconds"]/old["total_reaped_tree_CPU_seconds"],
                      "candidate_over_original_owner_interval":new["total_owner_start_to_exit_observed_ns"]/old["total_owner_start_to_exit_observed_ns"],
                      "candidate_faster_wall_cases":sum(x["candidate_minus_original_wall_ns"]<0 for x in paired),
                      "candidate_faster_owner_interval_cases":sum(x["candidate_minus_original_owner_interval_ns"]<0 for x in paired),"paired":paired})
    jw(a.output/"report.json",{"status":"SCOPED_EXACT_ORIGINAL_CLI_OWNER_REPLAY_COMPLETE","scope":"actual original 59 generated CLI executable owner controls; not original full phase or cold gate",
        "source_owner_sha256":{side:sha(Path(owner.__file__).read_bytes()) for side,owner in owners.items()},
        "child_source_sha256":sha(a.child.read_bytes()),"original_fixture_count":len(controls),"actual_owner_calls":len(controls)*4,
        "arms":rows,"pairs":pairs,"original_caps_seconds":[180,3],"default_changed":False,"matching_cold_qualified":False,"authority":"DENY_ALL"})
def main():
    p=argparse.ArgumentParser()
    for name in ("projection","evidence","child","output"):p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--worker",action="store_true");a=p.parse_args()
    for k in ("projection","evidence","child","output"):setattr(a,k,getattr(a,k).resolve())
    if a.worker:child(a);return
    owner=load_owner(a.projection/"original/tools/hia_selfhost_process_owner.py")
    a.output.mkdir(mode=0o700);tmp=a.output/"tmp";tmp.mkdir(mode=0o700)
    cmd=[sys.executable,"-I","-S","-B",str(Path(__file__).resolve()),"--worker","--projection",str(a.projection),"--evidence",str(a.evidence),"--child",str(a.child),"--output",str(a.output/"candidate")]
    env={"PATH":"/usr/bin:/bin","HOME":str(tmp),"TMPDIR":str(tmp),"LANG":"C.UTF-8","LC_ALL":"C.UTF-8","TZ":"UTC","PYTHONDONTWRITEBYTECODE":"1"}
    r=owner.run_owned(cmd,cwd=a.output,env=env,stdout_path=a.output/"stdout.log",stderr_path=a.output/"stderr.log",receipt_path=a.output/"owner.json",qualification_seconds=180,cleanup_seconds=3)
    report=a.output/"candidate/report.json";complete=r["status"]=="OWNED_PROCESS_COMPLETED" and r["cleanup"]["complete"] and r["cleanup"]["observed_echild"] and report.is_file()
    jw(a.output/"qualification.json",{"status":"SCOPED_EXACT_ORIGINAL_CLI_OWNER_REPLAY_COMPLETE" if complete else "SCOPED_OWNER_REPLAY_REFUSED_OR_INCOMPLETE",
        "owner":r,"report_sha256":sha(report.read_bytes()) if report.is_file() else None,"default_changed":False,"matching_cold_qualified":False,"authority":"DENY_ALL"})
    need(complete,"bounded owner CLI campaign failed/timed out; preserve partial without retry")
if __name__=="__main__":main()

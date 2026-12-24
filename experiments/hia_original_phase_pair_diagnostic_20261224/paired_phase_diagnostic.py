"""Paired original worker diagnosis, not a cold qualification."""
import argparse,hashlib,json,os,resource,secrets,subprocess,sys,time,zipfile
from pathlib import Path
RAW_EXT={".bin",".o",".so",".elf",".raw",".hepta",".py",".c"}
FIELDS={"case","input_sha256","input_bytes","output_sha256","output_bytes","source_sha256","produced_sha256","produced_bytes",
        "core_u32","result_u64","status","abi_status","returncode","source_unchanged","output_unchanged","workspace_header",
        "limits","format","return_encoding","fresh_native_exec","successor_process_reuse","transport","loader_operations",
        "runner_sha256","forbidden_compiler_modules_loaded","stderr_hex","timed_out","image_sha256","artifact_sha256","executable_sha256"}
STEMS=("cli-original","scalar-casts-modified")
ROOTS={"old":"1844","current":"1888"}
def sha(raw):return hashlib.sha256(raw).hexdigest()
def need(v,m):
    if not v:raise ValueError(m)
def jw(p,x):
    with p.open("x") as f:json.dump(x,f,indent=2,sort_keys=True);f.write("\n")
def load(p):return json.loads(p.read_bytes())
def sha_file(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda:f.read(1<<20),b""):h.update(chunk)
    return h.hexdigest()
def record_tree(x,path="$"):
    out={}
    if isinstance(x,dict):
        if {"input_sha256","output_sha256"}<=x.keys() and ("status" in x or "returncode" in x or "core_u32" in x):
            out[path]={k:x[k] for k in sorted(x.keys()&FIELDS)}
        for k,v in sorted(x.items()):out.update(record_tree(v,path+"/"+k))
    elif isinstance(x,list):
        for i,v in enumerate(x):out.update(record_tree(v,path+"/"+str(i)))
    return out
def timing_tree(x,path="$"):
    out={}
    if isinstance(x,dict):
        if {"input_sha256","output_sha256","native_elapsed_ns"}<=x.keys():
            out[path]={"native_elapsed_ns":x["native_elapsed_ns"],"wall_elapsed_ns":x.get("wall_elapsed_ns"),"fresh_native_exec":x.get("fresh_native_exec")}
        for k,v in sorted(x.items()):out.update(timing_tree(v,path+"/"+k))
    elif isinstance(x,list):
        for i,v in enumerate(x):out.update(timing_tree(v,path+"/"+str(i)))
    return out
def timing(report):
    rows=timing_tree(report["observations"]);fresh=[x for x in rows.values() if x["fresh_native_exec"] is True]
    return {"phase_elapsed_ns":report["elapsed_ns"],"native_receipt_count":len(rows),
            "native_elapsed_sum_ns":sum(x["native_elapsed_ns"] for x in rows.values()),
            "fresh_static_observer_receipts":len(fresh),"fresh_static_native_elapsed_sum_ns":sum(x["native_elapsed_ns"] for x in fresh),
            "native_wall_sum_ns":sum(x["wall_elapsed_ns"] for x in rows.values() if isinstance(x["wall_elapsed_ns"],int)),
            "native_wall_count":sum(isinstance(x["wall_elapsed_ns"],int) for x in rows.values())}
def host():
    return {"affinity":sorted(os.sched_getaffinity(0)),"loadavg":list(os.getloadavg()),
            "cpu_count":os.cpu_count(),"python":sys.version,"uname":list(os.uname())}
def cpu():
    u=resource.getrusage(resource.RUSAGE_CHILDREN)
    return (u.ru_utime,u.ru_stime,u.ru_maxrss,u.ru_nvcsw,u.ru_nivcsw)
def inventory(path,expected):
    need(sha_file(path)==expected["archive_sha256"] and expected["every_original_byte_verified_before_retirement"] is True,"archive identity/replay receipt")
    files={};all_count=0;all_bytes=0
    with zipfile.ZipFile(path) as z:
        raw=z.read("HIA_ARCHIVE_MANIFEST.json");need(sha(raw)==expected["manifest_sha256"],"manifest SHA")
        manifest=json.loads(raw);m=manifest["files"]
        need(len(m)==expected["files"] and len(z.namelist())==len(m)+1 and set(z.namelist())==set(m)|{"HIA_ARCHIVE_MANIFEST.json"},"exact archive member inventory")
        for name,row in sorted(m.items()):
            info=z.getinfo(name);need(info.file_size==row["bytes"] and (info.external_attr>>16)&0o777==row["mode"],("member mode/extent",name))
            h=hashlib.sha256();count=0
            with z.open(name) as f:
                for chunk in iter(lambda:f.read(1<<20),b""):h.update(chunk);count+=len(chunk)
            need(count==row["bytes"] and h.hexdigest()==row["sha256"],("independent raw member bytes",name))
            all_count+=1;all_bytes+=count
            if Path(name).suffix in RAW_EXT:files[name]=row
        need(all_bytes==manifest["unpacked_bytes"]==expected["unpacked_bytes"],"archive exact raw extent")
    return {"all_count":all_count,"all_bytes":all_bytes,"all_names":sorted(m),"raw_files":files,
            "raw_count":len(files),"raw_bytes":sum(x["bytes"] for x in files.values()),
            "deterministic_raw_inventory_sha256":sha(json.dumps(files,sort_keys=True,separators=(",",":")).encode())}
def baseline(base,side,stem):
    cold=base/(ROOTS[side]+"-cold.json");src=base/(ROOTS[side]+"-cold.cold")/"source";e=src.parent/"qualification.evidence"
    raw=cold.read_bytes();cold_doc=json.loads(raw)
    need((cold_doc["status"],cold_doc["returncode"])==(("COLD_SELFHOST_REPLAY_PASS",0) if side=="old" else ("FAIL",-9)),"exact old/current original cold truth")
    need(cold_doc["qualification_wall_limit_seconds"]==180 and cold_doc["cleanup_wall_limit_seconds"]==3,"original caps")
    reqp=e/("phase-"+stem+".request.json");repp=e/("phase-"+stem+".json");procp=e/("phase-"+stem+".process.json")
    req=load(reqp);rep=load(repp);proc=load(procp)
    need(rep["status"]=="PASS" and all(rep["checks"].values()) and proc["returncode"]==0 and sha_file(repp)==proc["report_sha256"],"actual original completed phase")
    need(rep["input_sha256"]=={k:v["sha256"] for k,v in req["inputs"].items()} and rep["source_manifest_sha256"]==req["source_manifest_sha256"],"original request report identity")
    for k,v in req["inputs"].items():need(sha_file(Path(v["path"]))==v["sha256"],("original exact input drift",side,stem,k))
    need(Path(proc["command"][4])==src/"tools/qualify_hia_selfhost.py","actual original worker source path")
    return {"cold_path":str(cold),"cold_sha256":sha(raw),"cold_status":cold_doc["status"],"root":src,"request":req,
            "request_sha256":sha_file(reqp),"report":rep,"report_sha256":sha_file(repp),"process":proc,
            "process_sha256":sha_file(procp),"request_path":reqp,"report_path":repp,"process_path":procp}
def pair_readback(a,b):
    x,y=record_tree(a["report"]["observations"]),record_tree(b["report"]["observations"])
    i,j=a["inventory"],b["inventory"]
    sem=[k for k in sorted(set(x)|set(y)) if x.get(k)!=y.get(k)]
    raw=[k for k in sorted(set(i["raw_files"])|set(j["raw_files"])) if i["raw_files"].get(k)!=j["raw_files"].get(k)]
    return {"semantic_records_left":len(x),"semantic_records_right":len(y),"semantic_mismatches":sem,
            "deterministic_raw_members_left":i["raw_count"],"deterministic_raw_members_right":j["raw_count"],
            "deterministic_raw_bytes_left":i["raw_bytes"],"deterministic_raw_bytes_right":j["raw_bytes"],"raw_mismatches":raw,
            "full_member_name_inventory_equal":i["all_names"]==j["all_names"],"checks_equal":a["report"]["checks"]==b["report"]["checks"],
            "input_SHA_inventory_equal":a["report"]["input_sha256"]==b["report"]["input_sha256"],
            "exact":not sem and not raw and i["all_names"]==j["all_names"] and a["report"]["checks"]==b["report"]["checks"] and a["report"]["input_sha256"]==b["report"]["input_sha256"]}
def summary(b):
    p=b["process"];i=b["inventory"]
    t=timing(b["report"])
    return {"cold_status":b.get("cold_status"),"cold_sha256":b.get("cold_sha256"),"request_sha256":b["request_sha256"],
            "report_sha256":b["report_sha256"],"process_sha256":b["process_sha256"],
            "manifest_sha256":b["report"]["source_manifest_sha256"],"input_sha256":b["report"]["input_sha256"],
            "checks":len(b["report"]["checks"]),"status":b["report"]["status"],
            "worker_wall_ns":p["wall_elapsed_ns"],"archive_wall_or_queue_ns":p["archive_completed_monotonic_ns"]-p["completed_monotonic_ns"],
            "native_timings":t,"archive_sha256":p["raw_artifacts"]["archive_sha256"],"archive_manifest_sha256":p["raw_artifacts"]["manifest_sha256"],
            "archive_independently_verified_all_count":i["all_count"],"archive_independently_verified_all_bytes":i["all_bytes"],
            "raw_members":i["raw_count"],"raw_bytes":i["raw_bytes"],"deterministic_raw_inventory_sha256":i["deterministic_raw_inventory_sha256"]}
def run_worker(out,base,stem,side,ordinal):
    from tools.hia_evidence_archive import OWNER,archive_completed_stage
    d=out/f"{ordinal:02d}-{stem}-{side}";d.mkdir(mode=0o700);stage=d/"stage";stage.mkdir(mode=0o700)
    token=secrets.token_hex(32);(stage/OWNER).write_text(token)
    request=dict(base["request"],directory=str(stage));reqp=d/"request.json";repp=d/"report.json";procp=d/"process.json";jw(reqp,request)
    # The only changed original request member is a genuinely fresh output path.
    need({k:v for k,v in request.items() if k!="directory"}=={k:v for k,v in base["request"].items() if k!="directory"},"only output path may change")
    command=[sys.executable,"-I","-S","-B",str(base["root"]/"tools/qualify_hia_selfhost.py"),"--phase-request",str(reqp),"--output",str(repp)]
    before=cpu();host_before=host();started=time.monotonic_ns()
    with (d/"stdout.log").open("xb") as stdout,(d/"stderr.log").open("xb") as stderr:
        with subprocess.Popen(command,cwd=stage,stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr) as process:
            code=process.wait();pid=process.pid
    completed=time.monotonic_ns();after=cpu();host_after=host()
    proc={"schema":"hepta.hia.scoped-phase-diagnostic-process.v1","command":command,"returncode":code,"worker_pid":pid,
          "started_monotonic_ns":started,"completed_monotonic_ns":completed,"wall_elapsed_ns":completed-started,
          "report_sha256":sha_file(repp) if repp.is_file() else None,
          "worker_reaped_tree_user_cpu_seconds":after[0]-before[0],"worker_reaped_tree_system_cpu_seconds":after[1]-before[1],
          "worker_reaped_tree_voluntary_context_switches":after[3]-before[3],"worker_reaped_tree_involuntary_context_switches":after[4]-before[4],
          "host_before":host_before,"host_after":host_after}
    jw(d/"process-before-archive.json",proc)
    need(code==0 and repp.is_file(),"original direct worker failed; preserve fresh-stage raw failure, no retry")
    report=load(repp);need(report["worker_pid"]==pid and report["status"]=="PASS" and report["checks"]==base["report"]["checks"] and
          report["fresh_host_oracle_process"] is True and report["successor_process_reuse"] is False and
          report["python"]=={"isolated":True,"no_site":True,"dont_write_bytecode":True} and
          report["source_manifest_sha256"]==request["source_manifest_sha256"] and report["input_sha256"]=={k:v["sha256"] for k,v in request["inputs"].items()},
          "actual direct worker complete original receipt")
    for v in request["inputs"].values():need(sha_file(Path(v["path"]))==v["sha256"],"original phase input preserved")
    a0=time.monotonic_ns();acpu=time.process_time_ns()
    archive=archive_completed_stage(stage,token)
    proc.update(raw_artifacts=archive,archive_completed_monotonic_ns=time.monotonic_ns(),
                archive_wall_ns=time.monotonic_ns()-a0,archive_self_cpu_ns=time.process_time_ns()-acpu)
    jw(procp,proc)
    readback0=time.monotonic_ns()
    inv=inventory(Path(archive["archive"]),archive)
    result={"request_path":reqp,"report_path":repp,"process_path":procp,"request_sha256":sha_file(reqp),"report_sha256":sha_file(repp),
         "process_sha256":sha_file(procp),"report":report,"process":proc,"inventory":inv}
    q=pair_readback(base,result);need(q["exact"],("original same-source phase semantic/raw discrepancy",stem,side,q))
    row=summary(result);row.update(side=side,stem=stem,ordinal=ordinal,worker_tree_cpu_seconds=proc["worker_reaped_tree_user_cpu_seconds"]+proc["worker_reaped_tree_system_cpu_seconds"],
         archive_self_cpu_ns=proc["archive_self_cpu_ns"],archive_wall_ns=proc["archive_wall_ns"],readback_wall_ns=time.monotonic_ns()-readback0,
         comparison_to_own_completed_original=q,host_before=host_before,host_after=host_after)
    jw(d/"readback.json",row);return result,row
def child(a):
    sys.path.insert(0,str(a.base/"1844-cold.cold/source"))
    roots=[a.base/(n+"-cold.cold/source") for n in ROOTS.values()]
    for f in ("tools/qualify_hia_selfhost.py","tools/hia_evidence_archive.py","tools/hia_selfhost_process_owner.py"):
        need(sha_file(roots[0]/f)==sha_file(roots[1]/f),("phase/archive implementation differs",f))
    a.output.mkdir(mode=0o700)
    baseline_rows={};baselines={}
    for stem in STEMS:
        for side in ROOTS:
            b=baseline(a.base,side,stem)
            b["inventory"]=inventory(Path(b["process"]["raw_artifacts"]["archive"]),b["process"]["raw_artifacts"])
            baselines[stem,side]=b;baseline_rows[stem+"-"+side]=summary(b)
        old,current=(baselines[stem,s] for s in ROOTS)
        q=pair_readback(old,current);need(q["exact"],("original completed phases not exactly comparable",stem,q))
        jw(a.output/("original-"+stem+"-readback.json"),q)
    jw(a.output/"original-phase-timings.json",baseline_rows)
    # Predeclared order counterbalances side order and family. Sequential workers
    # keep <= original two workers, and a single same-stage archive operation.
    schedule=[("cli-original","old"),("cli-original","current"),
              ("scalar-casts-modified","current"),("scalar-casts-modified","old")]
    if a.pairs==2:schedule += [("cli-original","current"),("cli-original","old"),
                               ("scalar-casts-modified","old"),("scalar-casts-modified","current")]
    jw(a.output/"schedule.json",{"pairs_per_family":a.pairs,"schedule":schedule,"original_owner_limits_seconds":[180,3],"concurrent_host_workers":1,"concurrent_archivers":1,"cpu_affinity_changed":False})
    runs=[];rows=[]
    for ordinal,(stem,side) in enumerate(schedule):
        result,row=run_worker(a.output,baselines[stem,side],stem,side,ordinal)
        runs.append(result);rows.append(row)
    paired=[]
    for k in range(0,len(rows),2):
        b,c=rows[k:k+2];r,s=runs[k:k+2];need(b["stem"]==c["stem"] and b["side"]!=c["side"],"paired order")
        compare=pair_readback(r,s);need(compare["exact"],"fresh old/current same-input bytes differ")
        old,cur=(b,c) if b["side"]=="old" else (c,b)
        paired.append({"stem":b["stem"],"old_ordinal":old["ordinal"],"current_ordinal":cur["ordinal"],"readback":compare,
                       "current_over_old_worker_wall":cur["worker_wall_ns"]/old["worker_wall_ns"],
                       "current_over_old_worker_tree_cpu":cur["worker_tree_cpu_seconds"]/old["worker_tree_cpu_seconds"],
                       "current_over_old_native_elapsed":cur["native_timings"]["native_elapsed_sum_ns"]/old["native_timings"]["native_elapsed_sum_ns"],
                       "current_over_old_archive_cpu":cur["archive_self_cpu_ns"]/old["archive_self_cpu_ns"],
                       "current_over_old_archive_wall":cur["archive_wall_ns"]/old["archive_wall_ns"]})
    jw(a.output/"report.json",{"status":"SCOPED_PAIRED_ORIGINAL_WORKERS_COMPLETE_NOT_COLD","old_cold_status":"COLD_SELFHOST_REPLAY_PASS",
        "current_cold_status":"FAIL","current_cold_exit":-9,"original_owner_caps_seconds":[180,3],"matching_current_cold_qualified":False,
        "scope":"exact original completed CLI-original and scalar-casts-modified phase worker requests; not full original concurrent campaign",
        "no_causal_speed_claim":True,"native_elapsed_sums_are_wall_receipts_not_native_CPU":True,
        "tree_cpu_scope":"RUSAGE_CHILDREN deltas of reaped worker and its reaped descendants",
        "original_archive_wall_includes_queue_delay":True,"new_archive_cpu_and_wall_measured_serially":True,
        "baselines":baseline_rows,"runs":rows,"pairs":paired,"authority":"DENY_ALL","default_changed":False})
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--base",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--pairs",type=int,choices=(1,2),required=True);p.add_argument("--child",action="store_true")
    a=p.parse_args();a.base=a.base.resolve();a.output=a.output.resolve()
    if a.child:child(a);return
    sys.path.insert(0,str(a.base/"1844-cold.cold/source"));from tools.hia_selfhost_process_owner import run_owned
    a.output.mkdir(mode=0o700);tmp=a.output/"tmp";tmp.mkdir(mode=0o700)
    env={"PATH":"/usr/bin:/bin","HOME":str(tmp),"TMPDIR":str(tmp),"LANG":"C.UTF-8","LC_ALL":"C.UTF-8","TZ":"UTC","PYTHONDONTWRITEBYTECODE":"1"}
    cmd=[sys.executable,"-I","-S","-B",str(Path(__file__).resolve()),"--child","--base",str(a.base),"--output",str(a.output/"candidate"),"--pairs",str(a.pairs)]
    owner=run_owned(cmd,cwd=a.output,env=env,stdout_path=a.output/"stdout.log",stderr_path=a.output/"stderr.log",
                    receipt_path=a.output/"process-owner.json",qualification_seconds=180,cleanup_seconds=3)
    report=a.output/"candidate/report.json";complete=(owner.get("status")=="OWNED_PROCESS_COMPLETED" and owner.get("returncode")==0 and owner.get("exit_observed_before_deadline") is True and owner.get("cleanup",{}).get("complete") is True and owner.get("cleanup",{}).get("observed_echild") is True)
    status="SCOPED_PAIRED_ORIGINAL_WORKERS_COMPLETE_NOT_COLD" if complete and report.is_file() else "SCOPED_PAIRED_DIAGNOSTIC_INCOMPLETE"
    jw(a.output/"qualification.json",{"status":status,"owner":owner,"report_sha256":sha_file(report) if report.is_file() else None,"current_cold_status":"FAIL","authority":"DENY_ALL"})
    need(complete and report.is_file(),"bounded paired diagnostic failed or timed out; preserve partial result")
if __name__=="__main__":main()

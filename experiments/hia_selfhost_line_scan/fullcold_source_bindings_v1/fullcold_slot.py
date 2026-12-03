#!/usr/bin/env python3
"""Observe four new, frozen original native-cold calls. Never changes product inputs."""
from __future__ import annotations
import argparse, errno, fcntl, hashlib, importlib.util, json, os, platform, resource
from pathlib import Path
import stat, struct, subprocess, sys, sysconfig, time, traceback
HERE=Path(__file__).resolve().parent
PLAN_PATH=HERE/"PLAN.json"
def require(ok,msg):
    if not ok: raise ValueError(msg)
def encoded(value):
    return (json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
def save(path,value):
    with Path(path).open("xb") as f:
        f.write(encoded(value));f.flush();os.fsync(f.fileno())
def ordinary(path):
    p=Path(path);a=p.lstat()
    require(stat.S_ISREG(a.st_mode) and a.st_nlink==1,"not an ordinary single-link file: "+str(p))
    raw=p.read_bytes();b=p.lstat()
    require(len(raw)==a.st_size and all(getattr(a,k)==getattr(b,k) for k in ("st_dev","st_ino","st_size","st_mode","st_mtime_ns","st_ctime_ns")),"file changed: "+str(p))
    return raw
def pin(path):
    p=Path(path);a=p.lstat();require(stat.S_ISREG(a.st_mode),"non-regular capture")
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1<<20),b""): h.update(b)
    z=p.lstat()
    require(all(getattr(a,k)==getattr(z,k) for k in ("st_dev","st_ino","st_mode","st_nlink","st_size","st_mtime_ns","st_ctime_ns")),"capture changed")
    return {"path":str(p),"bytes":a.st_size,"sha256":h.hexdigest(),"mode":stat.S_IMODE(a.st_mode)}
def git(source,*args):
    p=subprocess.run(["/usr/bin/git","-C",str(source),*args],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=60)
    require(p.returncode==0,"git read failed: "+repr(args)+": "+p.stderr.decode(errors="replace"))
    return p.stdout
def source_check(entry,output):
    t=time.monotonic();source=Path(entry["path"])
    require(git(source,"rev-parse","HEAD").decode().strip()==entry["head"],"source head differs")
    require(git(source,"rev-parse","HEAD^{tree}").decode().strip()==entry["tree"],"source tree differs")
    require(not git(source,"status","--porcelain=v1","-z","--untracked-files=all"),"source is not clean")
    require(not (source/".git/objects/info/alternates").exists(),"dependent object store")
    if "parent" in entry:
        require(git(source,"show","-s","--format=%P","HEAD").decode().strip()==entry["parent"],"delivery sole-parent differs")
    rows=[];total=0
    for line in git(source,"ls-tree","-rz","--full-tree","HEAD").split(b"\0"):
        if not line: continue
        left,name=line.split(b"\t",1);mode,kind,blob=left.decode().split()
        require(kind=="blob" and mode in ("100644","100755"),"nonregular tracked object")
        p=source/os.fsdecode(name);raw=ordinary(p);st=p.lstat()
        require(st.st_uid==os.getuid() and stat.S_IMODE(st.st_mode)==(0o755 if mode=="100755" else 0o644),"source protection differs: "+str(p))
        require(hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==blob,"physical Git blob differs: "+str(p))
        rows.append({"path":os.fsdecode(name),"mode":mode,"git_blob":blob,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()})
        total+=len(raw)
    require(len(rows)==entry["tracked_files"] and total==entry["tracked_bytes"],"source extent differs")
    save(output,rows)
    return {"head":entry["head"],"tree":entry["tree"],"files":len(rows),"bytes":total,"inventory":pin(output),"elapsed_seconds":time.monotonic()-t}
def host():
    fields={}
    for line in Path("/proc/cpuinfo").read_text().splitlines():
        if ":" in line:
            k,v=line.split(":",1)
            if k.strip() in ("model name","flags") and k.strip() not in fields: fields[k.strip()]=v.strip()
    return {"hostname":platform.node(),"machine":platform.machine(),"kernel":platform.release(),"libc":list(platform.libc_ver()),"cpu_count":os.cpu_count(),"affinity":sorted(os.sched_getaffinity(0)),"cpu":fields,"uid":os.getuid(),"gid":os.getgid(),"groups":os.getgroups(),"loadavg":list(os.getloadavg()),"rlimits":{k:list(resource.getrlimit(getattr(resource,k))) for k in dir(resource) if k.startswith("RLIMIT_") and isinstance(getattr(resource,k),int)}}
def stable_host(h):
    return {k:v for k,v in h.items() if k!="loadavg"}
def cgroup():
    lines=Path("/proc/self/cgroup").read_text()
    root=Path("/sys/fs/cgroup")/next(x.split("::",1)[1].lstrip("/") for x in lines.splitlines() if x.startswith("0::"))
    return {"membership":lines,"values":{n:(root/n).read_text() for n in ("cpu.max","cpu.stat","memory.max","memory.peak","pids.current") if (root/n).exists()}}
def environment(temp,plan):
    env=dict(os.environ);removed=sorted(k for k in env if k.startswith("HIA_"))
    for k in removed: env.pop(k,None)
    present="DBUS_SESSION_BUS_ADDRESS" in env
    for k in ("DBUS_SESSION_BUS_ADDRESS","PYTHONPATH","PYTHONHOME"): env.pop(k,None)
    env.update(PYTHONDONTWRITEBYTECODE="1",LD_LIBRARY_PATH=plan["interpreter"]["LD_LIBRARY_PATH"],TMPDIR=str(temp))
    return env,{"DBUS_SESSION_BUS_ADDRESS_was_present":present,"DBUS_SESSION_BUS_ADDRESS_removed_for_task":True,"ambient_HIA_override_names_removed":removed,"private_TMPDIR":str(temp),"global_policy_changed":False}
def interpreter(plan):
    expected=plan["interpreter"];actual=pin(Path(sys.executable).resolve())
    require(sys.version_info[:3]==(3,12,14),"wrong interpreter version")
    require(actual["sha256"]==expected["sha256"] and actual["bytes"]==expected["bytes"],"interpreter image differs")
    lib=Path(expected["LD_LIBRARY_PATH"])/"libpython3.12.so.1.0"
    require(pin(lib)["sha256"]=="1fa3c52ba5aa8f6b2852836a4bf6cbb23161f7cf379f6f19248d87124b28b38a","libpython differs")
    require(pin(fcntl.__file__)["sha256"]=="5697d04186dd2436a30904eea25b51c98507840acc0c2a1a49d1f37c909f2e49","fcntl image differs")
    return {"executable":actual,"libpython":pin(lib),"fcntl":pin(fcntl.__file__),"version":sys.version,"configuration":{k:sysconfig.get_config_var(k) for k in ("CONFIG_ARGS","PY_CFLAGS","PY_CFLAGS_NODIST","Py_DEBUG")}}
def memfd_control():
    fd=os.memfd_create("hia-line-scan-observer-control",os.MFD_CLOEXEC|os.MFD_ALLOW_SEALING)
    try:
        os.write(fd,b"native-cold-observer")
        mask=fcntl.F_SEAL_SEAL|fcntl.F_SEAL_SHRINK|fcntl.F_SEAL_GROW|fcntl.F_SEAL_WRITE
        fcntl.fcntl(fd,fcntl.F_ADD_SEALS,mask)
        require(fcntl.fcntl(fd,fcntl.F_GET_SEALS)==mask,"seal readback differs")
        try: os.write(fd,b"x")
        except OSError as exc: require(exc.errno==errno.EPERM,"wrong seal rejection")
        else: raise ValueError("sealed write unexpectedly succeeded")
        return {"seal_mask":mask,"write_rejected_errno":errno.EPERM}
    finally: os.close(fd)
def owner_receipt(path):
    raw=ordinary(path);require(raw[:8]==b"HIACOR01" and len(raw)>=256 and len(raw)%8==0,"invalid original owner receipt")
    w=struct.unpack("<"+"Q"*(len(raw)//8),raw)
    return {"file":pin(path),"words":list(w),"status":w[1],"returncode":w[9],"timed_out":w[10],"work_limit_seconds":w[6],"cleanup_limit_ns":w[7],"work_elapsed_ns":w[19]-w[4],"cleanup_elapsed_ns":w[23]-w[19],"final_scan_empty":w[12],"echild":w[13],"cleanup_timed_out":w[21],"leader_reaped":w[22],"remaining_processes":w[24]}
def owners_clean(rows):
    return len(rows)==2 and all(x["final_scan_empty"]==x["echild"]==x["leader_reaped"]==1 and x["cleanup_timed_out"]==0 and x["remaining_processes"]==0 and x["cleanup_elapsed_ns"]<=3000000000 for x in rows.values())
def readback(out,entry,plan):
    native=out/"qualified.native-cold";rp=out/"qualified.json";ip=out/"qualified.generations.json"
    r=json.loads(ordinary(rp));idx=json.loads(ordinary(ip))
    require(r["schema"]=="hepta.hia.selfhost-cold-replay.v2" and r["status"]=="NATIVE_COLD_SELFHOST_REPLAY_PASS" and r["returncode"]==0,"original native replay did not pass")
    require(r["qualification_wall_limit_seconds"]==180 and r["cleanup_wall_limit_seconds"]==3,"original inner budget changed")
    require(set(r["checks"])==set(plan["required_checks"]) and all(v is True for v in r["checks"].values()),"original qualification checks incomplete")
    require(len(r["phases"])==60 and sum(p["node_count"] for p in r["phases"])==479882,"phase/node count differs")
    require(all(p["sealed"] is True and p["cleanup_complete"] is True and p["returncode"]==0 and p["nodes_retained"]==p["node_count"] for p in r["phases"]),"unsealed phase")
    source=Path(entry["path"]);manifest=r["source_manifest"];require(len(manifest)==1882,"native source authority differs")
    for rel,digest in manifest.items():
        require(not Path(rel).is_absolute() and ".." not in Path(rel).parts,"unsafe source path")
        require(hashlib.sha256(ordinary(source/rel)).hexdigest()==digest,"native source bytes differ: "+rel)
    require(idx["schema"]=="hepta.hia.native-cold-generation-index.v1" and idx["source_head"]==entry["head"],"generation source-head differs")
    require(idx["native_report"]=={"path":str(rp),"bytes":rp.stat().st_size,"sha256":pin(rp)["sha256"]},"generation report binding differs")
    generations=[]
    require([x["name"] for x in idx["generations"]]==["B1","B2","B3"],"wrong generations")
    for row in idx["generations"]:
        p=native/"cold/qualification/base"/(row["name"]+".flat");q=pin(p)
        require(row["produced_image"]==str(p) and row["produced_bytes"]==q["bytes"]==entry["compiler_bytes"] and row["produced_sha256"]==q["sha256"]==entry["compiler_sha256"],"compiler generation differs")
        generations.append(q)
    require(r["generation_sha256"]==[entry["compiler_sha256"]]*3,"report compiler identity differs")
    files=[pin(p) for p in sorted(native.rglob("*")) if p.is_file()]
    save(out/"ALL-NATIVE-FILES.json",files)
    archives=[p for p in files if p["path"].endswith(".hiaqar")]
    all_journals=[p for p in files if p["path"].endswith(".hiaqj")]
    phase_root=native/"cold/qualification"
    journals=[p for p in all_journals if Path(p["path"]).is_relative_to(phase_root)]
    construction_journals=[p for p in all_journals if not Path(p["path"]).is_relative_to(phase_root)]
    require(all(Path(p["path"]).is_relative_to(phase_root) for p in archives),"archive domain mismatch")
    require(len(construction_journals)==7 and {p["path"] for p in construction_journals}=={str(native/"toolchain/build-evidence"/("s%d"%i)/"evidence.hiaqj") for i in range(7)} and all(p["bytes"]>0 for p in construction_journals),"construction journal domain mismatch")
    require(len(archives)==len(journals)==60,"missing original archives/journals")
    require(sorted(x["sha256"] for x in archives)==sorted(x["archive_sha256"] for x in r["phases"]),"archive hashes differ")
    require(sorted(x["sha256"] for x in journals)==sorted(x["journal_sha256"] for x in r["phases"]),"journal hashes differ")
    return {"cold_report":pin(rp),"generation_index":pin(ip),"generation_files":generations,"qualification_checks":r["checks"],"native_phase_nodes":479882,"phases":r["phases"],"all_native_original_files":{"files":len(files),"bytes":sum(x["bytes"] for x in files),"archives":60,"journals":60,"construction_journals":7,"construction_journal_pins":construction_journals,"inventory":pin(out/"ALL-NATIVE-FILES.json")},"original_report_wall_ns":{k:r[k] for k in ("nested_wall_elapsed_ns","cleanup_wall_elapsed_ns","wall_elapsed_ns")}}
def register(plan):
    root=Path(plan["root"]);root.mkdir(mode=0o700)
    require(platform.node()=="ai395" and platform.machine()=="x86_64" and len(os.sched_getaffinity(0))==32,"wrong frozen host")
    require(stable_host(host())==stable_host(json.loads(encoded(host()))),"host JSON roundtrip differs")
    actual_owner=pin(plan["outer_owner"]["copy_path"])
    require(actual_owner["bytes"]==plan["outer_owner"]["bytes"] and actual_owner["sha256"]==plan["outer_owner"]["sha256"],"original owner differs")
    reg={"schema":"hepta.hia.selfhost-line-scan-nduv5-fullcold-registration.v1","status":"FROZEN_NOT_EXECUTED","frozen_unix_ns":time.time_ns(),"plan":pin(PLAN_PATH),"driver":pin(__file__),"host":host(),"cgroup":cgroup(),"interpreter":interpreter(plan),"memfd_control":memfd_control(),"outer_owner":actual_owner,"source_checks":{},"native_calls":0,"models_executed":False}
    for lane,entry in plan["sources"].items(): reg["source_checks"][lane]=source_check(entry,root/(lane+"-source-inventory.json"))
    save(HERE/"FROZEN-REGISTRATION.json",reg)
    print(json.dumps({"status":reg["status"],"registration":pin(HERE/"FROZEN-REGISTRATION.json"),"native_calls":0}),flush=True)
def run_slot(plan,slot):
    require(1<=slot<=4,"invalid slot");root=Path(plan["root"]);lane=plan["order"][slot-1];entry=plan["sources"][lane]
    regraw=ordinary(HERE/"FROZEN-REGISTRATION.json");reg=json.loads(regraw)
    require(reg["driver"]["sha256"]==pin(__file__)["sha256"] and reg["plan"]["sha256"]==pin(PLAN_PATH)["sha256"],"registration changed")
    require(stable_host(host())==stable_host(reg["host"]),"actual host/ISA/limits changed")
    require(interpreter(plan)==reg["interpreter"],"actual interpreter changed")
    previous=[]
    for i in range(1,slot):
        p=root/("slot-%d-%s"%(i,plan["order"][i-1]))/"REPORT.json";r=json.loads(ordinary(p))
        require(r.get("native_cold_invoked") is True and r.get("cleanup_confirmed") is True,"previous slot not terminal and clean")
        previous.append(pin(p))
    lock=root/"ACTIVE-NATIVE-SLOT";fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    os.write(fd,encoded({"slot":slot,"pid":os.getpid(),"started_unix_ns":time.time_ns()}));os.fsync(fd);os.close(fd)
    out=root/("slot-%d-%s"%(slot,lane));out.mkdir(mode=0o700)
    started=time.monotonic();result={"schema":"hepta.hia.selfhost-line-scan-nduv5-fullcold-slot.v1","slot":slot,"lane":lane,"status":"HOLD","whole_cold_pass":False,"native_cold_invoked":False,"cleanup_confirmed":False,"attempt_reused":False,"performance_improvement_claimed":False,"source_head":entry["head"],"source_tree":entry["tree"],"registration":pin(HERE/"FROZEN-REGISTRATION.json"),"host_before":host(),"cgroup_before":cgroup(),"prior_slots":previous,"started_unix_ns":time.time_ns(),"cost_scope":plan["costs"]}
    try:
        result["source_before"]=source_check(entry,out/"SOURCE-BEFORE.json")
        tmp=out/"private-tmp";tmp.mkdir(mode=0o700)
        env,envrecord=environment(tmp,plan);result["environment"]=envrecord
        require(pin(plan["outer_owner"]["copy_path"])["sha256"]==plan["outer_owner"]["sha256"],"original owner changed")
        spec=importlib.util.spec_from_file_location("original_owned_child",plan["outer_owner"]["copy_path"]);owner=importlib.util.module_from_spec(spec);spec.loader.exec_module(owner)
        argv=[plan["interpreter"]["path"],"-B","tools/replay_hia_native_cold.py","--output",str(out/"qualified.json")]
        result["argv"]=argv;save(out/"STARTED.json",{"argv":argv,"slot":slot,"lane":lane,"registration_sha256":hashlib.sha256(regraw).hexdigest(),"started_unix_ns":time.time_ns()})
        usage0=resource.getrusage(resource.RUSAGE_CHILDREN);clock=time.monotonic();result["native_cold_invoked"]=True
        try: result["outer_owned_process"]=owner.run_child(argv,out/"original-cli-owned",cwd=entry["path"],env=env,wall_seconds=756)
        finally:
            result["CLI_wall_seconds"]=time.monotonic()-clock;usage1=resource.getrusage(resource.RUSAGE_CHILDREN)
            result["child_rusage_delta"]={k:getattr(usage1,k)-getattr(usage0,k) for k in ("ru_utime","ru_stime","ru_inblock","ru_oublock","ru_nvcsw","ru_nivcsw")}
            result["child_maxrss_high_water_kib"]=usage1.ru_maxrss
        post=time.monotonic();result.update(readback(out,entry,plan));result["post_readback_seconds"]=time.monotonic()-post
        result["status"]="PASS";result["whole_cold_pass"]=True
    except BaseException as exc:
        result["error"]={"type":type(exc).__name__,"message":str(exc),"traceback":traceback.format_exc()}
    finally:
        receipt=out/"original-cli-owned/process.json"
        if receipt.exists(): result["outer_owned_process"]=json.loads(ordinary(receipt))
        raw={}
        for name in ("toolchain","cold"):
            p=out/"qualified.native-cold"/name/"process-owner.receipt"
            if p.exists():
                try: raw[name]=owner_receipt(p)
                except BaseException as exc: result.setdefault("readback_errors",[]).append(name+": "+str(exc))
        result["raw_owners"]=raw
        outer=result.get("outer_owned_process",{})
        result["cleanup_confirmed"]=(outer.get("cleanup_confirmed") is True and outer.get("exact_child_echild") is True and owners_clean(raw))
        if result["whole_cold_pass"]:
            if not result["cleanup_confirmed"] or any(x["status"]!=0 or x["returncode"]!=0 or x["timed_out"]!=0 or x["work_limit_seconds"]!=180 or x["cleanup_limit_ns"]!=3000000000 or x["work_elapsed_ns"]>180000000000 for x in raw.values()):
                result["status"]="HOLD";result["whole_cold_pass"]=False;result["raw_owner_admission_failed"]=True
        try:
            result["source_after"]=source_check(entry,out/"SOURCE-AFTER.json")
            require(result["source_before"]["inventory"]["sha256"]==result["source_after"]["inventory"]["sha256"],"source inventory changed")
        except BaseException as exc:
            result["source_after_error"]=str(exc);result["status"]="HOLD";result["whole_cold_pass"]=False
        result["cgroup_after"]=cgroup();result["host_after"]=host();result["observer_elapsed_seconds"]=time.monotonic()-started
        save(out/"REPORT.json",result)
        if result["cleanup_confirmed"]: lock.unlink()
    print(json.dumps({"slot":slot,"lane":lane,"status":result["status"],"whole_cold_pass":result["whole_cold_pass"],"cleanup_confirmed":result["cleanup_confirmed"],"report":pin(out/"REPORT.json"),"owners":{k:{n:v[n] for n in ("status","returncode","work_elapsed_ns","cleanup_elapsed_ns")} for k,v in result["raw_owners"].items()}}),flush=True)
    return 0 if result["whole_cold_pass"] else 1
def main():
    p=argparse.ArgumentParser();p.add_argument("--register",action="store_true");p.add_argument("--slot",type=int);a=p.parse_args()
    require(a.register!=(a.slot is not None),"choose registration or one slot")
    plan=json.loads(ordinary(PLAN_PATH))
    if a.register: register(plan);return 0
    return run_slot(plan,a.slot)
if __name__=="__main__":
    raise SystemExit(main())

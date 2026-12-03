"""Isolated unchanged GNU adapter calls; preserves original source, 20/10-second limits."""
from __future__ import annotations
import ast
import hashlib
import json
import os
from pathlib import Path
import re
import resource
import signal
import stat
import struct
import subprocess
import threading
import platform
import sys
import time
import traceback
import types

ROOT=Path(__file__).resolve().parent
PINS={
"build_hia_agent_batch_commit.py":(8492,"7f1672b7bf694bb2c495ed1eb04a30fd80432a389ac00e59a0df5c0e0157520b"),
"build_hia_sqlite_pager.py":(10864,"a84834fdc9848904f2ab34a12ae2e8b732080a94acdb02180e2c0320cb48edbe"),
"generate_hia_native_filter.py":(25090,"27f3987cf94d33fca43dbfd23948d78cf9f9448dc565bf487e30891672dbcb80"),
"hia_scalar_reference_syscalls.S":(5893,"87c032ab7328e9c494e99ec1aeef8f80f1b152e96a82a480e31fa4e7bd486f5b"),
"scalar_reference_cli_packer.hepta":(27543,"c788702c8418cdbe94f7d1699e13d0bb3e6f48830ffacaebeaa09b730886aec7"),
}
def pin(raw):
    return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def source():
    values={}
    for name,(size,digest) in PINS.items():
        p=ROOT/"inputs"/name
        before=p.stat();raw=p.read_bytes();after=p.stat()
        assert (before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns,before.st_ctime_ns)==(
            after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns)
        assert len(raw)==size and hashlib.sha256(raw).hexdigest()==digest
        values[name]=raw
    return values
def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2)+"\n").encode()
    with path.open("xb") as f:
        f.write(raw);f.flush();os.fsync(f.fileno())
    assert path.read_bytes()==raw
    return pin(raw)
def sample(pid):
    values={}
    for name in ("stat","status","io","wchan","syscall","limits","maps"):
        try:
            p=Path("/proc")/str(pid)/name
            with p.open("rb") as f:raw=f.read(65537)
            assert len(raw)<=65536
            values[name]={"raw":raw.decode("ascii","strict"),**pin(raw)}
        except (OSError,AssertionError,UnicodeError) as e:
            values[name]={"error":type(e).__name__,"errno":getattr(e,"errno",None)}
    return values

def worker():
    before=source()
    output=ROOT/"actual-calls"
    output.mkdir(mode=0o700)
    calls=[]
    real_run=subprocess.run
    real_popen=subprocess.Popen
    active=[]
    class ObservedPopen(real_popen):
        def __init__(self,*args,**kwargs):
            begun=time.monotonic_ns()
            super().__init__(*args,**kwargs)
            active.append(self)
            self.diag={"pid":str(self.pid),"spawn_started_ns":str(begun),
                       "spawn_returned_ns":str(time.monotonic_ns()),
                       "initial_proc":sample(self.pid),"interval_proc":[]}
            self.observer_stop=threading.Event()
            def observe():
                origin=time.monotonic()
                for offset in (0.05,0.15,0.5,1.0,2.0,4.0,8.0,9.5):
                    if self.observer_stop.wait(max(0,origin+offset-time.monotonic())):
                        return
                    self.diag["interval_proc"].append({
                        "requested_offset_seconds":offset,
                        "observed_ns":str(time.monotonic_ns()),"proc":sample(self.pid)})
            self.observer_thread=threading.Thread(target=observe,daemon=True)
            self.observer_thread.start()
    def run(command,**kwargs):
        index=len(calls)
        assert 0<=index<4
        expected=(20,10,10,10)[index]
        assert kwargs["timeout"]==expected and kwargs["check"] is True
        assert kwargs["cwd"]==output
        assert kwargs["env"]==({"PATH":"","LANG":"C","LC_ALL":"C"} if index==0
                              else {"PATH":"","LC_ALL":"C"})
        commands=[
            ["/usr/bin/prlimit","--cpu=10:10","--as=268435456:268435456",
             "--stack=8388608:8388608","--fsize=1048576:1048576","--core=0:0",
             "--","/usr/bin/as","--64","-o","hia_scalar_reference_syscalls.S.o",
             "hia_scalar_reference_syscalls.S"],
            ["/usr/bin/readelf","-r","hia_scalar_reference_syscalls.S.o"],
            ["/usr/bin/nm","--target=elf64-x86-64","-n","hia_scalar_reference_syscalls.S.o"],
            ["/usr/bin/objcopy","-O","binary","-j",".text","hia_scalar_reference_syscalls.S.o","adapter.text.bin"]]
        assert command==commands[index]
        row={"index":index,"command":command,"timeout_seconds":expected,"environment":kwargs["env"]}
        calls.append(row)
        ru0=resource.getrusage(resource.RUSAGE_CHILDREN);started=time.monotonic_ns()
        old_count=len(active)
        try:
            result=real_run(command,**kwargs)
            row["returncode"]=result.returncode
            for name,value in (("stdout",result.stdout),("stderr",result.stderr)):
                if value is not None:
                    path=output/("command-"+str(index)+"."+name)
                    path.write_bytes(value)
                    row[name]={"path":str(path),**pin(value)}
            return result
        except BaseException as error:
            row["error"]={"type":type(error).__name__,"message":str(error)}
            for name in ("stdout","stderr"):
                raw=getattr(error,name,None)
                if type(raw) is bytes:
                    path=output/("command-"+str(index)+".partial."+name)
                    path.write_bytes(raw)
                    row["partial_"+name]={"path":str(path),**pin(raw)}
            raise
        finally:
            row["elapsed_ns"]=str(time.monotonic_ns()-started)
            ru1=resource.getrusage(resource.RUSAGE_CHILDREN)
            row["own_children_resource_delta"]={
                "user_cpu_seconds":ru1.ru_utime-ru0.ru_utime,
                "system_cpu_seconds":ru1.ru_stime-ru0.ru_stime,
                "minor_faults":ru1.ru_minflt-ru0.ru_minflt,
                "major_faults":ru1.ru_majflt-ru0.ru_majflt,
                "voluntary_context_switches":ru1.ru_nvcsw-ru0.ru_nvcsw,
                "involuntary_context_switches":ru1.ru_nivcsw-ru0.ru_nivcsw}
            assert len(active)==old_count+1
            child=active[-1]
            child.observer_stop.set()
            child.observer_thread.join(timeout=1)
            row["periodic_observer_terminal"]=not child.observer_thread.is_alive()
            row["process"]={**child.diag,"observed_returncode":child.poll(),
                            "terminal_proc":sample(child.pid)}
            save(output/("command-"+str(index)+".json"),row)
    subprocess.Popen=ObservedPopen
    namespace={"Path":Path,"subprocess":types.SimpleNamespace(run=run,DEVNULL=subprocess.DEVNULL),
               "os":os,"OBJECT_LIMIT":1<<20,"sha256":hashlib.sha256}
    extracted={}
    def define(filename,names):
        tree=ast.parse(before[filename])
        for name in names:
            matches=[x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name==name]
            assert len(matches)==1
            original=ast.get_source_segment(before[filename].decode(),matches[0])
            extracted[name]={"source":filename,**pin(original.encode()),
                             "original_ast_unmodified":filename!="build_hia_agent_batch_commit.py" or name!="assemble_adapter"}
            exec(compile(ast.Module(body=matches,type_ignores=[]),filename,"exec"),namespace)
    define("build_hia_sqlite_pager.py",("write_new","assemble"))
    define("build_hia_agent_batch_commit.py",("digest","assemble_adapter","adapter_layout"))
    report={"schema":"hepta.original-adapter-nm-isolated-diagnostic.v3",
        "variant":"explicit-elf64-x86-64",
        "candidate_source_delta":"one --target=elf64-x86-64 argument in nm command only",
        "source_head":"5cd0aac79eb88481930ff777cbcce5a566b5ab9a",
        "original_ci_run":47063566790,"original_ci_job":144104759314,
        "additional_original_failure":{"run":47057505391,"job":144084473362},
        "scope":{"isolated_original_adapter_calls":True,"full_original_generator_run":False,
                 "old_ci_failure_reclassified":False,"original_ci_timeout_cause_proven":False,
                 "native_execution":False,"whole_Core_qualified":False},
        "python":sys.version,"platform":platform.uname()._asdict(),
        "observer":{"periodic_proc_offsets_seconds":[0.05,0.15,0.5,1,2,4,8,9.5],
                    "original_command_timeouts_unchanged":True,
                    "sampler_can_affect_timing":True,"diagnostic_qualifies_no_original_gate":True},
        "sources":{name:pin(raw) for name,raw in before.items()},
        "original_functions":extracted,"calls":calls}
    try:
        tools={}
        for name in ("prlimit","as","readelf","nm","objcopy"):
            path=Path("/usr/bin")/name
            resolved=path.resolve(strict=True)
            raw=resolved.read_bytes()
            tools[name]={"path":str(path),"resolved":str(resolved),"mode":oct(resolved.stat().st_mode&0o777),
                         "owner":resolved.stat().st_uid,**pin(raw)}
        report["actual_tools"]=tools
        stub,holes,identity=namespace["adapter_layout"](
            output,"tools/hia_scalar_reference_syscalls.S",before["hia_scalar_reference_syscalls.S"],
            {"reference":"reference_call_hole"})
        marker=b"fn adapter_binding() -> () effects() entry(entry)\nblock entry()\n"
        packer=before["scalar_reference_cli_packer.hepta"]
        assert packer.count(marker)==1
        tail=packer.split(marker,1)[1].splitlines()
        assert len(tail)==12 and tail[-2:]==[b"  ret()",b"end"]
        values=[]
        for index,line in enumerate(tail[:-2]):
            match=re.fullmatch(rb'  word'+str(index).encode()+rb':u64 = const\(\) \{"value":([0-9]+)\}',line)
            assert match is not None
            values.append(int(match.group(1)))
        admitted_source,admitted_text,size,hole=struct.unpack("<32s32s2Q",struct.pack("<10Q",*values))
        assert admitted_source==hashlib.sha256(before["hia_scalar_reference_syscalls.S"]).digest()
        assert admitted_text==hashlib.sha256(stub).digest()
        assert size==len(stub) and holes=={"reference":hole}
        report.update(status="ISOLATED_ORIGINAL_CALLS_MATCH_CHECKED_IN_BINDING",
                      text=pin(stub),holes=holes,object_sha256=identity,
                      checked_in_packer_binding={"source_sha256":admitted_source.hex(),
                        "text_sha256":admitted_text.hex(),"text_bytes":size,"reference_hole":hole})
        returncode=0
    except BaseException as error:
        report.update(status="ISOLATED_DIAGNOSTIC_FAILED",
                      error={"type":type(error).__name__,"message":str(error),"traceback":traceback.format_exc()})
        returncode=1
    finally:
        subprocess.Popen=real_popen
        assert source()==before
        report["sources_after"]={name:pin(raw) for name,raw in source().items()}
        report["files"]={str(path.relative_to(output)):pin(path.read_bytes())
                         for path in output.iterdir() if path.is_file()}
        report["all_observed_children_terminal"]=all(p.poll() is not None for p in active)
        save(ROOT/"report.json",report)
    return returncode

def main():
    if sys.argv[1:]==["--worker"]:
        return worker()
    assert sys.argv[1:]==[]
    begun=time.monotonic()
    proc=subprocess.Popen([sys.executable,"-I","-B",str(Path(__file__).resolve()),"--worker"],
        stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
    receipt={"schema":"hepta.nm-isolated-diagnostic-owner.v1","pid":str(proc.pid),
             "work_budget_seconds":60,"cleanup_budget_seconds":3}
    try:
        stdout,stderr=proc.communicate(timeout=60)
        receipt["status"]="TERMINAL"
    except subprocess.TimeoutExpired as error:
        receipt["status"]="DIAGNOSTIC_HOLD_TIMEOUT"
        receipt["partial_stdout"]=pin(error.stdout or b"")
        receipt["partial_stderr"]=pin(error.stderr or b"")
        if proc.poll() is None and os.getpgid(proc.pid)==proc.pid:
            os.killpg(proc.pid,signal.SIGKILL)
        cleanup_started=time.monotonic()
        try:
            stdout,stderr=proc.communicate(timeout=3)
            receipt["cleanup_seconds"]=time.monotonic()-cleanup_started
        except subprocess.TimeoutExpired as cleanup:
            stdout,stderr=cleanup.stdout or b"",cleanup.stderr or b""
            receipt["cleanup_complete"]=False
            receipt["status"]="DIAGNOSTIC_HOLD_CLEANUP"
    receipt.update(returncode=proc.poll(),wall_seconds=time.monotonic()-begun,
                   stdout=pin(stdout),stderr=pin(stderr))
    (ROOT/"owner.stdout").write_bytes(stdout);(ROOT/"owner.stderr").write_bytes(stderr)
    save(ROOT/"owner.json",receipt)
    print(json.dumps(receipt,sort_keys=True),flush=True)
    return 0 if receipt["status"]=="TERMINAL" and receipt["returncode"]==0 else 1

if __name__=="__main__":
    raise SystemExit(main())

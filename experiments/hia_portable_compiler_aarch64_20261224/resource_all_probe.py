"""Actual host+guest exact original per-process limits only, with no compiler loaded."""
import argparse,hashlib,json,os,resource,subprocess
from pathlib import Path
sha=lambda b:hashlib.sha256(b).hexdigest()
VALUES={"Max core file size":0,"Max cpu time":10,"Max address space":256<<20,"Max stack size":8<<20,"Max file size":16<<20,"Max open files":32}
RLIMITS=((resource.RLIMIT_CORE,0),(resource.RLIMIT_CPU,10),(resource.RLIMIT_AS,256<<20),(resource.RLIMIT_STACK,8<<20),(resource.RLIMIT_FSIZE,16<<20),(resource.RLIMIT_NOFILE,32))
def host_limits(pid):
    rows=Path(f"/proc/{pid}/limits").read_text().splitlines();result={}
    for k,v in VALUES.items():
        s=next(x for x in rows if x.startswith(k+" "));parts=s[len(k):].strip().split()
        result[k]={"soft":parts[0],"hard":parts[1],"exact":parts[0]==parts[1]==str(v)}
    return result
def setup():
    for k,v in RLIMITS:resource.setrlimit(k,(v,v))
    os.nice(10)
def main():
    a=argparse.ArgumentParser(description=__doc__)
    for k in ("qemu","sysroot","probe","output"):a.add_argument("--"+k,type=Path,required=True)
    n=a.parse_args();q=n.qemu.resolve();root=n.sysroot.resolve();probe=n.probe.resolve();out=n.output.resolve();out.mkdir(exist_ok=False)
    assert sha(q.read_bytes())=="73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943"
    env={k:v for k,v in os.environ.items() if not k.startswith(("QEMU_","LD_"))}
    p=subprocess.Popen([str(q),"-cpu","max","-L",str(root),"-E","LD_LIBRARY_PATH=/lib",str(probe)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env,preexec_fn=setup)
    try:host=host_limits(p.pid)
    except (FileNotFoundError,StopIteration):host=None
    o,e=p.communicate(timeout=15);(out/"guest.stdout").write_bytes(o);(out/"guest.stderr").write_bytes(e)
    lines=o.decode().splitlines();rows=[];dumpable=None
    for line in lines:
        if line.startswith("dumpable "):dumpable=[int(x) for x in line.split()[1:]]
        else:
            k,w,s,err,g,soft,hard=map(int,line.split())
            rows.append({"resource":k,"requested":w,"set":s,"errno":err,"get":g,"soft":soft,"hard":hard,"exact":s==g==0 and w==soft==hard})
    report={"actual_exit":p.returncode,"actual_host_limits":host,"actual_guest_limits":rows,"actual_guest_dumpable_set_get":dumpable,"all_original_numeric_limits_exact_host_guest":p.returncode==0 and host is not None and all(v["exact"] for v in host.values()) and len(rows)==6 and all(r["exact"] for r in rows) and dumpable==[0,0],"exact_probe_sha256":sha(probe.read_bytes()),"actual_stdout_sha256":sha(o),"actual_stderr_sha256":sha(e),"actual_stderr":e.decode(errors="replace"),"compiler_invoked":False}
    (out/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n");print(json.dumps(report,sort_keys=True))
if __name__=="__main__":main()

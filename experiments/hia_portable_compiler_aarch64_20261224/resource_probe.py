"""Independent actual QEMU resource-only probe, never loads any compiler."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")

import argparse,hashlib,json,os,resource,subprocess,time
from pathlib import Path
sha=lambda b:hashlib.sha256(b).hexdigest()
QEMU="73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943"
LIBC="ce67859ef338d8558a7fd7cff9a1effe5677ff9f7eea90641a2c051c51fab7ac"
LOADER="393ca646b316f6cb31dc82dc72becff344bf6491458f98c07036fea73f1db55e"
LIMIT=256<<20
def main():
    a=argparse.ArgumentParser(description=__doc__)
    for k in ("qemu","sysroot","probe","output"):a.add_argument("--"+k,type=Path,required=True)
    a.add_argument("--probe-profile",choices=("historical","dot-gcc14-rebuild"),default="historical")
    n=a.parse_args();q=n.qemu.resolve();root=n.sysroot.resolve();probe=n.probe.resolve();out=n.output.resolve()
    assert sha(probe.read_bytes())=='e2b87156a4aef38a83b7156fa33cc295a89c3b6eddfe3098697b5883c9f7a14f' if n.probe_profile=="historical" else sha(probe.read_bytes())=='b617f0a792d0063bfcce8796c39f7dfb9630a53a75908556e92461fb79d3065d'
    assert (sha(q.read_bytes()),sha((root/"lib/libc.so.6").read_bytes()),sha((root/"lib/ld-linux-aarch64.so.1").read_bytes()))==(QEMU,LIBC,LOADER)
    rows=[]
    out.mkdir(exist_ok=False)
    env={k:v for k,v in os.environ.items() if not k.startswith(("QEMU_","LD_"))}
    for capped in (False,True):
        def setup():
            resource.setrlimit(resource.RLIMIT_CORE,(0,0))
            if capped:resource.setrlimit(resource.RLIMIT_AS,(LIMIT,LIMIT))
            os.nice(10)
        p=subprocess.Popen([str(q),"-cpu","max","-L",str(root),"-E","LD_LIBRARY_PATH=/lib",str(probe)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env,preexec_fn=setup)
        # Read actual host process resource limit independently, while child
        # still runs. If too fast, record unavailable instead of assuming.
        host=None
        try:
            line=next(x for x in Path(f"/proc/{p.pid}/limits").read_text().splitlines() if x.startswith("Max address space"))
            parts=line.split();host={"soft":parts[3],"hard":parts[4]}
        except (FileNotFoundError,ProcessLookupError,StopIteration):pass
        o,e=p.communicate(timeout=15);tag="host-256m" if capped else "guest-only";(out/(tag+".stdout")).write_bytes(o);(out/(tag+".stderr")).write_bytes(e)
        guest=json.loads(o) if o else None
        rows.append({"name":tag,"actual_exit":p.returncode,"host_cap_requested":LIMIT if capped else None,"actual_host_address_space_readback":host,"actual_guest_readback":guest,"actual_stderr":e.decode(errors="replace"),"actual_stdout_sha256":sha(o),"actual_stderr_sha256":sha(e),"compiler_invoked":False})
    report={"actual_resource_only_probes":rows,"exact_qemu_sha256":QEMU,"actual_probe_sha256":sha(probe.read_bytes()),"expected_original_address_limit":LIMIT,
            "exact_host_guest_address_preflight_pass":all(r["actual_exit"]==0 and r["actual_guest_readback"] and r["actual_guest_readback"]["after_soft"]==LIMIT and r["actual_guest_readback"]["after_hard"]==LIMIT and r["actual_host_address_space_readback"]=={"soft":str(LIMIT),"hard":str(LIMIT)} for r in rows if r["host_cap_requested"] is not None),"compiler_invoked":False}
    (out/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n");print(json.dumps(report,sort_keys=True))
if __name__=="__main__":main()

"""Exact original compiler f0 guest test only after dual host/guest resource gate."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")

import argparse,hashlib,json,os,platform,resource,select,shutil,subprocess,time
from pathlib import Path
from resource_all_probe import host_limits,setup
sha=lambda b:hashlib.sha256(b).hexdigest()
EXPECTED={
 "qemu":"73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943","libc":"ce67859ef338d8558a7fd7cff9a1effe5677ff9f7eea90641a2c051c51fab7ac","loader":"393ca646b316f6cb31dc82dc72becff344bf6491458f98c07036fea73f1db55e",
 "observer":"6e62cdf632dc4d43a27bfe20a3467979b48e4c5c33f00eb1c17b2b215042de4f","dso":"9118c4fc087fe8780c5b2c1ec463e2bf095b598419199354b3c57bb12fbeedff"}
PROBE_PROFILE="dot-gcc14-named-objects"
OBSERVER_PROFILES={"historical":EXPECTED["observer"],PROBE_PROFILE:"f9ec9d5d5cea79de2ffe9857fef84b9abc15cc03c2cc0423fdd0845ce7ca6191"}
def selected_inputs(profile):
    return dict(EXPECTED,observer=OBSERVER_PROFILES[profile])
def source_pins():
    here=Path(__file__).resolve().parent
    assert sha((here/"observer.c").read_bytes())=="cb38ecc186641895258e7810187898495598379e3a5c01b529ec6daac6503689"
    assert sha((here.parent/"hia_linux_arm64_ndu_emulated_20261224/observer.S").read_bytes())=="46b37d2673dc22ba8fececb708d0fe45b2903bf452fd8843f44e175efc1e2d8b"
def read_ready(proc,deadline):
    # No unbounded readline after a partial message. Read exactly the fixed
    # prefix, byte by byte, under the original 5-second readiness deadline.
    want=b"ORIGINAL_RESOURCE_GATES_READY\n";data=b""
    while len(data)<len(want):
        remaining=deadline-time.monotonic()
        if remaining<=0:break
        ready,_,_=select.select([proc.stdout],[],[],remaining)
        if not ready:break
        byte=os.read(proc.stdout.fileno(),1)
        if not byte:break
        data+=byte
        if not want.startswith(data):break
    return data

CAP=1<<20;LIMIT=256<<20
CASES={
 "bytesum":("bytesum.hepta","74bbcc3a6e0ac0962ec32017f4d8c971c91bca0f53c3de7846d65de6194ce4ae",CAP,CAP,0,1549,"73ccc6835e2bb924795067013ff83c7757e9cb859d3f36a27060eb16f879d794"),
 "backward":("backward.hepta","86830c0946c115af65b93655461cdeb28fc6593af1c96e493a33174eabb13566",CAP,CAP,0,1676,"4f78b04f2874fac1057747ffe0d5ea93c00a9f7acf54ddd2b352c56257df822e"),
 "unknown-opcode":("unknown-opcode.hepta","bd8b90e31a0742605996072b16c0aa12bc6fc217aea86c0cc5ddec8a4470f683",CAP,CAP,0,0xffffffff,None),
 "short-output":("bytesum.hepta","74bbcc3a6e0ac0962ec32017f4d8c971c91bca0f53c3de7846d65de6194ce4ae",1548,CAP,0,0xfffffffe,None),
 "short-workspace":("selfhost.hepta","30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35",CAP,1024,0,0xfffffffe,None),
 "selfhost":("selfhost.hepta","30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35",CAP,CAP,0x5a,628108,"b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96")}
def main():
    a=argparse.ArgumentParser(description=__doc__)
    for k in ("qemu","sysroot","observer","dso","cases","output"):a.add_argument("--"+k,type=Path,required=True)
    a.add_argument("--case",required=True,choices=tuple(CASES))
    a.add_argument("--observer-profile",choices=tuple(OBSERVER_PROFILES),default="historical")
    n=a.parse_args();out=n.output.resolve();prefix=n.sysroot.resolve();paths={k:getattr(n,k).resolve() for k in ("qemu","observer","dso")};paths.update(libc=prefix/"lib/libc.so.6",loader=prefix/"lib/ld-linux-aarch64.so.1")
    source_pins();selected=selected_inputs(n.observer_profile)
    assert platform.machine()=="x86_64" and {k:sha(v.read_bytes()) for k,v in paths.items()}==selected
    avail=int(next(x.split()[1] for x in Path("/proc/meminfo").read_text().splitlines() if x.startswith("MemAvailable:")))*1024
    assert not out.exists() and avail>=1<<30 and shutil.disk_usage(out.parent).free>=int(3.5*(1<<30))
    fn,source_sha,cap,workspace,fill,wanted,produced_sha=CASES[n.case];src=n.cases.resolve()/fn;assert sha(src.read_bytes())==source_sha
    out.mkdir();raw=out/"output.bin";ws=out/"workspace.bin"
    cmd=[str(paths["qemu"]),"-cpu","max","-L",str(prefix),"-E","LD_LIBRARY_PATH=/lib",str(paths["observer"]),str(paths["dso"]),str(src),str(raw),str(ws),str(cap),str(workspace),str(fill),str(paths["libc"])]
    env={k:v for k,v in os.environ.items() if not k.startswith(("QEMU_","LD_"))}
    start=time.monotonic();p=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env,preexec_fn=setup)
    gate=False;host=None;line=b"";timed_out=False
    try:
        line=read_ready(p,start+5)
        if line==b"ORIGINAL_RESOURCE_GATES_READY\n":
            host=host_limits(p.pid)
            gate=all(v["exact"] for v in host.values())
        # Observer cannot call f0 before receiving an affirmative Y. A failed
        # exact host readback or absent guest readiness closes stdin instead.
        o,e=p.communicate(input=b"Y" if gate else b"",timeout=max(0.1,20-(time.monotonic()-start)))
    except (subprocess.TimeoutExpired,OSError,StopIteration):
        timed_out=True;p.kill();o,e=p.communicate(timeout=5)
    (out/"guest.stdout").write_bytes(line+o);(out/"guest.stderr").write_bytes(e)
    report={"case":n.case,"original_source_sha256":source_sha,"source_bytes":len(src.read_bytes()),"capacity":cap,"workspace_size":workspace,"workspace_fill":fill,"actual_exit":p.returncode,"timed_out":timed_out,"actual_guest_resource_ready":line==b"ORIGINAL_RESOURCE_GATES_READY\n","actual_independent_host_all_original_limits":host,"f0_gate_authorized":gate,"output_present":raw.exists(),"workspace_present":ws.exists(),"actual_stdout_sha256":sha(line+o),"actual_stderr_sha256":sha(e),"actual_stderr":e.decode(errors="replace")[-500:],"expected_original_core_u32":wanted,"expected_original_x64_image_sha256":produced_sha,"exact_inputs":selected,"observer_profile":n.observer_profile,"native_arm64_selfhosting":False,"production":False}
    if p.returncode==0 and gate and raw.exists() and ws.exists() and not e:
        actual=json.loads(o);b=raw.read_bytes();w=ws.read_bytes()
        assert len(b)==cap and len(w)==workspace and actual["source_unchanged"] and actual["actual_abi_guards"] and actual["x18_unchanged"] and actual["loaded_hia_glibc_before_after"] and actual["actual_original_numeric_process_bounds"]
        result=actual["core_u32"];matches=actual["abi_status"]==0 and result==wanted
        if produced_sha is None:matches=matches and b==b"\xa5"*cap
        else:matches=matches and sha(b[:result])==produced_sha and b[result:]==b"\xa5"*(cap-result)
        report.update(actual_result=actual,actual_output_sha256=sha(b),actual_workspace_sha256=sha(w),actual_produced_sha256=sha(b[:result]) if produced_sha is not None and result<=cap else None,
                      exact_original_expected_bytes=bool(matches),output_tail_or_refusal_unchanged=(b if produced_sha is None else b[result:])==b"\xa5"*(cap if produced_sha is None else max(0,cap-result)))
    else:report["exact_original_expected_bytes"]=False
    assert {k:sha(v.read_bytes()) for k,v in paths.items()}==selected and sha(src.read_bytes())==source_sha
    (out/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n");print(json.dumps(report,sort_keys=True))
    if not report["exact_original_expected_bytes"]:raise SystemExit(1)
if __name__=="__main__":main()

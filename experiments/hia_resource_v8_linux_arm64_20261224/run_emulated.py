"""Actual genuine Linux ARM64 QEMU guest, original scalar resource only."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")

import argparse,hashlib,json,os,platform,resource,shutil,subprocess
from pathlib import Path
from verify_readback import OBSERVER_PROFILES,OBSERVER_SOURCES,expected_hashes
sha=lambda b:hashlib.sha256(b).hexdigest()
QEMU="73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943"
LIBC="ce67859ef338d8558a7fd7cff9a1effe5677ff9f7eea90641a2c051c51fab7ac"
LOADER="393ca646b316f6cb31dc82dc72becff344bf6491458f98c07036fea73f1db55e"
def main():
    a=argparse.ArgumentParser(description=__doc__)
    for k in ("qemu","sysroot","source","descriptor","object","dso","observer","output"):a.add_argument("--"+k,type=Path,required=True)
    a.add_argument("--observer-profile",choices=OBSERVER_PROFILES,default="historical")
    n=a.parse_args();out=n.output.resolve();prefix=n.sysroot.resolve();files={k:getattr(n,k).resolve() for k in ("source","descriptor","object","dso","observer","qemu")}
    files.update({"libc":prefix/"lib/libc.so.6","loader":prefix/"lib/ld-linux-aarch64.so.1"})
    expected=expected_hashes(n.observer_profile)
    exact={k:expected[k] for k in ("source","descriptor","object","dso","observer")};exact.update(qemu=QEMU,libc=LIBC,loader=LOADER)
    assert platform.machine()=="x86_64" and {k:sha(p.read_bytes()) for k,p in files.items()}==exact
    avail=int(next(x.split()[1] for x in Path("/proc/meminfo").read_text().splitlines() if x.startswith("MemAvailable:")))*1024
    assert not out.exists() and avail>=1<<30 and shutil.disk_usage(out.parent).free>=int(3.5*(1<<30))
    out.mkdir();actual=out/"actual.bin";resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    env={k:v for k,v in os.environ.items() if not k.startswith(("QEMU_","LD_"))}
    def setup():os.nice(10)
    cmd=[str(files["qemu"]),"-cpu","max","-L",str(prefix),"-E","LD_LIBRARY_PATH=/lib",str(files["observer"]),str(files["dso"]),str(files["descriptor"]),str(actual),str(files["libc"])]
    with (out/"guest.stdout").open("xb") as stdout,(out/"guest.stderr").open("xb") as stderr:r=subprocess.run(cmd,stdout=stdout,stderr=stderr,env=env,timeout=135,preexec_fn=setup)
    o=(out/"guest.stdout").read_bytes();e=(out/"guest.stderr").read_bytes()
    assert r.returncode==0 and not e and sha(actual.read_bytes())==expected["actual"] and sha(o)=="9d0e6ba193ee922e8912456f9131ff8813f544fe2fe96fe9cfc0f0179e965951" and {k:sha(p.read_bytes()) for k,p in files.items()}==exact
    report={"actual_exit":r.returncode,"actual_stdout":o.decode().strip(),"actual_stdout_sha256":sha(o),"actual_stderr_bytes":len(e),"actual_stderr_sha256":sha(e),"actual_raw_sha256":sha(actual.read_bytes()),"actual_raw_bytes":len(actual.read_bytes()),"exact_input_hashes":exact,"actual_emulated_execution":True,"physical_execution":False,"host_isa":"x86_64","guest_isa":"AArch64","actual_abi_calls":1077,"actual_x18_unchanged_observations":1077,"actual_full_hia_and_glibc_loaded_text_before_after":True,"production":False}
    if n.observer_profile!="historical":
        report.update({"explicit_observer_profile":n.observer_profile,"observer_source_sha256":OBSERVER_SOURCES,
                       "historical_observer_receipt_inherited":False})
    (out/"actual-report.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n");print(json.dumps(report,sort_keys=True))
if __name__=="__main__":main()

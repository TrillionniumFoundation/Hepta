"""Actual isolated QEMU Linux AArch64 user-mode glibc observer, never hardware claim."""
from pathlib import Path
import argparse,hashlib,json,os,platform,re,resource,shutil,struct,subprocess,sys

def sha(b):return hashlib.sha256(b).hexdigest()
def need(v,msg):
    if not v:raise ValueError(msg)
EXPECTED={"qemu":"73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943",
          "libc":"ce67859ef338d8558a7fd7cff9a1effe5677ff9f7eea90641a2c051c51fab7ac",
          "loader":"393ca646b316f6cb31dc82dc72becff344bf6491458f98c07036fea73f1db55e",
          "dso":"5a2a668ec34aa4dbb9f2827bd6307762ea99ff24a8820cfc0d8ec2cc7f396fea",
          "observer":"b8bf3eeebb1dc60e8db7bfbbbb1494abbaf0ed57f537f388090845b3c514463e",
          "cases":"ade00f661385aaf3cf9d64c2c1939c07c4990aac9f8eadbacd6e6aeb699e94ef"}
OBSERVER_PROFILES=("historical","dot-gcc14-named-objects")
NAMED_OBSERVER_SHA="05c215a37aa24de376d064027685938afc5749b82702fb8d4fe2d93e679d523d"
OBSERVER_SOURCES={"observer.c":"fcaffad79ba5b49beec56d52eeade8edec396f4635064b806b93dbadf3e6cf17",
                  "observer.S":"46b37d2673dc22ba8fececb708d0fe45b2903bf452fd8843f44e175efc1e2d8b"}

def expected_hashes(profile):
    need(profile in OBSERVER_PROFILES,"explicit exact observer profile")
    result=dict(EXPECTED)
    if profile=="dot-gcc14-named-objects":
        here=Path(__file__).resolve().parent
        need(all(sha((here/p).read_bytes())==want for p,want in OBSERVER_SOURCES.items()),
             "exact independently compiled observer source")
        result["observer"]=NAMED_OBSERVER_SHA
    return result

def compare(corpus,actual):
    need(corpus[:16]==actual[:16] and actual[:8]==b"HLNXUV91","actual original corpus identity")
    n=struct.unpack_from("<Q",actual,8)[0];need(n==11,"exact case count")
    p=q=16;rows=[]
    for i in range(n):
        which,rn,on,bn,decode,budget,wanted,expected_n=struct.unpack_from("<8Q",corpus,p);p+=64+rn+bn
        expected=corpus[p:p+expected_n];p+=expected_n
        a=struct.unpack_from("<4Q",actual,q);q+=32
        result=actual[q:q+a[2]];q+=a[2]
        need(a==(i,wanted,expected_n,1) and result==expected,"all actual guest response/refusal bytes")
        rows.append({"index":i,"entry":which,"status":wanted,"response_bytes":expected_n,"response_sha256":sha(result),"guest_abi_guards":True})
    need(p==len(corpus) and q==len(actual),"whole original case and guest output")
    return rows

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for k in ("qemu","sysroot","dso","observer","cases","output"):ap.add_argument("--"+k,type=Path,required=True)
    ap.add_argument("--observer-profile",choices=OBSERVER_PROFILES,default="historical")
    a=ap.parse_args();out=a.output.resolve();out.mkdir(exist_ok=False)
    expected=expected_hashes(a.observer_profile)
    paths={k:getattr(a,k).resolve() for k in ("qemu","dso","observer","cases")}
    prefix=a.sysroot.resolve();paths.update({"libc":prefix/"lib/libc.so.6","loader":prefix/"lib/ld-linux-aarch64.so.1"})
    need(platform.machine()=="x86_64" and {k:sha(v.read_bytes()) for k,v in paths.items()}==expected,"exact approved genuine host emulator/target runtime and artifacts")
    avail=int(next(x.split()[1] for x in Path("/proc/meminfo").read_text().splitlines() if x.startswith("MemAvailable:")))*1024
    need(avail>=1<<30 and shutil.disk_usage(out).free>=128<<20,"actual emulation resource floor")
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    actual=out/"actual.bin"
    command=[str(paths["qemu"]),"-cpu","max","-L",str(prefix),"-E","LD_LIBRARY_PATH=/lib",
             str(paths["observer"]),str(paths["dso"]),str(paths["cases"]),str(actual),str(paths["libc"])]
    # QEMU is explicit; no binfmt or native fallback. Nice only this owned child.
    env={k:v for k,v in os.environ.items() if not k.startswith(("QEMU_","LD_"))}
    def setup():os.nice(10)
    with (out/"guest.stdout").open("xb") as stdout,(out/"guest.stderr").open("xb") as stderr:
        r=subprocess.run(command,stdout=stdout,stderr=stderr,env=env,timeout=450,preexec_fn=setup)
    o=(out/"guest.stdout").read_bytes();e=(out/"guest.stderr").read_bytes()
    print(json.dumps({"actual_exit":r.returncode,"stdout":o.decode(errors="replace"),"stderr":e.decode(errors="replace")[-4000:]}),flush=True)
    need(r.returncode==0,"actual guest refused/failed")
    need({k:sha(v.read_bytes()) for k,v in paths.items()}==expected,"exact input artifacts after guest")
    raw=actual.read_bytes();rows=compare(paths["cases"].read_bytes(),raw)
    report={"schema":"hepta.audit.linux-aarch64-ndu-actual-qemu-user-glibc.v1","actual_emulated_execution":True,
             "physical_execution":False,"host_isa":"x86_64","guest_isa":"AArch64","target":"aarch64-unknown-linux-gnu",
             "exact_input_hashes":expected,"actual_guest_calls":len(rows),"actual_accepted":sum(x["response_bytes"]>0 for x in rows),
             "actual_refused":sum(x["response_bytes"]==0 for x in rows),"actual_raw_sha256":sha(raw),"actual_raw_bytes":len(raw),
             "actual_stdout_sha256":sha(o),"actual_stderr_sha256":sha(e),"actual_rows":rows,
             "guest_full_hia_and_glibc_loaded_text_before_after":True,"actual_guest_guard_and_abi_checks":True,
             "production_activated":False,"authority":"DENY_ALL"}
    if a.observer_profile!="historical":
        report.update({"explicit_observer_profile":a.observer_profile,
                       "observer_source_sha256":OBSERVER_SOURCES,"historical_observer_receipt_inherited":False})
    (out/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print(json.dumps({k:v for k,v in report.items() if k!="actual_rows"},sort_keys=True))
if __name__=="__main__":main()

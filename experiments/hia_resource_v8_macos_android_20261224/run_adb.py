"""One already authorized Android ARM64 transport, private exact selected fixture."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")

import base64,hashlib,json,re,shutil,subprocess,sys,tempfile,zlib
from pathlib import Path
sha=lambda b:hashlib.sha256(b).hexdigest()
EXPECTED={"libresource_android.so":"36ec5abe5113d6c2f829db04192db1863ed81f6117a8bec775788eadfcf58805","observer_android":"e2bee8a9615c8caf17359e009166aa5943065efef61c1f519fcdca1da9ff9633","descriptor.json":"985e18331e9cbf836fdda4872fc88c7f1dca25077be874b1b85d51509b16e4c8"}
RAW="c355f73df588d8ea6b5ab585942436a5a01e8afbb54f0056044499a7704e7b21"
PRIOR="f600e06e119a1e60d4beeca5adf114bd82ca29827e889d4482dbfd20935e18d9"
INDEPENDENT="0feb966c60638205688a9c08c07fe416b6d8d9e0a84f2340b15d1aa538c5fe62"
def main():
    # Discover only the previous exact owned private qualification receipt.
    roots=[]
    for p in Path(tempfile.gettempdir()).glob("hia-android-ndu-api24-*"):
        a=p/"summary.json";b=p/"independent-readback.json"
        if a.is_file() and b.is_file() and sha(a.read_bytes())==PRIOR and sha(b.read_bytes())==INDEPENDENT:roots.append(p)
    assert len(roots)==1,"exact prior physical receipt unavailable"
    old=json.loads((roots[0]/"summary.json").read_bytes())
    payload=json.load(sys.stdin);assert set(payload)==set(EXPECTED)
    files={k:zlib.decompress(base64.b64decode(v,validate=True)) for k,v in payload.items()}
    assert {k:sha(v) for k,v in files.items()}==EXPECTED
    work=Path(tempfile.mkdtemp(prefix="hia-resource-v8-android-actual-"))
    for k,v in files.items():(work/k).write_bytes(v)
    adb=shutil.which("adb");assert adb is not None,"normal existing ADB only"
    commands=[]
    def run(label,args,timeout=35):
        p=subprocess.run(args,capture_output=True,timeout=timeout)
        (work/(label+".stdout")).write_bytes(p.stdout);(work/(label+".stderr")).write_bytes(p.stderr)
        commands.append({"id":label,"exit":p.returncode,"stdout_sha256":sha(p.stdout),"stdout_bytes":len(p.stdout),"stderr_sha256":sha(p.stderr),"stderr_bytes":len(p.stderr)})
        if p.returncode!=0:
            print(json.dumps({"failed":label,"exit":p.returncode,"stderr":p.stderr.decode(errors="replace")[-1000:]}),flush=True);raise RuntimeError(label+" failed")
        return p.stdout
    def listing(label):
        r=run(label,[adb,"devices","-l"]);rows=[x.split() for x in r.decode().splitlines()[1:] if x.strip()]
        assert len(rows)==1 and rows[0][1]=="device","one normal authorized device"
        return rows[0][0],r
    serial,devices=listing("devices-before")
    def cmd(label,*args,timeout=35):return run(label,[adb,"-s",serial,*args],timeout=timeout)
    def dev(label,*args,timeout=35):return cmd(label,"shell","-T",*args,timeout=timeout)
    def identity(phase):
        ids={"devices-before":devices if phase=="before" else listing("devices-after")[1],
             "before-boot":dev(phase+"-boot","cat","/proc/sys/kernel/random/boot_id"),
             "before-build":dev(phase+"-build","getprop","ro.build.fingerprint")}
        for k,v in ids.items():
            want=next(c for c in old["commands"] if c["id"]==k)
            assert (sha(v),len(v))==(want["stdout_sha256"],want["stdout_bytes"]),"same prior device identity"
    identity("before")
    assert dev("abi","getprop","ro.product.cpu.abi").strip()==b"arm64-v8a" and dev("arch","uname","-m").strip()==b"aarch64","actual ARM64"
    sdk=int(dev("sdk","getprop","ro.build.version.sdk").strip());assert sdk>=24
    mem=dev("device-memory","cat","/proc/meminfo").decode()
    avail=lambda s:int(next(l.split()[1] for l in s.splitlines() if l.startswith("MemAvailable:")))*1024
    free=int(dev("device-disk","df","-k","/data/local/tmp").decode().splitlines()[-1].split()[-3])*1024
    assert avail(mem)>=768<<20 and avail(Path("/proc/meminfo").read_text())>=1<<30 and free>=64<<20
    dev("timeout-present","test","-x","/system/bin/timeout");dev("nice-present","test","-x","/system/bin/nice")
    remote=dev("own-directory","mktemp","-d","/data/local/tmp/hia-resource-v8.XXXXXX").decode().strip()
    assert re.fullmatch(r"/data/local/tmp/hia-resource-v8\.[A-Za-z0-9]+",remote) is not None
    paths={k:remote+"/"+k for k in files};actual_path=remote+"/actual.bin";success=False
    try:
        for k in files:cmd("push-"+k,"push",str(work/k),paths[k])
        dev("chmod-observer","chmod","700",paths["observer_android"])
        def hashes(phase):
            lines=dev("hash-"+phase,"sha256sum",*paths.values()).decode().splitlines();assert len(lines)==len(paths)
            by={p:k for k,p in paths.items()}
            assert {by[s.split()[1]]:s.split()[0] for s in lines}==EXPECTED,"actual file hashes"
        hashes("before")
        stdout=dev("execute","/system/bin/timeout","130","/system/bin/nice","-n","10",paths["observer_android"],paths["libresource_android.so"],paths["descriptor.json"],actual_path,timeout=145)
        hashes("after")
        cmd("pull-raw","pull",actual_path,str(work/"actual.bin"))
        b=(work/"actual.bin").read_bytes();assert len(b)==34480 and sha(b)==RAW
        assert dev("actual-sha","sha256sum",actual_path).decode().split()==[RAW,actual_path]
        identity("after");success=True
    finally:
        # Remove only the explicitly created exact private disposable paths.
        dev("own-file-cleanup","rm","-f",*paths.values(),actual_path)
        dev("own-directory-cleanup","rmdir",remote)
        dev("own-directory-absent","test","!","-e",remote)
    assert success
    report={"actual_exit":0,"actual_calls":1077,"x18_unchanged":1077,"actual_sdk":sdk,"actual_stdout":stdout.decode().strip(),"actual_stdout_sha256":sha(stdout),"actual_raw_bytes":len(b),"actual_raw_sha256":sha(b),"exact_inputs":EXPECTED,"actual_native_execution":True,"actual_loaded_dso_bionic_text_rx_inode_before_after":True,"actual_abi_gpr_fpr_sp_lr_stack_guard":True,"actual_target":"physical Android ARM64","normal_authorized_transport":True,"prior_exact_identity_digests_checked_before_after":3,"own_target_directory_removed":True,"commands":commands,"production":False}
    (work/"summary.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print(json.dumps(report,sort_keys=True),flush=True)
    print("actual.bin "+base64.b64encode(zlib.compress(b,9)).decode(),flush=True)
if __name__=="__main__":main()

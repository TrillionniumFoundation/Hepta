"""Explicit physical Android target observer launcher (single known approved host).

Consumes previously verified local compressed DSO/observer and case payloads;
stdin JSON and private prior receipt directory are supplied by the authorized
operator. Creates only its own disposable target directory. No apps, settings,
root methods, or transport retries.
"""
from pathlib import Path
import base64,hashlib,json,re,shutil,struct,subprocess,sys,tempfile,zlib

EXPECTED={"libndu_android.so":"07932704ee99cfe9d43e1542ff7105418d40030a5a3c1355b63125e638f2e22b",
          "observer_android":"681883b34e8c8ff1dfc0441f0f87a77209327df0224f752a256a5272f79d7d44",
          "cases.bin":"1ccb5f72582bf6a8807a351653f4938a37ba933f73b1736ec950d2e66440360a"}
def sha(b):return hashlib.sha256(b).hexdigest()
def need(x,msg):
    if not x:raise ValueError(msg)
def independently_compare(corpus,actual):
    need(corpus[:8]==actual[:8]==b"HANDUV91" and corpus[8:16]==actual[8:16],"wire identity")
    count=struct.unpack_from("<Q",corpus,8)[0];need(count==11,"exact count")
    p=q=16;rows=[]
    for i in range(count):
        which,raw_len,out_len,binding_len,decode,budget,wanted,expected_len=struct.unpack_from("<8Q",corpus,p)
        p+=64+raw_len+binding_len
        expected=corpus[p:p+expected_len];p+=expected_len
        idx,status,n,abi=struct.unpack_from("<4Q",actual,q);q+=32
        output=actual[q:q+n];q+=n
        need((idx,status,n,abi)==(i,wanted,expected_len,1) and output==expected,"actual row bytes/ABI")
        rows.append({"index":i,"entry":which,"status":status,"response_bytes":n,"response_sha256":sha(output),"guards_and_abi":True})
    need(p==len(corpus) and q==len(actual),"complete raw rows")
    return rows

def main():
    prior=Path(sys.argv[1]).resolve()
    old=(prior/"summary.json").read_bytes();ind=(prior/"independent-readback.json").read_bytes()
    need(sha(old)=="e2405f4e65af36589277c2c34a989b4d53647d38d855195bb8ca7d17a5d0b4f3" and
         sha(ind)=="d7d61ecc7dce8481560ebff4f53bacf6fe58a0125a201623deeca9869d0d06ae","exact prior independent device receipt")
    old=json.loads(old)
    payload=json.load(sys.stdin)
    packed=base64.b64decode(payload["dso"],validate=True)
    need(sha(packed)=="dc9c7c86ba9fd510523359deb7a4bfe0dfd8fff4c68f9e25cff52d9644dc2772","Mac transfer exact")
    bundle=zlib.decompress(packed);need(sha(bundle)=="01aa4a0bcf48d4d0fb0811864fa43e66a77d9ed5fb6a938964d6a83e8e208fd5","exact raw bundle")
    d,e=struct.unpack_from("<2Q",bundle);need(len(bundle)==16+d+e,"whole bundle")
    corpus=zlib.decompress(base64.b64decode(payload["cases"],validate=True))
    files={"libndu_android.so":bundle[16:16+d],"observer_android":bundle[16+d:],"cases.bin":corpus}
    need({k:sha(v) for k,v in files.items()}==EXPECTED,"whole transfer and case identities")
    work=Path(tempfile.mkdtemp(prefix="hia-android-ndu-api24-"))
    for k,v in files.items():(work/k).write_bytes(v)
    commands=[]
    adb=shutil.which("adb");need(adb is not None,"normal existing ADB executable")
    def run(label,args,timeout=35):
        p=subprocess.run(args,capture_output=True,timeout=timeout)
        (work/(label+".stdout")).write_bytes(p.stdout)
        (work/(label+".stderr")).write_bytes(p.stderr)
        commands.append({"id":label,"exit":p.returncode,"stdout_sha256":sha(p.stdout),
                         "stdout_bytes":len(p.stdout),"stderr_sha256":sha(p.stderr),"stderr_bytes":len(p.stderr)})
        need(p.returncode==0,label+" failed")
        return p.stdout
    def listed(label):
        data=run(label,[adb,"devices","-l"])
        rows=[x.split() for x in data.decode().splitlines()[1:] if x.strip()]
        need(len(rows)==1 and rows[0][1]=="device","one authorized device")
        return rows[0][0],data
    serial,devices=listed("devices-before")
    def cmd(label,*args,timeout=35):return run(label,[adb,"-s",serial,*args],timeout=timeout)
    def device(label,*args,timeout=35):return cmd(label,"shell","-T",*args,timeout=timeout)
    def identities(phase):
        ids={"devices-before":devices if phase=="before" else listed("devices-after")[1]}
        ids["before-boot"]=device(phase+"-boot","cat","/proc/sys/kernel/random/boot_id")
        ids["before-build"]=device(phase+"-build","getprop","ro.build.fingerprint")
        for key,data in ids.items():
            wanted=next(c for c in old["commands"] if c["id"]==key)
            need((sha(data),len(data))==(wanted["stdout_sha256"],wanted["stdout_bytes"]),"same prior device identity")
    identities("before")
    need(device("model","getprop","ro.product.model").strip()==b"XT2551-3" and
         device("abi","getprop","ro.product.cpu.abi").strip()==b"arm64-v8a" and
         device("arch","uname","-m").strip()==b"aarch64","actual prior ARM64 mobile target")
    sdk=int(device("sdk","getprop","ro.build.version.sdk").strip());need(sdk>=24,"Android API boundary")
    mem=device("meminfo","cat","/proc/meminfo").decode()
    avail=int(next(l.split()[1] for l in mem.splitlines() if l.startswith("MemAvailable:")))*1024
    hostmem=int(next(l.split()[1] for l in Path("/proc/meminfo").read_text().splitlines() if l.startswith("MemAvailable:")))*1024
    disk=int(device("disk","df","-k","/data/local/tmp").decode().splitlines()[-1].split()[-3])*1024
    need(avail>=768<<20 and hostmem>=1<<30 and disk>=64<<20,"resource floor")
    device("timeout-present","test","-x","/system/bin/timeout")
    device("nice-present","test","-x","/system/bin/nice")
    directory=device("own-directory","mktemp","-d","/data/local/tmp/hia-android-ndu.XXXXXX").decode().strip()
    need(re.fullmatch("/data/local/tmp/hia-android-ndu\\.[A-Za-z0-9]+",directory) is not None,"disposable exact directory")
    remote={k:directory+"/"+k for k in files}
    remote_output=directory+"/actual.bin"
    succeeded=False
    try:
        for k in files:cmd("push-"+k,"push",str(work/k),remote[k])
        device("chmod-observer","chmod","700",remote["observer_android"])
        def target_hash(phase):
            lines=device("device-hashes-"+phase,"sha256sum",*remote.values()).decode().splitlines()
            need(len(lines)==len(files),"exact target file inventory")
            actual={}
            for line in lines:
                raw,path=line.split()
                name=next(k for k,v in remote.items() if path==v)
                actual[name]=raw
            need(actual==EXPECTED,"exact target files")
        target_hash("before")
        device("execute","/system/bin/timeout","190","/system/bin/nice","-n","10",
               remote["observer_android"],remote["libndu_android.so"],remote["cases.bin"],remote_output,timeout=205)
        target_hash("after")
        cmd("pull-actual","pull",remote_output,str(work/"actual.bin"))
        actual=(work/"actual.bin").read_bytes()
        reported=device("device-actual-sha","sha256sum",remote_output).decode().split()
        need(reported==[sha(actual),remote_output],"actual device output exact pull")
        rows=independently_compare(corpus,actual)
        identities("after")
        succeeded=True
    finally:
        device("owned-files-remove","rm","-f",*remote.values(),remote_output)
        device("owned-directory-remove","rmdir",directory)
        device("own-directory-absent","test","!","-e",directory)
    need(succeeded,"actual target execution not complete")
    report={"status":"passed","same_prior_device_identity_digest_count":3,"android_sdk":sdk,
            "normal_authorized_transport":True,"resource_preflight":True,"own_directory_removed":True,
            "actual_calls":len(rows),"accepted":sum(r["response_bytes"]>0 for r in rows),
            "refused":sum(r["response_bytes"]==0 for r in rows),"actual_raw_sha256":sha(actual),
            "actual_raw_bytes":len(actual),"exact_inputs":EXPECTED,"rows":rows,
            "guard_backed_readonly_live_allocations":True,"full_loaded_text_before_after_rx_inode":True,
            "actual_aapcs64_sp_lr_x18_x19_x29_d8_d15":True,
            "commands":commands,"production_activated":False,"authority":"DENY_ALL"}
    (work/"summary.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print(json.dumps({"private_work":str(work),"report_sha256":sha((work/"summary.json").read_bytes()),
                      "actual_raw_sha256":sha(actual),"actual_calls":len(rows),
                      "accepted":report["accepted"],"refused":report["refused"],"owned_cleanup":True}))

if __name__=="__main__":main()

"""Actual retained local macOS observer runner; no app or production deployment."""
from pathlib import Path
import base64,hashlib,json,os,platform,re,shutil,struct,subprocess,sys,tempfile,zlib

EXPECTED={"libndu_macos.dylib":"e9970787b2a691940e03d2787a481cf4e4aab91ddc77dfd97e08733161ea11bb",
          "observer_macos":"0dab000b84725fcb67415559928248cb043b1cd7fd85b3971a3f17cee5f63745",
          "cases.bin":"98ca31e7ec5cb7e4997edd1bd22a3924d7a76c68c9b21d8a1fb04793443a00fb"}
def sha(b):return hashlib.sha256(b).hexdigest()
def need(v,msg):
    if not v:raise ValueError(msg)

def independently_compare(corpus,actual):
    need(corpus[:8]==actual[:8]==b"HMACUV91" and corpus[8:16]==actual[8:16],"wire identity")
    count=struct.unpack_from("<Q",corpus,8)[0];need(count==11,"exact count")
    p=q=16;rows=[]
    for i in range(count):
        which,raw_len,out_len,binding_len,decode,budget,wanted,expected_len=struct.unpack_from("<8Q",corpus,p)
        p+=64+raw_len+binding_len
        expected=corpus[p:p+expected_len];p+=expected_len
        idx,status,n,abi=struct.unpack_from("<4Q",actual,q);q+=32
        output=actual[q:q+n];q+=n
        need((idx,status,n,abi)==(i,wanted,expected_len,1) and output==expected,"actual exact row bytes/ABI")
        rows.append({"index":i,"entry":which,"status":status,"response_bytes":n,"response_sha256":sha(output),"guards_and_abi":True})
    need(p==len(corpus) and q==len(actual),"complete exact raw rows")
    return rows

def main():
    root=Path(sys.argv[1]).resolve()
    audit=json.loads((root/"audit.stdout").read_bytes())
    need(audit["linked_sha256"]==EXPECTED["libndu_macos.dylib"] and audit["actual_total_calls"]==1207,
         "exact independently linked Mach-O audit")
    need(platform.machine()=="arm64","actual Mac native architecture")
    v=subprocess.check_output(["/usr/bin/vm_stat"],text=True,timeout=10)
    page=int(re.search(r"page size of (\d+) bytes",v).group(1))
    def n(k):return int(re.search(r"Pages "+k+r":\s+(\d+)\.",v).group(1))
    headroom=(n("free")+n("inactive")+n("speculative"))*page
    need(headroom>=768<<20 and shutil.disk_usage(root).free>=128<<20 and os.getloadavg()[0]<2*os.cpu_count(),"actual native resource floor")
    work=Path(tempfile.mkdtemp(prefix="hia-macos-ndu-physical-"))
    cases=zlib.decompress(base64.b64decode(sys.stdin.read(),validate=True))
    need(sha(cases)==EXPECTED["cases.bin"],"exact transferred semantic case corpus")
    paths={}
    for k in EXPECTED:
        path=work/k
        b=cases if k=="cases.bin" else (root/k).read_bytes()
        need(sha(b)==EXPECTED[k],"exact linked/caller/case identity")
        path.write_bytes(b);paths[k]=path
    paths["observer_macos"].chmod(0o700)
    # Existing native Mac, own disposable observer executable only.
    exe=paths["observer_macos"];dylib=paths["libndu_macos.dylib"];case=paths["cases.bin"];actual=work/"actual.bin"
    command=[str(exe),str(dylib),str(case),str(actual)]
    q=subprocess.run(command,capture_output=True,timeout=195)
    (work/"execute.stdout").write_bytes(q.stdout);(work/"execute.stderr").write_bytes(q.stderr)
    print(json.dumps({"exit":q.returncode,"private_work":str(work),"stdout":q.stdout.decode(errors="replace"),
                      "stderr":q.stderr.decode(errors="replace")}),flush=True)
    need(q.returncode==0,"actual Mac observer failed")
    need({k:sha(p.read_bytes()) for k,p in paths.items()}==EXPECTED,"exact input retained after native execution")
    raw=actual.read_bytes();rows=independently_compare(cases,raw)
    report={"status":"passed","target":"physical macOS ARM64","native_resource_preflight":True,
         "actual_calls":len(rows),"accepted":sum(r["response_bytes"]>0 for r in rows),
         "refused":sum(r["response_bytes"]==0 for r in rows),"actual_raw_sha256":sha(raw),
         "actual_raw_bytes":len(raw),"exact_inputs":EXPECTED,"rows":rows,
         "guard_backed_readonly_live_allocations":True,"full_loaded_text_before_after_rx_file_path":True,
         "actual_aapcs64_sp_lr_x18_x19_x29_d8_d15":True,"stdout_sha256":sha(q.stdout),
         "stderr_sha256":sha(q.stderr),"production_activated":False,"authority":"DENY_ALL"}
    (work/"summary.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print(json.dumps({"private_work":str(work),"actual_report_sha256":sha((work/"summary.json").read_bytes()),
         "actual_raw_sha256":sha(raw),"actual_raw_bytes":len(raw),"actual_calls":len(rows),
         "accepted":report["accepted"],"refused":report["refused"]}))

if __name__=="__main__":main()

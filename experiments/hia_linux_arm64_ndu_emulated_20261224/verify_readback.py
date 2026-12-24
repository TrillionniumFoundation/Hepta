"""Independent persisted Linux QEMU guest observation and original raw cases."""
from pathlib import Path
import argparse,hashlib,json,struct
from run_emulated import OBSERVER_PROFILES,OBSERVER_SOURCES,expected_hashes,need

def sha(b):return hashlib.sha256(b).hexdigest()

def main():
    a=argparse.ArgumentParser(description=__doc__)
    for k in ("qemu","sysroot","dso","observer","cases","expected","actual"):a.add_argument("--"+k,type=Path,required=True)
    a.add_argument("--observer-profile",choices=OBSERVER_PROFILES,default="historical")
    a=a.parse_args();r=a.actual;raw=(r/"report.json").read_bytes();report=json.loads(raw)
    if a.observer_profile!="historical":
        need(report.get("explicit_observer_profile")==a.observer_profile and
             report.get("observer_source_sha256")==OBSERVER_SOURCES and
             report.get("historical_observer_receipt_inherited") is False,"actual explicit new observer profile")
    else:
        need("explicit_observer_profile" not in report,"historical report only")
    need(report["actual_emulated_execution"] and not report["physical_execution"] and report["actual_guest_calls"]==11,"exact actual emulation scope")
    paths={k:getattr(a,k) for k in ("qemu","dso","observer","cases")}
    paths.update({"libc":a.sysroot/"lib/libc.so.6","loader":a.sysroot/"lib/ld-linux-aarch64.so.1"})
    need({k:sha(v.read_bytes()) for k,v in paths.items()}==report["exact_input_hashes"]==expected_hashes(a.observer_profile),"all exact retained emulator/target/input artifacts")
    corpus=a.cases.read_bytes();expected=json.loads(a.expected.read_bytes())
    actual=(r/"actual.bin").read_bytes();stdout=(r/"guest.stdout").read_bytes();stderr=(r/"guest.stderr").read_bytes()
    need(sha(actual)==report["actual_raw_sha256"]=="9e36f54751421eef5e82035bba23adca1056541e62dc98b1f5fe091bd557012d"
         and len(actual)==66220 and sha(stdout)==report["actual_stdout_sha256"] and not stderr,"actual guest and terminal bytes")
    need(actual[:16]==corpus[:16] and actual[:8]==b"HLNXUV91","exact original case header")
    p=q=16;rows=[]
    for i in range(11):
        which,n,on,bn,decode,budget,wanted,expected_n=struct.unpack_from("<8Q",corpus,p);p+=64
        request=corpus[p:p+n];p+=n;binding=corpus[p:p+bn];p+=bn;want=corpus[p:p+expected_n];p+=expected_n
        row=struct.unpack_from("<4Q",actual,q);q+=32;got=actual[q:q+row[2]];q+=row[2]
        prior=expected["cases"][i];d=report["actual_rows"][i]
        need(row==(i,wanted,expected_n,1) and got==want and sha(got)==d["response_sha256"]==prior["expected_linux_arm64_output_sha256"],
             "actual guest output exact expected target-specific bytes")
        need(sha(request)==prior["wire_sha256"] and prior["exact_original_receipt_or_refusal"],"exact original request receipt")
        if expected_n:
            j=json.loads(got)
            need(j["identity"]["provider_binding_digest"]==expected["linux_arm64_binding_digest"]==
                sha(b"hepta.hia.experimental.ndu-one-owner-provider-binding.v1\0"+binding),"exact genuine Linux target-specific identity")
        rows.append({"index":i,"id":prior["id"],"status":wanted,"bytes":expected_n,"sha256":sha(got)})
    need(p==len(corpus) and q==len(actual),"full original corpus and guest raw rows")
    lines=stdout.decode().splitlines()
    need(len(lines)==13 and lines[0]=="actual loaded glibc 2.41 text exact before" and
         lines[-1]=="complete 11 actual emulated normal/refusal calls; loaded HIA/glibc text before/after; GPR,FP,SP,LR and guards exact; x18 unchanged observations 11",
         "actual complete guest terminal observation")
    for i,row in enumerate(rows):
        need(lines[i+1]==f"case {i} status {row['status']} response {row['bytes']} abi_canary_loaded_ok","actual exact ordered guest row")
    print(json.dumps({"actual_report_sha256":sha(raw),"actual_raw_sha256":sha(actual),"raw_bytes":len(actual),"actual_guest_cases":rows,
         "six_exact_input_files":True,"terminal_lines":13,"guest_loaded_glibc_and_hia_text_exact":True,
         "actual_emulated_execution":True,"physical_execution":False},sort_keys=True))
if __name__=="__main__":main()

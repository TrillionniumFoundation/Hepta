"""Paired actual same-workload native entry timing of proven finite candidate."""
import argparse,ctypes,json,statistics,sys,time,re
from hashlib import sha256
from pathlib import Path
LIMIT=1<<20
B3="b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"
CANDIDATE_SOURCE="cd48ceba8140dcb92c4988803926d5ee8dbac6eb3ffdc5709e4b1c1d5e326bff"
CANDIDATE="50f968b12e7da2812bd0aeb211cd30a6c93c77ecfb49aace5e71e9abd3931cfc"
CORRECTNESS="c71279a54bd65d95935385a2813c8d4056101e915176219aeda6023cbb825112"
CORRECTNESS_OWNER="a1d86454cf38788cd7c31a8c242de40761c8f751d72612635161ae5eb9c4a36c"
GUARD=b"\x9d"*32

def sha(b):return sha256(b).hexdigest()
def require(x,m):
    if not x:raise ValueError(m)
def write(p,d):
    with p.open("xb") as f:f.write((json.dumps(d,indent=2,sort_keys=True)+"\n").encode())

def complete(o):
    return o.get("status")=="OWNED_PROCESS_COMPLETED" and o.get("returncode")==0 and o.get("cleanup",{}).get("complete") is True and o["cleanup"].get("observed_echild") is True
def preflight(a):
    from tools.qualify_hia_hcl2_experimental import capture
    s=capture(a.compiler,a.cold)
    old=s[0];new=a.candidate.read_bytes()
    r=a.correctness.read_bytes();q=json.loads(a.qualification.read_bytes());report=json.loads(r)
    require(sha(old)==B3 and sha(new)==report["candidate_image_sha256"]==CANDIDATE and sha(r)==q["correctness_sha256"]==CORRECTNESS and sha(a.qualification.read_bytes())==CORRECTNESS_OWNER
            and q["status"]=="FINITE_EXPLICIT_CORRECTNESS_PASS" and complete(q["owner"]) and report["status"]=="FINITE_EXPLICIT_CORRECTNESS_PASS"
            and report["fixture_count"]==1020 and report["vm_native_calls"]==4080 and report["all_full_output_workspace_bytes_equal"],
            "exact finite correctness prior and admitted original")
    require(sha(a.candidate_source.read_bytes())==report["combined_source_sha256"]==CANDIDATE_SOURCE and report["candidate_recurrence_all_raw_output_workspace_status_exact"] and
            len(report["candidate_fixed_point_recurrence"])==3 and all(row["produced_image_sha256"]==sha(new) for row in report["candidate_fixed_point_recurrence"]),
            "exact actual candidate recurrence and source")
    return s,(old,new)
def child(a):
    from hepta.hia_json_preflight_native import NativeHiaJsonImage
    from tools.qualify_hia_hcl2_experimental import preserved
    s,images=preflight(a)
    owners=[NativeHiaJsonImage(v,sha(v)) for v in images]
    require(all(ctypes.string_at(o._image_address,len(v))==v for o,v in zip(owners,images)),
            "exact RX pre")
    reference={x["case"]:x for x in json.loads(a.correctness.read_bytes())["full_compiler_cases"]}
    resource_source=(a.root/"experiments/hia_selected_plan_native_resource_20261224/selected_plan_native_resource_segmented.hepta").read_bytes()
    sample=(a.root/"examples/hia_bootstrap/bytesum.hepta").read_bytes()
    header,body=sample.split(b"\n",1)
    long_names=header+b"\n"+re.sub(rb"\bv[0-9]+\b",lambda m:b"identifier_long_scoped_"+m.group(),body)
    workloads=(("combined-selfsource",a.candidate_source.read_bytes(),LIMIT,16),("long-identifiers",long_names,LIMIT,8),("original-selfhost",(a.root/"examples/hia_bootstrap/selfhost.hepta").read_bytes(),LIMIT,16),
               ("exact-resource",resource_source,LIMIT,12),
               ("bytesum",(a.root/"examples/hia_bootstrap/bytesum.hepta").read_bytes(),LIMIT,8),
               ("resource-short",resource_source,79199,8),
               ("malformed",b"hia-asm.v1 hepta.hia.program.v9 selfhost\nfn ???\n",LIMIT,4),
               ("leading-zero-malformed",(a.root/"examples/hia_bootstrap/bytesum.hepta").read_bytes().replace(b'"value":0}',b'"value":00}',1),LIMIT,4),
               ("overflow-malformed",(a.root/"examples/hia_bootstrap/bytesum.hepta").read_bytes().replace(b'"value":0}',b'"value":18446744073709551616}',1),LIMIT,4))
    def call(ix,source,cap):
        initial=(source,b"\xa5"*cap,bytes(LIMIT))
        b=[ctypes.create_string_buffer(GUARD+x+GUARD,len(x)+64) for x in initial]
        args=[v for ar,x in zip(b,initial) for v in (ctypes.addressof(ar)+32,len(x))]
        t=time.monotonic_ns();c=time.process_time_ns()
        status=int(owners[ix]._entry(*args))
        cpu=time.process_time_ns()-c;wall=time.monotonic_ns()-t
        require(all(ar.raw[:32]==GUARD and ar.raw[-32:]==GUARD for ar in b) and b[0].raw[32:-32]==source,
                "all actual benchmark input/capacity guards")
        return (status,b[1].raw[32:-32],b[2].raw[32:-32]),{"native_cpu_ns":cpu,"native_wall_ns":wall}
    rows=[];summaries={}
    for label,source,cap,repeats in workloads:
        # Same admission/interpreter and maps; fresh independent input/out/work each call.
        # Unscored warmups quality checked, alternating balanced scored pairs (AB, BA).
        old,_=call(0,source,cap);new,_=call(1,source,cap)
        expected=reference[label]
        require(old==new and ["returned",old[0]]==expected["outcome"]
                and sha(old[1])==expected["output_sha256"] and sha(old[2])==expected["workspace_sha256"]
                and sha(source)==expected["source_sha256"],"unscored warmup exact prior quality")
        for i in range(repeats):
            order=(i%2,1-i%2);actual={};timing={}
            for k in order:actual[k],timing[k]=call(k,source,cap)
            require(actual[0]==actual[1]==old,"all paired full output/workspace/status exact")
            row={"workload":label,"pair":i,"order":["original" if k==0 else "candidate" for k in order],
                "original":timing[0],"candidate":timing[1],"status":old[0],
                "output_sha256":sha(old[1]),"workspace_sha256":sha(old[2])}
            rows.append(row)
        sub=[x for x in rows if x["workload"]==label]
        summaries[label]={}
        for metric in ("native_cpu_ns","native_wall_ns"):
            b=sum(x["original"][metric] for x in sub);c=sum(x["candidate"][metric] for x in sub)
            summaries[label][metric]={"original_total":b,"candidate_total":c,"ratio":c/b,
                "candidate_faster_pairs":sum(x["candidate"][metric]<x["original"][metric] for x in sub),
                "median_paired_ratio":statistics.median(x["candidate"][metric]/x["original"][metric] for x in sub)}
    require(all(ctypes.string_at(o._image_address,len(v))==v for o,v in zip(owners,images)),
            "exact RX post")
    for o in owners:o._mapping.close()
    preserved(s,a.compiler,a.cold)
    write(a.output/"benchmark.json",{"schema":"hepta.audit.lookup-single-loop-composed-paired-timing.v1","authority":"DENY_ALL",
        "original_compiler_sha256":B3,"candidate_compiler_sha256":sha(images[1]),"prior_correctness_sha256":sha(a.correctness.read_bytes()),
        "pairs":rows,"summary":summaries,"actual_quality_matched":True,
        "scope":"actual native entry only; same maps held during paired calls, fresh source/output/work per call; no cold, production or end-to-end performance claim"})
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("root","compiler","cold","candidate","candidate_source","correctness","qualification","output"):
        p.add_argument("--"+k.replace("_","-"),type=Path,required=True)
    p.add_argument("--child",action="store_true")
    a=p.parse_args()
    for k in ("root","compiler","cold","candidate","candidate_source","correctness","qualification","output"):
        setattr(a,k,getattr(a,k).resolve())
    sys.path.insert(0,str(a.root))
    if a.child:child(a);return
    from tools.hia_selfhost_process_owner import run_owned
    preflight(a);a.output.mkdir(mode=0o700);tmp=a.output/"tmp";tmp.mkdir(mode=0o700)
    cmd=[sys.executable,"-I","-S","-B",str(Path(__file__).resolve()),"--child"]
    for k in ("root","compiler","cold","candidate","candidate_source","correctness","qualification","output"):
        cmd.extend(["--"+k.replace("_","-"),str(getattr(a,k))])
    env={"PATH":"/usr/bin:/bin","HOME":str(tmp),"TMPDIR":str(tmp),"LANG":"C.UTF-8","LC_ALL":"C.UTF-8","TZ":"UTC","PYTHONDONTWRITEBYTECODE":"1"}
    o=run_owned(cmd,cwd=a.output,env=env,stdout_path=a.output/"stdout.log",stderr_path=a.output/"stderr.log",
        receipt_path=a.output/"process-owner.json",qualification_seconds=180,cleanup_seconds=3)
    require(complete(o),"timed owner failed");preflight(a)
    write(a.output/"qualification.json",{"authority":"DENY_ALL","status":"FINITE_PAIRED_TIMING_PASS",
        "benchmark_sha256":sha((a.output/"benchmark.json").read_bytes()),"owner":o})
if __name__=="__main__":main()

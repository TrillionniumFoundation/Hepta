"""Explicit same-input candidate family regression, never an original cold receipt."""
import argparse,hashlib,json,os,sys,zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
B3="b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"
M3="3a4d38c179862df59622fe05f3a0ace6ed10be037e8a61798ea67b835d11fb83"
C3="01cb3f908d121ae68768be048d03b2d4c95aa8296d18e713fc65af38edd00915"
SOURCE="30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35"
COMPACT_SOURCE="47051c9ea78a5b08f8d6d85fc5e425eb745da794d9869bdd20c2cb6902e021bd"
ORIGINAL_COLD="90b14348693b194cbdb7b4720207742adfd82ccd77058c61b01353795d24cec5"
COMPACT_ARCHIVE="b70e26f1dc6d0cf32e90924f8de17d5a414ec4d56496c5b0af0f0c1723c85e56"
CORRECTNESS="0001b54a097d93b8e22163864907a5c4bf87dee83a18c60c91586630d2e013bf"
CORRECTNESS_OWNER="dae41baf6ea457e3598a0599e91de8da3bcdde53c5ae544fe59eacd3b35cdec4"
WORKER="096649b96b00ef2d67aefecde9237980e42ac4c480d9eb3a6af8f22f7d03c740"
MANIFEST="d72c3600dd0ae594207c215a637e604a1ab911ab882a06775d53739a74bcc021"
def sha(x):return hashlib.sha256(x).hexdigest()
def sha_file(p):
    h=hashlib.sha256()
    with Path(p).open("rb") as f:
        for c in iter(lambda:f.read(1<<20),b""):h.update(c)
    return h.hexdigest()
def require(x,m):
    if not x:raise ValueError(m)
def write(p,b):
    with Path(p).open("xb") as f:f.write(b)
def jwrite(p,x):write(p,(json.dumps(x,indent=2,sort_keys=True)+"\n").encode())
def complete(o):return o.get("status")=="OWNED_PROCESS_COMPLETED" and o.get("returncode")==0 and o.get("cleanup",{}).get("complete") is True and o["cleanup"].get("observed_echild") is True
def preflight(a):
    from tools.qualify_hia_hcl2_experimental import capture
    import tools.qualify_hia_selfhost as q
    require(sha_file(a.root/"tools/qualify_hia_selfhost.py")==WORKER and sha_file(a.cold)==ORIGINAL_COLD,"exact worker and original cold pinned")
    selection=capture(a.compiler,a.cold)
    require(sha(selection[0])==B3 and sha_file(a.root/"examples/hia_bootstrap/selfhost.hepta")==SOURCE,"exact historical source/B3")
    require(sha_file(a.compact/"actual_compact_image.zip")==COMPACT_ARCHIVE and sha_file(a.compact/"observed_correctness.json")==CORRECTNESS and
            sha_file(a.compact/"observed_correctness_owner.json")==CORRECTNESS_OWNER,"exact #1814 artifacts")
    correctness=json.loads((a.compact/"observed_correctness.json").read_bytes())
    owner=json.loads((a.compact/"observed_correctness_owner.json").read_bytes())
    require(correctness["candidate_image_sha256"]==C3 and correctness["candidate_recurrence_all_raw_output_workspace_status_exact"] and
            correctness["all_four_compilers_full_input_output_workspace_status_exact"] and complete(owner["owner"]) and owner["correctness_sha256"]==CORRECTNESS,
            "actual candidate recurrence evidence only")
    source=(a.compact/"selfhost_lookup_composed_f112_f113.hepta").read_bytes()
    require(sha(source)==COMPACT_SOURCE,"exact compact source")
    with zipfile.ZipFile(a.compact/"actual_compact_image.zip","r") as z:
        require(z.namelist()==["compact.image.bin"],"exact compact image archive")
        image=z.read("compact.image.bin")
    require(sha(image)==C3,"exact candidate C3 bytes")
    _,manifest=q.validated_snapshot()
    require(q._phase_manifest_digest(manifest)==MANIFEST and q.QUALIFICATION_WORKERS==2 and len(q.QUALIFICATION_FAMILIES)==19,"unchanged original manifest/phase count/workers")
    nested=json.loads(selection[5]);admitted_phases={(x["family"],x["compiler_label"]):x for x in nested["qualification_scheduling"]["phases"]}
    require(len(admitted_phases)==38,"exact original cold admitted phase receipts")
    baseline={}
    for family in q.QUALIFICATION_FAMILIES:
        for label,pin in (("original",B3),("modified",M3)):
            stem="phase-"+family+"-"+label
            request_raw=(a.evidence/(stem+".request.json")).read_bytes()
            report_raw=(a.evidence/(stem+".json")).read_bytes()
            process_raw=(a.evidence/(stem+".process.json")).read_bytes()
            request,report,process=map(json.loads,(request_raw,report_raw,process_raw))
            require(process==admitted_phases[family,label],"phase process receipt exact nested cold admission")
            require(request["family"]==report["family"]==family and request["compiler_label"]==report["compiler_label"]==label and
                    request["source_manifest_sha256"]==report["source_manifest_sha256"]==MANIFEST and
                    request["inputs"]["compiler"]["sha256"]==pin and report["input_sha256"]=={k:v["sha256"] for k,v in request["inputs"].items()} and
                    report["status"]=="PASS" and all(report["checks"].values()) and process["returncode"]==0 and
                    process["report_sha256"]==sha(report_raw),"exact original phase receipt")
            baseline[family,label]={"request":request,"report":report,"process":process,"request_sha256":sha(request_raw),"report_sha256":sha(report_raw),"process_sha256":sha(process_raw)}
    return selection,q,manifest,baseline,source,image
def original_input(entry,key):
    item=entry["request"]["inputs"][key];raw=Path(item["path"]).read_bytes()
    require(sha(raw)==item["sha256"],("exact original phase input",key))
    return raw
def profiles(a):
    selection,q,manifest,old,source,image=preflight(a)
    out=a.output;write(out/"compact-C3.image.bin",image)
    # Preserve exact original mutation profile operation, not an alternative
    # emitter. Candidate M1 still uses 64-byte old wrapper; M2/M3 use 80.
    orig=q.SOURCE.read_bytes();orig_mut=q.mutate_compiler(orig)
    require(orig_mut==original_input(old["elf","modified"],"modified_source"),"exact original modified source")
    changed=q.mutate_compiler(source)
    write(out/"compact-modified-source.hepta",changed)
    receipts=[];previous=out/"compact-C3.image.bin"
    for generation in ("CM1","CM2","CM3"):
        previous,receipt=q.compile_stage(out,generation,previous,changed);receipts.append(receipt)
    require(receipts[0]["produced_sha256"]!=receipts[1]["produced_sha256"] and receipts[1]["produced_sha256"]==receipts[2]["produced_sha256"] and
            previous.read_bytes()[:8]==bytes.fromhex("554889e54883ec50") and image[:8]==bytes.fromhex("554889e54883ec40"),"actual compact modified wrapper causality/fixed point")
    samples={}
    for label,compiler in (("original",out/"compact-C3.image.bin"),("modified",previous)):
        sample=original_input(old["elf",label],"sample")
        produced,receipt=q.compile_stage(out,label+"-bytesum",compiler,sample)
        expected=original_input(old["elf",label],"sample_image")
        require(produced.read_bytes()==expected,"same-input bytesum exact original profile")
        samples[label]={"compiler_sha256":sha_file(compiler),"sample_image_sha256":sha(expected),"receipt":receipt}
    from tools.qualify_hia_hcl2_experimental import preserved
    preserved(selection,a.compiler,a.cold)
    require(q.source_manifest()==manifest,"original source unchanged")
    jwrite(out/"profiles.json",{"status":"COMPACT_PROFILE_PREPARATION_PASS","authority":"DENY_ALL","source_manifest_sha256":MANIFEST,
        "original_cold_sha256":ORIGINAL_COLD,"compact_source_sha256":COMPACT_SOURCE,"compact_C3_sha256":C3,
        "compact_modified_source_sha256":sha(changed),"compact_M3_sha256":receipts[-1]["produced_sha256"],"candidate_modified_generations":receipts,
        "original_modified_source_sha256":sha(orig_mut),"samples":samples,"matching_cold_qualified":False,"default_changed":False})
def verify_profiles(a):
    p=json.loads((a.profiles/"profiles.json").read_bytes());o=json.loads((a.profiles/"qualification.json").read_bytes())
    require(p["status"]=="COMPACT_PROFILE_PREPARATION_PASS" and complete(o["owner"]) and o["report_sha256"]==sha_file(a.profiles/"profiles.json"),"actual candidate profile owner")
    require(sha_file(a.profiles/"compact-C3.image.bin")==C3 and sha_file(a.profiles/"CM3.image.bin")==p["compact_M3_sha256"] and sha_file(a.profiles/"compact-modified-source.hepta")==p["compact_modified_source_sha256"],"preserved candidate profile images")
    for label in ("original","modified"):
        require(sha_file(a.profiles/(label+"-bytesum.image.bin"))==p["samples"][label]["sample_image_sha256"],"exact candidate generated sample")
    return p
def campaign(a):
    selection,q,manifest,old,source,image=preflight(a);p=verify_profiles(a);out=a.output
    # Only exact original reference/observer and original same-input sources.
    # The two logical labels remain unchanged because the worker uses them
    # as emitter-profile selectors; candidate image SHA is separate.
    exemplar=old["elf","original"]
    write(out/"native-observer.elf",original_input(exemplar,"native_observer"))
    (out/"native-observer.elf").chmod(0o700)
    write(out/"modified-selfhost.hepta",original_input(exemplar,"modified_source"))
    for family,filename in q.PHASE_REFERENCE_FILES.items():write(out/filename,original_input(old[family,"original"],"reference"))
    for label in ("original","modified"):
        image=(a.profiles/(label+"-bytesum.image.bin")).read_bytes()
        require(image==original_input(old["elf",label],"sample_image"),"same input sample image")
        write(out/(label+"-bytesum.image.bin"),image)
    compilers={"original":a.profiles/"compact-C3.image.bin","modified":a.profiles/"CM3.image.bin"}
    for key,entry in old.items():
        family,label=key;inputs=q._phase_inputs(out,family,compilers[label],label)
        require({k:v["sha256"] for k,v in inputs.items() if k!="compiler"}==
                {k:v["sha256"] for k,v in entry["request"]["inputs"].items() if k!="compiler"},("original exact same input inventory",key))
    order=q._qualification_phase_order()
    with q._PhaseArchivePool() as archives:
        with ThreadPoolExecutor(max_workers=q.QUALIFICATION_WORKERS) as pool:
            scheduled=[(family,label,pool.submit(q._run_qualification_phase,out,family,label,compilers[label],MANIFEST,archives))
                       for family in order for label in ("original","modified")]
            results=q._collect_qualification_phases(out,scheduled)
    require(len(results)==38,"all unchanged original phase workers actually complete")
    phases=[]
    for report,receipt in results:
        label,family=report["compiler_label"],report["family"];stem="phase-"+family+"-"+label
        require(report["input_sha256"]["compiler"]==sha_file(compilers[label]),"explicit candidate compiler identity")
        phases.append({"family":family,"logical_original_profile_label":label,"executing_candidate_sha256":report["input_sha256"]["compiler"],
                       "raw_worker_status":report["status"],"raw_false_checks":[k for k,v in report["checks"].items() if not v],
                       "raw_check_count":len(report["checks"]),"request_sha256":sha_file(out/(stem+".request.json")),
                       "report_sha256":sha_file(out/(stem+".json")),"process_receipt_sha256":sha_file(out/(stem+".process.json")),
                       "archive_sha256":receipt["raw_artifacts"]["archive_sha256"]})
    from tools.qualify_hia_hcl2_experimental import preserved
    preserved(selection,a.compiler,a.cold)
    require(q.source_manifest()==manifest,"original immutable source")
    jwrite(out/"campaign.json",{"status":"CANDIDATE_PHASE_EXECUTION_COMPLETE_NOT_ADMISSION","authority":"DENY_ALL","phase_count":38,
        "original_source_manifest_sha256":MANIFEST,"original_cold_sha256":ORIGINAL_COLD,"original_worker_sha256":WORKER,
        "candidate_profiles":{"original":C3,"modified":p["compact_M3_sha256"]},"same_original_inputs_except_compiler_sha256":True,
        "original_phase_worker_count":2,"original_owner_qualification_seconds":180,"original_owner_cleanup_seconds":3,
        "phases":phases,"matching_cold_qualified":False,"default_changed":False})
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mode",choices=("profiles","campaign"),required=True)
    for k in ("root","compiler","cold","evidence","compact","output"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--profiles",type=Path);p.add_argument("--child",action="store_true")
    a=p.parse_args()
    for k in ("root","compiler","cold","evidence","compact","output","profiles"):
        v=getattr(a,k)
        if v is not None:setattr(a,k,v.resolve())
    sys.path.insert(0,str(a.root))
    require(a.mode!="campaign" or a.profiles is not None,"candidate profiles required")
    if a.child:
        (profiles if a.mode=="profiles" else campaign)(a);return
    from tools.hia_selfhost_process_owner import run_owned
    preflight(a)
    if a.mode=="campaign":verify_profiles(a)
    a.output.mkdir(mode=0o700);tmp=a.output/"tmp";tmp.mkdir(mode=0o700)
    cmd=[sys.executable,"-I","-S","-B",str(Path(__file__).resolve()),"--child","--mode",a.mode]
    for k in ("root","compiler","cold","evidence","compact","output","profiles"):
        v=getattr(a,k)
        if v is not None:cmd.extend(["--"+k,str(v)])
    env={"PATH":"/usr/bin:/bin","HOME":str(tmp),"TMPDIR":str(tmp),"LANG":"C.UTF-8","LC_ALL":"C.UTF-8","TZ":"UTC","PYTHONDONTWRITEBYTECODE":"1"}
    owner=run_owned(cmd,cwd=a.output,env=env,stdout_path=a.output/"stdout.log",stderr_path=a.output/"stderr.log",
        receipt_path=a.output/"process-owner.json",qualification_seconds=180,cleanup_seconds=3)
    report=a.output/(a.mode+".json")
    status="CANDIDATE_PHASE_OR_PROFILE_INCOMPLETE"
    if complete(owner) and report.exists():status=json.loads(report.read_bytes())["status"]
    jwrite(a.output/"qualification.json",{"status":status,"authority":"DENY_ALL","report_sha256":sha_file(report) if report.exists() else None,
        "owner":owner,"matching_cold_qualified":False,"default_changed":False})
    require(complete(owner) and report.exists(),"candidate original-cap owner incomplete; retained partial evidence")
    preflight(a)
if __name__=="__main__":main()

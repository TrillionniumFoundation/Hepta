"""Independent same-input raw archive/semantic replay readback and own identity gate."""
import argparse,collections,hashlib,json,re,sys,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from candidate_family_regression import preflight,verify_profiles,complete,sha,sha_file,require,jwrite,write,original_input,B3,M3,C3,MANIFEST
RAW_EXT={".bin",".o",".so",".elf",".raw",".hepta",".py",".c"}
FIELDS={"case","input_sha256","input_bytes","output_sha256","output_bytes","source_sha256","produced_sha256","produced_bytes",
        "core_u32","result_u64","status","abi_status","returncode","source_unchanged","output_unchanged","workspace_header",
        "limits","format","return_encoding","fresh_native_exec","successor_process_reuse","transport","loader_operations",
        "runner_sha256","forbidden_compiler_modules_loaded","stderr_hex","timed_out",
        "image_sha256","artifact_sha256","executable_sha256"}
IMAGE_IDS={"image_sha256","artifact_sha256","executable_sha256"}
def records(x,path="$"):
    out={}
    if isinstance(x,dict):
        if {"input_sha256","output_sha256"}<=x.keys() and ("status" in x or "returncode" in x or "core_u32" in x):
            out[path]={k:x[k] for k in sorted(x.keys()&FIELDS)}
        for k,v in sorted(x.items()):out.update(records(v,path+"/"+k))
    elif isinstance(x,list):
        for i,v in enumerate(x):out.update(records(v,path+"/"+str(i)))
    return out
def semantic_compare(a,b,oldpin,newpin):
    left=records(a);right=records(b);diff=[];identity=[]
    for path in sorted(set(left)|set(right)):
        if path not in left or path not in right:
            diff.append({"path":path,"old":left.get(path),"candidate":right.get(path),"kind":"record_inventory"})
            continue
        x,y=left[path],right[path]
        for k in sorted(set(x)|set(y)):
            if x.get(k)==y.get(k) and k in x and k in y:continue
            if k in IMAGE_IDS and x.get(k)==oldpin and y.get(k)==newpin:
                identity.append({"path":path,"field":k,"original_executing_sha256":oldpin,"candidate_executing_sha256":newpin})
            else:diff.append({"path":path,"field":k,"old":x.get(k),"candidate":y.get(k),"kind":"semantic_field"})
    return len(left),len(right),identity,diff
def archive_inventory(receipt):
    raw=receipt["raw_artifacts"];p=Path(raw["archive"])
    require(sha_file(p)==raw["archive_sha256"] and raw["every_original_byte_verified_before_retirement"] and not raw["qualification_or_production_authority"],"actual sealed phase archive")
    with zipfile.ZipFile(p) as z:
        m_raw=z.read("HIA_ARCHIVE_MANIFEST.json")
        require(sha(m_raw)==raw["manifest_sha256"],"archive manifest digest")
        m=json.loads(m_raw)["files"];require(len(m)==raw["files"] and set(z.namelist())==set(m)|{"HIA_ARCHIVE_MANIFEST.json"} and len(z.namelist())==len(m)+1,"archive exact member inventory")
        files={k:v for k,v in m.items() if Path(k).suffix in RAW_EXT}
        bytes_total=0
        for name,entry in files.items():
            info=z.getinfo(name)
            require(info.file_size==entry["bytes"] and (info.external_attr>>16)&0o777==entry["mode"],("raw archive metadata",name))
            with z.open(name) as f:
                h=hashlib.sha256();n=0
                for chunk in iter(lambda:f.read(1<<20),b""):h.update(chunk);n+=len(chunk)
            require(n==entry["bytes"] and h.hexdigest()==entry["sha256"],("independently rehashed raw member",name))
            bytes_total+=n
    return set(m),files,bytes_total
def expected_false(family,label):
    if family=="names":return {label+"-"+k for k in ("alpha-R1","alpha-R2","module-R1","module-R2")}
    if family=="elf":return {label+"-elf-compiler_text_matches_flat",label+"-elf-compiler_linked_self_rebuild"}
    return set()
def verify_campaign(a,profiles):
    r=json.loads((a.campaign/"campaign.json").read_bytes());o=json.loads((a.campaign/"qualification.json").read_bytes())
    require(r["status"]=="CANDIDATE_PHASE_EXECUTION_COMPLETE_NOT_ADMISSION" and r["phase_count"]==38 and complete(o["owner"]) and o["report_sha256"]==sha_file(a.campaign/"campaign.json"),"complete separate original-cap candidate family owner")
    require(r["candidate_profiles"]=={"original":C3,"modified":profiles["compact_M3_sha256"]} and r["original_source_manifest_sha256"]==MANIFEST,"exact candidate profile scope")
    return r
def compare_phase(a,baseline,family,label,pin):
    stem="phase-"+family+"-"+label
    req=json.loads((a.campaign/(stem+".request.json")).read_bytes())
    report_raw=(a.campaign/(stem+".json")).read_bytes();rep=json.loads(report_raw)
    process=json.loads((a.campaign/(stem+".process.json")).read_bytes())
    orig=baseline["report"];oldreq=baseline["request"]
    require(rep["family"]==family and rep["compiler_label"]==label and rep["source_manifest_sha256"]==MANIFEST and
            rep["input_sha256"]=={k:v["sha256"] for k,v in req["inputs"].items()} and rep["input_sha256"]["compiler"]==pin and
            {k:v for k,v in rep["input_sha256"].items() if k!="compiler"}=={k:v for k,v in orig["input_sha256"].items() if k!="compiler"} and
            process["report_sha256"]==sha(report_raw) and process["returncode"]==0 and rep["fresh_host_oracle_process"] and not rep["successor_process_reuse"],"candidate worker unchanged receipt identity")
    old_false={k for k,v in orig["checks"].items() if not v};new_false={k for k,v in rep["checks"].items() if not v}
    exp=expected_false(family,label);check_keys=set(orig["checks"])==set(rep["checks"])
    predicted=(not old_false and new_false==exp and check_keys and rep["status"]==("FAIL" if exp else "PASS"))
    # All original same-input raw emitted/input binaries must match exactly.
    old_all,old_raw,old_bytes=archive_inventory(baseline["process"])
    new_all,new_raw,new_bytes=archive_inventory(process)
    artifact_diff=[]
    for k in sorted(set(old_raw)|set(new_raw)):
        if old_raw.get(k)!=new_raw.get(k):artifact_diff.append({"path":k,"original":old_raw.get(k),"candidate":new_raw.get(k)})
    oldpin=B3 if label=="original" else M3
    left_n,right_n,idchanges,diff=semantic_compare(orig["observations"],rep["observations"],oldpin,pin)
    return {"family":family,"logical_profile_label":label,"original_compiler_sha256":oldpin,"candidate_compiler_sha256":pin,
        "original_report_sha256":baseline["report_sha256"],"candidate_report_sha256":sha(report_raw),"raw_candidate_status":rep["status"],
        "raw_candidate_false_checks":sorted(new_false),"expected_identity_specific_false_checks":sorted(exp),"check_key_inventory_exact":check_keys,
        "expected_raw_worker_checks_only":predicted,"raw_archive_member_inventory_exact":old_all==new_all,
        "raw_artifact_count_original":len(old_raw),"raw_artifact_count_candidate":len(new_raw),"raw_artifact_bytes_original":old_bytes,"raw_artifact_bytes_candidate":new_bytes,
        "raw_artifact_mismatches":artifact_diff,"native_semantic_record_count_original":left_n,"native_semantic_record_count_candidate":right_n,
        "explicit_executing_image_identity_differences":idchanges,"native_semantic_mismatches":diff,
        "same_input_outputs_exact":predicted and old_all==new_all and not artifact_diff and not diff}
def own_identity(a,q,p,source):
    from tools.hia_selfhost_names import _construct_renamed_compiler_document,profile_source
    from tools.generate_hia_selfhost import function_names
    from hepta.hia_agent_assembly import assemble_program
    from tools.qualify_hia_selfhost_cli import execute,inspect_executable
    own=a.output/"candidate-own-identities";own.mkdir(mode=0o700)
    q.NATIVE_OBSERVER=a.campaign/"native-observer.elf"
    mapping={n:name for name,n in function_names().items()}
    compilers=(("original",a.profiles/"compact-C3.image.bin",source),
               ("modified",a.profiles/"CM3.image.bin",(a.profiles/"compact-modified-source.hepta").read_bytes()))
    named=[]
    for label,compiler,src in compilers:
        d=own/(label+"-names");d.mkdir(mode=0o700);pin=sha_file(compiler)
        canonical=assemble_program(src);alpha=_construct_renamed_compiler_document(canonical.as_dict(),mapping)
        renamed_core=assemble_program(alpha)
        checks={};receipts=[]
        for subject,variant in (("alpha",alpha),("module",profile_source(src,"Compiler_"+label))):
            predecessor=compiler
            for n in (1,2):
                image,receipt=q.compile_stage(d,label+"-"+subject+"-R"+str(n),predecessor,variant)
                checks[subject+"-R"+str(n)]=sha_file(image)==pin;receipts.append(receipt);predecessor=image
        executable_source=profile_source(alpha,"selfhost_exec")
        executable,build=q.compile_stage(d,label+"-alpha-E1",compiler,executable_source,output_extension=".elf")
        executable.chmod(0o700);inspection=inspect_executable(executable.read_bytes())
        receipt,output=execute(d,label+"-alpha-E2",executable,executable_source)
        checks["alpha-executable-fixed-point"]=bool(receipt["status"]=="OWNED_PROCESS_COMPLETED" and receipt["returncode"]==0 and receipt["cleanup"]["complete"] and not receipt["stderr_hex"] and output==executable.read_bytes())
        named.append({"logical_profile_label":label,"candidate_compiler_sha256":pin,"candidate_own_source_sha256":sha(src),
                      "candidate_alpha_source_sha256":sha(alpha),"canonical_core_sha256":canonical.sha256,"renamed_core_sha256":renamed_core.sha256,
                      "checks":checks,"compile_receipts":receipts,"alpha_executable_build":build,"alpha_executable_inspection":inspection,"alpha_executable_run":receipt})
    d=own/"elf";d.mkdir(mode=0o700)
    for label,_,_ in compilers:write(d/(label+"-bytesum.image.bin"),(a.profiles/(label+"-bytesum.image.bin")).read_bytes())
    checks={};observations=q.qualify_elf_outputs(d,compilers,q.SAMPLE.read_bytes(),checks)
    return {"scope":"separate candidate-own alpha/module/ELF identities, not original raw family receipts",
            "named":named,"elf_checks":checks,"elf_observations":observations,
            "all_pass":all(all(x["checks"].values()) for x in named) and all(checks.values())}
def child(a):
    selection,q,manifest,old,source,image=preflight(a);profiles=verify_profiles(a);campaign=verify_campaign(a,profiles)
    rows=[]
    for family in q.QUALIFICATION_FAMILIES:
        for label,pin in (("original",C3),("modified",profiles["compact_M3_sha256"])):
            row=compare_phase(a,old[family,label],family,label,pin)
            jwrite(a.output/("readback-"+family+"-"+label+".json"),row);rows.append(row)
    own=own_identity(a,q,profiles,source)
    jwrite(a.output/"candidate-own-identities.json",own)
    from tools.qualify_hia_hcl2_experimental import preserved
    preserved(selection,a.compiler,a.cold)
    require(q.source_manifest()==manifest,"original source still immutable")
    status="SCOPED_CANDIDATE_SAME_INPUT_FAMILY_REGRESSION_PASS" if all(x["same_input_outputs_exact"] for x in rows) and own["all_pass"] else "SCOPED_CANDIDATE_SAME_INPUT_FAMILY_REGRESSION_FAIL"
    jwrite(a.output/"readback.json",{"status":status,"authority":"DENY_ALL","phase_count":len(rows),
       "phase_campaign_sha256":sha_file(a.campaign/"campaign.json"),"original_manifest_sha256":MANIFEST,"candidate_profiles":campaign["candidate_profiles"],
       "actual_raw_original_worker_false_count":sum(len(x["raw_candidate_false_checks"]) for x in rows),
       "expected_identity_specific_false_count":sum(len(x["expected_identity_specific_false_checks"]) for x in rows),
       "same_input_exact_phases":sum(x["same_input_outputs_exact"] for x in rows),
       "raw_artifact_count_original":sum(x["raw_artifact_count_original"] for x in rows),"raw_artifact_count_candidate":sum(x["raw_artifact_count_candidate"] for x in rows),
       "raw_artifact_bytes_original":sum(x["raw_artifact_bytes_original"] for x in rows),"raw_artifact_bytes_candidate":sum(x["raw_artifact_bytes_candidate"] for x in rows),
       "raw_artifact_mismatch_count":sum(len(x["raw_artifact_mismatches"]) for x in rows),
       "native_record_count_original":sum(x["native_semantic_record_count_original"] for x in rows),"native_record_count_candidate":sum(x["native_semantic_record_count_candidate"] for x in rows),
       "native_semantic_mismatch_count":sum(len(x["native_semantic_mismatches"]) for x in rows),
       "explicit_identity_difference_count":sum(len(x["explicit_executing_image_identity_differences"]) for x in rows),
       "candidate_own_identity_all_pass":own["all_pass"],"candidate_own_identity_sha256":sha_file(a.output/"candidate-own-identities.json"),
       "per_phase_readback_sha256":{x["family"]+"-"+x["logical_profile_label"]:sha_file(a.output/("readback-"+x["family"]+"-"+x["logical_profile_label"]+".json")) for x in rows},
       "matching_cold_qualified":False,"original_receipt_rewritten":False,"default_changed":False})
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("root","compiler","cold","evidence","compact","profiles","campaign","output"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--child",action="store_true");a=p.parse_args()
    for k in ("root","compiler","cold","evidence","compact","profiles","campaign","output"):setattr(a,k,getattr(a,k).resolve())
    sys.path.insert(0,str(a.root))
    if a.child:child(a);return
    from tools.hia_selfhost_process_owner import run_owned
    preflight(a);verify_campaign(a,verify_profiles(a));a.output.mkdir(mode=0o700);tmp=a.output/"tmp";tmp.mkdir(mode=0o700)
    cmd=[sys.executable,"-I","-S","-B",str(Path(__file__).resolve()),"--child"]
    for k in ("root","compiler","cold","evidence","compact","profiles","campaign","output"):cmd.extend(["--"+k,str(getattr(a,k))])
    env={"PATH":"/usr/bin:/bin","HOME":str(tmp),"TMPDIR":str(tmp),"LANG":"C.UTF-8","LC_ALL":"C.UTF-8","TZ":"UTC","PYTHONDONTWRITEBYTECODE":"1"}
    o=run_owned(cmd,cwd=a.output,env=env,stdout_path=a.output/"stdout.log",stderr_path=a.output/"stderr.log",receipt_path=a.output/"process-owner.json",qualification_seconds=180,cleanup_seconds=3)
    report=a.output/"readback.json";status=json.loads(report.read_bytes())["status"] if complete(o) and report.exists() else "READBACK_OR_CANDIDATE_OWN_IDENTITY_INCOMPLETE"
    jwrite(a.output/"qualification.json",{"status":status,"authority":"DENY_ALL","report_sha256":sha_file(report) if report.exists() else None,"owner":o,"matching_cold_qualified":False,"default_changed":False})
    require(complete(o) and report.exists(),"readback owner incomplete; preserve partial results")
if __name__=="__main__":main()

"""Independent data-only F29 Formal/record semantic and byte bindings."""
from pathlib import Path
from collections import defaultdict
import hashlib, io, json, os, re, struct, time, zipfile, zlib
ROOT=Path("/tmp/f29-original-positive-workflows-v1")
OUT=Path("/tmp/f29-positive-independent-review-v1")
HEAD="ab64d469e4ea90e8196cc8e2c95c499dd3e90dd9"
TREE="2333c1f60b154adc8512c117bd6ca19e76b72ccf"
START=time.monotonic_ns()
DEADLINE=time.monotonic()+300
FIELDS=("st_dev","st_ino","st_mode","st_uid","st_gid","st_nlink","st_size","st_mtime_ns","st_ctime_ns")
def remaining():
    if time.monotonic()>=DEADLINE:raise TimeoutError("data-only semantic review 300 seconds")
def pin(b):
    return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()}
def stamp(p):
    s=p.stat();return {k:getattr(s,k) for k in FIELDS}
def readjson(p):return json.loads(p.read_bytes())
def unapi(name):return json.loads(readjson(ROOT/"api"/name)["value"]["structuredContent"]["content"])
def owner(raw):
    assert len(raw)>=256
    w=list(struct.unpack("<32Q",raw[:256]))
    assert raw[:8]==b"HIACOR01" and w[18]<=4096 and w[16]<=16384
    assert len(raw)==256+w[18]*48+w[16]*40
    assert w[6]==180 and w[7]==3000000000 and w[5]-w[4]==180000000000 and w[20]-w[19]==3000000000
    children=[list(struct.unpack_from("<6Q",raw,256+i*48)) for i in range(w[18])]
    events=[list(struct.unpack_from("<5Q",raw,256+w[18]*48+i*40)) for i in range(w[16])]
    assert len({(c[0],c[1]) for c in children})==len(children)
    for c in children:
        assert c[4]==w[2] and c[5]<=3
        assert len([e for e in events if e[0]==2 and e[2:5]==c[:3]])==1
        assert len([e for e in events if e[0]==4 and e[2:4]==c[:2] and e[4]==9])==(c[5]&1)
        assert len([e for e in events if e[0]==5 and e[2:4]==c[:2]])==((c[5]&2)>>1)==1
    for i,e in enumerate(events):
        assert 1<=e[0]<=5 and w[4]<=e[1]<=w[23] and (not i or events[i-1][1]<=e[1])
        if e[0] in (2,4,5):assert any(c[:2]==e[2:4] for c in children)
    status=0
    if w[9]!=0 or w[11]!=1 or w[22]!=1:status=1
    if w[10]!=0:status=2
    if w[15]!=0:status=3
    if w[14]!=0:status=4
    if w[12]!=1 or w[13]!=1 or w[21]!=0 or w[17]!=0:status=5
    assert status==w[1]==0 and w[23]<=w[20]
    return {"pin":pin(raw),"source_owner_git":"37283df71cac4ed842bd8545f56c7ee159452094","prior_data_decoder_git":"8bd2d94ce1b86f17846e2d557050ecf036df8a21","header_u64":w,"children":children,"events":events,"request_to_cleanup_ns":w[19]-w[4],"cleanup_to_report_ns":w[23]-w[19],"original_180_and_3":True,"status":0,"echild":True,"all_recorded_children_reaped":True}
def elf_sections(raw):
    assert raw[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<H",raw,18)[0]==62
    offset=struct.unpack_from("<Q",raw,40)[0];stride,count,string_index=struct.unpack_from("<HHH",raw,58)
    assert stride==64 and offset+stride*count<=len(raw)
    rows=[struct.unpack_from("<IIQQQQIIQQ",raw,offset+i*stride) for i in range(count)]
    strings=raw[rows[string_index][4]:rows[string_index][4]+rows[string_index][5]]
    named={strings[s[0]:].split(b"\0",1)[0].decode():s for s in rows}
    return rows,named
def main():
    summary=readjson(ROOT/"complete-readback-summary.json")
    capsule=readjson(OUT/"custody-capsule.json")
    indexraw=(OUT/"member-custody-index.json").read_bytes()
    assert pin(indexraw)==capsule["index"]
    idx=json.loads(indexraw)
    assert capsule["members"]==8819 and capsule["decoded_bytes"]==2036457946
    inputs=[ROOT/a["label"]/"original.zip" for a in summary["artifacts"]]+sorted((ROOT/"api").glob("*.json"))+sorted((ROOT/"logs").glob("*.log"))+[OUT/"exact-source-tree-api.json",OUT/"fresh-source-bundle.json",OUT/"member-custody-index.json",OUT/"custody-capsule.json",OUT/"native-owner-exact-author.py.txt"]
    before={str(p):stamp(p) for p in inputs}
    tree=readjson(OUT/"exact-source-tree-api.json")
    assert tree["sha"]==TREE and not tree["truncated"]
    rows=tree["tree"];files={x["path"]:x for x in rows if x["type"]=="blob"}
    children=defaultdict(list)
    for x in rows:
        par,_,name=x["path"].rpartition("/");children[par].append(dict(x,name=name))
    dirs={"":TREE}|{x["path"]:x["sha"] for x in rows if x["type"]=="tree"}
    for d,sha in dirs.items():
        data=b""
        for x in sorted(children[d],key=lambda x:(x["name"]+("/" if x["type"]=="tree" else "")).encode()):
            mode="40000" if x["type"]=="tree" else x["mode"]
            data+=mode.encode()+b" "+x["name"].encode()+b"\0"+bytes.fromhex(x["sha"])
        assert hashlib.sha1(b"tree "+str(len(data)).encode()+b"\0"+data).hexdigest()==sha
    assert len(files)==8603
    archive_rows={a["label"]:{r["path"]:r for r in readjson(ROOT/a["label"]/"full-readback.json")["all_members"]} for a in summary["artifacts"]}
    zips={a["label"]:zipfile.ZipFile(ROOT/a["label"]/"original.zip") for a in summary["artifacts"]}
    used={}
    def raw(label,name):
        remaining();b=zips[label].read(name);p=pin(b);r=archive_rows[label][name]
        assert all(p[k]==r[k] for k in p)
        used[(label,name)]=p
        return b
    def obj(label,name):return json.loads(raw(label,name))
    source_lookup=defaultdict(list)
    for label,table in archive_rows.items():
        for name,r in table.items():
            source_lookup[r["sha256"]].append((label,name,r))
    bundle=readjson(OUT/"fresh-source-bundle.json")
    assert bundle["head"]==HEAD and bundle["tree"]==TREE
    fresh={r["path"]:r for r in bundle["files"]}
    source_binding={}
    def bind_source(path,sha):
        t=files[path]
        matches=[v for v in source_lookup.get(sha,[]) if v[2]["git_blob"]==t["sha"] and v[2]["bytes"]==t["size"]]
        if matches:
            label,name,r=matches[0];b=raw(label,name);assert pin(b)["sha256"]==sha;how={"archive":label,"member":name}
        else:
            row=fresh[path];b=row["content"].encode();p=pin(b);assert p["sha256"]==sha and p["git_blob"]==t["sha"] and p["bytes"]==t["size"];how={"fresh_git_blob":t["sha"]}
        source_binding[path]=dict(pin(b),**how)
    formal_run=unapi("full-0.json");formal_jobs=unapi("full-1.json")["jobs"];formal_art=unapi("full-2.json")["artifacts"]
    record_jobs=unapi("full-3.json")["jobs"];record_art=unapi("full-4.json")["artifacts"]
    assert formal_run["id"]==47401314575 and formal_run["head_sha"]==HEAD and formal_run["head_commit"]["tree_id"]==TREE and formal_run["conclusion"]=="success"
    alljobs={j["id"]:j for j in formal_jobs+record_jobs};allarts={a["id"]:a for a in formal_art+record_art}
    for a in summary["artifacts"]:
        j=alljobs[a["job"]];art=allarts[a["artifact_id"]]
        assert j["head_sha"]==HEAD and j["run_id"]==a["run"] and j["conclusion"]=="success" and j["run_attempt"]==1
        assert art["size_in_bytes"]==a["original_zip"]["bytes"] and art["digest"]=="sha256:"+a["original_zip"]["sha256"]
        assert art["workflow_run"]["id"]==a["run"] and art["workflow_run"]["head_sha"]==HEAD
    cold=obj("formal","hia-formal-cold.json")
    assert raw("formal","hia-formal-cold.json")==raw("formal","hia-formal-cold.native-cold/cold/final-cold.json")
    assert cold["status"]=="NATIVE_COLD_SELFHOST_REPLAY_PASS" and cold["returncode"]==0
    assert cold["qualification_wall_limit_seconds"]==180 and cold["cleanup_wall_limit_seconds"]==3
    assert cold["wall_elapsed_ns"]<180000000000 and cold["cleanup_wall_elapsed_ns"]<3000000000
    assert len(cold["checks"])==14 and all(v is True for v in cold["checks"].values())
    assert len(cold["qualification_families"])==19 and all(v=={"original":True,"modified":True} for v in cold["qualification_families"].values())
    phases=cold["phases"];assert len(phases)==60 and len({p["id"] for p in phases})==60 and sum(p["node_count"] for p in phases)==479882
    for p in phases:
        assert p["node_count"]==p["nodes_retained"] and p["returncode"]==0 and p["cleanup_complete"] is True and p["sealed"] is True
        for key in ("plan_sha256","journal_sha256","archive_sha256"):
            assert source_lookup[p[key]],(p["id"],key)
    dist=obj("formal","hia-formal-cold.native-cold/distribution.json")
    assert dist["passed"] is True and dist["cold_fresh"] is True and dist["scope"]=="cold_only"
    assert dist["native_distribution_qualified"] is False and dist["whole_worker_or_public_qualification_claimed"] is False
    assert dist["source_count"]==len(cold["source_manifest"])==1897 and dist["source_total_bytes"]==343480703
    native_total=0
    for name,sha in cold["source_manifest"].items():
        row=archive_rows["formal"]["hia-formal-cold.native-cold/cold/source/"+name]
        assert row["sha256"]==sha and row["git_blob"]==files[name]["sha"] and row["bytes"]==files[name]["size"]
        native_total+=row["bytes"]
    assert native_total==343480703
    owners={kind:owner(raw("formal","hia-formal-cold.native-cold/"+kind+"/process-owner.receipt")) for kind in ("cold","toolchain")}
    assert owners["cold"]["request_to_cleanup_ns"]==cold["nested_wall_elapsed_ns"]
    assert owners["cold"]["cleanup_to_report_ns"]==cold["cleanup_wall_elapsed_ns"]
    compiler="acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9"
    assert cold["generation_sha256"]==[compiler]*3
    generations=obj("formal","hia-formal-cold.generations.json")
    assert generations["source_head"]==HEAD and generations["location_index_only"] is True
    for g in generations["generations"]:
        image=raw("formal","hia-formal-cold.native-cold/cold/qualification/base/"+g["name"]+".flat")
        assert len(image)==g["produced_bytes"]==641344 and pin(image)["sha256"]==g["produced_sha256"]==compiler
    helper_records={}
    for directory,case,source_path in [("formal-native-cnf","cnf","examples/hia_bootstrap/cnf.hepta"),("formal-native-decoder","safe-core-x64-decode","examples/hia_bootstrap/safe_core_x64_decode.hepta")]:
        manifest=obj("formal",directory+"/manifest.json");receipt=obj("formal",directory+"/"+case+".receipt.json")
        assert manifest["compiler_sha256"]==receipt["artifact_sha256"]==compiler and receipt["abi_status"]==0 and receipt["status"]=="returned" and receipt["source_unchanged"] is True
        image=raw("formal",directory+"/"+case+".image.bin");inp=raw("formal",directory+"/"+case+".input.bin")
        assert pin(image)["sha256"]==manifest["image_sha256"]==receipt["produced_sha256"] and len(image)==receipt["produced_bytes"]
        assert pin(inp)["sha256"]==manifest["source_sha256"]==receipt["source_sha256"] and len(inp)==receipt["input_bytes"]
        bind_source(source_path,manifest["source_sha256"])
        streams=obj("formal",directory+"/"+case+".process-streams.json")
        assert streams["returncode"]==0 and streams["timed_out"] is False and streams["request_sha256"]==pin(raw("formal",directory+"/"+case+".request.json"))["sha256"]
        for s in streams["streams"].values():
            packed=raw("formal",directory+"/"+s["file"]);assert len(packed)==s["stored_bytes"] and pin(packed)["sha256"]==s["stored_sha256"]
            dec=zlib.decompress(packed);assert len(dec)==s["raw_bytes"] and pin(dec)["sha256"]==s["raw_sha256"]
        helper_records[case]={"manifest":manifest,"receipt_pin":pin(raw("formal",directory+"/"+case+".receipt.json")),"image":pin(image),"input":pin(inp),"streams_pin":pin(raw("formal",directory+"/"+case+".process-streams.json"))}
    loaded=obj("formal","hia-safe-core-loaded/report.json")
    assert loaded["ok"] is True and loaded["status"]=="passed" and loaded["expected_head"]==HEAD
    assert loaded["source_before"]==loaded["source_after"] and loaded["source_before"]["head"]==HEAD and loaded["source_before"]["tree"]==TREE and loaded["source_before"]["tracked_files"]==8603 and loaded["source_before"]["status"]==""
    assert loaded["default_release_changed"] is False and loaded["isa_implementation_soundness_proved"] is False and loaded["whole_language_soundness_proved"] is False and loaded["serialized_receipt_is_authority"] is False
    assert [c["case"] for c in loaded["cases"]]==["scalar_add","guarded_update","read_byte"]
    loaded_rows=[]
    for c in loaded["cases"]:
        base="hia-safe-core-loaded/"+c["case"]+"/";assert obj("formal",base+"result.json")==c
        assert c["resources_closed"] is True and c["loaded_before"]==c["loaded_after"]
        b=c["loaded_before"];v=c["validation"]
        assert b["exact_live_executable_bytes_observed"] is True and b["exact_sealed_file_bytes_observed"] is True and b["loaded_mapping"]["seals"]==15
        image=raw("formal",base+"candidate.so");object_raw=raw("formal",base+"candidate.o");source=raw("formal",base+"source.core.hepta")
        assert pin(source)["sha256"]==c["source_sha256"]
        binding=b["image_binding"]
        assert binding==v["image_binding"] and pin(image)["sha256"]==binding["final_image_sha256"] and pin(object_raw)["sha256"]==binding["object_sha256"]
        ranges=b["executable_ranges"]
        joined=b"".join(image[x["file_offset"]:x["file_offset"]+x["bytes"]] for x in ranges)
        assert len(joined)==b["loaded_executable_bytes"] and pin(joined)["sha256"]==b["loaded_executable_sha256"]
        sections,named=elf_sections(image);text=named[".text"];linked=image[text[4]:text[4]+text[5]]
        assert text[4]==binding["linked_text_file_offset"] and text[3]==binding["linked_text_vaddr"] and pin(linked)["sha256"]==binding["linked_text_sha256"]
        assert b["entry_file_offset"]==text[4]+binding["entry_offset"]
        osx,ons=elf_sections(object_raw);rel=ons[".rela.text"];symbols=osx[rel[6]];strings=osx[symbols[6]];strs=object_raw[strings[4]:strings[4]+strings[5]]
        actual_rels=[]
        for at in range(rel[4],rel[4]+rel[5],rel[9]):
            offset,info,addend=struct.unpack_from("<QQq",object_raw,at);sym=struct.unpack_from("<IBBHQQ",object_raw,symbols[4]+(info>>32)*symbols[9]);name=strs[sym[0]:].split(b"\0",1)[0].decode();disp=struct.unpack_from("<i",linked,offset)[0]
            actual_rels.append({"addend":addend,"displacement":disp,"linked_target":text[3]+offset+4+disp,"offset":offset,"symbol":name,"type":info&0xffffffff})
        assert actual_rels==binding["relocations"]
        assert v["ok"] is True and v["complete"] is True and v["status"]=="smt_validated" and v["backend_implementation_sha256"] is None
        assert v["claims"]["all_input_refinement_in_independent_model"] is True and v["claims"]["exact_final_image_and_relocations_bound"] is True
        for key in ("machine_checked_isa_refinement_proved","python_checker_soundness_proved","whole_language_soundness_proved","serialized_receipt_authorizes_execution"):
            assert v["claims"][key] is False
        assert len(v["obligations"])==5
        for q in v["obligations"]:
            assert q["result"]==q["expected"] and pin(raw("formal",base+"queries/"+q["query_file"]))["sha256"]==q["query_sha256"]
            assert obj("formal",base+"queries/"+q["query_file"]+".result.json")==q
        for name,sha in v["source_identity"].items():
            if name.endswith(".py"):bind_source("hepta/"+name,sha)
        for h in v["checker"]["input_execution"]["native_helpers"]:
            key="cnf" if h["schema"]=="hepta.hia.cnf-native.v1" else "safe-core-x64-decode"
            assert h["mapped_image_sha256"]==helper_records[key]["image"]["sha256"] and h["image_bytes"]==helper_records[key]["image"]["bytes"]
        assert c["finite_observation"]["status"]=="passed" and c["finite_observation"]["whole_domain_native_execution_claimed"] is False
        loaded_rows.append({"case":c["case"],"image":pin(image),"object":pin(object_raw),"source":pin(source),"exact_executable_ranges_sha256":b["loaded_executable_sha256"],"relocations":actual_rels,"native_calls_reported":c["finite_observation"]["native_calls"],"model_counts":v["model_counts"],"solver":v["checker"]["solver"],"claims":v["claims"],"assumptions":v["assumptions"],"unproved_obligations":v["unproved_obligations"]})
    proof_reports={}
    for name in ("hia-formal-inventory/report.json","hia-selected_formal/qualification.json","hia-register_safety/qualification.json","hia-initialization_prefix/qualification.json"):
        p=obj("formal",name);assert p["status"] in ("passed","kernel_checked_abstract_models") and p["positive"]["returncode"]==0
        if "ok" in p:assert p["ok"] is True
        neg=p.get("negative_mutations",p.get("negative_controls",[]))
        assert neg and all(n["returncode"]!=0 for n in neg)
        assert p["claims"]["whole_language_soundness_proved"] is False
        for path,sha in p["source_identity"].items():bind_source(path,sha)
        proof_reports[name]={"pin":pin(raw("formal",name)),"theorems":len(p["theorems"]),"negative_count":len(neg),"claims":p["claims"]}
    assert proof_reports["hia-formal-inventory/report.json"]["theorems"]==114
    assert proof_reports["hia-initialization_prefix/qualification.json"]["theorems"]==16 and proof_reports["hia-initialization_prefix/qualification.json"]["negative_count"]==3
    formal_log=(ROOT/"logs/145280170207.log").read_text()
    assert re.search(r"Ran 87 tests in 22\.518s",formal_log) and re.search(r"Z OK\s*(?:\n|$)",formal_log)
    record_rows=[]
    for label in ("record-3-11","record-3-12","record-3-13","record-3-14"):
        env=obj(label,"environment.json");generated=obj(label,"generated-source.json");boot=obj(label,"bootstrap/report.json");comp=obj(label,"components/report.json");host=obj(label,"host-binding/report.json")
        assert env["source_commit"]==generated["source_commit"]==HEAD and generated["matches_checked_in"] is True
        assert generated["git_blob_sha1"]==files[generated["repository_path"]]["sha"] and generated["sha256"]==generated["checked_in_sha256"]
        assert boot["passed"] is True and boot["source_inputs_unchanged"] is True and boot["three_generations_byte_identical"] is True and boot["full_cold_qualification"] is False
        for g in boot["generations"]:
            b=raw(label,"bootstrap/"+g["label"]+".image.bin");assert len(b)==641344 and pin(b)["sha256"]==g["artifact"]["sha256"]==compiler
            assert g["native_compile_receipt"]["abi_status"]==0 and g["native_compile_receipt"]["status"]=="returned"
        assert comp["passed"] is True and host["passed"] is True and comp["source_and_compiler_unchanged"] is True and host["source_and_compiler_unchanged"] is True
        assert comp["whole_program_verification_qualified"] is False and comp["default_public_import_activation_qualified"] is False
        for key in ("default_command_distribution_qualified","strict_matching_cold_construction_qualified","whole_native_delivery_qualified"):
            assert host[key] is False
        assert host["development_candidate"] is True and host["installed_payload_unchanged"] is True and host["native_old_record_body_calls"]==0
        assert len(comp["commands"])==14 and all(x["returncode"]==0 for x in comp["commands"])
        negatives={"missing-installed-owner","changed-installed-provider","changed-runtime-pin","changed-installed-owner","duplicate-installed-profile-key"}
        assert len(host["commands"])==20 and {x["label"] for x in host["commands"] if x["returncode"]!=0}==negatives
        for scope,p in (("components",comp),("host-binding",host)):
            assert all(g["passed"] is True for g in p["gate_reports"].values())
            for command in p["commands"]:
                for stream in ("stdout","stderr"):
                    data=raw(label,scope+"/"+command["label"]+"."+stream);expected=command[stream]
                    assert len(data)==expected["bytes"] and pin(data)["sha256"]==expected["sha256"]
            for path,pinned in p["source_inputs"].items():bind_source(path,pinned["sha256"])
        assert len(host["controls"])==19 and all(x["refused"] is True for x in host["controls"])
        for lane,p in host["public_import"].items():
            assert p["passed"] is True and p["default_distribution_activated"] is False and p["whole_program_native_qualified"] is False
        assert host["public_import"]["native"]["observations"]==host["public_import"]["reference"]["observations"]
        assert host["original_public_tests_per_lane"]==comp["gate_reports"]["public-import"]["original_public_tests_per_lane"]==21
        assert comp["image"]==host["image"]
        assert any(v["sha256"]==comp["image"]["sha256"] and v["bytes"]==comp["image"]["bytes"] for v in archive_rows[label].values())
        transformation=host["build"]["profile"]["runtime_source_transformations"]
        assert set(transformation)=={"hepta/hia_program.py"} and transformation["hepta/hia_program.py"]["original_module"]["sha256"]==source_binding["hepta/hia_program.py"]["sha256"]
        record_rows.append({"label":label,"python":comp["python"],"generated_source":{k:generated[k] for k in ("source_commit","repository_path","git_blob_sha1","sha256","bytes")},"bootstrap_pin":pin(raw(label,"bootstrap/report.json")),"components_pin":pin(raw(label,"components/report.json")),"host_pin":pin(raw(label,"host-binding/report.json")),"compiler":comp["compiler"],"image":comp["image"],"component_gates":list(comp["gate_reports"]),"component_commands":len(comp["commands"]),"host_commands":len(host["commands"]),"host_expected_negative_labels":sorted(negatives),"refusal_controls":len(host["controls"]),"public_tests_per_lane":21,"public_observation_pairs":host["installed_public_observation_pairs"],"runtime_source_transformations":transformation,"whole_native_delivery_qualified":False,"strict_matching_cold_construction_qualified":False,"default_command_distribution_qualified":False})
    for z in zips.values():z.close()
    after={str(p):stamp(p) for p in inputs};assert before==after
    result={"schema":"hepta.f29.independent-formal-and-record-semantic-readback.v1","status":"PASS_ORIGINAL_F29_FORMAL_AND_RECORD_SCOPES_ONLY","head":HEAD,"tree":TREE,"native_or_project_executed":False,"original_full_zip_crc_sha_git_readback":capsule,"canonical_git_tree_count":len(dirs),"full_tracked_leaves":len(files),"jobs":{str(k):{q:j[q] for q in ("id","run_id","head_sha","run_attempt","name","status","conclusion","started_at","completed_at")} for k,j in alljobs.items()},"native_source_domain":{"files":1897,"bytes":native_total,"all_original_member_sha_and_git_equal_exact_head":True},"source_bindings":source_binding,"cold":{"report_pin":pin((ROOT/"formal/selected/hia-formal-cold.json").read_bytes()),"wall_elapsed_ns":cold["wall_elapsed_ns"],"nested_wall_elapsed_ns":cold["nested_wall_elapsed_ns"],"cleanup_wall_elapsed_ns":cold["cleanup_wall_elapsed_ns"],"original_limits_seconds":[180,3],"phase_count":60,"qualification_nodes":479882,"checks":cold["checks"],"families":cold["qualification_families"],"all_declared_plan_journal_archive_pins_resolve_to_complete_original_members":True,"owners":owners,"native_distribution_qualified":False},"proof_helpers":helper_records,"loaded_cases":loaded_rows,"loaded_finite_native_calls_reported":sum(x["native_calls_reported"] for x in loaded_rows),"formal_proofs":proof_reports,"original_87_test_log_pin":pin((ROOT/"logs/145280170207.log").read_bytes()),"record_domains":record_rows,"used_complete_member_pins":[dict(archive=k[0],path=k[1],**v) for k,v in sorted(used.items())],"input_before":before,"input_after":after,"all_inputs_nine_fields_unchanged":True,"other_same_head_verified_workflow_failure_unchanged":True,"all_P0_not_closed":True,"R9_or_live_loaded_controller_qualification_granted":False,"elapsed_ns":time.monotonic_ns()-START,"budget_seconds":300}
    target=OUT/"semantic-review.json";rawreport=(json.dumps(result,sort_keys=True,indent=2)+"\n").encode()
    with target.open("xb") as f:f.write(rawreport);f.flush();os.fsync(f.fileno())
    remaining();print(json.dumps({"status":result["status"],"review":pin(rawreport),"source_bindings":len(source_binding),"actual_members_used":len(used),"elapsed_ns":result["elapsed_ns"]}),flush=True)
if __name__=="__main__":main()


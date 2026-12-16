"""Read complete original 352d preseed/prepare data; no project imports or execution."""
from pathlib import Path, PurePosixPath
import ast, binascii, gzip, hashlib, json, os, stat, time, zipfile

HERE = Path(__file__).resolve().parent
INPUT = HERE / "originals"
OUT = HERE / "readback002"
SOURCE_TREE = Path("/tmp/hia-unified-native-core-pipeline-001/registration/PUBLIC_TREE.json")
OLD_HEAD = "352d4edc034859c31fc18eb33c47b36e7d79ee65"
OLD_TREE = "6af70ab8737fd0326fb34ca4b0a5728c84902939"
NEW_HEAD = "5cb6a81861295e3a7072ead12993a7e5093e3cf5"
NEW_TREE = "83b1084186303481405f5182adc04f62ae8af76c"
ZIP_PIN = {"bytes":9719587,"sha256":"deda38b41346a0eb7c5e73d3ac8a0954dbba267612a8aa3f46139cffb02e5dbb","git_blob":"d07e538e7b7241fce2a5911678af10631e4f760f"}
def pin(raw):
    return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),
            "git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}
def require(ok, message):
    if not ok: raise ValueError(message)
def physical(path):
    q=path.lstat()
    require(stat.S_ISREG(q.st_mode) and not path.is_symlink() and q.st_nlink==1,str(path))
    return {k:getattr(q,k) for k in ("st_dev","st_ino","st_mode","st_size","st_nlink","st_uid","st_gid","st_mtime_ns","st_ctime_ns")}
def read(path):
    before=physical(path); raw=path.read_bytes()
    require(physical(path)==before,"physical input changed "+str(path))
    return raw, {"path":str(path),"pin":pin(raw),"physical":before}
def check_pin(raw, expected):
    actual=pin(raw)
    require(all(actual[k]==expected[k] for k in ("bytes","sha256")), "bytes/SHA mismatch")
    if "git_blob" in expected: require(actual["git_blob"]==expected["git_blob"],"Git blob mismatch")
    return actual
def merkle(rows):
    root={}
    for row in rows:
        parts=PurePosixPath(row["path"]).parts
        require(parts and all(x not in ("", ".", "..") for x in parts), "bad source path")
        at=root
        for part in parts[:-1]:
            if part not in at: at[part]={}
            require(isinstance(at[part],dict),"tree conflict")
            at=at[part]
        require(parts[-1] not in at,"duplicate source path")
        at[parts[-1]]=(row["mode"],row["git_blob"])
    def hash_tree(node):
        body=bytearray()
        for name,value in sorted(node.items(),key=lambda x:(x[0]+("/" if isinstance(x[1],dict) else "")).encode()):
            mode,sha=("40000",hash_tree(value)) if isinstance(value,dict) else value
            body.extend(mode.encode()+b" "+name.encode()+b"\0"+bytes.fromhex(sha))
        return hashlib.sha1(b"tree "+str(len(body)).encode()+b"\0"+body).hexdigest()
    return hash_tree(root)
def assignment(text,name):
    tree=ast.parse(text)
    vals=[ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets)]
    require(len(vals)==1,"one assignment "+name)
    return vals[0]
def main():
    require(not OUT.exists(),"unique readback directory exists")
    OUT.mkdir(mode=0o700)
    started=time.monotonic_ns(); frozen=[]
    def data(path):
        raw,row=read(path);frozen.append(row);return raw
    archive=data(INPUT/"ORIGINALS.zip");check_pin(archive,ZIP_PIN)
    manifest=json.loads(data(INPUT/"ARTIFACT_MANIFEST.json"))
    original_preseed=data(INPUT/"PRESEED_REPORT.json")
    observer=data(INPUT/"observe_original_fresh_normal.py")
    workflow=data(INPUT/"workflow_original.yml")
    public=json.loads(data(SOURCE_TREE))
    require(not public["truncated"] and public["sha"]==NEW_TREE,"new public tree")
    new_rows=[{"path":r["path"],"mode":r["mode"],"git_blob":r["sha"],"bytes":r["size"]} for r in public["tree"] if r["type"]=="blob"]
    require(len(new_rows)==11481 and sum(r["bytes"] for r in new_rows)==728074578 and merkle(new_rows)==NEW_TREE,"new full Merkle")
    require(manifest["artifact"]==ZIP_PIN and manifest["run_id"]==49846639333 and manifest["job_id"]==153594356112 and manifest["artifact_id"]==17022368576,"actual original metadata")
    require(manifest["source_head"]==OLD_HEAD and manifest["source_tree"]==OLD_TREE,"original source binding")
    member_rows=manifest["members"]
    require(len(member_rows)==333 and len({r["path"] for r in member_rows})==333,"member inventory")
    files={}
    with zipfile.ZipFile(INPUT/"ORIGINALS.zip") as z:
        infos=z.infolist()
        require(len(infos)==333 and len({i.filename for i in infos})==333,"ZIP inventory")
        require({i.filename for i in infos}=={r["path"] for r in member_rows},"exact complete ZIP set")
        index={r["path"]:r for r in member_rows}
        for info in infos:
            path=PurePosixPath(info.filename)
            require(not path.is_absolute() and all(x not in ("", ".", "..") for x in path.parts) and not info.is_dir(),"ZIP path")
            raw=z.read(info)
            row=index[info.filename]
            check_pin(raw,row)
            require(len(raw)==info.file_size and info.compress_size==row["compressed_bytes"] and info.CRC==row["crc32"]==binascii.crc32(raw) and info.external_attr>>16==row["mode"],"ZIP metadata")
            files[info.filename]=raw
    require(sum(len(x) for x in files.values())==47911927,"expanded byte inventory")
    require(files["DRIVER.py"]==observer==files["runner/observe_native_prepare.py"],"actual runner source")
    require(files["runner/.github/workflows/hia-private-header-core-pipeline-fresh61-normal.yml"]==workflow,"actual workflow")
    require(files["fresh-preseed/report.json"]==original_preseed,"complete preseed report")
    result=json.loads(files["RESULT.json"]);preseed=json.loads(original_preseed)
    prepare=json.loads(files["preparation/report.json"])
    require(result["status"]=="PASS" and result["source_head"]==OLD_HEAD and result["before_source_tree"]==OLD_TREE and result["prepared_tree"]==OLD_TREE,"original terminal")
    require(result["source_modified"] is False and result["changed_sources"]==[] and result["postflight_errors"]==[] and result["same_head_preseed_and_preparation"] is True,"original complete unchanged")
    require(all(result[k] is False for k in ("whole_cold_qualified","whole_native_delivery_qualified","prior_qualification_transferred","prior_preseed_execution_reused")),"original scope")
    maps=[json.loads(gzip.decompress(files[n])) for n in ("SOURCE_BEFORE.json.gz","PRESEED_SOURCE_AFTER.json.gz","SOURCE_AFTER.json.gz")]
    require(maps[0]==maps[1]==maps[2] and len(maps[0])==11465 and sum(x["bytes"] for x in maps[0])==727659582 and merkle(maps[0])==OLD_TREE,"all original source maps/Merkle")
    old_map={r["path"]:r for r in maps[0]};new_map={r["path"]:r for r in new_rows}
    require(files["PRESEED_PHYSICAL_BEFORE.json.gz"]==files["PRESEED_PHYSICAL_AFTER.json.gz"]==files["PRESEED_SOURCE_AFTER_PHYSICAL.json.gz"],"preseed original physical maps")
    require(json.loads(files["RUNNER_BEFORE.json"])==json.loads(files["RUNNER_AFTER.json"]),"original runner unchanged")
    calls=result["calls"];require(len(calls)==2,"two original owners")
    for call,prefix in zip(calls,("preseed-owner/","")):
        require(call["returncode"]==0 and call["timed_out"] is False and all(call[k] is True for k in ("leader_reaped","process_group_absent","echild")),"original outer completion")
        require(call["wall_seconds"]<600,"original outer deadline")
        for name in ("stdout","stderr"):check_pin(files[prefix+name],call[name])
    require(result["limits"]=={"original_native_preseed_invocation_seconds":30,"original_module_seconds":120,"original_contract_producer_seconds":30,"outer_preseed_seconds":600,"outer_preparation_seconds":600,"term_wait_seconds":3,"kill_wait_seconds":3},"original budgets")
    require(preseed["passed"] is True and preseed["current_source_pins_preserved"] is True,"original61 PASS")
    require(preseed["sources"]==assignment(observer.decode(),"EXPECTED_SEED_SOURCES"),"original16 input inventory")
    require(tuple(c["label"] for c in preseed["invocations"])==assignment(observer.decode(),"EXPECTED_SEED_CALLS"),"original61 labels")
    require(tuple(sorted(preseed["products"]))==assignment(observer.decode(),"EXPECTED_PRODUCTS"),"original6 inventory")
    require(all(preseed[k] is False for k in ("whole_cold_qualified","whole_native_delivery_qualified","target_or_successor_compiler_used","historical_qualification_reused")),"preseed scope")
    original_root=str(PurePosixPath(preseed["initial_root_receipt"]["path"]).parent.parent)
    def member(path):
        require(path.startswith(original_root+"/"),"original locator outside original output")
        return path[len(original_root)+1:]
    checked_preseed=[]
    for ordinal,call in enumerate(preseed["invocations"]):
        require(call["returncode"]==0 and call["wall_elapsed_ns"]<30_000_000_000,"original preseed call result/deadline")
        prefix="fresh-preseed/calls/%03d-%s"%(ordinal,call["label"])
        for suffix,field in ((".stdin.bin","input"),(".stdout.bin","stdout"),(".stderr.bin","stderr")):
            check_pin(files[prefix+suffix],call[field])
        require(files[prefix+".stderr.bin"]==b"","original preseed stderr")
        check_pin(files[member(call["executable"])],call["executable_pin"])
        checked_preseed.append({"ordinal":ordinal,"label":call["label"],"executable":member(call["executable"])})
    for row in preseed["historical_bootstrap_inputs"]+preseed["initial_roots"]+list(preseed["products"].values()):
        check_pin(files[member(row["path"])],row)
    check_pin(files[member(preseed["initial_root_receipt"]["path"])],preseed["initial_root_receipt"])
    require(len(preseed["initial_roots"])==len(preseed["historical_bootstrap_inputs"])==7,"seven roots")
    source_pins=dict(preseed["sources"])
    source_pins["tools/hia_native_cold_preseed.py"]=preseed["driver"]
    source_pins["tools/generate_hia_cold_qualification_driver.py"]=preseed["current_root_derivations"]["hia-cold-qualification-driver"]["independent_reference_author"]
    source_pins.update(preseed["current_root_derivations"]["hia-cold-process-owner"]["authoring_inputs"])
    require(len(source_pins)==21,"exact21 source set")
    source_relations=[]
    for name,expected in sorted(source_pins.items()):
        if name in preseed["sources"]:
            label=PurePosixPath(name).stem+"-core"
            selected=[(i,c) for i,c in enumerate(preseed["invocations"]) if c["label"]==label]
            require(len(selected)==1,"actual whole-HIA source call")
            ordinal,call=selected[0]; locator="fresh-preseed/calls/%03d-%s.stdin.bin"%(ordinal,label);raw=files[locator]
        else:
            locator=str(INPUT/"preseed-source"/name);raw=data(Path(locator))
        actual=check_pin(raw,expected)
        require(old_map[name]["git_blob"]==actual["git_blob"] and old_map[name]["bytes"]==actual["bytes"] and old_map[name]["sha256"]==actual["sha256"],"original source map binding "+name)
        require(new_map[name]=={k:old_map[name][k] for k in ("path","mode","git_blob","bytes")},"new source is not same immutable input "+name)
        source_relations.append({"path":name,"actual_source":locator,**actual,"mode":new_map[name]["mode"],"old_and_new_full_tree_leaf_equal":True})
    require(prepare["passed"] is True and prepare["base_commit"]==OLD_HEAD and prepare["source"]==result["source"],"original prepare source")
    require(prepare["changed_sources"]==[] and prepare["changed_development_artifacts"]==[] and prepare["source_count"]==1919,"original prepare unchanged")
    require(tuple(c["label"] for c in prepare["calls"])==assignment(observer.decode(),"EXPECTED_CALL_LABELS"),"original11 inventory")
    for c in prepare["calls"]:
        own=c["process_ownership"];require(c["returncode"]==0 and own["preparation_completed"] is True and own["timed_out"] is False and own["cleanup"]["complete"] is True and own["cleanup"]["observed_echild"] is True,"original normal call")
        expected_seconds=30 if c["label"]=="native-contract-producer" else 120
        require(own["qualification_seconds"]==expected_seconds and own["cleanup_seconds"]==3,"original native/host deadline")
        for name in ("stdout","stderr"):check_pin(files["preparation/"+c["label"]+"."+name],c[name])
        owner_raw=files["preparation/"+c["label"]+".owner.json"]
        owner_value=json.loads(owner_raw)
        summary_keys={"preparation_completed","terminated_descendants","receipt_sha256","work_started_ns","supervisor_returncode","work_deadline_ns"}
        require(set(own)-set(owner_value)==summary_keys and not set(owner_value)-set(own),"exact owner summary fields")
        require(owner_value=={k:own[k] for k in owner_value},"complete raw owner fields")
        require(hashlib.sha256(owner_raw).hexdigest()==own["receipt_sha256"] and own["supervisor_returncode"]==0 and own["terminated_descendants"]==0,"raw owner receipt binding")
        require(own["work_deadline_ns"]-own["work_started_ns"]==expected_seconds*1_000_000_000,"original whole deadline")
        request_raw=files["preparation/"+c["label"]+".owner.json.request.json"]
        require(hashlib.sha256(request_raw).hexdigest()==own["request_sha256"],"owner request identity")
    require(result["captured_inputs_before"].keys()==result["captured_inputs_after"].keys(),"complete captured set")
    for name,before in result["captured_inputs_before"].items():
        after=result["captured_inputs_after"][name]
        require(before["pin"]==after["pin"] and before["physical_identity_required"]==after["physical_identity_required"],"captured before/after pins")
        if before["physical_identity_required"]:require(before["stamp"]==after["stamp"],"captured original physical")
        if name.startswith(original_root+"/"):check_pin(files[member(name)],before["pin"])
        elif name.startswith(result["source"]+"/"):
            relative=name[len(result["source"])+1:];require({k:old_map[relative][k] for k in ("bytes","sha256")}==before["pin"],"captured source map")
    for row in frozen:
        actual_raw,actual_row=read(Path(row["path"]));require(actual_row==row,"new puredata input changed")
    proof={"schema":"hepta.audit.native-budgeted-normal1920-preseed-input-readback.v1","status":"PASS",
           "old_source_head":OLD_HEAD,"old_source_tree":OLD_TREE,"new_source_head":NEW_HEAD,"new_source_tree":NEW_TREE,
           "original_run_id":49846639333,"original_job_id":153594356112,"original_artifact_id":17022368576,
           "archive":ZIP_PIN,"members":333,"expanded_bytes":47911927,"original_source_files":11465,
           "original_source_bytes":727659582,"new_source_files":11481,"new_source_bytes":728074578,
           "preseed_source_inputs":source_relations,"source_inputs":21,"native_hia_sources":16,"host_author_sources":5,
           "original_preseed_calls":61,"original_normal_calls":11,"inventory_products":6,"initial_roots":7,
           "original_helper_head":preseed["current_root_derivations"]["hia-cold-process-owner"]["helper_source_head"],
           "original_preseed_passed":True,"current_21_source_bytes_identical":True,
           "existing_preseed_may_be_used_as_immutable_inputs_for_new_generation":True,
           "new_same_head_fresh_preseed_qualified":False,"new_normal_preparation_executed":False,
           "new_cold_qualified":False,"old_physical_identity_reused":False,"project_imports":0,"native_calls":0,
           "limits_unchanged":result["limits"],"actual_original_outer_calls":calls,
           "elapsed_ns":time.monotonic_ns()-started}
    (OUT/"READBACK.json").write_text(json.dumps(proof,indent=2,sort_keys=True)+"\n")
    (OUT/"FILES.json").write_text(json.dumps({"frozen_inputs":frozen,"original_members":member_rows},indent=2,sort_keys=True)+"\n")
    (OUT/"PRESEED_INPUTS.json").write_text(json.dumps(source_relations,indent=2,sort_keys=True)+"\n")
    print(json.dumps({k:proof[k] for k in ("status","members","expanded_bytes","source_inputs","original_preseed_calls","original_normal_calls","elapsed_ns")},sort_keys=True))
if __name__=="__main__":main()

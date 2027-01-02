from __future__ import annotations
import ast,base64,copy,hashlib,json,stat,time,zlib
from pathlib import Path
ROOT=Path("/tmp/hia-root-r52-a79e-r1")
started=time.monotonic()
inputs=json.loads((ROOT/"NATIVE9_ROOT_REVIEW_INPUTS.json").read_bytes())
raws=json.loads((ROOT/"NATIVE9_RAW_CARRIERS.json").read_bytes())
c=json.loads(raws["candidate_utf8"])
assert c==inputs["candidate"]
def oid(kind,b):
    return hashlib.sha1(kind.encode()+b" "+str(len(b)).encode()+b"\0"+b).hexdigest()
def pin(p,b):
    assert len(b)==p["bytes"],("bytes",p.get("path"))
    assert hashlib.sha256(b).hexdigest()==p["sha256"],("sha256",p.get("path"))
    assert oid("blob",b)==p["git_blob"],("git_blob",p.get("path"))
def tree(rows):
    dirs={"":{}}
    for r in rows:
        parts=r["path"].split("/"); parent=""
        for part in parts[:-1]:
            child=parent+"/"+part if parent else part
            dirs.setdefault(child,{})
            dirs[parent][part]=("40000",child,True)
            parent=child
        assert parts[-1] not in dirs[parent]
        dirs[parent][parts[-1]]=(r["mode"],r["git_blob"],False)
    hashes={}
    for path in sorted(dirs,key=lambda s:(s.count("/"),len(s)),reverse=True):
        entries=dirs[path]
        body=b""
        for name,(mode,value,is_dir) in sorted(entries.items(),key=lambda kv:(kv[0]+("/" if kv[1][2] else "")).encode()):
            sha=hashes[value] if is_dir else value
            body+=mode.encode()+b" "+name.encode()+b"\0"+bytes.fromhex(sha)
        hashes[path]=oid("tree",body)
    return hashes
pin({"bytes":3068451,"sha256":"6a2dbb5d10acc81b9d84aa2a1b910d51ea110bd0540c34151f3bf5142b5d0dd7","git_blob":"3fc1b6064718635560dd76e4d750fe96fbe38ff1"},raws["candidate_utf8"].encode())
api=inputs["actual_tree"]; commit=inputs["actual_commit"]
assert api["sha"]==c["actual_parent"]["tree"]=="548f9bd949ae7271d53fa5ab41c0381e42513145"
assert not api["truncated"]
assert commit["sha"]==c["actual_parent"]["head"]=="2b7ea66096e3e4d1405b768fcff187a2959d3696"
assert commit["tree"]["sha"]==api["sha"]
before_rows=[{"path":r["path"],"mode":r["mode"],"git_blob":r["sha"],"bytes":r["size"]} for r in api["tree"] if r["type"]=="blob"]
assert len(before_rows)==7511 and sum(r["bytes"] for r in before_rows)==303865034
before_map={r["path"]:r for r in before_rows}; after_map={r["path"]:r for r in c["source_delta"]["rows"]}
assert len(after_map)==7511 and before_map.keys()==after_map.keys()
changed=[]
for path,r in before_map.items():
    aft=after_map[path]
    if (r["mode"],r["git_blob"],r["bytes"])!=(aft["mode"],aft["git_blob"],aft["bytes"]): changed.append(path)
assert sorted(changed)==sorted(c["source_delta"]["changed_paths"])==["hepta/hia_optimization.py","tests/test_hia_optimization_scalar_cfg.py"]
file_review=[]
for f in c["source_delta"]["files"]:
    for which in ("before","after"): pin(f[which],f[which]["utf8"].encode())
    old,new=f["before"]["utf8"],f["after"]["utf8"]
    generated=old
    for span in f["spans"]:
        assert generated.count(span["before"])==1
        generated=generated.replace(span["before"],span["after"],1)
    assert generated==new
    assert before_map[f["path"]]["git_blob"]==f["before"]["git_blob"]
    assert after_map[f["path"]]["git_blob"]==f["after"]["git_blob"]
    file_review.append({"path":f["path"],"before":f["before"]["git_blob"],"after":f["after"]["git_blob"],"spans":len(f["spans"]),"old_bytes":len(old.encode()),"new_bytes":len(new.encode())})
before_hashes=tree(before_rows); after_hashes=tree(c["source_delta"]["rows"])
assert before_hashes[""]==api["sha"]
assert after_hashes[""]==c["source_delta"]["pre_regeneration_tree"]=="ca80597f6ff8272ab365c980b361a063270ff68e"
assert sum(r["bytes"] for r in after_map.values())==303871387
for t in c["source_delta"]["changed_trees"]: assert after_hashes[t["path"]]==t["sha"]
for f in c["reference_sources"]:
    pin(f,f["utf8"].encode())
    assert before_map[f["path"].removeprefix("reference/")]["git_blob"]==f["git_blob"]
prod,test=c["source_delta"]["files"]
old_ast,new_ast=ast.parse(test["before"]["utf8"]),ast.parse(test["after"]["utf8"])
def methods(t):
    return {cl.name+"."+n.name:n for cl in t.body if isinstance(cl,ast.ClassDef) for n in cl.body if isinstance(n,ast.FunctionDef) and n.name.startswith("test_")}
om,nm=methods(old_ast),methods(new_ast)
new_name="OptimizedDirectBuildTests.test_actual_post_close_publication_changes_keep_their_full_identity"
assert len(om)==43 and len(nm)==44 and nm.keys()-om.keys()=={new_name}
for k in om: assert ast.dump(om[k],include_attributes=False)==ast.dump(nm[k],include_attributes=False)
clean_ast=copy.deepcopy(new_ast)
for cl in clean_ast.body:
    if isinstance(cl,ast.ClassDef) and cl.name=="OptimizedDirectBuildTests":
        cl.body=[n for n in cl.body if not(isinstance(n,ast.FunctionDef) and n.name==new_name.split(".")[1])]
assert ast.dump(old_ast,include_attributes=False)==ast.dump(clean_ast,include_attributes=False)
fields=("st_dev","st_ino","st_mode","st_uid","st_gid","st_nlink","st_size","st_mtime_ns","st_ctime_ns")
def has_fields(source):
    return any(isinstance(n,(ast.Tuple,ast.List)) and all(isinstance(x,ast.Constant) for x in n.elts) and tuple(x.value for x in n.elts)==fields for n in ast.walk(ast.parse(source)))
assert has_fields(prod["after"]["utf8"])
for f in c["reference_sources"][:2]: assert has_fields(f["utf8"])
assert c["identity_contract"]["fields"]==list(fields)
assert c["test_domain"]["counts"]=={"source":13,"native":31,"module":44}
assert c["test_domain"]["full_native_execution_pending"] is True
attempts={}; carriers={}
for name in ("r1","r2"):
    raw=raws[name+"_utf8"].encode()
    spec=c["preserved_attempts"]["r1_failure_originals" if name=="r1" else "r2_complete_originals"]
    pin(spec,raw); ca=json.loads(raw); payload=zlib.decompress(base64.b64decode(ca["payload_base64"],validate=True))
    pin(ca["payload_pin"],payload)
    p=json.loads(payload); originals=p["originals"]; assert len(originals)==ca["members"]==137
    m={f["path"]:f for f in originals}; assert len(m)==137
    files=directories=links=0
    for f in originals:
        assert len(f["native9"])==9
        if f.get("directory"):
            assert stat.S_ISDIR(f["native9"][2]); directories+=1
        elif "utf8" in f:
            pin(f,f["utf8"].encode()); assert stat.S_ISREG(f["native9"][2]); files+=1
        elif "base64" in f:
            pin(f,base64.b64decode(f["base64"],validate=True)); files+=1
        else:
            assert stat.S_ISLNK(f["native9"][2]); links+=1
    assert m["BEFORE.json"]["utf8"]==m["AFTER.json"]["utf8"]
    cases={}
    for owner in ("before","candidate"):
        o=json.loads(m[owner+".owner.json"]["utf8"])
        assert o["qualification_seconds"]==180 and o["cleanup_seconds"]==3 and not o["timed_out"]
        assert o["cleanup"]["complete"] and o["cleanup"]["observed_echild"] and not o["cleanup"]["remaining_direct_children"]
        assert not o["cleanup"]["deadline_exceeded"] and not o["cleanup"]["errors"]
        r=json.loads(m[owner+"-evidence/REPORT.json"]["utf8"])
        assert r["expected"]==r["started"]==r["completed"] and len(r["expected"])==r["tests_run"]==8
        assert r["skipped"]==0 and len(r["cases"])==16
        assert r["product_executions"]==r["solver_executions"]==r["native_executor_calls"]==0
        for case in r["cases"]:
            assert case["events"]==["real-temporary-cleanup","real-close-EBADF","clock-after-real-close"]
            assert case["retained_fd"] is None
        cases[owner]={"status":r["status"],"methods":r["tests_run"],"cases":len(r["cases"]),"errors":r["errors"],"failures":r["failures"],"returncode":o["returncode"],"observed_inode_reuse":any(x["inode_reused"] for x in r["cases"])}
    attempts[name]={"status":p["status"],"members":len(originals),"files":files,"directories":directories,"links":links,"bookend_source_python_mapping_identity_unchanged":True,"results":cases}
    carriers[name]=m
assert attempts["r1"]["results"]["candidate"]["status"]=="FAIL"
assert attempts["r2"]["results"]["before"]["errors"]==5
assert attempts["r2"]["results"]["candidate"]["status"]=="PASS"
assert attempts["r2"]["results"]["candidate"]["errors"]==attempts["r2"]["results"]["candidate"]["failures"]==0
for which in ("before","candidate"):
    path=which+"/hepta/hia_optimization.py"
    assert carriers["r1"][path]["utf8"]==carriers["r2"][path]["utf8"]
assert carriers["r2"]["candidate/hepta/hia_optimization.py"]["utf8"]==prod["after"]["utf8"]
assert carriers["r2"]["candidate/tests/test_hia_optimization_scalar_cfg.py"]["utf8"]==test["after"]["utf8"]
for f in c["component_validation"]["all_key_originals"]+c["controls"]:
    pin(f,f["utf8"].encode())
    assert f["utf8"]==carriers["r2"][f["path"]]["utf8"]
r2=json.loads(carriers["r2"]["REPORT.json"]["utf8"])
assert r2["status"]=="PASS_DATA_ONLY_COMPARISON" and r2["closure"]==[]
assert (r2["qualification_seconds"],r2["cleanup_seconds"],r2["whole_seconds"])==(180,3,570)
report={"schema":"hia.root.native9-two-file-integration-review.v1","status":"PASS_METADATA_AND_ORIGINAL_REVIEW","parent":commit["sha"],"parent_tree":api["sha"],"candidate_tree":after_hashes[""],"source_files":7511,"source_bytes":303871387,"changes":file_review,"whole_module_ast_unchanged_after_removing_only_new_test":True,"old_methods":43,"new_methods":44,"identity_fields":fields,"originals":attempts,"original_r2_elapsed_seconds":r2["elapsed_seconds"],"full_native_execution_pending":True,"project_executions":0,"solver_executions":0,"native_executions":0,"reader_elapsed_seconds":time.monotonic()-started,"reader_scope":"Retained bytes, Git object/tree identities, AST structure and existing original process records only. No project qualification replay.","retained_preparation_notes":["Initial bounded inventory read expected a nonexistent R1 top-level REPORT.json; it was corrected to the actual evidence reports without launching any project work."]}
out=ROOT/"NATIVE9_ROOT_REVIEW.json";out.write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
print(json.dumps(report))


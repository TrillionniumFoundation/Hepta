from pathlib import Path
import ast, base64, gzip, hashlib, json, struct
root=Path("/workspace/scratch/38b49c2e4241/native-1913-38b4/bound-v8-normal-manifest")
def pin(b):
    return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()}
def get(side,path,sha):
    b=(root/side/path).read_bytes()
    assert pin(b)["git_blob"]==sha
    return b
before=get("before","tools/hia_current_composition_ordinary_binding.py","9ca4b507d01403229aabb2fde2e5b704e6965073")
after=get("after","tools/hia_current_composition_ordinary_binding.py","fa5822a61c61e52df43679df2b989c42c7aafbab")
bt=get("before","tests/test_hia_current_composition_ordinary_profile.py","277191c3e510d2f1c91481b04a81e2b5d808e890")
at=get("after","tests/test_hia_current_composition_ordinary_profile.py","80f7fb02f2f02a3a7cc0e8fee192ae3295402735")
for old,new,name in [(before,after,"PRODUCTION_EDITS.json"),(bt,at,"TEST_EDITS.json")]:
    edits=json.loads((root/name).read_bytes())
    current=old
    for a,b in edits:
        assert current.count(a.encode())==1
        current=current.replace(a.encode(),b.encode(),1)
    assert current==new
    for a,b in reversed(edits):
        assert current.count(b.encode())==1
        current=current.replace(b.encode(),a.encode(),1)
    assert current==old
def definitions(raw):
    text=raw.decode()
    return {n.name:ast.get_source_segment(text,n) for n in ast.parse(text).body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
old_defs,new_defs=definitions(before),definitions(after)
changed=[n for n in old_defs if old_defs[n]!=new_defs[n]]
assert changed==["validate_registry","check_normal_generation"]
marker="    labels = ("
a,b=old_defs["check_normal_generation"],new_defs["check_normal_generation"]
assert a[a.index(marker):]==b[b.index(marker):]
def methods(raw):
    text=raw.decode()
    return {c.name+"."+n.name:ast.get_source_segment(text,n) for c in ast.parse(text).body if isinstance(c,ast.ClassDef) for n in c.body if isinstance(n,ast.FunctionDef) and n.name.startswith("test_")}
old_tests,new_tests=methods(bt),methods(at)
assert len(old_tests)==27 and len(new_tests)==28
unchanged=[n for n in old_tests if old_tests[n]==new_tests[n]]
assert len(unchanged)==26
tree=ast.parse(at.decode())
carrier=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="NORMAL_MANIFEST_ORIGINALS_B64" for t in n.targets))
packed=base64.b64decode(carrier,validate=True)
assert pin(packed)["git_blob"]=="6ef68d2496aa8666cd9773368ad1b2a7dd104232"
expanded=gzip.decompress(packed)
assert pin(expanded)["git_blob"]=="b1ad6e134c18bf638cba66605e85cef3e183d132"
fixture=json.loads(expanded)
record_raw=base64.b64decode(fixture["report.json"],validate=True)
binary=base64.b64decode(fixture["source-manifest.hiasxm"],validate=True)
assert len(record_raw)==40458 and pin(record_raw)["sha256"]=="2a917654a41fb84ede9d7c8621d1b93e481bf80811aee9c4c471c736f5436fdb"
assert len(binary)==191472 and pin(binary)["sha256"]=="00377d76e5dcade00d729a89978f9229181670550fde9487819d3e2f69de4e78"
assert binary[:8]==b"HIASXM01" and struct.unpack_from("<3Q",binary,8)==(1913,1,0)
files,order,pos={},[],32
for _ in range(1913):
    length,size=struct.unpack_from("<2Q",binary,pos);pos+=16
    digest=binary[pos:pos+32].hex();pos+=32
    name=binary[pos:pos+length].decode("ascii");pos+=length
    assert name not in files
    files[name]={"bytes":size,"sha256":digest};order.append(name)
assert pos==len(binary) and order==sorted(order)
native={name:row["sha256"] for name,row in files.items()}
manifest=(json.dumps(native,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
assert len(manifest)==241181 and pin(manifest)["sha256"]=="7e68e25fa52442b35521895d4876669336b22d34d227f3c2bca0d42646017638"
rebuild=b"HIASXM01"+struct.pack("<3Q",len(native),1,0)+b"".join(struct.pack("<2Q",len(name.encode("ascii")),files[name]["bytes"])+bytes.fromhex(digest)+name.encode("ascii") for name,digest in sorted(native.items()))
assert rebuild==binary and sum(v["bytes"] for v in files.values())==350589660
record=json.loads(record_raw)
assert record["source_manifest"]=={k:pin(binary)[k] for k in ["bytes","sha256"]}
assert record["source_manifest"]!={k:pin(manifest)[k] for k in ["bytes","sha256"]}
labels=("release-source-dependencies","release-stage-recipes","worker-native-authority","source-qualification-phases","native-contract-producer","worker-native-authority-check","source_release_cold_admit-check","cold_report_admit-check","release-stage-recipes-check","source-qualification-phases-check","release-contract-check")
assert len(record["calls"])==11 and tuple(c["label"] for c in record["calls"])==labels
for c in record["calls"]:
    o=c["process_ownership"];cleanup=o["cleanup"]
    assert c["returncode"]==o["returncode"]==o["supervisor_returncode"]==0
    assert o["qualification_seconds"]==(30 if c["label"]=="native-contract-producer" else 120)
    assert o["cleanup_seconds"]==3 and o["timed_out"] is False and o["status"]=="OWNED_PROCESS_COMPLETED"
    assert o["exit_observed_before_deadline"] is True and o["event_overflow"] is False
    assert cleanup["complete"] is True and cleanup["observed_echild"] is True and cleanup["leader_reaped"] is True
    assert cleanup["remaining_direct_children"]==[] and cleanup["errors"]==[] and cleanup["deadline_exceeded"] is False
producer=(root/"ORIGINAL_NORMAL_PREPARER.py").read_bytes()
assert pin(producer)["git_blob"]=="08800aee233cae347831b5ec079745c4f2665634"
result={"schema":"hepta.audit.independent-current1913-normal-wire-review.v1","candidate":"9029e1172bee41697bb856a20b7b763e3b18bd82","status":"STATIC_DATA_REVIEW_PASS","production_before":pin(before),"production_after":pin(after),"tests_before":pin(bt),"tests_after":pin(at),"complete_forward_and_inverse_both_files":True,"changed_production_definitions":changed,"eleven_original_owner_result_budget_cleanup_body_bytes_equal":True,"unchanged_complete_existing_test_methods":len(unchanged),"actual_report":pin(record_raw),"actual_binary_manifest":pin(binary),"actual_json_manifest":pin(manifest),"actual_file_count":len(files),"actual_source_bytes":350589660,"actual_binary_full_reconstructed":True,"all_eleven_original_record_guards_true":True,"eleven_original_labels_in_order":True,"original_normal_writer":pin(producer),"normal_writer_wire_format_read":True,"registry_activation":False,"tests_or_native_executed":False,"prior_observer_failure":"The first reviewer script counted only the first test class (11), asserting the total 27. Both actual top-level test classes are now counted (11+16 before, 11+17 after); source/tests were not changed.","limitation":"Independent static and original-data review only; no full ordinary/supplier qualification is granted."}
Path("/tmp/VPR_NORMAL_MANIFEST_REVIEW.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
print(json.dumps(result,sort_keys=True,indent=2))

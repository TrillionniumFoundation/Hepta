"""Independent original-data reader; no project import or product execution."""
from pathlib import Path
import ast, hashlib, json, stat, time, zipfile
HERE=Path(__file__).resolve().parent
BASE=HERE.parent
SOURCE=BASE/"source"
OUT=BASE/"normal-catalog-and-controls-001"
def pin(b):
    return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),git_blob=hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest())
def doc(p): return json.loads(p.read_bytes())
def fn(raw,name):
    text=raw.decode()
    node=next(n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef) and n.name==name)
    return ast.get_source_segment(text,node)+"\n"
def physical(p):
    s=p.lstat()
    assert stat.S_ISREG(s.st_mode) and s.st_nlink==1
    return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def main():
    start=time.monotonic_ns()
    binding=doc(HERE/"ROOT_INPUTS.json")
    public=doc(HERE/"PUBLIC_ARCHIVE_READBACK.json")
    evidence={r["path"].split("private-header1919-v1/",1)[1]:r for r in binding["evidence_rows"]}
    archive=pin((BASE/"ORIGINALS.zip").read_bytes())
    assert archive["bytes"]==public["bytes"] and archive["git_blob"]==public["git_blob"]==evidence["ORIGINALS.zip"]["sha"]
    manifest=doc(BASE/"ARTIFACT_MANIFEST.json")
    with zipfile.ZipFile(BASE/"ORIGINALS.zip") as z:
        names=[i.filename for i in z.infolist()]
        assert len(names)==len(set(names))==len(manifest)==29 and set(names)==set(manifest) and z.testzip() is None
        originals={n:z.read(n) for n in names}
    for name,raw in originals.items():
        assert raw==(OUT/name).read_bytes() and pin(raw)==manifest[name]
        row=evidence["originals/"+name]
        assert len(raw)==row["size"] and pin(raw)["git_blob"]==row["sha"]
    maps={n:json.loads(originals[n+".json"]) for n in ("BEFORE","AFTER_GENERATE","AFTER_CHECK","AFTER_CONTROLS","FINAL")}
    before,after=maps["BEFORE"],maps["AFTER_GENERATE"]
    assert after==maps["AFTER_CHECK"]==maps["AFTER_CONTROLS"]==maps["FINAL"]
    spec=doc(BASE/"OBSERVATION_INPUTS.json")
    old={r["path"]:r for r in binding["source_rows"]}
    new={r["path"]:r for r in binding["after_rows"]}
    assert set(old)==set(new)==set(before)==set(after)==set(spec["source_pins"]) and len(before)==227
    bodies,changed={},[]
    for name,row in before.items():
        assert row["pin"]==spec["source_pins"][name] and row["pin"]["git_blob"]==old[name]["sha"]
        raw=(SOURCE/name).read_bytes()
        bodies[name]=raw
        assert pin(raw)==after[name]["pin"] and pin(raw)["git_blob"]==new[name]["sha"] and len(raw)==new[name]["size"]
        assert physical(SOURCE/name)==after[name]["physical"]
        if row!=after[name]: changed.append(name)
    assert sorted(changed)==sorted(spec["expected_catalogs"])
    for name in changed:
        assert pin(bodies[name])==spec["expected_catalogs"][name] and bodies[name]==originals["generated/"+name]
    result=json.loads(originals["RESULT.json"])
    assert result["success"] and result["tests"]==11 and result["skips"]==0 and result["native_calls"]==0
    assert not result["whole_cold_qualified"] and not result["installed_fixture"] and not result["normal_11_executed"]
    assert [c["label"] for c in result["calls"]]==["generate","check","controls"]
    owners=[]
    for call,seconds in zip(result["calls"],(120,120,180),strict=True):
        label=call["label"]
        raw=originals[label+"/OWNER.json"]
        request_raw=originals[label+"/OWNER.json.request.json"]
        owner,request=json.loads(raw),json.loads(request_raw)
        assert json.loads(originals[label+"/RESULT.json"])==call
        assert owner["status"]=="OWNED_PROCESS_COMPLETED" and owner["returncode"]==call["owner"]["supervisor_returncode"]==0
        assert not owner["timed_out"] and not owner["historical_descendant_inventory_complete"]
        assert owner["cleanup"]["complete"] and owner["cleanup"]["leader_reaped"] and owner["cleanup"]["observed_echild"]
        assert not owner["cleanup"]["remaining_direct_children"]
        assert owner["request_sha256"]==pin(request_raw)["sha256"] and call["owner"]["receipt_sha256"]==pin(raw)["sha256"]
        assert request["command"]==call["command"] and request["qualification_seconds"]==owner["qualification_seconds"]==seconds
        assert request["cleanup_seconds"]==owner["cleanup_seconds"]==3 and request["env"]=={"PATH":"","LC_ALL":"C"}
        assert owner["implementation_sha256"]==before["tools/hia_selfhost_process_owner.py"]["pin"]["sha256"]
        for stream in ("stdout","stderr"): assert pin(originals[label+"/"+stream+".bin"])==call[stream]
        owners.append(dict(label=label,seconds=seconds,elapsed_ns=call["elapsed_ns"],observed_echild=True))
    stderr=originals["controls/stderr.bin"].decode()
    lines=[s for s in stderr.splitlines() if s.startswith("test_")]
    assert len(lines)==11 and all(s.endswith(" ... ok") for s in lines) and "Ran 11 tests in 5.120s" in stderr and stderr.rstrip().endswith("OK")
    inverse=fn(bodies["tools/hia_private_header_core_pipeline.py"],"compile_current")
    for a,b in reversed(doc(BASE/"COMPILE_EDITS.json")):
        if b:
            assert inverse.count(b)==1
            inverse=inverse.replace(b,a,1)
        else:
            needle="    files, selected = Files(), None\n"
            assert inverse.count(needle)==1
            inverse=inverse.replace(needle,a+needle,1)
    assert inverse==fn(bodies["tools/hia_current_core_pipeline.py"],"compile_current")
    assignments={n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(bodies["tools/hia_private_header_core_pipeline_native_profile.py"]).body if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and n.targets[0].id in {"PREPARE_EDITS","WORKER_EDITS","INPUT_PINS"}}
    for name,(size,sha) in assignments["INPUT_PINS"].items(): assert len(bodies[name])==size and pin(bodies[name])["sha256"]==sha
    for key,old_name,new_name in (("PREPARE_EDITS","tools/hia_current_core_pipeline_native_prepare.py","tools/hia_private_header_core_pipeline_native_prepare.py"),("WORKER_EDITS","tools/generate_hia_current_core_pipeline_worker_sources.py","tools/generate_hia_private_header_core_worker_sources.py")):
        restored=bodies[new_name]
        for a,b,count in reversed(assignments[key]):
            a,b=a.encode(),b.encode()
            assert restored.count(b)==count
            restored=restored.replace(b,a,count)
        assert restored==bodies[old_name]
    host_rows={r["path"]:r for r in binding["base_host_rows"]}
    registration={}
    for name,local in (("MANIFEST.in","BEFORE_MANIFEST.in"),("tools/hia_selfhost_contract.py","BEFORE_hia_selfhost_contract.py")):
        previous=(BASE/local).read_bytes()
        assert pin(previous)["git_blob"]==host_rows[name]["sha"]
        names=sorted(p for p in spec["source"]["paths"] if p not in {"MANIFEST.in","tools/hia_selfhost_contract.py"})
        assert len(names)==14
        if name=="MANIFEST.in":
            expected=previous+b"\n# Explicit private-header 128-function / 1919-source profile.\n"+b"".join(("include "+p+"\n").encode() for p in names)
        else:
            marker=b"SOURCE_FILES = (\n"
            assert previous.count(marker)==1
            insertion=b"".join(("    "+repr(p)+",\n").encode() for p in names)
            expected=previous.replace(marker,marker+insertion,1)
        assert bodies[name]==expected
        registration[name]=dict(old=pin(previous),new=pin(bodies[name]),registration_bytes_added=len(bodies[name])-len(previous),whole_registration_relation=True)
    record=dict(status="ROOT_COMPLETE_SOURCE_DATA_READBACK_PASS",source=binding["source"],generated_source=binding["after"],public_evidence=binding["evidence"],archive=archive,complete_public_archive_body_read=True,original_members=len(originals),expanded_bytes=sum(map(len,originals.values())),source_files=len(bodies),source_bytes=sum(map(len,bodies.values())),physical_maps=len(maps),other_physical_files_unchanged=225,normal_catalog_outputs=sorted(changed),original_owner_observations=owners,test_methods=11,skips=0,whole_compile_current_inverse=True,whole_prepare_worker_inverse=True,host_registration=registration,original_native_calls=0,new_product_executions=0,cold_or_installed_qualification=False,elapsed_ns=time.monotonic_ns()-start)
    (HERE/"ROOT_READBACK.json").write_text(json.dumps(record,indent=2,sort_keys=True)+"\n")
    print(json.dumps(record,sort_keys=True))
if __name__=="__main__": main()

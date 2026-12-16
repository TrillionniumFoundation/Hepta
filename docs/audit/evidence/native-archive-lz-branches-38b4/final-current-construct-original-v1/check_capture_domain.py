"""Derive the original capture domain from pinned predecessor inputs before reading the current result."""
import ast
import hashlib
import io
import json
from pathlib import Path
import sys
import zipfile

ROOT = Path(__file__).resolve().parent
SOURCE = "/home/runner/work/Hepta/Hepta/product"
EVIDENCE = "/home/runner/work/_temp/hia-authority-entry-construct-export-49747913781-1/evidence"
AFTER_PIN = {"bytes":318951,"git_blob":"7d0ffb6df5a441da140e332bc8abda1bfb13133f","sha256":"8d84be0015c9a6883131d75517b4b9a3a3f59ef7b71c7263a6dba90f986b9cd9"}

def pin(raw):
    return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),
        "git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}

def encode(value):
    return (json.dumps(value,sort_keys=True,indent=2)+"\n").encode()

def literals(raw):
    tree=ast.parse(raw)
    result={}
    for node in tree.body:
        if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name):
            try: result[node.targets[0].id]=ast.literal_eval(node.value)
            except (ValueError,TypeError): pass
    return result

if sys.argv[1:] == ["derive"]:
    original=(ROOT/"original-sources/observe_native_construct_export.py").read_bytes()
    assert pin(original)["git_blob"]=="3b47f1d86e4d491bf186dd8686a2ebfe110cc8a2"
    cfg=literals(original)
    with zipfile.ZipFile(ROOT/"original.zip") as z:
        parts=cfg["PUBLIC_INPUTS"]["normal/actions-original.zip"]["parts"]
        pieces=[]
        for i,row in enumerate(parts):
            raw=z.read("inputs/public/normal/actions-original.zip.part"+str(i).zfill(2))
            assert pin(raw)=={k:row[k] for k in ("bytes","sha256","git_blob")}
            pieces.append(raw)
        normal=z.read("inputs/public/normal/actions-original.zip")
        assert b"".join(pieces)==normal
        assert pin(normal)=={k:cfg["PUBLIC_INPUTS"]["normal/actions-original.zip"][k] for k in ("bytes","sha256","git_blob")}
        with zipfile.ZipFile(io.BytesIO(normal)) as nz:
            before_raw=nz.read("preparation/after-source-pins.json")
            seed_raw=nz.read("fresh-preseed/report.json")
            assert len(nz.infolist())==343 and sum(i.file_size for i in nz.infolist())==51550571
        assert pin(before_raw)==AFTER_PIN
        assert pin(seed_raw)==cfg["PRESEED_PIN"]
        assert z.read("inputs/preparation/after-source-pins.json")==before_raw
        assert z.read("inputs/public/preseed-original-report.json")==seed_raw
        prep_sources=json.loads(before_raw)
        seed=json.loads(seed_raw)
        assert len(prep_sources)==1916 and len(seed["sources"])==16 and len(seed["products"])==6
        assert len(seed["initial_roots"])==7
        expected=set(prep_sources)
        expected.update(seed["sources"])
        expected.add("tools/hia_native_cold_preseed.py")
        expected.update(seed["current_root_derivations"]["hia-cold-process-owner"]["authoring_inputs"])
        author=seed["current_root_derivations"]["hia-cold-qualification-driver"]["independent_reference_author"]
        expected.add(str(Path(author["path"]).relative_to(seed["source"])))
        expected.update(cfg["DRIVERS"])
        extra=sorted(expected-set(prep_sources))
        assert len(extra)==7 and len(expected)==1923
        evidence={"build/qualification.json","export/qualification.json"}
        evidence.update("inputs/bootstrap/"+row["name"] for row in cfg["ROOTS"])
        evidence.update("inputs/preparation/"+name for name in ("report.json","source-manifest.json","source-manifest.hiasxm","after-source-pins.json"))
        evidence.update(("inputs/public/normal/actions-original.zip","inputs/public/normal/ARTIFACT_MANIFEST.json",
            "inputs/public/preseed-original-report.json","inputs/preseed-locator/report.json"))
        evidence.update("inputs/public/normal/actions-original.zip.part"+str(i).zfill(2) for i in range(len(parts)))
        evidence.update("inputs/public/products/"+name for name in seed["products"])
        assert len(evidence)==28
        keys=sorted({SOURCE+"/"+name for name in expected}|{EVIDENCE+"/"+name for name in evidence}|{SOURCE.rsplit("/",1)[0]+"/audit/observe_native_construct_export.py"})
        assert len(keys)==1952
        result={"schema":"hepta.audit.independent-construct-capture-domain.v1","status":"DERIVED_BEFORE_CURRENT_RESULT_READ",
            "source_head":cfg["HEAD"],"source_count":1923,"preparation_source_count":1916,
            "extra_source_paths":extra,"evidence_count":28,"audit_count":1,"captured_count":1952,
            "normal_archive":pin(normal),"normal_parts":[pin(x) for x in pieces],
            "after_source_pins":pin(before_raw),"fresh_preseed_report":pin(seed_raw),
            "observer":pin(original),"expected_absolute_paths":keys,"source_paths":sorted(expected),
            "evidence_paths":sorted(evidence),"project_imports":0,"product_executions":0}
        (ROOT/"INDEPENDENT_CAPTURE_DOMAIN.json").open("xb").write(encode(result))
        print(json.dumps({k:v for k,v in result.items() if k not in ("expected_absolute_paths","source_paths","evidence_paths")},sort_keys=True))
elif sys.argv[1:] == ["check"]:
    original=json.loads((ROOT/"readback-v1/members/observation/RESULT.json").read_bytes())
    domain=json.loads((ROOT/"INDEPENDENT_CAPTURE_DOMAIN.json").read_bytes())
    assert original["captured_inputs_before"]==original["captured_inputs_after"]
    assert sorted(original["captured_inputs_before"])==domain["expected_absolute_paths"]
    result={"schema":"hepta.audit.original-construct-capture-domain-check.v1","passed":True,"source_count":1923,
        "evidence_count":28,"audit_count":1,"captured_count":1952,"exact_key_set":True,
        "independent_domain":pin((ROOT/"INDEPENDENT_CAPTURE_DOMAIN.json").read_bytes()),
        "original_result":pin((ROOT/"readback-v1/members/observation/RESULT.json").read_bytes()),
        "project_imports":0,"product_executions":0}
    (ROOT/"CAPTURE_DOMAIN_READBACK.json").open("xb").write(encode(result))
    print(json.dumps(result,sort_keys=True))
else:
    raise SystemExit("use derive, then the retained full reader, then check")

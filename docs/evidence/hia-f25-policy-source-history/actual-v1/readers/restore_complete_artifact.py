"""Data-only reconstruction of all original F25 authoring bytes; never executes an artifact."""
import base64, hashlib, json, stat, zipfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent
ARTIFACT = ROOT / "complete-artifact"
GROUPS = [{"group":0,"bytes":706238,"git_blob":"a85df10f7cfe24331246530a477030c9c5896c81"},{"group":1,"bytes":706258,"git_blob":"4596d6953b2d09d5d50ce9037e27d3ad8ac7fc3d"},{"group":2,"bytes":706283,"git_blob":"b3b72dc630bb1a910cfec0b4d966e6b0c581e707"},{"group":3,"bytes":706283,"git_blob":"7ce1827c3a24a36bf67b864d81e1cdac5e2cae0b"},{"group":4,"bytes":706517,"git_blob":"1b091e3ef0ef516f241ab380796a81496285a5a7"},{"group":5,"bytes":706283,"git_blob":"40ec059e2bd14c4f0f33927269d81ffafabee6ba"},{"group":6,"bytes":706283,"git_blob":"a496b303691d1a47ca5b5fcfb5139ca7a6c9469c"},{"group":7,"bytes":706283,"git_blob":"53f91e318b4a66dc0bd93fe75d0c1971bbbbb09a"},{"group":8,"bytes":706283,"git_blob":"bcd7f659fb5bd043848dcfa252024fc3b12494cf"},{"group":9,"bytes":706283,"git_blob":"4377cf93e0a987dccd079a22269ceb3b68cbd261"},{"group":10,"bytes":706284,"git_blob":None},{"group":11,"bytes":706401,"git_blob":None},{"group":12,"bytes":706288,"git_blob":None},{"group":13,"bytes":706292,"git_blob":None},{"group":14,"bytes":706292,"git_blob":None},{"group":15,"bytes":706637,"git_blob":None},{"group":16,"bytes":194647,"git_blob":None}]
WHOLE_SIZE = 8532235
WHOLE_SHA = "9988af2f8e7f63a670724f2b2bbfe7ae33c4124995c640b904f1764fdafcbcf7"

def pin(raw):
    return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),
            "git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}

def pairs(items):
    result={}
    for k,v in items:
        assert k not in result,k
        result[k]=v
    return result

def parse(raw):
    return json.loads(raw,object_pairs_hook=pairs)

def save(path, raw):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("xb") as stream:stream.write(raw)
    assert path.read_bytes()==raw

def document(path, value):
    raw=(json.dumps(value,indent=2,sort_keys=True)+"\n").encode()
    save(path,raw)
    return pin(raw)

def main():
    archive_bytes=bytearray()
    reads=[]
    errors=[]
    carrier_pins=[]
    info=None
    for spec in GROUPS:
        stored=(ARTIFACT/"carriers"/("%03d.json"%spec["group"])).read_bytes()
        assert len(stored)==spec["bytes"]+1 and stored.endswith(b"\n"),spec
        raw=stored[:-1]
        p=pin(raw)
        if spec["git_blob"] is not None:assert p["git_blob"]==spec["git_blob"]
        carrier=parse(raw)
        assert carrier["group"]==spec["group"]
        current_info=parse(carrier["whole_file_info_raw"])
        if info is None:info=current_info
        assert current_info==info
        carrier_pins.append({"path":"carriers/%03d.json"%spec["group"],**p})
        for item in carrier["responses"]:
            record_raw=item["raw_response"].encode()
            record=parse(record_raw)
            request=item["request"]
            sequence=len(reads)
            assert item["sequence"]==sequence
            assert request=={"host":"rog","path":info["path"],"expected_version":info["version"],"offset":len(archive_bytes),"limit":65536}
            body=base64.b64decode(record["data_base64"],validate=True)
            assert record["path"]==info["path"] and record["version"]==info["version"]
            assert record["offset"]==len(archive_bytes)
            assert record["next_offset"]==len(archive_bytes)+len(body)
            assert record["size"]==WHOLE_SIZE and len(body)==min(65536,WHOLE_SIZE-len(archive_bytes))
            assert hashlib.sha256(body).hexdigest()==record["chunk_sha256"]
            assert record["eof"]==(record["next_offset"]==WHOLE_SIZE)
            archive_bytes.extend(body)
            save(ARTIFACT/"raw-chunks"/("%04d.json"%sequence),record_raw)
            for ordinal,prior in enumerate(item["prior_attempt_raw"],1):
                previous=prior.encode()
                assert "failed with 255" in prior and "Connection closed" in prior
                save(ARTIFACT/"raw-chunks"/("%04d-error-%d.txt"%(sequence,ordinal)),previous)
                errors.append({"sequence":sequence,"ordinal":ordinal,**pin(previous),"same_version_readonly_retry":True})
            reads.append({"sequence":sequence,"request":request,"response":pin(record_raw),
                          "chunk":{"bytes":len(body),"sha256":record["chunk_sha256"]},
                          "original_error_count":len(item["prior_attempt_raw"])})
    assert len(reads)==131 and len(archive_bytes)==info["size"]==WHOLE_SIZE
    assert pin(archive_bytes)["sha256"]==info["sha256"]==WHOLE_SHA
    assert pin(archive_bytes)["git_blob"]=="de4cf9509350f9a619eb01a4f1f6ebf4e1f00ff8"
    archive_path=ARTIFACT/"complete-evidence.zip"
    save(archive_path,archive_bytes)
    members=[]
    with zipfile.ZipFile(archive_path) as archive:
        names=archive.namelist()
        assert len(names)==len(set(names))==289
        for item in archive.infolist():
            path=PurePosixPath(item.filename)
            assert not path.is_absolute() and ".." not in path.parts and not item.is_dir()
            assert not stat.S_ISLNK(item.external_attr>>16)
            raw=archive.read(item)
            save(ARTIFACT/"files"/item.filename,raw)
            members.append({"path":item.filename,"crc32":item.CRC,"mode":(item.external_attr>>16)&0o7777,**pin(raw)})
    assert sum(x["bytes"] for x in members)==47775742
    index_raw=(ARTIFACT/"files/evidence-index.json").read_bytes()
    assert pin(index_raw)=={"bytes":77726,"sha256":"f4c795f7784dc42c9fc099560a738f56b499922018f8cfac67fde5c99e7dfd5c","git_blob":"7579ba801afe042e23194d4c2d192a9ee9608521"}
    index=parse(index_raw);actual={r["path"]:r for r in members}
    assert index["index_excludes_only_itself"] and index["file_count"]==288 and index["bytes"]==47698016
    assert len(index["files"])==len({r["path"] for r in index["files"]})==288
    assert set(actual)=={r["path"] for r in index["files"]}|{"evidence-index.json"}
    for row in index["files"]:
        assert {k:actual[row["path"]][k] for k in ("bytes","sha256","git_blob","mode")}=={k:row[k] for k in ("bytes","sha256","git_blob","mode")}
    member_pin=document(ARTIFACT/"all-members.json",{"passed":True,"count":289,"bytes":47775742,"whole_zip_independently_hashed":True,"all_member_crc_sha_git_checked":True,"members":members})
    transport_pin=document(ARTIFACT/"transport-complete.json",{"schema":"hepta.f25-complete-original-binary-read.v1","whole_zip":pin(archive_bytes),"read_count":len(reads),"responses":reads,"errors":errors,"carriers":carrier_pins,"all_original_read_bytes_preserved":True})
    result={"passed":True,"schema":"hepta.f25-complete-original-artifact-transport.v1","whole_zip":pin(archive_bytes),"member_count":289,"decoded_bytes":47775742,"members":member_pin,"transport":transport_pin,"errors":errors,"artifact_executed":False,"native_repeated":False}
    result_pin=document(ARTIFACT/"transport-result.json",result)
    print(json.dumps({"passed":True,"result":result_pin,"whole_zip":pin(archive_bytes),"members":289,"decoded_bytes":47775742,"native_repeated":False},sort_keys=True))
if __name__=="__main__":main()


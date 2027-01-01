"""Transport bounded pieces of an already successful immutable reader; no project imports."""
import base64,hashlib,io,json,os,pathlib,subprocess,sys,time,zipfile
START=time.monotonic()
HERE=pathlib.Path(__file__).resolve().parent
B=json.loads((HERE/"BINDING.json").read_bytes())
PART=int(sys.argv[1])
assert B["ready"] is True and B["parts"]==10 and 0<=PART<B["parts"]
assert B["raw_bytes_per_log"]==512000 and B["transport_seconds"]==120 and B["whole_seconds"]==240
OUT=pathlib.Path(os.environ["RUNNER_TEMP"])/("r7-publication-transport-"+str(PART))
OUT.mkdir(mode=0o700)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def blob(raw):return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
def pin(raw):return {"bytes":len(raw),"sha256":sha(raw)}
def match(raw,spec):assert pin(raw)=={key:spec[key] for key in ("bytes","sha256")}
def name(value):
    assert type(value) is str and value and not value.startswith("/") and "\\" not in value
    assert all(part not in ("",".","..") for part in value.split("/"))
    return value
def unpack(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        infos=z.infolist()
        assert 0<len(infos)<=8192 and len({x.filename for x in infos})==len(infos)
        assert sum(x.file_size for x in infos)<=512<<20 and z.testzip() is None
        result={}
        for entry in infos:
            name(entry.filename.rstrip("/"))
            if entry.is_dir():continue
            assert entry.file_size<=64<<20
            result[entry.filename]=z.read(entry)
    return result
with (OUT/"ARCHIVE.zip").open("xb") as stream:
    result=subprocess.run(["gh","api",f"/repos/TrillionniumFoundation/Hepta/actions/artifacts/{B['artifact']}/zip"],
        stdin=subprocess.DEVNULL,stdout=stream,stderr=subprocess.PIPE,timeout=120)
os.environ.pop("GH_TOKEN",None)
(OUT/"DOWNLOAD.stderr").write_bytes(result.stderr)
assert result.returncode==0,repr(result.stderr)
raw=(OUT/"ARCHIVE.zip").read_bytes()
assert len(raw)==B["artifact_bytes"] and sha(raw)==B["artifact_sha256"]
reader=unpack(raw)
assert set(reader)=={"ORIGINAL_ARTIFACT.zip","UNIFIED_SOURCE_OBSERVATION_READBACK.zip","READBACK.json"}
rbraw=reader["READBACK.json"];rb=json.loads(rbraw)
assert rb["schema"]=="hepta.audit.unified110-complete-original-readback.v2"
assert rb["binding"]==B["original_reader_binding"]
assert rb["original_project_pass"] is True and rb["all_original_members_read_and_hashed"] is True
assert rb["project_executions"]==rb["source_generation_executions"]==rb["native_executions"]==0
assert rb["metadata_scope"]=={"transport_seconds":120,"whole_seconds":240} and rb["elapsed_seconds"]<=240
match(reader["ORIGINAL_ARTIFACT.zip"],rb["archive"])
match(reader["UNIFIED_SOURCE_OBSERVATION_READBACK.zip"],rb["compact_archive"])
original=unpack(reader["UNIFIED_SOURCE_OBSERVATION_READBACK.zip"])
assert set(original)=={row["path"] for row in rb["original_members"]}
for row in rb["original_members"]:match(original[row["path"]],row)
cfg=json.loads(original["INPUT.json"])
match(original["PUBLICATION_FILES.json"],B["publication"])
match(original["FINAL_SOURCE_ROWS.json"],B["rows"])
publication=json.loads(original["PUBLICATION_FILES.json"])
payload=unpack(original["PUBLICATION_PAYLOAD.zip"])
assert set(payload)=={row["path"] for row in rb["publication_members"]}
for row in rb["publication_members"]:match(payload[row["path"]],row)
assert payload["PUBLICATION_FILES.json"]==original["PUBLICATION_FILES.json"]
assert payload["FINAL_SOURCE_ROWS.json"]==original["FINAL_SOURCE_ROWS.json"]
for path,row in publication.items():
    for side,prefix in (("after","payload/"),("before","before/")):
        spec=row[side]
        if spec is None:assert prefix+path not in payload;continue
        data=payload[prefix+path]
        match(data,spec);assert blob(data)==spec["git_blob"]
assert len(publication)==41
derived=sorted(set(publication)-{row["path"] for row in cfg["patches"]})
assert derived==sorted(B["derived_paths"]) and len(derived)==7
pc=rb["actual_checks"]["publication"]
assert pc["complete"] is True and pc["complete_before_after_equal"] is True
assert pc["full_final_tree"]==B["final_tree"] and pc["source_files"]==B["final_files"] and pc["source_bytes"]==B["final_bytes"]
selected=[("publication/payload/"+path,payload["payload/"+path]) for path in derived]
selected += [("original/FINAL_SOURCE_ROWS.json",original["FINAL_SOURCE_ROWS.json"]),("reader/READBACK.json",rbraw)]
assert len(rbraw)<=1<<20
assert sum(len(data) for _,data in selected)<=B["parts"]*B["raw_bytes_per_log"]
shards=[[]];used=0
for path,data in selected:
    offset=0
    while offset<len(data):
        if used==B["raw_bytes_per_log"]:shards.append([]);used=0
        end=min(len(data),offset+B["raw_bytes_per_log"]-used)
        shards[-1].append({"path":path,"offset":offset,"data":data[offset:end],"file":pin(data)})
        used+=end-offset;offset=end
assert len(shards)<=B["parts"]
all_segments=[segment for shard in shards for segment in shard]
for path,_ in selected:
    segments=[x for x in all_segments if x["path"]==path]
    for index,segment in enumerate(segments):
        segment["part_index"]=index;segment["part_count"]=len(segments)
current=shards[PART] if PART<len(shards) else []
emitted=[]
for segment in current:
    data=segment["data"]
    meta={key:segment[key] for key in ("path","offset","part_index","part_count")}
    meta.update(file_bytes=segment["file"]["bytes"],file_sha256=segment["file"]["sha256"],
        part_bytes=len(data),part_sha256=sha(data),shard=PART)
    print("HIA_R7_FILE_PART "+json.dumps(meta,sort_keys=True),flush=True)
    encoded=base64.b64encode(data).decode()
    for offset in range(0,len(encoded),4096):
        print("HIA_R7_PART_DATA "+str(offset)+" "+encoded[offset:offset+4096],flush=True)
    print("HIA_R7_PART_END",flush=True);emitted.append(meta)
report={"schema":"hepta.audit.r7-bounded-publication-transport.v1","status":"PASS",
    "artifact":{"id":B["artifact"],**pin(raw)},"reader_readback":pin(rbraw),
    "shard":PART,"declared_shards":B["parts"],"used_shards":len(shards),
    "emitted":emitted,"emitted_raw_bytes":sum(x["part_bytes"] for x in emitted),
    "full_files":[{"path":path,**pin(data)} for path,data in selected],
    "all_original_member_hashes_equal":True,"all41_before_after_sha_and_git_blobs_equal":True,
    "publication_files":41,"derived_after_files":7,"frozen34_not_reemitted":True,
    "final_tree":B["final_tree"],"final_source_files":B["final_files"],"final_source_bytes":B["final_bytes"],
    "generation_executions":0,"project_executions":0,"qualification_executions":0,
    "transport_seconds":120,"whole_seconds":240,"elapsed_seconds":time.monotonic()-START}
assert report["elapsed_seconds"]<=240 and report["emitted_raw_bytes"]<=512000
(OUT/"TRANSPORT_REPORT.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
print("HIA_R7_TRANSPORT_REPORT "+json.dumps(report,sort_keys=True),flush=True)
assert time.monotonic()-START<=240

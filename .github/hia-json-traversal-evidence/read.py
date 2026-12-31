"""Read one completed component artifact; never import or execute project code."""
import base64,hashlib,io,json,os,pathlib,re,subprocess,time,zipfile
BEGAN=time.monotonic()
HERE=pathlib.Path(__file__).resolve().parent
binding=json.loads((HERE/"BINDING.json").read_bytes())
expected_products=json.loads((HERE/"EXPECTED_PRODUCTS.json").read_bytes())
assert binding["ready"] is True and type(binding["artifact"]) is int
assert type(binding["archive_bytes"]) is int and 0<binding["archive_bytes"]<=256<<20
assert type(binding["archive_sha256"]) is str and len(binding["archive_sha256"])==64
ROOT=pathlib.Path(os.environ["RUNNER_TEMP"])/"json-traversal-component-evidence-r1"
ROOT.mkdir(mode=0o700)
target=ROOT/"ORIGINAL_ARTIFACT.zip"
with target.open("xb") as output:
    transport=subprocess.run(["gh","api",f"/repos/TrillionniumFoundation/Hepta/actions/artifacts/{binding['artifact']}/zip"],
        stdin=subprocess.DEVNULL,stdout=output,stderr=subprocess.PIPE,timeout=120)
os.environ.pop("GH_TOKEN",None)
if transport.returncode:
    raise RuntimeError("artifact transport failed: "+str(transport.returncode))
raw=target.read_bytes()
assert len(raw)==binding["archive_bytes"] and hashlib.sha256(raw).hexdigest()==binding["archive_sha256"]
BASE="fixed57-json-traversal-component/"
OBS=BASE+"observation/"
STAGES=("boundaries-and-abba","authors-and-shapes")
selected_suffixes={"INPUT.json","HOST_STDOUT.bin","HOST_STDERR.bin",
    "preparation/REPORT.json","preparation/CANDIDATE_RELATION.json",
    "observation/REPORT.json","observation/EXIT.json"}
for stage in STAGES:
    selected_suffixes.update("observation/"+stage+"/"+name for name in (
        "ATTEMPT.json","STAGE_COMPLETE.json","RETURNED.json","owner.json","owner.json.request.json",
        "owner.json.stdout.log","owner.json.stderr.log","stdout.bin","stderr.bin","commands/RESULT.json"))
selected_suffixes.update("observation/boundaries-and-abba/commands/"+name for name in (
    "DISCOVERY.json","TESTS.json","NATURAL_DOCUMENT_DOMAIN.json","DOCUMENTS.json","DIRECT_CALLS.json"))
selected_suffixes.update("observation/authors-and-shapes/commands/"+name for name in (
    "MCP_SHAPES.json","COMPACTION_CALLS.json"))
for label in ("core-lowering","agent-schema","machine-object","mcp64-and-http"):
    selected_suffixes.update("observation/authors-and-shapes/commands/authors/"+label+"."+ending+".json"
                             for ending in ("START","COMPLETE"))
records=[];selected=[];products=[];checks={};members={}
def sha(data):return hashlib.sha256(data).hexdigest()
with zipfile.ZipFile(io.BytesIO(raw)) as archive:
    infos=archive.infolist()
    names={item.filename for item in infos}
    assert 1<=len(infos)<=8192 and len({item.filename for item in infos})==len(infos)
    assert sum(item.file_size for item in infos)<=512<<20 and archive.testzip() is None
    for item in infos:
        name=item.filename
        assert not name.startswith("/") and all(x not in ("",".","..") for x in name.rstrip("/").split("/"))
        if item.is_dir():continue
        assert item.file_size<=64<<20
        data=archive.read(item)
        record={"path":name,"bytes":len(data),"sha256":sha(data),"crc32":item.CRC}
        records.append(record)
        choose=(name.startswith(BASE) and name[len(BASE):] in selected_suffixes)
        choose=choose or name=="fixed57-json-traversal-component-tools/python-transport/REPORT.json"
        choose=choose or (OBS+"boundaries-and-abba/commands/DOCUMENTS.json" not in names and bool(re.fullmatch(re.escape(OBS)+r"boundaries-and-abba/commands/documents/[0-9]{4}/(?:START|COMPLETE)\.json",name)))
        choose=choose or (OBS+"authors-and-shapes/commands/MCP_SHAPES.json" not in names and bool(re.fullmatch(re.escape(OBS)+r"authors-and-shapes/commands/mcp-shapes/[0-9]{4}/(?:START|COMPLETE)\.json",name)))
        choose=choose or (OBS+"boundaries-and-abba/commands/TESTS.json" not in names and bool(re.fullmatch(re.escape(OBS)+r"boundaries-and-abba/commands/tests/[0-9]{4}\.COMPLETE\.json",name)))
        if choose:
            assert len(data)<=8<<20
            selected.append(record)
            print("HIA_ORIGINAL_MEMBER_BEGIN "+json.dumps(record,sort_keys=True))
            encoded=base64.b64encode(data).decode("ascii")
            for offset in range(0,len(encoded),4096):
                print("HIA_ORIGINAL_MEMBER_CHUNK "+str(offset)+" "+encoded[offset:offset+4096])
            print("HIA_ORIGINAL_MEMBER_END")
        members[name]=data
        if name in expected_products:
            expected=expected_products[name]
            actual_blob=hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()
            products.append({"member":name,"logical":expected["logical"],"group":expected["group"],
               "actual":record|{"git_blob":actual_blob},"expected":expected,
               "complete_bytes_equal":len(data)==expected["bytes"] and actual_blob==expected["git_blob"]})
    product_prefix=OBS+"authors-and-shapes/commands/authors/"
    actual_product_names={name for name in members if any(name.startswith(product_prefix+group+"/") for group in (
        "core-lowering","agent-schema","machine-object","mcp64-and-http"))}
    actual_product_names.discard(product_prefix+"mcp64-and-http/ROLES.json")
    checks["product_domain"]={"missing":sorted(set(expected_products)-actual_product_names),
                             "extra":sorted(actual_product_names-set(expected_products))}
    def read_json(name):
        return json.loads(members[name])
    def bind_ref(ref):
        marker="/fixed57-json-traversal-component/"
        assert ref["path"].count(marker)==1
        name=BASE+ref["path"].split(marker,1)[1]
        data=members[name]
        assert len(data)==ref["bytes"] and sha(data)==ref["sha256"]
        return data
    if OBS+"REPORT.json" in members:
        report_raw=members[OBS+"REPORT.json"]
        assert len(report_raw)==binding["original_report"]["bytes"] and sha(report_raw)==binding["original_report"]["sha256"]
        report=read_json(OBS+"REPORT.json")
        checks["original_status"]=report["status"]
        checks["original_closure"]=report["closure"]
        checks["whole_elapsed_seconds"]=report["elapsed_seconds"]
        if BASE+"INPUT.json" in members:
            cfg=read_json(BASE+"INPUT.json")
            pairs=[("source",cfg["source"],report.get("source_after")),
                   ("git",cfg["git"],report.get("git_after")),
                   ("tools",cfg["tools"],report.get("tools_after")),
                   ("python_prefix",cfg["prefix_files"],report.get("python_prefix_after")),
                   ("dependency_site",cfg["site_files"],report.get("dependency_site_after"))]
            checks["complete_domain_pairs"]={}
            for label,before,after in pairs:
                if after is None:
                    checks["complete_domain_pairs"][label]={"complete":False}
                    continue
                left,right=bind_ref(before),bind_ref(after)
                checks["complete_domain_pairs"][label]={"complete":True,"full_bytes_equal":left==right,
                     "before_sha256":sha(left),"after_sha256":sha(right),"before_bytes":len(left),"after_bytes":len(right)}
        owners=[]
        for stage in STAGES:
            folder=OBS+stage+"/"
            required=[folder+name for name in ("owner.json","owner.json.request.json","RETURNED.json")]
            if not all(name in members for name in required):
                owners.append({"stage":stage,"present":False});continue
            receipt_raw,request_raw,returned_raw=[members[name] for name in required]
            receipt,request,returned=map(json.loads,(receipt_raw,request_raw,returned_raw))
            relation=(set(returned)==set(receipt)|{"supervisor_returncode","receipt_sha256"}
                      and all(returned[key]==value for key,value in receipt.items()))
            owners.append({"stage":stage,"present":True,"returned_relation_equal":relation,
                 "receipt_sha256_equal":returned.get("receipt_sha256")==sha(receipt_raw),
                 "request_sha256_equal":returned.get("request_sha256")==sha(request_raw),
                 "deadline_equal":request["deadline_ns"]==request["started_ns"]+180_000_000_000,
                 "qualification_seconds":request["qualification_seconds"],"cleanup_seconds":request["cleanup_seconds"],
                 "status":returned["status"],"returncode":returned["returncode"],
                 "supervisor_returncode":returned["supervisor_returncode"],"timed_out":returned["timed_out"],
                 "cleanup":returned["cleanup"]})
        checks["owners"]=owners
        checks["stage_results"]={stage:read_json(OBS+stage+"/commands/RESULT.json")
                                  for stage in STAGES if OBS+stage+"/commands/RESULT.json" in members}
    if OBS+"EXIT.json" in members:checks["original_exit"]=read_json(OBS+"EXIT.json")
    controls=OBS+"boundaries-and-abba/commands/"
    if controls+"DOCUMENTS.json" in members and controls+"DIRECT_CALLS.json" in members:
        documents=read_json(controls+"DOCUMENTS.json");calls=read_json(controls+"DIRECT_CALLS.json")
        complete=[row for row in documents if row["state"]=="COMPLETE"]
        for row in complete:
            frozen=bind_ref(row["canonical"])
            assert len(row["calls"])==8 and row["input_unchanged"] and row["complete_results_equal"]
            for function in ("_structure","_bounded_detached_snapshot"):
                chosen=[call for call in row["calls"] if call["function"]==function]
                assert [call["variant"] for call in chosen]==["A","B","B","A"]
                assert [call["abba_index"] for call in chosen]==[0,1,2,3]
                assert all(call["input_sha256"]==sha(frozen) and call["result"]==chosen[0]["result"] for call in chosen)
        assert calls==[{"document":row["ordinal"],**call} for row in documents for call in row["calls"]]
        checks["abba"]={"documents_started":len(documents),"documents_completed":len(complete),
                       "direct_calls_completed":len(calls),"complete_sequences_and_bytes_checked":True,
                       "performance_threshold":None,
                       "timing_totals_ns":{function:{variant:sum(call["elapsed_ns"] for call in calls
                            if call["function"]==function and call["variant"]==variant)
                            for variant in ("A","B")} for function in ("_structure","_bounded_detached_snapshot")}}
    shapes=OBS+"authors-and-shapes/commands/MCP_SHAPES.json"
    if shapes in members:
        rows=read_json(shapes)
        checks["shapes"]={"completed":len(rows),"verify_calls":sum(row["verifier_calls"] for row in rows),
             "all_complete":all(row["state"]=="COMPLETE" and row["full_roundtrip_equal"] for row in rows),
             "full_mcp_stage_qualification":False}
result={"schema":"hepta.json-traversal-component-original-readback.v1","binding":binding,
 "archive_bytes":len(raw),"archive_sha256":sha(raw),"files":records,"selected":selected,
 "complete_output_comparisons":products,"expected_outputs":116,
 "all116_complete_outputs_equal":len(products)==116 and all(row["complete_bytes_equal"] for row in products)
      and checks["product_domain"]=={"missing":[],"extra":[]},
 "actual_checks":checks,"project_executions":0,"generator_executions":0,"native_executions":0,
 "whole_seconds":240,"elapsed_seconds":time.monotonic()-BEGAN}
assert result["elapsed_seconds"]<=240
(ROOT/"READBACK.json").write_bytes((json.dumps(result,sort_keys=True,indent=2)+"\n").encode())
print("HIA_ORIGINAL_READBACK "+json.dumps(result,sort_keys=True))
assert time.monotonic()-BEGAN<=240

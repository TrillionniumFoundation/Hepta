"""Read the fixed original bootstrap-source candidate outcomes without rerunning a gate."""
import base64,hashlib,io,json,os,pathlib,signal,time,urllib.error,urllib.parse,urllib.request,zipfile
REPO="TrillionniumFoundation/Hepta";HEAD="7fc97696cbae7a042e8d8f26ea208fc2eeed5880";RUN=47095203252
ARTIFACTS=[{"id":15713113141,"name":"bootstrap-proof-source-original-gates","bytes":8195459,"sha256":"115bbd7c8166edfec60c8ac7e919262df1bb5e6675ddb5a5782244c20b5eebdb"}]
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,request,fp,code,message,headers,new_url):return None
def api(path,redirect=False):
    token=os.environ["GITHUB_TOKEN"]
    if not token or "\r" in token or "\n" in token:raise ValueError("invalid credential")
    request=urllib.request.Request("https://api.github.com/repos/"+REPO+"/"+path,headers={"Authorization":"Bearer "+token,"Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28","User-Agent":"hepta-fixed-source-failure-readback"})
    try:
        with urllib.request.build_opener(NoRedirect).open(request,timeout=20) as response:
            if redirect or response.status!=200:raise ValueError("unexpected API response")
            raw=response.read(1048577)
            if len(raw)>1048576:raise ValueError("metadata cap exceeded")
            return json.loads(raw)
    except urllib.error.HTTPError as error:
        if redirect and error.code in (301,302,303,307,308):
            url=error.headers["Location"];p=urllib.parse.urlsplit(url);host=p.hostname or ""
            if not(p.scheme=="https" and p.username is None and p.password is None and p.port in (None,443) and not p.fragment):raise ValueError("invalid signed URL")
            if not(host.endswith((".blob.core.windows.net",".githubusercontent.com",".s3.amazonaws.com")) or host=="objects.githubusercontent.com"):raise ValueError("unexpected official storage")
            return url
        raise RuntimeError("GitHub API status "+str(error.code)) from None
started=time.monotonic();signal.alarm(300);out=pathlib.Path(os.environ["RUNNER_TEMP"])/"bootstrap-proof-original-outcomes-readback";out.mkdir(mode=0o700)
report={"schema":"hepta.original-source-failure-artifact-readback.v1","head":HEAD,"run":RUN,"status":"HOLD","packets":[],"product_execution":False,"original_failures_reclassified":False,"diagnostic_budget_seconds":300}
try:
    for expected in ARTIFACTS:
        meta=api("actions/artifacts/"+str(expected["id"]))
        if (meta["id"],meta["name"],meta["size_in_bytes"],meta["digest"],meta["expired"])!=(expected["id"],expected["name"],expected["bytes"],"sha256:"+expected["sha256"],False):raise ValueError("immutable original artifact metadata differs")
        if (meta["workflow_run"]["id"],meta["workflow_run"]["head_sha"])!=(RUN,HEAD):raise ValueError("original source/run differs")
        url=api("actions/artifacts/"+str(expected["id"])+"/zip",True)
        with urllib.request.urlopen(url,timeout=20) as response:raw=response.read(expected["bytes"]+1)
        if (len(raw),hashlib.sha256(raw).hexdigest())!=(expected["bytes"],expected["sha256"]):raise ValueError("complete original ZIP differs")
        packet={"official":meta,"complete_zip_bytes":len(raw),"complete_zip_sha256":expected["sha256"],"members":[]}
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            names=set()
            for item in archive.infolist():
                if item.filename in names:raise ValueError("duplicate member")
                names.add(item.filename)
                content=archive.read(item)
                if len(content)!=item.file_size:raise ValueError("original member size differs")
                row={"path":item.filename,"bytes":len(content),"sha256":hashlib.sha256(content).hexdigest(),"crc32":f"{item.CRC:08x}"}
                wanted = ((item.filename.count("/")==1 and item.filename.endswith(("/tests.stderr", "/tests.stdout", "/consumption.json")))
                          or item.filename.endswith("-source-controls.log"))
                top_result = item.filename.endswith("/result.json") and item.filename.count("/")==1
                if wanted:
                    row["text"]=content.decode("utf-8",errors="strict")
                if top_result:
                    value=json.loads(content)
                    omitted={"source_preparation","original_test_modules","physical_test_modules",
                             "original_selectors","consumption"}
                    row["complete_gate_summary"]={k:v for k,v in value.items() if k not in omitted}
                    row["full_report_json_keys"]=sorted(value)
                    row["full_report_read_and_hash_verified"]=True
                if item.filename.startswith("bootstrap-proof-source-custody/"):
                    value=json.loads(content)
                    row["source_inventory_summary"]={k:value[k] for k in
                        ("schema","base","file_count","total_bytes","candidate_overrides","original_product_qualified")}
                    if value["file_count"]!=8592 or value["total_bytes"]!=562994205:
                        raise ValueError("complete source inventory domain differs")
                packet["members"].append(row)
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            before=archive.read("bootstrap-proof-source-custody/source-before.json")
            after=archive.read("bootstrap-proof-source-custody/source-after.json")
            if before!=after:raise ValueError("complete source before/after inventories differ")
            packet["complete_source_before_after_identical"]=True
            packet["complete_source_inventory_bytes"]=len(before)
            packet["complete_source_inventory_sha256"]=hashlib.sha256(before).hexdigest()
        report["packets"].append(packet)
        print("ORIGINAL_SOURCE_EVIDENCE_PACKET "+json.dumps(packet,sort_keys=True),flush=True)
    report["status"]="ALL_FIXED_ORIGINAL_ARTIFACTS_FULLY_READ"
finally:
    signal.alarm(0);report["elapsed_seconds"]=time.monotonic()-started
    raw=(json.dumps(report,sort_keys=True)+"\n").encode()
    (out/"report.json").write_bytes(raw)
    print("ORIGINAL_SOURCE_EVIDENCE_FINAL "+json.dumps({"status":report["status"],"packets":len(report["packets"]),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"elapsed_seconds":report["elapsed_seconds"]}),flush=True)

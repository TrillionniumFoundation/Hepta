"""Read fixed original D93 failed source artifacts without rerunning any product gate."""
import base64,hashlib,io,json,os,pathlib,signal,time,urllib.error,urllib.parse,urllib.request,zipfile
REPO="TrillionniumFoundation/Hepta";HEAD="93dc38752bc4300664d57aee58086a7c6d92fda8";RUN=47078689422
ARTIFACTS=[{"id":15709345452,"name":"hia-slot-definition-source-93dc38752bc4300664d57aee58086a7c6d92fda8-1","bytes":350,"sha256":"6b9cade83c12d491927d417ec49d82fb7ff17fdf1a25a67a826324b3e61de15a"},{"id":15708875924,"name":"hia-core-prepared-vm-source-93dc38752bc4300664d57aee58086a7c6d92fda8-1","bytes":380,"sha256":"b7092663aa5b907554f5057aae7d9fd17697e818779bd140b30f3266a70298b8"},{"id":15708850942,"name":"hia-core-arithmetic-source-93dc38752bc4300664d57aee58086a7c6d92fda8-1","bytes":1524,"sha256":"94ba70071bac12c334ddc54d60854912972ade81f590399169ecd4788292fb66"},{"id":15708850930,"name":"hia-evaluation-worker-source-93dc38752bc4300664d57aee58086a7c6d92fda8-1","bytes":1270,"sha256":"cf9c314b26a03f2871553c438221d5362f8f4faf7aff00481416d5556c580b48"},{"id":15708221874,"name":"hia-slot-mechanical-routes-source-93dc38752bc4300664d57aee58086a7c6d92fda8-1","bytes":440,"sha256":"097d41a0f724c06a208e5e1cca7fc4b1b1199fa01e40cb661d18b69554b52092"},{"id":15706830001,"name":"hia-caller-terminal-readback-source-93dc38752bc4300664d57aee58086a7c6d92fda8-1","bytes":1009,"sha256":"6ebb1aaa29541b40e11d690d793642489996542be4ef6b9f560c33f2054aa807"},{"id":15706605766,"name":"hia-vm-integer-scalar-source-93dc38752bc4300664d57aee58086a7c6d92fda8-1","bytes":395,"sha256":"09c926326614cf401f5930c867c9bf8e14ac9ad55c2f1d51078e6855e959dfbf"},{"id":15706131377,"name":"hia-vm-integer-divrem-source-93dc38752bc4300664d57aee58086a7c6d92fda8-1","bytes":393,"sha256":"cc5aaf402ece2b0e7fd701290576343a484c981b177fcb0c9e7ab8ea2864f0e3"},{"id":15705916578,"name":"hia-caller-qualifier-source-93dc38752bc4300664d57aee58086a7c6d92fda8-1","bytes":1886,"sha256":"63c2459e6e8b5554d9f0689ecb3d516714202a6451bc94b7d3b9e9c04acd7bf6"},{"id":15705771950,"name":"hia-vm-integer-arithmetic-source-93dc38752bc4300664d57aee58086a7c6d92fda8-1","bytes":405,"sha256":"f9f67028fd90cc9f9bc476582bc589ca63f13f35205337ecd6f5a97cf347cbf2"},{"id":15705673537,"name":"hia-caller-terminal-source-93dc38752bc4300664d57aee58086a7c6d92fda8-1","bytes":1668,"sha256":"28e58f00b55ef2690d78d7b00f4e86b6505e3ad4f0ffd5f3cbb5f766d5ab7bc6"}]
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
started=time.monotonic();signal.alarm(300);out=pathlib.Path(os.environ["RUNNER_TEMP"])/"d93-original-source-failure-readback";out.mkdir(mode=0o700)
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
                try:row["text"]=content.decode("utf8")
                except UnicodeError:row["data_base64"]=base64.b64encode(content).decode()
                packet["members"].append(row)
        report["packets"].append(packet)
        print("ORIGINAL_SOURCE_EVIDENCE_PACKET "+json.dumps(packet,sort_keys=True),flush=True)
    report["status"]="ALL_FIXED_ORIGINAL_ARTIFACTS_FULLY_READ"
finally:
    signal.alarm(0);report["elapsed_seconds"]=time.monotonic()-started
    raw=(json.dumps(report,sort_keys=True)+"\n").encode()
    (out/"report.json").write_bytes(raw)
    print("ORIGINAL_SOURCE_EVIDENCE_FINAL "+json.dumps({"status":report["status"],"packets":len(report["packets"]),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"elapsed_seconds":report["elapsed_seconds"]}),flush=True)

"""Read the two original Core reference artifacts without replaying any test."""
import argparse, base64, hashlib, io, json, os, pathlib, signal, stat, sys, time
import urllib.request, urllib.error, urllib.parse, zipfile, zlib

START = time.monotonic()
DEADLINE = START + 300
REPO = "TrillionniumFoundation/Hepta"
REPO_ID = 1432132756
PLAN_PIN = {"bytes":221038,"sha256":"f9346eff3f1e1f2f59035ec857c6a498bd6d7e11f02bb0ed0350754182056524"}

def need(value, message):
    if not value:
        raise ValueError(message)

def remaining():
    value = DEADLINE - time.monotonic()
    if value <= 0:
        raise TimeoutError("shared 300-second original artifact readback")
    return value

def alarm(signum, frame):
    raise TimeoutError("original artifact observer timeout/interruption")

def pin(raw):
    return {"bytes":len(raw), "sha256":hashlib.sha256(raw).hexdigest()}

def parse(raw):
    def pairs(rows):
        out = {}
        for key, value in rows:
            need(key not in out, "duplicate JSON field")
            out[key] = value
        return out
    def bad(value):
        raise ValueError("nonfinite JSON number")
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=bad)

def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()

def stamp(info):
    return (info.st_dev,info.st_ino,info.st_mode,info.st_uid,info.st_nlink,
            info.st_size,info.st_mtime_ns,info.st_ctime_ns)

def dir_id(info):
    return (info.st_dev,info.st_ino,info.st_mode,info.st_uid)

def read(path, maximum=8 << 20):
    path = pathlib.Path(path)
    need(path.is_absolute() and ".." not in path.parts, "absolute ordinary source path")
    fds = [os.open("/", os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)]
    edges = []
    try:
        for name in path.parts[1:-1]:
            parent = fds[-1]
            before = os.stat(name, dir_fd=parent, follow_symlinks=False)
            need(stat.S_ISDIR(before.st_mode), "source parent is not directory")
            child = os.open(name, os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC, dir_fd=parent)
            fds.append(child)
            need(dir_id(before) == dir_id(os.fstat(child)), "parent changed before open")
            edges.append((parent,name,child,dir_id(before)))
        parent = fds[-1]
        fd = os.open(path.name, os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC, dir_fd=parent)
        fds.append(fd)
        before = os.fstat(fd)
        need(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
             and before.st_uid == os.getuid() and 0 <= before.st_size <= maximum,
             "bounded single-link owned source")
        parts = []; size = 0
        while True:
            remaining()
            part = os.read(fd, min(1 << 20, maximum + 1 - size))
            if not part: break
            parts.append(part); size += len(part)
            need(size <= maximum, "source grew")
        need(size == before.st_size and stamp(before) == stamp(os.fstat(fd))
             == stamp(os.stat(path.name, dir_fd=parent, follow_symlinks=False)),
             "same FD and named source changed")
        for parent,name,child,identity in reversed(edges):
            need(dir_id(os.fstat(child)) == identity
                 == dir_id(os.stat(name, dir_fd=parent, follow_symlinks=False)),
                 "source ancestor changed")
        return b"".join(parts)
    finally:
        for fd in reversed(fds): os.close(fd)

def save(path, raw):
    remaining()
    fd = os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
    try:
        view = memoryview(raw)
        while view:
            remaining(); n=os.write(fd,view); need(n>0,"output short write"); view=view[n:]
        os.fsync(fd)
    finally: os.close(fd)
    need(read(path, max(len(raw), 1)) == raw, "durable readback changed")
    remaining()
    return pin(raw)

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

API = urllib.request.build_opener(NoRedirect())
def api_path(path):
    need(path.startswith("/") and ".." not in path.split("/"), "fixed API path")
    return "https://api.github.com/repos/" + REPO + path

def request_api(path):
    url = api_path(path)
    return urllib.request.Request(url, headers={
        "Authorization":"Bearer " + os.environ["GITHUB_TOKEN"],
        "Accept":"application/vnd.github+json",
        "X-GitHub-Api-Version":"2022-11-28",
        "User-Agent":"hia-original-core-reference-artifact-readback"})

def response_bytes(response, maximum):
    parts=[]; size=0
    while True:
        remaining(); part=response.read(min(1 << 20, maximum + 1 - size))
        if not part: break
        size+=len(part); need(size<=maximum, "HTTP body exceeded exact bound"); parts.append(part)
    remaining()
    return b"".join(parts)

def api(path, maximum=8 << 20):
    with API.open(request_api(path), timeout=min(30, remaining())) as response:
        need(response.status == 200, "official API status")
        return parse(response_bytes(response, maximum))

def download(artifact, expected):
    try:
        response = API.open(request_api("/actions/artifacts/"+str(artifact)+"/zip"),
                            timeout=min(30,remaining()))
    except urllib.error.HTTPError as error:
        need(error.code in (301,302,303,307,308), "official artifact redirect status")
        location=error.headers.get("Location","")
        error.close()
        u=urllib.parse.urlsplit(location)
        need(u.scheme=="https" and not u.username and not u.password and u.port in (None,443)
             and (u.hostname.endswith(".blob.core.windows.net")
                  or u.hostname.endswith(".actions.githubusercontent.com")),
             "official HTTPS artifact host")
        # Do not send the GitHub bearer token to artifact storage.
        response=urllib.request.urlopen(urllib.request.Request(location,
                  headers={"User-Agent":"hia-original-artifact-readback"}),timeout=min(30,remaining()))
    with response:
        need(response.status==200,"official ZIP status")
        raw=response_bytes(response,expected["bytes"])
    need(pin(raw)==expected,"complete original ZIP bytes or SHA differ")
    return raw

EXPECTED = {
    "boundary-controls.command.json","boundary-controls.stdout","boundary-controls.stderr",
    "original-proof-related-subset.command.json","original-proof-related-subset.stdout",
    "original-proof-related-subset.stderr","observer-report.json",
    "actual-reference/physical-before.json","actual-reference/physical-after.json",
    "actual-reference/reviewed-before.json","actual-reference/reviewed-after.json",
    "actual-reference/physical-current-proof.command.json",
    "actual-reference/physical-current-proof.stdout","actual-reference/physical-current-proof.stderr",
    "actual-reference/physical-current-proof.suite.json",
    "actual-reference/original-reference.command.json","actual-reference/original-reference.stdout",
    "actual-reference/original-reference.stderr","actual-reference/original-reference.suite.json",
    "actual-reference/report.json"
}
def full_zip(raw):
    files={}; inventory=[]; total=0
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        infos=archive.infolist()
        need(len(infos)==20 and {i.filename for i in infos}==EXPECTED,"complete exact twenty-member inventory")
        for info in infos:
            remaining()
            need(info.filename not in files and not info.is_dir() and info.flag_bits&1==0
                 and stat.S_IFMT(info.external_attr>>16) in (0,stat.S_IFREG)
                 and 0<=info.file_size<=8<<20,"ordinary bounded original ZIP member")
            total+=info.file_size; need(total<=64<<20,"complete logical artifact bound")
            with archive.open(info) as stream:
                body=response_bytes(stream,info.file_size)
            need(len(body)==info.file_size and zlib.crc32(body)&0xffffffff==info.CRC,
                 "complete member CRC or extent")
            files[info.filename]=body
            inventory.append({"path":info.filename,**pin(body),"crc32":info.CRC,
                              "zip_external_mode":info.external_attr>>16})
    return files,inventory,total

def valid_manifest(rows, *, physical):
    need(type(rows) is dict and len(rows)==8593,"complete source count")
    total=0
    for name,row in rows.items():
        remaining()
        need(type(name) is str and not name.startswith("/") and "\\" not in name
             and all(x not in ("",".","..") for x in name.split("/")),"complete source path")
        need(set(row)==({"bytes","sha256","mode","identity","git_blob"} if physical else
                       {"bytes","sha256","mode","identity"}),"complete source row shape")
        need(row["mode"] in ("100644","100755") and type(row["bytes"]) is int and row["bytes"]>=0
             and len(row["sha256"])==64 and all(c in "0123456789abcdef" for c in row["sha256"]),
             "complete source bytes/mode/SHA")
        identity=row["identity"]
        fields={"st_dev","st_ino","st_mode","st_uid","st_nlink","st_size","st_mtime_ns","st_ctime_ns"}
        need(type(identity) is dict and set(identity)==fields
             and all(type(x) is int for x in identity.values())
             and stat.S_ISREG(identity["st_mode"]) and identity["st_nlink"]==1
             and identity["st_size"]==row["bytes"]
             and stat.S_IMODE(identity["st_mode"])==(0o755 if row["mode"]=="100755" else 0o644),
             "complete original FD eight-field identity")
        if physical:
            need(len(row["git_blob"])==40 and all(c in "0123456789abcdef" for c in row["git_blob"]),
                 "source Git object name")
        total+=row["bytes"]
    return total

def inspect_case(case, output, plan):
    remaining()
    run=api("/actions/runs/"+str(case["run"]))
    job=api("/actions/jobs/"+str(case["job"]))
    meta=api("/actions/artifacts/"+str(case["artifact"]))
    need(run["id"]==case["run"] and run["head_sha"]==case["head"]
         and run["status"]=="completed" and run["conclusion"]==case["conclusion"]
         and run["repository"]["id"]==REPO_ID,"original workflow identity and terminal")
    need(job["id"]==case["job"] and job["run_id"]==case["run"]
         and job["head_sha"]==case["head"] and job["status"]=="completed"
         and job["conclusion"]==case["conclusion"],"original job identity and terminal")
    need(meta["id"]==case["artifact"] and meta["name"]==case["name"]
         and meta["size_in_bytes"]==case["archive"]["bytes"]
         and meta["digest"]=="sha256:"+case["archive"]["sha256"] and meta["expired"] is False
         and meta["workflow_run"]["id"]==case["run"]
         and meta["workflow_run"]["head_sha"]==case["head"]
         and meta["workflow_run"]["repository_id"]==REPO_ID
         and meta["workflow_run"]["head_repository_id"]==REPO_ID,"original artifact metadata identity")
    raw=download(case["artifact"],case["archive"])
    files, members, logical=full_zip(raw)
    saved=save(output/(case["key"]+"-original.zip"),raw)
    expected=case["packet"]
    need(pin(files["observer-report.json"])==expected["report_pin"],"exact original observer report")
    outer=parse(files["observer-report.json"])
    need(outer==expected["report"] and outer["candidate"]==case["candidate"]
         and outer["tree"]==case["tree"],"complete original observer value")
    inner_raw=files["actual-reference/report.json"]
    inner=parse(inner_raw)
    need(pin(inner_raw)==outer["reference_report"]["pin"]
         and inner==outer["reference_report"]["value"],"exact original inner report")
    for name, observed in case["captures"].items():
        body=files[name]
        need(pin(body)=={k:observed[k] for k in ("bytes","sha256")}
             and body.decode("utf-8")==observed["text"],"complete original stdout/stderr binding")
    for name,command in zip(("boundary-controls","original-proof-related-subset"),outer["commands"],strict=True):
        need(parse(files[name+".command.json"])==command,"complete outer command receipt")
    for command in inner["commands"]:
        prefix="actual-reference/"+command["label"]
        need(parse(files[prefix+".command.json"])==command,"complete inner command receipt")
        suite_raw=files[prefix+".suite.json"]
        need(pin(suite_raw)==command["suite_receipt"] and parse(suite_raw)==command["suite"],
             "complete original suite receipt")
    current, reference=inner["commands"]
    need(current["scope"]=="current" and current["passed"] is True
         and current["suite"]["observations"][0]["tests_run"]==24,"physical current twenty-four")
    observed=reference["suite"]["observations"]
    need(len(observed)==1 and observed[0]["planned_test_ids"]==plan["original_27_ids"]
         and observed[0]["actual_test_ids"]==plan["original_27_ids"],"same original twenty-seven IDs/order")
    if case["key"]=="v2":
        need(outer["status"]=="BOUND_SOURCE_CONTROLS_AND_ORIGINAL_PROOF_SUBSET_PASS"
             and outer["controls"]["actual"]==outer["controls"]["expected"]==36
             and inner["status"]=="CURRENT_PROOF_AND_REVIEWED_REFERENCE_CONTROLS_PASS"
             and reference["passed"] is True and observed[0]["complete_anomaly_free"] is True,
             "actual V2 complete success predicates")
    else:
        need(outer["status"]=="HOLD" and outer["controls"]["actual"]==28
             and reference["passed"] is False,"actual V1 original failure preserved")
    inventories={}
    fields={"physical-before":"physical_inventory_before","physical-after":"physical_inventory_after",
            "reviewed-before":"reviewed_inventory_before","reviewed-after":"reviewed_inventory_after"}
    for name,field in fields.items():
        body=files["actual-reference/"+name+".json"]
        need(pin(body)==inner[field],"complete source inventory pin")
        inventories[name]=parse(body)
    need(files["actual-reference/physical-before.json"]==files["actual-reference/physical-after.json"]
         and files["actual-reference/reviewed-before.json"]==files["actual-reference/reviewed-after.json"],
         "entire before/after inventory bytes")
    physical=inventories["physical-before"]; reviewed=inventories["reviewed-before"]
    physical_bytes=valid_manifest(physical,physical=True)
    reviewed_bytes=valid_manifest(reviewed,physical=False)
    need(set(physical)==set(reviewed) and physical_bytes==inner["complete_source_bytes"],
         "complete original physical/private source domain")
    changed=[]
    for name,record in physical.items():
        now=reviewed[name]
        need(record["mode"]==now["mode"]
             and tuple(record["identity"][key] for key in ("st_dev","st_ino"))
                 != tuple(now["identity"][key] for key in ("st_dev","st_ino")),
             "private copy ordinary mode and disjoint file identity")
        if {k:record[k] for k in ("bytes","sha256")}!={k:now[k] for k in ("bytes","sha256")}:
            changed.append(name)
    need(sorted(changed)==sorted(case["projected"]),"only exact original projected source paths")
    commit=api("/git/commits/"+case["candidate"])
    tree=api("/git/trees/"+case["tree"]+"?recursive=1")
    need(commit["sha"]==case["candidate"] and commit["tree"]["sha"]==case["tree"]
         and [r["sha"] for r in commit["parents"]]==["93dc38752bc4300664d57aee58086a7c6d92fda8"],
         "actual source commit/tree/soleparent")
    need(tree["sha"]==case["tree"] and tree["truncated"] is False,"actual full source tree")
    blobs={}
    for row in tree["tree"]:
        if row["type"]=="tree":
            need(row["mode"]=="040000","ordinary source directory")
            continue
        need(row["type"]=="blob" and row["mode"] in ("100644","100755")
             and row["path"] not in blobs,"actual full Git ordinary source set")
        blobs[row["path"]]=row
    need(set(blobs)==set(physical),"complete physical source equals actual Git tree")
    for name,row in physical.items():
        need(row["git_blob"]==blobs[name]["sha"] and row["mode"]==blobs[name]["mode"]
             and row["bytes"]==blobs[name]["size"],"all original source Gitblob/mode/size")
    save(output/(case["key"]+"-member-inventory.json"),encoded(members))
    save(output/(case["key"]+"-observer-report.json"),files["observer-report.json"])
    save(output/(case["key"]+"-reference-report.json"),inner_raw)
    remaining()
    return {"key":case["key"],"run":case["run"],"job":case["job"],"original_conclusion":case["conclusion"],
        "original_status":outer["status"],"artifact":case["artifact"],"archive":saved,
        "members":members,"member_count":len(members),"logical_bytes":logical,
        "all_original_crc_sha_and_eight_streams_complete":True,
        "actual_original_source_commit_tree_8593_rows_bound":True,"physical_bytes":physical_bytes,
        "reviewed_bytes":reviewed_bytes,"all_source_eight_field_before_after_bytes_equal":True,
        "private_files_have_disjoint_device_inode_pairs":True,"projected_paths":changed,
        "physical_current_24_pass":True,"same_original_27_ids_in_order":True,
        "original_reference_passed":reference["passed"],"full_core_step_executed":False,
        "full_inspect_step_executed":False,"native_executed":False,"whole_install_qualified":False}

def main():
    need(sys.dont_write_bytecode and sys.flags.isolated and not sys.flags.optimize,
         "isolated unoptimized readonly observer")
    arg=argparse.ArgumentParser();arg.add_argument("--plan",type=pathlib.Path,required=True)
    arg.add_argument("--output",type=pathlib.Path,required=True);arg.add_argument("--self-sha256",required=True)
    args=arg.parse_args()
    os.umask(0o077)
    self_path=pathlib.Path(__file__).absolute()
    self_raw=read(self_path,1<<20)
    need(hashlib.sha256(self_raw).hexdigest()==args.self_sha256,"actual self complete bytes")
    plan_raw=read(args.plan.absolute(),1<<20);need(pin(plan_raw)==PLAN_PIN,"complete frozen readback plan")
    plan=parse(plan_raw)
    need(plan["repository"]==REPO and plan["repository_id"]==REPO_ID
         and plan["budget_seconds"]==300 and plan["cleanup_seconds"]==3,"fixed scope/budget")
    output=args.output.absolute();output.mkdir(mode=0o700)
    signal.signal(signal.SIGALRM,alarm);signal.signal(signal.SIGTERM,alarm)
    signal.setitimer(signal.ITIMER_REAL,max(.001,remaining()))
    report={"schema":"hepta.core-reference-original-artifact-readback.v1","status":"HOLD",
            "shared_limit_seconds":300,"cleanup_seconds":3,"original_native_or_tests_replayed":False,
            "whole_core_qualified":False,"whole_install_qualified":False,"cases":[]}
    try:
        for case in plan["cases"]:report["cases"].append(inspect_case(case,output,plan))
        need(len(report["cases"])==2,"two original source attempts retained")
        need(read(self_path,1<<20)==self_raw and read(args.plan.absolute(),1<<20)==plan_raw,
             "actual observer inputs changed")
        report.update(status="COMPLETE_ORIGINAL_ARTIFACTS_AND_SOURCE_RECEIPTS_READBACK",
                      elapsed_seconds=time.monotonic()-START,observer=pin(self_raw),plan=pin(plan_raw))
        rp=save(output/"report.json",encoded(report));remaining()
        print("CORE_ARTIFACT_READBACK "+json.dumps({"report_pin":rp,"report":report},sort_keys=True),flush=True)
        remaining()
        return 0
    except BaseException as error:
        signal.setitimer(signal.ITIMER_REAL,0)
        failure={"status":"HOLD","error_type":type(error).__name__,"error":str(error)[:2000],
                 "elapsed_seconds":time.monotonic()-START,"completed_cases":len(report["cases"]),
                 "original_results_reclassified":False}
        path=output/"failure.json"
        fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
        with os.fdopen(fd,"wb") as stream:
            stream.write(encoded(failure));stream.flush();os.fsync(stream.fileno())
        print("CORE_ARTIFACT_HOLD "+json.dumps(failure,sort_keys=True),flush=True)
        raise
    finally:signal.setitimer(signal.ITIMER_REAL,0)

if __name__=="__main__":raise SystemExit(main())

from __future__ import annotations
import ast, base64, hashlib, importlib.metadata, json, os
from pathlib import Path
import shutil, stat, subprocess, sys, time, traceback, zipfile

START = time.monotonic_ns()
CHECKOUT = Path(sys.argv[1]).resolve(strict=True)
OUT = Path(sys.argv[2]).resolve()
OUT.mkdir(mode=0o700, parents=False, exist_ok=False)
ROOT = OUT / "source"
E = OUT / "evidence"
E.mkdir(mode=0o700)
TEMP = OUT / "tmp"
TEMP.mkdir(mode=0o700)
def require(value, message):
    if not value:
        raise ValueError(message)
def wire(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
def create(path, data):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as stream:
        require(stream.write(data) == len(data), "incomplete evidence write")
        stream.flush(); os.fsync(stream.fileno())
def digest(data):
    return hashlib.sha256(data).hexdigest()
def pin(path, raw=None):
    raw = path.read_bytes() if raw is None else raw
    return {"path": str(path), "bytes": len(raw), "sha256": digest(raw)}
def budget():
    remaining = 570 - (time.monotonic_ns() - START) / 1e9
    require(remaining > 0, "fixed whole570 elapsed")
    return remaining
def git(root, *arguments, seconds=30, environment=None, data=None):
    result = subprocess.run(["git", *arguments], cwd=root, input=data,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=min(seconds, budget()),
        env=environment, check=False)
    require(result.returncode == 0, "Git command failed: " + repr(arguments) + " " + result.stderr.decode(errors="replace"))
    return result.stdout
def snapshot(label):
    tree = git(ROOT, "ls-tree", "-r", "-z", "HEAD")
    rows = []
    for entry in tree.split(b"\0"):
        if not entry:
            continue
        budget()
        meta, path_raw = entry.split(b"\t", 1)
        mode, kind, oid = meta.decode().split()
        name = path_raw.decode("utf-8")
        require(kind == "blob" and not Path(name).is_absolute() and ".." not in Path(name).parts,
                "unexpected tracked source domain")
        path = ROOT / name
        a = path.lstat()
        if mode == "120000":
            require(stat.S_ISLNK(a.st_mode), "tracked symlink kind differs")
            raw = os.fsencode(os.readlink(path))
        else:
            require(mode in ("100644", "100755") and stat.S_ISREG(a.st_mode), "tracked regular file kind differs")
            require(bool(a.st_mode & 0o111) == (mode == "100755"), "tracked source mode differs")
            raw = path.read_bytes()
        b = path.lstat()
        require((a.st_dev,a.st_ino,a.st_mode,a.st_uid,a.st_gid,a.st_nlink,a.st_size,a.st_mtime_ns,a.st_ctime_ns) ==
                (b.st_dev,b.st_ino,b.st_mode,b.st_uid,b.st_gid,b.st_nlink,b.st_size,b.st_mtime_ns,b.st_ctime_ns),
                "source changed during complete read")
        blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        rows.append({"path":name,"mode":mode,"bytes":len(raw),"sha256":digest(raw),"git_blob":blob,"head_git_blob":oid})
    create(E / (label+".json"), wire(rows))
    create(E / (label+".tree.z"), tree)
    return rows
def semantic_rows(rows):
    return [{key:value for key,value in row.items() if key != "head_git_blob"} for row in rows]
def tool_snapshot():
    tools = {}
    for name in ("git","as","ld","readelf","nm","objcopy","gcc"):
        selected = shutil.which(name)
        require(selected is not None, "hosted prerequisite absent: "+name)
        tools[name] = pin(Path(selected).resolve(strict=True))
    tools["python"] = pin(Path(sys.executable).resolve(strict=True))
    return {"executables":tools,"python_version":sys.version,
            "packages":{name:importlib.metadata.version(name) for name in ("jsonschema","z3-solver","setuptools","wheel")},
            "private_H_tool_fence_claimed":False}

def admit_owner(folder, returned, command=None, environment=None, qualification=None, parent=None, receipt_name="owner.json"):
    receipt_path = folder / receipt_name
    request_path = folder / (receipt_name + ".request.json")
    receipt_raw = receipt_path.read_bytes()
    request_raw = request_path.read_bytes()
    receipt = json.loads(receipt_raw)
    request = json.loads(request_raw)
    require(set(returned) == set(receipt) | {"supervisor_returncode","receipt_sha256"}
            and all(returned[key] == value for key,value in receipt.items()),
            "full owner receipt and exact two returned fields required")
    require(returned["receipt_sha256"] == digest(receipt_raw)
            and receipt["request_sha256"] == digest(request_raw), "owner complete byte pins differ")
    if command is not None:
        require(request["command"] == command and request["cwd"] == str(ROOT)
                and request["env"] == environment and request["parent_pid"] == parent,
                "actual owner command, HOME, cwd or parent differs")
    if qualification is not None:
        require(request["qualification_seconds"] == qualification and request["cleanup_seconds"] == 3
                and request["deadline_ns"]-request["started_ns"] == qualification*1_000_000_000,
                "original owner deadline or cleanup budget differs")
    require(receipt["implementation_sha256"] == digest((ROOT/"tools/hia_selfhost_process_owner.py").read_bytes()),
            "original owner implementation differs")
    require(receipt["status"] == "OWNED_PROCESS_COMPLETED"
            and type(receipt["returncode"]) is int and receipt["returncode"] == 0
            and type(returned["supervisor_returncode"]) is int and returned["supervisor_returncode"] == 0
            and receipt["timed_out"] is False and receipt["exit_observed_before_deadline"] is True
            and receipt["interrupted_signals"] == [] and receipt["event_overflow"] is False,
            "original owner did not complete inside its fixed deadline")
    cleanup = receipt["cleanup"]
    require(cleanup["complete"] is True and cleanup["observed_echild"] is True
            and cleanup["leader_reaped"] is True and cleanup["deadline_exceeded"] is False
            and cleanup["errors"] == [] and cleanup["remaining_direct_children"] == []
            and cleanup["elapsed_ns"] <= 3_000_000_000, "original cleanup/ECHILD incomplete")
    return {"receipt":pin(receipt_path),"request":pin(request_path),
            "qualification_seconds":request["qualification_seconds"],
            "cleanup_seconds":request["cleanup_seconds"],"status":receipt["status"],
            "returncode":receipt["returncode"],"timed_out":receipt["timed_out"],
            "cleanup":cleanup}
def run_phase(label, command, seconds):
    from tools.hia_selfhost_process_owner import run_owned
    require(budget() > seconds+3, "whole570 has insufficient room for the unchanged phase: "+label)
    folder = E / label
    folder.mkdir(mode=0o700)
    environment = {"HOME":os.environ["HOME"],"PATH":os.environ["PATH"],
                   "LANG":"C.UTF-8","LC_ALL":"C.UTF-8","TZ":"UTC",
                   "PYTHONDONTWRITEBYTECODE":"1","PYTHONHASHSEED":"0","TMPDIR":str(TEMP)}
    returned = run_owned(command, cwd=ROOT, env=environment,
                         stdout_path=folder/"stdout.bin",stderr_path=folder/"stderr.bin",
                         receipt_path=folder/"owner.json",qualification_seconds=seconds,cleanup_seconds=3)
    create(folder/"RETURNED.json",wire(returned))
    report["phases"][label] = {"returned":returned,"command":command}
    report["phases"][label]["admission"] = admit_owner(folder,returned,command,environment,seconds,os.getpid())
    return returned

def cold_transport(command):
    """New transport-only 300-second supervisor; the original cold owner remains 180/+3."""
    import ctypes
    import signal
    folder=E/"cold-transport"
    folder.mkdir(mode=0o700)
    environment={"PATH":os.environ["PATH"],"HOME":os.environ["HOME"],"LANG":"C","LC_ALL":"C",
                 "TZ":"UTC","GIT_OPTIONAL_LOCKS":"0","PYTHONDONTWRITEBYTECODE":"1",
                 "TMPDIR":str(TEMP),"TEMP":str(TEMP),"TMP":str(TEMP)}
    require(budget() >= 303, "complete cold transport and cleanup window required")
    request={"schema":"hepta.audit.hosted-cold-cli-transport-request.v1","command":command,
             "cwd":str(ROOT),"environment":environment,"transport_seconds":300,
             "cleanup_seconds":3,"parent_pid":os.getpid(),
             "production_owner_api_modified":False,"project_inner_owner_seconds":180}
    raw=wire(request);create(folder/"request.json",raw)
    receipt={"schema":"hepta.audit.hosted-cold-cli-transport.v1","status":"FAIL",
             "request_sha256":digest(raw),"transport_seconds":300,"cleanup_seconds":3,
             "qualification_granted":False,"production_owner_api_modified":False,
             "parent_pid":os.getpid(),"child_pid":None,"returncode":None,"timed_out":False,
             "interrupted_signals":[],"cleanup":{}}
    libc=ctypes.CDLL(None,use_errno=True)
    previous_subreaper=ctypes.c_int()
    require(libc.prctl(37,ctypes.byref(previous_subreaper),0,0,0)==0,
            "read current isolated supervisor subreaper state")
    process=None;old_handlers={};subreaper_changed=False
    def interrupted(number,frame):
        receipt["interrupted_signals"].append(number)
        raise RuntimeError("cold transport interrupted")
    def child_rows():
        children=Path("/proc/self/task")/str(os.getpid())/"children"
        pids=[int(value) for value in children.read_text().split()]
        rows=[]
        for pid in pids:
            try:
                raw_stat=Path("/proc")/str(pid)/"stat"
                value=raw_stat.read_text()
                fields=value[value.rfind(")")+2:].split()
                require(int(fields[1])==os.getpid(),"only direct/adopted task children may be observed")
                rows.append({"pid":pid,"ppid":int(fields[1]),"start_ticks":int(fields[19])})
            except FileNotFoundError: pass
        return rows
    def cleanup():
        began=time.monotonic_ns();end=began+3_000_000_000
        record={"started_ns":began,"complete":False,"observed_echild":False,
                "events":[],"errors":[],"remaining_direct_children":[]}
        while time.monotonic_ns()<end:
            try:
                current=child_rows()
                for row in current:
                    descriptor=None
                    try:
                        descriptor=os.pidfd_open(row["pid"],0)
                        again={item["pid"]:item for item in child_rows()}
                        if row["pid"] not in again: continue
                        require(again[row["pid"]]==row,"task child identity changed before pidfd signal")
                        signal.pidfd_send_signal(descriptor,signal.SIGKILL,None,0)
                        record["events"].append({"kind":"pidfd_sigkill",**row})
                    except ProcessLookupError: pass
                    finally:
                        if descriptor is not None: os.close(descriptor)
                while True:
                    try: pid,status=os.waitpid(-1,os.WNOHANG)
                    except ChildProcessError:
                        record["observed_echild"]=True
                        break
                    if pid==0: break
                    code=os.waitstatus_to_exitcode(status)
                    record["events"].append({"kind":"reaped","pid":pid,"returncode":code})
                    if process is not None and pid==process.pid: process.returncode=code
                if record["observed_echild"]:
                    record["remaining_direct_children"]=child_rows()
                    if not record["remaining_direct_children"]:
                        record["complete"]=True
                        break
                time.sleep(0.002)
            except BaseException as error:
                record["errors"].append(repr(error))
                break
        record["remaining_direct_children"]=child_rows()
        record["elapsed_ns"]=time.monotonic_ns()-began
        record["deadline_exceeded"]=record["elapsed_ns"]>3_000_000_000
        record["complete"]=bool(record["complete"] and not record["errors"]
                                and not record["remaining_direct_children"]
                                and not record["deadline_exceeded"])
        return record
    streams=[]
    try:
        try: os.waitpid(-1,os.WNOHANG)
        except ChildProcessError: pass
        else: raise ValueError("isolated cold transport must start with ECHILD")
        require(libc.prctl(36,1,0,0,0)==0,"enable isolated transport subreaper")
        subreaper_changed=True
        for number in (signal.SIGTERM,signal.SIGINT):
            old_handlers[number]=signal.signal(number,interrupted)
        for name in ("stdout.bin","stderr.bin"):
            descriptor=os.open(folder/name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
            streams.append(os.fdopen(descriptor,"wb"))
        receipt["started_ns"]=time.monotonic_ns()
        process=subprocess.Popen(command,cwd=ROOT,env=environment,stdin=subprocess.DEVNULL,
                                 stdout=streams[0],stderr=streams[1],start_new_session=True)
        receipt["child_pid"]=process.pid
        receipt["child_identity"]=[row for row in child_rows() if row["pid"]==process.pid]
        try:
            receipt["returncode"]=process.wait(timeout=300)
            receipt["finished_ns"]=time.monotonic_ns()
            require(receipt["finished_ns"]-receipt["started_ns"]<=300_000_000_000,
                    "cold transport finished beyond its fixed limit")
        except subprocess.TimeoutExpired:
            receipt["timed_out"]=True
            raise
        require(receipt["returncode"]==0,"original cold CLI returned nonzero")
        receipt["status"]="TRANSPORT_COMPLETED"
    except BaseException as error:
        receipt.update(status="FAIL",error=repr(error),traceback=traceback.format_exc())
    finally:
        for number,handler in old_handlers.items(): signal.signal(number,handler)
        try:
            receipt["cleanup"]=cleanup()
        except BaseException as error:
            receipt["cleanup"]={"complete":False,"error":repr(error)}
        for stream in streams:
            try: stream.flush();os.fsync(stream.fileno())
            finally: stream.close()
        if subreaper_changed:
            restored=libc.prctl(36,previous_subreaper.value,0,0,0)==0
            receipt["original_subreaper_restored"]=restored
            if not restored: receipt["status"]="FAIL"
        if not receipt["cleanup"].get("complete") or receipt["interrupted_signals"]:
            receipt["status"]="FAIL"
        create(folder/"receipt.json",wire(receipt))
        report["phases"]["cold_transport"]={"request":pin(folder/"request.json"),
                                            "receipt":pin(folder/"receipt.json"),
                                            "stdout":pin(folder/"stdout.bin") if (folder/"stdout.bin").exists() else None,
                                            "stderr":pin(folder/"stderr.bin") if (folder/"stderr.bin").exists() else None,
                                            "value":receipt}
    require(receipt["status"]=="TRANSPORT_COMPLETED","bounded cold transport failed; inspect its complete original receipt")
    return receipt

INPUT = json.loads("{\"schema\":\"hepta.audit.hosted-artifact-cli-pin-input.v3\",\"base_commit\":\"57f980c0b889d24fc6235350b6d7b0fdf7f6a99c\",\"base_tree\":\"1c305c2af06c0e9c057631790dc94132f3fe6643\",\"branch\":\"codex/hia-artifact-cli-pin-observation-a79e-r1\",\"base_files\":7197,\"patches\":[],\"maintenance_stages\":110,\"maintenance_unique_outputs\":277,\"original_three_slot_generation_performed\":false,\"source_author_complete_gate_qualified\":false,\"scope\":\"actual fresh cold from complete clean published 57 source and one exact B3 CLI compile; full maintenance remains failed/open\",\"budgets\":{\"whole_seconds\":570,\"maintenance_owner_seconds\":180,\"cold_inner_owner_seconds\":180,\"cli_owner_seconds\":20,\"native_compile_seconds\":20,\"cleanup_seconds\":3,\"cold_outer_transport_seconds\":300},\"required_versions\":{\"jsonschema\":\"4.26.0\",\"z3-solver\":\"4.15.4.0\",\"setuptools\":\"78.1.1\",\"wheel\":\"0.46.3\"},\"validation_parent\":\"47a6467b6d7f224329b4ff638a1db8e02aabb595\",\"deferred_reviewed_patches\":[{\"path\":\"tools/qualify_hia_selfhost_cli.py\",\"bytes\":13677,\"sha256\":\"f3d66feed518948d3cb81251c5bfbfc46ce050527804657a278f497af63667d0\",\"blob\":\"b593ab82aab4a061b0229143a42ddebfb1249585\"},{\"path\":\"tests/test_hia_artifact_delivery_descriptor.py\",\"bytes\":9128,\"sha256\":\"5b8ef89fd082080e19133597dc11acf2575072d2b5ff32b78e49d701de28f03e\",\"blob\":\"7ca90919433d95ad42fe76b120355f772bf87f8c\"}],\"source_mode\":\"complete clean published 57 source; no production patch or regeneration\",\"maintenance_performed\":false,\"retained_maintenance_failure\":{\"run_id\":52850890316,\"job_id\":163607957467,\"report\":{\"bytes\":8415,\"sha256\":\"f946f83b8d091ba99870948206afbe11a05da598e6f46cbd1a5a44d94a8c6116\"},\"owner\":{\"bytes\":1815,\"sha256\":\"9ef50a6b570b32d2bf69c85628737bbb4e0e49eaa6feece8f5c71dd4cf129243\"},\"status\":\"QUALIFICATION_TIMEOUT\",\"seconds\":180,\"cleanup_seconds\":3},\"retained_transport_preflight_failure\":{\"run_id\":52852790649,\"job_id\":163614376937,\"report\":{\"bytes\":5459,\"path\":\"/home/runner/work/_temp/hia-artifact-cli-pin-r2/evidence/REPORT.json\",\"sha256\":\"6bf7da51e1d71ac38f7875fc9892f6beaa81597f36dbd614d594af299fe6bd02\"},\"status\":\"FAIL_OWNER_API_LIMIT\",\"inner_owner_started\":false,\"source_tools_closed\":true}}")
CHILD = "from __future__ import annotations\nimport hashlib, json, os, sys, traceback\nfrom pathlib import Path\nROOT, OUT, COLD = map(lambda x: Path(x).resolve(), sys.argv[1:4])\nsys.path.insert(0, str(ROOT))\ndef emit(path, value):\n    raw = (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + \"\\n\").encode()\n    with path.open(\"xb\") as stream:\n        stream.write(raw); stream.flush(); os.fsync(stream.fileno())\ndef pin(path):\n    raw = path.read_bytes()\n    return {\"path\": str(path), \"bytes\": len(raw), \"sha256\": hashlib.sha256(raw).hexdigest()}\nresult = {\"schema\": \"hepta.audit.artifact-packer-cli-input-observation.v1\",\n          \"status\": \"FAIL\", \"native_invoke_seconds\": 20,\n          \"scope\": \"one actual B3 compile for the exact ReleasePack.pack CLI source\",\n          \"publication_component_validated\": False,\n          \"ordinary_source_qualified\": False, \"installation_qualified\": False}\ntry:\n    from tools.qualify_hia_selfhost import compile_stage\n    from tools.qualify_hia_selfhost_cli import inspect_executable\n    cold_raw = COLD.read_bytes()\n    cold = json.loads(cold_raw)\n    if cold[\"status\"] != \"COLD_SELFHOST_REPLAY_PASS\" or not all(cold[\"checks\"].values()):\n        raise ValueError(\"actual cold prerequisite did not pass\")\n    nested_path = Path(cold[\"nested_report\"])\n    nested_raw = nested_path.read_bytes()\n    if hashlib.sha256(nested_raw).hexdigest() != cold[\"nested_report_sha256\"]:\n        raise ValueError(\"complete nested report pin differs\")\n    nested = json.loads(nested_raw)\n    if nested[\"status\"] != \"SELF_HOSTED_FIXED_CORE_PASS\":\n        raise ValueError(\"original complete nested qualification did not pass\")\n    row = nested[\"generations\"][-1]\n    compiler = Path(row[\"produced_image\"])\n    if pin(compiler)[\"sha256\"] != row[\"produced_sha256\"]:\n        raise ValueError(\"actual final cold compiler changed\")\n    path = ROOT / \"examples/hia_bootstrap/artifact_publication_packer.hepta\"\n    original = path.read_bytes()\n    first, sep, tail = original.partition(b\"\\n\")\n    if sep != b\"\\n\" or first != b\"hia-asm.v1 hepta.hia.program.v8 artifact_publication_packer\":\n        raise ValueError(\"exact current packer source first line differs\")\n    new_first = b\"hia-asm.v1 hepta.hia.program.v8 selfhost_exec\"\n    source = new_first + b\"\\n\" + tail\n    if source.split(b\"\\n\", 1)[1] != original.split(b\"\\n\", 1)[1]:\n        raise ValueError(\"source body was not preserved\")\n    (OUT / \"PACKER.original.hepta\").write_bytes(original)\n    (OUT / \"PACKER.selfhost_exec.hepta\").write_bytes(source)\n    image, receipt = compile_stage(OUT, \"publication-packer-cli\", compiler, source,\n                                   output_extension=\".elf\")\n    inspected = inspect_executable(image.read_bytes())\n    if inspected[\"entry\"] != 0x4000b0 or inspected[\"program_headers\"] != [\"PT_LOAD_RX\", \"PT_GNU_STACK_RW\"]:\n        raise ValueError(\"CLI wrapper must retain its original legacy executable layout\")\n    if path.read_bytes() != original or COLD.read_bytes() != cold_raw or nested_path.read_bytes() != nested_raw:\n        raise ValueError(\"complete source/cold prerequisite changed\")\n    if pin(compiler)[\"sha256\"] != row[\"produced_sha256\"]:\n        raise ValueError(\"cold compiler changed during compile\")\n    result.update(status=\"PASS_ACTUAL_CLI_DIGEST\", cold=pin(COLD), nested=pin(nested_path),\n                  compiler=pin(compiler), source=pin(path),\n                  original=pin(OUT / \"PACKER.original.hepta\"),\n                  profiled=pin(OUT / \"PACKER.selfhost_exec.hepta\"),\n                  projection={\"old_first_line\": first.decode(), \"new_first_line\": new_first.decode(),\n                              \"remainder_byte_equal\": True,\n                              \"inverse_byte_equal\": original == first + b\"\\n\" + source.split(b\"\\n\", 1)[1]},\n                  receipt=receipt, image=pin(image), inspection=inspected)\nexcept BaseException as error:\n    result.update(error=repr(error), traceback=traceback.format_exc())\n    traceback.print_exc()\nfinally:\n    emit(OUT / \"CLI_RESULT.json\", result)\nprint(json.dumps(result, sort_keys=True), flush=True)\nraise SystemExit(0 if result[\"status\"] == \"PASS_ACTUAL_CLI_DIGEST\" else 1)\n"
report = {"schema":"hepta.audit.hosted-artifact-cli-pin-observation.v1","status":"FAIL",
          "scope":INPUT["scope"],"budgets":INPUT["budgets"],"phases":{},"closure_errors":[],
          "original_three_slot_generation_performed":False,
          "source_author_complete_gate_qualified":False,
          "ordinary_source_qualified":False,"installation_qualified":False,"release_qualified":False}
base_rows = before_rows = final_rows = tools_before = None
create(E/"INPUT.json",wire(INPUT))
create(E/"RUN.py",Path(__file__).read_bytes())
child_path = E/"COMPILE_CLI.py"
create(child_path,CHILD.encode())
try:
    require(os.environ.get("GITHUB_REF_NAME") == INPUT["branch"], "exact independent component branch required")
    head = git(CHECKOUT,"rev-parse","HEAD").decode().strip()
    require(head == os.environ["GITHUB_SHA"], "actual workflow checkout identity differs")
    parents = git(CHECKOUT,"rev-list","--parents","-n","1","HEAD").decode().split()[1:]
    require(parents == [INPUT["validation_parent"]], "exact sole retained observation parent required")
    require(git(CHECKOUT,"rev-parse",INPUT["base_commit"]+"^{tree}").decode().strip() == INPUT["base_tree"],
            "complete current57 base tree differs")
    report["validation_checkout"] = {"commit":head,"tree":git(CHECKOUT,"rev-parse","HEAD^{tree}").decode().strip(),
                                     "parents":parents}
    clone = subprocess.run(["git","clone","--no-hardlinks","--no-checkout",str(CHECKOUT),str(ROOT)],
        cwd=OUT,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
        timeout=min(120,budget()),check=False)
    create(E/"CLONE.stdout",clone.stdout);create(E/"CLONE.stderr",clone.stderr)
    require(clone.returncode == 0, "independent current57 source copy failed")
    git(ROOT,"-c","core.autocrlf=false","checkout","--detach",INPUT["base_commit"])
    require(not (ROOT/".git/objects/info/alternates").exists(), "private source clone must not use object alternates")
    require(git(ROOT,"status","--porcelain=v1","--untracked-files=all") == b"", "base checkout must be clean")
    base_rows = snapshot("SOURCE_BASE")
    require(len(base_rows) == INPUT["base_files"]
            and all(row["git_blob"] == row["head_git_blob"] for row in base_rows),
            "complete current57 source bytes differ")
    before_rows = snapshot("SOURCE_AUTHORED")
    require(before_rows == base_rows and git(ROOT,"status","--porcelain=v1","--untracked-files=all") == b"",
            "CLI pin observation requires complete unchanged published source")
    sys.path.insert(0,str(ROOT))
    require(sys.version_info[:3] == (3,14,10), "current workflow Python version differs")
    tools_before = tool_snapshot()
    require(tools_before["packages"] == INPUT["required_versions"], "current hosted prerequisite versions differ")
    report["hosted_tools"] = tools_before
    final_rows = snapshot("SOURCE_FROZEN")
    require(final_rows == base_rows, "fixed complete published source changed before cold")
    final_table = {row["path"]:row for row in final_rows}
    report["frozen_source"] = {"commit":INPUT["base_commit"],"tree":INPUT["base_tree"],
                               "rows":pin(E/"SOURCE_FROZEN.json"),"files":len(final_rows),
                               "bytes":sum(row["bytes"] for row in final_rows),
                               "patches_applied":[],"regeneration_performed":False}
    report["maintenance_performed"] = False
    report["retained_maintenance_failure"] = INPUT["retained_maintenance_failure"]
    cold_path = E/"hia-cold.json"
    cold_returned = cold_transport([sys.executable,"-I","-B",str(ROOT/"tools/replay_hia_selfhost_cold.py"),
                                    "--output",str(cold_path)])
    cold = json.loads(cold_path.read_bytes())
    require(cold["status"] == "COLD_SELFHOST_REPLAY_PASS" and all(cold["checks"].values()),
            "actual same-source cold replay failed")
    require(cold["qualification_wall_limit_seconds"] == 180 and cold["cleanup_wall_limit_seconds"] == 3,
            "original inner cold budgets differ")
    cold_folder = cold_path.with_suffix(".cold")
    report["cold"] = {"report":pin(cold_path),
                      "owner":admit_owner(cold_folder,cold["process_owner"],qualification=180,
                                          receipt_name="process-owner.json")}
    nested_request = json.loads((cold_folder/"process-owner.json.request.json").read_bytes())
    cold_request = json.loads((cold_folder/"request.json").read_bytes())
    require(nested_request["parent_pid"] == cold_returned["child_pid"]
            and nested_request["command"] == cold_request["command"]
            and nested_request["cwd"] == cold_request["new_home"]
            and nested_request["env"]["HOME"] == cold_request["new_home"],
            "actual outer to inner cold owner relation differs")
    require(all(name in final_table and final_table[name]["sha256"] == digest_value
                for name,digest_value in cold["source_manifest"].items()),
            "cold complete manifest differs from frozen generated source")
    nested_path = Path(cold["nested_report"])
    require(digest(nested_path.read_bytes()) == cold["nested_report_sha256"],
            "cold complete nested report changed")
    report["cold"]["nested_report"] = pin(nested_path)
    report["cold"]["source_manifest_entries"] = len(cold["source_manifest"])
    cli = E/"cli"
    cli.mkdir(mode=0o700)
    run_phase("cli-owner",[sys.executable,"-I","-B",str(child_path),str(ROOT),str(cli),str(cold_path)],20)
    result = json.loads((cli/"CLI_RESULT.json").read_bytes())
    require(result["status"] == "PASS_ACTUAL_CLI_DIGEST", "actual CLI compile did not produce a complete result")
    report["cli"] = result
    report["status"] = "PASS_ACTUAL_ARTIFACT_CLI_PIN_OBSERVATION"
except BaseException as error:
    report.update(status="FAIL",error=repr(error),traceback=traceback.format_exc())
    traceback.print_exc()
finally:
    if final_rows is not None:
        try:
            after = snapshot("SOURCE_AFTER")
            require(after == final_rows and git(ROOT,"status","--porcelain=v1","--untracked-files=all") == b"",
                    "complete frozen published source changed during cold/CLI observation")
            report["source_after"] = pin(E/"SOURCE_AFTER.json")
        except BaseException as error:
            report["closure_errors"].append("source: "+repr(error))
    elif before_rows is not None:
        try:
            snapshot("SOURCE_FAILED_AFTER")
            report["failed_source_after"] = pin(E/"SOURCE_FAILED_AFTER.json")
        except BaseException as error:
            report["closure_errors"].append("failed source observation: "+repr(error))
    if tools_before is not None:
        try:
            require(tool_snapshot() == tools_before, "hosted tool bytes or versions changed")
        except BaseException as error:
            report["closure_errors"].append("tools: "+repr(error))
    report["whole_elapsed_ns"] = time.monotonic_ns()-START
    if report["whole_elapsed_ns"] > 570_000_000_000:
        report["closure_errors"].append("fixed whole570 elapsed")
    if report["closure_errors"]:
        report["status"] = "FAIL"
    create(E/"REPORT.json",wire(report))

# Archive transport follows the project terminal and cannot grant qualification.
files = sorted(path for path in E.rglob("*") if path.is_file() and not path.is_symlink())
members = [{**pin(path),"relative_path":path.relative_to(E).as_posix()} for path in files]
create(E/"FULL_MEMBERS.json",wire(members))
compact = []
for path in files:
    rel = path.relative_to(E).as_posix()
    if rel.startswith("SOURCE_") and rel != "SOURCE_FROZEN.json":
        continue
    if rel.startswith("hia-cold.cold/") and path.name not in {
        "request.json","process-owner.json","process-owner.json.request.json",
        "process-owner.json.stdout.log","process-owner.json.stderr.log","stdout.log","stderr.log","qualification.json"}:
        continue
    compact.append(path)
archive = E/"CLI_OBSERVATION_READBACK.zip"
with zipfile.ZipFile(archive,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=6) as bundle:
    for path in compact+[E/"FULL_MEMBERS.json"]:
        bundle.writestr(path.relative_to(E).as_posix(),path.read_bytes())
print("HIA_ARTIFACT_CLI_REPORT "+json.dumps(report,sort_keys=True),flush=True)
selected = [
    "cold-transport/request.json","cold-transport/receipt.json",
    "cold-transport/stdout.bin","cold-transport/stderr.bin",
    "REPORT.json","INPUT.json","DERIVED.json","cli/CLI_RESULT.json",
    "cli/publication-packer-cli.elf","cli/publication-packer-cli.receipt.json",
    "cli/publication-packer-cli.request.json","cli/publication-packer-cli.stdout.log",
    "cli/publication-packer-cli.stderr.log",
]
for phase in ("maintenance","cold","cli-owner"):
    selected.extend(phase+"/"+name for name in (
        "owner.json","owner.json.request.json","owner.json.stdout.log","owner.json.stderr.log",
        "stdout.bin","stderr.bin","RETURNED.json"))
for rel in selected:
    path=E/rel
    if not path.is_file():
        continue
    raw=path.read_bytes()
    data=base64.b64encode(raw).decode()
    pieces=[data[at:at+4096] for at in range(0,len(data),4096)] or [""]
    print("HIA_ARTIFACT_CLI_FILE "+json.dumps({"relative_path":rel,"pin":pin(path,raw),"count":len(pieces)},sort_keys=True),flush=True)
    for index,part in enumerate(pieces):
        print("HIA_ARTIFACT_CLI_FILE_CHUNK "+json.dumps({"relative_path":rel,"index":index,"count":len(pieces),"base64":part},sort_keys=True),flush=True)
raw=archive.read_bytes()
print("HIA_ARTIFACT_CLI_ARCHIVE "+json.dumps(pin(archive,raw),sort_keys=True),flush=True)
data=base64.b64encode(raw).decode()
pieces=[data[at:at+4096] for at in range(0,len(data),4096)]
for index,part in enumerate(pieces):
    print("HIA_ARTIFACT_CLI_ARCHIVE_CHUNK "+json.dumps({"index":index,"count":len(pieces),"base64":part},sort_keys=True),flush=True)
raise SystemExit(0 if report["status"] == "PASS_ACTUAL_ARTIFACT_CLI_PIN_OBSERVATION" else 1)

"""Development source/data controls; no HIA native or whole-cold qualification."""
from pathlib import Path
import ast, hashlib, json, os, re, signal, stat, subprocess, sys, time, traceback
SOURCE=Path(__file__).resolve().parent
EVIDENCE=SOURCE/"data-controls-v2"
EVIDENCE.mkdir(exist_ok=False)
TMP=EVIDENCE/"tmp";TMP.mkdir()
INPUT={"inner_seconds":180,"cleanup_seconds":3,"expected_tests":13,
       "test_selectors":["test_lz_branches.ArchiveLZBranchTests"]}
report={"schema":"native.archive-lz-branches.data-controls.v1","passed":False,
 "scope":"partial exact current-source fixture and unselected development helper; source/data only",
 "source_commit":"307db4c5cc79d931f86914a502f2dde0895095b8",
 "native_executed":False,"whole_repository_or_cold_qualification":False,
 "owner_scope":"direct child process group and direct waitpid ECHILD; not a global descendant history"}
def require(ok,why):
 if not ok:raise ValueError(why)
def pin(raw):
 return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def fullpin(raw):
 return {**pin(raw),"git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}
def save():
 (EVIDENCE/"RESULT.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
def snapshot():
 result={}
 paths=list((SOURCE/"baseline").rglob("*.py"))
 paths += [SOURCE/p for p in ("tools/hia_cold_archive_lz_branches.py","tools/run_hia_unittest_gate.py","test_lz_branches.py","run_data_controls_v2.py","REAL_CORPUS.json","original-policy.py.txt","candidate-policy.py.txt","normal-pair-v2/original.hepta","normal-pair-v2/candidate.hepta","normal-pair-v2/original.json","normal-pair-v2/candidate.json")]
 for p in sorted(paths):
  before=p.lstat();require(stat.S_ISREG(before.st_mode) and before.st_nlink==1,"regular one-link input")
  raw=p.read_bytes();after=p.lstat()
  stamp=lambda s:[s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
  require(stamp(before)==stamp(after),"input changed during capture")
  result[str(p.relative_to(SOURCE))]={**fullpin(raw),"physical":stamp(after)}
 return result
before=None
try:
    own=Path(__file__).read_bytes()
    a=own.index(b"\n    argv = [sys.executable,")+1
    marker=b'    report["passed"] = True\n'
    b=own.index(marker,a)+len(marker)
    require(pin(own[a:b])=={"bytes":2144,"sha256":"676e0ff104eb97552f33198c9104b476e90ff521576f469bf13093f1fa57881e"},"original source owner unchanged")
    report["original_owner"]=pin(own[a:b])
    require(fullpin((SOURCE/"test_lz_branches.py").read_bytes())["git_blob"]=="9589b104dca42dd59a4d09a416180356919bbc7a","exact new tests")
    nodes=ast.parse((SOURCE/"test_lz_branches.py").read_bytes())
    methods=[n.name for c in nodes.body if isinstance(c,ast.ClassDef) and c.name=="ArchiveLZBranchTests" for n in c.body if isinstance(n,ast.FunctionDef) and n.name.startswith("test_")]
    require(len(methods)==13 and len(set(methods))==13,"complete methods")
    report["test_methods"]=methods
    available=sorted(os.sched_getaffinity(0));require(bool(available),"CPU")
    os.sched_setaffinity(0,{available[0]})
    nice=os.getpriority(os.PRIO_PROCESS,0)
    if nice<10:os.nice(10-nice)
    report["environment"]={"python":sys.version,"affinity_before":available,"affinity":sorted(os.sched_getaffinity(0)),"nice":os.getpriority(os.PRIO_PROCESS,0)}
    before=snapshot()
    (EVIDENCE/"SOURCE_BEFORE.json").write_text(json.dumps(before,sort_keys=True,indent=2)+"\n")
    argv = [sys.executable, "-B", "tools/run_hia_unittest_gate.py", *INPUT["test_selectors"]]
    report["command"] = argv
    begin = time.monotonic()
    with (EVIDENCE / "stdout.bin").open("xb") as stdout, (EVIDENCE / "stderr.bin").open("xb") as stderr:
        child = subprocess.Popen(argv, cwd=SOURCE, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr,
                                 start_new_session=True, env=dict(os.environ, TMPDIR=str(TMP), PYTHONDONTWRITEBYTECODE="1"))
        timed_out = False
        try:
            rc = child.wait(timeout=INPUT["inner_seconds"])
        except subprocess.TimeoutExpired:
            timed_out = True
            os.killpg(child.pid, signal.SIGTERM)
            try:
                rc = child.wait(timeout=INPUT["cleanup_seconds"])
            except subprocess.TimeoutExpired:
                os.killpg(child.pid, signal.SIGKILL)
                rc = child.wait(timeout=INPUT["cleanup_seconds"])
    try:
        os.killpg(child.pid, 0)
    except ProcessLookupError:
        group_terminal = True
    else:
        group_terminal = False
    try:
        waitpid = os.waitpid(-1, os.WNOHANG)
        echild = False
    except ChildProcessError:
        waitpid = None
        echild = True
    stdout_raw = (EVIDENCE / "stdout.bin").read_bytes()
    stderr_raw = (EVIDENCE / "stderr.bin").read_bytes()
    ran = re.findall(rb"Ran (\d+) tests? in", stderr_raw)
    skipped = re.findall(rb"skipped=(\d+)", stderr_raw)
    skipped_count = int(skipped[-1]) if skipped else 0
    report["test"] = {"returncode": rc, "timeout": timed_out, "seconds": time.monotonic() - begin,
                      "stdout": pin(stdout_raw), "stderr": pin(stderr_raw), "group_terminal": group_terminal,
                      "echild": echild, "waitpid": waitpid, "tests": int(ran[-1]) if ran else None,
                      "skipped": skipped_count}
    require(rc == 0 and not timed_out and group_terminal and echild and ran
            and int(ran[-1]) == INPUT["expected_tests"] and skipped_count == 0,
            "complete current NDU profile source-control gate failed")
    report["passed"] = True
except BaseException as error:
 report.update(passed=False,error=type(error).__name__+": "+str(error),traceback=traceback.format_exc())
finally:
 if before is not None:
  try:
   after=snapshot()
   (EVIDENCE/"SOURCE_AFTER.json").write_text(json.dumps(after,sort_keys=True,indent=2)+"\n")
   report["source_unchanged"]=before==after
   require(before==after,"complete actual input bytes or physical identity changed")
  except BaseException as error:
   report.update(passed=False,after_error=type(error).__name__+": "+str(error))
 save()
print(json.dumps(report,sort_keys=True))
raise SystemExit(0 if report["passed"] else 1)

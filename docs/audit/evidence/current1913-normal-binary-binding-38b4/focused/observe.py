"""Single actual normal-manifest source control on six exact full source files; no native run."""
import hashlib,json,os,re,signal,stat,subprocess,sys,time,traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/"source"
EVIDENCE=ROOT/"evidence"
TMP=ROOT/"tmp"
EVIDENCE.mkdir(mode=0o700)
TMP.mkdir(mode=0o700)
INPUT={"inner_seconds":180,"cleanup_seconds":3,"expected_tests":1,
 "test_selector":"tests.test_hia_current_composition_ordinary_profile.CurrentCompositionOrdinaryBindingSourceTests.test_actual_normal_report_binds_binary_manifest_separately_from_json"}
PINS={"tools/hia_current_composition_ordinary_binding.py":{"bytes":56359,"git_blob":"fa5822a61c61e52df43679df2b989c42c7aafbab"},"tools/hia_current_composition_ordinary_profile.py":{"bytes":10434,"git_blob":"706b711c92ff08376b0a87518c93c6036fe2b2e1"},"tools/hia_current_composition_ordinary_views.py":{"bytes":30149,"git_blob":"b5b8a1a930dbab8a1abfc9d7fe74d4d8edfc0e64"},"tests/test_hia_current_composition_ordinary_profile.py":{"bytes":226260,"git_blob":"80f7fb02f2f02a3a7cc0e8fee192ae3295402735"},"tests/__init__.py":{"bytes":0,"git_blob":"e69de29bb2d1d6434b8b29ae775ad8c2e48c5391"},"tools/run_hia_unittest_gate.py":{"bytes":2935,"git_blob":"e3fd4bd38f16ae32c8b6e2c403d15f24f9a8d08d"}}
os.environ["PYTHONDONTWRITEBYTECODE"]="1"
os.environ["PYTHONNOUSERSITE"]="1"
sys.dont_write_bytecode=True
FIELDS=("st_dev","st_ino","st_mode","st_uid","st_gid","st_nlink","st_size","st_mtime_ns","st_ctime_ns")
def require(ok,reason):
 if not ok:raise ValueError(reason)
def pin(raw):
 return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def snapshot():
 files={}
 for name,expected in PINS.items():
  path=SOURCE/name
  first=path.lstat()
  require(stat.S_ISREG(first.st_mode) and first.st_nlink==1 and stat.S_IMODE(first.st_mode)==0o644,"source file mode")
  data=path.read_bytes();last=path.lstat()
  stamp=lambda s:tuple(getattr(s,key) for key in FIELDS)
  actual=hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()
  require(stamp(first)==stamp(last) and len(data)==expected["bytes"] and actual==expected["git_blob"],"source byte/physical pin: "+name)
  files[name]={**pin(data),"git_blob":actual,"physical":stamp(last)}
 require({p.relative_to(SOURCE).as_posix() for p in SOURCE.rglob("*") if p.is_file()}==set(PINS),"extra source files")
 return files
started=time.monotonic()
report={"schema":"hepta.audit.current1913-single-real-normal-manifest-focused.v1",
 "passed":False,"source_commit":"9029e1172bee41697bb856a20b7b763e3b18bd82",
 "source_slice":True,"whole_checkout":False,"expected_tests":1,"source_files":6,
 "test_seconds":180,"cleanup_seconds":3,"cleanup_escalation_seconds":3,
 "native_executed":False,"ordinary_or_component_entry_executed":False,
 "whole_cold_qualified":False,"whole_native_delivery_qualified":False,"source_unchanged":False}
before=None
def save():
 report["seconds"]=time.monotonic()-started
 (EVIDENCE/"RESULT.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
try:
    require(sys.platform=="linux" and sys.version_info[:2]==(3,12),"declared hosted source runtime")
    affinity=sorted(os.sched_getaffinity(0));os.sched_setaffinity(0,{affinity[0]})
    nice=os.getpriority(os.PRIO_PROCESS,0)
    if nice<10:os.nice(10-nice)
    report["environment"]={"python":sys.version,"executable":sys.executable,"cpu_affinity_before":affinity,
    "cpu_affinity_actual":sorted(os.sched_getaffinity(0)),"nice":os.getpriority(os.PRIO_PROCESS,0)}
    report["source_before"]=before=snapshot()
    report["observer"]=pin(Path(__file__).read_bytes())
    report["original_owner"]={"bytes":2142,"sha256":"2db0eb85d2be8d70b2d601287e4e9161c32ae85381a2f8417a6d36d9c24b4437"}
    save()
    argv = [sys.executable, "-B", "tools/run_hia_unittest_gate.py", INPUT["test_selector"]]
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
   report["source_after"]=snapshot()
   report["source_unchanged"]=report["source_after"]==before
   require(report["source_unchanged"],"source slice changed")
  except BaseException as error:
   report.update(passed=False,after_error=type(error).__name__+": "+str(error))
 save()
print(json.dumps(report,sort_keys=True))
raise SystemExit(0 if report["passed"] else 1)

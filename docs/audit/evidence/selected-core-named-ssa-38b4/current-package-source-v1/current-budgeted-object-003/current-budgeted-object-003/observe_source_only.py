"""Bounded ordinary Python source authoring or source/data tests, never a product gate."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import signal
import stat
import subprocess
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "source"
CAP = 60
CLEANUP = 3
PRODUCTS = tuple("examples/hia_bootstrap/current_budgeted_word_" + name + ".hepta"
                 for name in ("frontend", "object", "linker"))
CHILD = r'''
import hashlib,importlib,json,os,pathlib,sys,time,traceback,unittest
root=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2]);phase=sys.argv[3]
sys.path.insert(0,str(root))
from hepta import hia_native_helpers as helpers
from hepta import hia_default_native_pin as pin
from hepta.hia_program import _VERIFIED_ADMISSION
def portable():
    return (pin.RELEASE_PIN is None and not helpers.native_helpers_scope_active()
            and _VERIFIED_ADMISSION.get() is None
            and not any(k.startswith('HEPTA_HIA_') for k in os.environ))
assert portable(), 'source attempt requires unselected portable authority'
record={'phase':phase,'portable_before':portable(),'target_executed':False,
        'native_product_gate':False,'executed_python_code_attested':False}
ok=False
try:
    if phase=='author':
        from hepta.hia_agent_assembly import assemble_program
        rows=[];record['normal_authors']=rows
        os.umask(0o022)
        for stem in ('frontend','object','linker'):
            name='tools.generate_hia_current_budgeted_word_'+stem
            module=importlib.import_module(name)
            assert module.SOURCE_PATH.is_relative_to(root)
            assert not module.SOURCE_PATH.exists(), 'ordinary output already exists'
            started=time.monotonic_ns();sys.argv=[name]
            module.main()
            raw=module.SOURCE_PATH.read_bytes()
            checked=assemble_program(raw)
            doc=checked.as_dict()
            blocks=[b for f in doc['functions'] for b in f['blocks']]
            operations=sum(len(b['ops']) for b in blocks)
            assert doc['schema']=='hepta.hia.program.v8'
            assert len(doc['functions'])<=128 and len(blocks)<=1536 and operations<=8192
            rows.append({'module':name,'path':str(module.SOURCE_PATH.relative_to(root)),
                'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
                'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest(),
                'functions':len(doc['functions']),'blocks':len(blocks),'operations':operations,
                'elapsed_ns':time.monotonic_ns()-started})
        ok=len(rows)==3
    else:
        assert phase=='controls'
        sys.path.insert(0,str(root/'tests'))
        suite=unittest.defaultTestLoader.loadTestsFromName('test_hia_current_budgeted_word_profile.CurrentBudgetedWordTests.test_frontend_and_linker_preserve_other_complete_functions')
        result=unittest.TextTestRunner(verbosity=2).run(suite)
        record.update({'testsRun':result.testsRun,'failures':len(result.failures),
                       'errors':len(result.errors),'skipped':len(result.skipped)})
        ok=result.wasSuccessful() and result.testsRun==1 and not result.skipped
except BaseException as error:
    record['exception']={'type':type(error).__name__,'message':str(error),'traceback':traceback.format_exc()}
    traceback.print_exc()
finally:
    loaded=[];errors=[]
    for name,module in sorted(sys.modules.items()):
        file=getattr(module,'__file__',None)
        if file:
            p=pathlib.Path(file)
            if p.is_relative_to(root):
                try:
                    raw=p.read_bytes()
                    loaded.append({'module':name,'path':str(p.relative_to(root)),
                        'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()})
                except BaseException as error:
                    errors.append({'module':name,'type':type(error).__name__,'message':str(error)})
    record.update({'loaded_source_files':loaded,'loaded_read_errors':errors,'portable_after':portable()})
    ok=ok and portable() and not errors
    record['success']=ok
    (out/'CHILD_RESULT.json').write_text(json.dumps(record,indent=2)+'\n')
sys.exit(0 if ok else 1)
'''


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def stamp(value):
    return [value.st_dev, value.st_ino, value.st_mode, value.st_nlink,
            value.st_uid, value.st_gid, value.st_size, value.st_mtime_ns, value.st_ctime_ns]


def capture(path):
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        raise ValueError("not a single regular source file")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        opened = os.fstat(fd)
        if stamp(opened) != stamp(before):
            raise ValueError("source changed before open")
        parts = []
        while True:
            part = os.read(fd, 1 << 16)
            if not part:
                break
            parts.append(part)
        after = os.fstat(fd)
    finally:
        os.close(fd)
    if stamp(before) != stamp(after) or stamp(after) != stamp(path.lstat()):
        raise ValueError("source changed during read")
    raw = b"".join(parts)
    return {**pin(raw), "physical": stamp(after)}


def snapshot():
    files, errors = {}, {}
    def error(value):
        errors[str(value.filename)] = {"type": type(value).__name__, "message": str(value)}
    for directory, dirs, names in os.walk(SOURCE, topdown=True, onerror=error, followlinks=False):
        dirs.sort()
        for name in list(dirs):
            path = Path(directory) / name
            try:
                if not stat.S_ISDIR(path.lstat().st_mode):
                    raise ValueError("source directory is not a real directory")
            except BaseException as exc:
                errors[str(path.relative_to(SOURCE))] = {"type": type(exc).__name__, "message": str(exc)}
                dirs.remove(name)
        for name in sorted(names):
            path = Path(directory) / name
            relative = str(path.relative_to(SOURCE))
            try:
                files[relative] = capture(path)
            except BaseException as exc:
                errors[relative] = {"type": type(exc).__name__, "message": str(exc)}
    return {"files": dict(sorted(files.items())), "errors": errors}


def group_exists(pid):
    try:
        os.killpg(pid, 0)
    except ProcessLookupError:
        return False
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("author", "controls"))
    args = parser.parse_args()
    out = ROOT / (args.phase + "-attempt001")
    out.mkdir(mode=0o700)
    before = snapshot()
    (out / "BEFORE.json").write_text(json.dumps(before, indent=2) + "\n")
    row = {"schema": "hepta.current-budgeted-word-source-attempt.v1", "phase": args.phase,
           "budget_seconds": CAP, "term_seconds": CLEANUP, "kill_seconds": CLEANUP,
           "target_execution_requested": False, "product_gate": False}
    process = None
    started = time.monotonic_ns()
    try:
        row["observer_before"] = capture(Path(__file__).resolve())
        if before["errors"]:
            raise ValueError("initial source observation failed")
        if args.phase == "author" and any(p in before["files"] for p in PRODUCTS):
            raise ValueError("normal author outputs already exist")
        env = {k: v for k, v in os.environ.items() if not k.startswith("HEPTA_HIA_")}
        argv = [sys.executable, "-I", "-S", "-B", "-c", CHILD, str(SOURCE), str(out), args.phase]
        row["argv"] = argv
        with (out / "stdout").open("xb") as stdout, (out / "stderr").open("xb") as stderr:
            process = subprocess.Popen(argv, cwd=str(SOURCE), env=env, stdin=subprocess.DEVNULL,
                                       stdout=stdout, stderr=stderr, start_new_session=True)
            row["pid"] = process.pid
            try:
                row["returncode"] = process.wait(timeout=CAP)
                row["timed_out"] = False
            except subprocess.TimeoutExpired:
                row["timed_out"] = True
            row["group_present_after_wait"] = group_exists(process.pid)
    except BaseException as error:
        row["exception"] = {"type": type(error).__name__, "message": str(error), "traceback": traceback.format_exc()}
    finally:
        if process is not None:
            try:
                if group_exists(process.pid):
                    try:
                        os.killpg(process.pid, signal.SIGTERM)
                    except ProcessLookupError:
                        pass
                    try:
                        process.wait(timeout=CLEANUP)
                    except subprocess.TimeoutExpired:
                        try:
                            os.killpg(process.pid, signal.SIGKILL)
                        except ProcessLookupError:
                            pass
                        try:
                            process.wait(timeout=CLEANUP)
                        except subprocess.TimeoutExpired:
                            row["cleanup_timeout"] = True
                row["returncode"] = process.poll()
                row["root_reaped"] = process.returncode is not None
                row["group_absent_after_cleanup"] = not group_exists(process.pid)
                try:
                    row["wait_after_reap"] = list(os.waitpid(-process.pid, os.WNOHANG))
                    row["echild_after_reap"] = False
                except ChildProcessError:
                    row["echild_after_reap"] = True
            except BaseException as error:
                row["cleanup_exception"] = {"type": type(error).__name__, "message": str(error)}
        row["elapsed_ns"] = time.monotonic_ns() - started
        after = snapshot()
        try:
            (out / "AFTER.json").write_text(json.dumps(after, indent=2) + "\n")
        except BaseException as error:
            row.setdefault("evidence_write_errors", {})["AFTER.json"] = {"type": type(error).__name__, "message": str(error)}
        old, new = before["files"], after["files"]
        row["changed"] = sorted(p for p in old if p in new and old[p] != new[p])
        row["added"] = sorted(set(new) - set(old))
        row["removed"] = sorted(set(old) - set(new))
        row["source_relation_preserved"] = (not before["errors"] and not after["errors"]
            and not row["changed"] and not row["removed"]
            and (row["added"] == sorted(PRODUCTS) if args.phase == "author" else not row["added"]))
        try:
            row["observer_after"] = capture(Path(__file__).resolve())
            row["observer_unchanged"] = row.get("observer_before") == row["observer_after"]
        except BaseException as error:
            row["observer_unchanged"] = False
            row["observer_after_error"] = {"type": type(error).__name__, "message": str(error)}
        for name in ("stdout", "stderr", "CHILD_RESULT.json", "BEFORE.json", "AFTER.json"):
            try:
                row[name] = pin((out / name).read_bytes())
            except BaseException as error:
                row.setdefault("readback_errors", {})[name] = {"type": type(error).__name__, "message": str(error)}
        row["success"] = (row.get("returncode") == 0 and not row.get("timed_out", True)
            and "exception" not in row and "cleanup_exception" not in row
            and not row.get("readback_errors") and not row.get("evidence_write_errors")
            and not row.get("group_present_after_wait", True) and row.get("root_reaped", False)
            and row.get("group_absent_after_cleanup", False) and row.get("echild_after_reap", False)
            and row["source_relation_preserved"] and row["observer_unchanged"])
        try:
            (out / "RESULT.json").write_text(json.dumps(row, indent=2) + "\n")
        except BaseException as error:
            row["success"] = False
            row["result_write_error"] = {"type": type(error).__name__, "message": str(error)}
            print(json.dumps({"unwritten_result": row}))
    print(json.dumps({k: row.get(k) for k in ("phase", "success", "returncode", "timed_out", "elapsed_ns", "source_relation_preserved")}))
    return 0 if row["success"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

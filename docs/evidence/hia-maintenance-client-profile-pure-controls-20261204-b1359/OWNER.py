"""Execute only the two captured pure-control source objects, without files or children."""
import hashlib
import io
import json
import os
import resource
import signal
import sys
import time
import traceback
import types
import unittest

def git_blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()

def no_children():
    try:
        os.waitpid(-1, os.WNOHANG)
    except ChildProcessError:
        return True
    raise RuntimeError("unexpected owned child")

def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate input key")
        result[key] = value
    return result

def timed_out(_signum, _frame):
    raise TimeoutError("original 120-second pure-control deadline")

started = time.monotonic_ns()
signal.signal(signal.SIGALRM, timed_out)
signal.alarm(120)
report = {"schema": "hepta.maintenance-client-profile-pure-controls.v1",
          "passed": False, "model_requests": 0, "native_client_processes": 0,
          "filesystem_writes": 0, "credential_observations": 0,
          "source_only_controls": True, "work_budget_ns": 120000000000,
          "outer_cleanup_budget_ns": 3000000000}
output = io.StringIO()
try:
    raw = sys.stdin.buffer.read((1 << 20) + 1)
    if not 0 < len(raw) <= 1 << 20:
        raise ValueError("input bound")
    payload = json.loads(raw, object_pairs_hook=unique)
    if set(payload) != {"schema", "profile", "tests"} or payload["schema"] != "hepta.client-profile-control-input.v1":
        raise ValueError("input shape")
    report["input"] = {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
                       "git_blob": git_blob(raw)}
    report["no_children_before"] = no_children()
    package = types.ModuleType("tools")
    package.__path__ = []
    sys.modules["tools"] = package
    sources = {}
    for key, module_name in (("profile", "tools.hia_maintenance_client_profile"),
                             ("tests", "frozen_client_profile_controls")):
        row = payload[key]
        source = row["content"].encode("utf-8")
        if set(row) != {"content", "git_blob", "bytes"} or len(source) != row["bytes"] or git_blob(source) != row["git_blob"]:
            raise ValueError("complete captured source differs: " + key)
        module = types.ModuleType(module_name)
        module.__file__ = "<captured-git-blob:" + row["git_blob"] + ">"
        module.__package__ = "tools" if key == "profile" else ""
        sys.modules[module_name] = module
        exec(compile(source, module.__file__, "exec"), module.__dict__)
        if key == "profile":
            package.hia_maintenance_client_profile = module
        sources[key] = {"bytes": len(source), "sha256": hashlib.sha256(source).hexdigest(),
                        "git_blob": row["git_blob"]}
    suite = unittest.defaultTestLoader.loadTestsFromModule(sys.modules["frozen_client_profile_controls"])
    result = unittest.TextTestRunner(stream=output, verbosity=2).run(suite)
    report["sources"] = sources
    report["tests_run"] = result.testsRun
    report["failures"] = len(result.failures)
    report["errors"] = len(result.errors)
    report["skipped"] = len(result.skipped)
    report["no_children_after"] = no_children()
    report["passed"] = result.wasSuccessful() and result.testsRun == 19 and not result.skipped
except BaseException as error:
    report["error"] = {"type": type(error).__name__, "message": str(error),
                       "traceback": traceback.format_exc()}
finally:
    signal.alarm(0)
    report["original_unittest_output"] = output.getvalue()
    report["wall_ns"] = str(time.monotonic_ns() - started)
    usage = resource.getrusage(resource.RUSAGE_SELF)
    report["self_cpu_seconds"] = {"user": usage.ru_utime, "system": usage.ru_stime}
    report["platform"] = {"system": os.uname().sysname, "machine": os.uname().machine,
                           "python_version": sys.version.split()[0]}
    encoded = (json.dumps(report, sort_keys=True, indent=2, ensure_ascii=True, allow_nan=False) + "\n").encode()
    if len(encoded) > 128 << 10:
        raise RuntimeError("control output bound")
    sys.stdout.buffer.write(encoded)
    sys.stdout.buffer.flush()
sys.exit(0 if report["passed"] else 1)

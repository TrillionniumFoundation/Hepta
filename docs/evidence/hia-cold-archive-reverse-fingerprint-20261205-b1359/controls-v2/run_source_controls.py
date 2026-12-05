"""Pinned source-driven A5 controls only; no assembler, native or provider dispatch."""
import base64
from hashlib import sha1, sha256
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

START = time.monotonic_ns()
resource.setrlimit(resource.RLIMIT_AS, (268435456, 268435456))
resource.setrlimit(resource.RLIMIT_CPU, (120, 120))
def timeout(*unused):
    raise TimeoutError("fixed pure-control 120-second deadline")
signal.signal(signal.SIGALRM, timeout)
signal.alarm(120)

def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest(),
            "git_blob": sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}

def require(ok, message):
    if not ok:
        raise ValueError(message)

def encoded(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                       allow_nan=False) + "\n").encode()

def pairs(rows):
    out = {}
    for k, v in rows:
        require(k not in out, "duplicate request JSON")
        out[k] = v
    return out

report = {"schema": "hepta.archive-reverse-fingerprint-source-controls.v1",
          "passed": False, "started_ns": START, "work_limit_seconds": 120,
          "cleanup_limit_seconds": 3, "address_space_bytes": 268435456,
          "native_executions": 0, "provider_calls": 0, "file_writes": 0,
          "whole_native_cold_qualified": False}
code = 1
try:
    original = sys.stdin.buffer.read(1048577)
    require(0 < len(original) <= 1048576, "bounded complete source request")
    request = json.loads(original, object_pairs_hook=pairs,
                         parse_constant=lambda x: (_ for _ in ()).throw(ValueError("nonfinite")))
    intent = request["intent"]
    require(intent["identity"] == "hia-a5-reverse-fingerprint-source-controls-20261205-b1359-v2",
            "fixed independent pure-control identity")
    args = open("/proc/self/cmdline", "rb").read(1048576).split(b"\0")
    require(args.count(b"-c") == 1, "actual original source argv")
    actual = args[args.index(b"-c") + 1]
    require(pin(actual) == intent["harness"], "complete actual harness source")
    sources = {path: text.encode() for path, text in request["sources"].items()}
    require(set(sources) == set(intent["sources"]), "complete fixed source inventory")
    for path, raw in sources.items():
        require(pin(raw) == intent["sources"][path], "complete actual source " + path)
    report["intent"] = intent
    report["original_request_sha256"] = sha256(original).hexdigest()
    report["source_before"] = {p: pin(raw) for p, raw in sources.items()}
    package = types.ModuleType("tools")
    package.__path__ = []
    sys.modules["tools"] = package
    order = [
        "hia_cold_codec_loops", "hia_cold_archive_payload", "hia_cold_archive_lz_word",
        "hia_cold_archive_validated_backref", "hia_cold_archive_reverse_fingerprint",
        "hia_cold_archive_payload_readback",
    ]
    for name in order:
        path = "tools/" + name + ".py"
        module = types.ModuleType("tools." + name)
        module.__file__ = "/pinned-pure-source/" + path
        sys.modules[module.__name__] = module
        setattr(package, name, module)
        exec(compile(sources[path], module.__file__, "exec"), module.__dict__)
    test_path = "tests/test_hia_cold_archive_reverse_fingerprint.py"
    tests = types.ModuleType("actual_reverse_fingerprint_controls")
    tests.__file__ = "/pinned-pure-source/" + test_path
    exec(compile(sources[test_path], tests.__file__, "exec"), tests.__dict__)
    tests.SOURCE_INPUTS = sources
    observed = []
    class Recording(unittest.TextTestResult):
        def addSuccess(self, test):
            observed.append({"name": test.id(), "outcome": "PASS"})
            super().addSuccess(test)
        def addFailure(self, test, error):
            observed.append({"name": test.id(), "outcome": "FAIL"})
            super().addFailure(test, error)
        def addError(self, test, error):
            observed.append({"name": test.id(), "outcome": "ERROR"})
            super().addError(test, error)
        def addSkip(self, test, reason):
            observed.append({"name": test.id(), "outcome": "SKIP", "reason": reason})
            super().addSkip(test, reason)
    def run(suite):
        observed.clear()
        stream = io.StringIO()
        beginning = time.monotonic_ns()
        result = unittest.TextTestRunner(stream=stream, verbosity=2, resultclass=Recording).run(suite)
        end = time.monotonic_ns()
        return {"tests": result.testsRun, "failures": len(result.failures),
                "errors": len(result.errors), "skips": len(result.skipped),
                "expected_failures": len(result.expectedFailures),
                "unexpected_successes": len(result.unexpectedSuccesses),
                "successful": result.wasSuccessful(), "started_ns": beginning,
                "ended_ns": end, "elapsed_ns": end - beginning,
                "observed_cases": list(observed), "complete_stderr": stream.getvalue()}
    old_raw = request["preserved_original_result"].encode()
    require(pin(old_raw)["git_blob"] == "4561965e7ac84ca6ee87145acbd9fb0e6ec0de5b",
            "complete first original failure retained")
    old_report = json.loads(old_raw, object_pairs_hook=pairs)
    old = old_report["original_unmodified_f4_counterexample"]
    require(old["tests"] == 1 and old["failures"] == 1 and old["errors"] == 0
            and old["skips"] == 0 and "(2, 2) != (2, 1)" in old["complete_stderr"],
            "exact already observed original counterexample")
    require(old_report["passed"] is False
            and old_report["candidate_controls"]["errors"] == 13,
            "first candidate memory failure retained, not relabelled")
    report["preserved_original_result"] = pin(old_raw)
    report["original_counterexample_reexecuted"] = False
    new = run(unittest.defaultTestLoader.loadTestsFromTestCase(tests.ArchiveReverseFingerprintControls))
    report["candidate_controls"] = new
    require(new["tests"] == 19 and new["successful"] and new["skips"] == 0,
            "complete finite candidate controls")
    report["actual_policies"] = {
        "original": pin(tests.ArchiveReverseFingerprintControls.before.encode()),
        "candidate": pin(tests.ArchiveReverseFingerprintControls.after.encode()),
    }
    report["source_after"] = {p: pin(raw) for p, raw in sources.items()}
    require(report["source_before"] == report["source_after"], "all source bytes stable")
    report["passed"] = True
    code = 0
except BaseException as error:
    report["error"] = {"type": type(error).__name__, "message": str(error),
                       "complete_traceback": traceback.format_exc()}
finally:
    report["ended_ns"] = time.monotonic_ns()
    report["elapsed_ns"] = report["ended_ns"] - START
    u = resource.getrusage(resource.RUSAGE_SELF)
    report["usage"] = {"user_s": u.ru_utime, "system_s": u.ru_stime, "maxrss_kib": u.ru_maxrss}
    report["self_endpoint_excludes_final_serialization_and_exit"] = True
    raw = encoded(report)
    print("PURE_CONTROLS_RESULT " + base64.b64encode(raw).decode(), flush=True)
signal.alarm(0)
raise SystemExit(code)

"""Read and exercise the exact workflow digest assertions; no author/native call."""
from hashlib import sha1, sha256
import importlib.util
import io
import json
from pathlib import Path
import resource
import signal
import sys
import time
import unittest

ROOT = Path(__file__).resolve().parent
EXPECTED = {
    "workflow-before.yml": {
        "bytes": 26734,
        "sha256": "4f78a2e31df6d849ada443cc17dadf82be82100341cb3f5d3dd59fa28e23c5b2",
        "git_blob": "9de81daba36664dab45f799257a909839b34c97c"
    },
    "workflow-after.yml": {
        "bytes": 26794,
        "sha256": "16ec315bc6b48b9ebe36deb47181c8692d4d4d736089196fb9d28de3292a98ff",
        "git_blob": "8231b2cff05815091c03c309af9e14e0456afe22"
    },
    "test_hia_archive_source_author_guard.py": {
        "bytes": 4054,
        "sha256": "5429530f8a251a3aba4c2595ca3738ff27b8cc388efefceac3c4eb6411ca9903",
        "git_blob": "b3c775bc2fcc3316493a88b6fe2ee7fba33cb95c"
    }
}
def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest(),
            "git_blob": sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}
def run(case, names):
    stream = io.StringIO()
    suite = unittest.TestSuite(case(name) for name in names)
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    return {"tests": result.testsRun, "failures": len(result.failures),
            "errors": len(result.errors), "skips": len(result.skipped),
            "successful": result.wasSuccessful(), "complete_stderr": stream.getvalue()}
def main():
    started = time.monotonic_ns()
    resource.setrlimit(resource.RLIMIT_AS, (268435456, 268435456))
    resource.setrlimit(resource.RLIMIT_CPU, (120, 120))
    signal.alarm(120)
    before = {name: pin((ROOT / name).read_bytes()) for name in EXPECTED}
    if before != EXPECTED:
        raise ValueError("complete frozen source input pins")
    spec = importlib.util.spec_from_file_location("actual_author_guards",
        ROOT / "test_hia_archive_source_author_guard.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.ArchiveSourceAuthorGuardControls
    class OriginalA5(base):
        raw_source = (ROOT / "workflow-before.yml").read_bytes()
    class CorrectedA5(base):
        raw_source = (ROOT / "workflow-after.yml").read_bytes()
    original = run(OriginalA5, ["test_actual_changed_archive_is_required_and_accepted"])
    corrected = run(CorrectedA5, unittest.defaultTestLoader.getTestCaseNames(CorrectedA5))
    after = {name: pin((ROOT / name).read_bytes()) for name in EXPECTED}
    report = {"schema": "hepta.a5-author-postcondition-control.v1",
        "source_before": before, "source_after": after,
        "original_failed_run": 47480084330, "original_failed_job": 145548688915,
        "original_unchanged_guard": original, "corrected_guard": corrected,
        "started_ns": started, "ended_ns": time.monotonic_ns(),
        "self_endpoint_excludes_final_serialization_and_exit": True,
        "native_executions": 0, "normal_author_executions": 0, "model_calls": 0,
        "whole_cold_qualified": False, "work_limit_seconds": 120,
        "address_space_bytes": 268435456}
    report["passed"] = (before == after and original["tests"] == 1
        and original["failures"] == 1 and original["errors"] == 0
        and corrected["tests"] == 4 and corrected["successful"]
        and corrected["skips"] == 0)
    raw = json.dumps(report, sort_keys=True, indent=2) + "\n"
    (ROOT / "RESULT.json").write_text(raw, encoding="utf-8")
    sys.stdout.write(raw)
    return 0 if report["passed"] else 1
if __name__ == "__main__":
    raise SystemExit(main())

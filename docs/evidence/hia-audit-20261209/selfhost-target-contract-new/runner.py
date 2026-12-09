import ast
from contextlib import ExitStack
import ctypes
import difflib
from hashlib import sha1, sha256
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

payload = json.loads(sys.stdin.read())
source = Path(sys.argv[1]).resolve(strict=True)
root = Path(tempfile.mkdtemp(prefix="hia-a64-contract-new-candidate-20261209-", dir="/var/tmp"))
evidence = root / "evidence"
evidence.mkdir(mode=0o700)
candidate = root / "candidate"
candidate.mkdir(mode=0o700)
def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}
def blob(raw):
    return sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()
def write(name, raw):
    path = root / name
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(raw)
    path.chmod(0o600)
    return path
def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
write("runner.py", payload["runner"].encode())
write("evidence/MANIFEST_SUCCESSOR_READONLY_DESIGN.json", encoded(payload["manifest_design"]))
before = {}
for name, expected in payload["expected_git_blobs"].items():
    raw = (source / name).read_bytes()
    if blob(raw) != expected:
        raise ValueError("selected original source differs from exact457 Git blob: " + name)
    before[name] = raw
    write("original-inputs/" + name, raw)
test_name = "tests/test_hia_program_selfhost_target_contract.py"
test_raw = payload["test_source"].encode("utf-8")
tree = ast.parse(test_raw, filename=test_name)
groups = [n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "SelfhostTargetContractTests"]
if len(groups) != 1:
    raise ValueError("test group differs")
methods = [n.name for n in groups[0].body if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")]
if len(methods) != 9 or len(set(methods)) != 9:
    raise ValueError("complete nine-method inventory differs")
test_path = write("candidate/" + test_name, test_raw)
workflow_name = ".github/workflows/hia-core.yml"
workflow = before[workflow_name]
anchor = b"              'tests.test_hia_program_selfhost.SelfhostBuildSourceTests',\n"
addition = b"              'tests.test_hia_program_selfhost_target_contract',\n"
if workflow.count(anchor) != 1 or addition in workflow:
    raise ValueError("original workflow registration boundary differs")
changed_workflow = workflow.replace(anchor, anchor + addition, 1)
if changed_workflow.replace(addition, b"", 1) != workflow:
    raise ValueError("complete workflow inverse differs")
write("candidate/" + workflow_name, changed_workflow)
patch_text = "".join(difflib.unified_diff(
    workflow.decode("utf-8").splitlines(True), changed_workflow.decode("utf-8").splitlines(True),
    fromfile="a/" + workflow_name, tofile="b/" + workflow_name))
patch_text += "".join(difflib.unified_diff(
    [], test_raw.decode("utf-8").splitlines(True),
    fromfile="/dev/null", tofile="b/" + test_name))
write("candidate.patch", patch_text.encode("utf-8"))
print(json.dumps({"event": "pure_contract_candidate_created", "root": str(root),
                  "test": pin(test_raw), "workflow": pin(changed_workflow)}), flush=True)

for key in tuple(os.environ):
    if key.startswith("HEPTA_HIA_"):
        del os.environ[key]
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
sys.dont_write_bytecode = True
sys.path.insert(0, str(source))
forbidden_events = []
def audit(event, args):
    if event in {"subprocess.Popen", "os.exec", "os.posix_spawn",
                 "os.system", "os.fork", "os.forkpty", "ctypes.dlopen"}:
        forbidden_events.append(event)
        raise AssertionError("pure contract runner forbids " + event)
sys.addaudithook(audit)
started = time.monotonic_ns()
guards = []
with ExitStack() as stack:
    for owner, name in ((subprocess, "Popen"), (ctypes, "CDLL")):
        guards.append(stack.enter_context(patch.object(
            owner, name, side_effect=AssertionError("forbidden execution in pure contract runner"))))
    if hasattr(os, "memfd_create"):
        guards.append(stack.enter_context(patch.object(
            os, "memfd_create", side_effect=AssertionError("no executable memfd in pure contract runner"))))
    spec = importlib.util.spec_from_file_location(
        "hia_audit_new_selfhost_target_contract", test_path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    if module.native.__file__ != str(source / "hepta/hia_program_selfhost.py"):
        raise ValueError("production import escaped fixed source")
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(module.SelfhostTargetContractTests)
    identities = [test.id() for test in suite]
    if suite.countTestCases() != 9:
        raise ValueError("loaded method inventory differs")
    before_fds = set(os.listdir("/proc/self/fd"))
    log_path = evidence / "new-nine-contract-controls.log"
    with log_path.open("x") as stream:
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    after_fds = set(os.listdir("/proc/self/fd"))
    for guard in guards:
        guard.assert_not_called()
elapsed = (time.monotonic_ns() - started) / 1_000_000_000
after = {name: (source / name).read_bytes() for name in before}
if after != before:
    raise ValueError("original production/test/workflow sources changed")
if forbidden_events or before_fds != after_fds:
    raise ValueError("pure source control execution/descriptor boundary differs")
passed = (result.wasSuccessful() and result.testsRun == 9 and not result.skipped
          and not result.expectedFailures and not result.unexpectedSuccesses)
report = {
    "schema": "hepta.audit.selfhost-target-contract-new-candidate.v1",
    "status": "PASS" if passed else "FAIL",
    "source_commit_basis": payload["source_commit"],
    "source_root": str(source),
    "source_root_whole_clean_claimed": False,
    "source_root_known_separate_change": "normal prepare generated docs/HIA_SELFHOST_CORE_SUPPORT.json; not consumed by these fixtures",
    "root": str(root),
    "candidate": {test_name: pin(test_raw), workflow_name: pin(changed_workflow)},
    "original_inputs": {name: {**pin(raw), "git_blob": blob(raw)} for name, raw in before.items()},
    "production_and_original_test_and_workflow_unchanged": after == before,
    "workflow_exact_inverse_verified": True,
    "workflow_only_adds_new_module_after_preserved_original_source_class": True,
    "tests_run": result.testsRun, "loaded_test_ids": identities,
    "failures": len(result.failures), "errors": len(result.errors),
    "skips": len(result.skipped), "expected_failures": len(result.expectedFailures),
    "unexpected_successes": len(result.unexpectedSuccesses),
    "elapsed_seconds": elapsed, "python": sys.version,
    "forbidden_execution_events": forbidden_events,
    "descriptor_sets_equal": before_fds == after_fds,
    "input_verifier_mocked": True, "executable_layout_inspection_mocked": True,
    "all_payloads_ascii_placeholders": True,
    "machine_code_produced": False, "compiler_executed": False,
    "generated_artifact_executed": False, "native_sealing_performed": False,
    "publication_performed": False, "a64_product_or_host_qualified": False,
    "old_local_candidate_recovered": False,
    "old_local_candidate_hash_reused_or_claimed": False,
    "scope": "NEW_SOURCE_CONTRACT_CONTROLS_ONLY",
    "log": pin(log_path.read_bytes()),
    "patch": pin((root / "candidate.patch").read_bytes()),
    "runner": pin((root / "runner.py").read_bytes()),
}
write("evidence/RESULT.json", encoded(report))
print(json.dumps({"event": "pure_contract_candidate_terminal", "root": str(root),
                  "status": report["status"], "tests": result.testsRun,
                  "failures": len(result.failures), "errors": len(result.errors),
                  "result": pin(encoded(report))}), flush=True)
if not passed:
    raise SystemExit(1)

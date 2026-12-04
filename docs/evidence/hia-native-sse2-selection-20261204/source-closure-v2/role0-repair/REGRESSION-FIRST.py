"""Bounded pure regression for the original CI's stale role-zero source/object policy."""
from pathlib import Path
from hashlib import sha256, sha1
from contextlib import redirect_stdout, redirect_stderr
from unittest.mock import patch
import ctypes, io, json, resource, sys, time, unittest
ROOT = Path(__file__).resolve().parents[2]
OUTPUT = Path(__file__).resolve().parent
resource.setrlimit(resource.RLIMIT_AS, (512 << 20, 512 << 20))
resource.setrlimit(resource.RLIMIT_CPU, (30, 30))
sys.path.insert(0, str(ROOT))
events = []
def prohibit(event, arguments):
    if event in {"subprocess.Popen", "os.system", "os.exec", "os.posix_spawn",
                 "os.fork", "os.forkpty", "ctypes.dlopen",
                 "socket.connect", "socket.connect_ex", "socket.getaddrinfo"}:
        events.append(event)
        raise RuntimeError("pure regression forbids native/child/network dispatch")
sys.addaudithook(prohibit)
def pin(path):
    raw = path.read_bytes()
    return {"path": str(path.relative_to(ROOT)), "bytes": len(raw),
            "sha256": sha256(raw).hexdigest(),
            "git_blob": sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}
def sources():
    paths = set()
    for folder in ("tools", "hepta", "tests"):
        paths.update((ROOT / folder).rglob("*.py"))
    paths.update((ROOT / "tools").glob("*.S"))
    paths.update((ROOT / "tools").glob("*.inc"))
    paths.update((ROOT / "examples").rglob("*.hepta"))
    paths.update((OUTPUT / "REGRESSION.py", OUTPUT / "ORIGINAL-POLICY.hepta"))
    return [pin(p) for p in sorted(paths)]
before = sources()
original = (OUTPUT / "ORIGINAL-POLICY.hepta").read_bytes()
assert sha1(b"blob " + str(len(original)).encode() + b"\0" + original).hexdigest() == "87d420eaf9aef3c9ed0825d827d27f50837ceb93"
current_path = ROOT / "examples/hia_bootstrap/source_core_edit_link.hepta"
assert pin(current_path)["git_blob"] == "e8298cdf78ecc0177eb2450121a6b5111ce218c0"
from tests import test_hia_native_simd_selector as controls
from hepta.hia_default_native_pin import RELEASE_PIN
assert RELEASE_PIN is None
test_name = "test_nominal_link_policy_requires_both_complete_current_hashes"
normal_read = Path.read_bytes
def original_read(path):
    return original if path == current_path else normal_read(path)
def run(label, use_original):
    controls.VMS.clear()
    controls.CALLS.clear()
    stdout, stderr = io.StringIO(), io.StringIO()
    start = time.monotonic_ns()
    suite = unittest.TestSuite([controls.NativeSelectorVMControls(test_name)])
    with redirect_stdout(stdout), redirect_stderr(stderr):
        if use_original:
            with patch.object(Path, "read_bytes", original_read):
                result = unittest.TextTestRunner(stream=stderr, verbosity=2).run(suite)
        else:
            result = unittest.TextTestRunner(stream=stderr, verbosity=2).run(suite)
    end = time.monotonic_ns()
    for suffix, raw in (("stdout", stdout.getvalue()), ("stderr", stderr.getvalue())):
        with (OUTPUT / (label + "." + suffix)).open("x", encoding="utf-8") as stream:
            stream.write(raw)
    return {"label": label, "tests": result.testsRun, "failures": len(result.failures),
            "errors": len(result.errors), "skipped": len(result.skipped),
            "was_successful": result.wasSuccessful(), "start_ns": start, "end_ns": end,
            "wall_ns": end - start, "calls": list(controls.CALLS),
            "stdout": stdout.getvalue(), "stderr": stderr.getvalue(),
            "original_fixture_substituted_for_only_template_read": use_original}
episodes = [run("before-original-role-zero-policy", True), run("after-current-role-zero-policy", False)]
after = sources()
first, second = episodes
record = {"schema": "hepta.hia.nominal-selector-role-zero-policy-regression.v1",
          "scope": "pure actual-source/Core-VM regression only",
          "original_regeneration_job_id": 145112495577,
          "original_ci_source_head": "1653b57c808afc73c4f641a6aa2d3f9031dde049",
          "old_template_git_blob": "87d420eaf9aef3c9ed0825d827d27f50837ceb93",
          "new_template_git_blob": "e8298cdf78ecc0177eb2450121a6b5111ce218c0",
          "new_bytes_only_eight_words_from_complete_actual_template_record": True,
          "episodes": episodes, "sources_before": before, "sources_after": after,
          "all_source_pins_equal": before == after, "blocked_operations": events,
          "limits": {"address_space_bytes": 512 << 20, "cpu_seconds": 30},
          "original_session_7341": "UNKNOWN; not accessed or replayed",
          "native_target_calls": 0, "provider_calls": 0,
          "selected_pipeline_qualified": False, "complete_economic_cost": None}
with (OUTPUT / "REGRESSION.json").open("x", encoding="utf-8") as stream:
    stream.write(json.dumps(record, indent=2, sort_keys=True) + "\n")
print(json.dumps({"before": {k:first[k] for k in ("tests","failures","errors","wall_ns")},
                  "after": {k:second[k] for k in ("tests","failures","errors","wall_ns")},
                  "source_pins": len(before), "all_source_pins_equal": before == after,
                  "native_target_calls": 0, "provider_calls": 0}))
assert first["tests"] == 1 and first["failures"] >= 2 and first["errors"] == 0 and not first["was_successful"]
assert "self.assertEqual(policy.call([bytearray(digest), 0, 0, kind], name="pin"), 1)" in first["stderr"]
assert second["tests"] == 1 and second["failures"] == 0 and second["errors"] == 0 and second["was_successful"]
assert before == after and not events

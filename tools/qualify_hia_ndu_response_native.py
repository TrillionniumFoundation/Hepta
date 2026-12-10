"""Construct the current rank engine from admitted native cold, then test r12.

This component gate leaves the source checkout and original cold gates intact.
The private package is a test installation layout, not a wheel/pip qualification.
All compilation and packing use actual HIA machine code; no saved engine is an
input. The original process owner bounds its construction/control child, including
cold admission and source readback. Parent receipt readback/publication remains
outside that child budget and is bounded by the separate workflow step.
"""
from __future__ import annotations

import argparse
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import traceback

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/qualify_hia_ndu_response_native.py"
TEST = "tests/test_hia_ndu_response_binding_types.py"
MODULE = "tests.test_hia_ndu_response_binding_types"
CONTRACT = "docs/HIA_NATIVE_NDU_RANK_BUILD.json"
TEST_METHODS = (
    "test_binding_digest_and_recommendation_error_order_remains_fixed",
    "test_generation_uses_exact_u64_json_integer_not_numeric_equality",
    "test_recommendation_missing_null_and_non_string_domains",
    "test_recommendation_requires_available_exact_false_candidate",
    "test_safety_declarations_require_present_exact_false_tags",
)
TEST_IDS = tuple(MODULE + ".NativeResponseExactTypeTests." + name for name in TEST_METHODS)
QUALIFICATION_SECONDS, CLEANUP_SECONDS, TEST_SECONDS = 180, 3, 60
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pin(raw):
    require(type(raw) is bytes, "complete immutable native response bytes required")
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def save(path, value):
    Path(path).write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")


class Sources:
    def __init__(self, root):
        from tools.export_hia_native_cold_bootstrap import Capture
        self.root, self.capture, self.raw = Path(root).absolute(), Capture(), {}
        require(self.root == self.root.resolve(strict=True), "response source root is redirected")

    def read(self, name):
        require(type(name) is str and name and not Path(name).is_absolute()
                and all(part not in ("", ".", "..") for part in name.split("/")),
                "response source path is not canonical")
        raw = self.capture.read(self.root / name)
        require(name not in self.raw or self.raw[name] == raw, "response source changed")
        self.raw[name] = raw
        return raw

    def verify(self):
        self.capture.verify()


def admitted_contract(sources):
    from hepta.hia_ndu_rank_native import CONTRACT_SHA256
    from tools.hia_ndu_rank_release import checked_contract
    raw = sources.read(CONTRACT)
    require(sha256(raw).hexdigest() == CONTRACT_SHA256, "complete current rank contract differs")
    contract = checked_contract(raw)
    require(len(contract["source_files"]) == 89, "complete rank source domain differs")
    for name, digest in contract["source_files"].items():
        require(sha256(sources.read(name)).hexdigest() == digest,
                "complete current rank source differs: " + name)
    return raw, contract


def construct_engine(sources, directory, compiler, compiler_raw, contract):
    """Native component construction; cold admission belongs to the caller."""
    from tools.qualify_hia_selfhost import compile_stage
    from tools.hia_ndu_rank_release import ROLE_SOURCES, ROLES, OWNER, frame
    from hepta.hia_ndu_rank_native import _Image, _Buffer
    require(pin(compiler_raw) == contract["current_construction"]["compiler"]
            and Path(compiler).read_bytes() == compiler_raw, "actual cold compiler differs")
    directory = Path(directory)
    directory.mkdir(mode=0o700)
    packers = ("ndu_rank_native_owner_packer", "ndu_rank_native_owner_error_packer",
               "ndu_rank_engine_packer")
    names = sorted(set(ROLE_SOURCES.values()) | set(OWNER)
                   | {"ndu_rank_native_owner_error"} | set(packers))
    require(len(names) == 28, "complete native response construction inventory differs")
    flats, calls, packed = {}, [], []
    expected_roles = {row["role"]: row for row in contract["rank_roles"]}
    for name in names:
        source = sources.read("examples/hia_bootstrap/" + name + ".hepta")
        path, receipt = compile_stage(directory, name, compiler, source)
        raw = path.read_bytes()
        require(pin(raw) == {"bytes": receipt["produced_bytes"],
                             "sha256": receipt["produced_sha256"]},
                "native compile artifact changed after its original receipt")
        flats[name] = raw
        calls.append({"name": name, "source": pin(source), "output": pin(raw), "receipt": receipt})
        save(directory / "compile-calls.json", calls)
    source = sources.read("examples/hia_bootstrap/ndu_rank_binding.hepta")
    path, receipt = compile_stage(directory, "r12-independent", compiler, source)
    require(path.read_bytes() == flats["ndu_rank_binding"], "independent r12 compilation differs")
    calls.append({"name": "r12-independent", "source": pin(source),
                  "output": pin(path.read_bytes()), "receipt": receipt})
    save(directory / "compile-calls.json", calls)

    def pack(name, magic, parts, expected, **options):
        request = frame(magic, parts, **options)
        (directory / (name + ".input.bin")).write_bytes(request)
        capacity = {"ndu_rank_native_owner_packer": 8 << 20,
                    "ndu_rank_native_owner_error_packer": 2 << 20,
                    "ndu_rank_engine_packer": (16 << 20) + 4096}[name]
        replies = []
        for attempt in range(2):
            incoming = ctypes.create_string_buffer(request)
            output, work = _Buffer(capacity, b"O"), _Buffer(65536, b"W")
            image = _Image(flats[name])
            try:
                returned = image.entry(incoming, len(request), output.address, output.size,
                                       work.address, work.size)
            finally:
                image.close()
            output.check()
            work.check()
            require(incoming.raw == request + b"\0", "native packer changed its input")
            require(type(returned) is int and 0 < returned == expected["bytes"] <= capacity,
                    "native packer did not return the complete current extent")
            entire = output.raw()
            raw = entire[:returned]
            require(pin(raw) == {key: expected[key] for key in ("bytes", "sha256")}
                    and entire[returned:] == bytes(capacity - returned),
                    "native packer changed complete output or unused bytes")
            (directory / (name + "-" + str(attempt) + ".bin")).write_bytes(raw)
            replies.append(raw)
            packed.append({"packer": name, "attempt": attempt, "image": pin(flats[name]),
                           "input": pin(request), "output": pin(raw), "return": returned,
                           "input_and_guards_unchanged": True, "unused_output_zero": True})
            save(directory / "pack-calls.json", packed)
        require(replies[0] == replies[1], "two native pack operations differ")
        return replies[0]

    roles = {role: flats[name] for role, name in ROLE_SOURCES.items()}
    roles["r17"] = pack("ndu_rank_native_owner_packer", b"HIANOP02",
        [flats[name] for name in OWNER], expected_roles["r17"], owner=True)
    roles["r19"] = pack("ndu_rank_native_owner_error_packer", b"HIAERR01",
        [flats["ndu_rank_native_owner_error"]], expected_roles["r19"])
    for role in ROLES:
        require(pin(roles[role]) == {key: expected_roles[role][key] for key in ("bytes", "sha256")},
                "complete current role differs: " + role)
        (directory / ("role-" + role + ".bin")).write_bytes(roles[role])
    engine = pack("ndu_rank_engine_packer", b"HIANEP02", [roles[name] for name in ROLES],
                  contract["products"]["engine"], engine=True)
    sources.verify()
    require(Path(compiler).read_bytes() == compiler_raw, "cold compiler changed during construction")
    return engine, {"compile_calls": len(calls), "pack_calls": len(packed),
        "complete_roles": [{"role": role, **pin(roles[role])} for role in ROLES],
        "engine": pin(engine), "independent_r12_compilations_equal": True,
        "independent_packs_equal": True}


CONTROL_RUNNER = r'''
import hashlib,json,pathlib,sys,types,unittest
package,test,result,cache=map(pathlib.Path,sys.argv[1:5])
expected=json.loads(sys.argv[5]); test_sha=sys.argv[6]
assert sys.flags.isolated and sys.dont_write_bytecode and sys.pycache_prefix==str(cache)
assert cache.is_dir() and not any(cache.iterdir()) and 'hepta' not in sys.modules
sys.path.insert(0,str(package))
raw=test.read_bytes();assert hashlib.sha256(raw).hexdigest()==test_sha
module=types.ModuleType('tests.test_hia_ndu_response_binding_types');module.__file__=str(test)
exec(compile(raw,str(test),'exec'),module.__dict__)
import hepta
assert pathlib.Path(hepta.__file__).resolve()==package/'hepta/__init__.py'
suite=unittest.defaultTestLoader.loadTestsFromModule(module)
def cases(value):
 for item in value:
  if isinstance(item,unittest.TestCase):yield item
  else:yield from cases(item)
assert [item.id() for item in cases(suite)]==expected
ran=unittest.TextTestRunner(verbosity=2).run(suite)
row={'ids':expected,'tests_run':ran.testsRun,'failures':len(ran.failures),'errors':len(ran.errors),
 'skips':len(ran.skipped),'expected_failures':len(ran.expectedFailures),
 'unexpected_successes':len(ran.unexpectedSuccesses),
 'test_source_unchanged':test.read_bytes()==raw,'import_cache_empty':not any(cache.iterdir())}
row['passed']=bool(ran.wasSuccessful() and ran.testsRun==5 and not any(row[n] for n in
 ('failures','errors','skips','expected_failures','unexpected_successes'))
 and row['test_source_unchanged'] and row['import_cache_empty'])
result.write_text(json.dumps(row,indent=2,sort_keys=True)+'\n')
raise SystemExit(0 if row['passed'] else 1)
'''


def validate_control_result(result):
    require(type(result) is dict and result.get("passed") is True
            and result.get("ids") == list(TEST_IDS)
            and type(result.get("tests_run")) is int and result["tests_run"] == 5
            and all(type(result.get(name)) is int and result[name] == 0 for name in
                    ("failures", "errors", "skips", "expected_failures", "unexpected_successes"))
            and result.get("test_source_unchanged") is True
            and result.get("import_cache_empty") is True,
            "complete current native response control result differs")


def exercise_engine(sources, output, engine, contract_raw):
    """Run unchanged controls in a private current component package layout."""
    from tools.export_hia_native_cold_bootstrap import Capture
    package = output / "component-package"
    package.mkdir(mode=0o700)
    rows = {name: raw for name, raw in sources.raw.items() if name.startswith("hepta/") and name.endswith(".py")}
    rows.update({"hepta/_data/" + name: raw for name, raw in sources.raw.items()
                 if name.startswith("hepta/") and name.endswith(".py")})
    contract = json.loads(contract_raw)
    rows.update({"hepta/_data/" + name: sources.read(name) for name in contract["source_files"]})
    rows["hepta/_data/" + CONTRACT] = contract_raw
    rows["hepta/_hia_ndu_rank_build.json"] = contract_raw
    rows["hepta/_hia_ndu_rank_engine.bin"] = engine
    held = Capture()
    for name, raw in rows.items():
        path = package / name
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write(raw)
        path.chmod(0o644)
        require(held.read(path) == raw, "private response component bytes differ")
    save(output / "component-members.json", {name: pin(raw) for name, raw in sorted(rows.items())})
    test = output / "response-controls.py"
    test_raw = sources.read(TEST)
    test.write_bytes(test_raw)
    held.read(test)
    cache = output / "control-import-cache"
    cache.mkdir(mode=0o700)
    target = output / "controls.json"
    argv = [sys.executable, "-I", "-B", "-X", "pycache_prefix=" + str(cache), "-c",
            CONTROL_RUNNER, str(package), str(test), str(target), str(cache),
            json.dumps(TEST_IDS), sha256(test_raw).hexdigest()]
    save(output / "control-intent.json", {"argv": argv, "timeout_seconds": TEST_SECONDS})
    try:
        with (output / "controls.stdout").open("xb") as stdout, (output / "controls.stderr").open("xb") as stderr:
            result = subprocess.run(argv, cwd=output, stdout=stdout, stderr=stderr,
                                    env={key: value for key, value in os.environ.items()
                                         if key not in ("PYTHONPATH", "PYTHONHOME")},
                                    timeout=TEST_SECONDS, check=False)
        require(result.returncode == 0, "current native response controls failed")
        observed = json.loads(target.read_bytes())
        validate_control_result(observed)
        return observed
    finally:
        require({p.relative_to(package).as_posix() for p in package.rglob("*") if p.is_file()} == set(rows),
                "private response package inventory changed")
        held.verify()
        sources.verify()


def captured_authors(sources):
    from tools.hia_component_input_custody import _git
    names = _git(ROOT, "ls-files", "-z").split(b"\0")
    selected = sorted(name.decode("ascii") for name in names
                      if name.endswith(b".py") and name.startswith((b"hepta/", b"tools/")))
    require(SELF in selected and selected, "response gate is not tracked in its source tree")
    for name in (*selected, TEST):
        sources.read(name)
    return selected


def child(cold_path, output):
    from tools.hia_cold_compiler import read_cold_build_inputs
    from tools.hia_component_input_custody import verify_component_custody
    from tools.qualify_hia_selfhost import release_compiler_calls
    sources, cold, complete, terminal = Sources(ROOT), None, False, False
    report = {"schema": "hepta.hia.current-native-response-component.v1", "passed": False,
              "whole_native_delivery_qualified": False, "pip_or_wheel_installation_qualified": False}
    try:
        captured_authors(sources)
        contract_raw, contract = admitted_contract(sources)
        cold = read_cold_build_inputs(cold_path)
        require(cold.native, "this current native response gate requires its original native cold domain")
        custody = cold.capture_custody(sources.raw, root=ROOT)
        save(output / "source-custody.json", custody)
        with release_compiler_calls(cold.report_bytes):
            engine, report["construction"] = construct_engine(
                sources, output / "construction", cold.compiler, cold.compiler_bytes, contract)
        report["controls"] = exercise_engine(sources, output, engine, contract_raw)
        verify_component_custody(custody, cold.compiler_bytes, cold.report_bytes,
                                 cold.sources, sources.raw, root=ROOT)
        report.update(source_head=custody["source_head"], source_tree=custody["source_tree"],
                      contract=pin(contract_raw), cold_report=pin(cold.report_bytes),
                      matching_current_native_cold=True, private_component_layout_only=True)
        complete = True
    except BaseException:
        report["error"] = traceback.format_exc()
        raise
    finally:
        try:
            sources.verify()
            if cold is not None:
                cold.unchanged()
            require(not any(Path(sys.pycache_prefix).iterdir()), "native response import cache changed")
            terminal = True
        except BaseException:
            report["terminal_error"] = traceback.format_exc()
            raise
        finally:
            report["passed"] = complete and terminal
            report["physical_sources"] = sources.capture.rows
            save(output / "component.json", report)


def validate_owner(owner):
    require(type(owner) is dict and owner.get("status") == "OWNED_PROCESS_COMPLETED"
            and type(owner.get("returncode")) is int and owner["returncode"] == 0
            and type(owner.get("supervisor_returncode")) is int
            and owner["supervisor_returncode"] == 0
            and owner.get("timed_out") is False and owner.get("exit_observed_before_deadline") is True
            and owner.get("event_overflow") is False and type(owner.get("events")) is list
            and all(type(event) is dict and event.get("kind") != "owned_child_sigkill"
                    for event in owner["events"])
            and owner.get("cleanup", {}).get("complete") is True
            and owner["cleanup"].get("observed_echild") is True
            and owner["cleanup"].get("leader_reaped") is True
            and owner["cleanup"].get("deadline_exceeded") is False
            and owner["cleanup"].get("errors") == []
            and owner["cleanup"].get("remaining_direct_children") == [],
            "native response owner did not confirm complete bounded execution and cleanup")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cold-report", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--child", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    output = args.output.absolute()
    require(not output.is_relative_to(ROOT) and output.parent == output.parent.resolve(strict=True),
            "response evidence requires a separate physical output parent")
    if args.child:
        require(sys.flags.isolated and sys.dont_write_bytecode and sys.pycache_prefix
                and not any(Path(sys.pycache_prefix).iterdir()), "fresh isolated native response child required")
        child(args.cold_report.absolute(), output)
        return 0
    from tools.hia_selfhost_process_owner import run_owned
    output.mkdir(mode=0o700)
    cache = output / "import-cache"
    cache.mkdir(mode=0o700)
    own = Path(__file__).read_bytes()
    argv = [sys.executable, "-I", "-B", "-X", "pycache_prefix=" + str(cache),
            str(Path(__file__).resolve()), "--child", "--cold-report", str(args.cold_report.absolute()),
            "--output", str(output)]
    report = {"schema": "hepta.hia.current-native-response-owned-gate.v1", "passed": False,
              "qualification_seconds": QUALIFICATION_SECONDS, "cleanup_seconds": CLEANUP_SECONDS,
              "qualification_scope": "isolated construction/control child; parent receipt publication excluded",
              "whole_native_delivery_qualified": False, "pip_or_wheel_installation_qualified": False}
    try:
        owner = run_owned(argv, cwd=ROOT,
            env={key: value for key, value in os.environ.items() if key not in ("PYTHONPATH", "PYTHONHOME")},
            stdout_path=output / "stdout.raw", stderr_path=output / "stderr.raw",
            receipt_path=output / "OWNER.json", qualification_seconds=QUALIFICATION_SECONDS,
            cleanup_seconds=CLEANUP_SECONDS)
        report["owner"] = owner
        validate_owner(owner)
        component = json.loads((output / "component.json").read_bytes())
        require(component.get("passed") is True, "current native response component did not pass")
        validate_control_result(component["controls"])
        require(Path(__file__).read_bytes() == own and not any(cache.iterdir()),
                "native response gate source or cache changed")
        report.update(passed=True, component=pin((output / "component.json").read_bytes()),
                      source_head=component["source_head"], source_tree=component["source_tree"],
                      original_test_count=5)
    except BaseException:
        report["error"] = traceback.format_exc()
        raise
    finally:
        save(output / "report.json", report)
    print(json.dumps(report, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

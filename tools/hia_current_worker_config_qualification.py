"""Consume an actual current native installation with the unchanged full37 driver.

This is a new public custody wrapper. The restored 12,684-byte qualifier keeps
its complete 24 mode1 and 13 mode2 cases, per-case 120/125-second limits,
67,108,865-byte inputs, native query and three-exec observation. Its dedicated
original process owner remains 180/+3 with a whole570 envelope. It does not
repeat installation, inherit a historical installation or qualify Runtime.
"""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import stat
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
import sys
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from tools import hia_current_installation_inputs as inputs
from tools import hia_current_native_installation as native
from tools import hia_current_release_source_view as sv
from tools.hia_current_long_process_owner_binding import require_completed_installation_owner

SCHEMA = "hepta.hia.public-current-worker-config37.v1"
QUALIFIER = "tools/qualify_hia_worker_config_bind.py"
QUALIFIER_BYTES = 12684
QUALIFIER_SHA256 = "253541b9942bbfa1faae70ad6b6736a4062bfdeddbed9727965c80f7a19d67db"
QUALIFIER_BLOB = "0af94c72a68b36744145a502843f0089021d0f2e"
FILES = ("worker.json", "hia-agent-worker", "evaluate-full-worker.json",
         "evaluate-full-worker-capsule.bin")
LARGE_BYTES = 67108865
SCOPE = {"restored_original_full37": True, "installation_executions": 0,
         "runtime_mcp_ssh_qualified": False, "device_qualified": False,
         "recovery_upgrade_qualified": False, "final_tuple": None}
require = inputs.require
exact = inputs.exact

# This is the existing driver's complete observation order, not a replacement
# test implementation. The original source bytes remain the executable oracle.
CASES = (
    ("derive-empty", 1, True),
    ("derive-path-normalization", 1, True),
    ("derive-fd-output", 1, True),
    ("hosts-array-0", 1, True),
    ("hosts-array-False", 1, True),
    ("hosts-array-True", 1, True),
    ("hosts-array--1", 1, True),
    ("hosts-array--2", 1, True),
    ("derive-utf16", 1, True),
    ("derive-surrogateescape", 1, True),
    ("derive-nul-lexical", 1, True),
    ("derive-long-lexical", 1, True),
    ("reject-unsealed-config", 1, False),
    ("reject-unsealed-roots", 1, False),
    ("reject-unsealed-request", 1, False),
    ("reject-wrong-config-pin", 1, False),
    ("reject-deadline", 1, False),
    ("reject-reserved", 1, False),
    ("reject-alias-output", 1, False),
    ("reject-output-nonempty", 1, False),
    ("reject-output-sealed", 1, False),
    ("reject-explicit-conflict", 1, False),
    ("reject-decoded-duplicate", 1, False),
    ("bind-query-and-preserve", 2, True),
    ("bind-overwritten-surrogates", 2, True),
    ("bind-reject-unsealed-runner", 2, False),
    ("bind-reject-wrong-runner-pin", 2, False),
    ("bind-reject-existing-output", 2, False),
    ("bind-reject-existing-temp", 2, False),
    ("bind-reject-profile-drift", 2, False),
    ("bind-reject-capsule-drift", 2, False),
    ("bind-reject-entry-symlink", 2, False),
    ("bind-reject-directory-mode", 2, False),
    ("bind-reject-roots-mismatch", 2, False),
    ("bind-reject-unknown-surrogate", 2, False),
    ("derive-large-roots-fd", 1, True),
    ("bind-large-preserved-config", 2, True),
)

def checked_spec(spec):
    exact(spec, {"schema", "common", "installation_report", "qualifier",
                 "source_profile", "execution_protocols"}, "closed full37 input required")
    require(spec["schema"] == SCHEMA and spec["source_profile"] == "current-native-manifest-v1"
            and sv.same(spec["execution_protocols"], native.PROTOCOLS),
            "explicit current source profile and native protocols required")
    inputs.checked_common_shape(spec["common"])
    sv.checked_pin(spec["installation_report"], empty=False)
    sv.checked_pin(spec["qualifier"], empty=False)
    require("strace" in spec["common"]["tools"], "explicit original strace tool required")
    return spec

def completed_installation(binding, reference, deadline_ns):
    """Re-read original completed evidence; never run or relabel its owner."""
    cap = binding.capture
    report = sv.document(cap.pinned(reference))
    folder = sv.canonical(reference["path"]).parent
    require(Path(reference["path"]).name == "REPORT.json"
            and report["schema"] == native.SCHEMA
            and report["status"] == "PASS_CURRENT_NATIVE_INSTALLATION"
            and report["error"] is None and report["closure"] == []
            and report["qualification_seconds"] == 3600 and report["cleanup_seconds"] == 3
            and report["outer_transport_seconds"] == 3660
            and report["complete_201_member_release_executed"] is True
            and report["complete_17_stage_worker_installation_executed"] is True
            and sv.same(report["common"], binding.common)
            and all(sv.same(report[k], value) for k, value in native.SCOPE.items()),
            "actual complete current installation success required before full37")
    spec = native.checked_spec(sv.document(cap.pinned(report["input"])))
    require(sv.same(spec["common"], binding.common), "installation selected another Core")
    child_output = folder / "installation"
    paths = {key: str(folder / name) for key, name in
             (("stdout_path", "stdout.bin"), ("stderr_path", "stderr.bin"),
              ("receipt_path", "owner.json"))}
    originals = {**paths, "request": paths["receipt_path"] + ".request.json",
                 "owner_stdout": paths["receipt_path"] + ".stdout.log",
                 "owner_stderr": paths["receipt_path"] + ".stderr.log"}
    exact(report["owner_files"], originals, "all six installation owner originals required")
    material = {}
    for key, path in originals.items():
        require(report["owner_files"][key]["path"] == path, "installation owner path differs")
        material[key] = cap.pinned(report["owner_files"][key])
    returned = report["owner_returned"]
    require(report["returned_file"]["path"] == str(folder / "RETURNED.json")
            and sv.same(sv.document(cap.pinned(report["returned_file"])), returned),
            "complete retained installation return differs")
    request, receipt = sv.document(material["request"]), sv.document(material["receipt_path"])
    exact(request, {"schema", "command", "cwd", "env", "stdout_path", "stderr_path",
                    "receipt_path", "parent_pid", "started_ns", "deadline_ns",
                    "qualification_seconds", "cleanup_seconds", "implementation_sha256"},
          "complete historical installation owner request required")
    implementation = sv.digest(native.current_bytes(binding, native.OWNER_PATH))
    command = native.installation_command(binding.common, Path(report["input"]["path"]),
                                           child_output, originals["request"])
    require(request["schema"] == "hepta.hia.current-installation-process-owner.v1"
            and request["command"] == command and request["cwd"] == str(ROOT)
            and sv.same(request["env"], binding.common["environment"])
            and all(request[key] == path for key, path in paths.items())
            and request["implementation_sha256"] == implementation
            and request["qualification_seconds"] == 3600 and request["cleanup_seconds"] == 3
            and type(request["parent_pid"]) is int and request["parent_pid"] > 0
            and type(request["started_ns"]) is int and request["started_ns"] > 0
            and request["deadline_ns"] == request["started_ns"] + 3600_000_000_000,
            "historical full argv/environment/implementation/deadline differs")
    # This is an observation of the recorded former parent, not the current
    # consumer PID. The live producer helper keeps its os.getpid() requirement.
    require(type(returned) is dict and type(receipt) is dict
            and set(returned) == set(receipt) | {"supervisor_returncode", "receipt_sha256"}
            and all(sv.same(returned[key], value) for key, value in receipt.items())
            and returned["receipt_sha256"] == sv.digest(material["receipt_path"])
            and receipt["schema"] == request["schema"]
            and receipt["request_sha256"] == sv.digest(material["request"])
            and receipt["implementation_sha256"] == implementation
            and receipt["parent_pid"] == request["parent_pid"]
            and receipt["qualification_seconds"] == 3600 and receipt["cleanup_seconds"] == 3
            and type(receipt["supervisor_pid"]) is int and receipt["supervisor_pid"] > 0,
            "complete raw historical receipt and two returned fields differ")
    require_completed_installation_owner(returned, receipt)
    require(sv.same(report["owner_relation"], {
        "entire_raw_receipt_matches": True, "request": report["owner_files"]["request"],
        "receipt": report["owner_files"]["receipt_path"], "actual_parent_pid": request["parent_pid"],
        "actual_supervisor_pid": receipt["supervisor_pid"], "deadline_ns": request["deadline_ns"]}),
        "recorded original owner identity relation differs")
    require(type(report["outer_started_ns"]) is int
            and report["outer_deadline_ns"] == report["outer_started_ns"] + 3660_000_000_000
            and report["outer_started_ns"] <= request["started_ns"]
            and request["deadline_ns"] + 3_000_000_000 <= report["outer_deadline_ns"]
            and request["started_ns"] < report["finished_ns"] < report["outer_deadline_ns"],
            "original installation whole and shared deadline relation differs")
    require(report["native_installation"]["path"] == str(child_output / "NATIVE_INSTALLATION.json"),
            "native installation report escaped its original slot")
    child = sv.document(cap.pinned(report["native_installation"]))
    require(child["schema"] == native.SCHEMA and child["status"] == "CURRENT_NATIVE_INSTALLATION_COMPLETED"
            and child["error"] is None and child["closure"] == []
            and child["actual_pid"] == receipt["qualification_pid"]
            and child["actual_parent_pid"] == receipt["supervisor_pid"]
            and child["deadline_ns"] == request["deadline_ns"]
            and request["started_ns"] < child["finished_ns"] < request["deadline_ns"]
            and sv.same(child["input"], report["input"])
            and sv.same(child["owner_request"], report["owner_files"]["request"])
            and sv.same(child["common"], binding.common)
            and child["complete_201_member_release_executed"] is True
            and child["complete_17_stage_worker_installation_executed"] is True
            and all(sv.same(child[key], value) for key, value in native.SCOPE.items()),
            "actual original child, two complete owners and their common deadline required")
    require(material["stderr_path"] == b"" and material["stdout_path"] == sv.wire({
        "schema": native.SCHEMA, "status": child["status"], "report": report["native_installation"]}),
        "entire original installation child streams differ")
    view, relation, source27, metadata = native.admit_prepared_chain(binding, spec)
    require(sv.same(child["admission"], {"source_view": spec["source_view"],
        "dynamic_preparation": spec["dynamic_preparation"], "source27_author": source27.reference,
        "source_plan": relation["source_plan"]}), "complete 8/27/21 admission relation differs")
    core_capture = sv.document(cap.pinned(report["core_capture"]))
    require(sv.same(core_capture, {"context": binding.context, "source": binding.core.snapshot,
        "git": binding.core.git, "cold_selected_source_relation": binding.cold_relation}),
        "same ordinary Core/Git/cold physical source epoch required")
    require([entry["kind"] for entry in child["sequence"]] == ["release", "worker"],
            "original completed release followed by Worker required")
    results = {}
    for entry in child["sequence"]:
        observed = sv.document(cap.pinned(entry["report"]))
        native.observed_native_relation(binding, cap, spec, view, child, observed,
            expected_kind=entry["kind"], deadline_ns=request["deadline_ns"],
            outer_deadline_ns=deadline_ns, child_output=child_output)
        results[entry["kind"]] = observed
    release_root = child_output / "native" / "release" / "filesystem" / spec["release_name"]
    package, release = native.release_observation(binding, view, results["release"],
                                                   release_root, deadline_ns)
    installation = child_output / "native" / "worker" / "filesystem" / spec["release_name"]
    worker = native.worker_observation(binding, view, source27, metadata, results["worker"],
                                        installation, package, deadline_ns)
    require(sv.same(release, child["release"]) and sv.same(worker, child["worker"])
            and sv.same(release, report["actual_release"]) and sv.same(worker, report["actual_worker"]),
            "complete package, actual members and seventeen-stage readback differs")
    tree = native.tree_observation(cap, child_output, deadline_ns)
    require(sv.same(tree, sv.document(cap.pinned(report["complete_child_tree"]))),
            "all retained native installation originals differ")
    # All supplied programs/files come from this actual installation. No old
    # fixture, source-only product or Python worker may supply the four files.
    worker_files = results["worker"]["filesystem"]["files"]
    target = "stage/hia-worker-config-bind"
    require(target in worker_files, "actual Worker stage lacks the native configuration owner")
    elf = native.raw_ref(worker_files[target])
    require(elf["path"] == str(installation.parent / target)
            and stat.S_IMODE(worker_files[target]["physical"]["st_mode"]) == 0o500,
            "actual configuration owner slot or mode differs")
    elf_raw = cap.pinned(elf)
    binding.module("tools.qualify_hia_selfhost_cli").inspect_executable(elf_raw)
    runner = child["native_files"]["runner"]
    cap.pinned(runner)
    files = {}
    for name in FILES:
        key = spec["release_name"] + "/" + name
        require(key in worker_files, "complete actual installed fixture is absent: " + name)
        row = worker_files[key]
        require(row["path"] == str(installation / name), "installed fixture path differs")
        ref = native.raw_ref(row)
        cap.pinned(ref)
        files[name] = ref
    current = sv.physical(installation.lstat())
    require(stat.S_ISDIR(current["st_mode"]) and stat.S_IMODE(current["st_mode"]) == 0o700
            and current["st_uid"] == os.geteuid(), "ordinary owned0700 installation required")
    return {"installation": str(installation), "directory_native9": current,
            "elf": elf, "runner": runner, "files": files, "original_report": reference,
            "original_input": report["input"], "original_owner_request": report["owner_files"]["request"],
            "original_native_report": report["native_installation"],
            "current_source_profile": spec["source_profile"],
            "execution_protocols": spec["execution_protocols"]}

def original_command(binding, spec, admitted, output):
    raw = binding.capture.pinned(spec["qualifier"])
    require(spec["qualifier"]["path"] == str(ROOT / QUALIFIER)
            and len(raw) == QUALIFIER_BYTES and sv.digest(raw) == QUALIFIER_SHA256
            and sv.blob(raw) == QUALIFIER_BLOB
            and raw == native.current_bytes(binding, QUALIFIER),
            "complete unchanged full37 qualifier source required")
    strace = binding.common["tools"]["strace"]
    require(strace["path"] == "/usr/bin/strace"
            and sv.canonical(strace["path"]) == Path("/usr/bin/strace"),
            "original full37 absolute strace path must be explicitly admitted")
    binding.capture.pinned_tool("strace", strace)
    return [binding.common["tools"]["python"]["path"], "-I", "-B", str(ROOT / QUALIFIER),
            "--elf", admitted["elf"]["path"], "--runner", admitted["runner"]["path"],
            "--installation", admitted["installation"], "--output", str(output),
            "--large-bytes", str(LARGE_BYTES)]

def read_results(cap, admitted, output, stdout, deadline_ns):
    reference = sv.pin(cap.read(output / "qualification.json", limit=64 << 20),
                       output / "qualification.json")
    result = sv.document(cap.pinned(reference))
    exact(result, {"scope", "passed", "cases", "count", "input_pins", "large_bytes",
                   "whole_worker_installation_qualified"}, "complete original full37 result required")
    require(result["scope"] == "NATIVE_WORKER_CONFIG_OWNER_COMPONENT"
            and result["passed"] is True and result["count"] == 37
            and result["large_bytes"] == LARGE_BYTES
            and result["whole_worker_installation_qualified"] is False,
            "original full37 component scope or completion differs")
    pins = {ref["path"]: ref["sha256"] for ref in
            (admitted["elf"], admitted["runner"], *admitted["files"].values())}
    require(result["input_pins"] == pins, "original full37 consumed another installation or program")
    cases = result["cases"]
    require(type(cases) is list and len(cases) == len(CASES)
            and [(row["name"], row["mode"], row["expected_success"]) for row in cases] == list(CASES)
            and sum(row["mode"] == 1 for row in cases) == 24
            and sum(row["mode"] == 2 for row in cases) == 13,
            "complete ordered original24 and original13 cases required")
    require([sv.document(line) for line in stdout.splitlines()] == [*cases, {
        "passed": True, "count": 37, "qualification": str(output / "qualification.json")}],
        "entire original qualifier stdout differs from its complete result")
    for row in cases:
        native.remaining(deadline_ns)
        folder = output / row["name"]
        observed_stdout = cap.read(folder / "stdout", limit=native.PACKAGE_LIMIT)
        observed_stderr = cap.read(folder / "stderr", limit=native.PACKAGE_LIMIT)
        require(row["stdout_bytes"] == len(observed_stdout) and row["stderr_bytes"] == 0
                and observed_stderr == b""
                and ((row["returncode"] == 0) if row["expected_success"]
                     else (row["returncode"] in (65, 74) and observed_stdout == b"")),
                "actual original case streams or terminal differ: " + row["name"])
        if row["mode"] == 2 and row["expected_success"]:
            raw = cap.read(folder / "installation" / "runtime-config.json", limit=native.PACKAGE_LIMIT)
            require(row["semantic_match"] is True and row["output_bytes"] == len(raw)
                    and row["output_sha256"] == sv.digest(raw)
                    and stat.S_IMODE((folder / "installation" / "runtime-config.json").lstat().st_mode) == 0o600,
                    "actual original mode2 configuration observation differs")
    trace_case = cases[[name for name, _, _ in CASES].index("bind-query-and-preserve")]
    trace = cap.read(output / "bind-query-and-preserve" / "trace", limit=64 << 20)
    executions = [line for line in trace.decode().splitlines() if "execve(" in line or "execveat(" in line]
    require(trace_case["native_exec_count"] == 3 and len(executions) == 3
            and all(not any(token in line for token in ("python", "/bin/sh", "/usr/bin/cc"))
                    for line in executions), "original three-exec native trace differs")
    return result, reference, sv.pin(trace, output / "bind-query-and-preserve" / "trace")

def qualification_tree(cap, root, admitted, deadline_ns):
    """Capture test artifacts without following the one explicit refusal symlink."""
    root = sv.canonical(root)
    files, directories, links = {}, {}, {}
    expected_link = "bind-reject-entry-symlink/installation/hia-agent-worker"
    expected_target = str(Path(admitted["installation"]) / "hia-agent-worker")
    total = 0
    for directory, names, leaves in os.walk(root, followlinks=False):
        native.remaining(deadline_ns)
        here = Path(directory)
        before = sv.physical(here.lstat())
        require(stat.S_ISDIR(before["st_mode"]) and before["st_uid"] == os.geteuid()
                and not stat.S_IMODE(before["st_mode"]) & 0o022,
                "full37 evidence directory is shared or not ordinary")
        names.sort()
        leaves.sort()
        directories[here.relative_to(root).as_posix()] = before
        for name in names:
            child = here / name
            require(not child.is_symlink() and child.is_dir(),
                    "full37 evidence contains an unexpected directory link")
        for name in leaves:
            native.remaining(deadline_ns)
            path = here / name
            relative = path.relative_to(root).as_posix()
            info = sv.physical(path.lstat())
            if stat.S_ISLNK(info["st_mode"]):
                require(relative == expected_link and info["st_uid"] == os.geteuid()
                        and info["st_nlink"] == 1 and os.readlink(path) == expected_target,
                        "only the original refusal symlink may occur in full37 evidence")
                require(sv.physical(path.lstat()) == info, "refusal symlink changed")
                links[relative] = {"native9": info, "target": expected_target}
                continue
            raw = cap.read(path, limit=native.PACKAGE_LIMIT)
            total += len(raw)
            require(len(files) < 16384 and total <= 8 << 30, "full37 evidence bound exceeded")
            files[relative] = dict(cap.records[str(path)])
        require(sv.physical(here.lstat()) == before, "full37 evidence membership changed")
    require(set(links) == {expected_link}, "original symlink-refusal fixture is missing")
    return {"root": str(root), "files": files, "directories": directories,
            "negative_fixture_links": links, "total_bytes": total}

def qualify(input_path, output):
    started = time.monotonic_ns()
    deadline_ns = started + 570_000_000_000
    cap = sv.Capture()
    binding = None
    admitted = None
    original_tree = None
    originals = {}
    created = False
    report = {"schema": SCHEMA, "status": "FAIL", "input": None, "common": None,
              "source_profile": "current-native-manifest-v1", "execution_protocols": native.PROTOCOLS,
              "qualification_seconds": 180, "cleanup_seconds": 3, "whole_seconds": 570,
              "started_ns": started, "deadline_ns": deadline_ns, "owner_files": {},
              "owner_returned": None, "error": None, "closure": [],
              "configuration_mode2_37_qualified": False, **SCOPE}
    try:
        input_path = sv.canonical(input_path)
        raw = cap.read(input_path, limit=64 << 20)
        spec = checked_spec(sv.document(raw))
        report["input"] = sv.pin(raw, input_path)
        report["common"] = spec["common"]
        output = inputs.independent_output(output)
        original_root = sv.canonical(spec["installation_report"]["path"]).parent
        require(not output.is_relative_to(original_root),
                "full37 output must be independent of every original installation evidence file")
        output.mkdir(mode=0o700)
        created = True
        binding = inputs.Binding(spec["common"])
        binding.admit()
        admitted = completed_installation(binding, spec["installation_report"], deadline_ns)
        report["actual_installation"] = admitted
        child_output = output / "cases"
        command = original_command(binding, spec, admitted, child_output)
        owner = binding.module("tools.hia_selfhost_process_owner")
        implementation = sv.digest(native.current_bytes(binding, "tools/hia_selfhost_process_owner.py"))
        require(owner.QUALIFICATION_SECONDS == 180 and owner.CLEANUP_SECONDS == 3,
                "original full37 process owner was changed")
        paths = {key: str(output / name) for key, name in
                 (("stdout_path", "stdout.bin"), ("stderr_path", "stderr.bin"),
                  ("receipt_path", "owner.json"))}
        originals = {**paths, "request": paths["receipt_path"] + ".request.json",
                     "owner_stdout": paths["receipt_path"] + ".stdout.log",
                     "owner_stderr": paths["receipt_path"] + ".stderr.log"}
        require(deadline_ns - time.monotonic_ns() >= 185_000_000_000,
                "full original180/3 and owner observation wait do not fit whole570")
        returned = owner.run_owned(command, cwd=ROOT, env=binding.common["environment"], **paths,
                                   qualification_seconds=180, cleanup_seconds=3)
        report["owner_returned"] = returned
        report["returned_file"] = sv.new_file(output / "RETURNED.json", sv.wire(returned))
        cap.pinned(report["returned_file"])
        materials = {}
        for key, path in originals.items():
            materials[key] = cap.read(path, limit=64 << 20)
            report["owner_files"][key] = sv.pin(materials[key], path)
        report["owner_relation"] = sv.validate_owner(returned, materials["request"],
            materials["receipt_path"], argv=command, cwd=ROOT, env=binding.common["environment"],
            seconds=180, cleanup=3, implementation=implementation, paths=paths)
        request = sv.document(materials["request"])
        require(request["parent_pid"] == os.getpid()
                and started <= request["started_ns"] < request["deadline_ns"]
                and request["deadline_ns"] + 3_000_000_000 <= deadline_ns,
                "actual original full37 owner PID/deadline differs")
        require(materials["stderr_path"] == b"", "original full37 qualifier emitted stderr")
        result, reference, trace = read_results(cap, admitted, child_output,
                                               materials["stdout_path"], deadline_ns)
        report["qualification"] = reference
        report["mode1_cases"] = 24
        report["mode2_cases"] = 13
        report["native_exec_trace"] = trace
        original_tree = qualification_tree(cap, child_output, admitted, deadline_ns)
        report["complete_qualification_files"] = sv.new_file(output / "QUALIFICATION_FILES.json",
                                                              sv.wire(original_tree))
        cap.pinned(report["complete_qualification_files"])
        report["configuration_mode2_37_qualified"] = True
        report["status"] = "PASS_CURRENT_WORKER_CONFIG37"
    except BaseException as error:
        report["error"] = repr(error)
        report["traceback"] = traceback.format_exc()
    finally:
        if created:
            for key, path in originals.items():
                try:
                    if Path(path).is_file() and key not in report["owner_files"]:
                        raw = cap.read(path, limit=64 << 20)
                        report["owner_files"][key] = sv.pin(raw, path)
                except BaseException as error:
                    report["closure"].append({key: repr(error)})
            if (output / "cases" / "qualification.json").is_file():
                try:
                    raw = cap.read(output / "cases" / "qualification.json", limit=64 << 20)
                    report["observed_qualification"] = sv.pin(raw, output / "cases" / "qualification.json")
                except BaseException as error:
                    report["closure"].append({"observed_qualification": repr(error)})
            if original_tree is not None:
                try:
                    require(sv.same(qualification_tree(cap, output / "cases", admitted, deadline_ns), original_tree),
                            "complete full37 original files changed")
                except BaseException as error:
                    report["closure"].append({"complete_qualification_files": repr(error)})
        if binding is not None:
            if admitted is not None:
                try:
                    again = completed_installation(binding, admitted["original_report"], deadline_ns)
                    require(sv.same(again, admitted), "whole original installation input changed during full37")
                except BaseException as error:
                    report["closure"].append({"actual_installation": repr(error)})
            report["closure"].extend(binding.close())
        try:
            cap.close()
        except BaseException as error:
            report["closure"].append({"complete_captured_inputs": repr(error)})
        report["finished_ns"] = time.monotonic_ns()
        report["elapsed_seconds"] = (report["finished_ns"] - started) / 1e9
        if report["finished_ns"] >= deadline_ns:
            report["closure"].append({"whole570": "deadline expired"})
        if report["closure"]:
            report["status"] = "FAIL"
            report["configuration_mode2_37_qualified"] = False
        if created:
            reference = sv.new_file(output / "REPORT.json", sv.wire(report))
            print(sv.wire({"schema": SCHEMA, "status": report["status"], "report": reference}).decode(),
                  end="", flush=True)
        else:
            print(sv.wire(report).decode(), end="", flush=True)
    return 0 if report["status"] == "PASS_CURRENT_WORKER_CONFIG37" and time.monotonic_ns() < deadline_ns else 1

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    return qualify(args.input, args.output)

if __name__ == "__main__":
    raise SystemExit(main())

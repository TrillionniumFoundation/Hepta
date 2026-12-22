"""Retain a fixed six-arm scalar ABI experiment and fail closed on bad evidence.

The original affine driver, per-arm workload and four explicit HIA candidates
are unchanged. This is a hosted direct-backend experiment, not a cold bootstrap,
an MCP qualification, a net-kernel timer, or a general language ranking.
"""
from __future__ import annotations

import argparse
import builtins
from contextlib import contextmanager
import csv
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import platform
import random
import resource
import shutil
import stat
import statistics
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
INPUTS = ROOT / "benchmarks/hia_direct_scalar_abi"
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT))

SCHEMA = "hepta.hia.direct-scalar-abi.campaign.v1"
ARMS = ("hia_add_canonical", "hia_mul_canonical", "hia_mul_explicit_v3",
        "hia_mul_explicit_v4", "cpp_o3_lto", "rust_o3_lto")
FORBIDDEN = ("hepta.hia_program_native", "hepta.hia_machine_x64", "hepta.hia_machine_elf")
OBLIGATIONS = (("caller_contract_nonvacuous", "sat"),
               ("machine_memory_access_bounds", "unsat"),
               ("sysv_stack_alignment_and_preservation", "unsat"),
               ("all_inputs_reach_a_terminal_model_outcome", "unsat"),
               ("core_to_final_image_return_abort_and_caller_bytes", "unsat"))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def document(raw):
    def pairs(rows):
        value = {}
        for key, item in rows:
            require(key not in value, "duplicate JSON member")
            value[key] = item
        return value
    def constant(value):
        raise ValueError("non-finite JSON number: " + value)
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=constant)


def put(path, value, *, new=False):
    raw = (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
    with Path(path).open("xb" if new else "wb") as stream:
        stream.write(raw)


def read_file(directory, name, maximum=64 << 20):
    relative = Path(name)
    require(type(name) is str and name == relative.as_posix() and not relative.is_absolute()
            and ".." not in relative.parts and relative.parts, "ordinary relative evidence path required")
    path = Path(directory) / relative
    require(not any(parent.is_symlink() for parent in (path, *path.parents)), "symlink evidence refused")
    require(path.resolve().is_relative_to(Path(directory).resolve()), "evidence path escaped its root")
    info = path.stat()
    require(stat.S_ISREG(info.st_mode) and info.st_size <= maximum, "bounded ordinary evidence file required")
    raw = path.read_bytes()
    require(len(raw) == info.st_size, "evidence changed while reading")
    return raw


def file_pin(directory, name):
    raw = read_file(directory, name)
    return {"path": name, "bytes": len(raw), "sha256": digest(raw)}


def pinned_file(directory, pin):
    require(type(pin) is dict and set(pin) == {"path", "bytes", "sha256"}, "incomplete file pin")
    raw = read_file(directory, pin["path"])
    require(type(pin["bytes"]) is int and len(raw) == pin["bytes"]
            and digest(raw) == pin["sha256"], "pinned bytes changed: " + pin["path"])
    return raw


def protocol():
    raw = read_file(INPUTS, "PROTOCOL.json")
    value = document(raw)
    require(value["schema"] == "hepta.hia.direct-scalar-abi.protocol.v1"
            and value["arms"] == list(ARMS)
            and value["predeclared_hia_candidate"] == ARMS[3]
            and value["rounds"] == 31 and value["calls_per_arm_round"] == 2_000_000
            and value["warmup_calls_per_arm_round"] == 200_000
            and value["semantic_inputs_per_arm"] == 256
            and value["command_timeout_seconds"] == 60 and value["proof_timeout_ms"] == 15000
            and value["driver_unchanged"] is True
            and value["independent_call_overhead_measured"] is False
            and value["net_kernel_time_identifiable"] is False, "fixed original workload or scope changed")
    for name, pin in value["files"].items():
        content = read_file(INPUTS, name)
        require(len(content) == pin["bytes"] and digest(content) == pin["sha256"], "protocol input changed: " + name)
    return value, raw


def snapshot(expected_commit):
    from tools.hia_platform_evidence import source_snapshot
    identity, manifest = source_snapshot(ROOT, expected_commit)
    owned = [Path(__file__).resolve(), *INPUTS.iterdir()]
    for path in owned:
        require(path.is_file() and not path.is_symlink(), "benchmark inputs must be ordinary tracked files")
        name = path.relative_to(ROOT).as_posix()
        require(manifest.get(name) == digest(path.read_bytes()), "runner or benchmark input is not owned by the selected commit: " + name)
    return identity, manifest


def usage():
    own, children = resource.getrusage(resource.RUSAGE_SELF), resource.getrusage(resource.RUSAGE_CHILDREN)
    return {"parent_cpu_ns": int((own.ru_utime + own.ru_stime) * 1e9),
            "children_cpu_ns": int((children.ru_utime + children.ru_stime) * 1e9),
            "parent_maxrss_kib": own.ru_maxrss, "children_maxrss_kib": children.ru_maxrss}


def parse_measurements(raw):
    reader = csv.DictReader(io.StringIO(raw.decode("ascii")))
    require(reader.fieldnames == ["round", "variant", "calls", "elapsed_ns", "result"], "unexpected timing CSV header")
    rows = list(reader)
    require(len(rows) == 31 * len(ARMS), "missing or extra measured rows")
    by_round = {number: {} for number in range(31)}
    for row in rows:
        require(set(row) == set(reader.fieldnames) and all(type(v) is str and v.isascii() and v.isdecimal()
                for v in row.values()), "non-integer timing row")
        number, variant, calls, elapsed, result = (int(row[key]) for key in reader.fieldnames)
        require(number in by_round and 0 <= variant < len(ARMS) and variant not in by_round[number],
                "duplicate or out-of-domain timing row")
        require(calls == 2_000_000 and elapsed > 0, "timing workload changed or invalid elapsed time")
        expected = (number * 7 + 5) & 255
        # The u8 map's period divides 256. This checks the retained loop result
        # independently; the actual C driver first checks all 256 inputs/arm.
        for _ in range(calls % 256):
            expected = (3 * expected + 1) & 255
        require(result == expected, "measured final result differs from the independent oracle")
        by_round[number][variant] = elapsed / calls
    require(all(set(row) == set(range(len(ARMS))) for row in by_round.values()), "incomplete round")
    return by_round


def summarize_measurements(by_round):
    rng = random.Random(729412)
    summary = {}
    for index, label in enumerate(ARMS):
        samples = [by_round[number][index] for number in range(31)]
        row = {"median_ns_per_call": statistics.median(samples), "min_ns_per_call": min(samples),
               "max_ns_per_call": max(samples), "paired_controls": {}}
        for control in (4, 5):
            ratios = [by_round[number][index] / by_round[number][control] for number in range(31)]
            bootstrap = sorted(statistics.median(rng.choices(ratios, k=31)) for _ in range(10000))
            row["paired_controls"][ARMS[control]] = {
                "median_ratio": statistics.median(ratios), "bootstrap_95_percent": [bootstrap[249], bootstrap[9749]],
                "observed_median_faster": statistics.median(ratios) < 1}
        summary[label] = row
    return summary


def check_subject(directory, subject):
    require(type(subject) is dict and set(subject) == {"label", "core", "canonical_core_sha256", "input_sha256",
            "object", "image", "plan"} and subject["label"] in ARMS[:4], "incomplete HIA subject binding")
    contents = {name: pinned_file(directory, subject[name]) for name in ("core", "object", "image", "plan")}
    from hepta.hia_program import verify_program
    checked = verify_program(document(contents["core"]))
    require(checked.sha256 == subject["canonical_core_sha256"] and checked.input_sha256 == subject["input_sha256"],
            "canonical Core identity differs from the measured subject")
    return contents


def check_proof_report(report, subject, directory, query_directory):
    require(type(report) is dict and report.get("ok") is True and report.get("complete") is True
            and report.get("status") == "smt_validated"
            and report.get("validation_mode") == "independent_supplied_bytes"
            and report.get("checker", {}).get("producer_reemission_used") is False,
            "proof is false, unknown, incomplete, or uses producer re-emission")
    expected = {"core_sha256": subject["canonical_core_sha256"], "input_sha256": subject["input_sha256"],
                "object_sha256": subject["object"]["sha256"], "final_image_sha256": subject["image"]["sha256"],
                "entry_symbol": "affine", "foreign_buffer_exports": []}
    require(report.get("subject") == expected, "proof subject does not bind every measured input")
    require(report.get("core_sha256") == expected["core_sha256"] and report.get("input_sha256") == expected["input_sha256"]
            and report.get("function") == "affine" and report.get("foreign_buffer_exports") == [], "proof Core entry differs")
    binding = report.get("image_binding", {})
    require(all(binding.get(key) == expected[key] for key in ("object_sha256", "final_image_sha256", "entry_symbol")),
            "proof final image binding differs")
    solver = report.get("solver", {})
    require(solver.get("name") == "Z3" and solver.get("version") == "4.15.4"
            and all(type(solver.get(key)) is str and len(solver[key]) == 64
                    and all(c in "0123456789abcdef" for c in solver[key])
                    for key in ("binding_sha256", "library_sha256")), "expected solver identity is missing or changed")
    rows = report.get("obligations")
    require(type(rows) is list and len(rows) == len(OBLIGATIONS), "required proof obligations are missing or extra")
    expected_files = set()
    for index, ((name, expected_result), row) in enumerate(zip(OBLIGATIONS, rows)):
        filename = f"{index:02d}-{name}.smt2"
        require(type(row) is dict and row.get("name") == name and row.get("expected") == expected_result
                and row.get("result") == expected_result and row.get("query_file") == filename,
                "a required proof obligation failed, is unknown, or changed")
        query = read_file(directory, query_directory + "/" + filename, 16 << 20)
        require(digest(query) == row.get("query_sha256"), "retained SMT query changed")
        result = document(read_file(directory, query_directory + "/" + filename + ".result.json"))
        require(result == row, "retained SMT result differs from the original proof report")
        expected_files.update({filename, filename + ".result.json"})
    actual_files = {path.name for path in (Path(directory) / query_directory).iterdir()}
    require(actual_files == expected_files, "proof query directory has missing or extra evidence")


def disassembly_argv(objdump, image):
    # A Rust cdylib may retain unrelated runtime text. Keep the same bounded
    # display for every arm; complete object/image bytes are retained below.
    return [objdump, "-d", "--disassemble=affine", str(image)]


def build_arm(directory, arm, expected_commit, linker):
    require(arm in ARMS[:4], "only the four fixed HIA candidates can be built")
    registration = document(read_file(directory, "REGISTRATION.json"))
    before, _ = snapshot(expected_commit)
    require(before == registration["source"], "producer source changed after registration")
    from hepta.hia_program import verify_program
    from hepta.hia_program_native import emit_program_machine, compile_program_machine
    core_name = ("hia_add_canonical" if arm == ARMS[0] else "hia_mul_canonical") + ".core.hepta"
    core_raw = read_file(INPUTS, core_name)
    checked = verify_program(document(core_raw))
    plan_raw = read_file(INPUTS, arm + ".plan.json") if arm in ARMS[2:4] else b"null\n"
    plan = document(plan_raw)
    (directory / (arm + ".core.json")).write_bytes(core_raw)
    (directory / (arm + ".plan.json")).write_bytes(plan_raw)
    row = {"status": "STARTED", "label": arm, "source": before, "commands": []}
    started = time.monotonic_ns()
    try:
        machine = emit_program_machine(checked, machine_plan=plan)
        (directory / (arm + ".o")).write_bytes(machine.object_bytes)
        row["receipt"] = compile_program_machine(machine, program=checked, output=directory / (arm + ".so"),
            kind="shared", linker=linker, machine_plan=plan, timeout_seconds=60, command_log=row["commands"])
        row["subject"] = {"label": arm, "core": file_pin(directory, arm + ".core.json"),
                          "canonical_core_sha256": checked.sha256, "input_sha256": checked.input_sha256,
                          "object": file_pin(directory, arm + ".o"), "image": file_pin(directory, arm + ".so"),
                          "plan": file_pin(directory, arm + ".plan.json")}
        require(row["receipt"]["object_sha256"] == row["subject"]["object"]["sha256"]
                and row["receipt"]["artifact_sha256"] == row["subject"]["image"]["sha256"], "producer receipt changed")
        row["source_after"], _ = snapshot(expected_commit)
        require(row["source_after"] == before, "source changed during HIA build")
        row["status"] = "PASS"
    except BaseException as error:
        row.update(status="FAIL", error={"type": type(error).__name__, "message": str(error)})
        raise
    finally:
        row["wall_ns"] = time.monotonic_ns() - started
        put(directory / (arm + ".build.json"), row, new=True)


def prove_arm(directory, arm, expected_commit):
    require(arm in ARMS[:4], "only the measured HIA candidates have this proof profile")
    output = directory / (arm + ".independent-proof.json")
    require(not output.exists(), "preserve the original proof; output already exists")
    observation = {"label": arm, "status": "STARTED", "producer_reemission_used": False,
                   "producer_imported": False, "measured_images_regenerated": False}
    started = time.monotonic_ns()
    original_import = builtins.__import__
    def forbidden_loaded():
        return sorted(name for name in sys.modules if name in FORBIDDEN)
    def guarded_import(name, *args, **kwargs):
        require(name not in FORBIDDEN and "hepta." + name not in FORBIDDEN, "producer import is forbidden in independent proof")
        return original_import(name, *args, **kwargs)
    try:
        require(not forbidden_loaded(), "producer was imported before the proof")
        builtins.__import__ = guarded_import
        registration = document(read_file(directory, "REGISTRATION.json"))
        subjects_raw = read_file(directory, "SUBJECTS.json")
        subjects = document(subjects_raw)
        require(subjects["protocol_sha256"] == registration["protocol_sha256"]
                and set(subjects["arms"]) == set(ARMS), "measured subject set changed")
        subject = subjects["arms"][arm]
        observation["subjects_sha256"] = digest(subjects_raw)
        observation["source"], _ = snapshot(expected_commit)
        require(observation["source"] == registration["source"], "proof source differs from registered source")
        contents = check_subject(directory, subject)
        from hepta.hia_safe_core import validate_safe_core_artifact
        report = validate_safe_core_artifact(document(contents["core"]), contents["object"], contents["image"],
            timeout_ms=15000, query_directory=directory / (arm + ".smt"), profile_version=1)
        observation["report"] = report
        check_proof_report(report, subject, directory, arm + ".smt")
        require(check_subject(directory, subject) == contents and read_file(directory, "SUBJECTS.json") == subjects_raw,
                "measured bytes changed during proof")
        observation["source_after"], _ = snapshot(expected_commit)
        require(observation["source_after"] == observation["source"], "proof source changed during checking")
        require(not forbidden_loaded(), "producer was imported by the proof")
        observation.update(status="PASS", measured_inputs_unchanged=True)
    except BaseException as error:
        observation.update(status="FAIL", error={"type": type(error).__name__, "message": str(error)})
        if getattr(error, "validation", None) is not None:
            observation["partial_validation"] = error.validation
        raise
    finally:
        observation["producer_imported"] = bool(forbidden_loaded())
        observation["wall_ns"] = time.monotonic_ns() - started
        put(output, observation, new=True)
        builtins.__import__ = original_import


def seal(directory):
    rows = {}
    for path in sorted(directory.rglob("*")):
        require(not path.is_symlink(), "cannot seal symlink evidence")
        if path.is_file() and path.name != "SEALED.json":
            name = path.relative_to(directory).as_posix()
            rows[name] = {**file_pin(directory, name), "mode": format(stat.S_IMODE(path.stat().st_mode), "04o")}
    put(directory / "SEALED.json", rows, new=True)


def verify(directory, expected_commit):
    sealed = document(read_file(directory, "SEALED.json"))
    actual = {path.relative_to(directory).as_posix() for path in directory.rglob("*") if path.is_file()}
    require(not any(path.is_symlink() for path in directory.rglob("*"))
            and actual - {"SEALED.json"} == set(sealed), "sealed evidence inventory changed")
    for name, pin in sealed.items():
        require(pin["path"] == name, "sealed path differs")
        pinned_file(directory, {key: pin[key] for key in ("path", "bytes", "sha256")})
        require(format(stat.S_IMODE((directory / name).stat().st_mode), "04o") == pin["mode"], "sealed mode changed")
    report = document(read_file(directory, "RESULT.json"))
    registration = document(read_file(directory, "REGISTRATION.json"))
    source, _ = snapshot(expected_commit)
    require(report.get("schema") == SCHEMA and report.get("status") == "PASS"
            and source == registration["source"] == report["source_after"] and report["source_stable"] is True
            and report.get("tools_stable") is True,
            "campaign failed or its exact current source changed")
    current_protocol, raw_protocol = protocol()
    require(read_file(directory, "PROTOCOL.json") == raw_protocol
            and digest(raw_protocol) == registration["protocol_sha256"], "registered protocol changed")
    for name, pin in current_protocol["files"].items():
        raw = read_file(directory, name)
        require(len(raw) == pin["bytes"] and digest(raw) == pin["sha256"], "retained source input changed: " + name)
    subjects_raw = read_file(directory, "SUBJECTS.json")
    subjects = document(subjects_raw)
    require(set(subjects["arms"]) == set(ARMS) and subjects["protocol_sha256"] == registration["protocol_sha256"],
            "fixed measured candidate set changed")
    for arm in ARMS:
        subject = subjects["arms"][arm]
        pinned_file(directory, subject["image"])
        if arm in ARMS[:4]:
            check_subject(directory, subject)
            proof = document(read_file(directory, arm + ".independent-proof.json"))
            require(proof.get("status") == "PASS" and "error" not in proof
                    and proof.get("subjects_sha256") == digest(subjects_raw)
                    and proof.get("source") == source == proof.get("source_after")
                    and proof.get("producer_imported") is False
                    and proof.get("measured_inputs_unchanged") is True, "incomplete independent proof observation")
            check_proof_report(proof["report"], subject, directory, arm + ".smt")
    pinned_file(directory, subjects["driver"])
    actual_summary = summarize_measurements(parse_measurements(read_file(directory, "measurements.csv")))
    require(actual_summary == report.get("measurements"), "derived measurements changed")
    return {"status": "VERIFIED", "source": source, "arms": list(ARMS), "rows": 186,
            "evidence_files": len(sealed), "proof_replayed_now": False,
            "scope": "custody and complete original proof records; no new solver execution or language-wide conclusion"}


def run(directory, expected_commit, tool_requests, cpu=None):
    require(not directory.is_relative_to(ROOT), "campaign output must be outside the source tree")
    directory.mkdir(mode=0o700, parents=True, exist_ok=False)
    started, initial_usage = time.monotonic_ns(), usage()
    report = {"schema": SCHEMA, "status": "STARTED", "source_stable": False, "phases": [], "commands": [],
              "host": platform.uname()._asdict(), "python": {"version": sys.version, "invocation_path": sys.executable,
                  "resolved_path": str(Path(sys.executable).resolve()), "sha256": digest(Path(sys.executable).read_bytes())},
              "tools": {}, "attempts": [],
              "automated_model_calls": 0, "prior_agent_preparation_cost": None, "monetary_cost": None,
              "provider_usage": None, "deployment_cost": None, "energy": None,
              "all_costs_complete": False, "net_optimization_benefit_proved": False,
              "scope": "hosted direct scalar ABI; not current-cold, ordinary MCP, or native compiler ownership",
              "independent_call_overhead_measured": False, "net_kernel_time_identifiable": False,
              "cost_scope": "outer wall/CPU includes every attempted automated phase; nested times must not be added; historical acquisition, agent/model and deployment costs are unknown"}
    original_affinity = None
    def checkpoint():
        put(directory / "RESULT.json", report)
    @contextmanager
    def phase(label):
        row = {"label": label, "status": "STARTED", "started_monotonic_ns": time.monotonic_ns()}
        before = usage()
        report["phases"].append(row)
        checkpoint()
        try:
            yield row
        except BaseException as error:
            row.update(status="FAIL", error={"type": type(error).__name__, "message": str(error)})
            raise
        else:
            row["status"] = "PASS"
        finally:
            after = usage()
            row.update(wall_ns=time.monotonic_ns() - row["started_monotonic_ns"],
                       parent_cpu_ns=after["parent_cpu_ns"] - before["parent_cpu_ns"],
                       children_cpu_ns=after["children_cpu_ns"] - before["children_cpu_ns"])
            checkpoint()
    def command(label, argv):
        from hepta.clang_capture import run_bounded
        row = {"label": label, "argv": argv, "timeout_seconds": 60, "status": "STARTED"}
        report["commands"].append(row)
        stdout_name, stderr_name = f"commands/{len(report['commands']):02d}.stdout", f"commands/{len(report['commands']):02d}.stderr"
        with phase("command/" + label):
            try:
                result = run_bounded(argv, cwd=directory, timeout=60, stdout_limit=4 << 20, stderr_limit=4 << 20)
                stdout, stderr = result.raw_stdout, result.raw_stderr
                require(type(stdout) is bytes and type(stderr) is bytes, "exact command streams unavailable")
                (directory / stdout_name).write_bytes(stdout)
                (directory / stderr_name).write_bytes(stderr)
                row.update(returncode=result.returncode, stdout=file_pin(directory, stdout_name), stderr=file_pin(directory, stderr_name))
                require(result.returncode == 0, "command failed: " + label)
                row["status"] = "PASS"
                return stdout
            except BaseException as error:
                capture = getattr(error, "capture", None)
                if capture is not None:
                    (directory / stdout_name).write_bytes(capture.stdout)
                    (directory / stderr_name).write_bytes(capture.stderr)
                    row.update(returncode=capture.returncode, stdout=file_pin(directory, stdout_name), stderr=file_pin(directory, stderr_name),
                               stdout_total_bytes=capture.stdout_total_bytes, stderr_total_bytes=capture.stderr_total_bytes)
                row.update(status="FAIL", error={"type": type(error).__name__, "code": getattr(error, "code", None), "message": str(error)},
                           cleanup_error=getattr(error, "capture_error", None))
                raise
    try:
        with phase("register_complete_source_and_fixed_candidates"):
            require(platform.system() == "Linux" and platform.machine().lower() in {"x86_64", "amd64"}, "native Linux x86-64 required")
            forbidden_env = [name for name in os.environ if name.startswith("HEPTA_HIA_") or name in
                             {"LD_PRELOAD", "LD_AUDIT", "RUSTFLAGS", "CARGO_ENCODED_RUSTFLAGS"}]
            require(not forbidden_env, "ambient helper/compiler selection is not admitted: " + ", ".join(sorted(forbidden_env)))
            selected_protocol, raw_protocol = protocol()
            source, manifest = snapshot(expected_commit)
            put(directory / "SOURCE.before.json", manifest, new=True)
            (directory / "PROTOCOL.json").write_bytes(raw_protocol)
            registration = {"schema": SCHEMA, "source": source, "protocol_sha256": digest(raw_protocol),
                            "arms": list(ARMS), "tool_requests": tool_requests, "predeclared_hia_candidate": ARMS[3]}
            put(directory / "REGISTRATION.json", registration, new=True)
            (directory / "commands").mkdir()
            for name in selected_protocol["files"]:
                (directory / name).write_bytes(read_file(INPUTS, name))
        tools = {}
        for name, requested in tool_requests.items():
            with phase("tool_identity/" + name):
                found = shutil.which(requested)
                require(found is not None, "required tool is unavailable: " + name)
                # Preserve the invocation basename: rustc may be a rustup proxy.
                tools[name] = str(Path(found).absolute())
                executable = Path(found).resolve()
                report["tools"][name] = {"invocation_path": tools[name], "resolved_path": str(executable),
                                         "sha256": digest(executable.read_bytes()), "bytes": executable.stat().st_size}
                version = command(name + "_version", [tools[name], "-vV" if name == "rustc" else "--version"])
                report["tools"][name]["version"] = version.decode("utf-8")
        for name in ("cxx", "cc"):
            target = command(name + "_target", [tools[name], "-dumpmachine"]).decode().strip()
            require(target in {"x86_64-linux-gnu", "x86_64-pc-linux-gnu", "x86_64-unknown-linux-gnu"},
                    "C/C++ comparison must use the same GNU/Linux x86-64 ABI")
            report["tools"][name]["target"] = target
        require("host: x86_64-unknown-linux-gnu" in report["tools"]["rustc"]["version"].splitlines(),
                "Rust comparison must use the same GNU/Linux x86-64 ABI")
        require(report["tools"]["ld"]["version"].startswith("GNU ld "), "fixed HIA linking profile requires GNU ld")
        sysroot = command("rustc_sysroot", [tools["rustc"], "--print", "sysroot"]).decode().strip()
        rust_binary = Path(sysroot) / "bin/rustc"
        require(rust_binary.is_file(), "effective rustc binary unavailable")
        report["tools"]["rustc"]["effective_binary"] = {"path": str(rust_binary), "sha256": digest(rust_binary.read_bytes())}
        subjects = {"protocol_sha256": registration["protocol_sha256"], "arms": {}}
        for arm in ARMS[:4]:
            report["attempts"].append({"arm": arm, "status": "STARTED"})
            command("build_" + arm, [sys.executable, "-I", "-B", str(Path(__file__).resolve()), "build",
                "--directory", str(directory), "--expected-commit", expected_commit, "--arm", arm, "--linker", tools["ld"]])
            built = document(read_file(directory, arm + ".build.json"))
            require(built["status"] == "PASS" and built["source"] == source == built["source_after"], "HIA build is incomplete")
            subjects["arms"][arm] = built["subject"]
            report["attempts"][-1]["status"] = "PASS"
        for arm, argv in ((ARMS[4], [tools["cxx"], *selected_protocol["cxx_flags"], str(directory / "affine.cpp"), "-o"]),
                          (ARMS[5], [tools["rustc"], *selected_protocol["rust_flags"], "-C", "linker=" + tools["cc"],
                                     str(directory / "affine.rs"), "-o"])):
            report["attempts"].append({"arm": arm, "status": "STARTED"})
            command("build_" + arm, [*argv, str(directory / (arm + ".so"))])
            subjects["arms"][arm] = {"label": arm, "image": file_pin(directory, arm + ".so")}
            report["attempts"][-1]["status"] = "PASS"
        command("build_driver", [tools["cc"], *selected_protocol["driver_flags"], str(directory / "driver.c"), "-ldl", "-o", str(directory / "driver")])
        subjects["driver"] = file_pin(directory, "driver")
        put(directory / "SUBJECTS.json", subjects, new=True)
        for arm in ARMS:
            raw = command("disassembly_" + arm, disassembly_argv(tools["objdump"], directory / (arm + ".so")))
            (directory / (arm + ".disassembly.txt")).write_bytes(raw)
        original_affinity = os.sched_getaffinity(0)
        selected_cpu = max(original_affinity) if cpu is None else cpu
        require(type(selected_cpu) is int and selected_cpu in original_affinity, "requested CPU is not in the current allowed affinity")
        os.sched_setaffinity(0, {selected_cpu})
        report["cpu"] = {"selected": selected_cpu, "initial_allowed": sorted(original_affinity),
                         "exclusive_reservation": False, "frequency_controlled": False}
        report["cpuinfo"] = Path("/proc/cpuinfo").read_text().split("\n\n")[0]
        raw = command("measure_all_six_predeclared_arms", [str(directory / "driver"), *[str(directory / (arm + ".so")) for arm in ARMS]])
        (directory / "measurements.csv").write_bytes(raw)
        by_round = parse_measurements(raw)
        for arm in ARMS:
            pinned_file(directory, subjects["arms"][arm]["image"])
        pinned_file(directory, subjects["driver"])
        for arm in ARMS[:4]:
            command("independent_proof_" + arm, [sys.executable, "-I", "-B", str(Path(__file__).resolve()), "prove",
                "--directory", str(directory), "--expected-commit", expected_commit, "--arm", arm])
            proof = document(read_file(directory, arm + ".independent-proof.json"))
            require(proof.get("status") == "PASS" and proof.get("producer_imported") is False
                    and proof.get("measured_inputs_unchanged") is True
                    and proof.get("subjects_sha256") == digest(read_file(directory, "SUBJECTS.json")),
                    "successful process did not retain a complete independent proof")
            check_proof_report(proof["report"], subjects["arms"][arm], directory, arm + ".smt")
        with phase("derive_all_observed_statistics"):
            report["measurements"] = summarize_measurements(by_round)
        report["status"] = "PASS"
    except BaseException as error:
        report.update(status="FAIL", error={"type": type(error).__name__, "message": str(error)})
        for attempt in report["attempts"]:
            if attempt["status"] == "STARTED":
                attempt.update(status="FAIL", error=report["error"])
    finally:
        if original_affinity is not None:
            try:
                os.sched_setaffinity(0, original_affinity)
            except OSError as error:
                report.update(status="FAIL", affinity_restore_error=str(error))
        try:
            for name, pin in report["tools"].items():
                executable = Path(pin["invocation_path"]).resolve()
                require(str(executable) == pin["resolved_path"] and digest(executable.read_bytes()) == pin["sha256"],
                        "tool changed during campaign: " + name)
                if "effective_binary" in pin:
                    effective = pin["effective_binary"]
                    require(digest(Path(effective["path"]).read_bytes()) == effective["sha256"], "effective rustc changed")
            report["tools_stable"] = True
            if "selected_protocol" in locals():
                for name, pin in selected_protocol["files"].items():
                    raw = read_file(directory, name)
                    require(len(raw) == pin["bytes"] and digest(raw) == pin["sha256"], "registered source input changed: " + name)
            report["source_after"], after = snapshot(expected_commit)
            put(directory / "SOURCE.after.json", after, new=True)
            before_path = directory / "SOURCE.before.json"
            report["source_stable"] = before_path.exists() and document(before_path.read_bytes()) == after
            require(report["source_stable"], "source changed or initial source registration failed")
        except BaseException as error:
            report.update(status="FAIL", source_check_error={"type": type(error).__name__, "message": str(error)})
        final_usage = usage()
        report["costs"] = {"outer_wall_ns": time.monotonic_ns() - started,
                           "parent_cpu_ns": final_usage["parent_cpu_ns"] - initial_usage["parent_cpu_ns"],
                           "children_cpu_ns": final_usage["children_cpu_ns"] - initial_usage["children_cpu_ns"],
                           "parent_maxrss_kib": final_usage["parent_maxrss_kib"], "children_maxrss_kib": final_usage["children_maxrss_kib"]}
        checkpoint()
        seal(directory)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    for name in ("run", "build", "prove", "verify"):
        item = sub.add_parser(name)
        item.add_argument("--directory", type=Path, required=True)
        item.add_argument("--expected-commit", required=True)
        if name in {"build", "prove"}:
            item.add_argument("--arm", choices=ARMS[:4], required=True)
        if name == "build":
            item.add_argument("--linker", required=True)
        if name == "run":
            item.add_argument("--cpu", type=int)
            for tool, default in (("cxx", "g++"), ("rustc", "rustc"), ("cc", "cc"), ("ld", "ld"), ("objdump", "objdump")):
                item.add_argument("--" + tool, default=default)
    args = parser.parse_args(argv)
    directory = args.directory.absolute()
    try:
        require(not directory.is_symlink() and not directory.resolve().is_relative_to(ROOT), "ordinary external evidence directory required")
        if args.mode == "run":
            result = run(directory, args.expected_commit, {name: getattr(args, name) for name in ("cxx", "rustc", "cc", "ld", "objdump")}, args.cpu)
            print(json.dumps({"status": result["status"], "directory": str(directory), "error": result.get("error")}))
            return 0 if result["status"] == "PASS" else 1
        if args.mode == "build":
            build_arm(directory, args.arm, args.expected_commit, args.linker)
        elif args.mode == "prove":
            prove_arm(directory, args.arm, args.expected_commit)
        else:
            print(json.dumps(verify(directory, args.expected_commit)))
        return 0
    except Exception as error:
        print(json.dumps({"status": "FAIL", "type": type(error).__name__, "message": str(error)}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

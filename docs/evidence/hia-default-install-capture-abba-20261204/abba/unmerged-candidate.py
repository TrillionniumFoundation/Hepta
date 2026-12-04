"""Actual default PEP 517 builds, full native wheel installation and CLI readback.

The omitted and explicit-false public calls execute the real native builder.
The observer retains temporary evidence and records calls; it never replaces
an adapter result. Reference Python QA and Worker/business qualification remain
separate scopes and cannot be inferred from these results.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import signal
import stat
import subprocess
import sys
import time
import traceback
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = "hepta.hia.native-default-pep517-install-qualification.v1"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def save(path, value):
    temporary = path.with_suffix(".pending")
    temporary.write_text(json.dumps(value, sort_keys=True, indent=2) + "\n")
    os.replace(temporary, path)


def content(row):
    return {key: row[key] for key in ("bytes", "sha256")}


def capture(directory, label, argv, *, timeout=60, input_path=None, native=False):
    directory.mkdir(parents=True, exist_ok=True)
    out, err = directory / (label + ".stdout"), directory / (label + ".stderr")
    row = {"argv": list(map(str, argv)), "timeout_seconds": timeout, "passed": False}
    command = row["argv"]
    trace = directory / (label + ".exec.trace")
    filtered_trace = False
    if native:
        # An inherited seccomp filter could hide refused exec attempts from
        # PTRACE_EVENT_SECCOMP. Keep the original tracer in that environment.
        # The qualification observer is single-threaded; unknown status also
        # keeps the original path.
        environment = {"available": False,
                       "scope": "fresh_trusted_qualification_observer",
                       "atomic_thread_transition_claimed": False}
        try:
            status = Path("/proc/thread-self/status").read_text(encoding="ascii")
            modes = re.findall(r"^Seccomp:\s+([0-2])\s*$", status, re.M)
            threads = re.findall(r"^Threads:\s+([0-9]+)\s*$", status, re.M)
            environment.update(available=True, seccomp=modes, threads=threads,
                               status=pin(status.encode("ascii")))
            filtered_trace = modes == ["0"] and threads == ["1"]
        except (OSError, UnicodeError):
            pass
        row["trace_environment"] = environment
        command = ["/usr/bin/strace", "-f",
                   *(["--seccomp-bpf"] if filtered_trace else []),
                   "-qq", "-s", "512", "-e",
                   "trace=execve,execveat,seccomp,prctl" if filtered_trace else "trace=execve,execveat",
                   "-o", str(trace), "--", *command]
        row["trace_filter"] = "seccomp-bpf" if filtered_trace else "original-ptrace"
    started = time.monotonic()
    child = None
    try:
        with out.open("xb") as stdout, err.open("xb") as stderr:
            inp = input_path.open("rb") if input_path is not None else None
            try:
                child = subprocess.Popen(command, stdin=inp or subprocess.DEVNULL,
                    stdout=stdout, stderr=stderr, start_new_session=True,
                    env={"PATH": "", "LANG": "C", "LC_ALL": "C"} if native
                        else dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
                try:
                    child.wait(timeout=timeout)
                except subprocess.TimeoutExpired:
                    row["timed_out"] = True
                    os.killpg(child.pid, signal.SIGTERM)
                    try:
                        child.wait(timeout=3)
                    except subprocess.TimeoutExpired:
                        os.killpg(child.pid, signal.SIGKILL)
                        child.wait()
                    raise
            finally:
                if inp is not None:
                    inp.close()
        row.update(returncode=child.returncode, stdout=pin(out.read_bytes()), stderr=pin(err.read_bytes()))
        if native:
            text = trace.read_text()
            execs = [line for line in text.splitlines() if re.search(r"(?:^|\s)execve\(", line)]
            require(execs and str(argv[0]) in execs[0], "native command trace omitted its entry")
            forbidden = re.compile(r'execve\("[^"]*/(?:python(?:[0-9.]*)?|rustc|cargo|bash|sh|cc|gcc|clang)"')
            require(not forbidden.search(text), "installed native command invoked a hosted runtime")
            if filtered_trace:
                # Reject either API for installing another filter. Such a
                # filter can suppress the denied exec events the old tracer
                # would have retained. No missing event is accepted as proof.
                installed_filter = re.compile(
                    r"(?:^|\s)(?:seccomp\((?:SECCOMP_SET_MODE_(?:STRICT|FILTER)|[01])[,)]"
                    r"|prctl\((?:PR_SET_SECCOMP|22),)", re.M)
                require(not installed_filter.search(text),
                        "native command changed the syscall observation filter")
            row["trace"] = pin(trace.read_bytes())
            row["execve"] = len(execs)
            row["execveat"] = text.count("execveat(")
        row["passed"] = True
        return row
    finally:
        row["seconds"] = time.monotonic() - started
        row["terminal"] = child is not None and child.returncode is not None
        save(directory / (label + ".json"), row)


def producer_inputs(source, wheel, producer_path, compiler, cold_report):
    from tools.build_hia_native_distribution import fingerprint, verify_native_wheel
    from tools.build_hia_json_preflight import admit_cold_build
    from tools.hia_cold_compiler import NATIVE_SCHEMA

    captured = {str(path): fingerprint(path) for path in (wheel, producer_path, compiler, cold_report)}
    producer_raw = producer_path.read_bytes()
    producer = json.loads(producer_raw)
    require(producer.get("passed") is True, "native wheel producer has no passing terminal report")
    require(content(producer["wheel"]) == content(captured[str(wheel)])
            and content(producer["compiler"]) == content(captured[str(compiler)])
            and content(producer["cold"]) == content(captured[str(cold_report)]),
            "native wheel producer changed its actual wheel/compiler/cold input")
    cold_raw, compiler_raw = cold_report.read_bytes(), compiler.read_bytes()
    require(json.loads(cold_raw)["schema"] == NATIVE_SCHEMA, "default wheel used another cold profile")
    admitted = admit_cold_build(compiler_raw, cold_raw)
    dispatch = producer["dispatch_qualification"]
    if type(dispatch) is dict and set(dispatch) >= {"path", "bytes", "sha256"}:
        path = Path(dispatch["path"]).absolute()
        captured[str(path)] = fingerprint(path)
        require(content(captured[str(path)]) == content(dispatch), "dispatch qualification changed")
        dispatch = json.loads(path.read_bytes())
    require(type(dispatch) is dict
            and all(dispatch.get(key) is True for key in (
                "passed", "exact_native_v2_cold_admitted",
                "ordinary_reproduced_equal", "source_seed_reproduces_current_B3"))
            and dispatch["source_manifest"] == admitted,
            "native wheel lost its complete cold, original-dispatch or B3 reproduction gate")
    expected = {}
    for row in producer["wheel_members"]:
        require(set(row) == {"name", "mode", "bytes", "sha256"} and row["name"] not in expected,
                "native wheel producer has an ambiguous target inventory")
        expected[row["name"]] = {key: row[key] for key in ("mode", "bytes", "sha256")}
    actual = verify_native_wheel(wheel, required_profile="collection", expected_archive_members=expected)
    require(content(producer["wheel_dispatch"]) == content(actual["members"]["hia"])
            and actual["provenance"]["package_sha256"] == producer["package"]["sha256"]
            and actual["provenance"]["package_bytes"] == producer["package"]["bytes"],
            "native wheel archive differs from source-qualified dispatch or package")
    for name, digest in admitted.items():
        path = source / name
        captured[str(path)] = fingerprint(path)
        require(captured[str(path)]["sha256"] == digest, "native wheel current source changed: " + name)
    require(fingerprint(producer_path) == captured[str(producer_path)],
            "native wheel producer report changed during admission")
    return producer, dispatch, actual, captured


def installation(source, wheel, producer_path, compiler, cold_report, ordinary_cli, output):
    from tools.build_hia_native_distribution import fingerprint, DIST, SCRIPTS
    output.mkdir(mode=0o700, exist_ok=False)
    report = {"schema": SCHEMA, "scope": "COMPLETE_NATIVE_WHEEL_PIP_INSTALL_AND_ORIGINAL_7_CLI",
              "passed": False, "whole_native_delivery_qualified": False,
              "python_import_api_provided": False, "worker_business_qualified": False}
    save(output / "result.json", report)
    try:
        producer, dispatch, archive, captures = producer_inputs(
            source, wheel, producer_path, compiler, cold_report)
        captures[str(ordinary_cli)] = fingerprint(ordinary_cli)
        require(content(captures[str(ordinary_cli)]) == dispatch["ordinary_dispatch"],
                "ordinary CLI is not the source-reproduced native dispatcher")
        report.update(producer=content(fingerprint(producer_path)), archive=archive)
        target = output / "installed"
        pip = capture(output, "pip-install", [
            sys.executable, "-B", "-m", "pip", "--disable-pip-version-check", "--no-input",
            "install", "--no-deps", "--no-index", "--no-compile", "--target", target, wheel], timeout=60)
        require(pip["returncode"] == 0, "pip failed to install the actual native wheel")
        expected = {"bin/" + name: row for name, row in archive["members"].items()}
        import zipfile
        with zipfile.ZipFile(wheel) as zipped:
            for info in zipped.infolist():
                if not info.filename.startswith(SCRIPTS):
                    expected[info.filename] = pin(zipped.read(info))
        additions = {DIST + "/" + name for name in ("INSTALLER", "REQUESTED", "direct_url.json")}
        disk = {}
        for path in target.rglob("*"):
            if path.is_dir():
                continue
            require(path.is_file() and not path.is_symlink(), "pip installed a redirected member")
            relative = path.relative_to(target).as_posix()
            require(not relative.lower().endswith((".py", ".pyc", ".pyo", ".pth", ".rs", ".sh")),
                    "default installation contains a hosted language file")
            disk[relative] = fingerprint(path)
        require(set(disk) == set(expected) | additions, "pip installed an incomplete or expanded native inventory")
        for name, before in expected.items():
            if name != DIST + "/RECORD":
                require(content(disk[name]) == content(before), "pip changed a complete native member: " + name)
            if name.startswith("bin/"):
                require(bool(disk[name]["mode"] & 0o111) == bool(before["mode"] & 0o111),
                        "pip changed a native member's executable status")
        require((target / DIST / "INSTALLER").read_bytes() == b"pip\n"
                and (target / DIST / "REQUESTED").read_bytes() == b"",
                "pip installation metadata differs")
        direct = json.loads((target / DIST / "direct_url.json").read_bytes())
        require(direct.get("url") == wheel.as_uri()
                and direct.get("archive_info", {}).get("hashes", {}).get("sha256") == archive["wheel"]["sha256"],
                "pip did not bind the actual native wheel")
        sample = source / "examples/hia_bootstrap/native_wheel_request.hepta"
        require(sample.relative_to(source).as_posix() in dispatch["source_manifest"],
                "original CLI sample is outside the admitted source")
        cases = (("help", ["--help"]), ("version", ["--version"]),
                 ("capabilities", ["capabilities"]), ("catalog", ["catalog"]),
                 ("bad-command", ["missing-action"]),
                 ("check-assembly", ["check-assembly", str(sample)]),
                 ("import-assembly", ["import-assembly", str(sample)]))
        cli = []
        for name, args in cases:
            before = capture(output, name + "-ordinary", [ordinary_cli, *args], native=True)
            after = capture(output, name + "-installed", [target / "bin/hia", *args], native=True)
            equal = all(before[key] == after[key] for key in ("returncode", "stdout", "stderr"))
            row = {"name": name, "equal": equal, "ordinary": before, "installed": after}
            cli.append(row)
            report["cli"] = cli
            save(output / "result.json", report)
            require(equal and (name == "bad-command" or before["returncode"] == 0),
                    "installed native CLI differs in the original case: " + name)
        for path, before in captures.items():
            require(fingerprint(path) == before, "native qualification input changed at terminal readback")
        report.update(passed=True, pip=pip, installed_members=len(disk), command_members=len(archive["members"]),
                      all_installed_native_members_identical=True, no_hosted_runtime_files=True,
                      original_cli_cases=7, terminal_inputs_unchanged=True,
                      installed={name: content(row) for name, row in disk.items()})
        return report
    except BaseException:
        report["error"] = traceback.format_exc()
        raise
    finally:
        save(output / "result.json", report)


def build_defaults(source, output, *, reuse_cold_for_false=False):
    from tools import hia_wheel_backend as backend
    from tools import build_hia_native_distribution as adapter
    from tools import build_hia_reference_release as reference
    from tools.hia_cold_compiler import read_cold_build_inputs

    require(Path(backend.__file__).resolve() == source / "tools/hia_wheel_backend.py"
            and Path(adapter.__file__).resolve() == source / "tools/build_hia_native_distribution.py",
            "default qualification imported another source tree")
    head = subprocess.check_output(["/usr/bin/git", "rev-parse", "HEAD"], cwd=source, text=True).strip()
    source_pins = {name: adapter.fingerprint(source / name) for name in (
        "tools/hia_wheel_backend.py", "tools/build_hia_native_distribution.py",
        "tools/build_hia_native_command_wheel.py", "tools/hia_native_sdist.py",
        "tools/qualify_hia_native_default_distribution.py")}
    report = {"schema": SCHEMA, "scope": "ACTUAL_PUBLIC_PEP517_DEFAULT_AND_FALSE_NATIVE_BUILDS",
              "source_head": head, "passed": False, "cases": [],
              "whole_native_delivery_qualified": False, "worker_business_qualified": False,
              "source_inputs": {name: content(row) for name, row in source_pins.items()}}
    save(output / "result.json", report)
    first_inputs = None
    original_build = adapter.build
    original_reference_build = reference.build
    original_select = backend._select_cold_inputs
    reference_calls = []
    for label, explicit in (("omitted", False), ("explicit-false", True)):
        case = output / label
        case.mkdir(mode=0o700)
        calls, temporary_paths, selected = [], [], []
        class RetainedDirectory:
            def __init__(self, prefix):
                require(prefix == "hia-wheel-", "unexpected backend temporary domain")
                self.path = case / ("work-" + str(len(temporary_paths)))
                self.path.mkdir(mode=0o700)
                temporary_paths.append(self.path)
            def __enter__(self):
                return str(self.path)
            def __exit__(self, *_):
                return False
        def observed_select(work):
            if explicit and reuse_cold_for_false:
                require(first_inputs is not None, "no qualified first default cold to reuse")
                inputs = read_cold_build_inputs(first_inputs[1])
                require(inputs.compiler == first_inputs[0] and inputs.source_head == head,
                        "reused cold is not the exact current complete physical campaign")
                inputs.unchanged()
                value = first_inputs
            else:
                value = original_select(work)
            selected.append(tuple(map(Path, value)))
            return value
        def observed_build(*args, **kwargs):
            row = {"args": list(map(str, args)), "kwargs": kwargs,
                   "executed_adapter_source": content(adapter.fingerprint(Path(adapter.__file__))),
                   "returned": False}
            calls.append(row)
            value = original_build(*args, **kwargs)
            row.update(returned=True, wheel=str(value), wheel_pin=content(adapter.fingerprint(value)))
            return value
        def observed_reference(*args, **kwargs):
            reference_calls.append({"args": list(map(str, args)), "kwargs": kwargs})
            return original_reference_build(*args, **kwargs)
        try:
            wheels = case / "wheels"
            wheels.mkdir()
            with patch.object(backend, "TemporaryDirectory", RetainedDirectory), \
                    patch.object(backend, "_select_cold_inputs", observed_select), \
                    patch.object(adapter, "build", observed_build), \
                    patch.object(reference, "build", observed_reference):
                if explicit:
                    name = backend.build_wheel(str(wheels), config_settings={"hia.reference-wheel": "false"})
                else:
                    name = backend.build_wheel(str(wheels))
            require(not reference_calls and len(calls) == len(selected) == len(temporary_paths) == 1 and calls[0]["returned"],
                    "public default did not execute exactly one actual native adapter")
            if first_inputs is None:
                first_inputs = selected[0]
            compiler, cold = selected[0]
            construction = temporary_paths[0] / "release"
            native_report = construction / "wheel/build.json"
            actual_build = json.loads((construction / "build.json").read_bytes())
            require(actual_build.get("passed") is True and actual_build["profile"] ==
                    "complete-native-command-distribution", "actual default adapter did not pass")
            package = construction / "release/store.hiapack"
            package_pin = adapter.fingerprint(package)
            installer = construction / "source-bootstrap/hia-release-set"
            depot = case / "ordinary-depot"
            depot.mkdir(mode=0o700, exist_ok=False)
            installed = capture(case, "ordinary-native-install",
                                [installer, "install", depot, package_pin["sha256"]],
                                input_path=package, native=True, timeout=60)
            require(installed["returncode"] == 0 and installed["stderr"]["bytes"] == 0,
                    "source-bound ordinary release installation failed")
            ordinary_cli = depot / package_pin["sha256"] / "hia"
            artifact = installation(source, wheels / name, native_report, compiler, cold,
                                    ordinary_cli, case / "artifact-gate")
            report["cases"].append({
                "name": label, "config_settings_supplied": explicit,
                "config_settings": {"hia.reference-wheel": "false"} if explicit else None,
                "actual_native_adapter_calls": calls, "observed_reference_calls": list(reference_calls), "native_build_report": content(adapter.fingerprint(construction / "build.json")),
                "native_wheel_report": content(adapter.fingerprint(native_report)),
                "actual_cold": content(adapter.fingerprint(cold)),
                "actual_compiler": content(adapter.fingerprint(compiler)),
                "qualified_first_cold_reused": bool(explicit and reuse_cold_for_false),
                "ordinary_installation": installed, "artifact_gate": artifact,
            })
            save(output / "result.json", report)
        except BaseException:
            report["error"] = traceback.format_exc()
            save(output / "result.json", report)
            raise
    require(len(report["cases"]) == 2 and all(row["artifact_gate"]["passed"] for row in report["cases"]),
            "default qualification omitted a public caller profile")
    for name, before in source_pins.items():
        require(adapter.fingerprint(source / name) == before, "default caller source changed")
    require(subprocess.check_output(["/usr/bin/git", "rev-parse", "HEAD"], cwd=source,
                                   text=True).strip() == head, "default source commit changed")
    if reuse_cold_for_false:
        require(report["cases"][0]["artifact_gate"]["archive"]["wheel"] ==
                report["cases"][1]["artifact_gate"]["archive"]["wheel"],
                "same-input default and false builds produced different complete wheels")
    report.update(passed=True, public_default_calls=2, actual_native_builds=2,
                  reference_build_called=bool(reference_calls), terminal_source_unchanged=True)
    save(output / "result.json", report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--build-default", action="store_true")
    parser.add_argument("--reuse-cold-for-false", action="store_true")
    for name in ("wheel", "native-wheel-report", "compiler", "cold-report", "ordinary-cli"):
        parser.add_argument("--" + name, type=Path)
    args = parser.parse_args()
    source = args.source.resolve(strict=True)
    require((source / "tools/qualify_hia_native_default_distribution.py").read_bytes() ==
            Path(__file__).read_bytes(), "default qualifier loaded a different physical source")
    sys.path.insert(0, str(source))
    output = args.output.absolute()
    if args.build_default:
        output.mkdir(mode=0o700, parents=True, exist_ok=False)
        require(all(getattr(args, n) is None for n in (
            "wheel", "native_wheel_report", "compiler", "cold_report", "ordinary_cli")),
            "default build gate cannot be replaced by a supplied artifact")
        result = build_defaults(source, output, reuse_cold_for_false=args.reuse_cold_for_false)
    else:
        require(not args.reuse_cold_for_false, "cold reuse applies only to actual default builds")
        values = [getattr(args, n) for n in (
            "wheel", "native_wheel_report", "compiler", "cold_report", "ordinary_cli")]
        require(all(value is not None for value in values), "artifact readback requires all physical inputs")
        result = installation(source, *(value.absolute() for value in values), output)
    print(json.dumps({"passed": result["passed"], "scope": result["scope"],
                      "report": str(output / "result.json"),
                      "whole_native_delivery_qualified": False}), flush=True)


if __name__ == "__main__":
    main()

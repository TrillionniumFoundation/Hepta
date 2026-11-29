"""Build a native NDU component wheel, install it with pip, and run the retained gate.

This is an explicit component qualification. The production integration lives in
build_hia_default_release; matching cold and the complete distribution retain
their own gates. The retained installed RUNNER is executed without edits.
"""
from pathlib import Path
from hashlib import sha256
import argparse
import ast
import base64
import csv
import io
import json
import os
import stat
import subprocess
import sys
import time
import traceback
import zipfile


def encoded(value):
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()


def snapshot(root, *, all_files=False):
    result = {}
    for path in sorted(root.rglob("*")):
        if not all_files and ("__pycache__" in path.parts or path.name.endswith(".pyc")):
            continue
        if path.is_file() or path.is_symlink():
            info = path.lstat()
            if not stat.S_ISREG(info.st_mode):
                raise ValueError("component input is not a physical file: " + str(path))
            raw = path.read_bytes()
            result[str(path.relative_to(root))] = {
                "bytes": len(raw), "sha256": sha256(raw).hexdigest(),
                "mode": stat.S_IMODE(info.st_mode)}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--source-build", type=Path, required=True)
    parser.add_argument("--normalizer", type=Path, required=True)
    parser.add_argument("--python", type=Path, required=True)
    parser.add_argument("--pip-python", type=Path, help="installer interpreter; the retained gate still uses --python")
    args = parser.parse_args()
    root = args.source.resolve(strict=True)
    pip_python = args.python if args.pip_python is None else args.pip_python
    output = args.output.resolve()
    output.mkdir(mode=0o700)
    os.umask(0o022)
    if any(name == "hepta" or name.startswith("hepta.") for name in sys.modules):
        raise ValueError("native NDU component wheel needs a fresh selected-source process")
    sys.path.insert(0, str(root))
    from tools.hia_ndu_package import CONTRACTS, stage_native_members
    from tools.build_hia_source_build import _run_captured
    from tools.build_hia_default_release import _wheel_record_images, _write_wheel

    before = snapshot(root)
    (output / "source-before.json").write_bytes(encoded(before))
    admitted = {name: row["sha256"] for name, row in before.items()}
    captured = {}
    def take(path):
        path = Path(path)
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode):
            raise ValueError("component input must be regular: " + str(path))
        value = (path.read_bytes(), stat.S_IMODE(info.st_mode))
        if path in captured and captured[path] != value:
            raise ValueError("component input changed: " + str(path))
        captured[path] = value
        return value[0]
    take(Path(__file__))
    compiler = take(args.compiler)
    seed = take(args.source_build)
    take(args.normalizer)
    prerequisites = {
        str(path): {"bytes": len(raw), "sha256": sha256(raw).hexdigest(), "mode": mode}
        for path, (raw, mode) in captured.items()}
    (output / "prerequisites.json").write_bytes(encoded(prerequisites))
    calls = []
    cas = output / "native-calls"
    cas.mkdir(mode=0o700)
    def retain(raw):
        digest = sha256(raw).hexdigest()
        path = cas / digest
        if path.exists():
            if path.read_bytes() != raw:
                raise ValueError("native-call CAS collision")
        else:
            path.write_bytes(raw)
        return {"bytes": len(raw), "sha256": digest}
    def call(program, operation, wire):
        start = time.monotonic()
        result = _run_captured(program, operation, wire, output)
        row = {"ordinal": len(calls), "operation": operation,
               "program": retain(program), "input": retain(wire),
               "stdout": retain(result.stdout), "stderr": retain(result.stderr),
               "returncode": result.returncode, "seconds": time.monotonic() - start}
        calls.append(row)
        (output / "native-calls.json").write_bytes(encoded(calls))
        if result.returncode or result.stderr or not result.stdout:
            raise ValueError("production native constructor refused: " + str(row))
        return result.stdout

    files = {}
    for path in sorted((root / "hepta").rglob("*.py")):
        if "_data" in path.parts:
            continue
        name = str(path.relative_to(root))
        raw = take(path)
        files[name] = raw
        files["hepta/_data/" + name] = raw
    native_sources = {}
    for name, digest in CONTRACTS:
        raw = take(root / name)
        if sha256(raw).hexdigest() != digest:
            raise ValueError("original NDU whole contract changed")
        files["hepta/_data/" + name] = raw
        for relative, pin in json.loads(raw)["source_files"].items():
            if relative in native_sources and native_sources[relative] != pin:
                raise ValueError("original source contracts disagree")
            native_sources[relative] = pin
    if len(native_sources) != 89:
        raise ValueError("the complete NDU source domain changed")
    for name, pin in sorted(native_sources.items()):
        raw = take(root / name)
        if sha256(raw).hexdigest() != pin:
            raise ValueError("original NDU source differs")
        files["hepta/_data/" + name] = raw
    started = time.monotonic()
    report = {"schema": "hepta.hia.ndu-native-component-wheel.v1",
              "scope": "DEVELOPMENT_ONLY_COMPONENT_WHEEL",
              "matching_current_cold": False, "whole_native_delivery_qualified": False}
    package = None
    wheel = None
    wheel_pin = None
    try:
        package, _ = stage_native_members(
            output / "construction", args.compiler, None, admitted,
            (seed, None, call), args.normalizer, files)
        (output / "native-package-report.json").write_bytes(encoded(package.report))
        print("NATIVE_PACKAGE_ADMISSION", len(package.members), flush=True)
        distribution = "hepta_ndu_native_package_probe-1.0.dist-info"
        files[distribution + "/METADATA"] = (
            b"Metadata-Version: 2.1\nName: hepta-ndu-native-package-probe\nVersion: 1.0\n")
        files[distribution + "/WHEEL"] = (
            b"Wheel-Version: 1.0\nGenerator: hia-ndu-native-component-wheel-v1\n"
            b"Root-Is-Purelib: false\nTag: py3-none-linux_x86_64\n")
        files.update(package.members)
        images = _wheel_record_images(output / "wheel-images", args.compiler, admitted, None)
        wheel = output / "hepta_ndu_native_package_probe-1.0-py3-none-linux_x86_64.whl"
        members = _write_wheel(wheel, files, distribution, images, ndu_members=package)
        wheel_pin = sha256(wheel.read_bytes()).hexdigest()
        (output / "wheel-members.json").write_bytes(encoded(members))
        print("NATIVE_COMPLETE_WHEEL", len(members), wheel.stat().st_size, flush=True)

        installed = output / "installed"
        installed.mkdir(mode=0o700)
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PIP_DISABLE_PIP_VERSION_CHECK="1")
        pip_identity = subprocess.run(
            [str(pip_python), "-I", "-B", "-c",
             "import sys,pip,json,hashlib,pathlib; p=pathlib.Path(pip.__file__);"
             "print(json.dumps({'python':sys.version,'executable':sys.executable,"
             "'pip_version':pip.__version__,'pip_file':str(p),'pip_sha256':hashlib.sha256(p.read_bytes()).hexdigest()}))"],
            capture_output=True, timeout=30, env=env)
        (output / "pip-identity.stdout").write_bytes(pip_identity.stdout)
        (output / "pip-identity.stderr").write_bytes(pip_identity.stderr)
        pip_identity.check_returncode()
        argv = [str(pip_python), "-I", "-B", "-m", "pip",
                "--disable-pip-version-check", "--no-input", "install",
                "--no-index", "--no-deps", "--no-compile", "--target", str(installed), str(wheel)]
        (output / "pip-intent.json").write_bytes(encoded({"argv": argv, "timeout_s": 60}))
        begin = time.monotonic()
        with (output / "pip.stdout").open("wb") as stdout, (output / "pip.stderr").open("wb") as stderr:
            install = subprocess.run(argv, stdout=stdout, stderr=stderr, timeout=60, env=env, cwd=output)
        (output / "pip-terminal.json").write_bytes(encoded({
            "returncode": install.returncode, "seconds": time.monotonic() - begin}))
        install.check_returncode()
        expected = set(members)
        additions = {distribution + "/" + name for name in ("INSTALLER", "REQUESTED", "direct_url.json")}
        actual = snapshot(installed, all_files=True)
        if set(actual) != expected | additions:
            raise ValueError("pip installed an incomplete or extra component inventory: "
                             + repr((sorted(set(actual) - expected - additions),
                                     sorted(expected - set(actual)))))
        record_name = distribution + "/RECORD"
        for name, raw in files.items():
            if name != record_name and (installed / name).read_bytes() != raw:
                raise ValueError("pip changed a complete wheel member: " + name)
        if (installed / (distribution + "/INSTALLER")).read_bytes() != b"pip\n":
            raise ValueError("pip installer identity differs")
        if (installed / (distribution + "/REQUESTED")).read_bytes() != b"":
            raise ValueError("pip requested marker differs")
        direct = json.loads((installed / (distribution + "/direct_url.json")).read_bytes())
        if direct.get("url") != wheel.as_uri() or direct.get("archive_info", {}).get("hashes", {}).get("sha256") != wheel_pin:
            raise ValueError("pip did not bind its exact input wheel")
        record_rows = list(csv.reader(io.StringIO((installed / record_name).read_text())))
        if len(record_rows) != len(actual) or len({row[0] for row in record_rows}) != len(actual):
            raise ValueError("installed RECORD repeats or omits a member")
        if {row[0] for row in record_rows} != set(actual):
            raise ValueError("installed RECORD has an incomplete inventory")
        for name, digest, size in record_rows:
            if name == record_name:
                if digest or size:
                    raise ValueError("installed RECORD self entry changed")
                continue
            raw = (installed / name).read_bytes()
            expected_hash = "sha256=" + base64.urlsafe_b64encode(sha256(raw).digest()).rstrip(b"=").decode()
            if digest != expected_hash or size != str(len(raw)):
                raise ValueError("installed RECORD does not bind complete bytes: " + name)
        modes = {}
        with zipfile.ZipFile(wheel) as archive:
            for name, mode in package.modes.items():
                disk_mode = actual[name]["mode"]
                wanted = 0o755 if mode & 0o111 else 0o644
                if archive.getinfo(name).external_attr >> 16 != stat.S_IFREG | mode or disk_mode != wanted:
                    raise ValueError("ZIP or actual pip resource mode differs: " + name)
                modes[name] = {"zip_mode": mode, "pip_installed_mode": disk_mode,
                               "whole_bytes_equal": True}
        (output / "pip-resource-modes.json").write_bytes(encoded({
            "exact_zip_modes_preserved": True, "pip_umask": 0o022,
            "pip_does_not_copy_exact_readonly_zip_modes": True, "members": modes}))
        (output / "installed-before.json").write_bytes(encoded(actual))
        print("ACTUAL_PIP_RECORD", len(actual), flush=True)

        retained_path = root / "tools/qualify_hia_ndu_rank_installed.py"
        retained_raw = take(retained_path)
        module = ast.parse(retained_raw)
        values = [ast.literal_eval(node.value) for node in module.body
                  if isinstance(node, ast.Assign)
                  and any(isinstance(target, ast.Name) and target.id == "RUNNER" for target in node.targets)]
        if len(values) != 1 or type(values[0]) is not str:
            raise ValueError("retained installed qualification has no exact RUNNER")
        runner_text = values[0]
        for name in ("tests/test_hia_ndu_optimizer.py", "tests/test_hia_ndu_persistent_ranker.py",
                     "tests/test_hia_ndu_scalar_selection.py", "tools/qualify_hia_ndu_prepared_ranker.py"):
            take(root / name)
        gate = output / "original-installed-gate"
        gate.mkdir(mode=0o700)
        runner = gate / "run.py"
        runner.write_text(runner_text)
        argv = [str(args.python), "-I", "-B", str(runner), str(installed), str(root), str(gate)]
        (gate / "intent.json").write_bytes(encoded({
            "argv": argv, "outer_budget_s": 180, "retained_runner_sha256": sha256(runner_text.encode()).hexdigest(),
            "retained_whole_qualifier_sha256": sha256(retained_raw).hexdigest(),
            "retained_runner_unchanged": True}))
        begin = time.monotonic()
        with (gate / "stdout").open("wb") as stdout, (gate / "stderr").open("wb") as stderr:
            tested = subprocess.run(argv, stdout=stdout, stderr=stderr, timeout=180, cwd=gate, env=env)
        (gate / "terminal.json").write_bytes(encoded({
            "returncode": tested.returncode, "seconds": time.monotonic() - begin, "outer_budget_s": 180}))
        installed_after = snapshot(installed, all_files=True)
        (output / "installed-after.json").write_bytes(encoded(installed_after))
        if installed_after != actual:
            raise ValueError("retained controls did not restore all installed bytes and modes")
        tested.check_returncode()
        original = json.loads((gate / "report.json").read_bytes())
        if original.get("passed") is not True or original["current_methods"]["tests_run"] != 17:
            raise ValueError("the complete retained installed methods did not pass")
        if len(original["default_entries"]) != 3 or not all(row["passed"] for row in original["default_entries"]):
            raise ValueError("an actual default entry did not pass")
        if runner.read_text() != runner_text:
            raise ValueError("retained installed runner changed")
        if len(original["rank_mutation_controls"]) != 97 or not all(
                row["refused"] for row in original["rank_mutation_controls"]):
            raise ValueError("retained installed mutation controls are incomplete")
        report.update(status="PASS", wheel={"path": str(wheel), "bytes": wheel.stat().st_size, "sha256": wheel_pin},
                      wheel_members=len(members), installed_members=len(actual),
                      original_installed_methods=17, original_unchanged_methods=16,
                      explicit_native_hello_successor_methods=1, default_entries=3,
                      retained_runner_unchanged=True, installed_bytes_modes_restored=True,
                      source_tree_fallback_used=False, native_source_kit_calls=len(calls),
                      rank_mutation_controls=len(original["rank_mutation_controls"]))
    except BaseException as error:
        report.update(status="FAIL", error=type(error).__name__ + ": " + str(error))
        (output / "exception.txt").write_text(traceback.format_exc())
        traceback.print_exc()
    finally:
        after = snapshot(root)
        (output / "source-after.json").write_bytes(encoded(after))
        stable = before == after
        for path, (raw, mode) in captured.items():
            stable = stable and path.read_bytes() == raw and stat.S_IMODE(path.lstat().st_mode) == mode
        if package is not None:
            try:
                package.verify_unchanged()
            except BaseException as error:
                stable = False
                report["terminal_capture_error"] = str(error)
        if wheel is not None and wheel_pin is not None:
            stable = stable and sha256(wheel.read_bytes()).hexdigest() == wheel_pin
        report["physical_inputs_unchanged"] = stable
        report["seconds"] = time.monotonic() - started
        (output / "result.json").write_bytes(encoded(report))
        print("NDU_WHEEL_TERMINAL", json.dumps(report), flush=True)
    return 0 if report.get("status") == "PASS" and report["physical_inputs_unchanged"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

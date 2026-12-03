"""Execute original release-install controls on one actual installed native image.

The existing Native5 suite remains separate and unchanged. This observer consumes
its fully retained packages and runs the installed wheel's hia-release bytes using
the original sealed-memfd child and original 120-second + 3-second owner. It never
constructs package bytes, compiles a helper, substitutes cold reports, or grants
whole-distribution qualification.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import time
import traceback

D6_HEAD = "c981ee2e9a51406803735c230177321c5cdf59b4"
D6_TREE = "77e7e208f67ed5cfd6369548164e316feaf8cc17"
SCHEMA = "hepta.hia.installed-exec-release-binding.v1"
PIN_NAMES = ("cold", "index", "compiler", "wheel", "producer", "installation",
             "ordinary_release", "installed_release", "five_connection")

def require(ok, message):
    if not ok:
        raise AssertionError(message)

def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}

def content(row):
    return {key: row[key] for key in ("bytes", "sha256")}

def write(path, raw):
    with Path(path).open("xb") as stream:
        require(stream.write(raw) == len(raw), "short observation write")
        stream.flush()
        os.fsync(stream.fileno())

def wire(value):
    return (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()

def closed_binding(value):
    require(type(value) is dict and set(value) ==
            {"schema", "campaign", "source", *PIN_NAMES}, "closed binding fields differ")
    require(value["schema"] == SCHEMA and value["campaign"] == "canonical-E",
            "original canonical E binding required")
    source = value["source"]
    require(type(source) is dict and set(source) == {"path", "head", "tree"}
            and source["head"] == D6_HEAD and source["tree"] == D6_TREE,
            "exact D6 source identity differs")
    require(type(source["path"]) is str and Path(source["path"]).is_absolute(),
            "source must be an absolute physical path")
    for name in PIN_NAMES:
        row = value[name]
        require(type(row) is dict and set(row) == {"path", "bytes", "sha256"}
                and type(row["path"]) is str and Path(row["path"]).is_absolute()
                and type(row["bytes"]) is int and row["bytes"] > 0
                and type(row["sha256"]) is str
                and re.fullmatch("[0-9a-f]{64}", row["sha256"]),
                "invalid exact physical pin: " + name)
    require(len({value[name]["path"] for name in PIN_NAMES}) == len(PIN_NAMES),
            "binding aliases distinct roles")
    return value

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binding", type=Path, required=True)
    parser.add_argument("--binding-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raw = args.binding.read_bytes()
    require(len(raw) <= 65536 and sha256(raw).hexdigest() == args.binding_sha256,
            "frozen binding bytes differ")
    binding = closed_binding(json.loads(raw))
    source = Path(binding["source"]["path"])
    output = args.output.absolute()
    require(not output.exists(), "preserve every original attempt; output must be new")
    output.mkdir(mode=0o700)
    write(output / "binding.json", raw)
    write(output / "observer.py", Path(__file__).read_bytes())
    report = {"schema": "hepta.hia.installed-exec-release-controls.v1",
              "status": "HOLD", "binding": pin(raw), "campaign": binding["campaign"],
              "source_head": D6_HEAD, "source_tree": D6_TREE,
              "whole_native_delivery_qualified": False,
              "exec_release_builder_is_a_distributed_role": False,
              "qualification_seconds": 120, "cleanup_seconds": 3,
              "candidate_package_bytes_constructed_by_observer": False,
              "helpers_compiled_by_observer": False}
    captured = {}
    cold_inputs = None
    run = None
    began = time.monotonic_ns()
    def git(*argv):
        p = subprocess.run(["/usr/bin/git", "-C", str(source), *argv],
                           stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, timeout=30, check=False,
                           env=dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_OPTIONAL_LOCKS="0"))
        require(p.returncode == 0 and not p.stderr, "source Git read failed")
        return p.stdout
    try:
        require(git("rev-parse", "HEAD").strip().decode() == D6_HEAD
                and git("rev-parse", "HEAD^{tree}").strip().decode() == D6_TREE
                and git("status", "--porcelain", "--untracked-files=all") == b"",
                "exact common source is not clean")
        sys.dont_write_bytecode = True
        sys.path.insert(0, str(source))
        from tools.build_hia_native_distribution import fingerprint, DIST
        from tools.qualify_hia_native_default_distribution import producer_inputs
        from tools.hia_cold_compiler import read_cold_build_inputs
        from tools.build_hia_json_preflight import current_sources
        from tools.qualify_hia_exec_release import Run, SECONDS, CLEANUP_SECONDS
        from tests.hia_exec_release_controls import exact_bundle, VALID_CASES, PROGRAM_INPUTS
        require(SECONDS == 120 and CLEANUP_SECONDS == 3,
                "original command ownership budget changed")

        def capture(path):
            path = Path(path).absolute()
            observed = fingerprint(path)
            old = captured.setdefault(str(path), observed)
            require(observed == old, "previously captured physical input changed: " + str(path))
            return observed
        paths = {name: Path(binding[name]["path"]) for name in PIN_NAMES}
        for name, path in paths.items():
            require(content(capture(path)) == content(binding[name]),
                    "frozen physical input differs: " + name)
        cold_inputs = read_cold_build_inputs(paths["cold"])
        require(cold_inputs.report_path.absolute() == paths["cold"]
                and cold_inputs.location_path.absolute() == paths["index"]
                and cold_inputs.compiler.absolute() == paths["compiler"]
                and cold_inputs.sources == current_sources(),
                "original E cold/index/compiler/source relationship differs")
        require(len(cold_inputs.generations) == 3, "three actual original generations required")
        for path, generation_raw in cold_inputs.generations:
            require(content(capture(path)) == pin(generation_raw)
                    == content(binding["compiler"]), "original B1/B2/B3 bytes differ")
        producer, dispatch, archive, producer_captures = producer_inputs(
            source, paths["wheel"], paths["producer"], paths["compiler"], paths["cold"])
        for path, expected in producer_captures.items():
            require(capture(path) == expected, "producer custody capture changed")
        role = archive["members"].get("hia-release")
        require(type(role) is dict and bool(role["mode"] & 0o111),
                "actual complete native wheel has no executable hia-release")
        install = json.loads(paths["installation"].read_bytes())
        require(install.get("schema") == "hepta.hia.native-default-pep517-install-qualification.v1"
                and install.get("scope") == "COMPLETE_NATIVE_WHEEL_PIP_INSTALL_AND_ORIGINAL_7_CLI"
                and all(install.get(k) is True for k in
                    ("passed", "all_installed_native_members_identical",
                     "no_hosted_runtime_files", "terminal_inputs_unchanged"))
                and install.get("original_cli_cases") == 7
                and install.get("producer") == content(binding["producer"])
                and install.get("archive") == archive,
                "original canonical installed-wheel gate differs")
        target = paths["installation"].parent / "installed"
        require(paths["installed_release"] == target / "bin/hia-release",
                "installed role is not the original gate's actual installed entry")
        require(paths["ordinary_release"].name == "hia-release"
                and paths["ordinary_release"].parent.name == producer["package"]["sha256"],
                "ordinary role is not in the source-qualified release digest directory")
        for name in ("ordinary_release", "installed_release"):
            require(content(capture(paths[name])) == content(role)
                    and bool(capture(paths[name])["mode"] & 0o111),
                    "actual release entry differs from wheel member: " + name)
        disk = {}
        for path in target.rglob("*"):
            require(not path.is_symlink(), "installed inventory contains redirected path")
            if path.is_dir():
                continue
            require(path.is_file(), "installed inventory contains special file")
            relative = path.relative_to(target).as_posix()
            disk[relative] = content(capture(path))
        require(disk == install["installed"]
                and len(disk) == install["installed_members"]
                and len(archive["members"]) == install["command_members"],
                "complete installed physical inventory differs from original result")
        direct = json.loads((target / DIST / "direct_url.json").read_bytes())
        require(direct.get("url") == paths["wheel"].as_uri()
                and direct.get("archive_info", {}).get("hashes", {}).get("sha256")
                    == binding["wheel"]["sha256"], "pip wheel custody changed")

        connection = json.loads(paths["five_connection"].read_bytes())
        require(connection.get("status") == "PASS_CANONICAL_CURRENT_COLD_EXEC_RELEASE_NATIVE5"
                and connection.get("source_head") == D6_HEAD
                and connection.get("source_tree") == D6_TREE
                and connection.get("development") is False
                and connection.get("tests") == {"run": 5, "failures": 0, "errors": 0, "skipped": 0}
                and connection.get("observed", {}).get("actual_owned_commands") == 44
                and connection.get("observed", {}).get("native_installed_program_executions") == 12,
                "unchanged original Native5 is not complete")
        for name in ("cold", "index", "compiler", "wheel"):
            require(content(connection["inputs"][name]) == content(binding[name])
                    and Path(connection["inputs"][name]["path"]) == paths[name],
                    "Native5 used a different canonical physical input: " + name)
        five = paths["five_connection"].parent / "native-five"
        native_raw = (five / "report.json").read_bytes()
        independent_raw = (five / "independent-readback/READBACK.json").read_bytes()
        require(pin(native_raw) == connection["producer_report"]
                and pin(independent_raw) == connection["independent_report"],
                "Native5 original report/readback changed")
        capture(five / "report.json")
        capture(five / "independent-readback/READBACK.json")
        native = json.loads(native_raw)
        require(native["status"] == "PASS_CURRENT_SOURCE_NATIVE_EXEC_RELEASE_FINITE"
                and native["development_only"] is False
                and not native["errors"] and not native["missing_commands"],
                "Native5 candidate package authority differs")
        command_rows = {row["id"]: row for row in native["commands"]}
        require(len(command_rows) == 44, "Native5 repeated command identities")
        fresh_installer = five / "installer-build/hia-release"
        require(content(capture(fresh_installer)) == content(role),
                "original Native5 installer bytes differ from actual distributed entry")
        original_raw = (five / "original-first/original.json").read_bytes()
        capture(five / "original-first/original.json")
        require(original_raw == (five / "original-second/original.json").read_bytes(),
                "Native5 fresh original records differ")
        capture(five / "original-second/original.json")
        reference = json.loads(original_raw)
        require(tuple(case["id"] for case in reference["cases"]) == VALID_CASES,
                "original reference case order changed")
        packages = {}
        for case in reference["cases"]:
            identity = case["id"]
            path = five / (identity + "-build") / "stdout.raw"
            payload = path.read_bytes()
            require(pin(payload) == content(command_rows[identity + "-build"]["stdout.raw"])
                    == content(capture(path)), "retained native package changed")
            members = exact_bundle(payload)
            require(members[0][2] == bytes.fromhex(case["source_hex"]),
                    "candidate package differs from the original complete source")
            packages[identity] = (payload, members)

        plan = ["original-first", "original-second"]
        for name in VALID_CASES:
            plan += [name + "-" + op for op in
                     ("install", "verify", *("exec-" + data for data in PROGRAM_INPUTS))]
        plan += ["existing-install", "existing-verify", "corrupt-verify", "restored-verify"]
        plan += ["copied-install", "copied-verify", *("copied-exec-" + x for x in PROGRAM_INPUTS)]
        require(len(plan) == 26 and len(set(plan)) == 26, "original supplemental control plan differs")
        write(output / "planned.json", wire(plan))
        report.update(actual_entry={"path": str(paths["installed_release"]), **role},
                      ordinary_entry={"path": str(paths["ordinary_release"]),
                                      **content(binding["ordinary_release"])},
                      original_native_five_installer_identical=True,
                      whole_installed_inventory_readback=True,
                      native_five_report=pin(native_raw), independent_native_five_report=pin(independent_raw),
                      execution_transport="original pinned installed bytes -> sealed memfd -> execve; PATH empty",
                      planned=plan)
        run = Run(output / "actual-entry-calls")
        require(run.original("original-first") == original_raw
                and run.original("original-second") == original_raw,
                "fresh original values differ before actual installed-entry calls")
        root_dir = run.directory / "releases"
        root_dir.mkdir(mode=0o700)
        results = {}
        for case in reference["cases"]:
            identity = case["id"]
            package, members = packages[identity]
            digest = sha256(package).hexdigest()
            depot = root_dir / identity
            depot.mkdir(mode=0o700)
            installed = depot / digest
            for operation in ("install", "verify"):
                row, out, err = run.execute(identity + "-" + operation, "source-to-installed-exec",
                    paths["installed_release"], package, (operation, str(depot), digest))
                run.success_owner(row, 0)
                require(err == b"" and json.loads(out) == {
                    "schema": "hepta.hia.release-install.v1", "sha256": digest,
                    "files": 2, "bytes": len(package), "published": operation == "install"},
                    "actual installed release entry receipt differs")
            for name, mode, member in members:
                path = installed / name.decode("ascii")
                require(run.capture(path) == member and stat.S_IMODE(path.stat().st_mode) == mode,
                        "actual installed member bytes or mode differs")
            require(stat.S_IMODE(installed.stat().st_mode) == 0o500
                    and sorted(p.name for p in installed.iterdir()) == ["program", "source.hepta"],
                    "actual installed release inventory differs")
            for expected in case["executions"]:
                row, out, err = run.execute(identity + "-exec-" + expected["input_hex"],
                    "source-to-installed-exec", installed / "program",
                    bytes.fromhex(expected["input_hex"]))
                run.success_owner(row, 0)
                require(err == b"" and out.hex() == expected["stdout_hex"],
                        "installed native program differs from complete original VM result")
            results[identity] = (depot, installed, package)

        depot, installed, package = results["assembly-echo"]
        digest = sha256(package).hexdigest()
        inode = installed.stat().st_ino
        for identity, operation, expected_rc in (
                ("existing-install", "install", 14), ("existing-verify", "verify", 0)):
            row, out, err = run.execute(identity, "no-replace-and-corruption",
                paths["installed_release"], package, (operation, str(depot), digest))
            run.success_owner(row, expected_rc)
            require(installed.stat().st_ino == inode, "existing release inode was replaced")
            if expected_rc:
                require(out == b"", "existing release was published twice")
            else:
                require(err == b"" and json.loads(out)["published"] is False,
                        "existing release read-only resolution differs")
        victim = installed / "source.hepta"
        original = victim.read_bytes()
        before_stat = victim.stat()
        run.remember(run.directory / "corruption-before.raw", original)
        victim.chmod(0o600)
        try:
            victim.write_bytes(original + b"\n")
            victim.chmod(0o400)
            changed = victim.read_bytes()
            changed_stat = victim.stat()
            require(changed == original + b"\n" and changed_stat.st_ino == before_stat.st_ino,
                    "test-owned corruption did not affect the captured inode")
            run.remember(run.directory / "corruption-during.raw", changed)
            row, out, err = run.execute("corrupt-verify", "no-replace-and-corruption",
                paths["installed_release"], package, ("verify", str(depot), digest))
            run.success_owner(row, 11)
            require(out == b"", "actual installed entry accepted changed source bytes")
        finally:
            victim.chmod(0o600)
            victim.write_bytes(original)
            victim.chmod(0o400)
        run.remember(run.directory / "corruption-restored.raw", victim.read_bytes())
        run.remember(run.directory / "corruption.json", wire({
            "path": str(victim), "inode_before": before_stat.st_ino,
            "inode_during": changed_stat.st_ino, "inode_restored": victim.stat().st_ino,
            "source_before": pin(original), "source_during": pin(changed),
            "source_restored": pin(victim.read_bytes()), "test_owned_control": True}))
        row, out, err = run.execute("restored-verify", "no-replace-and-corruption",
            paths["installed_release"], package, ("verify", str(depot), digest))
        run.success_owner(row, 0)
        require(err == b"" and json.loads(out)["published"] is False
                and victim.read_bytes() == original, "restored source failed original verify")
        copied = run.directory / "copied"
        copied.mkdir(mode=0o700)
        copied_release = run.remember(copied / "installer", run.capture(paths["installed_release"]))
        copied_release.chmod(0o500)
        copied_depot = copied / "releases"
        copied_depot.mkdir(mode=0o700)
        for operation in ("install", "verify"):
            row, out, err = run.execute("copied-" + operation, "copied-native-runtime",
                copied_release, package, (operation, str(copied_depot), digest))
            run.success_owner(row, 0)
            require(err == b"" and json.loads(out)["published"] is (operation == "install"),
                    "copied actual installed entry differs")
        for expected in reference["cases"][0]["executions"]:
            row, out, err = run.execute("copied-exec-" + expected["input_hex"], "copied-native-runtime",
                copied_depot / digest / "program", bytes.fromhex(expected["input_hex"]))
            run.success_owner(row, 0)
            require(err == b"" and out.hex() == expected["stdout_hex"],
                    "copied installed program differs from original VM")
        require([row["id"] for row in run.commands] == plan, "actual supplemental call plan differs")
        actual_entry_rows = [row for row in run.commands
                            if row.get("image", {}).get("path") == str(paths["installed_release"])]
        program_rows = [row for row in run.commands if "-exec-" in row["id"]]
        require(len(actual_entry_rows) == 10 and len(program_rows) == 12,
                "actual installed entry/program call count differs")
        require(all(content(row["image"]) == content(role) for row in actual_entry_rows),
                "actual execution image differs from wheel entry")
        report.update(status="PASS_ACTUAL_INSTALLED_RELEASE_ORIGINAL_CONTROLS",
                      observed={"actual_owned_commands": 26, "fresh_originals": 2,
                                "actual_installed_entry_calls": 10,
                                "copied_actual_installed_entry_calls": 2,
                                "actual_installed_program_executions": 12},
                      no_replace_and_changed_source_refused=True,
                      complete_frozen_original_outputs_equal=True)
    except Exception as exc:
        report.update(status="HOLD", error=type(exc).__name__ + ": " + str(exc),
                      traceback=traceback.format_exc())
    finally:
        try:
            if cold_inputs is not None:
                cold_inputs.unchanged()
            if run is not None:
                run.stable()
            if captured:
                from tools.build_hia_native_distribution import fingerprint
                for path, expected in captured.items():
                    require(fingerprint(path) == expected, "terminal physical input changed: " + path)
            require(git("rev-parse", "HEAD").strip().decode() == D6_HEAD
                    and git("status", "--porcelain", "--untracked-files=all") == b"",
                    "common source changed during installed-entry controls")
        except Exception:
            report["status"] = "HOLD"
            report["terminal_custody_error"] = traceback.format_exc()
        report["commands"] = [] if run is None else run.commands
        report["physical_inputs"] = captured
        report["wall_ns"] = time.monotonic_ns() - began
        result = wire(report)
        write(output / "RESULT.json", result)
        print(json.dumps({"status": report["status"], "result": str(output / "RESULT.json"),
                          **pin(result), "observed": report.get("observed"), "error": report.get("error")}))
    return 0 if report["status"] == "PASS_ACTUAL_INSTALLED_RELEASE_ORIGINAL_CONTROLS" else 1

if __name__ == "__main__":
    raise SystemExit(main())

"""Fresh local Linux x86-64 M3 development chain. All child budgets are unchanged."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

GEN = Path("experiments/hia_compiler_modules_v9_generations")
M0 = Path("experiments/hia_compiler_modules_v9_worker/build.py")
BUILDERS = {
    "m3": ("build_installation.py", "module-generation-manifest.json",
           "CURRENT_V9_GENERATION_INSTALLATION_PUBLISHED"),
    "core": ("build_core_profile.py", "module-generation-core-manifest.json",
             "CURRENT_M3_NATIVE_CORE_COMPOSITION_PUBLISHED"),
    "json": ("build_json_core_profile.py", "module-generation-json-core-manifest.json",
             "CURRENT_M3_NATIVE_JSON_CORE_COMPOSITION_PUBLISHED"),
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def exact(record, **expected):
    for key, value in expected.items():
        actual = record.get(key)
        require(type(actual) is type(value) and actual == value, f"unexpected {key}: {actual!r}")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def manifest(folder, result, name):
    path = folder / "installation-files" / name
    require(path.resolve(strict=True) == path and path.is_file(), "noncanonical manifest")
    pin = digest(path)
    exact(result, manifest=str(path), manifest_sha256=pin)
    return path, pin


def installation(stage, folder, result, head, interrupted):
    _, name, status = BUILDERS[stage]
    exact(result, head=head, controlled_interrupt_requested=interrupted,
          manifest_published=not interrupted, original_generation_native_calls_reconciled=175,
          original_guarded_storage_reconciled_after_ECHILD=True)
    if stage == "m3":
        exact(result, installation_native_calls_reconciled=16)
    else:
        exact(result, original_installation_native_calls_reconciled=16)
        if stage == "core":
            exact(result, core_native_calls_reconciled=1, actual_m3_core_compiler_executed=True)
        else:
            exact(result, original_core_native_calls_reconciled=1,
                  json_native_calls_reconciled=2, actual_m3_json_compiler_executed=True)
    if interrupted:
        exact(result, status="HOLD", reason="CONTROLLED_INTERRUPTION_OBSERVED_NOT_ADMITTED")
        for leaf in ("installation-files", ".installation-files-staging"):
            require(not os.path.lexists(folder / leaf), f"interruption left {leaf}")
        require("manifest" not in result and "manifest_sha256" not in result, "interrupted manifest")
        return None
    exact(result, status=status)
    return manifest(folder, result, name)


def check_checkout(root, head):
    require(root.is_absolute() and root.resolve(strict=True) == root, "canonical source root required")
    require(re.fullmatch("[0-9a-f]{40}", head), "exact source commit required")

    def git(*args):
        return subprocess.check_output(["git", "-C", root, *args], text=True).strip()

    require(git("rev-parse", "--show-toplevel") == str(root) and git("rev-parse", "HEAD") == head
            and not git("status", "--porcelain=v1"), "clean exact checkout required")
    check = subprocess.run(["git", "-C", root, "config", "--get-regexp", "remote.*.promisor"],
                           capture_output=True)
    require(check.returncode == 1 and not check.stdout, "ordinary non-promisor checkout required")


class Chain:
    def __init__(self, root, output, head):
        self.root, self.output, self.head = root, output, head
        self.rows = []
        self.env = dict(os.environ, TMPDIR=str(output / "tmp"))

    def call(self, label, script, args, report="report.json", *, site=False, interrupted=False):
        target = self.output / ("cold.json" if label == "cold" else label)
        receipt = target if label == "cold" else target / report
        command = [sys.executable, "-I", "-B"]
        if not site:
            command.append("-S")
        command.extend([str(self.root / script), *map(str, args), "--output", str(target)])
        start = time.monotonic_ns()
        row = {"step": label, "command": command}
        self.rows.append(row)
        print(f"start {label}", flush=True)
        with (self.output / (label + ".log")).open("xb") as log:
            child = subprocess.run(command, cwd=self.root, env=self.env, stdout=log, stderr=subprocess.STDOUT)
        row.update(returncode=child.returncode, elapsed_ns=time.monotonic_ns() - start)
        require(child.returncode == (1 if interrupted else 0), f"{label} exit {child.returncode}")
        raw = receipt.read_bytes()
        result = json.loads(raw)
        row.update(receipt=str(receipt.relative_to(self.output)), sha256=sha256(raw).hexdigest(),
                   status=result.get("status"))
        print(label, row["status"], flush=True)
        return result

    def build(self):
        cold = self.call("cold", "tools/replay_hia_selfhost_cold.py", [], site=True)
        exact(cold, status="COLD_SELFHOST_REPLAY_PASS", qualification_wall_limit_seconds=180)
        # The owner limits the nested child. Our independent installation
        # audit also counts cleanup, report reading and source rehashing.
        elapsed = cold.get("wall_elapsed_ns")
        require(type(elapsed) is int and 0 < elapsed < 180_000_000_000,
                "cold replay must finish in less than 180 seconds including source checks")
        require(len(cold["checks"]) == 11 and all(v is True for v in cold["checks"].values())
                and len(cold["generation_sha256"]) == 3 and len(set(cold["generation_sha256"])) == 1,
                "cold fixed point differs")
        result = self.call("m0", M0, ["--root", self.root, "--expected-head", self.head, "--cold",
                                     self.output / "cold.json"], "installation-result.json", site=True)
        exact(result, status="CURRENT_V9_MODULE_WORKER_INSTALLATION_PUBLISHED",
              original_owned_storage_reconciled_after_ECHILD=True, native_calls=38)
        path, pin = manifest(self.output / "m0", result, "module-manifest.json")
        initial = ["--module-manifest", path, "--module-manifest-sha256", pin]
        gen = self.output / "generations"
        result = self.call("generations", GEN / "run.py", [
            "--baseline-root", self.root, "--expected-baseline-head", self.head, *initial], "result.json")
        exact(result, status="EXPERIMENT_COMPLETED", completed_native_calls=175, completed_transitions=3,
              report_sha256=digest(gen / "report.json"))
        args = [*initial, "--generation-root", gen, "--expected-generation-inputs-sha256",
                digest(gen / "inputs.json"), "--expected-generation-result-sha256", digest(gen / "result.json")]
        manifests = {}
        for stage, (script, _, _) in BUILDERS.items():
            args.extend(["--expected-head", self.head])
            for interrupted in (True, False):
                label = stage + ("-interrupted" if interrupted else "")
                result = self.call(label, GEN / script, args + (["--interrupt-after-native"] if interrupted else []),
                                   "installation-result.json", interrupted=interrupted)
                selected = installation(stage, self.output / label, result, self.head, interrupted)
            path, pin = manifests[stage] = selected
            option = "--core-manifest" if stage == "core" else "--module-manifest"
            args = [option, path, option + "-sha256", pin]
        return manifests

    def observe(self, manifests):
        failures = []
        for stage, prefix in (("core", "core"), ("json", "json_core")):
            path, pin = manifests[stage]
            try:
                result = self.call(stage + "-controls", GEN / f"run_{prefix}_controls.py",
                                   ["--manifest", path, "--manifest-sha256", pin, "--expected-head", self.head])
                exact(result, status=f"ACTUAL_CURRENT_M3_NATIVE_{prefix.upper()}_CONTROLS_PASS")
            except (ValueError, OSError) as exc:
                failures.append(str(exc))
        for stage, prefix in (("m3", ""), ("core", "core_"), ("json", "json_core_")):
            path, pin = manifests[stage]
            try:
                result = self.call(stage + "-worker", GEN / f"run_{prefix}worker_qualification.py",
                                   ["--manifest", path, "--manifest-sha256", pin], site=True)
                variant = "NATIVE_" + prefix.upper() if prefix else ""
                exact(result, status=f"ACTUAL_INSTALLED_CURRENT_V9_GENERATION_{variant}WORKER_TOOL_PATH_PASS")
                exact(result["complete_compiler"], complete_compiler_object_emitted=True,
                      fresh_worker_request_replay_equal=True)
            except (ValueError, OSError) as exc:
                failures.append(str(exc))
        require(not failures, " | ".join(failures))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--expected-head", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    require(sys.flags.isolated and not sys.flags.no_site and sys.dont_write_bytecode and not sys.flags.optimize,
            "use isolated normal-site python -I -B")
    require(not any(k.startswith(("HEPTA_", "HIA_", "GIT_")) and k != "HEPTA_RUNTIME_JOB_ID"
                    for k in os.environ), "ambient selector")
    from jsonschema import Draft202012Validator
    require(callable(Draft202012Validator), "missing Worker schema support")
    check_checkout(args.root, args.expected_head)
    output = args.output
    require(output.is_absolute() and output.resolve() == output and not os.path.lexists(output)
            and args.root not in output.parents, "fresh canonical output outside source required")
    output.mkdir(mode=0o700)
    (output / "tmp").mkdir(mode=0o700)
    chain = Chain(args.root, output, args.expected_head)
    summary = {"schema": "hepta.audit.m3-local-chain.v1", "head": args.expected_head, "status": "HOLD",
               "driver_sha256": digest(Path(__file__)), "steps": chain.rows,
               "rust_mcp_exercised": False, "ssh_exercised": False, "active_service_changed": False}
    try:
        selected = chain.build()
        chain.observe(selected)
        for path, pin in selected.values():
            require(digest(path) == pin, "selected manifest changed")
        for row in chain.rows:
            require(digest(output / row["receipt"]) == row["sha256"], "child receipt changed")
        check_checkout(args.root, args.expected_head)
        summary["status"] = "LOCAL_M3_DEVELOPMENT_CHAIN_PASS"
    except Exception as exc:
        summary["error"] = str(exc)
        raise
    finally:
        with (output / "chain.json").open("x") as stream:
            json.dump(summary, stream, sort_keys=True, indent=2)
            stream.write("\n")
        print(summary["status"], flush=True)


if __name__ == "__main__":
    main()

"""Read a complete current F/D/R parent inside the original maintenance clock.

This is a separate profile. The historical 7fb/b0 admission entry points are
never called. Their unchanged physical-file/import helpers are reused only for
Hepta and original receipts. Runtime physical reads use two disjoint domains:
the reviewed SourceScope inventory and the fixed original-lifecycle-jobs-source
profile. No whole-Runtime traversal or fallback exists.

The source prelude and thirteen-file distribution reader grant no execution
qualification. A parent is returned only after the original outer, native,
lifecycle, Rust, package, installation, job and stream records all close.
Every check_parent performs another complete read under the same absolute
180-second owner interval. This module starts no business or model request.
"""
from __future__ import annotations

import base64
from copy import deepcopy
from hashlib import sha1, sha256
import io
import json
import os
from pathlib import Path
import re
import signal
import stat
import subprocess
import sys
import tarfile
import time

from tools import hia_maintenance_parent as primitives
from tools import hia_maintenance_current_sources as sources

SCHEMA = "hepta.hia.maintenance-current-qualified-parent.v1"
SELF = "tools/hia_maintenance_current_parent.py"
BOOTSTRAP_SOURCES = (
    "tools/hia_maintenance_parent.py",
    "tools/hia_maintenance_current_sources.py",
    SELF,
)
ENVIRONMENT = {"PATH": "/usr/local/bin:/usr/bin:/bin", "LANG": "C.UTF-8",
               "LC_ALL": "C.UTF-8", "PYTHONDONTWRITEBYTECODE": "1"}
MAX_OBJECT = 512 << 20
MAX_REPORT = 64 << 20
HIA_TOOLS = primitives.HIA_TOOLS
encoded, strict_json, pin, content = (primitives.encoded, primitives.strict_json,
                                    primitives.pin, primitives.content)
_SEAL = object()


def require(ok, message):
    if not ok:
        raise ValueError("E_HIA_MAINTENANCE_CURRENT_PARENT: " + message)


def same(left, right):
    return encoded(left) == encoded(right)


def complete_pin(row):
    require(type(row) is dict and type(row.get("bytes")) is int
            and 0 <= row["bytes"] <= MAX_OBJECT, "complete original input size")
    sources.digest(row.get("sha256"), 64)
    return {key: row[key] for key in ("bytes", "sha256")}


def source_clock(interval):
    return sources.clock(interval)


class ScopedPhysical(primitives.PhysicalInputs):
    """No Runtime path can reach an open call before its selected-domain gate."""
    def __init__(self, runtime, hepta_roots, campaign, runtime_inventory, interval):
        self.runtime = Path(runtime)
        self.hepta_roots = tuple(map(Path, hepta_roots))
        require(type(runtime_inventory) is dict and runtime_inventory,
                "actual captured Runtime inventory required")
        self.runtime_inventory = deepcopy(runtime_inventory)
        self.interval = deepcopy(interval)
        super().__init__((*self.hepta_roots, Path(campaign)))

    def permitted(self, path, *, directory=False):
        path = Path(path)
        require(path.is_absolute() and path.as_posix() == str(path)
                and all(part not in (".", "..") for part in path.parts),
                "canonical explicit physical input")
        if path.is_relative_to(self.runtime) and not any(
                path.is_relative_to(root) for root in self.hepta_roots):
            require(not directory, "Runtime directory traversal is not this reader's authority")
            name = path.relative_to(self.runtime).as_posix()
            require(name in self.runtime_inventory,
                    "Runtime input is outside the captured selected execution scope")
            return self.runtime_inventory[name]
        return None

    def read(self, path, maximum=MAX_OBJECT, *, mode=None, single_link=True):
        source_clock(self.interval)
        selected = self.permitted(path)
        raw = super().read(path, maximum, mode=mode, single_link=single_link)
        if selected is not None:
            require(same(pin(raw), complete_pin(selected)),
                    "selected Runtime complete bytes differ")
            if "git_blob" in selected:
                require(sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
                        == selected["git_blob"], "selected Runtime Git blob differs")
        source_clock(self.interval)
        return raw

    def names(self, path):
        source_clock(self.interval)
        self.permitted(path, directory=True)
        result = super().names(path)
        source_clock(self.interval)
        return result


def validate_outer(value, identities, runtime_scope):
    checks = {"complete_same_source_private_rust_release_admitted",
              "native_complete_consumer_passed", "rust_complete_consumer_passed",
              "terminal_declared_source_scopes_parent_and_release_unchanged"}
    claims = {"same_source_installed_rust_native_mcp_recovery": True,
        "real_fresh_agent": False, "final_loaded_candidate_bytes_proved": False,
        "general_runtime_host_replacement": False, "NDU_advantage_qualified": False,
        "historical_F_D_qualified": False, "production_activated": False}
    require(type(value) is dict
            and value.get("schema") == "hepta.runtime.current-rust-native-campaign.v1"
            and value.get("status") == "PASS" and value.get("cleanup_errors") == []
            and same(value.get("sources"), identities) and same(value.get("claims"), claims)
            and same(value.get("runtime_source_scope"), runtime_scope)
            and set(value.get("checks", {})) == checks
            and all(value["checks"][key] is True for key in checks),
            "complete current outer campaign has not passed in the same captured source scope")
    release = value.get("private_rust_release")
    require(type(release) is dict
            and release.get("source_commit") == identities["runtime"]["commit"]
            and release.get("source_tree") == identities["runtime"]["tree"],
            "outer campaign selected another official private Rust source")
    return complete_pin(release.get("archive")), complete_pin(release.get("manifest"))


def declared_sources(campaign, report, runtime_scope, hepta_inventory, audit):
    row = report.get("declared_source_scopes")
    raw = audit.expected(Path(campaign) / "declared-source-scopes.json", complete_pin(row), mode=0o600)
    value = strict_json(raw)
    require(type(value) is dict and set(value) == {"runtime_selected_scope", "hepta_complete_inventory"}
            and same(value["runtime_selected_scope"], runtime_scope)
            and same(value["hepta_complete_inventory"], hepta_inventory),
            "original selected Runtime and complete Hepta source custody differ")
    return pin(raw)


def same_scope(report, current):
    require(type(report) is dict and same(report.get("runtime_source_scope"), current),
            "original consumer used a different selected Runtime source scope")


def release_archive(raw, manifest_raw, files, outer_reader):
    require(type(raw) is bytes and 0 < len(raw) <= MAX_OBJECT,
            "complete original release archive required")
    require(type(files) is dict and files
            and sum(complete_pin(row)["bytes"] for row in files.values()) <= 1 << 30
            and all(type(row.get("mode")) is str and row["mode"] in ("0644", "0755")
                    for row in files.values()), "original complete release transport bounds")
    expected = {"hepta-runtime/" + outer_reader.archive_name(name): row
                for name, row in files.items()}
    expected["hepta-runtime/manifest.json"] = {**pin(manifest_raw), "mode": "0644"}
    directories = {str(parent) for name in expected for parent in Path(name).parents
                   if str(parent) != "."}
    seen, payloads = set(), set()
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r|gz") as archive:
        for member in archive:
            name = outer_reader.archive_name(member.name)
            require(name not in seen and not member.sparse
                    and set(member.pax_headers) <= {"mtime", "atime", "ctime", "path"},
                    "duplicate or unsupported original release archive member")
            seen.add(name)
            if member.isdir():
                require(name in directories and member.size == 0 and member.mode == 0o755,
                        "unexpected original release directory")
                continue
            require(member.isfile() and name in expected,
                    "original release contains an unregistered or linked member")
            row = expected[name]
            require(member.size == row["bytes"] and member.mode == int(row["mode"], 8),
                    "original release member size or mode differs")
            stream = archive.extractfile(member)
            require(stream is not None, "original release payload missing")
            data = stream.read(row["bytes"] + 1)
            require(same(pin(data), complete_pin(row)), "complete original release payload differs")
            if name == "hepta-runtime/manifest.json":
                require(data == manifest_raw, "original inside/outside manifest differs")
            payloads.add(name)
    require(seen == set(expected) | directories and payloads == set(expected),
            "original release archive inventory is incomplete")
    return {"archive": pin(raw), "complete_regular_members": len(payloads),
            "complete_directories": len(directories), "extracted_by_reader": False}


def command_receipts(directory, rows, expected, audit):
    """Read original capture_owned records and full streams without dispatch."""
    require(type(rows) is list and len(rows) == len(expected),
            "complete original parent command sequence required")
    result = []
    for row, (label, expected_tail, timeout) in zip(rows, expected):
        require(type(row) is dict and type(row.get("pid")) is int and row["pid"] > 0
                and row.get("automatic_retry") is False and row.get("timed_out") is False
                and type(row.get("exit_code")) is int and row["exit_code"] == 0
                and type(row.get("timeout_seconds")) is int and row["timeout_seconds"] == timeout
                and type(row.get("elapsed_ns")) is int and row["elapsed_ns"] >= 0
                and "error" not in row and not row.get("native_filter_custody_errors"),
                "original capture is incomplete, timed out or failed")
        command = row.get("argv")
        require(type(command) is list and len(command) >= 4
                and all(type(item) is str and item and "\0" not in item for item in command)
                and Path(command[0]).is_absolute() and command[1:3] == ["-I", "-B"]
                and command[3:] == list(map(str, expected_tail)),
                "original source-bound child command differs")
        original = audit.read(Path(directory) / (label + ".command.json"), MAX_REPORT, mode=0o600)
        require(same(strict_json(original), row), "original command record differs from its parent")
        for name in ("stdout", "stderr"):
            audit.expected(Path(directory) / (label + "." + name), complete_pin(row.get(name)), mode=0o600)
        result.append({"label": label, "original_command_record": pin(original),
                       "pid": row["pid"], "exit_code": 0})
    return result


def command_specs(runtime, source, campaign, identities, parent_pin, release_pin, target, native, reader):
    require(type(target) is str and target and not target.startswith("-")
            and all(ord(character) >= 32 for character in target), "original SSH target identifier")
    arguments = ["--runtime-source", runtime, "--hepta", source,
        "--expected-runtime-source", identities["runtime"]["commit"],
        "--expected-hepta-source", identities["hepta"]["commit"]]
    acceptance = campaign / "native/acceptance"
    def invocation(name, tail):
        return [runtime / "tests" / name, *arguments, *tail]
    return (
        ("native", invocation("hia_current_native_campaign.py",
            ["--output", campaign / "native", "--ssh-target", target]),
            native.ACCEPTANCE_OBSERVER_SECONDS + native.LIFECYCLE_OBSERVER_SECONDS),
        ("rust", invocation("hia_current_rust_native_acceptance.py", ["--output", campaign / "rust",
            "--parent-report", acceptance / "report.json", "--parent-report-sha256", parent_pin["sha256"],
            "--runtime-release-manifest", campaign / "release/hepta-runtime/manifest.json",
            "--runtime-release-manifest-sha256", release_pin["sha256"]]), reader.RUST_OBSERVER_SECONDS),
    ), (
        ("acceptance", invocation("hia_current_native_acceptance.py",
            ["--output", acceptance, "--ssh-target", target]), native.ACCEPTANCE_OBSERVER_SECONDS),
        ("lifecycle", invocation("hia_current_native_lifecycle.py", ["--parent-report", acceptance / "report.json",
            "--parent-report-sha256", parent_pin["sha256"], "--output", campaign / "native/lifecycle"]),
            native.LIFECYCLE_OBSERVER_SECONDS),
    )


def lifecycle_images(campaign, source, runtime, value, parent_pin, installed, lifecycle,
                     audit, identities, runtime_scope, prelude):
    same_scope(value, runtime_scope)
    require(value.get("schema") == "hepta.runtime.current-native-published-job-lifecycle.v1"
            and value.get("status") == "PASS" and value.get("cleanup_errors") == []
            and same(value.get("sources"), identities)
            and same(complete_pin(value.get("parent")), parent_pin)
            and same(value.get("installed_binding"), installed), "original full lifecycle identity")
    names = {"same_source_parent_package_compiler_cold_and_installation_read_back",
        "original_full_launch_producer_with_installed_images",
        "original_full_cancel_producer_with_installed_images",
        "rpc_cancellation_preserves_published_job_then_exact_artifact_completion",
        "installed_native_cancel_requires_original_terminal_and_witness",
        "crash_restart_reuses_original_live_job_and_completed_response",
        "final_original_jobs_sources_and_installed_bytes_read_back"}
    require(set(value.get("checks", {})) == names
            and all(value["checks"][name] is True for name in names
                    if not name.startswith("original_full_")), "complete original lifecycle checks")
    for name in ("actual_public_rpc_cancellation_after_publication",
                 "actual_installed_native_durable_cancellation", "actual_public_same_key_crash_recovery"):
        require(value.get("claims", {}).get(name) is True, "original lifecycle claim is incomplete")
    watched = value.get("watched_complete_inputs")
    require(type(watched) is dict and watched, "complete original lifecycle input pins")
    lifecycle_path = str(runtime / sources.LIFECYCLE_SOURCE_PATH)
    require(lifecycle_path in watched, "original fixed lifecycle source input is missing")
    lifecycle_raw = prelude.lifecycle_source_bytes()
    for name, row in watched.items():
        if name == lifecycle_path:
            require(type(row.get("mode")) is int and row["mode"] == 0o644
                    and same(pin(lifecycle_raw), complete_pin(row.get("pin"))),
                    "original lifecycle source differs from the supplemental complete Git read")
        else:
            audit.expected(Path(name), row["pin"], mode=row["mode"])
    corpus = strict_json(audit.read(source / lifecycle.LAUNCH_CORPUS, 4 << 20))
    original_names = sorted({row["name"] for row in corpus["rows"]})
    runtime_pin = sha256(lifecycle_raw).hexdigest()
    for label in ("launch", "cancel"):
        actual = strict_json(audit.read(campaign / "native/lifecycle" / ("original-" + label)
                                       / "result.json", MAX_REPORT))
        checked = (lifecycle.validate_launch_report(actual, original_names, installed["roles"], runtime_pin)
                   if label == "launch" else
                   lifecycle.validate_cancel_report(actual, installed["roles"], runtime_pin))
        require(same(checked, value["checks"]["original_full_" + label + "_producer_with_installed_images"]),
                "original lifecycle producer receipt changed")


def rust_process_receipts(campaign, report, command, binary, audit, rust_image):
    executions, sessions = report.get("rust_executions"), report.get("transport_sessions")
    require(type(executions) is list and len(executions) == 3
            and type(sessions) is list and len(sessions) == 3,
            "the original three actual Rust process lifetimes are incomplete")
    info = audit.files[str(binary)]["physical"]
    identifiers = []
    for execution, session in zip(executions, sessions):
        identifier = execution.get("pid")
        require(type(identifier) is int and identifier > 0 and session.get("pid") == identifier
                and same(execution.get("command"), command)
                and same(execution.get("actual_proc_exe"), rust_image)
                and type(execution.get("device")) is int and execution["device"] == info[0]
                and type(execution.get("inode")) is int and execution["inode"] == info[1]
                and type(session.get("returncode")) is int and session["returncode"] == 0,
                "original actual Rust image, argv or successful lifetime differs")
        identifiers.append(identifier)
        retained = session["stderr"]
        name = retained["path"]
        require(type(name) is str and Path(name).name == name and name not in {".", ".."},
                "original Rust stderr capture path differs")
        audit.expected(campaign / "rust" / name, retained)
    require(len(set(identifiers)) == 3, "original restart reused one Rust process")


def _read_parent(request):
    require(type(request) is dict and set(request) == {
        "runtime_source", "frontend_source", "hepta_source", "campaign", "outer_sha256",
        "source_selection", "source_selection_sha256", "release_archive", "owner_interval",
        "observer_sha256"}, "closed current parent-reader request")
    for name in ("outer_sha256", "source_selection_sha256", "observer_sha256"):
        sources.digest(request[name], 64)
    source_clock(request["owner_interval"])
    require(sys.platform == "linux" and os.uname().machine == "x86_64"
            and sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,
            "original Linux x86-64 isolated source-reader profile")
    started = time.monotonic_ns()
    runtime, frontend, source, campaign = (sources.canonical_directory(request[name])
        for name in ("runtime_source", "frontend_source", "hepta_source", "campaign"))
    require(all(not campaign.is_relative_to(root) and not root.is_relative_to(campaign)
                for root in (runtime, frontend, source)), "independent original campaign directory")
    selection_raw = encoded(request["source_selection"])
    prelude = sources.capture_current_sources(registration_raw=selection_raw,
        registration_sha256=request["source_selection_sha256"], runtime_source=runtime,
        frontend_source=frontend, distribution_source=source, owner_interval=request["owner_interval"])
    prelude_binding = prelude.binding
    selected_sources = prelude_binding["selection"]
    identities = {"runtime": selected_sources["runtime"], "hepta": selected_sources["distribution"]}
    catalog_sha = selected_sources["catalog_sha256"]
    runtime_scope = prelude_binding["runtime_scope"]
    runtime_inventory = prelude.runtime_inventory
    audit = ScopedPhysical(runtime, (frontend, source), campaign, runtime_inventory, request["owner_interval"])
    observer_raw = audit.read(Path(__file__), 1 << 20)
    require(sha256(observer_raw).hexdigest() == request["observer_sha256"], "current reader source changed")
    outer_raw = audit.read(campaign / "report.json", MAX_REPORT, mode=0o600)
    require(sha256(outer_raw).hexdigest() == request["outer_sha256"], "original outer report digest differs")
    outer = strict_json(outer_raw)
    release_archive_pin, release_manifest_pin = validate_outer(outer, identities, runtime_scope)
    inventories = {"hepta": primitives.source_inventory(source, identities["hepta"], audit),
                   "frontend": primitives.source_inventory(frontend, selected_sources["frontend"], audit)}
    declared_sources(campaign, outer, runtime_scope, inventories["hepta"], audit)
    imports = [primitives.import_source_inventory(source, inventories["hepta"], audit)]
    source_loaders = primitives.CapturedSourceLoaders(((source, inventories["hepta"]),
        (frontend, inventories["frontend"]), (runtime, runtime_inventory)), audit)
    source_loaders.__enter__()
    loaded = {}
    for key, name in (("outer", "hia_current_rust_native_campaign.py"),
                      ("rust", "hia_current_rust_native_acceptance.py"),
                      ("common", "hia_native_helper_mcp_integration.py"),
                      ("native", "hia_current_native_campaign.py"),
                      ("consumer", "hia_current_native_acceptance.py"),
                      ("public", "hia_installed_public_jobs_integration.py"),
                      ("lifecycle", "hia_current_native_lifecycle.py"),
                      ("distribution", "hia_current_bootstrap_distribution.py")):
        loaded[key] = prelude.load_reader(name)
    reader, rust, common, native, consumer, public, lifecycle = (loaded[key] for key in
        ("outer", "rust", "common", "native", "consumer", "public", "lifecycle"))
    require(imports == [common.source_import_inventory(source)],
            "original and bootstrap complete Hepta import admissions differ")
    current_distribution, distribution_sources = loaded["distribution"].admit_distribution(
        frontend, source, selected_sources["frontend"]["commit"], identities["hepta"]["commit"],
        runtime_source=runtime, expected_runtime_source=identities["runtime"]["commit"])
    require(current_distribution["qualification_executed"] is False
            and current_distribution["fresh_native_cold_qualified"] is False
            and current_distribution["whole_native_qualified"] is False,
            "distribution source admission must not grant a completed parent")
    require(set(current_distribution["delivery_members"]) == set(loaded["distribution"].DELIVERY_FILES)
            and len(current_distribution["delivery_members"]) == 13,
            "complete explicitly selected thirteen-file delivery")
    prelude.check_files()
    finder = primitives.CapturedImports(source, inventories["hepta"], audit)
    sys.meta_path.insert(0, finder)
    try:
        from tools.hia_cold_compiler import read_cold_build_inputs
        from tools.hia_native_cold_chain import collection_members
        from tools.qualify_hia_native_default_distribution import producer_inputs

        acceptance = campaign / "native/acceptance"
        parent_raw = audit.expected(acceptance / "report.json", outer["parent_acceptance"], mode=0o600)
        parent = lifecycle.validate_parent(strict_json(parent_raw), identities["runtime"]["commit"],
                                           identities["hepta"]["commit"])
        native_raw = audit.expected(campaign / "native/report.json", outer["native_report"], mode=0o600)
        native_report = strict_json(native_raw)
        reader.native_result(native_report, identities, native.PROFILE)
        same_scope(native_report, runtime_scope)
        rust_raw = audit.expected(campaign / "rust/report.json", outer["rust_report"], mode=0o600)
        rust_report = strict_json(rust_raw)
        reader.current_rust_result(rust_report, identities, pin(parent_raw), release_manifest_pin)
        same_scope(rust_report, runtime_scope)
        same_scope(parent, runtime_scope)
        require(same(rust_report.get("hepta_source_imports"), imports),
                "original Rust complete Hepta import admission changed")
        declared_sources(campaign / "rust", rust_report, runtime_scope, inventories["hepta"], audit)
        native.acceptance_parent(parent, identities, catalog_sha)
        selected = native.candidate(strict_json(audit.read(runtime / native.PIN_PATH, 1 << 20)))
        require(selected == {**identities["hepta"], "catalog_sha256": catalog_sha},
                "committed current candidate selector differs")
        catalog_raw = audit.read(source / "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json", 1 << 20)
        catalogs = native.catalogs(selected, catalog_raw,
            audit.read(runtime / "src/mcp/hia_tool_catalog.json", 1 << 20),
            audit.read(runtime / "deploy/contracts/hepta-hia-agent-native-v1.json", 1 << 20))
        require(catalogs == outer["catalogs"] == native_report["catalogs"], "original complete catalog bindings differ")

        release_root = campaign / "release"
        release_manifest_path = release_root / "hepta-runtime/manifest.json"
        release_raw = audit.expected(release_manifest_path, release_manifest_pin, mode=0o644)
        release = strict_json(release_raw)
        release_files = rust.private_rust_release(release, identities["runtime"],
            sha256(audit.read(runtime / "Cargo.lock")).hexdigest(),
            [name for name in runtime_inventory if name.startswith("deploy/")])
        expected_release = {"hepta-runtime/" + name: row for name, row in release_files.items()}
        expected_release["hepta-runtime/manifest.json"] = {**release_manifest_pin, "mode": "0644"}
        require(reader.release_inventory(release_root, expected_release, audit.read)
                == outer["private_rust_release"]["members"], "complete original private release changed")
        for name, row in release_files.items():
            raw = audit.expected(release_manifest_path.parent / name, row, mode=int(row["mode"], 8))
            if name.startswith("deploy/"):
                require(raw == audit.read(runtime / name), "installed deploy member differs from source")
        archive_ref = request["release_archive"]
        require(type(archive_ref) is dict and set(archive_ref) == {"path", "bytes", "sha256", "mode"}
                and same(complete_pin(archive_ref), release_archive_pin)
                and type(archive_ref["mode"]) is int and archive_ref["mode"] in (0o400, 0o600, 0o644),
                "explicit original complete release archive reference")
        archive_raw = audit.expected(Path(archive_ref["path"]), archive_ref, mode=archive_ref["mode"])
        archive_binding = release_archive(archive_raw, release_raw, release_files, reader)
        del archive_raw
        binary = release_manifest_path.parent / "bin/hepta-runtime"
        rust_image = complete_pin(release_files["bin/hepta-runtime"])
        binary_raw = audit.expected(binary, rust_image, mode=0o755)
        require(binary_raw[:7] == b"\x7fELF\x02\x01\x01" and binary_raw[18:20] == b"\x3e\x00",
                "actual private Rust image is not the selected x86-64 ELF")
        del binary_raw
        require(same(content(rust_report["private_rust_release"]["runtime_image"]), rust_image),
                "the original Rust consumer used another image")

        default_raw = audit.expected(acceptance / "default-distribution/result.json", parent["public_default_report"])
        cases = consumer.validate_default_report(strict_json(default_raw), identities["hepta"]["commit"])
        physical = parent.get("distribution_inputs")
        require(type(physical) is list and len(physical) == 2, "both complete original physical native distributions")
        cold_inputs, member_sets = [], []
        for case, selected_distribution in zip(cases, physical):
            folder = acceptance / "default-distribution" / case["name"]
            construction = folder / "work-0/release"
            receipt_raw = audit.expected(construction / "distribution.json", selected_distribution["native_receipt"])
            receipt = strict_json(receipt_raw)
            stages = consumer.validate_distribution_receipt(receipt, source, construction)
            audit.expected(construction / "build.json", case["native_build_report"])
            for stage in stages:
                if stage["executed"]:
                    for field_name in ("stdout", "stderr", "receipt"):
                        field_value = stage[field_name]
                        path = Path(field_value["path"])
                        require(path.is_relative_to(construction), "native stage receipt escaped original construction")
                        audit.expected(path, field_value)
                    require(stage["stderr"]["bytes"] == 0, "original native stage stderr")
            cold = acceptance / "default-distribution/omitted/work-0/cold.json"
            require(selected_distribution["cold_report"] == str(cold), "original native cold path differs")
            inputs = read_cold_build_inputs(cold)
            cold_inputs.append(inputs)
            require(inputs.source_head == identities["hepta"]["commit"]
                    and str(inputs.compiler) == selected_distribution["compiler"], "physical cold/compiler source differs")
            for path, raw in inputs.files:
                require(audit.read(path) == raw, "complete physical cold generation changed")
            audit.expected(cold, case["actual_cold"])
            audit.expected(inputs.compiler, case["actual_compiler"])
            wheel = Path(case["actual_native_adapter_calls"][0]["wheel"])
            audit.expected(wheel, case["actual_native_adapter_calls"][0]["wheel_pin"])
            producer_path = construction / "wheel/build.json"
            audit.expected(producer_path, case["native_wheel_report"])
            producer, dispatch, archive, captured = producer_inputs(source, wheel, producer_path, inputs.compiler, cold)
            require(archive["wheel"] == selected_distribution["wheel"], "native wheel physical bytes differ")
            for name, row in captured.items():
                audit.expected(Path(name), row)
            if type(producer.get("dispatch_qualification")) is dict and "path" in producer["dispatch_qualification"]:
                audit.expected(Path(producer["dispatch_qualification"]["path"]), producer["dispatch_qualification"])
            package_path = construction / "release/store.hiapack"
            require(selected_distribution["package"] == str(package_path)
                    and selected_distribution["package_sha256"] == receipt["package"]["sha256"],
                    "the original native package path or identity changed")
            package = audit.expected(package_path, receipt["package"], single_link=False)
            require(pin(package) == content(producer["package"]), "package and wheel producer differ")
            members, _ = collection_members(package, sha256(package).hexdigest())
            member_sets.append(members)
            require(len(members) == 369 and same({name: consumer.content(row) for name, row in members.items()},
                    selected_distribution["members"]), "whole selected native member domain differs")
            depot = folder / "ordinary-depot" / sha256(package).hexdigest()
            require(str(depot) == selected_distribution["depot"]
                    and audit.names(depot) == set(members), "whole installed depot domain differs")
            for name, row in members.items():
                audit.expected(depot / name, row, mode=row["mode"])
            require(audit.read(construction / "installed-rebuild/store.hiapack", single_link=False) == package,
                    "original installed whole-source rebuild bytes changed")
            inputs.unchanged()

        selected_distribution = physical[0]
        members = member_sets[0]
        base_path = acceptance / "private/input-runtime-config.json"
        base = strict_json(audit.read(base_path, 1 << 20, mode=0o600))
        installation = acceptance / "private/native-installation"
        _, original_config, installed_manifest, installed = public.installed_binding(installation, base, catalog_raw)
        require(installed == parent["installed_binding"] == rust_report["installed_binding"],
                "actual nineteen-role native installation differs")
        audit.read(installed_manifest, 1 << 20)
        for name in ("runtime-config.json", "worker.json", "hia-agent-worker"):
            audit.read(installation / name, MAX_REPORT)
        for name, row in installed["roles"].items():
            audit.expected(Path(installed["controller_directory"]) / name, row)
        receipt = audit.read(acceptance / "native-worker-install.stdout", MAX_REPORT)
        require(public.install_receipt(receipt, selected_distribution["package_sha256"])
                == parent["worker_install_receipt"], "original ordinary Worker installation receipt changed")
        trace_path = acceptance / "native-worker-install.exec.trace"
        audit.read(trace_path, MAX_REPORT)
        require(public.trace_native_install(trace_path, Path(selected_distribution["depot"]) / "hia-worker-install")
                == parent["worker_install_trace"], "complete original native installation trace changed")
        config_path = campaign / "rust/private/runtime-config.json"
        config_raw = audit.expected(config_path, rust_report["configuration"], mode=0o600)
        config = strict_json(config_raw)
        require(config["state_dir"] == str(campaign / "rust/private/controller-state")
                and {key: value for key, value in config.items() if key != "state_dir"}
                == {key: value for key, value in original_config.items() if key != "state_dir"}
                and original_config["hia_worker"]["timeout_seconds"] == 120,
                "the qualified Rust configuration changed installed authority")
        audit.names(Path(installed["controller_directory"]))
        installed_depot = installation / "store" / selected_distribution["package_sha256"]
        require(audit.names(installed_depot) == set(members), "whole Worker-installed package member domain differs")
        for name, row in members.items():
            audit.expected(installed_depot / name, row, mode=row["mode"])
        require(audit.names(installed_depot) == set(members), "Worker-installed package domain changed")
        primitives._retained_images(campaign, native_report, installed, audit)
        life_raw = audit.expected(campaign / "native/lifecycle/report.json", native_report["lifecycle_report"], mode=0o600)
        life = strict_json(life_raw)
        lifecycle_images(campaign, source, runtime, life, pin(parent_raw), installed, lifecycle, audit, identities, runtime_scope, prelude)
        lifecycle_config_path = campaign / "native/lifecycle/private/runtime-config.json"
        require(life["private_config"]["path"] == str(lifecycle_config_path)
                and life["private_config"]["only_changed_field"] == "state_dir",
                "original lifecycle configuration identity differs")
        lifecycle_config = strict_json(audit.expected(lifecycle_config_path, life["private_config"], mode=0o600))
        require(lifecycle_config["state_dir"] == str(lifecycle_config_path.parent / "controller-state")
                and {key: value for key, value in lifecycle_config.items() if key != "state_dir"}
                == {key: value for key, value in original_config.items() if key != "state_dir"},
                "original lifecycle configuration changed installed authority")
        audit.allow_new_jobs(Path(config["hosts"][consumer.HOST]["remote_state_dir"]) / "jobs")
        primitives._published_jobs(parent["original_native_jobs"], "native", original_config,
                        installation, public, consumer, audit)
        primitives._published_jobs(rust_report["original_rust_native_jobs"], "rust", config,
                        installation, public, consumer, audit)
        primitives._published_jobs(life["final_jobs"], "lifecycle", lifecycle_config,
                        installation, public, consumer, audit)
        auxiliary = primitives.qualified_tools(rust_report, catalog_raw)
        require({row["tool"] for row in rust_report["calls"]} == HIA_TOOLS,
                "original actual Rust scenario omitted a business tool")
        command = primitives._commands(rust_report, acceptance, installed_manifest, installed, config_path, binary)
        rust_process_receipts(campaign, rust_report, command, binary, audit, rust_image)
        require(outer["ssh"]["shared_by_original_native_campaign_and_rust_consumer"] is True
                and native_report["ssh"]["target"] == outer["ssh"]["target"]
                and native_report["ssh"]["disposable_owned_by_campaign"] is False,
                "original native and Rust consumers did not retain one transport")
        outer_specs, native_specs = command_specs(runtime, source, campaign, identities,
            pin(parent_raw), release_manifest_pin, outer["ssh"]["target"], native, reader)
        original_commands = command_receipts(campaign, outer["commands"], outer_specs, audit)
        original_commands += command_receipts(campaign / "native", native_report["commands"], native_specs, audit)
        for inputs in cold_inputs:
            inputs.unchanged()
        require(public.installed_binding(installation, base, catalog_raw)[3] == installed,
                "installed images changed after complete admission")
        audit.terminal()
        require([common.source_import_inventory(source)] == imports,
                "complete Hepta import closure changed at terminal readback")
        require(same(prelude.check_files(), prelude_binding), "complete selected Runtime source custody changed")
        repeated_distribution, repeated_sources = loaded["distribution"].admit_distribution(
            frontend, source, selected_sources["frontend"]["commit"], identities["hepta"]["commit"],
            runtime_source=runtime, expected_runtime_source=identities["runtime"]["commit"])
        require(same(repeated_distribution, current_distribution) and same(repeated_sources, distribution_sources),
                "complete current thirteen-file distribution custody changed")
        audit.terminal()
        prelude.check_files()
        source_clock(request["owner_interval"])
        binding = {"schema": SCHEMA, "sources": deepcopy(identities), "frontend_source": deepcopy(selected_sources["frontend"]), "campaign": str(campaign),
            "outer_report": pin(outer_raw), "native_report": pin(native_raw),
            "acceptance_report": pin(parent_raw), "lifecycle_report": pin(life_raw),
            "rust_report": pin(rust_raw), "catalog": pin(catalog_raw),
            "private_release_manifest": pin(release_raw), "rust_image": deepcopy(rust_image), "release_archive": archive_binding,
            "installed_binding": installed, "runtime_configuration": {"path": str(config_path), **pin(config_raw)},
            "original_child_commands": original_commands, "complete_tools_list": pin(encoded(rust_report["tools_list"])),
            "auxiliary_inventory": auxiliary, "physical_inputs": audit.binding(),
            "reader_source": pin(observer_raw), "mutable_state_inventory_is_not_code_identity": True,
            "source_selection": deepcopy(selected_sources), "source_prelude": prelude_binding,
            "runtime_source_scope": runtime_scope, "current_distribution": current_distribution,
            "complete_frontend_and_distribution_sources": True,
            "whole_runtime_physical_inventory": False,
            "full_original_parent_receipts_read": True,
            "legacy_parent_admission_invoked": False,
            "real_fresh_agent_qualified_by_parent": False,
            "final_loaded_candidate_bytes_qualified_by_parent": False,
            "NDU_advantage_qualified_by_parent": False}
        return {"binding": binding, "command": command, "cwd": str(runtime),
                "environment": deepcopy(ENVIRONMENT),
                "catalog_base64": base64.b64encode(catalog_raw).decode(),
                "measurements": {"elapsed_ns": time.monotonic_ns() - started,
                    "complete_bytes_read": audit.read_bytes, "complete_reads": audit.reads,
                    "fixed_file_count": len(audit.files), "full_revalidation": True}}
    finally:
        sys.meta_path.remove(finder)
        source_loaders.__exit__(None, None, None)


BOOTSTRAP = r'''import base64, hashlib, json, sys, types
packet = json.loads(sys.stdin.buffer.read(4194305))
assert type(packet) is dict and set(packet) == {'sources', 'request'}
names = ('tools.hia_maintenance_parent', 'tools.hia_maintenance_current_sources', 'tools.hia_maintenance_current_parent')
assert type(packet['sources']) is list and len(packet['sources']) == 3
package = types.ModuleType('tools')
package.__path__ = []
sys.modules['tools'] = package
for expected, row in zip(names, packet['sources']):
    assert type(row) is dict and set(row) == {'module', 'path', 'source', 'bytes', 'sha256'}
    assert row['module'] == expected and type(row['path']) is str and row['path'].startswith('/')
    raw = base64.b64decode(row['source'], validate=True)
    assert type(row['bytes']) is int and len(raw) == row['bytes']
    assert hashlib.sha256(raw).hexdigest() == row['sha256']
    module = types.ModuleType(expected)
    module.__file__ = row['path']
    module.__package__ = 'tools'
    sys.modules[expected] = module
    setattr(package, expected.rsplit('.', 1)[1], module)
    exec(compile(raw, row['path'], 'exec'), module.__dict__)
result = sys.modules[names[-1]]._read_parent(packet['request'])
sys.stdout.buffer.write(json.dumps(result, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False).encode())
'''


def reader_sources():
    root = Path(__file__).absolute().parent.parent
    audit = primitives.PhysicalInputs((root / "tools",))
    modules = (primitives, sources, sys.modules[__name__])
    result = []
    for name, module in zip(BOOTSTRAP_SOURCES, modules):
        path = root / name
        require(Path(module.__file__).absolute() == path,
                "current parent helper was imported from a different frozen study tree")
        raw = audit.read(path, 1 << 20, mode=0o644)
        result.append({"module": name[:-3].replace("/", "."), "path": str(path),
                       "source": base64.b64encode(raw).decode("ascii"), **pin(raw)})
    audit.terminal()
    return result, audit


def cleanup_remaining(deadline_ns):
    require(type(deadline_ns) is int, "one fixed read-only worker cleanup deadline")
    remaining = (deadline_ns - time.monotonic_ns()) / 1e9
    if remaining <= 0:
        raise TimeoutError("current parent reader cleanup is not confirmed within its original window")
    return remaining


def _observe(request, expected_sources):
    interval = request["owner_interval"]
    started = source_clock(interval)
    captured, audit = reader_sources()
    require(same(captured, expected_sources), "current parent reader source bytes changed")
    packet = encoded({"sources": captured, "request": request})
    require(len(packet) <= 4 << 20, "bounded original current reader packet")
    command = [sys.executable, "-I", "-B", "-c", BOOTSTRAP]
    process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               cwd="/", env=ENVIRONMENT, start_new_session=True)
    cleanup_deadline_ns = None
    try:
        remaining = (interval["deadline_ns"] - time.monotonic_ns()) / 1e9
        require(remaining > 0, "original parent admission clock expired before read-only dispatch")
        stdout, stderr = process.communicate(packet, timeout=remaining)
    except BaseException:
        # Both paths consume one absolute cleanup end, bounded by the actual
        # original outer owner's +3 seconds. A second exception cannot renew it.
        cleanup_deadline_ns = min(interval["deadline_ns"] + 3_000_000_000,
                                  time.monotonic_ns() + 3_000_000_000)
        if process.poll() is None:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        process.communicate(timeout=cleanup_remaining(cleanup_deadline_ns))
        raise
    require(type(process.returncode) is int and process.returncode == 0
            and len(stdout) <= MAX_REPORT and len(stderr) <= 1 << 20 and not stderr,
            "current physical parent reader refused or did not close")
    source_clock(interval)
    audit.terminal()
    source_clock(interval)
    result = strict_json(stdout)
    require(type(result) is dict and set(result) == {
        "binding", "command", "cwd", "environment", "catalog_base64", "measurements"},
        "closed current parent read-only result")
    require(result["binding"].get("schema") == SCHEMA
            and result["binding"].get("full_original_parent_receipts_read") is True
            and result["binding"].get("whole_runtime_physical_inventory") is False
            and result["binding"].get("legacy_parent_admission_invoked") is False,
            "current source scope and whole original parent checks did not close")
    result["measurements"]["read_only_worker"] = {
        "pid": process.pid, "returncode": process.returncode, "leader_reaped": process.poll() is not None,
        "complete_stdout": pin(stdout), "complete_stderr": pin(stderr),
        "packet": pin(packet), "original_deadline_ns": interval["deadline_ns"],
        "started_ns": started, "ended_ns": time.monotonic_ns(),
        "new_business_requests": 0, "new_model_requests": 0,
    }
    source_clock(interval)
    return result


class CurrentParentAdmission:
    """A live, sealed current parent; no JSON assertion constructs this object."""
    def __init__(self, seal, request, captured, observed):
        require(seal is _SEAL, "complete original current parent reader required")
        self._request, self._captured = deepcopy(request), deepcopy(captured)
        self._binding = deepcopy(observed["binding"])
        self._command, self._cwd = list(observed["command"]), observed["cwd"]
        self._environment = deepcopy(observed["environment"])
        self._catalog = base64.b64decode(observed["catalog_base64"], validate=True)
        self.measurements = [deepcopy(observed["measurements"])]
        self._failed = False

    @property
    def binding(self):
        require(not self._failed, "current parent observation invalidated")
        return deepcopy(self._binding)

    @property
    def command(self):
        require(not self._failed, "current parent observation invalidated")
        return list(self._command)

    @property
    def cwd(self):
        require(not self._failed, "current parent observation invalidated")
        return self._cwd

    @property
    def environment(self):
        require(not self._failed, "current parent observation invalidated")
        return deepcopy(self._environment)

    @property
    def catalog_raw(self):
        require(not self._failed, "current parent observation invalidated")
        return self._catalog

    def check_parent(self):
        require(not self._failed, "current parent observation invalidated")
        try:
            observed = _observe(self._request, self._captured)
            self.measurements.append(deepcopy(observed["measurements"]))
            require(same(observed["binding"], self._binding) and same(observed["command"], self._command)
                    and observed["cwd"] == self._cwd and same(observed["environment"], self._environment)
                    and base64.b64decode(observed["catalog_base64"], validate=True) == self._catalog,
                    "whole current parent changed since first admission")
            return self.binding
        except BaseException:
            self._failed = True
            raise


def admit_current_parent(*, runtime_source, frontend_source, hepta_source, campaign,
                         source_selection_raw, source_selection_sha256, outer_sha256,
                         release_archive_reference, owner_interval):
    source_clock(owner_interval)
    selected = sources.selection(source_selection_raw, source_selection_sha256)
    captured, audit = reader_sources()
    request = {"runtime_source": str(runtime_source), "frontend_source": str(frontend_source),
        "hepta_source": str(hepta_source), "campaign": str(campaign),
        "outer_sha256": sources.digest(outer_sha256, 64), "source_selection": selected,
        "source_selection_sha256": source_selection_sha256,
        "release_archive": deepcopy(release_archive_reference), "owner_interval": deepcopy(owner_interval),
        "observer_sha256": captured[-1]["sha256"]}
    observed = _observe(request, captured)
    catalog = base64.b64decode(observed["catalog_base64"], validate=True)
    require(sha256(catalog).hexdigest() == selected["catalog_sha256"]
            and same(observed["binding"]["source_selection"], selected)
            and same(observed["environment"], ENVIRONMENT), "current parent result identity differs")
    audit.terminal()
    source_clock(owner_interval)
    return CurrentParentAdmission(_SEAL, request, captured, observed)


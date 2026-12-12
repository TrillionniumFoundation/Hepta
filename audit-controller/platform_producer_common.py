"""Frozen review method for new raw-worker six-owner scalar objects.
No native selection or producer action occurs merely by importing this file.
"""
from __future__ import annotations
from hashlib import sha1, sha256
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import platform
import re
import stat
import sys
import time

COMMIT = "04874475c36ef4548f99bbb9c6948d3bc3e7c0a5"
TREE = "146b81935adce50218282855464ccdf1cb8f92ec"
FILES, SOURCE_BYTES = 3214, 83994755
PROFILE = "hepta.hia.program.arm64-scalar-hia-lowering-object.v3"
TARGETS = ("arm64-apple-macos13", "aarch64-linux-android")
LABELS = ("macos", "android")
PROFILES = ("hepta.hia.program.macos-arm64-scalar-object-hosted.v1",
            "hepta.hia.program.android-arm64-scalar-object-hosted.v1")
ROLES = {
    "json_decode_identity": ("json-decode", "json_decode", "json-decode"),
    "json_canonical_identity": ("json-canonical", "json_canonical", "json-canonical"),
    "core_admission_identity": ("core-admission", "core_admission", "core-admission"),
    "packet_identity": ("arm64-scalar-packet", "arm64_scalar_packet", "packet"),
    "lowering_identity": ("arm64-scalar-lowering", "arm64_scalar_lowering", "lowering"),
    "container_identity": ("arm64-object-container", "arm64_object_container", "container"),
}
FLAG_ORDER = ("lowering_identity", "container_identity", "core_admission_identity",
              "json_decode_identity", "json_canonical_identity", "packet_identity")
READER_SHA = "c1afb92deb106438943b552c2fc54593c0d038f22f909de112ace129e917d3c8"
OWNER_SHA = "36946082b3345f45ee2b28f1f810a22936d182a586cd0404154dfb01b3bd53a2"
ALLOWED_CALLS = {"hia_describe", "hia_read", "hia_artifact", "hia_context",
                 "hia_candidate", "hia_verify", "hia_emit"}
MAX_RAW = 64 << 20
QUALIFICATION_SECONDS, CLEANUP_SECONDS, WORKER_SECONDS = 180, 3, 20
TRANSPORT_SECONDS = 210


def require(condition, message):
    if not condition:
        raise ValueError("E_SIX_OWNER_PLATFORM_PRODUCER: " + message)


def digest(value, width=64):
    return type(value) is str and re.fullmatch("[0-9a-f]{" + str(width) + "}", value) is not None


def wire(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"),
                       ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")


def document(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, "duplicate JSON key")
            result[key] = value
        return result
    def constant(_value):
        raise ValueError("nonfinite JSON")
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=constant)


def check_deadline(deadline_ns):
    require(type(deadline_ns) is int and time.monotonic_ns() < deadline_ns,
            "original whole deadline exhausted")


def identity(st):
    return [st.st_dev, st.st_ino, st.st_mode, st.st_uid, st.st_gid,
            st.st_nlink, st.st_size, st.st_mtime_ns, st.st_ctime_ns]


def ordinary_absolute(value):
    require(type(value) is str and value.startswith("/") and "\0" not in value,
            "actual absolute path required; pending inputs cannot launch")
    path = Path(value)
    require(str(path) == value and ".." not in path.parts, "normalized absolute path")
    return path


def private_directory(value):
    path = ordinary_absolute(str(value))
    st = path.lstat()
    require(stat.S_ISDIR(st.st_mode) and st.st_uid == os.geteuid()
            and not st.st_mode & 0o022 and path.resolve(strict=True) == path,
            "owned ordinary directory")
    return path


def new_directory(value):
    path = ordinary_absolute(str(value))
    private_directory(path.parent)
    path.mkdir(mode=0o700)
    require(stat.S_IMODE(path.stat().st_mode) == 0o700, "new directory must be 0700")
    return path


def read_file(path, limit=MAX_RAW, *, trusted_python=False, dependency=False):
    path = ordinary_absolute(str(path))
    require(path.resolve(strict=True) == path, "file parent path must not contain symlinks")
    before = path.lstat()
    allowed_uid = before.st_uid == 0 if trusted_python else (
        before.st_uid in (0, os.geteuid()) if dependency else before.st_uid == os.geteuid())
    require(stat.S_ISREG(before.st_mode) and allowed_uid
            and (trusted_python or dependency or before.st_nlink == 1)
            and not before.st_mode & 0o022 and 0 <= before.st_size <= limit,
            "bounded ordinary file with its declared custody class")
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
    try:
        require(identity(os.fstat(fd)) == identity(before), "file changed before capture")
        with os.fdopen(fd, "rb", closefd=False) as stream:
            raw = stream.read(limit + 1)
        require(len(raw) == before.st_size and identity(os.fstat(fd)) == identity(before)
                and identity(path.lstat()) == identity(before), "file changed during capture")
    finally:
        os.close(fd)
    return raw, {"path": str(path), "bytes": len(raw), "sha256": sha256(raw).hexdigest(),
                 "stat": identity(before)}


def exact_ref(ref, *, limit=MAX_RAW, trusted_python=False, dependency=False):
    require(type(ref) is dict and set(ref) == {"path", "bytes", "sha256"}
            and type(ref["bytes"]) is int and 0 <= ref["bytes"] <= limit
            and digest(ref["sha256"]), "complete actual file pin required; null refuses launch")
    raw, observed = read_file(ref["path"], limit, trusted_python=trusted_python,
                              dependency=dependency)
    require(all(observed[key] == ref[key] for key in ref), "file bytes differ from frozen pin")
    return raw, observed


def save(path, raw):
    require(type(raw) is bytes, "save raw bytes")
    path = ordinary_absolute(str(path))
    private_directory(path.parent)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_CLOEXEC | os.O_NOFOLLOW, 0o600)
    try:
        with os.fdopen(fd, "wb", closefd=False) as stream:
            stream.write(raw)
            stream.flush()
        os.fsync(fd)
    finally:
        os.close(fd)
    actual, observed = read_file(path, max(len(raw), 1))
    require(actual == raw, "saved bytes differ")
    return {key: observed[key] for key in ("path", "bytes", "sha256")}


def save_json(path, value):
    return save(path, wire(value))


def relative_name(name):
    require(type(name) is str and name and not name.startswith("/"), "relative member")
    parts = PurePosixPath(name).parts
    require(name == "/".join(parts) and all(
        re.fullmatch("[A-Za-z0-9_.-]+", x) and x not in (".", "..") for x in parts),
        "ordinary relative member")
    return parts


def child_path(root, name):
    path = private_directory(root)
    parts = relative_name(name)
    for part in parts[:-1]:
        path /= part
        private_directory(path)
    return path / parts[-1]


def save_relative(root, name, raw):
    parts = relative_name(name)
    parent = private_directory(root)
    for part in parts[:-1]:
        parent /= part
        if not parent.exists():
            parent.mkdir(mode=0o700)
        private_directory(parent)
    ref = save(parent / parts[-1], raw)
    return {"path": name, "bytes": ref["bytes"], "sha256": ref["sha256"]}


def method_inputs(directory, expected_sha):
    directory = private_directory(directory)
    require(digest(expected_sha), "method manifest SHA256 is required")
    raw, observed = read_file(directory / "methods.json", 1 << 20)
    require(observed["sha256"] == expected_sha, "method manifest differs")
    value = document(raw)
    require(type(value) is dict and value.get("schema") == "hepta.audit.six-owner-platform-methods.v1"
            and type(value.get("files")) is dict and set(value["files"]) == {
                "platform_producer_common.py", "bind_platform_producer.py",
                "run_platform_producer.py", "collect_platform_subjects.py",
                "platform_producer_entry.py", "retained_subjects.py"}, "closed method set")
    captured = {}
    for name, row in value["files"].items():
        require(set(row) == {"bytes", "sha256"} and digest(row["sha256"]), "method pin")
        body, info = read_file(directory / name, 1 << 20)
        require(len(body) == row["bytes"] and info["sha256"] == row["sha256"], "method differs")
        captured[name] = info
    require(captured["retained_subjects.py"]["sha256"] == READER_SHA,
            "reviewed standalone consumer guard required")
    return {"manifest": observed, "files": captured}


def reader(directory):
    name = "retained_six_owner_platform_reader"
    path = Path(directory) / "retained_subjects.py"
    _, observed = read_file(path, 1 << 20)
    require(observed["sha256"] == READER_SHA, "reader implementation changed")
    current = sys.modules.get(name)
    if current is not None:
        require(Path(current.__file__) == path, "reader import location changed")
        return current
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def reject_ambient():
    require(not any(value for key, value in os.environ.items()
                    if key.startswith("HEPTA_HIA_")), "no ambient HIA selections")
    require(not any(os.environ.get(key) for key in ("PYTHONPATH", "PYTHONHOME")),
            "no inherited Python path/home")


def source_snapshot(spec, directory, deadline_ns):
    check_deadline(deadline_ns)
    source = spec["source"]
    require(source["commit"] == COMMIT and source["tree"] == TREE
            and source["files"] == FILES and source["bytes"] == SOURCE_BYTES,
            "exact published 048 content identity")
    root = private_directory(source["root"])
    require(not root.is_relative_to(Path(directory)) and not Path(directory).is_relative_to(root),
            "methods and qualified source are separate")
    original, map_observation = exact_ref(source["manifest"], limit=4 << 20)
    mapping = document(original)
    r = reader(directory)
    require(type(mapping) is dict and len(mapping) == FILES and r._tree(mapping) == TREE
            and sum(item["size"] for item in mapping.values()) == SOURCE_BYTES,
            "complete original source map is not the exact published tree")
    # A tracked map cannot silently admit extra Python modules or bytecode.
    # Observe the complete ordinary source inventory; .git is bound separately.
    inventory = set()
    for parent, dirs, names in os.walk(root, topdown=True, followlinks=False):
        check_deadline(deadline_ns)
        parent = Path(parent)
        if parent == root and ".git" in dirs:
            dirs.remove(".git")
        for name in dirs:
            private_directory(parent / name)
        for name in names:
            path = parent / name
            require(stat.S_ISREG(path.lstat().st_mode), "nonordinary source member")
            inventory.add(path.relative_to(root).as_posix())
    require(inventory == set(mapping), "full source inventory includes missing or untracked members")
    actual, custody = {}, {}
    for name, expected in sorted(mapping.items()):
        check_deadline(deadline_ns)
        parts = PurePosixPath(name).parts
        require(parts and name == "/".join(parts) and not name.startswith("/")
                and all(x not in (".", "..") and "\0" not in x for x in parts), "source path")
        parent = root
        for part in parts[:-1]:
            parent /= part
            private_directory(parent)
        body, info = read_file(parent / parts[-1], 16 << 20)
        mode = "100755" if info["stat"][2] & 0o111 else "100644"
        row = {"mode": mode, "size": len(body), "sha256": info["sha256"],
               "git_blob": sha1(b"blob " + str(len(body)).encode() + b"\0" + body).hexdigest()}
        require(row == expected, "source differs: " + name)
        actual[name], custody[name] = row, info["stat"]
    require(r._tree(actual) == TREE, "actual source Git tree differs")
    metadata = git_metadata(root)
    require(metadata == source["git_metadata"], "actual private HEAD/index metadata differs")
    require(actual["tools/hia_selfhost_process_owner.py"]["sha256"] == OWNER_SHA,
            "original process owner differs")
    return {"root": str(root), "map": actual, "map_raw": original,
            "map_observation": map_observation, "custody": custody, "git_metadata": metadata}


def git_metadata(root):
    git = root / ".git"
    if not git.exists():
        return {"kind": "source-export", "git_directory_absent": True}
    private_directory(git)
    rows = {}
    for name in ("HEAD", "index", "config", "objects/info/alternates"):
        path = git.joinpath(*PurePosixPath(name).parts)
        if path.exists():
            _, row = read_file(path, 8 << 20)
            rows[name] = row
        else:
            require(not path.is_symlink(), "absent Git metadata must not be a symlink")
            rows[name] = {"absent": True}
    return {"kind": "actual-private-git-metadata", "files": rows,
            "published_commit_not_asserted_as_private_HEAD": True}


def activate_source(source):
    root = Path(source["root"])
    sys.path.insert(0, str(root))
    from hepta.hia_arm64_scalar import _require_hosted_selection
    from hepta.hia_native_helpers import require_no_raw_core_intake
    import hepta
    require(root in Path(hepta.__file__).resolve(strict=True).parents,
            "validation imported a different Hepta source")
    _require_hosted_selection()
    require_no_raw_core_intake()


def tool_snapshot(spec, deadline_ns):
    check_deadline(deadline_ns)
    selected = spec["python"]
    require(type(selected) is dict and set(selected) ==
            {"argv_path", "resolved", "version"} and type(selected["version"]) is str,
            "actual interpreter identity required")
    argv = ordinary_absolute(selected["argv_path"])
    resolved = argv.resolve(strict=True)
    _, result = exact_ref(selected["resolved"], limit=32 << 20, trusted_python=True)
    require(str(resolved) == result["path"] and Path(sys.executable).resolve(strict=True) == resolved
            and platform.python_implementation() == "CPython"
            and platform.python_version() == selected["version"]
            and selected["version"].startswith("3.14."), "original Python implementation/version")
    dependency_raw, dependency_ref = exact_ref(spec["dependency_inventory"], limit=4 << 20)
    inventory = document(dependency_raw)
    require(type(inventory) is dict and inventory.get("schema") ==
            "hepta.audit.python-jsonschema-files.v1" and type(inventory.get("files")) is list
            and 1 <= len(inventory["files"]) <= 2000, "actual JSONSchema dependency inventory")
    import importlib.metadata
    required_distributions = {"jsonschema", "jsonschema-specifications", "referencing", "rpds-py", "attrs"}
    require(set(inventory["distributions"]) == required_distributions,
            "exact JSONSchema dependency set")
    for name, version in inventory["distributions"].items():
        require(importlib.metadata.version(name) == version, "dependency version changed: " + name)
    observed, total = [], 0
    for ref in inventory["files"]:
        check_deadline(deadline_ns)
        body, info = exact_ref(ref, limit=32 << 20, dependency=True)
        total += len(body)
        require(total <= 128 << 20, "bounded dependency bytes")
        observed.append(info)
    # Actual distribution inventory, not a hand-picked implementation subset.
    # Generated bytecode/install metadata remain trusted environment state,
    # not an independently hashed or proved import-implementation closure.
    actual_paths = set()
    for name in required_distributions:
        dist = importlib.metadata.distribution(name)
        require(dist.files is not None, "installed distribution has no file inventory")
        for item in dist.files:
            text = str(item)
            if text.endswith((".pyc", ".pyo")) or Path(text).name in {
                    "RECORD", "INSTALLER", "direct_url.json", "REQUESTED"}:
                continue
            actual_paths.add(str(Path(dist.locate_file(item)).resolve(strict=True)))
    require(actual_paths == {item["path"] for item in observed}, "dependency inventory incomplete")
    require(len(observed) == len(actual_paths), "duplicate dependency input")
    return {"python": result, "argv_path": str(argv), "resolved_path": str(resolved),
            "python_version": platform.python_version(),
            "dependency_inventory": dependency_ref, "dependency_files": observed,
            "stdlib_and_OS": "trusted, not fully hashed by this method",
            "dependency_bytecode_and_optional_imports": "trusted; not attributed to the pinned source-file inventory"}


def owner_ok(owner):
    require(type(owner) is dict and owner.get("status") == "OWNED_PROCESS_COMPLETED"
            and type(owner.get("returncode")) is int and owner["returncode"] == 0
            and type(owner.get("supervisor_returncode")) is int
            and owner["supervisor_returncode"] == 0 and owner.get("timed_out") is False
            and owner.get("exit_observed_before_deadline") is True
            and owner.get("qualification_seconds") == 180 and owner.get("cleanup_seconds") == 3
            and all(owner.get("cleanup", {}).get(key) is True
                    for key in ("complete", "leader_reaped", "observed_echild")),
            "original owner must be successful, on time and completely reaped")


def flags(owners, target):
    require(target in TARGETS, "closed target")
    result = ["--hosted-scalar-object-profile", PROFILES[TARGETS.index(target)],
              "--hosted-scalar-object-owner-profile", PROFILE]
    for role in FLAG_ORDER:
        selected = owners[role]
        option = "--hosted-scalar-object-" + ROLES[role][2] + "-manifest"
        result.extend((option, selected["manifest_path"], option + "-sha256",
                       selected["manifest_sha256"]))
    return result


def retained_inputs(spec, source, directory, deadline_ns):
    check_deadline(deadline_ns)
    from tools.build_hia_json_preflight import admit_cold_build, current_sources
    cold_raw, cold_info = exact_ref(spec["cold"]["outer"])
    nested_raw, nested_info = exact_ref(spec["cold"]["nested"])
    compiler, compiler_info = exact_ref(spec["cold"]["compiler"], limit=4 << 20)
    cold, nested = document(cold_raw), document(nested_raw)
    closure = admit_cold_build(compiler, cold_raw)
    require(len(closure) == 1017 and closure == current_sources()
            and all(source["map"].get(name, {}).get("sha256") == value for name, value in closure.items()),
            "actual complete 048 cold authority")
    require(cold["nested_report"] == nested_info["path"]
            and cold["nested_report_sha256"] == nested_info["sha256"]
            and cold["qualification_wall_limit_seconds"] == 180
            and cold["cleanup_wall_limit_seconds"] == 3, "original cold nested report/budget")
    owner_ok(cold["process_owner"])
    require(nested.get("schema") == "hepta.hia.selfhost-qualification.v6"
            and nested.get("status") == "SELF_HOSTED_FIXED_CORE_PASS"
            and type(nested.get("checks")) is dict and len(nested["checks"]) == 5049
            and all(value is True for value in nested["checks"].values())
            and nested.get("source_manifest") == closure,
            "original full 5049-check nested result")
    scheduling = nested["qualification_scheduling"]
    expected_families = ("capacity", "cfg", "elf", "chain", "owned", "bulk", "loan",
        "resource", "tail", "select", "effects", "multi", "keyword", "signed",
        "scalar-casts", "explicit-traps", "cli", "names", "exports")
    require(scheduling["phase_inventory"] == [family + "-" + label
                for family in expected_families for label in ("original", "modified")]
            and len(scheduling["phase_inventory"]) == 38
            and len(set(scheduling["phase_inventory"])) == 38
            and len(scheduling["phases"]) == 38
            and scheduling["maximum_host_oracle_workers"] == 2
            and scheduling["maximum_archive_workers"] == 1
            and scheduling["maximum_pending_archives"] == 2
            and scheduling["phase_completed_only_after_verified_archive"] is True,
            "original complete 38 phases/two-worker schedule")
    generation_observations, digests = {}, []
    require(type(spec["cold"]["generations"]) is list and len(spec["cold"]["generations"]) == 6,
            "all six original generation files are required")
    stages = nested["generations"] + nested["modified_generations"]
    require(len(stages) == 6, "three original and three modified generations")
    for ref, stage in zip(spec["cold"]["generations"], stages, strict=True):
        check_deadline(deadline_ns)
        raw, observed = exact_ref(ref, limit=4 << 20)
        require(stage["produced_image"] == observed["path"]
                and stage["produced_bytes"] == observed["bytes"]
                and stage["produced_sha256"] == observed["sha256"], "actual generation receipt/bytes")
        generation_observations[observed["path"]] = observed
        digests.append(observed["sha256"])
    require(digests[:3] == [compiler_info["sha256"]] * 3
            and digests[3] != digests[4] == digests[5] and digests[5] != digests[0]
            and cold["generation_sha256"] == digests[:3]
            and cold["modified_generation_sha256"] == digests[3:]
            and compiler_info["path"] == stages[2]["produced_image"],
            "original B/M fixed-point relation")
    selection_raw, selection_info = exact_ref(spec["selection"], limit=1 << 20)
    selection = document(selection_raw)
    require(selection.get("scope") == "MATCHING_SOURCE_COLD_SIX_OWNER_RAW_CORE_INTAKE"
            and selection.get("owner_profile") == PROFILE
            and selection.get("cold_report_sha256") == cold_info["sha256"]
            and selection.get("compiler_sha256") == compiler_info["sha256"]
            and selection.get("target_native_calls") == 0
            and selection.get("whole_backend_self_hosted") is False,
            "original selected six-owner matching-cold provenance")
    require(set(spec["owners"]) == set(ROLES), "six owners and no optional substitute")
    owners = {"compiler_sha256": compiler_info["sha256"]}
    objects, manifest_bytes = {}, {}
    for role, (protocol, source_name, _) in ROLES.items():
        check_deadline(deadline_ns)
        refs = spec["owners"][role]
        require(type(refs) is dict and set(refs) == {"manifest", "image", "build"}, "closed owner inputs")
        manifest_raw, manifest_info = exact_ref(refs["manifest"], limit=1 << 20)
        image_raw, image_info = exact_ref(refs["image"], limit=4 << 20)
        build_raw, build_info = exact_ref(refs["build"], limit=2 << 20)
        manifest, build = document(manifest_raw), document(build_raw)
        name = "examples/hia_bootstrap/" + source_name + ".hepta"
        require(type(manifest) is dict and set(manifest) == {
            "schema", "source_sha256", "image_path", "image_sha256", "compiler_sha256"},
            "closed original native manifest")
        declared = Path(manifest["image_path"])
        if not declared.is_absolute():
            declared = Path(manifest_info["path"]).parent / declared
        require(".." not in declared.parts and str(declared) == image_info["path"],
                "original native manifest relative image location")
        require(manifest["schema"] == "hepta.hia." + protocol + "-native.v1"
                and manifest["compiler_sha256"] == compiler_info["sha256"]
                and manifest["image_sha256"] == image_info["sha256"]
                and manifest["source_sha256"] == source["map"][name]["sha256"],
                "same compiler/current native source/image identity")
        receipt = build["native_compile_receipt"]
        require(build["schema"] == "hepta.hia." + protocol + "-build.v1"
                and build["status"] == "NATIVE_CANDIDATE_BUILT" and build["manifest"] == manifest
                and build["source_manifest"] == closure
                and build["cold_report_sha256"] == cold_info["sha256"]
                and build["production_activated"] is False
                and receipt["status"] == "returned" and type(receipt["abi_status"]) is int
                and receipt["abi_status"] == 0 and receipt["source_unchanged"] is True
                and receipt["artifact_sha256"] == compiler_info["sha256"]
                and receipt["input_sha256"] == manifest["source_sha256"]
                and receipt["input_bytes"] == source["map"][name]["size"]
                and receipt["produced_image"] == image_info["path"]
                and receipt["produced_bytes"] == len(image_raw)
                and receipt["produced_sha256"] == image_info["sha256"],
                "original builder/compile receipt does not bind this image")
        owners[role] = {**manifest, "host": "linux-x86_64-lp64",
                        "manifest_path": manifest_info["path"],
                        "manifest_sha256": manifest_info["sha256"],
                        "image_path": image_info["path"]}
        require(selection.get(role) == owners[role], "complete original selection differs")
        objects[role] = {"manifest": manifest_info, "image": image_info, "build": build_info}
        manifest_bytes[role] = manifest_raw
    require(len({value["manifest_path"] for key, value in owners.items()
                 if key in ROLES}) == 6, "six distinct actual manifests")
    pins = reader(directory)._source_pins(source["map"])
    installed = {}
    require(set(spec["installations"]) == set(TARGETS), "both target installations required")
    for target in TARGETS:
        selected = spec["installations"][target]
        stdout, stdout_info = exact_ref(selected["stdout"], limit=1 << 20)
        stderr, stderr_info = exact_ref(selected["stderr"], limit=1 << 20)
        commands_raw, commands_info = exact_ref(selected["commands"], limit=4 << 20)
        query, records = document(stdout), document(commands_raw)
        require(type(records) is list and records and type(records[0]) is dict, "original query capture")
        original = records[0]
        expected_argv = [spec["python"]["argv_path"], "-B", "-m", "hepta.hia_agent_worker",
                         "--installation-manifest", *flags(owners, target)]
        require(original.get("argv") == expected_argv and original.get("returncode") == 0
                and type(original.get("returncode")) is int and not stderr
                and original["stdout_sha256"] == stdout_info["sha256"]
                and original["stderr_sha256"] == stderr_info["sha256"],
                "original successful one-request worker installation query")
        require(type(query) is dict and set(query) ==
                {"worker_sha256", "backend_sha256", "catalog_sha256"}
                and all(digest(value) for value in query.values())
                and query == selected["pins"] and query["worker_sha256"] == pins["worker_sha256"]
                and query["catalog_sha256"] == pins["catalog_sha256"],
                "actual target worker/backend/catalog pins")
        installed[target] = {"pins": query, "stdout": stdout_info,
                             "stderr": stderr_info, "commands": commands_info}
    return {"cold": {"outer": cold_info, "nested": nested_info, "compiler": compiler_info,
                     "generations": generation_observations},
            "selection": selection_info, "owners": owners, "owner_inputs": objects,
            "manifest_bytes": manifest_bytes, "source_pins": pins, "installations": installed,
            "original_raw_continuous_custody_proved": False}


def serializable_inputs(inputs):
    return {key: value for key, value in inputs.items() if key != "manifest_bytes"}


def snapshot(spec, directory, methods_sha, deadline_ns):
    reject_ambient()
    methods = method_inputs(directory, methods_sha)
    source = source_snapshot(spec, directory, deadline_ns)
    tools = tool_snapshot(spec, deadline_ns)
    activate_source(source)
    inputs = retained_inputs(spec, source, directory, deadline_ns)
    result = {"source": {key: value for key, value in source.items() if key != "map_raw"},
              "methods": methods, "tools": tools, "inputs": serializable_inputs(inputs)}
    check_deadline(deadline_ns)
    return result, source, inputs


def load_binding(path, expected_sha, directory, methods_sha):
    raw, observed = read_file(path, 8 << 20)
    require(digest(expected_sha) and observed["sha256"] == expected_sha, "immutable binding SHA")
    value = document(raw)
    require(value.get("schema") == "hepta.audit.six-owner-platform-binding.v1"
            and value.get("status") == "BOUND_EXISTING_INPUTS"
            and value.get("producer_commit") == COMMIT and value.get("producer_tree") == TREE
            and value["methods_sha256"] == methods_sha
            and value["method_directory"] == str(private_directory(directory))
            and value.get("target_execution") is False and value.get("emission_occurred") is False,
            "actual reviewed producer binding")
    method_inputs(directory, methods_sha)
    return value, observed


def clean_env(tmpdir):
    private_directory(tmpdir)
    return {"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8",
            "PYTHONDONTWRITEBYTECODE": "1", "TMPDIR": str(tmpdir)}


def profile_digest(owners, target, installation):
    from hepta.hia_agent_store import wire as request_wire
    return sha256(request_wire({"schema": "hepta.audit.platform-worker-profile.v1",
                  "target": target, "operator_flags": flags(owners, target),
                  "installation": installation})).hexdigest()


def preparation_ok(binding_path, binding_sha, preparation_sha):
    require(digest(preparation_sha), "original successful preparation summary pin required")
    path = Path(binding_path).parent / "preparation-summary.json"
    raw, observed = read_file(path, 4 << 20)
    require(observed["sha256"] == preparation_sha, "preparation summary changed")
    value = document(raw)
    require(value.get("status") == "PASS" and value.get("metadata_only") is True
            and value.get("within_metadata_budget") is True and value.get("budget_seconds") == 90
            and value["binding"]["path"] == str(binding_path)
            and value["binding"]["sha256"] == binding_sha
            and value["source_tree"] == TREE and value["source_files"] == FILES
            and value["source_bytes"] == SOURCE_BYTES, "preparation was not completed successfully")
    return observed

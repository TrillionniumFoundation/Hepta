#!/usr/bin/env python3
# Copyright 2026 TrillionniumFoundation; SPDX-License-Identifier: Apache-2.0
"""Fixed read-only source observation for one configured complete-pipeline worker.

The controller sends these exact bytes to its ordinary durable process owner.
The only worker command is the selected source's installation-manifest entry.
This program neither builds a producer nor creates an installation admission.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import types

REQUEST_SCHEMA = "hepta.hia.worker-source-observer-request.v1"
REPORT_SCHEMA = "hepta.hia.worker-source-observation.v1"
PROFILE = "hepta.hia.agent.complete-pipeline-source-object.v1"
PIPELINE = (
    "complete_pipeline_source_profile", "complete_pipeline_source_root",
    "complete_pipeline_source_manifest", "complete_pipeline_source_manifest_sha256",
    "complete_pipeline_source_cold_report", "complete_pipeline_source_cold_report_sha256",
)
PINS = {"worker_sha256", "backend_sha256", "catalog_sha256"}
MAX_FILES = 16384
MAX_FILE_BYTES = 16 * 1024 * 1024
MAX_SOURCE_BYTES = 512 * 1024 * 1024
MAX_REPORT_BYTES = 3 * 1024 * 1024
MAX_RECORD_BYTES = 1024 * 1024
MANIFEST_TIMEOUT_SECONDS = 60
SUPPORT_SHA256 = "9e505ef39697fb3f27e05e01e6f363a567c3f0bf90c363e3aaee771741ce709e"


def require(value, message):
    if not value:
        raise ValueError(message)


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def decode(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, "duplicate JSON member")
            result[key] = value
        return result
    def constant(_value):
        raise ValueError("nonfinite JSON number")
    value = json.loads(raw, object_pairs_hook=pairs, parse_constant=constant)
    canonical(value)
    return value


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def object_id(kind, raw):
    return hashlib.sha1(kind.encode("ascii") + b" " + str(len(raw)).encode("ascii")
                        + b"\0" + raw).hexdigest()


def absolute(value):
    require(type(value) is str and value.startswith("/") and len(value.encode()) <= 4096
            and not any(ord(c) < 32 for c in value)
            and not any(part in ("", ".", "..") for part in value.split("/")[1:]),
            "normal named absolute path required")
    return Path(value)


def relative(value):
    require(type(value) is str and value and not value.startswith("/")
            and len(value.encode()) <= 4096 and not any(ord(c) < 32 for c in value)
            and not any(part in ("", ".", "..", ".git") for part in value.split("/")),
            "ordinary relative source path required")
    return value


def parent_descriptor(path):
    path = absolute(str(path))
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
    descriptor = os.open("/", flags)
    try:
        for part in path.parts[1:-1]:
            child = os.open(part, flags, dir_fd=descriptor)
            os.close(descriptor)
            descriptor = child
        return descriptor, path.name
    except BaseException:
        os.close(descriptor)
        raise


def snapshot(path, label="source input", max_bytes=MAX_FILE_BYTES):
    parent, name = parent_descriptor(path)
    try:
        descriptor = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK,
                             dir_fd=parent)
    finally:
        os.close(parent)
    try:
        before = os.fstat(descriptor)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                and before.st_uid in (0, os.getuid()) and not before.st_mode & 0o022,
                label + ": trusted single-link ordinary file required")
        require(before.st_size <= max_bytes, label + ": file exceeds snapshot bound")
        with os.fdopen(descriptor, "rb", closefd=False) as stream:
            raw = stream.read(max_bytes + 1)
        after = os.fstat(descriptor)
        fields = ("st_dev", "st_ino", "st_size", "st_mtime_ns", "st_ctime_ns",
                  "st_mode", "st_uid", "st_nlink")
        require(len(raw) == before.st_size and len(raw) <= max_bytes
                and all(getattr(before, key) == getattr(after, key) for key in fields),
                label + ": source changed during descriptor read")
        return raw, {"path": str(absolute(str(path))), "bytes": len(raw),
                     "sha256": digest(raw), "source_mode": format(stat.S_IMODE(before.st_mode), "04o")}
    finally:
        os.close(descriptor)


def read_pinned(path, expected, label, max_bytes=MAX_FILE_BYTES):
    require(type(expected) is str and re.fullmatch(r"[0-9a-f]{64}", expected),
            label + ": full SHA256 required")
    raw, metadata = snapshot(path, label, max_bytes)
    require(metadata["sha256"] == expected, label + ": original SHA256 differs")
    return raw, metadata


def git(root, *arguments):
    result = subprocess.run(["/usr/bin/git", "--no-replace-objects", "--no-optional-locks",
                             "-c", "core.fsmonitor=false", "-c", "core.untrackedCache=false",
                             "-c", "core.hooksPath=/dev/null",
                             "-C", str(root), *arguments], capture_output=True, timeout=30,
                            env={"PATH": "/usr/bin:/bin", "LANG": "C", "LC_ALL": "C",
                                 "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null"})
    require(result.returncode == 0, "original Git source identity unavailable")
    require(len(result.stdout) <= 4 * 1024 * 1024 and len(result.stderr) <= 65536,
            "Git observation exceeds bounded inventory")
    return result.stdout


def tree_id(files):
    """Reconstruct Git's original tree from every ordinary blob and mode."""
    root = {}
    for path, row in files.items():
        node = root
        parts = relative(path).split("/")
        for part in parts[:-1]:
            existing = node.setdefault(part, {})
            require(type(existing) is dict, "source tree file/directory collision")
            node = existing
        require(parts[-1] not in node, "source tree duplicate file or directory")
        node[parts[-1]] = (row["mode"], row["git_blob"])
    def encode(node):
        rows = []
        for name, value in node.items():
            if type(value) is dict:
                mode, oid, sort_name = "40000", encode(value), name.encode() + b"/"
            else:
                mode, oid = value
                sort_name = name.encode()
            rows.append((sort_name, mode.encode() + b" " + name.encode() + b"\0" + bytes.fromhex(oid)))
        return object_id("tree", b"".join(row for _, row in sorted(rows)))
    return encode(root)


def source_snapshot(root, commit, tree):
    root = absolute(str(root))
    require(re.fullmatch(r"[0-9a-f]{40}", commit) and re.fullmatch(r"[0-9a-f]{40}", tree),
            "exact original commit and tree required")
    parent, name = parent_descriptor(root)
    try:
        descriptor = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC,
                             dir_fd=parent)
    finally:
        os.close(parent)
    try:
        before = os.fstat(descriptor)
        require(before.st_uid in (0, os.getuid()) and not before.st_mode & 0o022,
                "trusted source directory required")
        require(git(root, "rev-parse", "--show-toplevel").decode().strip() == str(root)
                and git(root, "rev-parse", "HEAD").decode().strip() == commit
                and git(root, "rev-parse", "HEAD^{tree}").decode().strip() == tree,
                "source root or original commit/tree differs")
        require(not git(root, "status", "--porcelain=v1", "--untracked-files=all"),
                "complete selected source is dirty")
        raw_commit = git(root, "cat-file", "commit", commit)
        require(len(raw_commit) <= 65536 and object_id("commit", raw_commit) == commit
                and raw_commit.startswith(b"tree " + tree.encode() + b"\n"),
                "raw original commit identity differs")
        rows = git(root, "ls-tree", "-r", "-z", commit).split(b"\0")
        require(1 < len(rows) <= MAX_FILES + 1 and rows[-1] == b"", "bounded full tree required")
        files, total = {}, 0
        for row in rows[:-1]:
            metadata, path_raw = row.split(b"\t", 1)
            mode, kind, oid = metadata.decode("ascii").split()
            path = relative(path_raw.decode("utf-8"))
            require(kind == "blob" and mode in ("100644", "100755") and path not in files,
                    "complete tree contains a nonordinary or duplicate source")
            raw, actual = snapshot(root / path)
            require(object_id("blob", raw) == oid
                    and (bool(int(actual["source_mode"], 8) & 0o111) == (mode == "100755")),
                    "actual source bytes or executable mode differ from original Git")
            total += len(raw)
            require(total <= MAX_SOURCE_BYTES, "complete source exceeds total byte bound")
            files[path] = {"mode": mode, "source_mode": actual["source_mode"],
                           "git_blob": oid, "size": len(raw), "sha256": digest(raw)}
        require(tree_id(files) == tree, "full file set does not reconstruct original tree")
        linked_parent, linked_name = parent_descriptor(root)
        try:
            linked = os.stat(linked_name, dir_fd=linked_parent, follow_symlinks=False)
        finally:
            os.close(linked_parent)
        # The actual file snapshots are descriptor based. Root identity also
        # remains fixed throughout this complete traversal.
        after = os.fstat(descriptor)
        require((before.st_dev, before.st_ino) == (after.st_dev, after.st_ino)
                == (linked.st_dev, linked.st_ino), "source root changed during observation")
        return {"root": str(root), "commit": commit, "tree": tree, "commit_hex": raw_commit.hex(),
                "clean": True, "file_count": len(files), "total_bytes": total,
                "files_sha256": digest(canonical(files)), "files": files}
    finally:
        os.close(descriptor)


def validate_request(value):
    require(type(value) is dict and set(value) == {"schema", "observation_id", "phase", "controller",
            "worker", "source_pair", "hepta_tree", "selection"} and value["schema"] == REQUEST_SCHEMA,
            "explicit versioned controller/worker observation required")
    require(type(value["observation_id"]) is str
            and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}", value["observation_id"])
            and value["phase"] in ("before", "after"), "fixed observation identity and phase required")
    pair = value["source_pair"]
    require(type(pair) is dict and set(pair) == {"hepta_commit", "runtime_commit", "installation"}
            and all(type(pair[key]) is str and re.fullmatch(r"[0-9a-f]{40}", pair[key])
                    for key in ("hepta_commit", "runtime_commit")), "exact source pair required")
    pins = pair["installation"]
    require(type(pins) is dict and set(pins) == PINS
            and all(type(item) is str and re.fullmatch(r"[0-9a-f]{64}", item) for item in pins.values()),
            "complete explicit installation pins required")
    require(type(value["hepta_tree"]) is str and re.fullmatch(r"[0-9a-f]{40}", value["hepta_tree"]),
            "exact worker tree required")
    worker = value["worker"]
    require(type(worker) is dict and set(worker) == {"host", "root", "python_executable", "host_policy_sha256"}
            and type(worker["host"]) is str and re.fullmatch(r"[A-Za-z0-9._@-]{1,128}", worker["host"])
            and type(worker["host_policy_sha256"]) is str
            and re.fullmatch(r"[0-9a-f]{64}", worker["host_policy_sha256"]), "configured worker identity required")
    absolute(worker["root"])
    absolute(worker["python_executable"])
    controller = value["controller"]
    require(type(controller) is dict and set(controller) == {"system", "machine", "runtime_root", "runtime_tree",
            "runtime_binary", "runtime_binary_sha256", "configuration_sha256", "transport_sha256"},
            "explicit controller identity required")
    require(type(controller["system"]) is str and controller["system"]
            and type(controller["machine"]) is str and controller["machine"]
            and type(controller["runtime_tree"]) is str
            and re.fullmatch(r"[0-9a-f]{40}", controller["runtime_tree"]), "controller source/platform required")
    absolute(controller["runtime_root"])
    absolute(controller["runtime_binary"])
    for key in ("runtime_binary_sha256", "configuration_sha256", "transport_sha256"):
        require(type(controller[key]) is str and re.fullmatch(r"[0-9a-f]{64}", controller[key]),
                "controller full identity pin required")
    selection = value["selection"]
    require(type(selection) is dict and set(selection) == set(PIPELINE)
            and all(type(item) is str for item in selection.values())
            and selection[PIPELINE[0]] == PROFILE and selection[PIPELINE[1]] == worker["root"],
            "exact complete-pipeline source selection required")
    for key in (PIPELINE[1], PIPELINE[2], PIPELINE[4]):
        absolute(selection[key])
    require(selection[PIPELINE[2]] != selection[PIPELINE[4]]
            and all(re.fullmatch(r"[0-9a-f]{64}", selection[key]) for key in (PIPELINE[3], PIPELINE[5])),
            "distinct pinned manifest/cold originals required")
    return value


def selected_originals(selection):
    result = {}
    for label, path_key, hash_key in (("manifest", PIPELINE[2], PIPELINE[3]), ("cold", PIPELINE[4], PIPELINE[5])):
        raw, metadata = read_pinned(selection[path_key], selection[hash_key], label, MAX_RECORD_BYTES)
        decode(raw)
        result[label] = {**metadata, "utf8": raw.decode("utf-8")}
    executable = absolute(selection[PIPELINE[2]]).parent / "hia-workspace-compile"
    raw, metadata = snapshot(executable, "original complete producer", MAX_FILE_BYTES)
    require(int(metadata["source_mode"], 8) & 0o100, "original producer is not executable by its owner")
    result["executable"] = metadata
    return result


def observe(request):
    request = validate_request(request)
    worker, pair, selection = request["worker"], request["source_pair"], request["selection"]
    root = absolute(worker["root"])
    require(os.getcwd() == str(root) and sys.flags.isolated and sys.dont_write_bytecode,
            "observer requires the original isolated interpreter and worker cwd")
    require(os.uname().sysname == "Linux", "selected worker source must run on Linux")
    first = source_snapshot(root, pair["hepta_commit"], request["hepta_tree"])
    require(first["files"]["tools/hia_candidate_preflight.py"]["sha256"] == SUPPORT_SHA256,
            "selected source requires a newly reviewed preflight support version")
    support_path = root / "tools/hia_candidate_preflight.py"
    support_raw, _ = read_pinned(support_path, first["files"]["tools/hia_candidate_preflight.py"]["sha256"],
                                 "original preflight support", 1024 * 1024)
    support = types.ModuleType("original_hia_candidate_preflight")
    support.__file__ = str(support_path)
    exec(compile(support_raw, str(support_path), "exec"), support.__dict__)
    support.snapshot, support.read_pinned = snapshot, read_pinned
    support.require_uncached_worker_source(root, pipeline=True)
    inventory = support.worker_inventory(root)
    require(support.worker_matches_commit(root, pair["hepta_commit"], inventory),
            "actual worker inventory differs from original source")
    require(digest(canonical(inventory)) == pair["installation"]["worker_sha256"],
            "independently observed worker inventory differs from selected pin")
    before_originals = selected_originals(selection)
    expected_argv = [worker["python_executable"], "-I", "-B", str(root / support.PIPELINE_LAUNCHER),
                     *[part for key in PIPELINE for part in ("--" + key.replace("_", "-"), selection[key])],
                     "--installation-manifest"]
    command = {}
    def installation_run(argv, **kwargs):
        require(not command and argv == expected_argv and kwargs == {
            "cwd": root, "capture_output": True, "timeout": MANIFEST_TIMEOUT_SECONDS},
            "only the fixed original installation-manifest command is admitted")
        completed = subprocess.run(argv, **kwargs)
        require(len(completed.stdout) <= 65536 and len(completed.stderr) <= 65536,
                "installation-manifest output exceeds observation bound")
        command.update({"argv": argv, "cwd": str(root), "timeout_seconds": MANIFEST_TIMEOUT_SECONDS,
                        "returncode": completed.returncode, "stdout_hex": completed.stdout.hex(),
                        "stderr_hex": completed.stderr.hex(), "stdout_sha256": digest(completed.stdout),
                        "stderr_sha256": digest(completed.stderr)})
        return completed
    support.subprocess = types.SimpleNamespace(run=installation_run)
    installation = support.installed_pins(root, Path(worker["python_executable"]), selection=selection)
    require(installation == pair["installation"] and command.get("returncode") == 0,
            "actual worker installation differs from selected complete source pair")
    after_originals = selected_originals(selection)
    require(before_originals == after_originals, "selected producer originals changed during observation")
    last = source_snapshot(root, pair["hepta_commit"], request["hepta_tree"])
    require(first == last, "full source changed during installation observation")
    # Reuse a single retained file map only after both complete independent
    # traversals compare equal. Each endpoint retains its map digest and counts.
    after_identity = {key: value for key, value in last.items() if key != "files"}
    report = {"schema": REPORT_SCHEMA, "status": "observed", "binding": request,
              "source_before": first, "source_after": after_identity,
              "worker_source_files": inventory, "installation": installation,
              "installation_command": command, "selected_originals": before_originals,
              "selected_originals_after_sha256": digest(canonical(after_originals)),
              "platform": {"system": os.uname().sysname, "machine": os.uname().machine, "uid": os.getuid()},
              "source_files_changed": False, "production_deployed": False,
              "execution_qualified": False, "interpreter_provenance_attested": False}
    raw = canonical(report) + b"\n"
    require(len(raw) <= MAX_REPORT_BYTES, "complete source report exceeds owner output bound")
    return raw


def main():
    try:
        require(len(sys.argv) == 2 and len(sys.argv[1].encode()) <= 65536,
                "one bounded observation binding required")
        raw = observe(decode(sys.argv[1]))
        sys.stdout.buffer.write(raw)
        sys.stdout.buffer.flush()
        return 0
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, subprocess.SubprocessError) as error:
        sys.stderr.write(json.dumps({"status": "rejected", "error_type": type(error).__name__,
                                    "error": str(error)[:1024], "production_deployed": False}) + "\n")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

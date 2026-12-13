"""Prepare only the official derived contract for the fixed bd2 retained consumer.

This is metadata authoring, not Source/device/native qualification. Execute only
after the separately frozen actual binding enables a new private checkout.
"""
from __future__ import annotations

import argparse
import hashlib
from copy import deepcopy
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import signal
import stat
import subprocess
import sys
import time

START = time.monotonic()
WHOLE_SECONDS = 90
COMMAND_SECONDS = 30
CAPTURE_CLEANUP_SECONDS = 3
DEADLINE = START + WHOLE_SECONDS
BASE_COMMIT = "bd2e6a9bdb44a1a40f9eecb2eb55f3af7329c3ab"
BASE_TREE = "ac7b49753e4df6bd04a03503cbd3432778d7bce0"
AUTHORED_TREE = "e3465576b5e39077ec92d9f12ea087ebd6cd022f"
CONTRACT = "docs/HIA_SELFHOST_CORE_SUPPORT.json"
GENERATOR = "tools/generate_hia_selfhost_contract.py"


def require(value, message):
    if not value:
        raise ValueError(message)


def remaining():
    value = DEADLINE - time.monotonic()
    require(value > 0, "original metadata whole deadline expired")
    return value


def pairs(items):
    out = {}
    for key, value in items:
        require(key not in out, "duplicate JSON key")
        out[key] = value
    return out


def parse(raw):
    return json.loads(raw.decode("utf-8"), object_pairs_hook=pairs,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))


def wire(value):
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()


def identity(raw):
    return {"size": len(raw), "sha256": sha256(raw).hexdigest(),
            "git_blob": sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def signature(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid,
            info.st_nlink, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def read_file(path, *, owner=None, maximum=16 << 20):
    remaining()
    path = Path(path)
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
            and before.st_uid == (os.geteuid() if owner is None else owner)
            and not before.st_mode & 0o022 and before.st_size <= maximum,
            "owned ordinary stable input required: " + str(path))
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        opened = os.fstat(fd)
        require(signature(opened) == signature(before), "input changed before open")
        pieces = []
        while True:
            remaining()
            block = os.read(fd, min(1 << 20, maximum + 1))
            if not block:
                break
            pieces.append(block)
            require(sum(map(len, pieces)) <= maximum, "input size limit")
        raw = b"".join(pieces)
        require(len(raw) == before.st_size and signature(os.fstat(fd)) == signature(before),
                "input changed during read")
    finally:
        os.close(fd)
    require(signature(path.lstat()) == signature(before), "input path changed")
    remaining()
    return raw, before


PREINSTALLED_TOOL_CLASS = "github-hosted-fixed-preinstalled-dependency.v1"
PREINSTALLED_TOOLS = {
    "python": ("/opt/hostedtoolcache/Python/3.14.10/x64/bin/python3.14", 16 << 20),
    "git": ("/usr/bin/git", 128 << 20),
}

def tool_stat(info):
    return {name: getattr(info, "st_" + name) for name in
        ("dev", "ino", "mode", "uid", "gid", "nlink", "size", "mtime_ns", "ctime_ns")}

def read_preinstalled_tool(invocation, kind, observations):
    # This shared dependency class does not change private input/evidence readers.
    # Positive hard-link counts are allowed only for these two exact resolved tools.
    row = {"kind": kind, "requested_path": str(invocation),
        "dependency_class": PREINSTALLED_TOOL_CLASS, "status": "STARTED"}
    observations.append(row)
    try:
        remaining()
        require(kind in PREINSTALLED_TOOLS, "fixed preinstalled tool kind required")
        expected, maximum = PREINSTALLED_TOOLS[kind]
        row.update(expected_resolved_path=expected, maximum_bytes=maximum,
            hard_link_policy="positive; shared preinstalled tool, not private single-link custody")
        requested = Path(invocation)
        require(requested.is_absolute(), "absolute preinstalled tool invocation required")
        path = requested.resolve(strict=True)
        row["resolved_path"] = str(path)
        require(str(path) == expected, "preinstalled tool resolved path is not allowlisted")
        before = path.lstat()
        row["before"] = tool_stat(before)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink >= 1
            and before.st_uid in (0, os.geteuid()) and before.st_mode & 0o111
            and not before.st_mode & 0o022 and 0 <= before.st_size <= maximum,
            "fixed preinstalled executable custody refused: " + str(path))
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
        try:
            opened = os.fstat(fd); row["opened"] = tool_stat(opened)
            require(signature(opened) == signature(before), "preinstalled tool changed before open")
            chunks = []; total = 0
            while True:
                remaining()
                block = os.read(fd, min(1 << 20, maximum + 1 - total))
                if not block: break
                chunks.append(block); total += len(block)
                require(total <= maximum, "preinstalled tool byte limit")
            raw = b"".join(chunks)
            after = os.fstat(fd); row["after_fd"] = tool_stat(after)
            require(total == before.st_size and signature(after) == signature(before),
                "preinstalled tool changed during read")
        finally:
            os.close(fd)
        after_path = path.lstat(); row["after_path"] = tool_stat(after_path)
        require(signature(after_path) == signature(before)
            and requested.resolve(strict=True) == path, "preinstalled tool path changed")
        remaining()
        row.update(status="PASS", content={"bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()})
        return raw, before, path
    except BaseException as error:
        row.update(status="FAIL", error_type=type(error).__name__, error=str(error))
        raise


def exact_reference(ref, *, owner=None):
    require(type(ref) is dict and set(ref) == {"path", "size", "sha256"},
            "exact file reference")
    require(type(ref["path"]) is str and Path(ref["path"]).is_absolute(),
            "absolute observed input path")
    raw, info = read_file(ref["path"], owner=owner)
    require(len(raw) == ref["size"] and sha256(raw).hexdigest() == ref["sha256"],
            "input reference mismatch")
    return raw, info


def git_tree(rows):
    root = {}
    for path, row in rows.items():
        node = root
        components = path.split("/")
        for part in components[:-1]:
            node = node.setdefault(part, {})
        require(components[-1] not in node, "duplicate tree path")
        node[components[-1]] = ("blob", row)
    def recurse(node):
        entries = []
        for name, value in node.items():
            if isinstance(value, tuple):
                mode, digest = value[1]["mode"], value[1]["git_blob"]
                order = name.encode()
            else:
                mode, digest = "40000", recurse(value)
                order = (name + "/").encode()
            entries.append((order, mode.encode() + b" " + name.encode() + b"\0"
                            + bytes.fromhex(digest)))
        raw = b"".join(value for _, value in sorted(entries))
        return sha1(b"tree " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    return recurse(root)


def source_snapshot(root, expected):
    require(root.is_absolute() and root.resolve() == root and root.is_dir()
            and not root.is_symlink(), "exact source directory")
    actual = set()
    for directory, dirs, files in os.walk(root, followlinks=False):
        remaining()
        if Path(directory) == root and ".git" in dirs:
            dirs.remove(".git")
        for name in dirs:
            child = Path(directory) / name
            require(not child.is_symlink() and child.is_dir(), "directory symlink refused")
        for name in files:
            actual.add((Path(directory) / name).relative_to(root).as_posix())
    require(actual == set(expected), "full source inventory differs")
    rows = {}
    for path in sorted(expected):
        raw, info = read_file(root / path)
        row = {"mode": "100755" if info.st_mode & 0o111 else "100644", **identity(raw)}
        require({key: row[key] for key in ("mode", "size", "git_blob")} == expected[path],
                "full source bytes differ: " + path)
        rows[path] = row
    return rows


def metadata_snapshot(root, expected):
    require(type(expected) is dict and set(expected) == {".git/HEAD", ".git/index"},
            "observed live HEAD and index required")
    git_directory = root / ".git"
    git_info = git_directory.lstat()
    require(stat.S_ISDIR(git_info.st_mode) and git_info.st_uid == os.geteuid()
            and not git_directory.is_symlink(), "ordinary task Git directory")
    result = {}
    for relative, pin in expected.items():
        require(type(pin) is dict and set(pin) == {"size", "sha256"},
                "observed metadata identity required")
        raw, _ = read_file(root / relative)
        result[relative] = {"size": len(raw), "sha256": sha256(raw).hexdigest()}
        require(result[relative] == pin, "actual live metadata differs")
    return result


def create(path, raw):
    with Path(path).open("xb") as handle:
        handle.write(raw)
        handle.flush()
        os.fsync(handle.fileno())


def run_command(label, argv, root, output, report):
    remaining()
    timeout = min(COMMAND_SECONDS, remaining() - CAPTURE_CLEANUP_SECONDS)
    require(timeout > 0, "no time remains for command and original cleanup")
    row = {"label": label, "argv": argv, "command_seconds": COMMAND_SECONDS,
           "effective_seconds": timeout, "capture_cleanup_seconds": CAPTURE_CLEANUP_SECONDS,
           "started_monotonic": time.monotonic(), "status": "STARTED",
           "cleanup_scope": "owned process group and reaped leader, not subreaper or ECHILD"}
    report["commands"].append(row)
    proc = None
    out, err = b"", b""
    failure = None
    try:
        proc = subprocess.Popen(argv, cwd=root, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                start_new_session=True, env={**os.environ,
                                    "PYTHONDONTWRITEBYTECODE": "1"})
        try:
            out, err = proc.communicate(timeout=timeout)
        except subprocess.TimeoutExpired as error:
            row["timed_out"] = True
            if error.output is not None:
                out = error.output
            if error.stderr is not None:
                err = error.stderr
            raise
        row.update(returncode=proc.returncode, timed_out=False, status="COMPLETED")
        require(time.monotonic() - row["started_monotonic"] <= timeout,
                "command returned after original command deadline")
        require(proc.returncode == 0, "official generation command failed")
    except BaseException as error:
        failure = error
        row.update(status="FAIL", error=type(error).__name__ + ": " + str(error))
        if proc is not None:
            row["group_cleanup_attempted"] = True
            cleanup_end = min(DEADLINE, time.monotonic() + CAPTURE_CLEANUP_SECONDS)
            try:
                os.killpg(proc.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            try:
                latest_out, latest_err = proc.communicate(
                    timeout=max(0.001, min(1.0, cleanup_end - time.monotonic())))
                if latest_out is not None:
                    out = latest_out
                if latest_err is not None:
                    err = latest_err
            except subprocess.TimeoutExpired as partial:
                if partial.output is not None:
                    out = partial.output
                if partial.stderr is not None:
                    err = partial.stderr
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                try:
                    latest_out, latest_err = proc.communicate(
                        timeout=max(0.001, cleanup_end - time.monotonic()))
                    if latest_out is not None:
                        out = latest_out
                    if latest_err is not None:
                        err = latest_err
                except subprocess.TimeoutExpired as final_partial:
                    if final_partial.output is not None:
                        out = final_partial.output
                    if final_partial.stderr is not None:
                        err = final_partial.stderr
                    row["cleanup_incomplete"] = True
    finally:
        require(type(out) is bytes and type(err) is bytes, "original raw capture bytes")
        create(output / (label + ".stdout"), out)
        create(output / (label + ".stderr"), err)
        row.update(stdout=identity(out), stderr=identity(err),
                   leader_returncode=None if proc is None else proc.poll(),
                   elapsed_seconds=time.monotonic() - row["started_monotonic"])
    if failure is not None:
        raise failure
    remaining()
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binding", required=True, type=Path)
    args = parser.parse_args()
    binding_raw, _ = read_file(args.binding)
    binding = parse(binding_raw)
    require(binding.get("schema") == "hepta.audit.retained-bd2-consumer-generation.v1"
            and binding.get("enabled") is True, "generation binding disabled")
    require(binding.get("consumer_parent") == BASE_COMMIT
            and binding.get("consumer_parent_tree") == BASE_TREE
            and binding.get("authored_tree") == AUTHORED_TREE, "fixed consumer lineage")
    require(binding.get("budgets") == {"whole_seconds": WHOLE_SECONDS,
            "command_seconds": COMMAND_SECONDS, "capture_cleanup_seconds": CAPTURE_CLEANUP_SECONDS},
            "unchanged metadata budgets")
    own_raw, _ = read_file(Path(__file__).resolve())
    require(binding.get("method_sha256") == sha256(own_raw).hexdigest(), "frozen method")
    root = Path(binding["source_root"])
    output = Path(binding["output_directory"])
    require(root.is_absolute() and output.is_absolute()
            and not output.is_relative_to(root) and output.parent.resolve() == output.parent,
            "independent absolute source and output")
    require(not output.exists() and not output.is_symlink(), "new output required")
    output.mkdir(mode=0o700)
    report = {"schema": "hepta.audit.retained-bd2-consumer-generation-result.v1",
              "status": "STARTED", "binding_sha256": sha256(binding_raw).hexdigest(),
              "consumer_parent": BASE_COMMIT, "consumer_parent_tree": BASE_TREE,
              "authored_tree": AUTHORED_TREE, "commands": [], "budgets": binding["budgets"],
              "official_generation_only": True, "source_tests_executed": False,
              "native_images_executed": False, "solver_executed": False,
              "device_execution": False, "qualification_transfer": False,
              "tool_observations": []}
    before = None
    try:
        inventory_raw, _ = exact_reference(binding["source_inventory"])
        expected = parse(inventory_raw)
        require(type(expected) is dict and len(expected) == 3231
                and git_tree(expected) == AUTHORED_TREE, "fixed complete authored source map")
        before = source_snapshot(root, expected)
        require(git_tree(before) == AUTHORED_TREE, "actual authored source tree")
        before_meta = metadata_snapshot(root, binding["live_metadata"])
        report["source_before"] = {"files": len(before),
            "bytes": sum(row["size"] for row in before.values()),
            "tree": git_tree(before), "map_sha256": sha256(wire(before)).hexdigest()}
        create(output / "source-before.json", wire(before))
        report["live_metadata_before"] = before_meta
        python = binding["python"]
        require(type(python) is dict and set(python) == {"path", "size", "sha256", "uid"},
                "observed interpreter required")
        require(type(python["uid"]) is int and python["uid"] in (0, os.geteuid()),
                "observed ordinary system or task interpreter")
        pyraw, pyinfo, pypath = read_preinstalled_tool(python["path"], "python", report["tool_observations"])
        require(str(pypath) == python["path"] and len(pyraw) == python["size"]
                and sha256(pyraw).hexdigest() == python["sha256"] and pyinfo.st_uid == python["uid"],
                "exact fixed interpreter identity")
        require(Path(python["path"]).resolve() == Path(python["path"])
                and pyinfo.st_mode & 0o111
                and Path(sys.executable).resolve() == Path(python["path"]),
                "exact already-installed interpreter")
        report["python"] = python
        authority_raw, _ = exact_reference(binding["authority_paths"])
        authority = parse(authority_raw)
        require(type(authority) is list and authority == sorted(set(authority))
                and all(path in before for path in authority), "exact source authority paths")
        old_raw, _ = read_file(root / CONTRACT)
        old_contract = parse(old_raw)
        expected_contract = deepcopy(old_contract)
        expected_contract["source_identity"]["files"] = {
            path: before[path]["sha256"] for path in authority}
        old_files = old_contract["source_identity"]["files"]
        require(set(authority) - set(old_files) == {
            "tools/hia_arm64_scalar_subjects.py", "tests/test_hia_arm64_scalar_subjects.py"}
            and not set(old_files) - set(authority), "only the two new authority paths")
        report["authority"] = {"before": len(old_files), "after": len(authority),
                               "paths_sha256": sha256(authority_raw).hexdigest()}
        original_contract_pin = identity(old_raw)
        first_raw = None
        for number in (1, 2):
            run_command("official-contract-round-" + str(number),
                        [python["path"], "-B", str(root / GENERATOR)], root, output, report)
            raw, _ = read_file(root / CONTRACT)
            require(parse(raw) == expected_contract,
                    "official contract changed outside exact current source fingerprints")
            if first_raw is None:
                first_raw = raw
            else:
                require(raw == first_raw, "official contract not byte-idempotent")
            create(output / ("contract-round-" + str(number) + ".json"), raw)
        run_command("official-contract-check",
                    [python["path"], "-B", str(root / GENERATOR), "--check"], root, output, report)
        after_expected = deepcopy(expected)
        after_expected[CONTRACT] = {"mode": expected[CONTRACT]["mode"],
                                   "size": len(first_raw), "git_blob": identity(first_raw)["git_blob"]}
        after = source_snapshot(root, after_expected)
        require(metadata_snapshot(root, binding["live_metadata"]) == before_meta,
                "live HEAD or index changed")
        pyafter, after_info, after_path = read_preinstalled_tool(python["path"], "python", report["tool_observations"])
        require(pyafter == pyraw and after_path == pypath and signature(after_info) == signature(pyinfo),
                "interpreter bytes or observed custody changed")
        require(read_file(args.binding)[0] == binding_raw, "binding bytes changed")
        require(read_file(Path(__file__).resolve())[0] == own_raw, "method bytes changed")
        require(exact_reference(binding["source_inventory"])[0] == inventory_raw
                and exact_reference(binding["authority_paths"])[0] == authority_raw,
                "preparation inputs changed")
        create(output / "source-after.json", wire(after))
        # Official target qualifiers consume the exact path -> SHA256 projection.
        consumer_hashes = {path: row["sha256"] for path, row in after.items()}
        consumer_manifest_raw = wire(consumer_hashes)
        create(output / "consumer-source-sha256.json", consumer_manifest_raw)
        report["consumer_source_manifest"] = identity(consumer_manifest_raw)
        report.update(status="PASS", source_after={"files": len(after),
            "bytes": sum(row["size"] for row in after.values()), "tree": git_tree(after),
            "map_sha256": sha256(wire(after)).hexdigest()},
            original_contract=original_contract_pin, generated_contract=identity(first_raw),
            official_generator_invocations=3, official_generation_rounds=2,
            source_difference_paths=[CONTRACT], live_metadata_after=before_meta)
        remaining()
    except BaseException as error:
        report.update(status="FAIL", error=type(error).__name__ + ": " + str(error))
        raise
    finally:
        report["whole_seconds"] = time.monotonic() - START
        report["whole_deadline_passed"] = time.monotonic() < DEADLINE
        if not report["whole_deadline_passed"]:
            report["status"] = "FAIL"
        create(output / "generation-summary.json", wire(report))
    print(json.dumps({"status": report["status"], "output": str(output),
                      "summary_sha256": sha256(wire(report)).hexdigest()}, sort_keys=True), flush=True)
    remaining()
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())

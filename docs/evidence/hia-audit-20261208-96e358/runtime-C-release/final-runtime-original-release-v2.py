"""Run the three unchanged release product blocks on one frozen final Runtime.

This is an ordinary, isolated audit checkout, not a privileged security sandbox.
The original 5400-second qualification deadline includes initial and terminal
source checks. A failed run may spend up to 300 additional seconds collecting
terminal evidence, but that time can never turn the run into a passing result.
"""

from pathlib import Path, PurePosixPath
import argparse
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import time
import traceback


PLAN_SHA256 = "378e0493951490a52d271322626c11abb1bcf4dd4dd207ab04b41e530661c30e"
OWNER_SHA256 = "62f703626faf526b1c8adf642b6706318343e0734f2d28b74659c21f582a3f3f"
WORKFLOW_SHA256 = "d4a1bae5a9ed6b9e9b8bbe14f7152be41c7d57ab722e3ed457ca083db6ceef13"
OLD_LOG_SHA256 = "503883c39e7ad5db2f7f40b84f19991717f78f39570a93d0083bed84fbcf476b"
FINAL_TUPLES = {
    ".github/hia-common-source-tuple.json":
        (764, "793cad8925bca45d2475300ab0fe83e55e0ac76adfb1415c1b7627d2d18402e0"),
    ".github/hia-current-native-candidate.json":
        (375, "d98d4d6b5aa36628ba270476001730986d8d96e8eb2ee0697a2c30ae46034212"),
}
QUALIFICATION_SECONDS = 5400
FAILED_EVIDENCE_SECONDS = 300
EXPECTED_FILES = 30976
EXPECTED_BYTES = 1222398886
RESULT_RE = re.compile(
    r"^\s*(PASS|FAIL)\s+\[\s*([0-9.]+)s\]\s+"
    r"\(\s*(\d+)\s*/\s*(\d+)\s*\)\s+(\S+)\s+(\S+)\s*$", re.M)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def strict_pairs(pairs):
    value = {}
    for key, item in pairs:
        require(key not in value, "duplicate JSON key: " + key)
        value[key] = item
    return value


def strict_json(raw):
    return json.loads(raw, object_pairs_hook=strict_pairs,
                      parse_constant=lambda item: (_ for _ in ()).throw(
                          ValueError("non-finite JSON: " + item)))


def digest_bytes(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def stamp(value):
    return [value.st_dev, value.st_ino, value.st_mode, value.st_uid,
            value.st_gid, value.st_nlink, value.st_size,
            value.st_mtime_ns, value.st_ctime_ns]


def check_time(deadline):
    if time.monotonic() >= deadline:
        raise TimeoutError("active observation deadline expired")


def read_regular(path, *, deadline, collect=False, expected_size=None):
    """Hash complete ordinary file bytes and retain before/after path identity."""
    check_time(deadline)
    descriptor = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK)
    chunks = []
    with os.fdopen(descriptor, "rb") as stream:
        before = os.fstat(stream.fileno())
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1,
                "input must be a single-link regular file: " + str(path))
        if expected_size is not None:
            require(before.st_size == expected_size, "file size differs: " + str(path))
        sha256 = hashlib.sha256()
        blob = hashlib.sha1(b"blob " + str(before.st_size).encode() + b"\0")
        count = 0
        while True:
            check_time(deadline)
            raw = stream.read(1024 * 1024)
            if not raw:
                break
            count += len(raw)
            require(count <= before.st_size, "file grew during read: " + str(path))
            sha256.update(raw)
            blob.update(raw)
            if collect:
                chunks.append(raw)
        after = os.fstat(stream.fileno())
    require(count == before.st_size, "file shortened during read: " + str(path))
    require(stamp(before) == stamp(after) == stamp(path.lstat()),
            "file changed during complete read: " + str(path))
    check_time(deadline)
    record = {"bytes": count, "sha256": sha256.hexdigest(),
              "git_blob": blob.hexdigest(), "physical_mode": stat.S_IMODE(before.st_mode),
              "physical": stamp(before)}
    return record, b"".join(chunks) if collect else None


def read_cargo_output(path, *, target, deadline, collect=False, expected_size=None):
    """Read only the two generated Cargo outputs and close their hard-link group.

    Source files, the packaged archive, staged payloads, configuration and all
    other inputs continue to use the unchanged single-link read_regular.
    """
    check_time(deadline)
    path, target = Path(path), Path(target)
    require(target.is_absolute() and target.resolve(strict=True) == target,
            "Cargo target must be its canonical private directory")
    require(path.name in ("hepta-runtime", "hepta-runtime-jobctl")
            and path == target / "release" / path.name,
            "Cargo output reader is restricted to the two original binary paths")
    directory_flags = os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_DIRECTORY
    file_flags = os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK
    held = []
    try:
        target_fd = os.open(target, directory_flags)
        held.append(target_fd)
        release_fd = os.open("release", directory_flags, dir_fd=target_fd)
        held.append(release_fd)
        deps_fd = os.open("deps", directory_flags, dir_fd=release_fd)
        held.append(deps_fd)
        directories = {"target": (target_fd, stamp(os.fstat(target_fd))),
                       "release": (release_fd, stamp(os.fstat(release_fd))),
                       "release/deps": (deps_fd, stamp(os.fstat(deps_fd)))}
        require(all(stat.S_ISDIR(row[1][2]) for row in directories.values()),
                "Cargo output scope contains a non-directory")
        descriptor = os.open(path.name, file_flags, dir_fd=release_fd)
        held.append(descriptor)
        before = os.fstat(descriptor)
        require(stat.S_ISREG(before.st_mode) and 1 <= before.st_nlink <= 100000,
                "Cargo output is not a bounded regular hard-link group")
        if expected_size is not None:
            require(before.st_size == expected_size, "Cargo output size differs")
        captured = stamp(before)

        def closed_group():
            peers = {}
            for prefix, directory_fd in (("release", release_fd), ("release/deps", deps_fd)):
                check_time(deadline)
                require(stamp(os.fstat(directory_fd)) == directories[prefix][1],
                        "Cargo output directory changed before group scan")
                # A fresh descriptor starts every bounded scan at the beginning;
                # the retained directory descriptor supplies its fixed referent.
                scanning_fd = os.open(".", directory_flags, dir_fd=directory_fd)
                try:
                    with os.scandir(scanning_fd) as entries:
                        count = 0
                        for entry in entries:
                            check_time(deadline)
                            count += 1
                            require(count <= 50000, "Cargo output directory enumeration bound exceeded")
                            info = os.stat(entry.name, dir_fd=directory_fd, follow_symlinks=False)
                            if (info.st_dev, info.st_ino) == (before.st_dev, before.st_ino):
                                require(stat.S_ISREG(info.st_mode) and stamp(info) == captured,
                                        "Cargo hard-link peer identity changed")
                                peers[prefix + "/" + entry.name] = stamp(info)
                finally:
                    os.close(scanning_fd)
                require(stamp(os.fstat(directory_fd)) == directories[prefix][1],
                        "Cargo output directory changed during group scan")
            require("release/" + path.name in peers and len(peers) == before.st_nlink,
                    "Cargo hard-link group is not closed inside the two target directories")
            return dict(sorted(peers.items()))

        group_before = closed_group()
        sha256 = hashlib.sha256()
        blob = hashlib.sha1(b"blob " + str(before.st_size).encode() + b"\0")
        count, chunks = 0, []
        while True:
            check_time(deadline)
            raw = os.read(descriptor, 1024 * 1024)
            if not raw:
                break
            count += len(raw)
            require(count <= before.st_size, "Cargo output grew during read")
            sha256.update(raw)
            blob.update(raw)
            if collect:
                chunks.append(raw)
        require(count == before.st_size and stamp(os.fstat(descriptor)) == captured,
                "Cargo output changed during its complete read")
        group_after = closed_group()
        require(group_after == group_before and stamp(os.fstat(descriptor)) == captured
                and stamp(os.stat(path.name, dir_fd=release_fd, follow_symlinks=False)) == captured,
                "Cargo output or complete hard-link group changed at terminal observation")
        require(target.resolve(strict=True) == target
                and stamp(target.lstat()) == directories["target"][1]
                and stamp(os.stat("release", dir_fd=target_fd, follow_symlinks=False)) == directories["release"][1]
                and stamp(os.stat("deps", dir_fd=release_fd, follow_symlinks=False)) == directories["release/deps"][1]
                and stamp(path.lstat()) == captured,
                "Cargo target paths no longer name the held directories and output")
        require(all(stamp(os.fstat(fd)) == original for fd, original in directories.values()),
                "Cargo target directory identity changed")
        check_time(deadline)
        record = {"bytes": count, "sha256": sha256.hexdigest(), "git_blob": blob.hexdigest(),
                  "physical_mode": stat.S_IMODE(before.st_mode), "physical": captured,
                  "cargo_output_links": {"target": str(target), "link_count": before.st_nlink,
                      "peers": group_before,
                      "allowed_directories": {name: row[1] for name, row in directories.items()},
                      "complete_group_stable_before_and_after_bytes": True}}
        return record, b"".join(chunks) if collect else None
    finally:
        for descriptor in reversed(held):
            os.close(descriptor)


def safe_relative(name):
    require(isinstance(name, str) and name and "\0" not in name and "\\" not in name,
            "invalid relative path")
    path = PurePosixPath(name)
    require(not path.is_absolute() and path.as_posix() == name
            and all(part not in ("", ".", "..") for part in path.parts),
            "unsafe relative path: " + name)
    return name


def parse_test_rows(raw):
    # Preserve the original log bytes; color rendering is not a test identity.
    raw = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", raw)
    rows = {}
    occurrences = 0
    for status, seconds, number, denominator, binary, test in RESULT_RE.findall(raw):
        occurrences += 1
        key = binary + " " + test
        item = {"status": status, "seconds": float(seconds), "position": int(number),
                "denominator": int(denominator), "binary": binary, "test": test}
        require(key not in rows or rows[key] == item, "conflicting repeated test result: " + key)
        rows[key] = item
    if rows:
        require(len({item["denominator"] for item in rows.values()}) == 1,
                "inconsistent nextest result denominators")
    return rows, occurrences


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--baseline-sha256", required=True)
    args = parser.parse_args()
    require(sys.version_info[:3] == (3, 12, 14) and sys.flags.isolated
            and sys.dont_write_bytecode and sys.flags.optimize == 0,
            "requires actual Python 3.12.14 -I -B without optimization")
    started = time.monotonic()
    qualification_deadline = started + QUALIFICATION_SECONDS
    baseline_record, baseline_raw = read_regular(args.baseline, deadline=qualification_deadline,
                                                 collect=True)
    require(baseline_record["sha256"] == args.baseline_sha256, "frozen baseline changed")
    cfg = strict_json(baseline_raw)
    require(cfg["schema"] == "hepta.audit.final-runtime-release-inputs.v1", "baseline schema")
    source_cfg = cfg["source"]
    repo = Path(source_cfg["path"])
    out = Path(cfg["output"])
    short = Path(cfg["short_tmp"])
    require(repo.is_absolute() and repo.resolve(strict=True) == repo and repo.is_dir(),
            "source must be an existing real absolute checkout")
    require(out.is_absolute() and short.is_absolute() and out != repo and short != repo,
            "output and temporary paths must be distinct absolute paths")
    require(len(str(short).encode()) + 40 <= 108,
            "private temporary root exceeds original Linux socket publication bound")
    require(source_cfg["files"] == EXPECTED_FILES and source_cfg["bytes"] == EXPECTED_BYTES,
            "final C complete source denominator changed")
    require(re.fullmatch(r"[0-9a-f]{40}", source_cfg["commit"]) is not None
            and re.fullmatch(r"[0-9a-f]{40}", source_cfg["tree"]) is not None,
            "invalid final source identity")
    require(source_cfg["parents"] and len(set(source_cfg["parents"])) == len(source_cfg["parents"])
            and all(re.fullmatch(r"[0-9a-f]{40}", p) for p in source_cfg["parents"]),
            "invalid expected source parents")
    target = repo / "target"
    require(not target.exists() and not target.is_symlink(),
            "release requires a fresh target directory; prior build products are not reused")
    out.mkdir(mode=0o700)
    (out / "logs").mkdir(mode=0o700)
    (out / "scripts").mkdir(mode=0o700)
    short.mkdir(mode=0o700)
    require(short.resolve(strict=True) == short and stat.S_IMODE(short.stat().st_mode) == 0o700,
            "short TMPDIR must be newly created private ordinary storage")
    os.umask(0o022)
    target.mkdir(mode=0o700)
    report = {
        "schema": "hepta.audit.final-runtime-original-release.v1", "status": "RUNNING",
        "source_commit": source_cfg["commit"], "source_tree": source_cfg["tree"],
        "source_parents": source_cfg["parents"], "commands": [], "product_blocks": [],
        "original_whole_job_seconds": QUALIFICATION_SECONDS,
        "failed_only_evidence_reread_seconds": FAILED_EVIDENCE_SECONDS,
        "failed_evidence_grace_extends_qualification": False,
        "prepared_environment_instead_of_reinstalling_host_tools": True,
        "github_actions_execution": False,
        "git_index_contract": "Complete staged path/mode/blob/stage equality; raw index bytes and physical identity are recorded but may undergo a legal Git stat-cache refresh.",
        "baseline": digest_bytes(baseline_raw), "python": sys.version,
        "environment": {"fresh_target_directory": True, "cargo_incremental": "0",
                        "cargo_build_jobs": 8, "network_offline": True,
                        "tmpdir": str(short), "tmpdir_bytes": len(str(short).encode()),
                        "socket_path_with_publication_reserve_bytes": len(str(short).encode()) + 40,
                        "linux_socket_publication_bound": 108, "umask": "022"},
        "claims": {"all_original_release_blocks_passed": False,
                   "historical_2732_executed_ids_retained_and_passed": False,
                   "release_artifact_fully_verified": False,
                   "full_source_terminal_custody": False,
                   "whole_runtime_qualified": False, "native_campaign_qualified": False,
                   "production_activated": False},
    }
    owner = None
    owner_ns = None
    expected = None
    before = None
    auxiliary = {str(args.baseline): baseline_record}
    product_complete = False
    qualification_exhausted = False
    command_number = 0
    env = dict(os.environ)
    for name in list(env):
        if (name.startswith(("RUSTFLAGS", "CARGO_ENCODED_RUSTFLAGS", "CARGO_PROFILE_",
                             "CARGO_TARGET_", "CARGO_BUILD_", "NEXTEST_", "HEPTA_", "HIA_",
                             "PYTHON", "GITHUB_", "RUNNER_"))
                or name in {"RUSTC_WRAPPER", "RUSTC_WORKSPACE_WRAPPER", "RUSTC", "RUSTDOC",
                            "RUSTC_BOOTSTRAP", "VIRTUAL_ENV", "LD_PRELOAD", "BASH_ENV",
                            "ENV", "CDPATH", "GIT_CONFIG_PARAMETERS", "GIT_CONFIG_COUNT"}):
            env.pop(name, None)
    environment = cfg["environment"]
    private_python = Path(environment["python"])
    cargo = Path(environment["cargo"])
    rustc = Path(environment["rustc"])
    require(private_python.is_absolute() and cargo.is_absolute() and rustc.is_absolute(),
            "tool commands require fixed absolute paths")
    env.update(CARGO_HOME=environment["cargo_home"], CARGO_TARGET_DIR=str(target),
               CARGO_INCREMENTAL="0", CARGO_BUILD_JOBS="8", CARGO_NET_OFFLINE="true",
               RUSTUP_AUTO_INSTALL="0", PYTHONDONTWRITEBYTECODE="1", TMPDIR=str(short),
               GIT_OPTIONAL_LOCKS="0", GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0")
    env["PATH"] = os.pathsep.join([str(private_python.parent),
                                    str(Path(environment["cargo_home"]) / "bin"),
                                    str(cargo.parent), *environment["system_path"]])

    def save():
        path = out / "RESULT.json"
        temporary = out / "RESULT.next.json"
        temporary.write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
        temporary.chmod(0o600)
        os.replace(temporary, path)

    def exception_record(error):
        return {"type": type(error).__name__, "message": str(error),
                "traceback": traceback.format_exc()}

    def run(label, command, *, deadline, cap=None, extra_env=None, product=False):
        nonlocal command_number
        require(owner is not None and owner_ns is not None and not owner.hold,
                "owned process execution unavailable")
        check_time(deadline)
        began = time.monotonic()
        end = deadline if cap is None else min(deadline, began + cap)
        sequence = command_number
        command_number += 1
        stdout = out / "logs" / (f"{sequence:03d}-" + label + ".stdout")
        stderr = out / "logs" / (f"{sequence:03d}-" + label + ".stderr")
        row = {"label": label, "argv": [str(item) for item in command],
               "started_after_seconds": began - started,
               "observation_budget_seconds": end - began, "product_block": product,
               "observation_inside_original_qualification_deadline": end <= qualification_deadline}
        report["active_command"] = row
        save()
        try:
            with stdout.open("xb") as output_stream, stderr.open("xb") as error_stream:
                owner_ns["run_owned_workflow_step"](
                    owner, row["argv"], cwd=repo, env={**env, **(extra_env or {})},
                    stdout=output_stream, stderr=error_stream, deadline=end, row=row)
            row["status"] = "PASSED"
        except BaseException as error:
            row["status"] = "FAILED"
            row["error"] = exception_record(error)
            raise
        finally:
            row["elapsed_seconds"] = time.monotonic() - began
            for name, path in [("stdout", stdout), ("stderr", stderr)]:
                if path.exists():
                    with path.open("rb") as stream:
                        row[name] = {"path": str(path.relative_to(out)),
                                     "bytes": path.stat().st_size,
                                     "sha256": hashlib.file_digest(stream, "sha256").hexdigest()}
            report["commands"].append(row)
            report.pop("active_command", None)
            save()
        check_time(deadline)
        return stdout, stderr, row

    def git(label, *arguments, deadline):
        output, _, _ = run(label, ["/usr/bin/git", "--no-replace-objects", "-C", str(repo),
                                  *arguments], deadline=deadline, cap=180)
        return output.read_bytes()

    def auxiliary_file(path, *, expected_sha=None, expected_size=None, collect=True):
        record, raw = read_regular(path, deadline=qualification_deadline,
                                   collect=collect, expected_size=expected_size)
        if expected_sha is not None:
            require(record["sha256"] == expected_sha, "auxiliary file pin differs: " + str(path))
        auxiliary[str(path)] = record
        return raw

    def capture_source(label, deadline):
        require(expected is not None, "expected complete source map not admitted")
        head = git(label + "-head", "rev-parse", "HEAD", "HEAD^{tree}", deadline=deadline)
        require(head.decode().splitlines() == [source_cfg["commit"], source_cfg["tree"]],
                "source HEAD or tree changed")
        raw_commit = git(label + "-raw-commit", "cat-file", "commit", "HEAD", deadline=deadline)
        require(hashlib.sha1(b"commit " + str(len(raw_commit)).encode() + b"\0" + raw_commit).hexdigest()
                == source_cfg["commit"], "raw commit does not reconstruct the exact expected object")
        header = raw_commit.split(b"\n\n", 1)[0].decode().splitlines()
        require([line[5:] for line in header if line.startswith("tree ")] == [source_cfg["tree"]]
                and [line[7:] for line in header if line.startswith("parent ")] == source_cfg["parents"],
                "raw commit tree or exact parents differ")
        tree_raw = git(label + "-tree", "ls-tree", "-rz", "HEAD", deadline=deadline)
        tree = {}
        for item in tree_raw.split(b"\0"):
            if not item:
                continue
            metadata, name_raw = item.split(b"\t", 1)
            mode, kind, blob = metadata.decode().split()
            name = safe_relative(name_raw.decode())
            require(kind == "blob" and mode in ("100644", "100755") and name not in tree,
                    "unsupported or duplicate tracked source entry")
            tree[name] = {"mode": mode, "git_blob": blob}
        require(set(tree) == set(expected), "complete tracked source domain differs")
        staged_raw = git(label + "-staged", "ls-files", "--stage", "-z", deadline=deadline)
        staged = {}
        for item in staged_raw.split(b"\0"):
            if not item:
                continue
            metadata, name_raw = item.split(b"\t", 1)
            mode, blob, stage = metadata.decode().split()
            name = safe_relative(name_raw.decode())
            require(stage == "0" and name not in staged, "unmerged or duplicate staged source entry")
            staged[name] = {"mode": mode, "git_blob": blob}
        require(staged == tree, "complete staged path/mode/blob domain differs from HEAD")
        records = {}
        checked_directories = set()
        for name in sorted(expected):
            check_time(deadline)
            original = expected[name]
            path = repo / name
            parent = path.parent
            while parent not in checked_directories:
                require(parent == repo or repo in parent.parents, "source escaped checkout")
                require(stat.S_ISDIR(parent.lstat().st_mode), "source parent is not an ordinary directory")
                checked_directories.add(parent)
                if parent == repo:
                    break
                parent = parent.parent
            item, _ = read_regular(path, deadline=deadline, expected_size=original["bytes"])
            require(item["sha256"] == original["sha256"]
                    and item["git_blob"] == original["git_blob"] == tree[name]["git_blob"],
                    "source bytes differ from Git or frozen full map: " + name)
            expected_mode = int(tree[name]["mode"][-3:], 8)
            require(tree[name]["mode"] == original["mode"]
                    and item["physical_mode"] == expected_mode
                    and original.get("physical_mode", expected_mode) == expected_mode,
                    "source mode differs: " + name)
            physical = item["physical"]
            require([physical[0], physical[1], physical[6], physical[2], physical[5],
                     physical[7], physical[8]] == original["physical"],
                    "source physical identity differs from the actual prepared checkout: " + name)
            records[name] = item
        require(len(records) == EXPECTED_FILES
                and sum(item["bytes"] for item in records.values()) == EXPECTED_BYTES,
                "complete source denominator differs")
        require(not git(label + "-status", "status", "--porcelain", "--untracked-files=all",
                        deadline=deadline).strip(), "source checkout or untracked inputs are dirty")
        index_path = Path(git(label + "-index-path", "rev-parse", "--path-format=absolute",
                              "--git-path", "index", deadline=deadline).decode().strip())
        require(index_path.is_absolute(), "Git index path is not absolute")
        index_record, _ = read_regular(index_path, deadline=deadline)
        payload = {"commit": digest_bytes(raw_commit), "index": index_record,
                   "tree_listing": digest_bytes(tree_raw),
                   "staged_listing": digest_bytes(staged_raw), "files": records}
        raw = (json.dumps(payload, sort_keys=True, indent=2) + "\n").encode()
        (out / (label + ".json")).write_bytes(raw)
        check_time(deadline)
        summary = {"files": len(records), "bytes": EXPECTED_BYTES,
                   "manifest": digest_bytes(raw), "raw_commit": digest_bytes(raw_commit),
                   "index": index_record, "tree_listing": digest_bytes(tree_raw),
                   "staged_listing": digest_bytes(staged_raw)}
        return payload, summary

    def verify_archive(deadline):
        release = out / "release"
        manifest_record, manifest_raw = read_regular(release / "manifest.json", deadline=deadline,
                                                      collect=True)
        bundle_record, bundle_raw = read_regular(release / "bundle/manifest.json", deadline=deadline,
                                                  collect=True)
        require(manifest_raw == bundle_raw, "two complete release manifests differ")
        manifest = strict_json(manifest_raw)
        require(manifest["schema"] == "hepta-runtime-release-manifest-v1"
                and manifest["source_commit"] == source_cfg["commit"]
                and manifest["source_tree"] == source_cfg["tree"]
                and manifest["cargo_lock_sha256"] == expected["Cargo.lock"]["sha256"]
                and manifest["build_command"] == "cargo +1.95.0 build --locked --release",
                "release manifest does not bind the frozen source and original command")
        require(manifest["rustc_version"] == report["toolchain"]["rustc"]
                and manifest["cargo_version"] == report["toolchain"]["cargo"],
                "packaging and observed toolchain versions differ")
        deploy = {name for name in expected if name.startswith("deploy/")}
        files = manifest["files"]
        require(set(files) == deploy | {"bin/hepta-runtime", "bin/hepta-runtime-jobctl"},
                "release file domain is incomplete or extended")
        actual_files = {}
        cargo_output_link_groups = {}
        for name, entry in files.items():
            safe_relative(name)
            path = release / "bundle" / name
            record, _ = read_regular(path, deadline=deadline, expected_size=entry["bytes"])
            require(record["sha256"] == entry["sha256"]
                    and format(record["physical_mode"], "04o") == entry["mode"],
                    "packaged member differs: " + name)
            original_path = repo / name if name in deploy else target / "release" / name.split("/")[1]
            if name in deploy:
                original, _ = read_regular(original_path, deadline=deadline)
            else:
                original, _ = read_cargo_output(original_path, target=target,
                    deadline=deadline, expected_size=record["bytes"])
                cargo_output_link_groups[name] = original
            require(all(original[key] == record[key] for key in ("bytes", "sha256", "physical_mode")),
                    "packaged member differs from original source or output: " + name)
            if name in deploy:
                require(record["sha256"] == expected[name]["sha256"], "deploy source mismatch")
            actual_files[name] = {key: record[key] for key in ("bytes", "sha256", "physical_mode")}
        archive_path = release / "hepta-runtime-release.tar.gz"
        archive_record, _ = read_regular(archive_path, deadline=deadline)
        names = set()
        expected_regular = {"hepta-runtime/manifest.json"} | {"hepta-runtime/" + n for n in files}
        expected_directories = {"hepta-runtime"}
        for name in expected_regular:
            parent = PurePosixPath(name).parent
            while parent.as_posix() != ".":
                expected_directories.add(parent.as_posix())
                parent = parent.parent
        regular = set()
        with tarfile.open(archive_path, "r:gz") as archive:
            for member in archive:
                check_time(deadline)
                name = safe_relative(member.name.rstrip("/") if member.isdir() else member.name)
                require(name not in names, "duplicate archive member")
                names.add(name)
                if member.isdir():
                    require(name in expected_directories, "unexpected archive directory")
                    relative = name[len("hepta-runtime"):].lstrip("/")
                    directory = release / "bundle" / relative
                    directory_stat = directory.lstat()
                    require(stat.S_ISDIR(directory_stat.st_mode)
                            and member.mode == stat.S_IMODE(directory_stat.st_mode),
                            "archived directory mode differs from the original bundle")
                    continue
                require(member.isfile() and not member.issparse() and name in expected_regular
                        and member.mode & ~0o777 == 0, "unexpected archive type, mode or file")
                regular.add(name)
                stream = archive.extractfile(member)
                require(stream is not None, "archive member has no bytes")
                digest = hashlib.sha256()
                count = 0
                with stream:
                    while True:
                        check_time(deadline)
                        chunk = stream.read(1024 * 1024)
                        if not chunk:
                            break
                        count += len(chunk)
                        require(count <= member.size, "archive member exceeds declared size")
                        digest.update(chunk)
                if name == "hepta-runtime/manifest.json":
                    require(count == member.size == len(manifest_raw)
                            and digest.hexdigest() == manifest_record["sha256"]
                            and member.mode == manifest_record["physical_mode"],
                            "archived complete manifest bytes or mode differ")
                else:
                    entry = files[name[len("hepta-runtime/"):]]
                    require(count == member.size == entry["bytes"]
                            and digest.hexdigest() == entry["sha256"]
                            and format(member.mode & 0o777, "04o") == entry["mode"],
                            "archived member bytes or mode differ")
        require(regular == expected_regular, "archive omitted required release members")
        require(names == expected_regular | expected_directories,
                "archive omitted a required bundle directory")
        after, _ = read_regular(archive_path, deadline=deadline)
        require(after == archive_record, "archive changed while independently verifying members")
        return {"archive": archive_record, "manifest": manifest_record,
                "bundle_manifest": bundle_record, "regular_members": len(regular),
                "all_archive_entries": len(names), "files": actual_files,
                "cargo_output_link_groups": cargo_output_link_groups,
                "entire_archive_reread_and_member_hashes_checked": True,
                "archive_extracted_to_filesystem": False}

    save()
    try:
        runner_path = Path(__file__).resolve(strict=True)
        auxiliary_file(runner_path, expected_sha=cfg["runner"]["sha256"],
                       expected_size=cfg["runner"]["bytes"], collect=False)
        owner_path = Path(cfg["owner"])
        owner_raw = auxiliary_file(owner_path, expected_sha=OWNER_SHA256, expected_size=7896)
        owner_ns = {"__name__": "retained_release_workflow_owner", "__file__": str(owner_path)}
        exec(compile(owner_raw, str(owner_path), "exec", dont_inherit=True), owner_ns)
        owner = owner_ns["WorkflowProcessOwner"]()
        plan_raw = auxiliary_file(Path(cfg["protocol_plan"]), expected_sha=PLAN_SHA256, expected_size=5271)
        plan = strict_json(plan_raw)
        require(plan["original_whole_job_seconds"] == QUALIFICATION_SECONDS, "original release budget differs")
        manifest_cfg = source_cfg["input_manifest"]
        manifest_raw = auxiliary_file(Path(manifest_cfg["path"]), expected_sha=manifest_cfg["sha256"],
                                      expected_size=manifest_cfg["bytes"])
        expected = strict_json(manifest_raw)
        require(isinstance(expected, dict) and len(expected) == EXPECTED_FILES,
                "frozen complete source map has wrong shape or count")
        for name in expected:
            safe_relative(name)
        for name, (size, sha256) in FINAL_TUPLES.items():
            require(expected[name]["bytes"] == size and expected[name]["sha256"] == sha256,
                    "final source does not contain the exact S3/F2 tuple patch")
        require(expected[".github/workflows/release.yml"]["bytes"] == 4872
                and expected[".github/workflows/release.yml"]["sha256"] == WORKFLOW_SHA256,
                "original release workflow bytes changed")
        old_raw = auxiliary_file(Path(cfg["historical_full_log"]), expected_sha=OLD_LOG_SHA256,
                                 expected_size=428475)
        historical_rows, historical_occurrences = parse_test_rows(old_raw.decode())
        require(len(historical_rows) == 2732
                and {x["position"] for x in historical_rows.values()} == set(range(1, 2733))
                and sum(x["status"] == "PASS" for x in historical_rows.values()) == 2728
                and sum(x["status"] == "FAIL" for x in historical_rows.values()) == 4,
                "original failed nextest domain is not the complete historical 2732")
        report["historical_domain"] = {"executed": 2732, "passed": 2728, "failed": 4,
                                       "original_skipped_not_qualified": 48,
                                       "row_occurrences": historical_occurrences,
                                       "original_failure_unchanged": True, "log": digest_bytes(old_raw)}
        before, report["source_before"] = capture_source("SOURCE_BEFORE", qualification_deadline)
        scripts = []
        for item in plan["original_product_run_blocks"]:
            raw = item["script"].encode()
            require(digest_bytes(raw) == {"bytes": item["bytes"], "sha256": item["sha256"]},
                    "frozen original run block changed")
            path = out / "scripts" / item["file"]
            path.write_bytes(raw)
            path.chmod(0o400)
            scripts.append((item, path))
            auxiliary[str(path)] = read_regular(path, deadline=qualification_deadline)[0]
        toolchain = {}
        for label, command in [
            ("cargo", [str(cargo), "+1.95.0", "--version"]),
            ("rustc", [str(rustc), "+1.95.0", "-vV"]),
            ("nextest", [str(cargo), "+1.95.0", "nextest", "--version"]),
        ]:
            output, _, _ = run("version-" + label, command, deadline=qualification_deadline, cap=30)
            toolchain[label] = output.read_text().strip()
        require(toolchain["cargo"].startswith("cargo 1.95.0 ")
                and toolchain["rustc"].startswith("rustc 1.95.0 ")
                and toolchain["nextest"].startswith("cargo-nextest 0.9.137 "),
                "original release toolchain or isolated test runner version differs")
        report["toolchain"] = toolchain
        path_resolution = {}
        for name, declared in [("cargo", cargo), ("rustc", rustc), ("python3", private_python)]:
            found = shutil.which(name, path=env["PATH"])
            require(found is not None and Path(found).samefile(declared),
                    "original PATH command does not name the version-checked executable: " + name)
            if name == "python3":
                require(Path(found).parent == private_python.parent,
                        "original python3 command does not use the declared private environment")
            path_resolution[name] = {"resolved_command": found, "declared_command": str(declared),
                                     "same_file": True, "resolved_binary": str(Path(found).resolve(strict=True))}
        report["original_script_PATH_resolution"] = path_resolution
        run("integration-tool-import", [str(private_python), "-I", "-B", "-c",
              "import sys,jsonschema; assert sys.version_info[:3] == (3,12,14); print(sys.version)"],
            deadline=qualification_deadline, cap=30)
        run("original-PATH-python3-import", ["python3", "-I", "-B", "-c",
              "import sys,jsonschema; assert sys.version_info[:3] == (3,12,14); print(sys.version); print(sys.prefix)"],
            deadline=qualification_deadline, cap=30)
        run("integration-rg-version", ["rg", "--version"], deadline=qualification_deadline, cap=30)
        run("original-offline-locked-fetch", [str(cargo), "+1.95.0", "fetch", "--locked", "--offline"],
            deadline=qualification_deadline, cap=240)
        for item, path in scripts:
            row = {"name": item["name"], "index": item["index"],
                   "script": {"bytes": item["bytes"], "sha256": item["sha256"]},
                   "status": "RUNNING"}
            report["product_blocks"].append(row)
            save()
            try:
                output, error, command = run(
                    "original-release-step-" + str(item["index"]),
                    ["/bin/bash", "--noprofile", "--norc", "-e", "-o", "pipefail", str(path)],
                    deadline=qualification_deadline,
                    extra_env={"HEPTA_RELEASE_OUTPUT": str(out / "release")}, product=True)
                row["status"] = "PASSED"
                row["command_label"] = command["label"]
            except BaseException:
                row["status"] = "FAILED"
                raise
            if item["index"] == 3:
                combined = output.read_text() + "\n" + error.read_text()
                current_rows, occurrences = parse_test_rows(combined)
                require(current_rows, "original nextest produced no complete test result domain")
                denominator = next(iter(current_rows.values()))["denominator"]
                require(len(current_rows) == denominator
                        and {v["position"] for v in current_rows.values()} == set(range(1, denominator + 1))
                        and all(v["status"] == "PASS" for v in current_rows.values()),
                        "original nextest full current result domain did not pass")
                missing = sorted(set(historical_rows) - set(current_rows))
                report["current_nextest"] = {"executed": len(current_rows), "row_occurrences": occurrences,
                                             "missing_original_executed_ids": missing,
                                             "new_executed_ids": sorted(set(current_rows) - set(historical_rows)),
                                             "summary_lines": [line for line in combined.splitlines()
                                                               if re.search(r"\bSummary\s+\[", line)]}
                raw = (json.dumps(current_rows, sort_keys=True, indent=2) + "\n").encode()
                (out / "CURRENT-NEXTEST-EXECUTED-DOMAIN.json").write_bytes(raw)
                report["current_nextest"]["complete_domain"] = digest_bytes(raw)
                require(not missing, "final candidate omitted historically executed original test IDs")
                report["claims"]["historical_2732_executed_ids_retained_and_passed"] = True
            save()
        report["release"] = verify_archive(qualification_deadline)
        report["claims"]["release_artifact_fully_verified"] = True
        product_complete = True
    except BaseException as error:
        report["error"] = exception_record(error)
    finally:
        if owner is not None:
            report["pre_source_terminal_ownership"] = owner.finish()
        else:
            report["pre_source_terminal_ownership"] = {"complete": False, "observed_echild": False,
                                                        "reason": "owner not established"}
        qualification_exhausted = time.monotonic() >= qualification_deadline
        evidence_deadline = (time.monotonic() + FAILED_EVIDENCE_SECONDS
                             if report.get("error") or qualification_exhausted else qualification_deadline)
        report["terminal_evidence_outside_qualification_allowed_only_for_failure"] = bool(
            report.get("error") or qualification_exhausted)
        try:
            require(owner is not None and not owner.hold
                    and report["pre_source_terminal_ownership"]["complete"],
                    "cannot assert source custody while process cleanup is unconfirmed")
            if before is not None:
                after, report["source_after"] = capture_source("SOURCE_AFTER", evidence_deadline)
                require({key: value for key, value in after.items() if key != "index"}
                        == {key: value for key, value in before.items() if key != "index"},
                        "whole source bytes, modes, physical identities, commit, tree or staged domain changed")
                report["raw_index_observation_unchanged"] = after["index"] == before["index"]
                report["raw_index_observation_difference_alone_is_not_source_mutation"] = True
                report["claims"]["full_source_terminal_custody"] = True
            else:
                report["source_after_not_attempted"] = "initial full capture did not complete"
            auxiliary_after = {}
            for name, prior in auxiliary.items():
                actual, _ = read_regular(Path(name), deadline=evidence_deadline)
                require(actual == prior, "frozen observer, protocol or external source input changed: " + name)
                auxiliary_after[name] = actual
            report["auxiliary_inputs_before"] = auxiliary
            report["auxiliary_inputs_after"] = auxiliary_after
            report["auxiliary_inputs_unchanged"] = True
        except BaseException as error:
            report["terminal_evidence_error"] = exception_record(error)
        report["terminal_process_ownership"] = (owner.finish() if owner is not None
                                                   else {"complete": False, "observed_echild": False})
        elapsed = time.monotonic() - started
        report["elapsed_seconds"] = elapsed
        report["qualification_deadline_met"] = elapsed <= QUALIFICATION_SECONDS
        owners = [report["pre_source_terminal_ownership"], report["terminal_process_ownership"]]
        owner_ok = all(o.get("complete") and o.get("observed_echild")
                       and not o.get("live_children_killed") and not o.get("errors")
                       and not o.get("remaining_direct_children") for o in owners)
        passed = bool(product_complete and not report.get("error")
                      and not report.get("terminal_evidence_error")
                      and report["qualification_deadline_met"] and owner_ok
                      and report["claims"]["full_source_terminal_custody"]
                      and report.get("auxiliary_inputs_unchanged")
                      and owner is not None and not owner.signals)
        report["claims"]["all_original_release_blocks_passed"] = bool(
            len(report["product_blocks"]) == 3 and all(x["status"] == "PASSED" for x in report["product_blocks"]))
        report["status"] = "FINAL_RUNTIME_ORIGINAL_PRIVATE_RELEASE_PASS" if passed else "FAILED"
        report["passed"] = passed
        save()
        result_raw = (out / "RESULT.json").read_bytes()
        print(json.dumps({"status": report["status"], "passed": passed,
                          "source_commit": source_cfg["commit"],
                          "result": digest_bytes(result_raw), "error": report.get("error"),
                          "terminal_evidence_error": report.get("terminal_evidence_error")},
                         sort_keys=True), flush=True)
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

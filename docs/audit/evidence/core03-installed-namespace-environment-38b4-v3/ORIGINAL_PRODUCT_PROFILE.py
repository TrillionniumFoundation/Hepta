"""Explicit installed-native-inputs-v1 profile for native source rebuilding.

This development transport installs complete native inputs. HIA source export
owns source copying and full-manifest verification; HIA release-set owns the
unchanged package installation; HIA release-build owns reconstruction. Rebuild
runs in a fresh mount/PID/network namespace with only the owned installation
and a new output directory. No host compiler or Python executes inside it.

This is an opt-in profile. It changes neither the ordinary release collection
nor the existing default/Worker entry. A caller must retain the published
installation manifest's SHA-256 independently.
"""
from __future__ import annotations

import argparse
from contextlib import ExitStack
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import selectors
import signal
import stat
import struct
import subprocess
import sys
import time
import traceback

ROOT = Path(__file__).absolute().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

PROFILE = "installed-native-inputs-v1"
SCHEMA = "hepta.hia.installed-native-inputs.v1"
MAX_FILE = 67108864
MAX_PACKAGE = 536870912
COLLECTION_LIMIT = 1073872896
COLLECTION_MANIFEST_LIMIT = 131072
COLLECTION_VOLUME_LIMIT = 268435456
MANIFEST_NAME = "installation.json"
CONTROL_PATHS = {
    "compiler": "inputs/B3.flat",
    "cold": "inputs/final-cold.json",
    "source_manifest": "inputs/source.manifest.hiasxm",
    "post_receipt": "inputs/post-receipt.json",
    "construction_receipt": "inputs/construction-receipt.json",
    "exporter": "bin/hia-cold-source-export",
}
AUTHORITY = "docs/HIA_NATIVE_SOURCE_AUTHORITY.json"
CONTRACT = "docs/HIA_SELFHOST_CORE_SUPPORT.json"
COLD_CHECKS = {
    "export_manifest_matches_qualification", "native_hia_toolchain_only",
    "nested_full_qualification_pass", "nested_process_exit_zero",
    "no_ancestor_git_identity", "no_bytecode_cache_created", "fresh_home_and_tmp",
    "no_inherited_target_or_successor_images", "origin_hashes_preserved",
    "owned_process_tree_cleanup_confirmed", "source_export_hashes_preserved",
    "all_independent_references_before_B0", "lossless_phase_archives_verified",
    "all_19_families_both_compilers",
}
FILE_FIELDS = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink",
               "st_size", "st_mtime_ns", "st_ctime_ns")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def json_bytes(value):
    return (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()


def read_json(raw):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, "duplicate JSON key: " + key)
            result[key] = value
        return result
    def invalid(value):
        raise ValueError("non-JSON numeric token: " + value)
    return json.loads(raw, object_pairs_hook=unique, parse_constant=invalid)


def digest(value):
    return (type(value) is str and re.fullmatch(r"[0-9a-f]{64}", value) is not None
            and value != "0" * 64)


def relative(name):
    require(type(name) is str and 1 <= len(name.encode("ascii")) <= 4095
            and re.fullmatch(r"[A-Za-z0-9_./-]+", name) is not None,
            "invalid installed relative path")
    require(all(0 < len(part) <= 255 and part not in (".", "..", ".git", "__pycache__")
                for part in name.split("/")), "invalid installed path component")
    return name


def identity(value):
    return tuple(getattr(value, field) for field in FILE_FIELDS)


def open_directory(path):
    path = Path(path).absolute()
    require(".." not in path.parts, "noncanonical input path")
    descriptor = os.open("/", os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        for part in path.parts[1:]:
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                            dir_fd=descriptor)
            os.close(descriptor)
            descriptor = child
        return descriptor
    except BaseException:
        os.close(descriptor)
        raise


def capture(path, maximum=MAX_FILE, *, mode=None, single_link=True):
    path = Path(path).absolute()
    parent = open_directory(path.parent)
    descriptor = None
    try:
        descriptor = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK,
                             dir_fd=parent)
        before = os.fstat(descriptor)
        require(stat.S_ISREG(before.st_mode) and before.st_uid == os.geteuid()
                and 0 <= before.st_size <= maximum, "invalid regular input: " + str(path))
        require(not single_link or before.st_nlink == 1, "shared input inode: " + str(path))
        require(mode is None or stat.S_IMODE(before.st_mode) == mode,
                "input mode differs: " + str(path))
        blocks, count = [], 0
        while True:
            block = os.read(descriptor, min(1048576, before.st_size - count + 1))
            if not block:
                break
            blocks.append(block)
            count += len(block)
            require(count <= before.st_size, "input grew while captured: " + str(path))
        after = os.fstat(descriptor)
        final = os.stat(path.name, dir_fd=parent, follow_symlinks=False)
        require(identity(before) == identity(after) == identity(final)
                and count == before.st_size, "input changed while captured: " + str(path))
        return b"".join(blocks), identity(before)
    finally:
        if descriptor is not None:
            os.close(descriptor)
        os.close(parent)


def create(path, raw, mode=0o400):
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(descriptor, "wb", buffering=0) as stream:
        view = memoryview(raw)
        while view:
            count = stream.write(view)
            require(count is not None and count > 0, "short installed write")
            view = view[count:]
        os.fchmod(stream.fileno(), mode)
        os.fsync(stream.fileno())
    require(capture(path, max(MAX_FILE, len(raw)), mode=mode)[0] == raw,
            "installed transport readback differs")


def sealed(raw):
    descriptor = os.memfd_create("hia-installed-inputs", os.MFD_ALLOW_SEALING)
    try:
        view = memoryview(raw)
        while view:
            count = os.write(descriptor, view)
            require(count > 0, "short sealed input write")
            view = view[count:]
        os.lseek(descriptor, 0, 0)
        os.fchmod(descriptor, 0o400)
        fcntl.fcntl(descriptor, 1033, 15)
        require(fcntl.fcntl(descriptor, 1034) == 15, "input sealing failed")
        return descriptor
    except BaseException:
        os.close(descriptor)
        raise


def source_manifest(raw):
    require(type(raw) is bytes and len(raw) >= 32 and raw[:8] == b"HIASXM01",
            "source manifest magic differs")
    count, version, reserved = struct.unpack_from("<3Q", raw, 8)
    require(1 <= count <= 4096 and version == 1 and reserved == 0,
            "source manifest domain differs")
    rows, cursor, previous = {}, 32, b""
    for unused in range(count):
        require(cursor + 48 <= len(raw), "source row is truncated")
        length, size = struct.unpack_from("<2Q", raw, cursor)
        expected = raw[cursor + 16:cursor + 48]
        cursor += 48
        require(1 <= length <= 4095 and cursor + length <= len(raw) and size <= MAX_FILE,
                "source extent differs")
        name = raw[cursor:cursor + length]
        require(name > previous and expected != bytes(32), "source order or digest differs")
        decoded = relative(name.decode("ascii"))
        rows[decoded] = {"bytes": size, "sha256": expected.hex()}
        previous, cursor = name, cursor + length
    require(cursor == len(raw), "source manifest has trailing bytes")
    return rows


def make_source_manifest(rows):
    require(type(rows) is dict and 1 <= len(rows) <= 4096, "source rows required")
    raw = bytearray(b"HIASXM01" + struct.pack("<3Q", len(rows), 1, 0))
    for name in sorted(rows):
        encoded = relative(name).encode("ascii")
        value = rows[name]
        require(type(value) is dict and type(value.get("bytes")) is int
                and 0 <= value["bytes"] <= MAX_FILE and digest(value.get("sha256")),
                "invalid source pin")
        raw += struct.pack("<2Q", len(encoded), value["bytes"])
        raw += bytes.fromhex(value["sha256"]) + encoded
    require(source_manifest(bytes(raw)) == rows, "source manifest roundtrip differs")
    return bytes(raw)


def source_directories(rows):
    result = {""}
    for name in rows:
        parts = name.split("/")
        result.update("/".join(parts[:index]) for index in range(1, len(parts)))
    return result


def export_request(mode, source_fd, output_fd, manifest_fd, packet):
    rows = source_manifest(packet)
    require(mode in (0, 1), "invalid native export mode")
    wire = (b"HIASXQ01" + struct.pack("<7Q", mode, source_fd, output_fd, manifest_fd,
                                    len(packet), len(rows), 0)
            + sha256(packet).digest() + bytes(32))
    receipt = (b"HIASXR01" + struct.pack("<3Q", mode, len(rows), len(source_directories(rows)))
               + sha256(packet).digest() + struct.pack("<8Q", 1, 1, 1, 1,
                                                       16384, 4095, 256, 67108864))
    return wire, receipt


def run_small(command, *, stdin=None, pass_fds=(), timeout=60):
    started = time.monotonic_ns()
    child = subprocess.run([str(value) for value in command], stdin=stdin,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           pass_fds=tuple(pass_fds), env={"PATH": ""}, timeout=timeout)
    row = {"argv": [str(value) for value in command], "returncode": child.returncode,
           "elapsed_ns": time.monotonic_ns() - started, "stdout": pin(child.stdout),
           "stderr": pin(child.stderr)}
    require(child.returncode == 0 and not child.stderr,
            "native command refused installed inputs: " + json.dumps(row, sort_keys=True))
    return child.stdout, row


def native_export(exporter, source, output, packet, mode, evidence):
    with ExitStack() as stack:
        descriptors = []
        for descriptor in (open_directory(source), open_directory(output), sealed(packet)):
            descriptors.append(descriptor)
            stack.callback(os.close, descriptor)
        wire, expected = export_request(mode, *descriptors, packet)
        request = sealed(wire)
        stack.callback(os.close, request)
        result, row = run_small([exporter], stdin=request,
                                pass_fds=(*descriptors, request), timeout=60)
        create(evidence / ("export-" + str(mode) + ".receipt"), result)
        require(result == expected, "complete native source export receipt differs")
        row["receipt_matches"] = True
        return row


def _admit_links(post, construction, packet, cold_raw, compiler_raw, authority_raw, contract_raw):
    require(post.get("schema") == "hepta.hia.current-native-production-chain.v1"
            and post.get("passed") is True and post.get("whole_cold_qualified") is True
            and post.get("native_product_construction_installation_and_rebuild") is True
            and post.get("installed_whole_source_rebuild_passed") is True
            and post.get("source_pins_preserved") is True, "complete native chain receipt required")
    require(construction.get("schema") == "hepta.hia.public-native-production-construction.v1"
            and construction.get("passed") is True
            and construction.get("current_source_hashes_preserved") is True
            and construction.get("source_head") == post.get("source_head"),
            "construction and chain source identities differ")
    rows = source_manifest(packet)
    require(post["post_bootstrap"]["source_manifest"] == pin(packet)
            and construction["source_manifest"] == pin(packet)
            and post["source_count"] == construction["source_count"] == len(rows),
            "complete source-map receipt binding differs")
    require(AUTHORITY in rows and CONTRACT in rows
            and pin(authority_raw) == rows[AUTHORITY] and pin(contract_raw) == rows[CONTRACT],
            "full authority/contract are absent from source map")
    authority, contract, cold = map(read_json, (authority_raw, contract_raw, cold_raw))
    require(type(authority) is dict and set(authority) == {"schema", "paths"}
            and authority["schema"] == "hepta.hia.native-source-authority.v1"
            and authority["paths"] == sorted(rows), "complete authority differs from source map")
    require(cold.get("schema") == "hepta.hia.selfhost-cold-replay.v2"
            and cold.get("status") == "NATIVE_COLD_SELFHOST_REPLAY_PASS"
            and type(cold.get("returncode")) is int and cold["returncode"] == 0
            and cold.get("profile") == contract.get("profile")
            and cold.get("source_manifest") == {name: row["sha256"] for name, row in rows.items()},
            "cold report does not bind the complete owned source map")
    require(type(cold.get("checks")) is dict and set(cold["checks"]) == COLD_CHECKS
            and all(value is True for value in cold["checks"].values()),
            "all original cold checks are required")
    require(cold.get("qualification_wall_limit_seconds") == 180
            and cold.get("cleanup_wall_limit_seconds") == 3
            and type(cold.get("nested_wall_elapsed_ns")) is int
            and 0 < cold["nested_wall_elapsed_ns"] <= 180000000000
            and type(cold.get("cleanup_wall_elapsed_ns")) is int
            and 0 <= cold["cleanup_wall_elapsed_ns"] <= 3000000000,
            "original cold budget differs")
    compiler_pin = pin(compiler_raw)
    require(post["generations"]["B3"] == compiler_pin
            and cold.get("generation_sha256") == [compiler_pin["sha256"]] * 3
            and {key: post["cold"][key] for key in ("bytes", "sha256")} == pin(cold_raw),
            "owned compiler/cold identity differs from original completed chain")
    return rows


def _check_files(root, rows, *, prefix="", mode=0o400):
    captured = {}
    for name, expected in rows.items():
        path = root / prefix / name
        raw, stamp = capture(path, MAX_FILE, mode=expected.get("mode", mode))
        require(pin(raw) == {key: expected[key] for key in ("bytes", "sha256")},
                "installed file differs: " + name)
        captured[str(Path(prefix) / name)] = stamp
    return captured


def _inventory(root):
    files, directories = {}, {}
    for folder, names, leaves in os.walk(root, followlinks=False):
        path = Path(folder)
        info = path.stat(follow_symlinks=False)
        require(stat.S_ISDIR(info.st_mode) and info.st_uid == os.geteuid(),
                "invalid installed directory")
        relative_folder = str(path.relative_to(root))
        directories[relative_folder] = stat.S_IMODE(info.st_mode)
        for name in names:
            require(not (path / name).is_symlink(), "installed symlink directory")
        for name in leaves:
            leaf = path / name
            info = leaf.stat(follow_symlinks=False)
            require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1
                    and info.st_uid == os.geteuid(), "invalid installed leaf")
            files[str(leaf.relative_to(root))] = stat.S_IMODE(info.st_mode)
    return files, directories


def install(post_path, post_sha, construction_path, construction_sha, output, evidence):
    require(digest(post_sha) and digest(construction_sha), "external receipt pins required")
    post_raw, post_stamp = capture(post_path, 1048576)
    construction_raw, construction_stamp = capture(construction_path, 1048576)
    require(pin(post_raw)["sha256"] == post_sha
            and pin(construction_raw)["sha256"] == construction_sha,
            "pinned receipt bytes differ")
    post, construction = read_json(post_raw), read_json(construction_raw)
    paths = {
        "compiler": Path(post["cold_storage"]) / "cold/qualification/base/B3.flat",
        "cold": Path(post["cold"]["path"]),
        "source_manifest": Path(post["post_bootstrap"]["path"]) / "source.manifest.hiasxm",
        "exporter": Path(construction_path).parent / "toolchain/hia-cold-source-export",
    }
    source = Path(post["native_source"])
    package_path = Path(post["ordinary_release"]["path"])
    package_raw, package_stamp = capture(package_path, MAX_PACKAGE, mode=0o400, single_link=False)
    require(pin(package_raw) == {key: post["ordinary_release"][key]
                                for key in ("bytes", "sha256")}, "package receipt differs")
    members, collection = collection_members(package_raw, pin(package_raw)["sha256"])
    require(len(members) == post["ordinary_release"]["files"]
            and len(members) == post["installation"]["member_count"],
            "package/installed count differs")
    captured, original = {}, {}
    for role, path in paths.items():
        raw, stamp = capture(path, MAX_FILE, mode=0o500 if role == "exporter" else 0o400)
        captured[role], original[role] = raw, stamp
    require(pin(captured["exporter"]) == construction["installed"]["hia-cold-source-export"],
            "native exporter differs from completed construction")
    authority_raw, unused = capture(source / AUTHORITY, MAX_FILE, mode=0o400)
    contract_raw, unused = capture(source / CONTRACT, MAX_FILE, mode=0o400)
    rows = _admit_links(post, construction, captured["source_manifest"], captured["cold"],
                       captured["compiler"], authority_raw, contract_raw)
    source_stamps = _check_files(source, rows)
    installer = Path(post["post_bootstrap"]["path"]) / "hia-release-set"
    installer_raw, installer_stamp = capture(installer, MAX_FILE, mode=0o500)
    require(pin(installer_raw) == {key: post["post_bootstrap"]["installed"]["hia-release-set"][key]
                                  for key in ("bytes", "sha256")},
            "native installer differs from completed post bootstrap")
    output, evidence = Path(output).absolute(), Path(evidence).absolute()
    require(not output.exists() and not evidence.exists(), "new installation/evidence paths required")
    require(output != evidence and output not in evidence.parents and evidence not in output.parents,
            "installation and evidence must be independent")
    needed = sum(row["bytes"] for row in rows.values()) + sum(row["bytes"] for row in members.values())
    needed += sum(len(raw) for raw in captured.values()) + 67108864
    fs = os.statvfs(output.parent)
    require(fs.f_bavail * fs.f_frsize >= needed, "insufficient real installation capacity")
    output.mkdir(mode=0o700)
    evidence.mkdir(mode=0o700)
    report = {"schema": SCHEMA + ".install", "profile": PROFILE, "passed": False,
              "installation": str(output), "required_available_bytes": needed}
    try:
        for directory in ("bin", "inputs", "project", "depot"):
            (output / directory).mkdir(mode=0o700)
        source_receipts = [native_export(paths["exporter"], source, output / "project",
                                        captured["source_manifest"], mode, evidence)
                           for mode in (0, 1)]
        package_pin = pin(package_raw)
        depot = output / "depot"
        package_fd = sealed(package_raw)
        try:
            installed_raw, install_row = run_small(
                [installer, "install", depot, package_pin["sha256"]],
                stdin=package_fd, pass_fds=(package_fd,), timeout=360)
        finally:
            os.close(package_fd)
        expected_receipt = dict(schema="hepta.hia.release-set-install.v1", **package_pin,
                                files=len(members), volumes=collection["volumes"], published=True)
        require(read_json(installed_raw) == expected_receipt, "native install receipt differs")
        create(evidence / "native-install.stdout", installed_raw)
        native_root = "depot/" + package_pin["sha256"]
        _check_files(output, members, prefix=native_root)
        captured["post_receipt"], captured["construction_receipt"] = post_raw, construction_raw
        controls = {}
        for role, raw in captured.items():
            mode = 0o500 if role == "exporter" else 0o400
            create(output / CONTROL_PATHS[role], raw, mode)
            controls[role] = dict(path=CONTROL_PATHS[role], mode=mode, **pin(raw))
        for role, path in paths.items():
            require(capture(path, MAX_FILE, mode=0o500 if role == "exporter" else 0o400)
                    == (captured[role], original[role]), "original control changed")
        require(capture(post_path, 1048576) == (post_raw, post_stamp)
                and capture(construction_path, 1048576) == (construction_raw, construction_stamp)
                and capture(installer, MAX_FILE, mode=0o500) == (installer_raw, installer_stamp),
                "original producer/tool identity changed")
        require(capture(package_path, MAX_PACKAGE, mode=0o400, single_link=False)
                == (package_raw, package_stamp), "original package changed")
        require(_check_files(source, rows) == source_stamps, "original source identity changed")
        files, directories = _inventory(output)
        manifest = {
            "schema": SCHEMA, "profile": PROFILE,
            "basis": {"source_head": post["source_head"], "post_receipt": pin(post_raw),
                      "construction_receipt": pin(construction_raw)},
            "native_root": native_root, "source_root": "project/source",
            "controls": controls, "source_count": len(rows),
            "package": dict(**package_pin, members=len(members), volumes=collection["volumes"]),
            "members": {name: {key: value[key] for key in ("bytes", "sha256", "mode")}
                        for name, value in members.items()},
            "directories": directories,
            "origin_paths": sorted({str(source.absolute()), str(package_path.absolute()),
                                   str(Path(post_path).absolute()), str(Path(construction_path).absolute()),
                                   *(str(path.absolute()) for path in paths.values())}),
            "ordinary_collection_member_limit": 384, "worker_package_byte_limit": MAX_PACKAGE,
            "qualification_seconds": 1830, "cleanup_seconds": 3,
            "production_activated": False,
        }
        manifest_raw = json_bytes(manifest)
        create(output / MANIFEST_NAME, manifest_raw)
        validated = verify(output, pin(manifest_raw)["sha256"], run_export=False)
        report.update(passed=True, manifest=pin(manifest_raw), source_copy=source_receipts,
                      native_install=install_row, installed=validated,
                      original_inputs_preserved=True, whole_native_delivery_qualified=False)
        create(evidence / "RESULT.json", json_bytes(report))
        return report
    except BaseException:
        report["error"] = traceback.format_exc()
        create(evidence / "FAILURE.json", json_bytes(report))
        raise


def verify(root, expected_sha, *, run_export=False, evidence=None):
    root = Path(root).absolute()
    require(digest(expected_sha), "external installation manifest SHA-256 required")
    raw, manifest_stamp = capture(root / MANIFEST_NAME, 1048576, mode=0o400)
    require(pin(raw)["sha256"] == expected_sha, "installation manifest commitment differs")
    value = read_json(raw)
    require(type(value) is dict and value.get("schema") == SCHEMA and value.get("profile") == PROFILE,
            "explicit installed-native-inputs-v1 profile required")
    require(value.get("ordinary_collection_member_limit") == 384
            and value.get("worker_package_byte_limit") == MAX_PACKAGE
            and value.get("qualification_seconds") == 1830 and value.get("cleanup_seconds") == 3,
            "original package/qualification bounds differ")
    require(value.get("source_root") == "project/source" and set(value["controls"]) == set(CONTROL_PATHS),
            "installed role domain differs")
    controls, stamps = {}, {MANIFEST_NAME: manifest_stamp}
    expected_files = {MANIFEST_NAME: 0o400}
    for role, path in CONTROL_PATHS.items():
        row = value["controls"][role]
        mode = 0o500 if role == "exporter" else 0o400
        require(set(row) == {"path", "mode", "bytes", "sha256"} and row["path"] == path
                and row["mode"] == mode, "installed role path or mode differs")
        controls[role], stamps[path] = capture(root / path, MAX_FILE, mode=mode)
        require(pin(controls[role]) == {key: row[key] for key in ("bytes", "sha256")},
                "installed control pin differs: " + role)
        expected_files[path] = mode
    rows = source_manifest(controls["source_manifest"])
    source = root / value["source_root"]
    source_stamps = _check_files(source, rows)
    stamps.update({value["source_root"] + "/" + name: row for name, row in source_stamps.items()})
    expected_files.update({value["source_root"] + "/" + name: 0o400 for name in rows})
    authority_raw = capture(source / AUTHORITY, MAX_FILE, mode=0o400)[0]
    contract_raw = capture(source / CONTRACT, MAX_FILE, mode=0o400)[0]
    post, construction = read_json(controls["post_receipt"]), read_json(controls["construction_receipt"])
    require(value["basis"] == {"source_head": post["source_head"],
                              "post_receipt": pin(controls["post_receipt"]),
                              "construction_receipt": pin(controls["construction_receipt"])},
            "installed basis differs")
    _admit_links(post, construction, controls["source_manifest"], controls["cold"],
                 controls["compiler"], authority_raw, contract_raw)
    require(value["source_count"] == len(rows), "installed source count differs")
    package = value["package"]
    require(set(package) == {"bytes", "sha256", "members", "volumes"}
            and 64 <= package["bytes"] <= MAX_PACKAGE and digest(package["sha256"])
            and 1 <= package["members"] <= 384 and 1 <= package["volumes"] <= 4,
            "original release package domain differs")
    require({key: package[key] for key in ("bytes", "sha256")}
            == {key: post["ordinary_release"][key] for key in ("bytes", "sha256")}
            and package["members"] == post["ordinary_release"]["files"],
            "installed release package binding differs")
    native_root = "depot/" + package["sha256"]
    require(value["native_root"] == native_root and len(value["members"]) == package["members"],
            "installed native root/count differs")
    for name, row in value["members"].items():
        require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,126}", name) is not None
                and set(row) == {"bytes", "sha256", "mode"} and row["mode"] in (0o400, 0o500),
                "installed package member differs")
        expected_files[native_root + "/" + name] = row["mode"]
    stamps.update(_check_files(root, value["members"], prefix=native_root))
    require(pin(controls["exporter"]) == construction["installed"]["hia-cold-source-export"],
            "installed exporter is not construction-owned")
    require(value["members"]["hia-source-build"]["sha256"]
            == post["post_bootstrap"]["installed"]["hia-source-build"]["sha256"],
            "installed source builder differs from completed native source generation")
    files, directories = _inventory(root)
    require(files == expected_files and directories == value["directories"],
            "installed tree has missing, extra, redirected or changed entries")
    require(all(mode in (0o500, 0o700) for mode in directories.values()),
            "installed directory permissions differ")
    require(capture(root / MANIFEST_NAME, 1048576, mode=0o400) == (raw, manifest_stamp),
            "installed commitment changed during verification")
    result = {"manifest": pin(raw), "source_count": len(rows), "native_members": len(value["members"]),
              "owned_file_count": len(files), "full_owned_tree_verified": True,
              "native_source_verified": False,
              "physical_identity_sha256": sha256(json_bytes(stamps)).hexdigest()}
    if run_export:
        require(evidence is not None, "native verification evidence directory required")
        result["native_export"] = native_export(root / CONTROL_PATHS["exporter"], source,
                                               root / "project", controls["source_manifest"],
                                               1, Path(evidence))
        result["native_source_verified"] = True
    return result


def isolation_command(root, output, info_fd, command, block_fd):
    root, output = Path(root).absolute(), Path(output).absolute()
    require(root != output and root not in output.parents and output not in root.parents,
            "isolation roots overlap")
    return ["/usr/bin/bwrap", "--unshare-all", "--die-with-parent", "--new-session",
            "--cap-drop", "ALL", "--ro-bind", str(root), "/installed",
            "--bind", str(output), "/output", "--proc", "/proc", "--dev", "/dev",
            "--dir", "/tmp", "--chdir", "/installed", "--clearenv",
            "--setenv", "PATH", "", "--setenv", "HOME", "/tmp", "--setenv", "TMPDIR", "/tmp",
            "--info-fd", str(info_fd), "--block-fd", str(block_fd), *command]


def observe_isolation(process, info_fd, origins):
    selector = selectors.DefaultSelector()
    selector.register(info_fd, selectors.EVENT_READ)
    data, limit = bytearray(), time.monotonic() + 5
    try:
        while time.monotonic() < limit:
            if not selector.select(min(0.05, max(0, limit - time.monotonic()))):
                require(process.poll() is None, "sandbox exited before namespace observation")
                continue
            part = os.read(info_fd, 4096)
            data += part
            require(len(data) <= 16384, "sandbox info exceeds its bound")
            try:
                info = read_json(bytes(data))
                break
            except (ValueError, UnicodeError):
                require(bool(part), "sandbox info is incomplete")
        else:
            raise ValueError("sandbox info deadline exceeded")
    finally:
        selector.close()
    require(type(info) is dict and type(info.get("child-pid")) is int and info["child-pid"] > 1,
            "sandbox process identity is missing")
    process_root = Path("/proc", str(info["child-pid"]), "root")
    host_root = os.stat("/")
    while time.monotonic() < limit:
        require(process.poll() is None, "sandbox exited before root isolation was observed")
        actual = os.stat(process_root)
        entries = sorted(os.listdir(process_root))
        if ((actual.st_dev, actual.st_ino) != (host_root.st_dev, host_root.st_ino)
                and entries == ["dev", "installed", "output", "proc", "tmp"]):
            break
        time.sleep(0.01)
    else:
        raise ValueError("sandbox retained the original root")
    entries = sorted(os.listdir(process_root))
    require(entries == ["dev", "installed", "output", "proc", "tmp"],
            "sandbox root contains an unowned mount or path")
    unavailable = []
    for name in origins:
        require(type(name) is str and Path(name).is_absolute() and ".." not in Path(name).parts
                and not name.startswith(("/installed", "/output", "/proc", "/dev", "/tmp")),
                "invalid original-input exclusion path")
        try:
            os.stat(process_root / name.lstrip("/"))
        except FileNotFoundError:
            unavailable.append(name)
        else:
            raise ValueError("original input remains visible inside sandbox: " + name)
    namespaces = {}
    for name in ("mnt", "pid", "net"):
        own = os.readlink("/proc/self/ns/" + name)
        actual = os.readlink("/proc/" + str(info["child-pid"]) + "/ns/" + name)
        require(actual != own, "sandbox namespace was not isolated: " + name)
        namespaces[name] = actual
    return {"child_pid": info["child-pid"], "root_identity": [actual_value for actual_value in
            (os.stat(process_root).st_dev, os.stat(process_root).st_ino)],
            "root_entries": entries, "namespaces": namespaces,
            "original_inputs_unavailable": unavailable, "passed": True}


def isolated_run(root, output, command, origins, label, *, stdin=None, pass_fds=()):
    read_fd, write_fd = os.pipe()
    block_read, block_write = os.pipe()
    process = None
    try:
        stdout_fd = os.open(output / (label + ".stdout"), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        stderr_fd = os.open(output / (label + ".stderr"), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(stdout_fd, "wb") as stdout, os.fdopen(stderr_fd, "wb") as stderr:
            argv = isolation_command(root, output, write_fd, command, block_read)
            process = subprocess.Popen(argv, stdin=stdin if stdin is not None else subprocess.DEVNULL,
                                       stdout=stdout, stderr=stderr,
                                       pass_fds=(*pass_fds, write_fd, block_read), env={}, close_fds=True)
            os.close(write_fd)
            write_fd = -1
            os.close(block_read)
            block_read = -1
            isolation = observe_isolation(process, read_fd, origins)
            create(output / (label + ".isolation.json"), json_bytes(isolation))
            require(os.write(block_write, b"1") == 1, "sandbox execution barrier failed")
            os.close(block_write)
            block_write = -1
            returncode = process.wait()
        stdout_raw = capture(output / (label + ".stdout"), 1048576, mode=0o600)[0]
        stderr_raw = capture(output / (label + ".stderr"), 1048576, mode=0o600)[0]
        row = {"argv": argv, "returncode": returncode, "isolation": isolation,
               "stdout": pin(stdout_raw), "stderr": pin(stderr_raw)}
        create(output / (label + ".result.json"), json_bytes(row))
        require(returncode == 0 and not stderr_raw, "isolated native command failed")
        return stdout_raw
    except BaseException:
        if process is not None and process.poll() is None:
            process.kill()
            process.wait(timeout=3)
        raise
    finally:
        os.close(read_fd)
        if write_fd >= 0:
            os.close(write_fd)
        if block_read >= 0:
            os.close(block_read)
        if block_write >= 0:
            os.close(block_write)


def _rebuild_child(root, expected_sha, output):
    root, output = Path(root).absolute(), Path(output).absolute()
    verify(root, expected_sha, run_export=False)
    value = read_json(capture(root / MANIFEST_NAME, 1048576, mode=0o400)[0])
    packet = capture(root / CONTROL_PATHS["source_manifest"], MAX_FILE, mode=0o400)[0]
    with ExitStack() as stack:
        descriptors = []
        for descriptor in (open_directory(root / "project/source"), open_directory(root / "project"),
                           sealed(packet)):
            descriptors.append(descriptor)
            stack.callback(os.close, descriptor)
        wire, expected = export_request(1, *descriptors, packet)
        request = sealed(wire)
        stack.callback(os.close, request)
        stdout = isolated_run(root, output, ["/installed/" + CONTROL_PATHS["exporter"]],
                              value["origin_paths"], "native-source-verify", stdin=request,
                              pass_fds=(*descriptors, request))
        require(stdout == expected, "isolated source verifier receipt differs")
    command = ["/installed/" + value["native_root"] + "/hia-release-build",
               "--output", "/output/rebuilt", "--compiler", "/installed/inputs/B3.flat",
               "--cold-report", "/installed/inputs/final-cold.json",
               "--source", "/installed/project/source", "--timeout-seconds", "1800"]
    raw = isolated_run(root, output, command, value["origin_paths"], "native-rebuild")
    expected = dict(schema="hepta.hia.release-set-finalize.v1",
                    bytes=value["package"]["bytes"], sha256=value["package"]["sha256"],
                    files=value["package"]["members"], volumes=value["package"]["volumes"],
                    published=True, source_attested=True)
    require(read_json(raw) == expected, "installed rebuild native receipt differs")
    package_raw = capture(output / "rebuilt/store.hiapack", MAX_PACKAGE,
                          mode=0o400, single_link=False)[0]
    require(pin(package_raw) == {key: value["package"][key] for key in ("bytes", "sha256")},
            "installed rebuild complete package bytes differ")
    members, collection = collection_members(package_raw, value["package"]["sha256"])
    require({name: {key: row[key] for key in ("bytes", "sha256", "mode")}
             for name, row in members.items()} == value["members"],
            "installed rebuild complete member map differs")
    verify(root, expected_sha, run_export=False)
    create(output / "CHILD_RESULT.json", json_bytes({
        "schema": SCHEMA + ".rebuild-child", "profile": PROFILE, "passed": True,
        "owned_inputs_only": True, "source_count": value["source_count"],
        "package": pin(package_raw), "member_count": len(members),
        "installation_preserved": True, "production_activated": False,
    }))


def rebuild(root, expected_sha, output):
    from tools import hia_reference_fixture_process_owner as owner
    root, output = Path(root).absolute(), Path(output).absolute()
    before = verify(root, expected_sha, run_export=False)
    require(not output.exists(), "new isolated rebuild output required")
    output.mkdir(mode=0o700)
    command = [sys.executable, "-I", "-S", "-B", str(Path(__file__).absolute()),
               "_rebuild-child", "--installed", str(root), "--manifest-sha256", expected_sha,
               "--output", str(output)]
    returned = owner.run_owned(
        command, cwd=output, env={"PATH": "", "PYTHONDONTWRITEBYTECODE": "1"},
        stdout_path=output / "observer.stdout", stderr_path=output / "observer.stderr",
        receipt_path=output / "OWNER.json", qualification_seconds=1830, cleanup_seconds=3)
    create(output / "OWNER_RETURNED.json", json_bytes(returned))
    passed = (returned.get("status") == "OWNED_PROCESS_COMPLETED"
              and returned.get("returncode") == 0 and returned.get("supervisor_returncode") == 0
              and returned.get("qualification_seconds") == 1830 and returned.get("cleanup_seconds") == 3
              and returned.get("timed_out") is False and returned.get("exit_observed_before_deadline") is True
              and returned.get("cleanup", {}).get("complete") is True
              and returned.get("cleanup", {}).get("observed_echild") is True)
    after = verify(root, expected_sha, run_export=False)
    child = read_json(capture(output / "CHILD_RESULT.json", 1048576, mode=0o400)[0]) if passed else None
    require(not passed or child.get("passed") is True, "successful owner lacks child proof")
    result = {"schema": SCHEMA + ".rebuild", "profile": PROFILE, "passed": passed,
              "manifest_sha256": expected_sha, "before": before, "after": after,
              "owner": returned, "child": child, "whole_native_delivery_qualified": False,
              "production_activated": False}
    require(before == after, "installed inputs changed across owned rebuild")
    create(output / "RESULT.json", json_bytes(result))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    install_parser = commands.add_parser("install")
    for name in ("post-receipt", "construction-receipt", "output", "evidence"):
        install_parser.add_argument("--" + name, type=Path, required=True)
    for name in ("post-sha256", "construction-sha256"):
        install_parser.add_argument("--" + name, required=True)
    for name in ("verify", "rebuild", "_rebuild-child"):
        child = commands.add_parser(name)
        child.add_argument("--installed", type=Path, required=True)
        child.add_argument("--manifest-sha256", required=True)
        if name != "verify":
            child.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "install":
        result = install(args.post_receipt, args.post_sha256, args.construction_receipt,
                         args.construction_sha256, args.output, args.evidence)
    elif args.command == "verify":
        result = verify(args.installed, args.manifest_sha256)
    elif args.command == "_rebuild-child":
        _rebuild_child(args.installed, args.manifest_sha256, args.output)
        return 0
    else:
        result = rebuild(args.installed, args.manifest_sha256, args.output)
    print(json.dumps(result, sort_keys=True))
    return 0 if result.get("passed", True) else 1


def collection_members(raw, expected_sha256):
    """Independently read back every HIASET01 byte and its native receipt digest."""
    def require(condition, message):
        if not condition:
            raise ValueError("release collection " + message)
    require(type(raw) is bytes and 64 <= len(raw) <= COLLECTION_LIMIT,
            "complete extent differs")
    require(type(expected_sha256) is str
            and re.fullmatch(r"[0-9a-f]{64}", expected_sha256) is not None
            and sha256(raw).hexdigest() == expected_sha256,
            "whole-source digest differs from the native receipt")
    magic, version, volumes, count, manifest_bytes, total_bytes, payload_bytes, reserved = (
        struct.unpack_from("<8s7Q", raw))
    require(magic == b"HIASET01" and version == 1 and reserved == 0,
            "header identity differs")
    require(1 <= volumes <= 4 and 1 <= count <= 384,
            "volume or member domain differs")
    require(total_bytes == len(raw)
            and 64 + volumes * 64 + count * 73 <= manifest_bytes
            <= min(COLLECTION_MANIFEST_LIMIT, len(raw)), "manifest extent differs")
    view = memoryview(raw)
    actual, volume_rows = [], []
    next_volume, total_payload, previous = manifest_bytes, 0, b""
    for number in range(volumes):
        descriptor = 64 + number * 64
        start, size, first, files = struct.unpack_from("<4Q", raw, descriptor)
        declared_digest = raw[descriptor + 32:descriptor + 64]
        require(start == next_volume and first == len(actual)
                and 24 <= size <= COLLECTION_VOLUME_LIMIT
                and size <= len(raw) - start, "volume partition differs")
        end = start + size
        require(sha256(view[start:end]).digest() == declared_digest,
                "volume digest differs")
        old_magic, old_count, old_reserved = struct.unpack_from("<8s2Q", raw, start)
        require(1 <= old_count <= 384 and old_reserved == 0 and files == old_count
                and old_count <= count - len(actual), "legacy volume member domain differs")
        expected_magic = (b"HIAREL01" if old_count <= 256 and size <= 134217728
                          else b"HIAREL02")
        require(old_magic == expected_magic, "legacy volume magic is not canonical")
        cursor = start + 24
        for unused in range(old_count):
            require(cursor <= end and end - cursor >= 24, "legacy member header is truncated")
            length, mode, extent = struct.unpack_from("<3Q", raw, cursor)
            cursor += 24
            require(1 <= length <= 127 and mode in (0o400, 0o500)
                    and length <= end - cursor, "legacy member name or mode differs")
            name = raw[cursor:cursor + length]
            require(re.fullmatch(rb"[A-Za-z0-9][A-Za-z0-9._-]*", name) is not None
                    and name > previous, "global member ordering or name differs")
            cursor += length
            require(extent <= end - cursor, "legacy member payload is truncated")
            digest = sha256(view[cursor:cursor + extent]).digest()
            actual.append((name, mode, extent, number, cursor - start, digest, cursor))
            total_payload += extent
            previous, cursor = name, cursor + extent
        require(cursor == end, "legacy volume has unclaimed trailing bytes")
        volume_rows.append(dict(offset=start, bytes=size, first_member=first,
                                files=files, sha256=declared_digest.hex()))
        next_volume = end
    require(next_volume == len(raw) and len(actual) == count
            and total_payload == payload_bytes, "complete payload coverage differs")
    cursor, members = 64 + volumes * 64, {}
    for name, mode, extent, number, relative, digest, absolute in actual:
        require(cursor <= manifest_bytes and manifest_bytes - cursor >= 72,
                "manifest member header is truncated")
        declared = struct.unpack_from("<5Q", raw, cursor)
        require(declared == (len(name), mode, extent, number, relative),
                "manifest member and legacy volume differ")
        require(raw[cursor + 40:cursor + 72] == digest, "member digest differs")
        require(len(name) <= manifest_bytes - cursor - 72
                and raw[cursor + 72:cursor + 72 + len(name)] == name,
                "manifest member name differs")
        members[name.decode("ascii")] = dict(
            mode=mode, offset=absolute, bytes=extent, sha256=digest.hex())
        cursor += 72 + len(name)
    require(cursor == manifest_bytes, "manifest has unclaimed trailing bytes")
    return members, dict(volumes=volumes, members=count, manifest_bytes=manifest_bytes,
                         payload_bytes=payload_bytes, volume_rows=volume_rows)


if __name__ == "__main__":
    raise SystemExit(main())

"""Prepare and verify owned native rebuild inputs after a completed ordinary chain.

The native source exporter and release installer retain their product roles.
This transport reads complete producer receipts and publishes a pinned owned
input tree. Preparing that tree does not qualify an installed rebuild.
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
import stat
import struct
import subprocess
import sys
import time
import traceback

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).absolute().parents[1]))

PROFILE = "native-owned-inputs-v1"
SCHEMA = "hepta.hia.native-owned-inputs.v1"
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
    "chain_receipt": "inputs/ordinary-chain.receipt.json",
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
CHAIN_STAGES = (("full-cold", 360), ("post-bootstrap", 360),
                ("ordinary-release", 1830), ("depot-install", 360),
                ("depot-verify", 360), ("installed-source-rebuild", 1830))
COLD_FAMILIES = {"capacity", "cfg", "elf", "chain", "owned", "bulk", "loan",
                 "resource", "tail", "select", "effects", "multi", "keyword",
                 "signed", "scalar-casts", "explicit-traps", "cli", "names", "exports"}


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


def _check_files(root, rows, *, prefix="", mode=0o400, maximum=MAX_FILE):
    require(maximum in (MAX_FILE, COLLECTION_VOLUME_LIMIT), "original source or native member bound required")
    captured = {}
    for name, expected in rows.items():
        path = root / prefix / name
        raw, stamp = capture(path, maximum, mode=expected.get("mode", mode))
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


def source_head(value):
    require(type(value) is str and re.fullmatch(r"[0-9a-f]{40}", value) is not None
            and value != "0" * 40, "an external expected source commit is required")
    return value


def content_pin(value, *, maximum=MAX_FILE, empty=False):
    require(type(value) is dict and set(value) == {"bytes", "sha256"}
            and type(value["bytes"]) is int
            and (0 if empty else 1) <= value["bytes"] <= maximum
            and digest(value["sha256"]), "invalid complete content pin")
    return value


def _receipt_links(chain, construction, *, expected_head):
    source_head(expected_head)
    require(type(chain) is dict and chain.get("schema") == "hepta.hia.current-native-production-chain.v1"
            and chain.get("source_head") == expected_head
            and all(chain.get(name) is True for name in (
                "passed", "whole_cold_qualified", "native_product_construction_installation_and_rebuild",
                "installed_whole_source_rebuild_passed", "source_pins_preserved")),
            "the complete ordinary chain must pass for the expected source commit")
    require(not {"ordinary_chain_receipt", "owned_inputs", "owned_inputs_prepared", "owned_rebuild_qualified"}.intersection(chain),
            "the producer must be the frozen ordinary receipt, not a derived owned-input report")
    require(chain.get("qualification_wall_limit_seconds") == 180
            and chain.get("cleanup_wall_limit_seconds") == 3
            and chain.get("ordinary_release_timeout_seconds") == 1800,
            "ordinary chain deadlines differ")
    require(chain.get("release_format") in ("package", "collection"), "ordinary release format differs")
    commands = chain.get("commands")
    require(type(commands) is list and len(commands) == len(CHAIN_STAGES),
            "the complete ordinary chain command domain is required")
    for row, (label, seconds) in zip(commands, CHAIN_STAGES):
        require(type(row) is dict and row.get("label") == label
                and type(row.get("returncode")) is int and row["returncode"] == 0
                and row.get("observer_timeout_seconds") == seconds
                and all(row.get(name) is True for name in (
                    "leader_terminal", "process_group_terminal", "terminal", "native_descendants_only")),
                "ordinary command did not close under its original bound: " + label)
        content_pin(row["stdout"], empty=True)
        require(row.get("stderr") == pin(b""), "ordinary command retained an error stream: " + label)
    completed_streams = (
        {key: chain["cold"][key] for key in ("bytes", "sha256")},
        chain["post_bootstrap"]["receipt"], chain["ordinary_release"]["receipt"],
        chain["installation"]["receipts"]["install"], chain["installation"]["receipts"]["verify"],
        chain["installed_rebuild"]["receipt"],
    )
    for row, expected in zip(commands, completed_streams):
        require(row["stdout"] == content_pin(expected, maximum=1048576),
                "ordinary command is not linked to its completed product receipt: " + row["label"])
    require(chain["post_bootstrap"]["receipt"]["bytes"] == 128
            and chain["ordinary_release"].get("source_attested") is True
            and chain["installation"].get("all_member_bytes_modes_and_identities_match") is True
            and {key: chain["installed_rebuild"][key] for key in ("bytes", "sha256")}
                == {key: chain["ordinary_release"][key] for key in ("bytes", "sha256")},
            "ordinary post-bootstrap, package and rebuilt package binding differs")
    require(type(construction) is dict
            and construction.get("schema") == "hepta.hia.public-native-production-construction.v1"
            and construction.get("source_head") == expected_head
            and all(construction.get(name) is True for name in (
                "passed", "current_source_hashes_preserved", "no_python_or_host_compiler_descendant",
                "leader_terminal", "process_group_terminal", "terminal"))
            and construction.get("target_or_successor_compiler_used") is False,
            "complete construction must pass for the same externally expected source")
    require(type(construction.get("returncode")) is int and construction["returncode"] == 0
            and content_pin(construction["stdout"])["bytes"] == 128
            and construction.get("stderr") == pin(b""), "construction terminal streams differ")
    require(construction.get("native_qualification_limit_seconds") == 180
            and construction.get("native_cleanup_limit_seconds") == 3
            and type(construction.get("native_nested_ns")) is int
            and 0 < construction["native_nested_ns"] <= 180000000000
            and type(construction.get("native_cleanup_ns")) is int
            and 0 <= construction["native_cleanup_ns"] <= 3000000000,
            "construction deadlines differ")
    stages = construction.get("stages")
    require(type(stages) is list and len(stages) == 7, "all seven construction stages are required")
    stage_ids, nodes = set(), 0
    for row in stages:
        require(type(row) is dict and type(row.get("id")) is int and 0 <= row["id"] < 64
                and row["id"] not in stage_ids and type(row.get("nodes")) is int and row["nodes"] > 0
                and digest(row.get("plan_sha256")), "construction stage identity differs")
        require(content_pin(row["receipt"])["bytes"] == 64, "construction stage receipt extent differs")
        content_pin(row["journal"], maximum=(1 << 64) - 1)
        stage_ids.add(row["id"])
        nodes += row["nodes"]
    require(type(construction.get("total_nodes")) is int and construction["total_nodes"] == nodes,
            "construction retained-node total differs")


def admit_producers(chain_raw, construction_raw, packet, cold_raw, compiler_raw,
                    authority_raw, contract_raw, *, expected_head,
                    chain_sha256, construction_sha256):
    """Admit complete data from independently pinned, same-source producers.

    A successful return means the supplied bytes are internally linked. The
    caller remains responsible for retaining the external receipt commitments;
    this data reader does not prove that an untrusted receipt's execution claims
    occurred and does not grant new native qualification.
    """
    source_head(expected_head)
    require(digest(chain_sha256) and digest(construction_sha256), "external producer receipt pins required")
    require(type(chain_raw) is bytes and type(construction_raw) is bytes
            and 0 < len(chain_raw) <= 1048576 and 0 < len(construction_raw) <= 1048576
            and pin(chain_raw)["sha256"] == chain_sha256
            and pin(construction_raw)["sha256"] == construction_sha256,
            "external producer receipt commitment differs")
    chain, construction = read_json(chain_raw), read_json(construction_raw)
    _receipt_links(chain, construction, expected_head=expected_head)
    rows = source_manifest(packet)
    require(chain["post_bootstrap"]["source_manifest"] == pin(packet)
            and construction["source_manifest"] == pin(packet)
            and type(chain.get("source_count")) is int
            and type(construction.get("source_count")) is int
            and chain["source_count"] == construction["source_count"] == len(rows),
            "complete source-map receipt binding differs")
    require(AUTHORITY in rows and CONTRACT in rows
            and pin(authority_raw) == rows[AUTHORITY] and pin(contract_raw) == rows[CONTRACT],
            "full authority and contract must belong to the owned source map")
    authority, contract, cold = map(read_json, (authority_raw, contract_raw, cold_raw))
    require(type(authority) is dict and set(authority) == {"schema", "paths"}
            and authority["schema"] == "hepta.hia.native-source-authority.v1"
            and authority["paths"] == sorted(rows), "complete authority differs from source map")
    require(type(contract) is dict and type(contract.get("profile")) is str and contract["profile"]
            and contract["source_identity"]["files"]
            == {name: row["sha256"] for name, row in rows.items() if name != CONTRACT},
            "complete nonself contract source binding differs")
    require(type(cold) is dict and cold.get("schema") == "hepta.hia.selfhost-cold-replay.v2"
            and cold.get("status") == "NATIVE_COLD_SELFHOST_REPLAY_PASS"
            and type(cold.get("returncode")) is int and cold["returncode"] == 0
            and cold.get("profile") == contract.get("profile")
            and cold.get("source_manifest") == {name: row["sha256"] for name, row in rows.items()},
            "cold report must bind the complete owned source map")
    require(type(cold.get("checks")) is dict and set(cold["checks"]) == COLD_CHECKS
            and all(value is True for value in cold["checks"].values()), "all original cold checks required")
    native = contract["native_cold_qualification"]
    require(type(native) is dict and native.get("schema") == "hepta.hia.selfhost-cold-replay.v2"
            and type(native["checks"]) is list and len(native["checks"]) == len(COLD_CHECKS)
            and set(native["checks"]) == COLD_CHECKS
            and cold.get("qualification_wall_limit_seconds") == native["qualification_wall_limit_seconds"] == 180
            and cold.get("cleanup_wall_limit_seconds") == native["cleanup_wall_limit_seconds"] == 3
            and type(cold.get("nested_wall_elapsed_ns")) is int
            and 0 < cold["nested_wall_elapsed_ns"] <= 180000000000
            and type(cold.get("cleanup_wall_elapsed_ns")) is int
            and 0 <= cold["cleanup_wall_elapsed_ns"] <= 3000000000,
            "original cold qualification and cleanup bounds differ")
    families = cold.get("qualification_families")
    require(type(families) is dict and set(families) == COLD_FAMILIES
            and all(type(row) is dict and set(row) == {"original", "modified"}
                    and row["original"] is True and row["modified"] is True for row in families.values()),
            "all nineteen original and modified qualification families are required")
    phases = cold.get("phases")
    catalog = native["phase_plan_catalog"]
    require(type(phases) is list and type(catalog) is list and len(phases) == len(catalog) == 60,
            "complete sixty-phase cold qualification is required")
    expected = {row["id"]: row for row in catalog}
    require(len(expected) == 60, "cold catalog repeats an identity")
    for row in catalog:
        require(type(row["id"]) is str and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,126}", row["id"]) is not None
                and type(row["node_count"]) is int and 0 < row["node_count"] < 1 << 64
                and digest(row["plan_sha256"]), "cold catalog identity or exact node count differs")
    seen, base_seen = set(), False
    for row in phases:
        identity = row["id"]
        require(identity in expected and identity not in seen, "cold phase identity differs")
        wanted = expected[identity]
        require(all(row[key] == wanted[key] for key in ("kind", "family", "label", "plan_sha256", "node_count"))
                and type(row["node_count"]) is int
                and type(row.get("returncode")) is int and row["returncode"] == 0
                and type(row.get("nodes_retained")) is int and row["nodes_retained"] == wanted["node_count"]
                and row.get("cleanup_complete") is True and row.get("sealed") is True
                and digest(row.get("archive_sha256")) and digest(row.get("journal_sha256")),
                "cold phase is incomplete or differs from its source-bound plan")
        if row["kind"] == "reference":
            require(not base_seen, "independent reference followed the base generation")
        elif row["kind"] == "base":
            require(not base_seen, "duplicate base generation")
            base_seen = True
        else:
            require(row["kind"] == "qualification" and base_seen, "cold phase order differs")
        seen.add(identity)
    require(base_seen and seen == set(expected), "cold phase domain differs")
    scheduler = cold["scheduler"]
    require(native["scheduler"] == {"phase_workers": 2, "archive_workers": 1,
                                    "max_pending_archives": 2, "max_unsealed_phases": 4}
            and all(type(value) is int for value in native["scheduler"].values())
            and all(type(scheduler[key]) is int for key in native["scheduler"])
            and {key: scheduler[key] for key in native["scheduler"]} == native["scheduler"],
            "source-bound scheduler differs")
    for key, minimum, maximum in (("peak_phase_workers", 1, 2), ("peak_archive_workers", 1, 1),
                                  ("peak_pending_archives", 0, 2), ("peak_unsealed_phases", 1, 4)):
        require(type(scheduler.get(key)) is int and minimum <= scheduler[key] <= maximum,
                "original scheduler bound differs: " + key)
    compiler_pin = pin(compiler_raw)
    content_pin(compiler_pin, maximum=1048576)
    generations = chain["generations"]
    for name in ("B0", "B1", "B2", "B3", "M1", "M2", "M3"):
        content_pin(generations[name], maximum=1048576)
    require(generations["B1"] == generations["B2"] == generations["B3"] == compiler_pin
            and generations["M1"] != generations["M2"] == generations["M3"]
            and generations["M3"] != compiler_pin
            and cold.get("seed_sha256") == generations["B0"]["sha256"]
            and cold.get("generation_sha256") == [compiler_pin["sha256"]] * 3
            and cold.get("modified_generation_sha256") == [generations[name]["sha256"] for name in ("M1", "M2", "M3")]
            and {key: chain["cold"][key] for key in ("bytes", "sha256")} == pin(cold_raw),
            "owned B3, modified fixed point or cold identity differs")
    return {"sources": rows, "chain": chain, "construction": construction,
            "expected_source_head": expected_head, "new_native_qualification_granted": False}


def release_members(raw, expected_sha256, release_format):
    """Preserve the ordinary collection and legacy package byte domains."""
    require(type(raw) is bytes and 24 <= len(raw) <= MAX_PACKAGE
            and digest(expected_sha256) and sha256(raw).hexdigest() == expected_sha256,
            "complete ordinary package differs")
    if release_format == "collection":
        return collection_members(raw, expected_sha256)
    require(release_format == "package" and len(raw) <= COLLECTION_VOLUME_LIMIT,
            "ordinary package format or extent differs")
    magic, count, reserved = struct.unpack_from("<8s2Q", raw)
    require(1 <= count <= 384 and reserved == 0
            and magic == (b"HIAREL01" if count <= 256 and len(raw) <= 134217728 else b"HIAREL02"),
            "ordinary package header differs")
    rows, cursor, previous = {}, 24, b""
    for unused in range(count):
        require(cursor + 24 <= len(raw), "ordinary package header truncated")
        length, mode, extent = struct.unpack_from("<3Q", raw, cursor)
        cursor += 24
        require(1 <= length <= 127 and mode in (0o400, 0o500)
                and cursor + length + extent <= len(raw), "ordinary package member extent differs")
        name = raw[cursor:cursor + length]
        require(re.fullmatch(rb"[A-Za-z0-9][A-Za-z0-9._-]*", name) is not None
                and name > previous, "ordinary package member name or order differs")
        cursor += length
        rows[name.decode("ascii")] = dict(mode=mode, offset=cursor, **pin(raw[cursor:cursor + extent]))
        previous, cursor = name, cursor + extent
    require(cursor == len(raw), "ordinary package trailing bytes")
    return rows, {"volumes": 1, "members": count}


def run_small(command, *, evidence, label, stdin=None, pass_fds=(), timeout=60):
    """Keep original transport bounds and retain a complete owned process group.

    Source export uses 60 seconds and package installation uses 360 seconds.
    The existing distribution owner supplies at most three seconds of cleanup.
    This helper runs no installed source rebuild or diagnostic entry.
    """
    from tools.build_hia_native_distribution import _cleanup_process_group, _wait_process_group

    require(timeout in (60, 360) and type(timeout) is int, "original transport deadline required")
    require(re.fullmatch(r"[a-z0-9-]+", label) is not None, "transport evidence label differs")
    command = [str(value) for value in command]
    evidence = Path(evidence)
    stdout_path, stderr_path = evidence / (label + ".stdout"), evidence / (label + ".stderr")
    started = time.monotonic_ns()
    row = {"argv": command, "qualification_seconds": timeout, "cleanup_seconds": 3,
           "historical_descendant_inventory_complete": False}
    child, terminal, primary = None, False, None
    try:
        with stdout_path.open("xb") as stdout, stderr_path.open("xb") as stderr:
            child = subprocess.Popen(command, stdin=subprocess.DEVNULL if stdin is None else stdin,
                stdout=stdout, stderr=stderr, pass_fds=tuple(pass_fds), close_fds=True,
                env={"PATH": "", "LANG": "C", "LC_ALL": "C", "TZ": "UTC"}, start_new_session=True)
            row["pid"] = child.pid
            _wait_process_group(child, command, started + timeout * 1000000000, timeout)
            terminal = True
    except BaseException as error:
        primary = error
        row["error"] = type(error).__name__ + ": " + str(error)
        if child is not None and not terminal:
            terminal = _cleanup_process_group(child, row)
        raise
    finally:
        row.update(returncode=None if child is None else child.returncode,
                   elapsed_ns=time.monotonic_ns() - started,
                   leader_terminal=child is not None and child.returncode is not None,
                   process_group_terminal=terminal,
                   terminal=terminal and child is not None and child.returncode is not None)
        try:
            if row["terminal"]:
                row["stdout"] = pin(capture(stdout_path, 1048576)[0])
                row["stderr"] = pin(capture(stderr_path, 1048576)[0])
            create(evidence / (label + ".process.json"), json_bytes(row))
        except BaseException as error:
            if primary is None:
                raise
            primary.add_note("retaining transport observation failed: " + repr(error))
    require(child.returncode == 0 and row["stderr"] == pin(b""),
            "native transport refused owned inputs: " + json.dumps(row, sort_keys=True))
    return capture(stdout_path, 1048576)[0], row


def native_export(exporter, source, output, packet, mode, evidence):
    with ExitStack() as stack:
        descriptors = []
        for acquire in (lambda: open_directory(source), lambda: open_directory(output), lambda: sealed(packet)):
            descriptor = acquire()
            descriptors.append(descriptor)
            stack.callback(os.close, descriptor)
        wire, expected = export_request(mode, *descriptors, packet)
        request = sealed(wire)
        stack.callback(os.close, request)
        result, row = run_small([exporter], stdin=request, pass_fds=(*descriptors, request),
                                timeout=60, evidence=evidence, label="export-" + str(mode))
        create(evidence / ("export-" + str(mode) + ".receipt"), result)
        require(result == expected, "complete native source export receipt differs")
        row["receipt_matches"] = True
        return row


def _installation_receipt(package_pin, members, collection, release_format):
    value = dict(schema="hepta.hia.release-set-install.v1" if release_format == "collection"
                 else "hepta.hia.release-install.v1", **package_pin,
                 files=len(members), published=True)
    if release_format == "collection":
        value["volumes"] = collection["volumes"]
    return value


def prepare(chain_path, chain_sha256, construction_path, construction_sha256, *,
            expected_head, output, evidence):
    """Transport complete same-source inputs after the ordinary chain succeeds.

    The chain receipt must already be frozen and its independent digest retained.
    Output is new and separate from both that receipt and the construction input.
    No rebuild runs here; the returned manifest binds transport and ownership.
    """
    source_head(expected_head)
    require(digest(chain_sha256) and digest(construction_sha256), "external producer receipt pins required")
    chain_raw, chain_stamp = capture(chain_path, 1048576, mode=0o400)
    construction_raw, construction_stamp = capture(construction_path, 1048576)
    require(pin(chain_raw)["sha256"] == chain_sha256
            and pin(construction_raw)["sha256"] == construction_sha256,
            "external producer receipt commitment differs")
    chain, construction = read_json(chain_raw), read_json(construction_raw)
    _receipt_links(chain, construction, expected_head=expected_head)
    paths = {
        "compiler": Path(chain["cold_storage"]) / "cold/qualification/base/B3.flat",
        "cold": Path(chain["cold"]["path"]),
        "source_manifest": Path(chain["post_bootstrap"]["path"]) / "source.manifest.hiasxm",
        "exporter": Path(construction_path).absolute().parent / "toolchain/hia-cold-source-export",
    }
    source = Path(chain["native_source"])
    package_path = Path(chain["ordinary_release"]["path"])
    package_raw, package_stamp = capture(package_path, MAX_PACKAGE, mode=0o400, single_link=False)
    package_pin = pin(package_raw)
    require(package_pin == {key: chain["ordinary_release"][key] for key in ("bytes", "sha256")},
            "package differs from the completed ordinary chain")
    release_format = chain["release_format"]
    members, collection = release_members(package_raw, package_pin["sha256"], release_format)
    require(type(chain["ordinary_release"]["files"]) is int and type(chain["installation"]["member_count"]) is int
            and len(members) == chain["ordinary_release"]["files"] == chain["installation"]["member_count"],
            "ordinary package and installation counts differ")
    captured, original = {}, {}
    for role, path in paths.items():
        raw, stamp = capture(path, MAX_FILE, mode=0o500 if role == "exporter" else 0o400)
        captured[role], original[role] = raw, stamp
    require(pin(captured["exporter"]) == construction["installed"]["hia-cold-source-export"],
            "native exporter differs from the completed construction")
    authority_raw = capture(source / AUTHORITY, MAX_FILE, mode=0o400)[0]
    contract_raw = capture(source / CONTRACT, MAX_FILE, mode=0o400)[0]
    admitted = admit_producers(chain_raw, construction_raw, captured["source_manifest"],
        captured["cold"], captured["compiler"], authority_raw, contract_raw,
        expected_head=expected_head, chain_sha256=chain_sha256, construction_sha256=construction_sha256)
    rows = admitted["sources"]
    source_stamps = _check_files(source, rows)
    installer_name = "hia-release-set" if release_format == "collection" else "hia-release"
    installer = Path(chain["post_bootstrap"]["path"]) / installer_name
    installer_raw, installer_stamp = capture(installer, MAX_FILE, mode=0o500)
    require(pin(installer_raw) == {key: chain["post_bootstrap"]["installed"][installer_name][key]
                                  for key in ("bytes", "sha256")}, "native installer differs from post bootstrap")
    post_receipt_path = Path(chain["post_bootstrap"]["path"]) / "build.receipt"
    post_receipt, post_receipt_stamp = capture(post_receipt_path, 128)
    require(pin(post_receipt) == chain["post_bootstrap"]["receipt"]
            and len(post_receipt) == 128 and post_receipt[:8] == b"HIASBOK1"
            and post_receipt[64:96] == sha256(captured["source_manifest"]).digest(),
            "actual post-bootstrap receipt or complete source binding differs")
    output, evidence = Path(output).absolute(), Path(evidence).absolute()
    require(".." not in output.parts and ".." not in evidence.parts
            and not any(p.is_symlink() for path in (output, evidence) for p in (path, *path.parents)),
            "owned output or evidence path is redirected")
    require(not output.exists() and not evidence.exists(), "new owned output and evidence paths required")
    require(output != evidence and output not in evidence.parents and evidence not in output.parents,
            "owned output and evidence must be independent")
    origins = (source.absolute(), package_path.absolute(), Path(chain_path).absolute(),
               Path(construction_path).absolute(), *[path.absolute() for path in paths.values()])
    require(all(output != path and output not in path.parents and path not in output.parents
                and evidence != path and evidence not in path.parents and path not in evidence.parents for path in origins),
            "owned output must not overlap a producer input")
    for parent in (output.parent, evidence.parent):
        info = parent.stat(follow_symlinks=False)
        require(stat.S_ISDIR(info.st_mode) and info.st_uid == os.geteuid()
                and not stat.S_IMODE(info.st_mode) & 0o022, "owned output parent must be caller-owned and protected")
    needed = sum(row["bytes"] for row in rows.values()) + sum(row["bytes"] for row in members.values())
    needed += sum(len(raw) for raw in captured.values()) + len(chain_raw) + len(construction_raw) + 67108864
    fs = os.statvfs(output.parent)
    require(fs.f_bavail * fs.f_frsize >= needed, "insufficient real owned-input capacity")
    output.mkdir(mode=0o700)
    evidence.mkdir(mode=0o700)
    report = {"schema": SCHEMA + ".prepare", "profile": PROFILE, "passed": False,
              "source_head": expected_head, "installation": str(output),
              "required_available_bytes": needed, "owned_rebuild_qualified": False,
              "whole_native_delivery_qualified": False, "production_activated": False}
    try:
        for directory in ("bin", "inputs", "project", "depot"):
            (output / directory).mkdir(mode=0o700)
        source_receipts = [native_export(paths["exporter"], source, output / "project",
                                        captured["source_manifest"], mode, evidence) for mode in (0, 1)]
        package_fd = sealed(package_raw)
        try:
            installed_raw, install_row = run_small([installer, "install", output / "depot", package_pin["sha256"]],
                stdin=package_fd, pass_fds=(package_fd,), timeout=360, evidence=evidence, label="native-install")
        finally:
            os.close(package_fd)
        require(read_json(installed_raw) == _installation_receipt(package_pin, members, collection, release_format),
                "complete native package installation receipt differs")
        native_root = "depot/" + package_pin["sha256"]
        _check_files(output, members, prefix=native_root, maximum=COLLECTION_VOLUME_LIMIT)
        captured["chain_receipt"], captured["construction_receipt"] = chain_raw, construction_raw
        controls = {}
        for role, raw in captured.items():
            mode = 0o500 if role == "exporter" else 0o400
            create(output / CONTROL_PATHS[role], raw, mode)
            controls[role] = dict(path=CONTROL_PATHS[role], mode=mode, **pin(raw))
        for role, path in paths.items():
            require(capture(path, MAX_FILE, mode=0o500 if role == "exporter" else 0o400)
                    == (captured[role], original[role]), "original producer control changed")
        require(capture(chain_path, 1048576, mode=0o400) == (chain_raw, chain_stamp)
                and capture(construction_path, 1048576) == (construction_raw, construction_stamp)
                and capture(installer, MAX_FILE, mode=0o500) == (installer_raw, installer_stamp)
                and capture(post_receipt_path, 128) == (post_receipt, post_receipt_stamp),
                "original producer receipt or tool changed")
        require(capture(package_path, MAX_PACKAGE, mode=0o400, single_link=False)
                == (package_raw, package_stamp) and _check_files(source, rows) == source_stamps,
                "original package or complete source identity changed")
        unused_files, directories = _inventory(output)
        value = {
            "schema": SCHEMA, "profile": PROFILE, "release_format": release_format,
            "basis": {"source_head": expected_head, "chain_receipt": pin(chain_raw),
                      "construction_receipt": pin(construction_raw)},
            "native_root": native_root, "source_root": "project/source",
            "controls": controls, "source_count": len(rows),
            "package": dict(**package_pin, members=len(members), volumes=collection["volumes"]),
            "members": {name: {key: row[key] for key in ("bytes", "sha256", "mode")} for name, row in members.items()},
            "directories": directories, "ordinary_collection_member_limit": 384,
            "worker_package_byte_limit": MAX_PACKAGE, "qualification_seconds": 1830, "cleanup_seconds": 3,
            "owned_rebuild_qualified": False, "production_activated": False,
        }
        manifest_raw = json_bytes(value)
        create(output / MANIFEST_NAME, manifest_raw)
        validated = verify(output, pin(manifest_raw)["sha256"], expected_head=expected_head)
        report.update(passed=True, manifest=pin(manifest_raw), source_copy=source_receipts,
                      native_install=install_row, installed=validated, original_inputs_preserved=True)
        create(evidence / "RESULT.json", json_bytes(report))
        return report
    except BaseException as error:
        report["error"] = traceback.format_exc()
        try:
            create(evidence / "FAILURE.json", json_bytes(report))
        except BaseException as retained:
            error.add_note("retaining owned-input failure failed: " + repr(retained))
        raise


def verify(root, expected_sha256, *, expected_head):
    """Read every owned member using an independently retained manifest pin.

    This call never executes the exporter or the installed rebuild entry.
    A changed, extra, redirected, or missing input fails the complete readback.
    """
    source_head(expected_head)
    require(digest(expected_sha256), "external installation manifest SHA-256 required")
    root = Path(root).absolute()
    raw, manifest_stamp = capture(root / MANIFEST_NAME, 1048576, mode=0o400)
    require(pin(raw)["sha256"] == expected_sha256, "installation manifest commitment differs")
    value = read_json(raw)
    require(type(value) is dict and value.get("schema") == SCHEMA and value.get("profile") == PROFILE
            and value.get("release_format") in ("package", "collection")
            and value.get("owned_rebuild_qualified") is False and value.get("production_activated") is False,
            "owned transport manifest has another scope")
    require(value.get("ordinary_collection_member_limit") == 384
            and value.get("worker_package_byte_limit") == MAX_PACKAGE
            and value.get("qualification_seconds") == 1830 and value.get("cleanup_seconds") == 3,
            "original package and qualification bounds differ")
    require(value.get("source_root") == "project/source" and set(value["controls"]) == set(CONTROL_PATHS),
            "owned role domain differs")
    controls, stamps = {}, {MANIFEST_NAME: manifest_stamp}
    expected_files = {MANIFEST_NAME: 0o400}
    for role, path in CONTROL_PATHS.items():
        row = value["controls"][role]
        mode = 0o500 if role == "exporter" else 0o400
        require(type(row) is dict and set(row) == {"path", "mode", "bytes", "sha256"}
                and row["path"] == path and type(row["mode"]) is int and row["mode"] == mode,
                "owned role path or mode differs")
        controls[role], stamps[path] = capture(root / path, MAX_FILE, mode=mode)
        require(pin(controls[role]) == {key: row[key] for key in ("bytes", "sha256")},
                "owned control pin differs: " + role)
        expected_files[path] = mode
    rows = source_manifest(controls["source_manifest"])
    source = root / value["source_root"]
    source_stamps = _check_files(source, rows)
    stamps.update({value["source_root"] + "/" + name: stamp for name, stamp in source_stamps.items()})
    expected_files.update({value["source_root"] + "/" + name: 0o400 for name in rows})
    authority_raw = capture(source / AUTHORITY, MAX_FILE, mode=0o400)[0]
    contract_raw = capture(source / CONTRACT, MAX_FILE, mode=0o400)[0]
    require(value["basis"] == {"source_head": expected_head,
                              "chain_receipt": pin(controls["chain_receipt"]),
                              "construction_receipt": pin(controls["construction_receipt"])},
            "owned producer basis or externally expected source differs")
    admitted = admit_producers(controls["chain_receipt"], controls["construction_receipt"],
        controls["source_manifest"], controls["cold"], controls["compiler"], authority_raw, contract_raw,
        expected_head=expected_head, chain_sha256=value["basis"]["chain_receipt"]["sha256"],
        construction_sha256=value["basis"]["construction_receipt"]["sha256"])
    chain, construction = admitted["chain"], admitted["construction"]
    require(type(value.get("source_count")) is int and value["source_count"] == len(rows)
            and value["release_format"] == chain["release_format"], "owned source count or release format differs")
    package = value["package"]
    require(type(package) is dict and set(package) == {"bytes", "sha256", "members", "volumes"}
            and type(package["bytes"]) is int and 24 <= package["bytes"] <= MAX_PACKAGE
            and digest(package["sha256"]) and type(package["members"]) is int and 1 <= package["members"] <= 384
            and type(package["volumes"]) is int and 1 <= package["volumes"] <= 4,
            "ordinary release package domain differs")
    require(value["release_format"] != "package" or package["volumes"] == 1,
            "legacy package cannot declare multiple volumes")
    require({key: package[key] for key in ("bytes", "sha256")}
            == {key: chain["ordinary_release"][key] for key in ("bytes", "sha256")}
            and package["members"] == chain["ordinary_release"]["files"] == chain["installation"]["member_count"],
            "owned package differs from the completed ordinary chain")
    native_root = "depot/" + package["sha256"]
    require(value["native_root"] == native_root and type(value["members"]) is dict
            and len(value["members"]) == package["members"], "owned native root or complete member count differs")
    for name, row in value["members"].items():
        require(type(name) is str and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,126}", name) is not None
                and type(row) is dict and set(row) == {"bytes", "sha256", "mode"}
                and type(row["mode"]) is int and row["mode"] in (0o400, 0o500), "owned package member differs")
        content_pin({key: row[key] for key in ("bytes", "sha256")}, maximum=COLLECTION_VOLUME_LIMIT, empty=True)
        expected_files[native_root + "/" + name] = row["mode"]
    stamps.update(_check_files(root, value["members"], prefix=native_root, maximum=COLLECTION_VOLUME_LIMIT))
    require(pin(controls["exporter"]) == construction["installed"]["hia-cold-source-export"],
            "owned exporter is not construction-bound")
    require(value["members"]["hia-source-build"]["sha256"]
            == chain["post_bootstrap"]["installed"]["hia-source-build"]["sha256"]
            and value["members"]["hia-release-build"]["mode"] == 0o500,
            "owned builder or executable entry differs from the completed native release")
    files, directories = _inventory(root)
    require(files == expected_files and directories == value["directories"],
            "owned tree has missing, extra, redirected, or changed entries")
    require(all(mode in (0o500, 0o700) for mode in directories.values()), "owned directory permissions differ")
    # All sources, controls, members and the externally pinned manifest must
    # retain their physical identities across the complete readback.
    for relative_path, expected_stamp in stamps.items():
        maximum = COLLECTION_VOLUME_LIMIT if relative_path.startswith(native_root + "/") else MAX_FILE
        require(capture(root / relative_path, maximum, mode=expected_files[relative_path])[1] == expected_stamp,
                "owned physical identity changed during readback: " + relative_path)
    require(_inventory(root) == (files, directories), "owned path inventory changed during readback")
    require(capture(root / MANIFEST_NAME, 1048576, mode=0o400) == (raw, manifest_stamp),
            "owned manifest changed during complete verification")
    return {"manifest": pin(raw), "source_head": expected_head, "source_count": len(rows),
            "native_members": len(value["members"]), "owned_file_count": len(files),
            "full_owned_tree_verified": True, "native_source_verified_by_this_call": False,
            "owned_rebuild_qualified": False, "whole_native_delivery_qualified": False,
            "production_activated": False, "physical_identity_sha256": sha256(json_bytes(stamps)).hexdigest()}


def rebuild_arguments(root, expected_sha256, *, expected_head, output):
    """Return a verified owned-input command, without executing that command."""
    verify(root, expected_sha256, expected_head=expected_head)
    root, output = Path(root).absolute(), Path(output).absolute()
    require(".." not in output.parts and len(str(output).encode()) <= 4095
            and not any(p.is_symlink() for p in (output, *output.parents))
            and not output.exists() and output != root and root not in output.parents
            and output not in root.parents, "rebuild output must be new and separate from owned inputs")
    manifest_raw = capture(root / MANIFEST_NAME, 1048576, mode=0o400)[0]
    require(pin(manifest_raw)["sha256"] == expected_sha256, "owned manifest changed after verification")
    value = read_json(manifest_raw)
    return [str(root / value["native_root"] / "hia-release-build"),
            "--output", str(output), "--compiler", str(root / CONTROL_PATHS["compiler"]),
            "--cold-report", str(root / CONTROL_PATHS["cold"]),
            "--source", str(root / value["source_root"]), "--timeout-seconds", "1800"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    prepare_parser = commands.add_parser("prepare")
    for name in ("chain", "construction", "output", "evidence"):
        prepare_parser.add_argument("--" + name, type=Path, required=True)
    prepare_parser.add_argument("--chain-sha256", required=True)
    prepare_parser.add_argument("--construction-sha256", required=True)
    prepare_parser.add_argument("--expected-head", required=True)
    for name in ("verify", "arguments"):
        child = commands.add_parser(name)
        child.add_argument("--installed", type=Path, required=True)
        child.add_argument("--manifest-sha256", required=True)
        child.add_argument("--expected-head", required=True)
        if name == "arguments":
            child.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "prepare":
        result = prepare(args.chain, args.chain_sha256, args.construction, args.construction_sha256,
                         expected_head=args.expected_head, output=args.output, evidence=args.evidence)
    elif args.command == "verify":
        result = verify(args.installed, args.manifest_sha256, expected_head=args.expected_head)
    else:
        result = {"argv": rebuild_arguments(args.installed, args.manifest_sha256,
                                             expected_head=args.expected_head, output=args.output),
                  "executed": False, "owned_rebuild_qualified": False}
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

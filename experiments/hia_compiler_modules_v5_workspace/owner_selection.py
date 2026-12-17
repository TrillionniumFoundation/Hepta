"""Exact historical four-owner bytes, copied into fresh explicit workspace custody.

This reader does not compile or execute. The fixed archive is an observation,
not a cold qualification or an all-input refinement proof. Copies do not
restore the old process or inode identities.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import stat
import zipfile

ARCHIVE_BYTES = 13235503
ARCHIVE_SHA256 = "d543527385a6eb7c66ef46402e6826d289157cebd528918933df6a2990337123"
PREFIX = "passed-r2/native/"
REPORT_SHA256 = "b135dc4fc731167eb51e5e7e157269e3d2b9013c0a09acfcb915faa81c0ab7d4"
EXPERIMENT_SHA256 = "23aa9a03a281d707b733de53bed6d81e4e9371214a999859c4f5ddfd53640a0e"
OWNER_SHA256 = "4a9ec7009747ad5bb2229f2691a520de96ce45973b3f5a32e676c4b41823f921"
PRODUCER_SHA256 = "93e5935307c5fcd08ba3d1714867982e0f35d3f460e0050d59fd42430d9a8c8f"
SCHEMA = "hepta.audit.explicit-workspace-owner-copy.v1"
ROLES = {
    "graph": (
        "examples/hia_bootstrap/core_module_graph.hepta",
        "35b7a42093ea22ab67ec27c5109646cf90de21ac83209920286c4a191a549452",
        "b0c888d84dacf24ca391ec6dc36fcdf2e21005476fa3f570aa8c8edce62150b8", 88396),
    "frontend": (
        "experiments/hia_compiler_modules_v5/sources/compiler_module_v5_frontend.hepta",
        "e0fb4d5ce3358da4c9c247cb08cb095f8e1856af262756cfe6fc06303f018963",
        "25f3d60cf04822aa4ac0d395f94c91ac4ebb8a74c265409a8fd8f844f0e060c9", 264224),
    "object": (
        "experiments/hia_compiler_modules_v5/sources/compiler_module_v5.hepta",
        "3664028477f8f99f4f8852d20138038fb869806424de14944074eb442034c0c8",
        "52c2284c8db6f9c12cdd3394b9f254ed474c4aa1c8bdc9d32727256cd7da2775", 444583),
    "linker": (
        "experiments/hia_compiler_modules_v5/sources/compiler_module_v5_linker.hepta",
        "60f35b56c240f73c99957ad7bfad8b10b067b0c7cf0e34ce646f5332f67b7d16",
        "e2cddff198a4bbf3ef294e168a6c7e0fb3bb17991a78f54fadd41d02acb5582f", 150697),
}
MEMBERS = tuple(["native-result.json", "experiment.json", "owner.json", "f0.native.elf"]
                + [role + suffix for role in ROLES
                   for suffix in (".source.hepta", ".rebuilt.image.bin")])


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def signature(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid,
            info.st_nlink, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


@dataclass(frozen=True)
class FrozenFile:
    path: Path
    raw: bytes
    identity: tuple

    def recheck(self):
        require(capture_file(self.path, len(self.raw)) == self, "retained file changed: " + str(self.path))


def capture_file(path, maximum):
    require(type(path) is Path or isinstance(path, Path), "ordinary explicit path required")
    require(path.is_absolute() and path.resolve(strict=True) == path, "ordinary absolute path required")
    # A pathname can become a FIFO before open; reject its type without waiting
    # for a writer. O_NONBLOCK does not change ordinary regular-file reads.
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        before = os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                and before.st_uid in (0, os.geteuid()) and not before.st_mode & 0o022
                and 0 <= before.st_size <= maximum, "bounded regular file custody required")
        parts, length = [], 0
        while True:
            data = os.read(fd, min(65536, maximum + 1 - length))
            if not data:
                break
            parts.append(data)
            length += len(data)
            require(length <= maximum, "file exceeds explicit byte bound")
        raw = b"".join(parts)
        require(len(raw) == before.st_size
                and signature(os.fstat(fd)) == signature(before)
                and signature(path.lstat()) == signature(before), "file changed during capture")
        return FrozenFile(path, raw, signature(before))
    finally:
        os.close(fd)


def require_cleanup(owner):
    cleanup = owner.get("cleanup")
    require(owner.get("status") == "OWNED_PROCESS_COMPLETED"
            and type(owner.get("returncode")) is int and owner["returncode"] == 0
            and owner.get("timed_out") is False and owner.get("exit_observed_before_deadline") is True
            and owner.get("qualification_seconds") == 20 and owner.get("cleanup_seconds") == 3
            and type(cleanup) is dict and cleanup.get("complete") is True
            and cleanup.get("observed_echild") is True and cleanup.get("leader_reaped") is True
            and cleanup.get("remaining_direct_children") == [] and cleanup.get("errors") == []
            and owner.get("event_overflow") is False, "original owned cleanup is incomplete")


def validate_historical_files(files):
    require(set(files) == set(MEMBERS), "exact historical owner copy member set required")
    require(digest(files["native-result.json"]) == REPORT_SHA256
            and digest(files["experiment.json"]) == EXPERIMENT_SHA256
            and digest(files["owner.json"]) == OWNER_SHA256
            and digest(files["f0.native.elf"]) == PRODUCER_SHA256, "historical observation identity differs")
    report = json.loads(files["native-result.json"])
    experiment = json.loads(files["experiment.json"])
    owner = json.loads(files["owner.json"])
    require_cleanup(owner)
    require(experiment["status"] == "PASS" and experiment["owner"]["receipt_sha256"] == OWNER_SHA256,
            "historical owner report binding differs")
    require(canonical({key: value for key, value in experiment["owner"].items()
                       if key not in ("receipt_sha256", "supervisor_returncode")}) == canonical(owner)
            and type(experiment["owner"]["supervisor_returncode"]) is int
            and experiment["owner"]["supervisor_returncode"] == 0, "historical supervisor receipt differs")
    require(report["status"] == "LINKED_COMPILER_REBUILT_ALL_NATIVE_OWNERS_AND_FULL_COMPILER_PASS"
            and report["native_calls"] == 24 and report["retained_inputs_unchanged"] is True
            and report["full_cold_qualification_passed"] is False
            and report["production_activated"] is False and report["all_input_refinement_proved"] is False
            and len(report["source_pins"]) == 45, "historical owner reproduction scope differs")
    require([row["role"] for row in report["components"]] == list(ROLES), "four exact owner roles required")
    for index, (role, (_path, source_sha, image_sha, image_bytes)) in enumerate(ROLES.items()):
        source, image = files[role + ".source.hepta"], files[role + ".rebuilt.image.bin"]
        row, observation = report["components"][index], report["observations"][index]
        require(digest(source) == source_sha and digest(image) == image_sha and len(image) == image_bytes,
                "fixed owner source or image differs: " + role)
        require(row["source_sha256"] == source_sha and row["image_sha256"] == image_sha
                and row["image_bytes"] == image_bytes and row["native_observation_index"] == index
                and row["producer_image_sha256"] == PRODUCER_SHA256
                and row["original_owner"]["image_sha256"] == image_sha
                and row["original_owner"]["source_sha256"] == source_sha
                and row["release_qualified"] is False
                and row["equal_original_seed_produced_owner_bytes"] is True,
                "historical produced owner metadata differs")
        require(type(observation["C_status"]) is int and observation["C_status"] == 0
                and type(observation["core_u32"]) is int and observation["core_u32"] == image_bytes
                and observation["ABI"] == "three-logical-16-byte-slots-and-result"
                and observation["source_sha256"] == source_sha
                and observation["image_sha256"] == PRODUCER_SHA256
                and all(observation[key] is True for key in (
                    "source_unchanged", "slots_unchanged", "guards_unchanged",
                    "actual_backings_disjoint", "Core_result_zero_extended_u32")),
                "historical native owner result binding differs")
    return report


def prepare_owner_copy(archive_path, destination):
    """Admit the complete old ZIP, then create only the closed selected files."""
    captured = capture_file(archive_path, ARCHIVE_BYTES)
    require(len(captured.raw) == ARCHIVE_BYTES and digest(captured.raw) == ARCHIVE_SHA256,
            "complete exact R2 reproduction archive required")
    with zipfile.ZipFile(io.BytesIO(captured.raw)) as archive:
        infos = archive.infolist()
        require(len(infos) == 195 and len({row.filename for row in infos}) == 195
                and sum(row.file_size for row in infos) <= 256 << 20
                and archive.testzip() is None, "original archive inventory or CRC differs")
        files = {}
        for name in MEMBERS:
            info = archive.getinfo(PREFIX + name)
            require(not info.is_dir() and not info.flag_bits & 1 and 0 < info.file_size <= 1 << 20,
                    "fixed owner copy member exceeds bound")
            files[name] = archive.read(info)
        report = validate_historical_files(files)
        # Verify each image is the actual ordered output of its retained old
        # call. This is copied historical evidence, not a fresh execution.
        for index, role in enumerate(ROLES):
            observation = report["observations"][index]
            storage = observation["output_storage"]
            require(storage == "owned-cfg-rebuild-" + role + "-output.bin",
                    "historical output storage name differs")
            actual = archive.read(PREFIX + storage)
            length = observation["core_u32"]
            require(len(actual) == (1 << 20) + 32 and actual[:16] == b"\xa7" * 16
                    and actual[-16:] == b"\x7a" * 16
                    and digest(actual[16:-16]) == observation["output_sha256"]
                    and actual[16:16 + length] == files[role + ".rebuilt.image.bin"]
                    and actual[16 + length:-16] == b"\xa5" * ((1 << 20) - length),
                    "historical produced owner bytes differ from original guarded output")
    captured.recheck()
    destination.mkdir(parents=True, mode=0o700, exist_ok=False)
    for name, data in files.items():
        with (destination / name).open("xb") as stream:
            stream.write(data)
        (destination / name).chmod(0o600)
    manifest = {
        "schema": SCHEMA, "archive_bytes": ARCHIVE_BYTES, "archive_sha256": ARCHIVE_SHA256,
        "original_observation_sha256": REPORT_SHA256,
        "file_pins": {name: {"bytes": len(data), "sha256": digest(data)} for name, data in files.items()},
        "copied_bytes_restore_original_process_or_inode_custody": False,
        "historical_guarded_outputs_checked": True, "native_code_executed": False,
        "full_cold_qualification_passed": False}
    with (destination / "owner-copy.json").open("xb") as stream:
        stream.write(canonical(manifest))
    (destination / "owner-copy.json").chmod(0o600)
    return digest(canonical(manifest))


def capture_owner_copy(folder, expected_sha256, repository):
    info = folder.lstat()
    require(folder.is_absolute() and folder.resolve(strict=True) == folder
            and stat.S_ISDIR(info.st_mode) and info.st_uid == os.geteuid()
            and not info.st_mode & 0o077, "private ordinary owner-copy directory required")
    manifest_file = capture_file(folder / "owner-copy.json", 65536)
    require(digest(manifest_file.raw) == expected_sha256, "selected owner copy digest differs")
    manifest = json.loads(manifest_file.raw)
    if manifest.get("schema") == "hepta.audit.explicit-workspace-source-built-owner-copy.v1":
        from .owner_build import capture_owner_copy as capture_source_built_copy
        return capture_source_built_copy(folder, manifest_file, repository)
    require(set(manifest) == {"schema", "archive_bytes", "archive_sha256", "original_observation_sha256",
                "file_pins", "copied_bytes_restore_original_process_or_inode_custody",
                "historical_guarded_outputs_checked", "native_code_executed", "full_cold_qualification_passed"}
            and manifest["schema"] == SCHEMA and manifest["archive_bytes"] == ARCHIVE_BYTES
            and manifest["archive_sha256"] == ARCHIVE_SHA256
            and manifest["original_observation_sha256"] == REPORT_SHA256
            and manifest["copied_bytes_restore_original_process_or_inode_custody"] is False
            and manifest["historical_guarded_outputs_checked"] is True
            and manifest["native_code_executed"] is False
            and manifest["full_cold_qualification_passed"] is False
            and set(manifest["file_pins"]) == set(MEMBERS), "owner-copy scope or member set differs")
    require({path.name for path in folder.iterdir()} == {*MEMBERS, "owner-copy.json"},
            "owner-copy directory has unexpected entries")
    captures = [manifest_file]
    files = {}
    for name in MEMBERS:
        item = capture_file(folder / name, 1 << 20)
        require(canonical(manifest["file_pins"][name]) == canonical({"bytes": len(item.raw), "sha256": digest(item.raw)}),
                "copied historical owner member differs")
        captures.append(item)
        files[name] = item.raw
    validate_historical_files(files)
    for role, (path, source_sha, _image_sha, _size) in ROLES.items():
        current = capture_file(repository / path, 1 << 20)
        require(digest(current.raw) == source_sha and current.raw == files[role + ".source.hepta"],
                "current HIA owner source differs from the original image source")
        captures.append(current)
    return tuple((role, files[role + ".rebuilt.image.bin"]) for role in ROLES), tuple(captures)

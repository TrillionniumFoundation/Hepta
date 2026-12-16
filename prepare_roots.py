#!/usr/bin/env python3
"""Prepare exactly seven pinned original NDU input files; execute no product.

The public checkout is an already supplied data directory. This reader performs
no network, Git command, subprocess, import from a checkout, or root invocation.
It validates the five fixed public bodies by complete SHA-256 and Git blob ID;
it does not independently attest the checkout's HEAD. The immutable public
custody commit is a content locator, not a qualification carried into this run.
"""

import argparse
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import stat
import sys
import time
import zipfile
import zlib


CUSTODY_COMMIT = "4b934c1e400d4e7561d0cff6ba1c7bb64623843b"
PREFIX = ("docs/audit/evidence/current-core-native-pipeline-38b4/"
          "private-header1919-v1/fresh-same-head-originals-v1/")
CI_ROOTS = Path("/home/runner/work/_temp/hia-current-emit64-ndu-38b4-v1/roots")
ARCHIVE = {
    "bytes": 9719587,
    "git_blob": "d07e538e7b7241fce2a5911678af10631e4f760f",
    "sha256": "deda38b41346a0eb7c5e73d3ac8a0954dbba267612a8aa3f46139cffb02e5dbb",
}
MANIFEST = {
    "bytes": 111359,
    "git_blob": "33f77532d3f37f1a2efcef8aea7ff0176056c92e",
    "sha256": "50efd19779963a76c56ddf6adb386989bcf793fe75ec23b3708388f4ab1e5f4e",
}
PARTS = (
    {"path": PREFIX + "artifact/part-000.bin", "bytes": 3145728,
     "git_blob": "34c33bfd5daaf14c200aa7cd079e20c4cf7d4152",
     "sha256": "d4325e2d02bc0b6dd5e95ffa4868942317a7a2475b79654f52c4d651a792a8e8"},
    {"path": PREFIX + "artifact/part-001.bin", "bytes": 3145728,
     "git_blob": "69028e54a86185c1186146f4a16c1445f7ff312b",
     "sha256": "ad90f9402c685a285046bb7ce4f8bc943f270e77b5a889217f3d43c478ce2617"},
    {"path": PREFIX + "artifact/part-002.bin", "bytes": 3145728,
     "git_blob": "09328d5007c67d51e4ed4863809d2a055fbd19fd",
     "sha256": "f11466473fc4e8b203a828e50b5520874f3b4a2aad6ac22d4c0b2fdf46f36ee8"},
    {"path": PREFIX + "artifact/part-003.bin", "bytes": 282403,
     "git_blob": "30b51c4bb9fba8efd89e4a9317644328047b2fe9",
     "sha256": "602b6d87a283500df7ffa23a5ad02a5ffce30065610ea2cb6877f5b309c52784"},
)
ROOTS = (
    {"name": "hia-seed-assembly", "bytes": 2253647,
     "git_blob": "d158dc426261df61635677f0a862cd93c7cf0fc6",
     "sha256": "671a968198e651e79e87a17a1ca3cf2fddcfaaf37572666479b9057ff670968c"},
    {"name": "hia-seed-projector", "bytes": 418284,
     "git_blob": "bb7477ab9733433b89bcb825346544abdb82e0a0",
     "sha256": "bded06c364aa15811da6f3d005b31e06342df6261705db636692d73f41e37369"},
    {"name": "hia-seed-backend", "bytes": 150975,
     "git_blob": "c48a3608c635c4e4054f6495df3e954cc4024844",
     "sha256": "d7d02d3dcd889c18e95645857df2b36871319ed11734df2ab4d9a8f42a1b66fb"},
    {"name": "hia-seed-filter-pack", "bytes": 14373,
     "git_blob": "f6a53305dc9ff5e92cd183f23d06155104973ee8",
     "sha256": "bd9f7c5d09a044737c549f860a581bb44e9d5e007fd9dd1ce15524cafff918f0"},
    {"name": "hia-cold-qualification-driver", "bytes": 515477,
     "git_blob": "cc578fbf18fc32649b19ac9b2c5d1d6c08fe83ba",
     "sha256": "a741e4a0bc27f7f5bd4820080913f80a999957e4fa51b49df1655c26977693de"},
    {"name": "hia-independent-subprocess", "bytes": 155730,
     "git_blob": "c6628c3cb45c245c02cfe3d529142cfed7f2c71b",
     "sha256": "85d1e1a6b05351a4bc35ec210b69fa86d32ea7f63dfb629c477d93af606ee99b"},
    {"name": "hia-cold-process-owner", "bytes": 169691,
     "git_blob": "b5ee5bc2f9dd4d70ed3ce430d23f5d4511170d4c",
     "sha256": "c1afe45376530e8a59b40164b85ee54a129d158fccf33fc45d0f7f91818d49c6"},
)
RECEIPT_PATHS = ("inputs/original-roots/original-roots.json",
                 "inputs/root-transport-locators.json")
STAMP_FIELDS = ("dev", "ino", "size", "mode", "nlink", "uid", "gid",
                "mtime_ns", "ctime_ns")


def require(condition, message):
    if not condition:
        raise ValueError("seven-root data preparation: " + message)


def pin(raw):
    require(type(raw) is bytes, "immutable complete bytes required")
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def expected_pin(value):
    return {key: value[key] for key in ("bytes", "sha256", "git_blob")}


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()


def stamp(info):
    return {name: getattr(info, "st_" + name) for name in STAMP_FIELDS}


def absolute_unaliased(path):
    path = Path(path).absolute()
    require(".." not in path.parts, "parent traversal in physical path")
    require(all(not part.is_symlink() for part in (path, *path.parents)),
            "symlink in physical path: " + str(path))
    return path


def ordinary_read(path, expected=None, mode=None):
    path = absolute_unaliased(path)
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1,
            "ordinary unaliased file required: " + str(path))
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        require(stamp(os.fstat(fd)) == stamp(before), "opened object differs: " + str(path))
        chunks = []
        while True:
            chunk = os.read(fd, 1024 * 1024)
            if not chunk:
                break
            chunks.append(chunk)
        raw = b"".join(chunks)
        require(stamp(os.fstat(fd)) == stamp(before), "opened input changed: " + str(path))
    finally:
        os.close(fd)
    after = path.lstat()
    require(stamp(before) == stamp(after), "physical input changed: " + str(path))
    actual = pin(raw)
    require(len(raw) == after.st_size, "incomplete physical read: " + str(path))
    if expected is not None:
        require(actual == expected_pin(expected), "complete input pin differs: " + str(path))
    if mode is not None:
        require(stat.S_IMODE(after.st_mode) == mode, "input mode differs: " + str(path))
    return raw, {"path": str(path), **actual, "physical": stamp(after)}


def write_exclusive(path, raw, mode):
    path = absolute_unaliased(path)
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    try:
        view = memoryview(raw)
        while view:
            count = os.write(fd, view)
            require(count > 0, "incomplete write: " + str(path))
            view = view[count:]
        os.fsync(fd)
        os.fchmod(fd, mode)
    finally:
        os.close(fd)
    return ordinary_read(path, pin(raw), mode)[1]


def receipt(root_directory):
    return canonical({
        "schema": "hepta.hia.native-cold-bootstrap-inputs.v1",
        "historical_qualification_reused": False,
        "bootstrap": [{"name": row["name"], "bytes": row["bytes"],
                       "sha256": row["sha256"], "path": str(root_directory / row["name"])}
                      for row in ROOTS],
    })


def verify_archive(archive_raw, manifest_raw):
    require(pin(archive_raw) == ARCHIVE and pin(manifest_raw) == MANIFEST,
            "fixed archive/manifest identity differs")
    manifest = json.loads(manifest_raw)
    require(manifest["schema"] == "hepta.actions.original-artifact-inventory.v1"
            and manifest["artifact"] == ARCHIVE
            and manifest["source_head"] == "352d4edc034859c31fc18eb33c47b36e7d79ee65"
            and manifest["run_id"] == 49846639333 and manifest["run_attempt"] == 1
            and manifest["job_id"] == 153594356112
            and manifest["artifact_id"] == 17022368576,
            "fixed historical data custody differs")
    member_rows = manifest["members"]
    require(type(member_rows) is list and len(member_rows) == 333,
            "complete manifest inventory differs")
    table = {row["path"]: row for row in member_rows}
    require(len(table) == 333 and sum(row["bytes"] for row in member_rows) == 47911927,
            "manifest duplicate or complete expanded byte count differs")
    selected_names = {"inputs/original-roots/" + row["name"] for row in ROOTS}
    retained, verified = {}, []
    with zipfile.ZipFile(io.BytesIO(archive_raw)) as archive:
        infos = archive.infolist()
        require(len(infos) == 333 and len({info.filename for info in infos}) == 333
                and {info.filename for info in infos} == set(table),
                "complete archive/manifest path inventory differs")
        for info in infos:
            name = info.filename
            relative = PurePosixPath(name)
            require(not relative.is_absolute() and relative.as_posix() == name
                    and ".." not in relative.parts and "\\" not in name
                    and not info.is_dir(), "unsupported archive member path")
            row = table[name]
            mode = info.external_attr >> 16
            require(info.create_system == 3 and mode == row["mode"]
                    and stat.S_ISREG(mode) and stat.S_IMODE(mode) in (0o400, 0o500, 0o600, 0o644)
                    and info.compress_type == zipfile.ZIP_DEFLATED and info.flag_bits == 8
                    and info.file_size == row["bytes"]
                    and info.compress_size == row["compressed_bytes"] and info.CRC == row["crc32"],
                    "archive metadata/CRC/mode differs: " + name)
            raw = archive.read(info)
            require(pin(raw) == expected_pin(row) and zlib.crc32(raw) == row["crc32"],
                    "complete member bytes/CRC differ: " + name)
            verified.append({"path": name, **pin(raw), "crc32": info.CRC,
                             "compressed_bytes": info.compress_size, "mode": mode})
            if name in selected_names or name in RECEIPT_PATHS:
                retained[name] = raw
    require(set(retained) == selected_names | set(RECEIPT_PATHS), "selected original inventory differs")
    ordered = [{key: row[key] for key in ("name", "bytes", "sha256")} for row in ROOTS]
    original_receipts = []
    for name in RECEIPT_PATHS:
        raw = retained[name]
        old = json.loads(raw)
        require(canonical(old) == raw and set(old) == {"schema", "bootstrap", "historical_qualification_reused"}
                and old["schema"] == "hepta.hia.native-cold-bootstrap-inputs.v1"
                and old["historical_qualification_reused"] is False
                and [{key: row[key] for key in ("name", "bytes", "sha256")}
                     for row in old["bootstrap"]] == ordered
                and all(set(row) == {"name", "bytes", "sha256", "path"}
                        and PurePosixPath(row["path"]).is_absolute()
                        and PurePosixPath(row["path"]).name == row["name"]
                        for row in old["bootstrap"]), "original receipt order/content differs: " + name)
        original_receipts.append({"member": name, **pin(raw), "old_paths_dereferenced": False})
    roots = []
    current_differences = []
    for row in ROOTS:
        name = "inputs/original-roots/" + row["name"]
        require(pin(retained[name]) == expected_pin(row) and table[name]["mode"] == 0o100500,
                "fixed original root content/mode differs: " + name)
        roots.append((row, retained[name]))
        current_name = "fresh-preseed/current-bootstrap/" + row["name"]
        if expected_pin(table[current_name]) != expected_pin(row):
            current_differences.append(current_name)
    require(current_differences == ["fresh-preseed/current-bootstrap/hia-cold-qualification-driver",
                                    "fresh-preseed/current-bootstrap/hia-cold-process-owner"],
            "known two nonselected current-bootstrap differences changed")
    return roots, sorted(verified, key=lambda row: row["path"]), original_receipts, current_differences


def prepare(args):
    started = time.monotonic_ns()
    inputs_before = {}

    def take(path, expected=None):
        raw, row = ordinary_read(path, expected)
        require(row["path"] not in inputs_before, "duplicate current input path")
        inputs_before[row["path"]] = row
        return raw

    take(Path(__file__))
    if args.public_checkout is not None:
        require(args.archive is None and args.manifest is None,
                "public-checkout and local-archive input modes are exclusive")
        checkout = absolute_unaliased(args.public_checkout)
        require(checkout.is_dir(), "public checkout data directory absent")
        manifest_raw = take(checkout / (PREFIX + "ARTIFACT_MANIFEST.json"), MANIFEST)
        archive_raw = b"".join(take(checkout / row["path"], row) for row in PARTS)
        source_mode = "FIXED_PUBLIC_CONTENT_DIRECTORY"
    else:
        require(args.archive is not None and args.manifest is not None,
                "local archive requires the same fixed complete manifest")
        manifest_raw = take(args.manifest, MANIFEST)
        archive_raw = take(args.archive, ARCHIVE)
        source_mode = "FIXED_LOCAL_ARCHIVE_AND_MANIFEST"
    roots, members, old_receipts, current_differences = verify_archive(archive_raw, manifest_raw)
    output = absolute_unaliased(args.output)
    require(output.parent.is_dir(), "fresh output parent must already exist")
    require(not output.exists(), "output must be a fresh exclusive directory")
    output.mkdir(mode=0o700, exist_ok=False)
    (output / "roots").mkdir(mode=0o700)
    (output / "ci").mkdir(mode=0o700)
    outputs_before = {}
    for row, raw in roots:
        actual = write_exclusive(output / "roots" / row["name"], raw, 0o500)
        outputs_before[actual["path"]] = actual
    local_receipt = receipt(output / "roots")
    ci_receipt = receipt(CI_ROOTS)
    for path, raw in ((output / "root-transport-locators.json", local_receipt),
                      (output / "ci" / "root-transport-locators.json", ci_receipt)):
        actual = write_exclusive(path, raw, 0o400)
        outputs_before[actual["path"]] = actual
    declaration = {
        "schema": "hepta.hia.emit64-ndu-root-ci-locator-declaration.v1",
        "scope": "DETERMINISTIC_INPUT_DECLARATION_ONLY",
        "declared_root_directory": str(CI_ROOTS), "declared_receipt": pin(ci_receipt),
        "physical_ci_roots_observed": False,
        "ci_consumer_must_ordinary_read_new_receipt_and_all_seven_roots": True,
        "ci_consumer_requires_root_mode": "0500",
        "historical_qualification_reused": False, "product_execution": False,
        "native_calls": 0, "network_calls": 0,
        "roots_and_reader_external_to_product_constructor": True,
        "product_owned_file_boundary_changed": False,
        "product_budgets_unchanged_seconds": {"component": 180, "call": 120,
                                               "flat_observation": 20, "seed_call": 30},
    }
    actual = write_exclusive(output / "ci" / "DECLARATION.json", canonical(declaration), 0o400)
    outputs_before[actual["path"]] = actual
    inputs_after = {name: ordinary_read(name)[1] for name in inputs_before}
    outputs_after = {name: ordinary_read(name)[1] for name in outputs_before}
    require(inputs_before == inputs_after, "complete current explicit input graph changed")
    require(outputs_before == outputs_after, "complete prepared root/receipt physical readback differs")
    require(sorted(path.name for path in (output / "roots").iterdir())
            == sorted(row["name"] for row in ROOTS), "prepared roots have unexpected entries")
    report = {
        "schema": "hepta.hia.emit64-ndu-seven-root-data-preparation.v1",
        "passed": True, "scope": "DATA_PREPARATION_ONLY", "input_mode": source_mode,
        "custody_commit_content_locator": CUSTODY_COMMIT,
        "checkout_head_independently_attested": False,
        "archive": ARCHIVE, "manifest": MANIFEST,
        "manifest_public_path": PREFIX + "ARTIFACT_MANIFEST.json", "public_parts": PARTS,
        "all_archive_members_verified": members, "member_count": len(members),
        "member_bytes": sum(row["bytes"] for row in members),
        "original_receipt_order_sources": old_receipts,
        "selected_root_member_prefix": "inputs/original-roots/",
        "current_bootstrap_selected": False,
        "nonselected_current_bootstrap_differences": current_differences,
        "ordered_roots": list(ROOTS), "prepared_root_count": len(roots),
        "prepared_root_bytes": sum(row["bytes"] for row in ROOTS),
        "actual_local_receipt": {"path": str(output / "root-transport-locators.json"),
                                 **pin(local_receipt)},
        "ci_receipt_declaration": declaration,
        "ci_declaration_file": str(output / "ci" / "root-transport-locators.json"),
        "explicit_file_inputs_before": inputs_before, "explicit_file_inputs_after": inputs_after,
        "prepared_outputs_before": outputs_before, "prepared_outputs_after": outputs_after,
        "physical_fields": list(STAMP_FIELDS), "complete_input_readback_unchanged": True,
        "complete_prepared_output_readback_unchanged": True,
        "standard_library_or_interpreter_qualification_claimed": False,
        "root_execution": False, "native_calls": 0, "network_calls": 0, "subprocess_calls": 0,
        "historical_61_calls_reused": False, "historical_ndu_qualification_reused": False,
        "whole_cold_qualified": False, "whole_native_release_qualified": False,
        "installed_release_qualified": False, "worker_qualified": False,
        "budgets_unchanged_seconds": {"component": 180, "call": 120,
                                       "flat_observation": 20, "seed_call": 30},
        "elapsed_ns_before_report_write": time.monotonic_ns() - started,
    }
    report_path = output / "PREPARE_READBACK.json"
    report_row = write_exclusive(report_path, canonical(report), 0o400)
    print(json.dumps({"passed": True, "scope": report["scope"],
                      "report": report_row, "local_receipt": report["actual_local_receipt"],
                      "ci_receipt": pin(ci_receipt), "prepared_roots": len(roots),
                      "native_calls": 0, "network_calls": 0}, sort_keys=True))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--public-checkout", type=Path)
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    prepare(parser.parse_args())


if __name__ == "__main__":
    main()

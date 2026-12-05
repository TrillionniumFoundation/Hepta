"""Bind a bounded signature envelope to the exact historical 47441 iOS image.

This is a file-byte comparison, not a code-signature verifier.  It neither
executes images nor invokes codesign, provisioning, installation or a device.
The sole accepted original is the actual unsigned file in evidence 682764b.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import PurePosixPath
import re
import stat
import struct
import time

PROFILE = "hepta.hia.ios-47441-signature-envelope-file-binding.v1"
ORIGINAL_COMMIT = "47441a6d4ebc3f06cdc049c10afafbb0d45a59ca"
ORIGINAL_EVIDENCE = "682764b4a1ea5457a7591bb29da9bd1119b593e6"
ORIGINAL_BYTES = 170368
ORIGINAL_SHA256 = "47be07a1852fed3037999ea3f8630aa20b689d75e5cc1fa5a201fb34501ad88c"
ORIGINAL_ARCHIVE_SHA256 = "ccc228847ceed8c57fc0e7bc79d7f54b53c6f1dba774f3550c1c7539d81b07e6"
ORIGINAL_ARCHIVE_GIT_BLOB = "2da0178f63c747a2dc78798513b8413fdeeef239"
ORIGINAL_HEADER = (0xfeedfacf, 0x100000c, 0, 2, 22, 3376, 2097285, 0)
LINKEDIT_COMMAND = 2640
NEW_COMMAND = 3408
LINKEDIT_FILE_OFFSET = 147456
LINKEDIT_FILE_BYTES = 22912
LINKEDIT_VM_BYTES = 32768
SEGMENT_ALIGNMENT = 16384
HIA_FILE_OFFSET = 16384
HIA_BYTES = 40472
HIA_SHA256 = "f49ee0b31e2b798e8a62cd17fde611d7df53246605e7050884d5c0cd7ceb0b38"
MAX_SIGNATURE_BYTES = 4 << 20
MAX_CANDIDATE_BYTES = ORIGINAL_BYTES + MAX_SIGNATURE_BYTES + 15
READ_SECONDS = 15
STAMP_FIELDS = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid",
                "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns")
IDENTITY_FIELDS = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid")
UNPROVED = ("code_signature_validated", "provisioning_validated",
            "entitlements_validated", "app_bundle_closure_validated",
            "signed_ios_application", "physical_device_execution",
            "native_ios_execution", "actual_mapped_bytes_proved",
            "lan_recovery_qualified", "whole_backend_qualified",
            "whole_runtime_qualified")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(value):
    require(type(value) is str and re.fullmatch(r"[0-9a-f]{64}", value) is not None
            and value != "0" * 64, "explicit lowercase nonzero SHA256 required")
    return value


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def inspect_envelope(original, candidate, expected_candidate_sha256):
    """Return only byte-binding evidence for this one fixed unsigned artifact.

    A neutral byte string in the signature slot can satisfy this comparison.
    No returned field grants signature, bundle, device or execution authority.
    """
    require(type(original) is bytes and len(original) == ORIGINAL_BYTES
            and sha256(original).hexdigest() == ORIGINAL_SHA256,
            "exact original unsigned 47441 file required")
    require(type(candidate) is bytes
            and ORIGINAL_BYTES < len(candidate) <= MAX_CANDIDATE_BYTES,
            "bounded extended candidate bytes required")
    require(sha256(candidate).hexdigest() == digest(expected_candidate_sha256),
            "complete candidate SHA256 differs")
    require(struct.unpack_from("<8I", original) == ORIGINAL_HEADER,
            "frozen original header differs")
    original_segment = struct.unpack_from("<II16sQQQQiiII", original, LINKEDIT_COMMAND)
    require(original_segment == (0x19, 72, b"__LINKEDIT\0\0\0\0\0\0",
                                 4295147520, LINKEDIT_VM_BYTES,
                                 LINKEDIT_FILE_OFFSET, LINKEDIT_FILE_BYTES, 1, 1, 0, 0)
            and LINKEDIT_FILE_OFFSET + LINKEDIT_FILE_BYTES == ORIGINAL_BYTES,
            "frozen terminal read-only LINKEDIT segment differs")
    require(original[NEW_COMMAND:NEW_COMMAND + 16] == b"\0" * 16
            and NEW_COMMAND + 16 < HIA_FILE_OFFSET,
            "frozen command padding differs")
    require(sha256(original[HIA_FILE_OFFSET:HIA_FILE_OFFSET + HIA_BYTES]).hexdigest()
            == HIA_SHA256, "complete original HIA atom differs")

    header = struct.unpack_from("<8I", candidate)
    expected_header = list(ORIGINAL_HEADER)
    expected_header[4] += 1
    expected_header[5] += 16
    require(header == tuple(expected_header), "only one appended signature command is allowed")
    kind, size, data_offset, data_bytes = struct.unpack_from("<4I", candidate, NEW_COMMAND)
    require((kind, size) == (0x1d, 16), "one final LC_CODE_SIGNATURE command required")
    require(data_offset == (ORIGINAL_BYTES + 15) // 16 * 16
            and 1 <= data_bytes <= MAX_SIGNATURE_BYTES
            and data_offset + data_bytes == len(candidate),
            "signature slot must be the bounded aligned exact suffix")
    require(candidate[ORIGINAL_BYTES:data_offset] == b"\0" * (data_offset - ORIGINAL_BYTES),
            "signature alignment padding must be zero")

    new_file_bytes = len(candidate) - LINKEDIT_FILE_OFFSET
    new_vm_bytes = (LINKEDIT_VM_BYTES if new_file_bytes <= LINKEDIT_VM_BYTES
                    else (new_file_bytes + SEGMENT_ALIGNMENT - 1) // SEGMENT_ALIGNMENT * SEGMENT_ALIGNMENT)
    require(struct.unpack_from("<Q", candidate, LINKEDIT_COMMAND + 48)[0] == new_file_bytes,
            "LINKEDIT file size must end at the exact signature suffix")
    require(struct.unpack_from("<Q", candidate, LINKEDIT_COMMAND + 32)[0] == new_vm_bytes,
            "LINKEDIT memory size must preserve or minimally round the original extent")

    # Restore only the four declared metadata ranges.  All other old bytes,
    # including all commands, symbols, host code/data and the HIA atom, must
    # compare exactly.  No relocation, address, protection or UUID can change.
    normalized = bytearray(candidate[:ORIGINAL_BYTES])
    allowed_ranges = ((16, 24), (LINKEDIT_COMMAND + 32, LINKEDIT_COMMAND + 40),
                      (LINKEDIT_COMMAND + 48, LINKEDIT_COMMAND + 56),
                      (NEW_COMMAND, NEW_COMMAND + 16))
    for start, end in allowed_ranges:
        normalized[start:end] = original[start:end]
    require(bytes(normalized) == original,
            "candidate changed original bytes outside the exact signature envelope")
    require(candidate[HIA_FILE_OFFSET:HIA_FILE_OFFSET + HIA_BYTES]
            == original[HIA_FILE_OFFSET:HIA_FILE_OFFSET + HIA_BYTES],
            "candidate HIA atom differs")
    return {
        "schema": PROFILE, "status": "file-bytes-bound-signature-unverified",
        "original_commit": ORIGINAL_COMMIT, "original_evidence_commit": ORIGINAL_EVIDENCE,
        "original_archive_git_blob": ORIGINAL_ARCHIVE_GIT_BLOB,
        "original_archive_sha256": ORIGINAL_ARCHIVE_SHA256,
        "original": pin(original), "candidate": pin(candidate),
        "signature_slot": {"command_offset": NEW_COMMAND, "data_offset": data_offset,
                           **pin(candidate[data_offset:]), "opaque_bytes_only": True},
        "metadata_ranges": [
            {"start": start, "end": end,
             "original_hex": original[start:end].hex(),
             "candidate_hex": candidate[start:end].hex()}
            for start, end in allowed_ranges
        ],
        "whole_original_file_bytes_compared": ORIGINAL_BYTES,
        "whole_original_file_equal_after_exact_projection": True,
        "hia_atom": {"file_offset": HIA_FILE_OFFSET, "bytes": HIA_BYTES,
                     "sha256": HIA_SHA256, "same_original_13_bl_fixups": True},
        "images_executed": 0, "codesign_invocations": 0,
        "independent_apple_signature_validation_required": True,
        **{name: False for name in UNPROVED},
    }


def _stamp(st):
    return {name: getattr(st, name) for name in STAMP_FIELDS}


def _identity(st):
    return {name: getattr(st, name) for name in IDENTITY_FIELDS}


def _deadline(deadline_ns):
    require(type(deadline_ns) is int and deadline_ns > 0, "integer read deadline required")
    require(time.monotonic_ns() < deadline_ns, "read-only observation deadline expired")


def _close_all(fds):
    error = None
    for fd in reversed(fds):
        try:
            os.close(fd)
        except OSError as exc:
            if error is None:
                error = exc
    if error is not None:
        raise error


def _open_path(path, deadline_ns):
    """Open from / using no-follow directory descriptors; caller owns all FDs."""
    require(type(path) is str and path.startswith("/") and "\0" not in path
            and str(PurePosixPath(path)) == path
            and all(part not in ("", ".", "..") for part in path.split("/")[1:]),
            "canonical absolute ordinary-file path required")
    fds = []
    try:
        _deadline(deadline_ns)
        flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
        fds.append(os.open("/", flags))
        identities = [_identity(os.fstat(fds[-1]))]
        parts = path.split("/")[1:]
        for part in parts[:-1]:
            _deadline(deadline_ns)
            before = os.stat(part, dir_fd=fds[-1], follow_symlinks=False)
            require(stat.S_ISDIR(before.st_mode), "path ancestor is not an ordinary directory")
            child = os.open(part, flags, dir_fd=fds[-1])
            fds.append(child)
            require(_identity(os.fstat(child)) == _identity(before), "ancestor replaced while opening")
            identities.append(_identity(before))
        parent_stamp = _stamp(os.fstat(fds[-1]))
        before = os.stat(parts[-1], dir_fd=fds[-1], follow_symlinks=False)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                and not stat.S_IMODE(before.st_mode) & 0o022,
                "single-link non-writable-by-others regular file required")
        file_fd = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK,
                          dir_fd=fds[-1])
        fds.append(file_fd)
        require(_stamp(os.fstat(file_fd)) == _stamp(before), "file replaced while opening")
        return fds, identities, parent_stamp, _stamp(before)
    except BaseException:
        _close_all(fds)
        raise


def capture_file(path, expected_sha256, max_bytes, deadline_ns):
    """Capture complete pinned bytes and re-open the original physical path."""
    digest(expected_sha256)
    require(type(max_bytes) is int and 0 < max_bytes <= MAX_CANDIDATE_BYTES,
            "bounded integer read size required")
    fds, identities, parent_stamp, before = _open_path(path, deadline_ns)
    reopened = []
    try:
        require(0 < before["st_size"] <= max_bytes, "ordinary file exceeds fixed read bound")
        chunks, total = [], 0
        while True:
            _deadline(deadline_ns)
            part = os.read(fds[-1], min(65536, max_bytes + 1 - total))
            if not part:
                break
            total += len(part)
            require(total <= max_bytes, "file grew beyond fixed read bound")
            chunks.append(part)
        raw = b"".join(chunks)
        require(len(raw) == before["st_size"] and sha256(raw).hexdigest() == expected_sha256,
                "complete file bytes or SHA256 differs")
        require(_stamp(os.fstat(fds[-1])) == before, "file changed during complete read")
        require([_identity(os.fstat(fd)) for fd in fds[:-1]] == identities
                and _stamp(os.fstat(fds[-2])) == parent_stamp,
                "original path changed during complete read")
        reopened, again_ids, again_parent, again_file = _open_path(path, deadline_ns)
        require(again_ids == identities and again_parent == parent_stamp and again_file == before,
                "original path no longer selects the captured file")
        _deadline(deadline_ns)
        return raw, {"path": path, **pin(raw), "physical": before,
                     "ancestor_identities": identities, "parent_physical": parent_stamp}
    finally:
        _close_all(fds + reopened)


def observe_files(original_path, candidate_path, expected_candidate_sha256):
    """One bounded read-only observation; it grants no future path authority."""
    start = time.monotonic_ns()
    deadline_ns = start + READ_SECONDS * 1_000_000_000
    original, original_before = capture_file(original_path, ORIGINAL_SHA256, ORIGINAL_BYTES, deadline_ns)
    candidate, candidate_before = capture_file(candidate_path, expected_candidate_sha256,
                                                MAX_CANDIDATE_BYTES, deadline_ns)
    report = inspect_envelope(original, candidate, expected_candidate_sha256)
    candidate_after_raw, candidate_after = capture_file(candidate_path, expected_candidate_sha256,
                                                         MAX_CANDIDATE_BYTES, deadline_ns)
    original_after_raw, original_after = capture_file(original_path, ORIGINAL_SHA256, ORIGINAL_BYTES,
                                                      deadline_ns)
    require(candidate_after_raw == candidate and candidate_after == candidate_before
            and original_after_raw == original and original_after == original_before,
            "captured files changed across the complete observation")
    end = time.monotonic_ns()
    require(start <= end < deadline_ns, "complete read-only observation exceeded its deadline")
    report["physical_readback"] = {
        "original": original_after, "candidate": candidate_after,
        "both_files_read_completely_twice": True, "all_capture_descriptors_closed": True,
        "lifetime_or_future_path_authority": False,
    }
    report["read_only_interval"] = {"start_ns": start, "end_ns": end,
                                     "deadline_ns": deadline_ns, "budget_seconds": READ_SECONDS}
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--original", required=True)
    parser.add_argument("--candidate", required=True)
    parser.add_argument("--candidate-sha256", required=True)
    args = parser.parse_args(argv)
    report = observe_files(args.original, args.candidate, args.candidate_sha256)
    print(json.dumps(report, sort_keys=True, separators=(",", ":"), allow_nan=False))


if __name__ == "__main__":
    main()

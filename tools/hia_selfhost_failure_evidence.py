"""Bounded diagnosis of a stopped cold qualification, never qualification.

The normal cold command already keeps its explicitly named output directory.
This helper preserves the observations that a unittest temporary directory
would otherwise discard. It reads only after the existing owner has confirmed
cleanup and ECHILD; it neither runs children nor accepts a late result.
"""
from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import stat

from tools.qualify_hia_selfhost import QUALIFICATION_FAMILIES, PHASE_REFERENCE_FILES

EVIDENCE_ENV = "HIA_SELFHOST_COLD_FAILURE_EVIDENCE"
SCHEMA = "hepta.hia.cold-failure-evidence.v1"
INDEX_BYTES = 65536
FILE_BYTES = 1 << 20
REFERENCE_BYTES = 4 << 20
TOTAL_BYTES = 24 << 20
LOG_BYTES = 4096
SUMMARY_BYTES = 1 << 20


def _identity(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid,
            info.st_nlink, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def _ordinary_path(path):
    if any(item.is_symlink() for item in (path, *path.parents)):
        raise ValueError("cold failure evidence does not follow symbolic links")


def _snapshot(path, maximum, budget, *, tail=False):
    """Capture a bounded slice from one held ordinary file and check it again."""
    path = Path(path).absolute()
    row = {"source": str(path), "maximum_bytes": maximum}
    descriptor = None
    try:
        _ordinary_path(path)
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
        before = os.fstat(descriptor)
        if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1
                or before.st_uid != os.getuid()):
            raise ValueError("cold failure evidence requires owned ordinary files")
        count = min(before.st_size, maximum, budget["remaining"])
        # Charge before reading, including a subsequently rejected changed file.
        budget["remaining"] -= count
        offset = before.st_size - count if tail else 0
        os.lseek(descriptor, offset, os.SEEK_SET)
        chunks, remaining = [], count
        while remaining:
            chunk = os.read(descriptor, min(65536, remaining))
            if not chunk:
                raise ValueError("cold failure evidence became shorter while reading")
            chunks.append(chunk)
            remaining -= len(chunk)
        if (_identity(before) != _identity(os.fstat(descriptor))
                or _identity(before) != _identity(path.lstat())):
            raise ValueError("cold failure evidence changed while reading")
        data = b"".join(chunks)
        complete = offset == 0 and len(data) == before.st_size
        row.update(state="captured", source_bytes=before.st_size,
                   captured_bytes=len(data), slice_offset=offset,
                   complete_file=complete, truncated=not complete,
                   captured_sha256=sha256(data).hexdigest())
        if complete:
            row["source_sha256"] = row["captured_sha256"]
        return row, data
    except FileNotFoundError:
        row.update(state="missing", complete_file=False)
    except (OSError, ValueError) as error:
        row.update(state="unavailable", complete_file=False,
                   error_type=type(error).__name__, error=str(error)[:512])
    finally:
        if descriptor is not None:
            os.close(descriptor)
    return row, None


def _document(row, data):
    if data is None or not row.get("complete_file"):
        return None
    try:
        value = json.loads(data)
        if type(value) is dict:
            return value
        row["json_error"] = "JSON object required"
    except (ValueError, UnicodeError, RecursionError) as error:
        row["json_error"] = type(error).__name__
    return None


def _fields(document, names):
    """Only compact recorded scalars; do not invent missing observations."""
    if document is None:
        return None
    result = {}
    for name in names:
        if name not in document:
            continue
        value = document[name]
        if value is None or type(value) in (bool, int):
            result[name] = value
        elif type(value) is str:
            result[name] = value[:512]
            if len(value) > 512:
                result[name + "_truncated"] = True
    return result


def _persist(destination, report, captured):
    destination = Path(destination)
    if not destination.is_absolute() or ".." in destination.parts:
        raise ValueError("cold failure evidence destination must be absolute")
    _ordinary_path(destination)
    # Exclusively create the requested directory. Existing output is untouched,
    # including incomplete evidence left by an earlier failed write.
    destination.mkdir(mode=0o700, parents=False, exist_ok=False)
    for relative, data in captured.items():
        path = destination / "artifacts" / relative
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(data)
    raw = (json.dumps(report, indent=2, sort_keys=True) + "\n").encode()
    if len(raw) > SUMMARY_BYTES:
        raise ValueError("cold failure evidence summary capacity")
    descriptor = os.open(destination / "SUMMARY.json",
                         os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(descriptor, "wb") as stream:
        stream.write(raw)
    return {"state": "retained", "directory": str(destination),
            "summary_sha256": sha256(raw).hexdigest(),
            "summary_bytes": len(raw), "captured_files": len(captured)}


def cold_failure_evidence(output, result, *, destination=None):
    """Keep the existing failed outcome and only retain actually present bytes.

    No source paths are taken from a phase-index entry or a child report. The
    closed qualification inventory determines every candidate filename. With
    no explicit destination, compact observations remain in the assertion log.
    """
    if result.get("status") == "COLD_SELFHOST_REPLAY_PASS":
        return result["checks"]
    report = {key: result.get(key) for key in
              ("status", "checks", "returncode", "wall_elapsed_ns", "process_owner")}
    report.update(schema=SCHEMA, qualification_authority=False,
                  copied_files_preserve_original_physical_custody=False)
    owner = result.get("process_owner") or {}
    cleanup = owner.get("cleanup") or {}
    if not (cleanup.get("complete") is True and cleanup.get("observed_echild") is True
            and cleanup.get("leader_reaped") is True
            and cleanup.get("remaining_direct_children") == []
            and cleanup.get("errors") == []):
        report["capture_state"] = "not_read_without_confirmed_owned_cleanup_and_ECHILD"
        return report
    output = Path(output).absolute()
    directory = output.with_suffix(".cold")
    report.update(capture_state="observed_after_owned_cleanup",
                  limits={"phase_index_bytes": INDEX_BYTES, "ordinary_file_bytes": FILE_BYTES,
                          "reference_worker_bytes": REFERENCE_BYTES,
                          "total_captured_bytes": TOTAL_BYTES, "log_tail_bytes": LOG_BYTES,
                          "summary_bytes": SUMMARY_BYTES,
                          "fixed_candidate_files": 15 + 4 * len(QUALIFICATION_FAMILIES) + len(PHASE_REFERENCE_FILES)})
    budget, captured, inventory = {"remaining": TOTAL_BYTES}, {}, {}

    def take(relative, *, maximum=FILE_BYTES, tail=False, source=None):
        row, data = _snapshot(directory / relative if source is None else source,
                              maximum, budget, tail=tail)
        inventory[relative] = row
        if data is not None:
            saved = relative + (".slice" if not row["complete_file"] else "")
            captured[saved] = data
            row["saved_relative_path"] = "artifacts/" + saved
        return None if relative.endswith(".log") else _document(row, data)

    # Preserve the entire bounded index first, before optional large records.
    index = take("qualification.evidence/phase-index.json", maximum=INDEX_BYTES)
    report["phase_index_document"] = index
    take("outer-result.json", source=output)
    take("process-owner.json")
    take("process-owner.json.request.json")
    take("request.json")
    report["log_tails"] = {}
    for name in ("stdout.log", "stderr.log"):
        take(name, maximum=LOG_BYTES, tail=True)
        saved = inventory[name].get("saved_relative_path")
        if saved is not None:
            report["log_tails"][name] = captured[saved.removeprefix("artifacts/")].decode("utf-8", "replace")
    phases = []
    for family in QUALIFICATION_FAMILIES:
        for label in ("original", "modified"):
            stem = "qualification.evidence/phase-" + family + "-" + label
            request = take(stem + ".request.json", maximum=INDEX_BYTES)
            process = take(stem + ".process.json", maximum=INDEX_BYTES)
            phases.append({"family": family, "compiler_label": label,
                           "request_document_available": request is not None,
                           "recorded_worker": _fields(process, (
                               "schema", "family", "compiler_label", "returncode", "worker_pid",
                               "started_monotonic_ns", "completed_monotonic_ns", "wall_elapsed_ns",
                               "archive_requested_monotonic_ns", "archive_slot_acquired_monotonic_ns",
                               "archive_started_monotonic_ns", "archive_completed_monotonic_ns",
                               "report_sha256")),
                           "native_transport_profile": _fields(
                               process.get("native_transport_profile") if isinstance(process, dict)
                                   and isinstance(process.get("native_transport_profile"), dict) else None,
                               ("schema", "calls", "returned", "nonzero_returncode", "timeouts",
                                "exceptions", "stdin_bytes_offered", "stdout_bytes_observed",
                                "stderr_bytes_observed", "executable_bytes_offered", "transport_wall_ns",
                                "child_user_ns", "child_system_ns", "all_phase_family_child_user_ns",
                                "all_phase_family_child_system_ns"))})
    report["phase_observations"] = phases
    # Preserve small seed/generation identities before the large reference
    # payloads. The observed fixed inventory includes reference files >3 MiB.
    generations = []
    for label in ("B0", "B1", "B2", "B3", "M1", "M2", "M3"):
        document = take("qualification.evidence/" + label + ".receipt.json")
        generations.append({"generation": label, "recorded_identity": _fields(document, (
            "status", "source_sha256", "artifact_sha256", "produced_sha256", "image_sha256",
            "produced_bytes", "wall_elapsed_ns", "seed_only", "support_contract_sha256"))})
    report["generation_observations"] = generations
    references = []
    for family in (*PHASE_REFERENCE_FILES, "core"):
        document = take("qualification.evidence/reference-" + family + ".worker.json",
                        maximum=REFERENCE_BYTES)
        references.append({"family": family, "recorded_reference": _fields(document, (
            "schema", "family", "before_B0", "source_manifest_sha256", "reference_sha256",
            "worker_pid", "wall_elapsed_ns"))})
    report["reference_observations"] = references
    report["files"] = inventory
    report["captured_bytes"] = sum(len(data) for data in captured.values())
    report["read_budget_charged_bytes"] = TOTAL_BYTES - budget["remaining"]
    report["missing_or_truncated_are_not_results"] = True
    if destination is not None:
        try:
            destination = Path(destination).absolute() if Path(destination).is_absolute() else Path(destination)
            if destination.is_absolute() and (destination == output.parent
                    or output.parent in destination.parents):
                raise ValueError("cold failure evidence must outlive the temporary output directory")
            report["retention"] = _persist(destination, report, captured)
        except (OSError, ValueError) as error:
            report["retention"] = {"state": "failed", "error_type": type(error).__name__,
                                   "error": str(error)[:512]}
    else:
        report["retention"] = {"state": "assertion_diagnostic_only", "environment": EVIDENCE_ENV}
    return report

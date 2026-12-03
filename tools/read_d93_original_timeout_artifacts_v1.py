# Copyright 2026 Muvon Un Limited
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Completely reread two fixed original D93 timeout artifacts without running a gate."""
from pathlib import Path, PurePosixPath
import argparse, base64, gzip, hashlib, io, json, os, re, stat, sys, time
import urllib.error, urllib.parse, urllib.request, zipfile

REPOSITORY = "TrillionniumFoundation/Hepta"
RUN = 47078689422
HEAD = "93dc38752bc4300664d57aee58086a7c6d92fda8"
ARTIFACTS = (
    (15710928050, "slot", 9009216, "0460ed9d5b8bb658b75e40d4c402ea40e83a4d2770c07d236f6363053b0efca7"),
    (15716006316, "bootstrap", 136284454, "21dd66137ae904f25766a61b585c99bead32fd9b10f21012568a82105f6a31cf"),
)
LOGICAL_MAX = 16 << 30
ENCODED_MEMBER_MAX = 64 << 20
ENCODED_TOTAL_MAX = 128 << 20

def need(value, message):
    if not value:
        raise ValueError(message)

def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}

def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2, ensure_ascii=True) + "\n").encode()

def identity(value):
    return (value.st_dev, value.st_ino, value.st_mode, value.st_uid, value.st_gid,
            value.st_nlink, value.st_size, value.st_mtime_ns, value.st_ctime_ns)

def durable(path, raw):
    temporary = path.with_name(path.name + ".pending")
    with temporary.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    temporary.replace(path)
    directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)

class Budget:
    def __init__(self, seconds):
        self.start = time.monotonic()
        self.deadline = self.start + seconds

    def remaining(self):
        value = self.deadline - time.monotonic()
        need(value > 0, "original read-only 900-second owner budget exhausted")
        return value

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, message, headers, target):
        return None

def github_json(path, budget):
    request = urllib.request.Request(
        "https://api.github.com/repos/" + REPOSITORY + path,
        headers={"Authorization": "Bearer " + os.environ["GH_TOKEN"],
                 "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"})
    with urllib.request.urlopen(request, timeout=min(30, budget.remaining())) as response:
        raw = response.read(8 << 20)
        need(not response.read(1), "GitHub metadata exceeds bound")
    budget.remaining()
    return json.loads(raw)

def download(artifact_id, expected_size, expected_sha, destination, budget):
    request = urllib.request.Request(
        "https://api.github.com/repos/" + REPOSITORY + "/actions/artifacts/" + str(artifact_id) + "/zip",
        headers={"Authorization": "Bearer " + os.environ["GH_TOKEN"],
                 "Accept": "application/vnd.github+json"})
    try:
        urllib.request.build_opener(NoRedirect()).open(request, timeout=min(30, budget.remaining()))
    except urllib.error.HTTPError as error:
        need(error.code in (301, 302, 303, 307, 308), "artifact redirect request refused")
        location = error.headers.get("Location")
        error.close()
    else:
        raise ValueError("artifact did not return the expected separate signed redirect")
    parsed = urllib.parse.urlsplit(location or "")
    need(parsed.scheme == "https" and parsed.hostname and not parsed.username and not parsed.password,
         "non-HTTPS artifact redirect")
    sha = hashlib.sha256()
    total = 0
    # No GitHub credential is passed to the signed storage URL.
    with urllib.request.urlopen(location, timeout=min(30, budget.remaining())) as response:
        with destination.open("xb") as output:
            while True:
                budget.remaining()
                raw = response.read(1 << 20)
                if not raw:
                    break
                total += len(raw)
                need(total <= expected_size, "official ZIP grew past its fixed whole size")
                output.write(raw)
                sha.update(raw)
            output.flush()
            os.fsync(output.fileno())
    budget.remaining()
    need(total == expected_size and sha.hexdigest() == expected_sha, "official whole ZIP pin differs")

def safe_name(name):
    return (type(name) is str and bool(name) and not name.startswith("/") and "\\" not in name
            and "\0" not in name and all(part not in ("", ".", "..") for part in name.rstrip("/").split("/")))

def sha_stream(stream, budget):
    sha = hashlib.sha256()
    total = 0
    stream.seek(0)
    while True:
        budget.remaining()
        raw = stream.read(1 << 20)
        if not raw:
            break
        sha.update(raw)
        total += len(raw)
    budget.remaining()
    return {"bytes": total, "sha256": sha.hexdigest()}

def select_report(name, mode, is_directory):
    if is_directory or stat.S_IFMT(mode) not in (0, stat.S_IFREG):
        return False
    lower = name.lower()
    return (lower.endswith((".json", ".jsonl", ".log", ".trace", ".txt", ".stderr", ".stdout", ".out", ".err"))
            or PurePosixPath(lower).name in ("stdout", "stderr", "trace", "argv", "command", "process", "result"))

def scan_zip(path, expected, output, budget, *, member_max=ENCODED_MEMBER_MAX, total_max=ENCODED_TOTAL_MAX):
    need(not output.exists(), "readback output already exists")
    output.mkdir(mode=0o700)
    before_path = path.lstat()
    need(stat.S_ISREG(before_path.st_mode) and before_path.st_nlink == 1, "ZIP path is not a unique regular file")
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    rows = []
    small = {}
    selected = []
    logical = 0
    retained = 0
    refusal = []
    with os.fdopen(descriptor, "rb") as held:
        before = os.fstat(held.fileno())
        need(identity(before) == identity(before_path), "ZIP changed before same-FD read")
        need(sha_stream(held, budget) == expected, "complete same-FD ZIP identity differs")
        held.seek(0)
        with zipfile.ZipFile(held) as archive:
            entries = archive.infolist()
            names = [info.filename for info in entries]
            need(0 < len(entries) <= 300000 and len(names) == len(set(names)), "duplicate or excessive ZIP inventory")
            need(all(safe_name(name) for name in names), "unsafe original ZIP member path")
            durable(output / "central-inventory.json", encoded([
                {"path": info.filename, "bytes": info.file_size, "compressed_bytes": info.compress_size,
                 "crc32": info.CRC, "mode": info.external_attr >> 16, "compression": info.compress_type,
                 "flags": info.flag_bits} for info in entries]))
            for info in entries:
                budget.remaining()
                mode = info.external_attr >> 16
                choose = select_report(info.filename, mode, info.is_dir())
                raw_name = hashlib.sha256(info.filename.encode()).hexdigest() + ".gz"
                target = output / raw_name
                file = target.open("xb") if choose else None
                compressor = gzip.GzipFile(filename="", mode="wb", fileobj=file, mtime=0) if file else None
                sha = hashlib.sha256()
                count = 0
                capture = bytearray() if choose and info.file_size <= 65536 else None
                try:
                    with archive.open(info, "r") as member:
                        while True:
                            budget.remaining()
                            raw = member.read(65536)
                            if not raw:
                                break
                            sha.update(raw)
                            count += len(raw)
                            logical += len(raw)
                            need(count <= info.file_size and logical <= LOGICAL_MAX, "original logical payload bound exceeded")
                            if capture is not None:
                                capture.extend(raw)
                            if compressor is not None:
                                compressor.write(raw)
                                if file.tell() > member_max or retained + file.tell() > total_max:
                                    refusal.append({"path": info.filename, "reason": "complete report encoding bound"})
                                    compressor.close()
                                    compressor = None
                                    file.close()
                                    file = None
                    need(count == info.file_size, "complete original member size differs")
                finally:
                    if compressor is not None:
                        compressor.close()
                    if file is not None:
                        file.close()
                row = {"path": info.filename, "bytes": count, "sha256": sha.hexdigest(),
                       "crc32": info.CRC, "mode": mode, "directory": info.is_dir(),
                       "kind": "directory" if info.is_dir() else
                           ("regular" if stat.S_IFMT(mode) in (0, stat.S_IFREG) else "special-inert"),
                       "selected_report": choose}
                if choose and not any(x["path"] == info.filename for x in refusal):
                    encoded_size = target.stat().st_size
                    if encoded_size > member_max or retained + encoded_size > total_max:
                        refusal.append({"path": info.filename, "reason": "complete report final encoding bound"})
                    else:
                        digest = hashlib.sha256()
                        decoded = 0
                        with gzip.open(target, "rb") as retained_file:
                            while True:
                                budget.remaining()
                                raw = retained_file.read(65536)
                                if not raw:
                                    break
                                digest.update(raw)
                                decoded += len(raw)
                        need(decoded == count and digest.hexdigest() == row["sha256"], "full gzip roundtrip differs")
                        encoded_digest = hashlib.sha256()
                        with target.open("rb") as retained_file:
                            while True:
                                raw = retained_file.read(65536)
                                if not raw:
                                    break
                                budget.remaining()
                                encoded_digest.update(raw)
                        retained += encoded_size
                        item = {**row, "encoded_path": raw_name, "encoded_bytes": encoded_size,
                                "encoded_sha256": encoded_digest.hexdigest(), "complete_roundtrip_verified": True}
                        selected.append(item)
                        if capture is not None:
                            try:
                                text = bytes(capture).decode("utf-8")
                            except UnicodeDecodeError:
                                pass
                            else:
                                # Only a bounded complete-file subset is included in the small packet.
                                if sum(len(v["text"].encode()) for v in small.values()) + count <= 262144:
                                    small[info.filename] = {**row, "text": text}
                rows.append(row)
        need(sha_stream(held, budget) == expected, "same-FD ZIP bytes changed after all members")
        need(identity(before) == identity(os.fstat(held.fileno())) == identity(path.lstat()),
             "ZIP FD or named path changed after all reads")
    result = {"zip": expected, "member_count": len(rows), "logical_bytes": logical,
              "all_member_crc_sha256_readback": True, "same_fd_whole_zip_read_before_and_after": True,
              "all_special_members_inert": True, "extracted": False, "inventory": rows,
              "selected_reports": selected, "retained_encoded_bytes": retained,
              "report_export_refusals": refusal, "complete_report_export": not refusal,
              "complete_small_report_subset": small}
    durable(output / "all-member-readback.json", encoded(result))
    budget.remaining()
    need(not refusal, "original report encoding bound refused after complete member readback")
    return result

def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    os.umask(0o077)
    need(not args.output.exists(), "owned observer output already exists")
    args.output.mkdir(mode=0o700, parents=True)
    budget = Budget(900)
    report = {"schema": "hepta.d93.slot-bootstrap.original-artifact-readback.v1", "status": "HOLD",
              "run_id": RUN, "head": HEAD, "original_slot_budget_seconds": 1800,
              "original_bootstrap_budget_seconds": 1800, "observer_budget_seconds": 900,
              "original_gates_rerun": False, "original_failures_reclassified": False,
              "production_activated": False, "artifacts": []}
    try:
        run = github_json("/actions/runs/" + str(RUN), budget)
        need(run["id"] == RUN and run["head_sha"] == HEAD and run["status"] == "completed"
             and run["conclusion"] == "failure", "fixed original run identity or failure changed")
        metadata = github_json("/actions/runs/" + str(RUN) + "/artifacts?per_page=100", budget)
        need(metadata["total_count"] == len(metadata["artifacts"]), "official artifact list is incomplete")
        by_id = {row["id"]: row for row in metadata["artifacts"]}
        for artifact_id, label, size, sha in ARTIFACTS:
            meta = by_id[artifact_id]
            need(meta["workflow_run"]["id"] == RUN and meta["workflow_run"]["head_sha"] == HEAD
                 and meta["size_in_bytes"] == size and meta["digest"] == "sha256:" + sha
                 and meta["expired"] is False, "fixed official artifact identity differs")
            target = args.output / (label + ".original.zip")
            download(artifact_id, size, sha, target, budget)
            remaining_encoded = ENCODED_TOTAL_MAX - sum(row["retained_encoded_bytes"] for row in report["artifacts"])
            result = scan_zip(target, {"bytes": size, "sha256": sha}, args.output / label, budget,
                              total_max=remaining_encoded)
            report["artifacts"].append({"id": artifact_id, "label": label, "official_name": meta["name"],
                "zip": result["zip"], "member_count": result["member_count"],
                "logical_bytes": result["logical_bytes"], "selected_reports": result["selected_reports"],
                "retained_encoded_bytes": result["retained_encoded_bytes"],
                "all_member_crc_sha256_readback": True, "same_fd_whole_zip_read_before_and_after": True,
                "complete_report_export": result["complete_report_export"],
                "inventory_pin": pin((args.output / label / "all-member-readback.json").read_bytes()),
                "complete_small_report_subset": result["complete_small_report_subset"]})
        budget.remaining()
        report["status"] = "COMPLETE_ORIGINAL_FAILURE_ARTIFACT_READBACK"
    except BaseException as error:
        report["error"] = {"type": type(error).__name__, "message": str(error)}
        raise
    finally:
        report["seconds"] = time.monotonic() - budget.start
        raw = encoded(report)
        durable(args.output / "report.json", raw)
        if report["status"] == "COMPLETE_ORIGINAL_FAILURE_ARTIFACT_READBACK" and time.monotonic() >= budget.deadline:
            durable(args.output / "report-before-late-finalization.json", raw)
            report["status"] = "HOLD"
            report["error"] = {"type": "TimeoutError", "message": "final durable report exceeded original observer budget"}
            raw = encoded(report)
            durable(args.output / "report.json", raw)
        payload = base64.b64encode(raw).decode()
        count = (len(payload) + 15999) // 16000
        print("HIA_D93_TIMEOUT_PACKET " + json.dumps({**pin(raw), "parts": count}, sort_keys=True), flush=True)
        for index in range(count):
            print("HIA_D93_TIMEOUT_PART " + str(index) + " " + payload[index * 16000:(index + 1) * 16000], flush=True)
        print("HIA_D93_TIMEOUT_TERMINAL " + json.dumps({"status": report["status"], "report": pin(raw),
            "seconds": time.monotonic() - budget.start}, sort_keys=True), flush=True)
    if report["status"] == "COMPLETE_ORIGINAL_FAILURE_ARTIFACT_READBACK" and time.monotonic() >= budget.deadline:
        durable(args.output / "report-before-late-output.json", raw)
        report["status"] = "HOLD"
        report["error"] = {"type": "TimeoutError", "message": "final output exceeded original observer budget"}
        durable(args.output / "report.json", encoded(report))
        return 1
    budget.remaining()
    return 0 if report["status"] == "COMPLETE_ORIGINAL_FAILURE_ARTIFACT_READBACK" else 1

if __name__ == "__main__":
    raise SystemExit(main())

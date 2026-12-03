# Copyright 2026 Muvon Un Limited
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Read the fixed V1 diagnostic artifact; never run or reclassify an original gate."""
from pathlib import Path, PurePosixPath
import argparse, base64, collections, gzip, hashlib, importlib.util, json, os, re, stat, sys, time, zipfile

HELPER = Path(__file__).with_name("read_d93_original_timeout_artifacts_v1.py")
HELPER_SHA = "c47cf93a9d7949ff4b776348e054f2ebd9290c090afac32f4f9a60c5fdc950e5"
helper_raw = HELPER.read_bytes()
if hashlib.sha256(helper_raw).hexdigest() != HELPER_SHA:
    raise ValueError("frozen original readback helper differs")
spec = importlib.util.spec_from_file_location("d93_original_readback_frozen", HELPER)
m = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = m
exec(compile(helper_raw, str(HELPER), "exec"), m.__dict__)

RUN = 47104656209
HEAD = "95658396d197c6c8f3855f653917e350f9a69214"
ARTIFACT_ID = 15717711656
ZIP_PIN = {"bytes": 136200323, "sha256": "6ae86fbdc7fe2f715934ae9fed114a0585125cf28b3dfa4a4e67c7b5aff88550"}
PRIOR_PIN = {"bytes": 425195, "sha256": "72f161d711319b88542435334afb4ea1a36b45ee074a861b571b887e0d1b8ebb"}
ORIGINALS = {
    "slot": {"bytes": 9009216, "sha256": "0460ed9d5b8bb658b75e40d4c402ea40e83a4d2770c07d236f6363053b0efca7"},
    "bootstrap": {"bytes": 136284454, "sha256": "21dd66137ae904f25766a61b585c99bead32fd9b10f21012568a82105f6a31cf"},
}
METADATA = ("report.json", "slot/central-inventory.json", "slot/all-member-readback.json",
            "bootstrap/central-inventory.json", "bootstrap/all-member-readback.json")
TEXT_PACKET_MAX = 2 << 20
FOCUS_FILE_MAX = 2 << 20
FOCUS_TOTAL_MAX = 16 << 20

def strict_json(raw):
    def pairs(items):
        value = {}
        for key, item in items:
            m.need(key not in value, "duplicate JSON key")
            value[key] = item
        return value
    return json.loads(raw.decode("utf-8"), object_pairs_hook=pairs,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError("non-finite JSON number")))

def integer(value):
    return type(value) is int and value >= 0

def sha(value):
    return type(value) is str and re.fullmatch(r"[0-9a-f]{64}", value) is not None

def focus_report(label, row):
    name = PurePosixPath(row["path"]).name.lower()
    if row["bytes"] > FOCUS_FILE_MAX:
        return False
    if label == "bootstrap" and row["bytes"] <= 65536 and name.endswith(".json"):
        return True
    if name in ("report.json", "result.json", "process.json", "supervisor.json", "progress.jsonl",
                "plan.json", "planned.json", "summary.json", "argv.json", "command.json",
                "status.json", "state.json", "journal.jsonl"):
        return True
    if any(word in name for word in ("phase", "timing", "progress", "elapsed", "owner")):
        return name.endswith((".json", ".jsonl", ".log", ".trace", ".txt"))
    return label == "bootstrap" and row["bytes"] <= 262144 and name.endswith(
        (".log", ".trace", ".stderr", ".stdout", ".out", ".err", ".txt"))

def focus_priority(label, row):
    name = PurePosixPath(row["path"]).name
    if label == "slot" and "/derived7574-vm/" in row["path"] and name == "progress.jsonl":
        return (0, row["path"])
    if label == "bootstrap":
        return (1, row["bytes"], row["path"])
    return (2 if name in ("result.json", "supervisor.json") else 3, row["path"])

def progress_summary(raw):
    rows = []
    keys = collections.Counter()
    scalars = collections.defaultdict(collections.Counter)
    numeric = {}
    for line in raw.splitlines():
        m.need(line.strip(), "empty progress JSONL record")
        row = strict_json(line)
        m.need(type(row) is dict, "progress JSONL record is not an object")
        rows.append(row)
        keys.update(row.keys())
        for key, value in row.items():
            if key.lower() in ("phase", "status", "event", "backend", "group", "kind", "operation"):
                if type(value) in (str, int, float, bool) or value is None:
                    scalars[key][json.dumps(value, sort_keys=True)] += 1
            if type(value) in (int, float) and any(word in key.lower() for word in
                    ("time", "elapsed", "seconds", "duration", "index", "count", "case")):
                pair = numeric.setdefault(key, [value, value])
                pair[0] = min(pair[0], value)
                pair[1] = max(pair[1], value)
    return {"records": len(rows), "keys": dict(keys), "first": rows[:4], "last": rows[-16:],
            "scalar_counts": {key: dict(value) for key, value in scalars.items()},
            "numeric_min_max": numeric, "all_lines_strict_json_read": True}

def validate_receipt(label, raw, central_raw, expected_original):
    receipt = strict_json(raw)
    central = strict_json(central_raw)
    m.need(receipt["zip"] == expected_original, "original ZIP receipt pin differs")
    for field in ("all_member_crc_sha256_readback", "same_fd_whole_zip_read_before_and_after",
                  "all_special_members_inert"):
        m.need(receipt.get(field) is True, "original complete member readback receipt is not affirmative")
    m.need(receipt.get("extracted") is False, "original extraction contract differs")
    rows = receipt["inventory"]
    m.need(type(rows) is list and receipt["member_count"] == len(rows) == len(central),
           "original member cardinality differs")
    by_path = {}
    for row, entry in zip(rows, central):
        path = row["path"]
        m.need(m.safe_name(path) and path not in by_path, "original member namespace differs")
        m.need(integer(row["bytes"]) and sha(row["sha256"]) and integer(row["crc32"]) and
               integer(row["mode"]) and type(row["directory"]) is bool and
               type(row["selected_report"]) is bool, "original member full pin malformed")
        m.need(path == entry["path"] and row["bytes"] == entry["bytes"] and
               row["crc32"] == entry["crc32"] and row["mode"] == entry["mode"],
               "central and complete member inventories differ")
        by_path[path] = row
    m.need(sum(row["bytes"] for row in rows) == receipt["logical_bytes"] <= m.LOGICAL_MAX,
           "original complete logical count differs")
    accepted = {}
    for row in receipt["selected_reports"]:
        path = row["path"]
        m.need(path in by_path and path not in accepted and
               all(row.get(key) == value for key, value in by_path[path].items()),
               "selected report full original row differs")
        m.need(row["selected_report"] is True and row["kind"] == "regular" and row["directory"] is False,
               "special report cannot be followed")
        m.need(row["encoded_path"] == hashlib.sha256(path.encode()).hexdigest() + ".gz" and
               integer(row["encoded_bytes"]) and row["encoded_bytes"] <= m.ENCODED_MEMBER_MAX and
               sha(row["encoded_sha256"]) and row.get("complete_roundtrip_verified") is True,
               "selected gzip binding differs")
        accepted[path] = row
    refused = {}
    for row in receipt["report_export_refusals"]:
        path = row["path"]
        m.need(path in by_path and by_path[path]["selected_report"] is True and
               path not in refused and path not in accepted and row["reason"] in
               ("complete report encoding bound", "complete report final encoding bound"),
               "original encoding refusal binding differs")
        refused[path] = row
    m.need(set(accepted) | set(refused) == {row["path"] for row in rows if row["selected_report"]},
           "an original selected report was omitted")
    m.need(receipt["complete_report_export"] is (not refused), "original export conclusion differs")
    m.need(sum(row["encoded_bytes"] for row in accepted.values()) == receipt["retained_encoded_bytes"],
           "original retained encoded count differs")
    return receipt, accepted, refused

class EncodedReader:
    def __init__(self, stream, budget):
        self.stream, self.budget = stream, budget
        self.count = 0
        self.sha = hashlib.sha256()

    def read(self, amount=-1):
        self.budget.remaining()
        raw = self.stream.read(amount)
        self.count += len(raw)
        self.sha.update(raw)
        return raw

class ProgressScanner:
    """Summarize every JSONL record without retaining a large raw report."""
    def __init__(self):
        self.pending = bytearray()
        self.records = 0
        self.first = []
        self.last = collections.deque(maxlen=16)
        self.keys = collections.Counter()
        self.events = collections.Counter()
        self.minimum = self.maximum = None
        self.open_id = None
        self.sequence_errors = []
        self.completed = 0

    def record(self, raw):
        m.need(raw.strip(), "empty streamed progress record")
        row = strict_json(raw)
        m.need(type(row) is dict, "streamed progress record is not an object")
        self.records += 1
        self.keys.update(row.keys())
        if len(self.first) < 4:
            self.first.append(row)
        self.last.append(row)
        event, identity = row.get("event"), row.get("id")
        m.need(type(event) is str and type(identity) is str, "progress identity/event is not a string")
        self.events[event] += 1
        if event in ("start", "started"):
            if self.open_id is not None:
                self.sequence_errors.append({"record": self.records, "error": "overlapping-start"})
            self.open_id = identity
        elif event in ("stop", "stopped"):
            if self.open_id != identity:
                self.sequence_errors.append({"record": self.records, "error": "stop-identity-mismatch"})
            self.open_id = None
            self.completed += 1
        else:
            self.sequence_errors.append({"record": self.records, "error": "unknown-event"})
        ordinal = row.get("ordinal")
        if type(ordinal) is int:
            self.minimum = ordinal if self.minimum is None else min(self.minimum, ordinal)
            self.maximum = ordinal if self.maximum is None else max(self.maximum, ordinal)

    def feed(self, raw):
        self.pending.extend(raw)
        while True:
            end = self.pending.find(b"\n")
            if end < 0:
                break
            self.record(bytes(self.pending[:end]))
            del self.pending[:end + 1]
        m.need(len(self.pending) <= 1 << 20, "one progress JSONL record exceeds its bounded reader")

    def finish(self):
        if self.pending:
            self.record(bytes(self.pending))
            self.pending.clear()
        return {"records": self.records, "first": self.first, "last": list(self.last),
                "keys": dict(self.keys), "event_counts": dict(self.events),
                "ordinal_min": self.minimum, "ordinal_max": self.maximum,
                "completed_stop_records": self.completed, "last_started_without_stop": self.open_id,
                "sequence_errors": self.sequence_errors, "all_lines_strict_json_read": True,
                "no_timestamps_inferred": True}

def decode_report(archive, name, row, budget, capture, progress=None):
    digest = hashlib.sha256()
    count = 0
    pieces = bytearray() if capture else None
    with archive.open(name, "r") as member:
        encoded = EncodedReader(member, budget)
        with gzip.GzipFile(fileobj=encoded, mode="rb") as decoded:
            while True:
                budget.remaining()
                raw = decoded.read(65536)
                if not raw:
                    break
                count += len(raw)
                m.need(count <= row["bytes"], "decoded report exceeds its complete original bound")
                digest.update(raw)
                if progress is not None:
                    progress.feed(raw)
                if pieces is not None:
                    pieces.extend(raw)
        m.need(encoded.read(1) == b"", "gzip did not consume its complete encoded member")
        m.need(encoded.count == row["encoded_bytes"] and encoded.sha.hexdigest() == row["encoded_sha256"],
               "complete gzip encoded pin differs")
    m.need(count == row["bytes"] and digest.hexdigest() == row["sha256"],
           "complete original report raw pin differs")
    budget.remaining()
    return bytes(pieces) if pieces is not None else None

def scan_secondary(path, expected, output, budget, *, expected_prior=PRIOR_PIN, originals=ORIGINALS):
    m.need(not output.exists(), "secondary readback output already exists")
    output.mkdir(mode=0o700)
    before_path = path.lstat()
    m.need(stat.S_ISREG(before_path.st_mode) and before_path.st_nlink == 1,
           "secondary ZIP is not a unique regular file")
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    outer = []
    metadata = {}
    logical = 0
    with os.fdopen(descriptor, "rb") as held:
        before = os.fstat(held.fileno())
        m.need(m.identity(before) == m.identity(before_path), "secondary ZIP changed before held read")
        m.need(m.sha_stream(held, budget) == expected, "secondary whole ZIP pin differs")
        held.seek(0)
        with zipfile.ZipFile(held) as archive:
            infos = archive.infolist()
            names = [row.filename for row in infos]
            m.need(0 < len(names) <= 300000 and len(names) == len(set(names)) and
                   all(m.safe_name(name) for name in names), "secondary namespace is unsafe or ambiguous")
            for info in infos:
                budget.remaining()
                digest, count = hashlib.sha256(), 0
                capture = bytearray() if info.filename in METADATA else None
                mode = info.external_attr >> 16
                if capture is not None:
                    m.need(not info.is_dir() and stat.S_IFMT(mode) in (0, stat.S_IFREG) and
                           info.file_size <= m.ENCODED_MEMBER_MAX, "required metadata is not bounded regular data")
                with archive.open(info, "r") as member:
                    while True:
                        budget.remaining()
                        raw = member.read(65536)
                        if not raw:
                            break
                        count += len(raw)
                        logical += len(raw)
                        m.need(count <= info.file_size and logical <= m.LOGICAL_MAX,
                               "secondary complete logical bound exceeded")
                        digest.update(raw)
                        if capture is not None:
                            capture.extend(raw)
                m.need(count == info.file_size, "secondary complete member size differs")
                outer.append({"path": info.filename, "bytes": count, "sha256": digest.hexdigest(),
                              "crc32": info.CRC, "mode": mode, "directory": info.is_dir()})
                if capture is not None:
                    metadata[info.filename] = bytes(capture)
            m.need(sum(map(len, metadata.values())) <= m.ENCODED_TOTAL_MAX and set(metadata) == set(METADATA),
                   "complete secondary metadata set differs")
            m.durable(output / "complete-outer-inventory.json", m.encoded({
                "zip": expected, "member_count": len(outer), "logical_bytes": logical,
                "all_member_crc_sha256_readback": True, "inventory": outer, "extracted": False}))
            m.need(m.pin(metadata["report.json"]) == expected_prior, "original V1 HOLD report full pin differs")
            prior = strict_json(metadata["report.json"])
            m.need(prior["status"] == "HOLD" and prior["run_id"] == m.RUN and prior["head"] == m.HEAD and
                   prior.get("original_gates_rerun") is False and prior.get("original_failures_reclassified") is False and
                   prior["error"] == {"type": "ValueError", "message":
                       "original report encoding bound refused after complete member readback"},
                   "original V1 HOLD semantics differ")
            m.need(len(prior["artifacts"]) == 1 and prior["artifacts"][0]["label"] == "slot",
                   "original V1 completion boundary differs")
            outer_by_name = {row["path"]: row for row in outer}
            manifests = {}
            expected_regular = set(METADATA)
            retained = 0
            jobs = []
            for label in ("slot", "bootstrap"):
                receipt_raw = metadata[label + "/all-member-readback.json"]
                receipt, accepted, refused = validate_receipt(label, receipt_raw,
                    metadata[label + "/central-inventory.json"], originals[label])
                retained += receipt["retained_encoded_bytes"]
                m.need(retained <= m.ENCODED_TOTAL_MAX, "original shared encoded cap differs")
                if label == "slot":
                    bound = prior["artifacts"][0]
                    m.need(m.pin(receipt_raw) == bound["inventory_pin"] and
                           receipt["selected_reports"] == bound["selected_reports"] and
                           not refused, "complete original Slot receipt differs")
                else:
                    m.need(bool(refused) and receipt["complete_report_export"] is False,
                           "bootstrap original encoding refusal was lost")
                for row in receipt["inventory"]:
                    if row["selected_report"]:
                        expected_regular.add(label + "/" + hashlib.sha256(row["path"].encode()).hexdigest() + ".gz")
                for row in accepted.values():
                    name = label + "/" + row["encoded_path"]
                    m.need(name in outer_by_name, "accepted encoded report is missing")
                    entry = outer_by_name[name]
                    m.need(not entry["directory"] and stat.S_IFMT(entry["mode"]) in (0, stat.S_IFREG) and
                           entry["bytes"] == row["encoded_bytes"] and entry["sha256"] == row["encoded_sha256"],
                           "accepted encoded report full outer pin differs")
                    jobs.append((label, name, row))
                manifests[label] = {"receipt_pin": m.pin(receipt_raw), "original_zip": receipt["zip"],
                    "original_member_count": receipt["member_count"], "original_logical_bytes": receipt["logical_bytes"],
                    "original_readback_receipt_complete": True, "accepted_report_count": len(accepted),
                    "original_complete_report_export": receipt["complete_report_export"],
                    "original_report_export_refusals": list(refused.values()),
                    "original_retained_encoded_bytes": receipt["retained_encoded_bytes"],
                    "original_zip_independently_redownloaded_in_this_observer": False}
            actual_regular = {row["path"] for row in outer if not row["directory"] and
                              stat.S_IFMT(row["mode"]) in (0, stat.S_IFREG)}
            m.need(actual_regular == expected_regular, "secondary regular member exact set differs")
            m.need(all(stat.S_IFMT(row["mode"]) in (0, stat.S_IFREG, stat.S_IFDIR) for row in outer),
                   "secondary transport contains an unexpected special member")
            focus = []
            decoded_rows = []
            complete_bootstrap_progress = []
            focus_bytes = text_bytes = 0
            for label, name, row in sorted(jobs, key=lambda item: focus_priority(item[0], item[2])):
                capture = focus_report(label, row) and focus_bytes + row["bytes"] <= FOCUS_TOTAL_MAX
                progress = ProgressScanner() if label == "bootstrap" and row["path"].endswith("/progress.jsonl") else None
                raw = decode_report(archive, name, row, budget, capture, progress)
                if progress is not None:
                    complete_bootstrap_progress.append({"path": row["path"], "bytes": row["bytes"],
                        "sha256": row["sha256"], "summary": progress.finish()})
                decoded_rows.append({"label": label, "path": row["path"], "bytes": row["bytes"],
                    "sha256": row["sha256"], "encoded_path": name, "encoded_bytes": row["encoded_bytes"],
                    "encoded_sha256": row["encoded_sha256"]})
                if raw is None:
                    continue
                focus_bytes += len(raw)
                filename = label + "-" + hashlib.sha256(row["path"].encode()).hexdigest() + ".raw"
                m.durable(output / filename, raw)
                item = {"label": label, "path": row["path"], **m.pin(raw), "exported_raw": filename}
                if row["path"].endswith(".jsonl"):
                    item["progress"] = progress_summary(raw)
                elif row["path"].endswith(".json"):
                    strict_json(raw)
                    item["full_strict_json_read"] = True
                if text_bytes + len(raw) <= TEXT_PACKET_MAX:
                    item["text"] = raw.decode("utf-8")
                    text_bytes += len(raw)
                focus.append(item)
            for name, raw in metadata.items():
                m.durable(output / name.replace("/", "--"), raw)
        m.need(m.sha_stream(held, budget) == expected, "secondary whole ZIP changed after complete readback")
        m.need(m.identity(before) == m.identity(os.fstat(held.fileno())) == m.identity(path.lstat()),
               "secondary ZIP FD or named identity changed")
    budget.remaining()
    return {"secondary_zip": expected, "secondary_member_count": len(outer), "secondary_logical_bytes": logical,
        "all_outer_member_crc_sha256_readback": True, "same_fd_whole_zip_before_and_after": True,
        "extracted": False, "prior_hold_report": expected_prior,
        "prior_hold_report_error": prior["error"], "original_artifacts": manifests,
        "all_accepted_gzip_reports_independently_decoded": True,
        "accepted_gzip_report_count": len(decoded_rows), "decoded_reports": decoded_rows,
        "refused_report_prefixes_not_decoded": True, "complete_bootstrap_report_export": False,
        "metadata_pins": {name: m.pin(raw) for name, raw in metadata.items()},
        "focus_complete_raw_bytes": focus_bytes, "complete_text_packet_bytes": text_bytes, "focus": focus,
        "complete_bootstrap_progress": complete_bootstrap_progress}

def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    os.umask(0o077)
    m.need(not args.output.exists(), "owned secondary output already exists")
    args.output.mkdir(mode=0o700, parents=True)
    budget = m.Budget(900)
    report = {"schema": "hepta.d93.timeout-secondary-complete-readback.v1", "status": "HOLD",
              "observer_budget_seconds": 900, "prior_observer_run": RUN, "prior_observer_head": HEAD,
              "original_run": m.RUN, "original_head": m.HEAD, "original_slot_budget_seconds": 1800,
              "original_bootstrap_budget_seconds": 1800, "original_gates_rerun": False,
              "original_failures_reclassified": False, "production_activated": False}
    try:
        run = m.github_json("/actions/runs/" + str(RUN), budget)
        m.need(run["id"] == RUN and run["head_sha"] == HEAD and run["status"] == "completed" and
               run["conclusion"] == "failure", "prior observer terminal identity differs")
        listing = m.github_json("/actions/runs/" + str(RUN) + "/artifacts?per_page=100", budget)
        m.need(listing["total_count"] == len(listing["artifacts"]), "secondary artifact listing is incomplete")
        matches = [row for row in listing["artifacts"] if row["id"] == ARTIFACT_ID]
        m.need(len(matches) == 1, "fixed secondary artifact missing or duplicated")
        meta = matches[0]
        m.need(meta["workflow_run"]["id"] == RUN and meta["workflow_run"]["head_sha"] == HEAD and
               meta["size_in_bytes"] == ZIP_PIN["bytes"] and meta["digest"] == "sha256:" + ZIP_PIN["sha256"] and
               meta["expired"] is False, "fixed secondary official pin differs")
        path = args.output / "secondary.original.zip"
        m.download(ARTIFACT_ID, ZIP_PIN["bytes"], ZIP_PIN["sha256"], path, budget)
        report["readback"] = scan_secondary(path, ZIP_PIN, args.output / "readback", budget)
        budget.remaining()
        report["status"] = "COMPLETE_SECONDARY_READBACK_WITH_ORIGINAL_EXPORT_HOLD_PRESERVED"
    except BaseException as error:
        report["error"] = {"type": type(error).__name__, "message": str(error)}
    report["seconds"] = time.monotonic() - budget.start
    raw = m.encoded(report)
    m.durable(args.output / "report.json", raw)
    if time.monotonic() >= budget.deadline:
        m.durable(args.output / "report-before-late-finalization.json", raw)
        report["status"] = "HOLD"
        report["error"] = {"type": "TimeoutError", "message": "durable finalization exceeded original 900-second owner"}
        raw = m.encoded(report)
        m.durable(args.output / "report.json", raw)
    payload = base64.b64encode(raw).decode()
    count = (len(payload) + 15999) // 16000
    print("HIA_D93_SECONDARY_PACKET " + json.dumps({**m.pin(raw), "parts": count}, sort_keys=True), flush=True)
    for index in range(count):
        print("HIA_D93_SECONDARY_PART " + str(index) + " " + payload[index*16000:(index+1)*16000], flush=True)
    print("HIA_D93_SECONDARY_TERMINAL " + json.dumps({"status": report["status"], "report": m.pin(raw),
          "seconds": time.monotonic() - budget.start}, sort_keys=True), flush=True)
    if time.monotonic() >= budget.deadline:
        m.durable(args.output / "report-before-late-output.json", raw)
        report["status"] = "HOLD"
        report["error"] = {"type": "TimeoutError", "message": "flushed output exceeded original 900-second owner"}
        m.durable(args.output / "report.json", m.encoded(report))
        return 1
    return 0 if report["status"].startswith("COMPLETE_SECONDARY_") else 1

if __name__ == "__main__":
    raise SystemExit(main())

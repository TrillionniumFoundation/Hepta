"""Read the complete actual failed v3 prefix; no device or network dispatch.

The fixed report and whole file-domain commitment identify one completed FAIL.
Every original command, stream, frame, owner and physical identity is retained.
Reading it cannot extend its deadline or turn any old UNKNOWN into a result.
"""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path, PurePosixPath
import os
import stat
import time

FAILED_REPORT = {"bytes": 185385, "sha256": "c59be577e1680c63d384550fecf9d7a83ba99baa7f3e4e699a8e7b337ce82b38"}
FAILED_CONTENT_INDEX = {"bytes": 40539, "sha256": "6aaef5c4bc61d345f0af9bace3a08ceaab86e907d439c6c66b28737d9ef75eec"}
FAILED_FILE_COUNT, FAILED_TOTAL_BYTES = 283, 13373943
OWNER_JOB = "1a2470d81d0-e37d-10a33"
OWNER_REQUEST = {"bytes": 1454, "sha256": "ab62bff08d3d55df460acbc28d221a04faab32c124b7075a3db049737188c0d7"}
OWNER_DIGEST = "fa359a2ab46a417d2da0c43080e432fd95e353d1a447d22076280a103a19cff5"
PARENT_MANIFEST_SHA256 = "06f4c25aa578bf7e39622ea28221af2cb2b854484b169b3117e5cecb70e250b0"


class Capture:
    """Bounded full physical files and directory namespace; never a replay."""
    def __init__(self, parent, deadline):
        self.p, self.deadline = parent, deadline
        self.data, self.meta, self.dirs = {}, {}, {}

    def remaining(self):
        self.p.need(time.monotonic_ns() < self.deadline, "original retained-prefix read interval")

    def file(self, path, label):
        self.remaining()
        raw, row = self.p.read_file(path, 8 << 20)
        meta = {"original_path": str(path), **self.p.pin(raw), "physical": row["physical"]}
        self.remaining()
        if label in self.data:
            self.p.need(self.data[label] == raw and self.meta[label] == meta, "original prefix file identity")
        else:
            self.data[label], self.meta[label] = raw, meta
        self.p.need(len(self.data) <= 512 and sum(x["bytes"] for x in self.meta.values()) <= 32 << 20,
                    "complete bounded failed-prefix file domain")
        return raw

    def directory(self, path):
        self.remaining()
        first = path.lstat()
        self.p.need(stat.S_ISDIR(first.st_mode), "ordinary failed-prefix directory")
        names = sorted(os.listdir(path))
        self.p.need(len(names) <= 512 and self.p.stamp(first) == self.p.stamp(path.lstat()),
                    "stable complete failed-prefix directory")
        row = {"physical": self.p.stamp(first), "names": names}
        if str(path) in self.dirs:
            self.p.need(self.dirs[str(path)] == row, "original failed-prefix directory identity")
        self.dirs[str(path)] = row
        self.p.need(len(self.dirs) <= 128, "bounded original directory domain")
        return names

    def tree(self, root, label, depth=0):
        self.p.need(depth <= 8, "bounded original tree depth")
        for name in self.directory(root):
            self.p.need(PurePosixPath(name).name == name and name not in (".", ".."), "one path component")
            child = root / name
            mode = child.lstat().st_mode
            if stat.S_ISDIR(mode):
                self.tree(child, label + "/" + name, depth + 1)
            else:
                self.p.need(stat.S_ISREG(mode), "only ordinary original files")
                self.file(child, label + "/" + name)

    def check(self, deadline):
        started = time.monotonic_ns()
        previous = self.deadline
        self.deadline = min(deadline, started + 55_000_000_000)
        try:
            for label, row in tuple(self.meta.items()):
                self.file(Path(row["original_path"]), label)
            for name in tuple(self.dirs):
                self.directory(Path(name))
            self.remaining()
            return {"started_ns": started, "ended_ns": time.monotonic_ns(), "deadline_ns": self.deadline,
                    "files": len(self.data), "bytes": sum(len(x) for x in self.data.values()),
                    "old_deadline_renewed": False, "old_outcome_reclassified": False, "device_calls": 0}
        finally:
            self.deadline = previous


def read_three(parent, capture, report, lan, reader, built, originals):
    p = parent
    raw = capture.data["gate/new-lan-session-private.json"]
    session = p.document(raw, 8192)
    actual, unused = lan.load_session(Path(capture.meta["gate/new-lan-session-private.json"]["original_path"]))
    p.need(actual == session, "same complete original private session")
    commands = p.fixed_commands(built["declaration"])
    p.need(len(report["lan_exchanges"]) == 3, "exact completed failed-prefix LAN denominator")
    results = []
    for i, row in enumerate(report["lan_exchanges"]):
        command = commands[i]
        folder = "gate/lan/" + str(i).zfill(3) + "-" + command[0]
        q = p.document(capture.data[folder + "/report.json"], 8 << 20)
        p.need(row["sequence"] == i and row["command"] == command and
               row["report"] == p.pin(capture.data[folder + "/report.json"]) and
               row["path"] == str(Path(capture.meta[folder + "/report.json"]["original_path"]).parent) and
               q["sequence"] == i and q["command"] == command and q["session"] == session["session"] and
               q["client_connection_limit_seconds"] == 10, "complete original three-exchange identity/budget")
        payload = lan.request_payload(session, i, command)
        request = capture.data[folder + "/request.frame"]
        accepted = capture.data[folder + "/accepted.frame"]
        stream = capture.data[folder + "/response-stream.bin"]
        p.need(request == lan.request_frame(session, payload) and q["request"] == p.pin(payload) and
               q["request_frame"] == p.pin(request) and q["received_stream"] == p.pin(stream) and
               p.decode_reply(accepted, session, i, p.pin(payload)["sha256"]) == q["accepted"] and
               q["accepted"]["phase"] == "TRANSPORT_ACCEPTED", "complete original request/HMAC/acceptance")
        if i == 1:
            p.need(q["status"] == "PASS_DISCARDED_AFTER_AUTHENTICATED_ACCEPT" and
                   q["business_outcome"] == "UNKNOWN" and q["final_response_bytes_read"] == 0 and
                   stream == accepted and folder + "/result.frame" not in capture.data,
                   "original RST remains unknown and has no invented final frame")
        else:
            final = capture.data[folder + "/result.frame"]
            p.need(p.decode_reply(final, session, i, p.pin(payload)["sha256"]) == q["response"] and
                   q["response"]["phase"] == "RESULT" and stream == accepted + final and
                   q["stream_eof_observed"] is True and q["status"] == "PASS_AUTHENTICATED_LAN_EXCHANGE",
                   "whole original authenticated delivered result")
            if i == 0:
                p.ready(q["response"]["result"])
            else:
                first = built["declaration"]["requests"][0]
                retained, unused = reader.retained(q["response"]["result"], built["app_raw"],
                    request_id=first["request_id"], byte_value=first["byte"], size=first["size"])
                p.need(retained == originals[first["request_id"]], "one later exact original receipt; no native replay")
        results.append(q)
    return session, results


def read_failed_v3(parent, observation, root, owner_root, prefix_raw, prefix_path,
                   gate, recovery, lan, reader, built, originals):
    """Admission of the actual FAIL; source and full original bytes are mandatory."""
    p = parent
    started = time.monotonic_ns()
    cap = Capture(p, min(gate.deadline, started + 55_000_000_000))
    p.need(root.is_absolute() and root.resolve(strict=True) == root and
           owner_root.is_absolute() and owner_root.resolve(strict=True) == owner_root,
           "ordinary absolute original prefix and owner paths")
    cap.tree(root, "gate")
    content_index = {k.removeprefix("gate/"): p.pin(v) for k, v in cap.data.items()}
    p.need(len(content_index) == FAILED_FILE_COUNT and sum(r["bytes"] for r in content_index.values()) == FAILED_TOTAL_BYTES
           and p.pin(p.canonical(content_index)) == FAILED_CONTENT_INDEX, "complete fixed 283-file failed prefix")
    raw = cap.data["gate/RESULT.json"]
    p.need(p.pin(raw) == FAILED_REPORT, "one exact original v3 failed report")
    r = p.document(raw)
    p.need(r["status"] == "FAIL" and r["error"] == "ValueError: listener recovery: complete one-line original record JSON"
           and r["schema"] == "hepta.hia.android-listener-publication-device-observation.v3" and
           r["original_work_ns"] == 600_000_000_000 and r["cleanup_ns"] == 3_000_000_000 and
           r["original_deadline_ns"] == r["entry_ns"] + 600_000_000_000 and
           r["entry_ns"] < r["ended_ns"] < r["original_deadline_ns"] and r["old_sequence_24"] == "UNKNOWN",
           "retain failed status, actual original clock and unresolved historical sequence")
    p.need(r["claims"]["new_version_installed"] is True and sum(x is True for x in r["claims"].values()) == 1,
           "only the actual previous upgrade was claimed")
    prefix = p.captured_module(prefix_raw, "_hia_complete_failed_v3_prefix", prefix_path)
    prefix.START, prefix.END = started, cap.deadline
    prefix.DATA, prefix.META, prefix.DIRS = cap.data, cap.meta, cap.dirs
    cap.directory(owner_root)
    request = prefix.owner(owner_root, "owner", 1)
    p.need(p.pin(cap.data["owner/request.json"]) == OWNER_REQUEST and request["job_id"] == OWNER_JOB and
           request["request_digest"] == OWNER_DIGEST, "one complete original failed owner, no replay")
    args = request["args"]
    def argument(name):
        p.need(args.count(name) == 1, "one original owner argument")
        return args[args.index(name) + 1]
    p.need(Path(argument("--output")) == root, "original owner binds this complete failed output")
    original_source = Path(argument("--source-manifest")).parents[3]
    source, unused = p.source_inputs(original_source, Path(argument("--source-manifest")),
                                    argument("--source-manifest-sha256"))
    p.need(argument("--source-manifest-sha256") == PARENT_MANIFEST_SHA256 and source == r["source"],
           "original complete source/physical binding remains unchanged")
    archive, archive_pin = p.read_file(Path(argument("--build-archive")), 2 << 20)
    p.need(archive_pin == r["build_archive"] and p.pin(archive) == dict(zip(("bytes", "sha256"), p.BUILD_ARCHIVE))
           and r["build_binding"] == built["binding"], "same original actual normal build and installed product")
    p.need(r["adb_server"] == gate.server and r["adb_binary"] == gate.adb_binary, "same actual existing ADB server")
    outputs = prefix.command_rows(r, "gate")
    p.need(len(outputs) == 65 and [i for i, q in enumerate(r["commands"]) if q["mutation"]] == [22, 37, 44, 54, 61],
           "all original 65 commands and five actual mutation intents")
    p.need(outputs[22].splitlines()[-1:] == [b"Success"] and outputs[24] == built["apk"] and
           outputs[25] == built["elf"] and cap.data["gate/exact-recovery.apk"] == built["apk"],
           "the old v3 install happened and cannot be issued again")
    p.need(outputs[10] == outputs[26] and all(outputs[11+i] == outputs[27+i] == originals[row["request_id"]]
           for i, row in enumerate(built["declaration"]["requests"])), "all nine old receipts survived actual upgrade")
    reader.state(outputs[26], built["app_raw"], originals, generation=1)
    session, exchanges = read_three(p, cap, r, lan, reader, built, originals)
    p.need(cap.data["gate/new-lan-session-private.json"] == outputs[49], "actual initial v3 session capture")
    config = p.document(outputs[60], 8192)
    expected = deepcopy(session); expected["connections"], expected["last_sequence"] = 3, 2
    p.need(config == expected and outputs[61] == outputs[62] == b"", "actual stopped app after exact three connections")
    p.need(r["commands"][61]["argv"][-4:] == ["exec-out", "am", "force-stop", p.PACKAGE] and
           r["commands"][62]["argv"][-3:] == ["exec-out", "pidof", p.PACKAGE], "original actual force-stop/PID observations")
    origin_raw = outputs[51]
    p.need(origin_raw == outputs[52] == outputs[58] and len(r["listener_origins"]) == 1,
           "same whole first origin frame across actual readback")
    origin = p.origin_record(recovery.record_payload(origin_raw), session, p.pin(built["observer_raw"]),
                            r["listener_origins"][0]["value"]["process_id"], 0, -1)
    p.need(r["listener_origins"] == [{"record": p.pin(origin_raw), "value": origin}], "exact original reported origin")
    base = "lan-listener-" + origin["instance"]
    for i, suffix in ((63, "-terminal.json"), (64, "-stop.json")):
        name = base + suffix
        p.need(r["commands"][i]["argv"][-5:] == ["exec-out", "run-as", p.PACKAGE, "cat", "files/" + name]
               and observation.app_file_output(name, outputs[i], b"", r["commands"][i]["returncode"], missing=True) is None,
               "exact actual exit-zero missing diagnostic, not a damaged record")
    observed = recovery.read_record_observation(origin_raw, outputs[56], record_name=base + "-origin.json",
        observer_sha256=p.pin(built["observer_raw"])["sha256"], process_id=origin["process_id"], boot_count=origin["boot_count"])
    observed["actual_original_adb_receipt_chain_required"] = True
    p.need(r["listener_record_readbacks"] == [observed], "one actual same-inode first-origin observation")
    cap.check(cap.deadline)
    binding = {"report": FAILED_REPORT, "content_index": FAILED_CONTENT_INDEX, "original_owner": OWNER_REQUEST,
        "original_job": OWNER_JOB, "status": "FAIL", "original_gate_interval": {k: r[k] for k in
        ("entry_ns", "ended_ns", "original_deadline_ns", "original_work_ns", "cleanup_ns")},
        "source": source, "original_commands": r["commands"], "original_lan_exchanges": r["lan_exchanges"],
        "complete_gate_files": FAILED_FILE_COUNT, "complete_gate_bytes": FAILED_TOTAL_BYTES,
        "originals_read_started_ns": started, "originals_read_ended_ns": time.monotonic_ns(),
        "originals_read_deadline_ns": cap.deadline, "old_sequence_24": "UNKNOWN", "old_deadline_renewed": False,
        "old_outcome_reclassified": False, "new_native_executions": 0, "device_dispatched": False}
    folder = gate.output / "retained-v3-failure"; folder.mkdir(mode=0o700)
    for name, data in (("PRIVATE-INVENTORY.json", p.canonical({"files": cap.meta, "directories": cap.dirs})),
                       ("READBACK.json", p.canonical(binding))):
        with (folder / name).open("xb") as stream:
            stream.write(data); stream.flush(); os.fsync(stream.fileno())
    cap.remaining()
    return {"capture": cap, "binding": binding, "report": r, "state": outputs[26], "private_raw": outputs[60],
            "origin": origin, "origin_raw": origin_raw, "baseline_names": {base + "-origin.json"},
            "original_source": original_source, "original_manifest": Path(argument("--source-manifest")),
            "original_archive": Path(argument("--build-archive")), "original_archive_pin": archive_pin}


def check_failed_v3(parent, retained, deadline):
    started = time.monotonic_ns()
    end = min(deadline, started + 55_000_000_000)
    result = retained["capture"].check(end)
    source, unused = parent.source_inputs(retained["original_source"], retained["original_manifest"], PARENT_MANIFEST_SHA256)
    parent.need(source == retained["report"]["source"] and
                parent.read_file(retained["original_archive"], 2 << 20)[1] == retained["original_archive_pin"],
                "whole original failed source and build remain physically unchanged")
    parent.need(time.monotonic_ns() < end, "terminal original failure read allowance")
    result.update(started_ns=started, ended_ns=time.monotonic_ns(), deadline_ns=end)
    return result

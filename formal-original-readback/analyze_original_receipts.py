"""Read the retained formal failure; never execute a native/archive entry."""
from pathlib import Path
import ast
import base64
import collections
import hashlib
import json
import os
import re
import signal
import stat
import struct
import time
import zipfile
import zlib

ROOT = Path(__file__).resolve().parent
START = time.monotonic()
DEADLINE = START + 180
PREFIX = "hia-formal-cold.native-cold/"
INVENTORY = json.loads((ROOT / "inventory.json").read_text())
SOURCE_PINS = json.loads((ROOT / "frozen-source-pins.json").read_text())


def require(value, message):
    if not value:
        raise ValueError(message)


def remaining():
    value = DEADLINE - time.monotonic()
    require(value > 0, "independent structural readback exceeded 180 seconds")
    return value


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def stamp(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_nlink,
            info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def frozen(path):
    raw = (ROOT / "frozen-source" / path).read_bytes()
    require(pin(raw) == SOURCE_PINS[path], "source pin differs: " + path)
    return raw


def save(name, value):
    raw = (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()
    path = ROOT / name
    with path.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    require(path.read_bytes() == raw, "saved bytes differ")
    return pin(raw)


def signed(value):
    return value if value < 1 << 63 else value - (1 << 64)


def owner(raw):
    require(raw[:8] == b"HIACOR01" and len(raw) >= 256, "owner header")
    h = struct.unpack_from("<32Q", raw)
    require(len(raw) == 256 + h[18] * 48 + h[16] * 40, "owner complete extent")
    require(h[16] <= 16384 and h[18] <= 4096, "owner counts")
    require(h[6:8] == (180, 3000000000), "owner original work/cleanup budgets")
    require(h[5] == h[4] + h[6] * 1000000000 and h[20] == h[19] + h[7], "owner deadlines")
    require(h[25:32] == (4096, 16384, 65536, 1, 0, 0, 0), "owner original limits")
    children = []
    for i in range(h[18]):
        row = struct.unpack_from("<6Q", raw, 256 + i * 48)
        children.append(dict(zip(("pid", "starttime_ticks", "pgrp", "session", "parent_pid", "flags"), row)))
    events = []
    for i in range(h[16]):
        row = struct.unpack_from("<5Q", raw, 256 + h[18] * 48 + i * 40)
        event = dict(zip(("kind", "monotonic_ns", "pid", "a", "b"), row))
        if row[0] == 5:
            event["terminal_code_signed"] = signed(row[4])
        events.append(event)
    return {"pin": pin(raw), "header_words_unsigned": list(h),
            "status": h[1], "owner_pid": h[2], "expected_parent_pid": h[3],
            "start_ns": h[4], "deadline_ns": h[5], "work_budget_seconds": h[6],
            "cleanup_budget_ns": h[7], "leader_pid": h[8], "leader_code_signed": signed(h[9]),
            "timed_out": h[10], "leader_exit_observed_before_cleanup": h[11],
            "empty_final_process_scan": h[12], "waitid_echild": h[13],
            "owner_error_phase": h[14], "external_signal": h[15],
            "event_overflow": h[17], "cleanup_started_ns": h[19],
            "cleanup_deadline_ns": h[20], "cleanup_timed_out": h[21],
            "leader_reaped": h[22], "terminal_ns": h[23], "remaining_children": h[24],
            "body_elapsed_ns": h[19] - h[4], "cleanup_elapsed_ns": h[23] - h[19],
            "children": children, "events": events,
            "all_captured_children_have_terminal_event": all(
                any(e["kind"] == 5 and e["pid"] == c["pid"] and e["a"] == c["starttime_ticks"] for e in events)
                for c in children)}


def journal(raw, decode, expected):
    chunks = {}
    logical = {}
    offset = logical_size = 0
    partial = None
    modes = collections.Counter()
    while offset < len(raw):
        remaining()
        if len(raw) - offset < 32:
            partial = {"offset": offset, "physical_bytes": len(raw) - offset, "reason": "partial-header"}
            break
        magic, amount, payload, mode = struct.unpack_from("<8s3Q", raw, offset)
        require(magic in (b"HIAQAZ01", b"HIAQAZ02", b"HIAQAZ03") and 0 < amount <= 65504, "journal chunk header")
        require(payload <= 65504 and mode <= (1 if magic == b"HIAQAZ01" else 3 if magic == b"HIAQAZ03" else 2), "journal mode/extent")
        end = offset + 32 + payload
        if end > len(raw):
            partial = {"offset": offset, "physical_bytes": len(raw) - offset, "expected_bytes": 32 + payload,
                       "logical_bytes": amount, "reason": "partial-payload"}
            break
        row = (offset, end, magic, amount, payload, mode)
        if magic == b"HIAQAZ03":
            require(payload == 8 and mode == 3, "backref wire")
            target = struct.unpack_from("<Q", raw, offset + 32)[0]
            require(target < offset and target in chunks and chunks[target][3] == amount, "backref full prior chunk")
        chunks[offset] = row
        logical[logical_size] = row
        logical_size += amount
        modes[magic.decode()] += 1
        offset = end

    def decoded(row):
        seen = set()
        wanted = row[3]
        while row[2] == b"HIAQAZ03":
            require(row[0] not in seen, "backref cycle")
            seen.add(row[0])
            row = chunks[struct.unpack_from("<Q", raw, row[0] + 32)[0]]
        result = decode(raw[row[0]:row[1]])
        require(len(result) == wanted, "decoded header extent")
        return result

    cursor = complete = count = 0
    failures = collections.Counter()
    operations = collections.Counter()
    last = collections.deque(maxlen=12)
    while cursor < logical_size:
        remaining()
        require(cursor in logical and logical[cursor][3] == 64, "record header boundary")
        header = decoded(logical[cursor])
        h = struct.unpack("<8Q", header)
        require(header[:8] == b"HIAQJL01" and h[1] == count and 0 < h[2] <= 17 and h[4] <= 128, "record header")
        end = cursor + 64 + h[4] * 8 + h[5] + h[6]
        full = end <= logical_size
        if full:
            require(end == logical_size or end in logical, "record end chunk boundary")
            complete += 1
        row = {"index": h[1], "op": h[2], "id": h[3], "arg_count": h[4], "payload_bytes": h[5],
               "result_bytes": h[6], "failure": h[7], "logical_start": cursor,
               "logical_end": end, "complete_retained_extent": full}
        if h[4] * 8 + h[5] and cursor + 64 in logical:
            args = decoded(logical[cursor + 64])
            require(len(args) >= h[4] * 8, "retained arguments")
            row["args"] = list(struct.unpack_from("<" + "Q" * h[4], args))
            row["payload_prefix_hex"] = args[h[4] * 8:h[4] * 8 + 128].hex()
        last.append(row)
        failures[str(h[7])] += 1
        operations[str(h[2])] += 1
        count += 1
        cursor = end
        if not full:
            break
    return {"pin": pin(raw), "physical_chunks": len(chunks), "chunk_profiles": dict(modes),
            "physical_tail": partial, "logical_retained_bytes": logical_size,
            "record_headers": count, "complete_records": complete,
            "expected_nodes": expected["node_count"], "all_expected_records_retained":
                partial is None and cursor == logical_size and complete == expected["node_count"],
            "failure_values": dict(failures), "operation_counts": dict(operations), "last_records": list(last),
            "semantic_admission": False,
            "scope": "Complete physical bytes and chunk/backref index; original pure decoder for every record header/argument. Result payload extents are counted, not semantically re-executed or admitted."}


def archive_structure(raw, expected, inv):
    require(len(raw) >= 64 and raw[:8] == b"HIAQAR01", "archive header")
    _, files, nodes, plan_bytes = struct.unpack_from("<4Q", raw)
    require(1 <= files <= 4096 and nodes == expected["node_count"] and raw[32:64].hex() == expected["plan_sha256"], "archive declared plan")
    offset = 64
    members = []
    for _ in range(files):
        remaining()
        require(offset + 176 <= len(raw), "archive truncated member header")
        name_bytes, size = struct.unpack_from("<2Q", raw, offset)
        digest = raw[offset + 16:offset + 48].hex()
        require(0 < name_bytes <= 127, "archive member name extent")
        name = raw[offset + 48:offset + 48 + name_bytes].decode("ascii")
        require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,126}", name) is not None and name not in (".", ".."), "archive member name")
        offset += 176
        require(offset + size <= len(raw), "archive truncated member payload")
        actual = hashlib.sha256(memoryview(raw)[offset:offset + size]).hexdigest()
        require(actual == digest, "archive member digest")
        original = inv.get(PREFIX + "cold/qualification/" + expected["id"] + "/" + name)
        require(original is not None and original["bytes"] == size and original["sha256"] == digest, "archive member is not same original phase bytes")
        members.append({"name": name, "bytes": size, "sha256": digest})
        offset += size
    require(offset == len(raw), "archive suffix")
    require(len({r["name"] for r in members}) == len(members), "archive repeated names")
    actual_names = {n.rsplit("/", 1)[1] for n in inv if n.startswith(PREFIX + "cold/qualification/" + expected["id"] + "/")}
    require({r["name"] for r in members} == actual_names, "archive incomplete actual phase directory")
    return {"pin": pin(raw), "nodes": nodes, "plan_bytes": plan_bytes, "plan_sha256": raw[32:64].hex(),
            "members": members, "complete_member_set_bytes_and_sha_equal_originals": True,
            "native_archive_program_executed": False, "independent_semantic_qualification": False}


def main():
    signal.signal(signal.SIGALRM, lambda *_: (_ for _ in ()).throw(TimeoutError("structural observer deadline")))
    signal.setitimer(signal.ITIMER_REAL, remaining())
    source = frozen("tools/qualify_hia_cold_qualification_codec_lz.py")
    tree = ast.parse(source)
    node = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "decode")
    scope = {"struct": struct, "OLD": b"HIAQAZ01", "NEW": b"HIAQAZ02", "MAX_RAW": 65504, "MAX_ENCODED": 65536}
    exec(compile(ast.Module(body=[node], type_ignores=[]), "pinned-original-pure-decoder", "exec"), scope)
    for name in SOURCE_PINS:
        frozen(name)
    packet = {}
    zip_path = ROOT / "original.zip"
    before = zip_path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and before.st_size == 230816406, "ZIP regular identity")
    fd = os.open(zip_path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    with os.fdopen(fd, "rb") as stream:
        require(stamp(before) == stamp(os.fstat(stream.fileno())), "ZIP held identity")
        digest = hashlib.sha256()
        while chunk := stream.read(1048576):
            remaining()
            digest.update(chunk)
        require(digest.hexdigest() == "eadc6b14ec0dee7a7d6b365a56cc72f50e5d488c782a8ebea56ad47b52ac1857", "ZIP whole original SHA")
        stream.seek(0)
        with zipfile.ZipFile(stream) as z:
            require(set(z.namelist()) == set(INVENTORY) and len(z.infolist()) == len(INVENTORY), "ZIP exact names")
            def read(name, retain=False):
                remaining()
                raw = z.read(name)
                require(len(raw) == INVENTORY[name]["bytes"] and hashlib.sha256(raw).hexdigest() == INVENTORY[name]["sha256"], "selected complete original pin")
                if retain:
                    try:
                        value = {"text": raw.decode("utf-8")}
                    except UnicodeError:
                        value = {"base64": base64.b64encode(raw).decode("ascii")}
                    packet[name] = {"pin": pin(raw), **value}
                return raw

            plan_name = PREFIX + "cold/source/docs/HIA_COLD_PLAN_CATALOG.json"
            catalog = json.loads(read(plan_name, True))
            require(len(catalog) == 60 and len({r["id"] for r in catalog}) == 60, "original sixty phase catalog")
            owners = {phase: owner(read(PREFIX + phase + "/process-owner.receipt", True)) for phase in ("toolchain", "cold")}
            process_receipts = {}
            for stage in ("00-bootstrap", "01-cold"):
                raw = read(PREFIX + stage + ".receipt", True)
                require(len(raw) == 128 and raw[:8] == b"HIASBR01", "stage receipt")
                process_receipts[stage] = {"pin": pin(raw), "words_unsigned": list(struct.unpack("<16Q", raw))}
                for extension in ("stdout", "stderr"):
                    read(PREFIX + stage + "." + extension, True)
            outer = json.loads(read("hia-formal-cold.native-cold.observer/build.json", True))
            for extension in ("stdout", "stderr"):
                read("hia-formal-cold.native-cold.observer/native-owner." + extension, True)
            phases = []
            for index, expected in enumerate(catalog):
                row = {"catalog_index": index, **expected}
                journal_name = PREFIX + "cold/qualification/" + expected["id"] + "/evidence.hiaqj"
                archive_name = PREFIX + "cold/qualification/" + expected["id"] + ".hiaqar"
                row["journal_present"] = journal_name in INVENTORY
                row["archive_present"] = archive_name in INVENTORY
                if row["journal_present"]:
                    row["journal"] = journal(read(journal_name), scope["decode"], expected)
                if row["archive_present"]:
                    row["archive"] = archive_structure(read(archive_name), expected, INVENTORY)
                phases.append(row)
            trace_name = "hia-formal-cold.native-cold.observer/native-owner.exec.trace"
            trace = read(trace_name)
            lines = trace.decode("utf-8").splitlines()
            executing = set()
            terminal = set()
            terminal_codes = {}
            for line in lines:
                m = re.match(r"(\d+)\s+", line)
                require(m is not None, "trace PID prefix")
                pid = int(m.group(1))
                if re.search(r"(?:\bexecve(?:at)?\(|<\.\.\. execve(?:at)? resumed>)", line) and re.search(r"= 0$", line):
                    executing.add(pid)
                if "+++ killed by " in line or "+++ exited with " in line:
                    terminal.add(pid)
                m = re.search(r"si_code=CLD_(?:EXITED|KILLED|DUMPED), si_pid=(\d+),.*?si_status=([A-Za-z0-9]+)", line)
                if m:
                    child = int(m.group(1)); terminal.add(child); terminal_codes[str(child)] = m.group(2)
            root_pid = outer["calls"][0]["pid"]
            require(outer["calls"][0]["terminal"] is True, "original outer process not terminal")
            terminal.add(root_pid)
            trace_report = {"pin": pin(trace), "lines": len(lines), "successful_exec_pids": len(executing),
                            "execution_pids_without_terminal_record": sorted(executing - terminal),
                            "original_outer_terminal_pid": root_pid,
                            "owner_children": {str(c["pid"]): terminal_codes.get(str(c["pid"])) for c in owners["cold"]["children"]},
                            "last_lines": lines[-40:], "whole_native_descendant_qualification": False}
            trace_carrier = {"schema": "hepta.fu16.formal.original-trace-carrier.v1", "path": trace_name,
                             "raw": pin(trace), "codec": "zlib+base64", "data": base64.b64encode(zlib.compress(trace, 9)).decode("ascii")}
            require(zlib.decompress(base64.b64decode(trace_carrier["data"])) == trace, "trace roundtrip")
            require(stamp(before) == stamp(os.fstat(stream.fileno())) == stamp(zip_path.lstat()), "ZIP final held and named identity")
    remaining()
    out = {"schema": "hepta.fu16.formal.original-owner-and-phase-structural-readback.v1",
           "status": "PASS_READBACK_ONLY", "source_head": "f407afdc6c19bc08ad8d87441ebac761e1fffa55",
           "run": 47227855855, "job": 144686815173, "artifact": 15784632399,
           "artifact_sha256": "eadc6b14ec0dee7a7d6b365a56cc72f50e5d488c782a8ebea56ad47b52ac1857",
           "outer": outer, "owners": owners, "stage_receipts": process_receipts,
           "catalog": {"path": plan_name, "pin": packet[plan_name]["pin"]}, "phases": phases,
           "trace": trace_report, "final_cold_json_present": any(n.endswith("/final-cold.json") for n in INVENTORY),
           "archive_program_executed": False, "native_rerun": False, "original_failure_reclassified": False,
           "complete_phase_semantic_qualification": False, "source_readers": SOURCE_PINS,
           "observer_seconds": 180, "elapsed_seconds": time.monotonic() - START}
    out["selected_receipts"] = save("selected-owner-and-catalog.json", packet)
    out["trace_carrier"] = save("original-trace-carrier.json", trace_carrier)
    out["report_pin_after_save_not_embedded"] = False
    saved = save("owner-and-phase-readback.json", out)
    remaining()
    print(json.dumps({"report": saved, "status": out["status"], "elapsed_seconds": time.monotonic() - START,
                      "journals": sum(r["journal_present"] for r in phases), "archives": sum(r["archive_present"] for r in phases),
                      "pending": [{"id": r["id"], "complete_records": r["journal"]["complete_records"], "expected_nodes": r["node_count"]}
                                  for r in phases if r["journal_present"] and not r["archive_present"]]}), flush=True)
    remaining()
    signal.setitimer(signal.ITIMER_REAL, 0)


if __name__ == "__main__":
    main()

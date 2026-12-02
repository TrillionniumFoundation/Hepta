#!/usr/bin/env python3
"""Read fixed original cold artifacts without executing their archived programs."""
from __future__ import annotations
import collections, functools, hashlib, json, os, re, stat, struct, sys, tempfile, time
import urllib.error, urllib.parse, urllib.request, zipfile
from pathlib import Path, PurePosixPath

MAX_ARCHIVE = 1073741824
MAX_MEMBER = 2147483648
MAX_SELECTED = 4194304
EXPECTED_COMPILER = "acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9"
EXPECTED_CONTRACT = "9fd08ac1d1723052ca27ee813d93479909584dbbf976fd19bedc2c4b4f6eccd7"

def require(ok, message):
    if not ok:
        raise ValueError(message)

def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}

def safe_name(name):
    path = PurePosixPath(name)
    require(name and not path.is_absolute() and ".." not in path.parts and "\\" not in name
            and str(path) == name.rstrip("/"), "unsafe archive member")
    return name

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def api_response(repository, suffix, binary=False):
    request = urllib.request.Request("https://api.github.com/repos/" + repository + "/" + suffix,
        headers={"Authorization": "Bearer " + os.environ["GH_TOKEN"],
                 "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28",
                 "User-Agent": "hia-original-cold-artifact-diagnostic"})
    try:
        return urllib.request.build_opener(NoRedirect).open(request, timeout=60)
    except urllib.error.HTTPError as error:
        require(binary and error.code in (301, 302, 303, 307, 308),
                "unexpected GitHub API status " + str(error.code))
        location = urllib.parse.urlsplit(error.headers["Location"])
        require(location.scheme == "https" and location.hostname and not location.username
                and not location.password, "unsafe artifact redirect")
        # This request has no Authorization header: the GitHub token stays at the API.
        return urllib.request.urlopen(location.geturl(), timeout=60)

def api(repository, suffix):
    with api_response(repository, suffix) as response:
        return json.loads(response.read(MAX_SELECTED))

def download(repository, expected, destination):
    info = api(repository, "actions/artifacts/" + str(expected["id"]))
    require(info["id"] == expected["id"] and info["name"] == expected["name"]
            and info["size_in_bytes"] == expected["bytes"] and not info["expired"]
            and info["digest"] == "sha256:" + expected["sha256"]
            and info["workflow_run"]["id"] == expected["run_id"]
            and info["workflow_run"]["head_sha"] == expected["source_head"],
            "fixed artifact metadata differs")
    require(0 < expected["bytes"] <= MAX_ARCHIVE, "archive extent outside diagnostic bound")
    digest, size = hashlib.sha256(), 0
    with api_response(repository, "actions/artifacts/" + str(expected["id"]) + "/zip", True) as response:
        with destination.open("xb") as target:
            while part := response.read(1048576):
                size += len(part)
                require(size <= expected["bytes"], "artifact exceeds its fixed extent")
                digest.update(part)
                target.write(part)
    require(size == expected["bytes"] and digest.hexdigest() == expected["sha256"],
            "complete original artifact bytes differ")
    return info

def decode_chunk(raw):
    require(len(raw) >= 32, "short chunk")
    magic, size, payload, mode = struct.unpack_from("<8s3Q", raw)
    require(magic in (b"HIAQAZ01", b"HIAQAZ02") and 0 < size <= 65504
            and payload == len(raw) - 32 and mode <= (1 if magic == b"HIAQAZ01" else 2),
            "encoded chunk header differs")
    if mode == 0:
        require(payload == size, "raw chunk extent differs")
        return raw[32:]
    at, out = 32, bytearray()
    while at < len(raw):
        if mode == 1:
            require(at + 8 <= len(raw), "short RLE token")
            token, = struct.unpack_from("<Q", raw, at)
            at += 8
            amount = token >> 1
            require(amount > 0, "zero RLE token")
            if token & 1:
                require(at + 8 <= len(raw) and amount * 8 <= size - len(out), "RLE repeat extent")
                out.extend(raw[at:at + 8] * amount)
                at += 8
            else:
                require(amount <= len(raw) - at and amount <= size - len(out), "RLE literal extent")
                out.extend(raw[at:at + amount])
                at += amount
        else:
            require(at + 3 <= len(raw), "short LZ token")
            token, amount = struct.unpack_from("<BH", raw, at)
            at += 3
            require(amount > 0 and amount <= size - len(out), "LZ output extent")
            if token == 0:
                require(amount <= len(raw) - at, "LZ literal extent")
                out.extend(raw[at:at + amount])
                at += amount
            else:
                require(token == 1 and amount >= 8 and at + 2 <= len(raw), "LZ match")
                distance, = struct.unpack_from("<H", raw, at)
                at += 2
                require(0 < distance <= len(out), "LZ distance")
                # Equivalent overlapping copy, retaining the exact byte sequence.
                seed = bytes(out[-distance:])
                out.extend((seed * ((amount + distance - 1) // distance))[:amount])
    require(at == len(raw) and len(out) == size, "decoded chunk extent differs")
    return bytes(out)

def journal_progress(path):
    physical = path.stat().st_size
    facts = {"physical_bytes": physical, "completed_records": 0, "op_counts": {},
             "terminal_failure_records": [], "last_completed": [], "qualification_claimed": False}
    header, remaining, current = bytearray(), 0, None
    counts = collections.Counter()
    boundaries = {}
    with path.open("rb") as stream:
        @functools.lru_cache(maxsize=256)
        def chunk_at(offset):
            require(offset in boundaries, "back reference is not a previous physical boundary")
            total = boundaries[offset]
            stream.seek(offset)
            raw = stream.read(total)
            require(len(raw) == total, "short retained chunk")
            if raw[:8] == b"HIAQAZ03":
                _, size, payload, mode, prior = struct.unpack("<8s4Q", raw)
                require(payload == 8 and mode == 3 and prior < offset, "back reference frame")
                decoded = chunk_at(prior)
                require(len(decoded) == size, "back reference decoded extent")
                return decoded
            return decode_chunk(raw)

        def consume(part):
            nonlocal remaining, current, header
            at = 0
            while at < len(part):
                if current is None:
                    amount = min(64 - len(header), len(part) - at)
                    header.extend(part[at:at + amount])
                    at += amount
                    if len(header) < 64:
                        return
                    words = struct.unpack("<8Q", header)
                    require(words[0] == int.from_bytes(b"HIAQJL01", "little")
                            and words[1] == facts["completed_records"], "journal node header/index differs")
                    require(words[4] <= 65536 and words[5] <= 67108864 and words[6] <= 67108864,
                            "journal node extent outside original diagnostic bound")
                    current = {"index": words[1], "op": words[2], "id": words[3],
                               "argument_count": words[4], "payload_bytes": words[5],
                               "result_bytes": words[6], "failure": words[7]}
                    remaining = words[4] * 8 + words[5] + words[6]
                    header.clear()
                amount = min(remaining, len(part) - at)
                remaining -= amount
                at += amount
                if remaining == 0:
                    facts["completed_records"] += 1
                    counts[current["op"]] += 1
                    facts["last_completed"].append(current)
                    facts["last_completed"] = facts["last_completed"][-8:]
                    if current["failure"]:
                        facts["terminal_failure_records"].append(current)
                    current = None
        stream.seek(0)
        prefix = stream.read(8)
        if prefix == b"HIAQJL01":
            stream.seek(0)
            while part := stream.read(65536):
                consume(part)
            facts["wire_profile"] = "raw"
        else:
            at = 0
            facts["wire_profile"] = "lossless-chunks"
            while at < physical:
                stream.seek(at)
                raw_header = stream.read(32)
                if len(raw_header) < 32:
                    facts["physical_truncation"] = {"offset": at, "reason": "partial header"}
                    break
                magic, size, payload, mode = struct.unpack("<8s3Q", raw_header)
                require(magic in (b"HIAQAZ01", b"HIAQAZ02", b"HIAQAZ03") and 0 < size <= 65504
                        and payload <= 65536, "journal chunk header")
                total = 32 + payload
                if at + total > physical:
                    facts["physical_truncation"] = {"offset": at, "reason": "partial payload"}
                    break
                require(magic != b"HIAQAZ03" or (payload == 8 and mode == 3), "back reference extent")
                boundaries[at] = total
                consume(chunk_at(at))
                at += total
            facts["physical_frames"] = len(boundaries)
    facts["op_counts"] = dict(sorted(counts.items()))
    facts["logical_partial_header_bytes"] = len(header)
    facts["pending_record"] = current
    facts["pending_record_remaining_bytes"] = remaining
    return facts

def phase_archive_progress(path):
    result = {"physical_bytes": path.stat().st_size, "complete": False, "qualification_claimed": False}
    with path.open("rb") as stream:
        header = stream.read(64)
        if len(header) != 64:
            return {**result, "reason": "partial archive header"}
        magic, count, nodes, plan_bytes = struct.unpack_from("<8s3Q", header)
        require(magic == b"HIAQAR01" and 1 <= count <= 4096 and 1 <= nodes <= 65536,
                "phase archive header differs")
        members = {}
        result.update(files_declared=count, nodes_declared=nodes, plan_bytes=plan_bytes, plan_sha256=header[32:].hex())
        for index in range(count):
            entry = stream.read(176)
            if len(entry) != 176:
                return {**result, "reason": "partial archive member header", "completed_members": index}
            length, size = struct.unpack_from("<2Q", entry)
            require(1 <= length <= 127 and size <= MAX_MEMBER and entry[48 + length:176] == bytes(128 - length),
                    "phase member extent/name padding")
            name = entry[48:48 + length].decode("ascii")
            require(re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*", name) and name not in members,
                    "phase member name")
            digest, received = hashlib.sha256(), 0
            while received < size:
                part = stream.read(min(1048576, size - received))
                if not part:
                    return {**result, "reason": "partial archive member payload", "completed_members": index,
                            "pending_member": name, "pending_bytes": size - received}
                digest.update(part)
                received += len(part)
            require(digest.digest() == entry[16:48], "phase archive member bytes differ")
            members[name] = {"bytes": size, "sha256": digest.hexdigest()}
        require(not stream.read(1), "phase archive has trailing bytes")
    require("evidence.hiaqj" in members, "phase archive has no journal")
    return {**result, "complete": True, "members": members}

def master_receipt(raw):
    if not raw:
        return {"complete": False, "bytes": 0}
    require(len(raw) >= 128 and raw[:8] == b"HIAQMR01", "master receipt header")
    header = struct.unpack_from("<16Q", raw)
    require(1 <= header[1] <= 64 and len(raw) == 128 + header[1] * 192, "master receipt extent")
    phases = []
    for index in range(header[1]):
        at = 128 + index * 192
        row = struct.unpack_from("<12Q", raw, at)
        require(row[0] == index and row[6] <= row[7] <= row[8], "native phase observation order")
        phases.append({"index": row[0], "kind": row[1], "family": row[2], "label": row[3],
                       "nodes": row[4], "plan_bytes": row[5], "start_ns": row[6],
                       "driver_exit_observed_ns": row[7], "archive_exit_observed_ns": row[8],
                       "driver_observed_ns": row[7] - row[6],
                       "archive_queue_and_observed_ns": row[8] - row[7],
                       "total_observed_ns": row[8] - row[6], "archive_bytes": row[9],
                       "files": row[10], "plan_sha256": raw[at + 96:at + 128].hex(),
                       "journal_sha256": raw[at + 128:at + 160].hex(),
                       "archive_sha256": raw[at + 160:at + 192].hex()})
    return {"complete": True, **pin(raw), "phase_count": header[1], "start_ns": header[2],
            "end_ns": header[3], "native_observed_ns": header[3] - header[2], "phases": phases}

def owner(raw):
    require(len(raw) >= 256 and raw[:8] == b"HIACOR01", "owner receipt header")
    w = struct.unpack_from("<32Q", raw)
    require(len(raw) == 256 + w[16] * 40 + w[18] * 48, "owner receipt extent")
    return {"words": list(w), "status": w[1], "child_exit": w[9], "timed_out": w[10],
            "work_limit_seconds": w[6], "work_elapsed_ns": w[19] - w[4],
            "cleanup_limit_ns": w[7], "cleanup_elapsed_ns": w[23] - w[19],
            "event_count": w[16], "process_count": w[18]}

def inspect_archive(archive_path, expected, output, temporary):
    rows, selected, journals, phase_archives = [], {}, {}, {}
    seen, total_decoded = set(), 0
    keep_suffixes = ("/process-owner.receipt", "/driver.receipt", "/master.receipt",
                     "/final-cold.json", ".native-cold.observer/build.json",
                     "/docs/HIA_SELFHOST_CORE_SUPPORT.json")
    with zipfile.ZipFile(archive_path) as archive:
        require(len(archive.infolist()) <= 10000, "too many artifact members")
        for member in archive.infolist():
            name = safe_name(member.filename)
            require(name not in seen, "duplicate ZIP member")
            seen.add(name)
            kind = stat.S_IFMT(member.external_attr >> 16)
            if member.is_dir():
                require(kind in (0, stat.S_IFDIR), "non-directory ZIP directory")
                continue
            require(kind in (0, stat.S_IFREG) and not member.flag_bits & 1, "non-regular/encrypted ZIP entry")
            require(0 <= member.file_size <= MAX_MEMBER, "artifact member too large")
            total_decoded += member.file_size
            require(total_decoded <= 34359738368, "artifact decoded extent too large")
            keep = (name.endswith(keep_suffixes)
                    or name in ("verified-native-cold.json", "verified-source-identity.json", "verified-kernel-tests.log")
                    or re.search(r"(?:^|/)verified-(?:decoder|cnf)/(?:manifest|build)\.json$", name) is not None)
            require(not keep or member.file_size <= MAX_SELECTED, "selected receipt is not bounded")
            jmatch = re.search(r"\.native-cold/cold/qualification/([^/]+)/evidence\.hiaqj$", name)
            amatch = re.search(r"\.native-cold/cold/qualification/([^/]+)\.hiaqar$", name)
            jpath = temporary / ("journal-" + hashlib.sha256(name.encode()).hexdigest()) if jmatch else None
            apath = temporary / ("archive-" + hashlib.sha256(name.encode()).hexdigest()) if amatch else None
            temporary_path = jpath or apath
            destination = temporary_path.open("xb") if temporary_path else None
            digest, size, parts = hashlib.sha256(), 0, []
            try:
                with archive.open(member) as stream:
                    while part := stream.read(1048576):
                        digest.update(part)
                        size += len(part)
                        if keep:
                            parts.append(part)
                        if destination:
                            destination.write(part)
            finally:
                if destination:
                    destination.close()
            require(size == member.file_size, "decoded ZIP extent differs")
            row = {"path": name, "bytes": size, "sha256": digest.hexdigest(),
                   "compressed_bytes": member.compress_size, "crc32": member.CRC}
            rows.append(row)
            if keep:
                selected[name] = b"".join(parts)
            if jmatch:
                journals[jmatch.group(1)] = {"path": jpath, "entry": row}
            if amatch:
                phase_archives[amatch.group(1)] = {"path": apath, "entry": row}
    by_name = {row["path"]: row for row in rows}
    result = {**expected, "full_archive_sha256_verified": True, "all_zip_crc_and_member_sha256_read": True,
              "member_count": len(rows), "decoded_bytes": total_decoded, "entries": rows,
              "owners": {}, "components": {}, "phases": [], "qualification_granted": False}
    for name, raw in selected.items():
        if name.endswith("/process-owner.receipt"):
            result["owners"][name] = {**pin(raw), **owner(raw)}
        elif name.endswith("/master.receipt"):
            result["master"] = master_receipt(raw)
        elif name.endswith(".native-cold.observer/build.json"):
            observation = json.loads(raw)
            require(observation["source_head"] == expected["source_head"], "observer source differs")
            result["observer"] = {**pin(raw), "passed": observation["passed"],
                                  "source_head": observation["source_head"],
                                  "calls": observation["calls"], "error": observation.get("error")}
        elif name == "verified-source-identity.json":
            identity = json.loads(raw)
            require(identity["source_head"] == expected["source_head"] and identity["tracked_worktree_clean"]
                    and identity["head_matches_event"], "event source identity differs")
            result["source_identity"] = identity
    contracts = [raw for name, raw in selected.items() if name.endswith("/docs/HIA_SELFHOST_CORE_SUPPORT.json")]
    catalog = {}
    if contracts:
        require(all(pin(raw)["sha256"] == EXPECTED_CONTRACT for raw in contracts), "native contract bytes differ")
        contract = json.loads(contracts[0])
        entries = contract["native_cold_qualification"]["phase_plan_catalog"]
        catalog = {row["id"]: row for row in entries}
        require(len(catalog) == 60 and sum(row["node_count"] for row in entries) == 479882,
                "original phase catalog differs")
        result["contract"] = {**pin(contracts[0]), "phase_count": 60, "nodes": 479882}
    for identity, info in sorted(journals.items()):
        journal_entry = info["entry"]
        receipt_name = journal_entry["path"].rsplit("/", 1)[0] + "/driver.receipt"
        raw = selected.get(receipt_name)
        row = {"id": identity, "journal": journal_entry,
               "catalog": catalog.get(identity), "driver_receipt_complete": False,
               "archive_files": [entry for entry in rows if entry["path"].endswith("/cold/qualification/" + identity + ".hiaqar")]}
        if raw is not None and len(raw) == 64:
            require(len(raw) == 64 and raw[:8] == b"HIAQOK01", "phase driver receipt")
            _, count, plan_bytes, journal_bytes = struct.unpack_from("<4Q", raw)
            require(journal_bytes == journal_entry["bytes"] and raw[32:].hex() == journal_entry["sha256"],
                    "phase receipt does not bind complete physical journal")
            if identity in catalog:
                require(count == catalog[identity]["node_count"], "phase retained node count differs")
            row.update(driver_receipt_complete=True, retained_nodes=count, plan_bytes=plan_bytes,
                       receipt=pin(raw))
        elif raw is not None:
            row["incomplete_driver_receipt"] = pin(raw)
        if identity in phase_archives:
            arc = phase_archive_progress(phase_archives[identity]["path"])
            row["archive_analysis"] = arc
            if arc["complete"]:
                require(arc["members"]["evidence.hiaqj"] == {key: journal_entry[key] for key in ("bytes", "sha256")},
                        "phase archive does not bind retained journal")
                if identity in catalog:
                    require(arc["nodes_declared"] == catalog[identity]["node_count"]
                            and arc["plan_sha256"] == catalog[identity]["plan_sha256"],
                            "complete phase archive catalog differs")
                row["retained_nodes"] = arc["nodes_declared"]
        row["complete_observed"] = row["driver_receipt_complete"] or row.get("archive_analysis", {}).get("complete", False)
        if not row["complete_observed"]:
            row["partial_journal"] = journal_progress(info["path"])
        result["phases"].append(row)
    if result.get("master", {}).get("complete"):
        require(len(entries) == result["master"]["phase_count"], "master catalog extent differs")
        for row in result["master"]["phases"]:
            entry = entries[row["index"]]
            require(entry["plan_sha256"] == row["plan_sha256"]
                    and entry["node_count"] == row["nodes"]
                    and {"": 0, "original": 1, "modified": 2}[entry["label"]] == row["label"]
                    and {"reference": 1, "base": 2, "qualification": 3}[entry["kind"]] == row["kind"],
                    "master catalog identity differs")
            row["id"] = entry["id"]
    cold_candidates = [(name, raw) for name, raw in selected.items()
                       if name == "verified-native-cold.json" or name.endswith("/final-cold.json")]
    if cold_candidates:
        cold_raw = cold_candidates[0][1]
        require(all(raw == cold_raw for _, raw in cold_candidates), "public and native cold bytes differ")
        cold = json.loads(cold_raw)
        require(cold["status"] == "NATIVE_COLD_SELFHOST_REPLAY_PASS" and cold["returncode"] == 0
                and len(cold["phases"]) == 60 and len(cold["checks"]) == 14
                and all(value is True for value in cold["checks"].values())
                and cold["generation_sha256"] == [EXPECTED_COMPILER] * 3, "terminal cold observation differs")
        for index in range(1, 4):
            found = [row for row in rows if row["path"].endswith("/cold/qualification/base/B" + str(index) + ".flat")]
            require(len(found) == 1 and found[0]["sha256"] == EXPECTED_COMPILER, "physical compiler generation differs")
        result["cold"] = {**pin(cold_raw), "status": cold["status"], "phase_count": len(cold["phases"]),
                          "retained_nodes": sum(row["nodes_retained"] for row in cold["phases"]),
                          "generation_sha256": cold["generation_sha256"], "checks": cold["checks"],
                          "scheduler": cold["scheduler"], "nested_wall_elapsed_ns": cold["nested_wall_elapsed_ns"],
                          "cleanup_wall_elapsed_ns": cold["cleanup_wall_elapsed_ns"]}
        for candidate, source_name in (("decoder", "safe_core_x64_decode"), ("cnf", "cnf")):
            hits = [name for name in selected if name.endswith("verified-" + candidate + "/manifest.json")]
            if not hits:
                continue
            require(len(hits) == 1, "ambiguous component manifest")
            name = hits[0]
            prefix = name.rsplit("/", 1)[0]
            manifest = json.loads(selected[name])
            build = json.loads(selected[prefix + "/build.json"])
            require(build["status"] == "NATIVE_CANDIDATE_BUILT" and build["manifest"] == manifest
                    and build["source_manifest"] == cold["source_manifest"]
                    and build["cold_report_sha256"] == pin(cold_raw)["sha256"],
                    "component build source/cold binding differs")
            require(manifest["compiler_sha256"] == EXPECTED_COMPILER
                    and manifest["source_sha256"] == cold["source_manifest"]["examples/hia_bootstrap/" + source_name + ".hepta"],
                    "component compiler/source digest differs")
            image_name = prefix + "/" + safe_name(manifest["image_path"])
            require(image_name in by_name and by_name[image_name]["sha256"] == manifest["image_sha256"],
                    "complete component machine bytes differ")
            result["components"][candidate] = {"manifest": manifest, "manifest_pin": pin(selected[name]),
                                               "build_pin": pin(selected[prefix + "/build.json"]),
                                               "image": by_name[image_name]}
    if "verified-kernel-tests.log" in selected:
        log = selected["verified-kernel-tests.log"].decode("utf-8")
        tests = re.findall(r"^test\S* \(([^)]+)\) \.\.\. (.*)$", log, re.M)
        require(len(tests) == 565 and len({row[0] for row in tests}) == 565
                and all(row[1] == "ok" for row in tests)
                and len(re.findall(r"^Ran 565 tests in [0-9.]+s$", log, re.M)) == 1
                and re.findall(r"^OK$", log, re.M) == ["OK"], "full original ELF log not clean/complete")
        footer = log.split("\nOK\n", 1)[1].strip().splitlines()
        require(footer == [
            "Wide ISA native coverage: 6 executed-capable images; 0 unsupported images refused before publication",
            "Endpoint native coverage: 2 proved/admitted images; 0 unsupported images refused",
            "Refined native coverage: 6 proved/admitted images; 0 unsupported images refused",
            "Single-byte native coverage: 4 proved/admitted images; 0 unsupported images refused"],
            "native coverage footer differs from the original completed log")
        result["final_elf_tests"] = {"count": 565, "unique": 565, "all_ok": True, "skipped": 0,
                                     "log": pin(selected["verified-kernel-tests.log"]),
                                     "test_ids": [row[0] for row in tests]}
    destination = output / str(expected["id"])
    destination.mkdir(mode=0o700)
    for name, raw in selected.items():
        if not name.endswith("/driver.receipt") and not name.endswith("/docs/HIA_SELFHOST_CORE_SUPPORT.json"):
            target = destination / "original" / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
    (destination / "readback.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    summary = {key: value for key, value in result.items() if key not in ("entries", "phases")}
    if "final_elf_tests" in summary:
        summary["final_elf_tests"] = {key: value for key, value in summary["final_elf_tests"].items() if key != "test_ids"}
    summary["phase_progress"] = {"driver_complete": sum(row["driver_receipt_complete"] for row in result["phases"]),
                               "complete_phases": sum(row["complete_observed"] for row in result["phases"]),
                               "retained_complete_nodes": sum(row.get("retained_nodes", 0) for row in result["phases"]),
                               "incomplete": [row for row in result["phases"] if not row["complete_observed"]],
                               "catalog_unseen": sorted(set(catalog) - set(journals))}
    print("ORIGINAL_ARTIFACT_READBACK " + json.dumps(summary, sort_keys=True), flush=True)
    return summary

def main():
    config = json.loads(Path(sys.argv[1]).read_bytes())
    output = Path(sys.argv[2])
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    result = {"schema": "hepta.hia.native-cold-original-artifact-diagnostic.v1",
              "readback_passed": False, "qualification_granted": False,
              "production_sources_changed": False, "original_budgets_changed": False, "artifacts": []}
    started = time.monotonic_ns()
    for expected in config["artifacts"]:
        run = api(config["repository"], "actions/runs/" + str(expected["run_id"]))
        require(run["head_sha"] == expected["source_head"] and run["status"] == "completed"
                and run["conclusion"] == expected["run_conclusion"] and run["run_attempt"] == 1,
                "fixed original run identity differs")
        with tempfile.TemporaryDirectory(prefix="hia-original-readback-") as directory:
            temporary = Path(directory)
            archive = temporary / "original.zip"
            download(config["repository"], expected, archive)
            result["artifacts"].append(inspect_archive(archive, expected, output, temporary))
    result.update(readback_passed=True, elapsed_ns=time.monotonic_ns() - started)
    (output / "diagnostic.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print("COMPLETE_ORIGINAL_READBACK " + json.dumps({"readback_passed": True,
          "artifacts": len(result["artifacts"]), "elapsed_ns": result["elapsed_ns"],
          "qualification_granted": False, "original_budgets_changed": False}, sort_keys=True), flush=True)

if __name__ == "__main__":
    main()

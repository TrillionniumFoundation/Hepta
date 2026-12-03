"""Read the frozen fixed-shape diagnostic artifact; execute no VM."""
import base64, hashlib, json, os, stat, subprocess, sys, time, traceback, zipfile
from pathlib import Path, PurePosixPath
REPO = "TrillionniumFoundation/Hepta"
RUN = 47126126587
HEAD = "885267e7bdfb607b106e5f748cec19825a851a36"
ARTIFACT = 15732801760
ZIP_BYTES = 92229836
ZIP_SHA = "a3b9b2902446d79943bb63759b3aa5d9c3058191179a516bedf3f38857f89a3a"
PACKETS = {
    "candidate-controls/complete-report-packet.json": (1327553, "e4e9b5e3cac98219dbe57bee3df20b0a5602ea88ff08c4697f68dc534086e81d"),
    "diagnostic-output/complete-report-packet.json": (7864906, "bbc29f7f8ce7a97fbcbc13919fec1310030dcf40c54f69e56a9cf8554dc139a7"),
}
BUDGET, DOWNLOAD = 600, 300

def require(value, reason):
    if not value:
        raise ValueError(reason)

def object_pairs(values):
    result = {}
    for key, value in values:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result

def decode(raw):
    return json.loads(raw, object_pairs_hook=object_pairs,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))

def encoded(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True) + "\n").encode()

def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}

def stamp(value):
    return (value.st_dev, value.st_ino, value.st_mode, value.st_nlink,
            value.st_size, value.st_mtime_ns, value.st_ctime_ns)

def save(path, raw):
    temporary = path.with_name(path.name + ".tmp")
    with temporary.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, path)
    fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)

def publish_custody(output, report, remaining):
    # Only this new, fixed custody ref is ever created; no ref-update API exists here.
    branch = "evidence/hia-d93-shape-v2-actual-custody-20261203-a0c846c577cc-v1"
    parent = os.environ["GITHUB_SHA"]
    require(os.environ["GITHUB_REPOSITORY"] == REPO and len(parent) == 40
            and all(ch in "0123456789abcdef" for ch in parent), "observer repository identity")
    def api(method, endpoint, body):
        remaining()
        raw = subprocess.run(["gh", "api", "--method", method,
                              f"repos/{REPO}/{endpoint}", "--input", "-"],
                             input=encoded(body), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             timeout=min(30, remaining()), check=True).stdout
        require(len(raw) <= 2 << 20, "custody API response bound")
        remaining()
        return decode(raw)
    selected = ("run-api.json", "artifact-api.json", "complete-zip-inventory.json",
                "candidate-controls-complete-report-packet.json",
                "diagnostic-output-complete-report-packet.json")
    files, tree, total, count = {}, [], 0, 0
    for name in selected:
        path = output / name
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        try:
            before = os.fstat(fd)
            require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1, "custody input type")
            pieces = []
            while True:
                data = os.read(fd, 1 << 20)
                if not data:
                    break
                pieces.append(data)
                remaining()
            raw = b"".join(pieces)
            require(len(raw) == before.st_size
                    and stamp(os.fstat(fd)) == stamp(before) == stamp(path.lstat()),
                    "custody input changed")
        finally:
            os.close(fd)
        total += len(raw)
        require(total <= 32 << 20, "complete retained custody bound")
        chunks = []
        for number, offset in enumerate(range(0, max(1, len(raw)), 512 << 10)):
            piece = raw[offset:offset + (512 << 10)]
            ascii_bytes = base64.b64encode(piece) + b"\n"
            require(len(ascii_bytes) <= 700 << 10, "bounded custody blob")
            blob = api("POST", "git/blobs", {"encoding": "utf-8", "content": ascii_bytes.decode("ascii")})
            blob_sha = hashlib.sha1(b"blob " + str(len(ascii_bytes)).encode() + b"\0" + ascii_bytes).hexdigest()
            require(blob["sha"] == blob_sha, "actual Git custody bytes differ")
            member = f"chunks/{name}/{number:04d}.base64"
            tree.append({"path": member, "mode": "100644", "type": "blob", "sha": blob_sha})
            chunks.append({"path": member, "index": number, "offset": offset,
                           "raw": pin(piece), "ascii": pin(ascii_bytes), "git_blob": blob_sha})
            count += 1
        files[name] = {**pin(raw), "chunks": chunks}
    index = {"schema": "hepta.vm.actual-artifact-complete-byte-chunks.v1",
             "source_run": RUN, "source_head": HEAD, "source_artifact": ARTIFACT,
             "official_zip": {"bytes": ZIP_BYTES, "sha256": ZIP_SHA},
             "whole_zip_readback": report["complete_zip"],
             "chunk_raw_limit": 512 << 10, "ascii_blob_limit": 700 << 10,
             "total_raw_bytes": total, "files": files,
             "vm_executed": False, "whole_qualification": False}
    raw_index = encoded(index)
    index_blob = api("POST", "git/blobs", {"encoding": "utf-8", "content": raw_index.decode()})
    require(index_blob["sha"] == hashlib.sha1(b"blob " + str(len(raw_index)).encode()
                                           + b"\0" + raw_index).hexdigest(), "Git index differs")
    tree.append({"path": "index.json", "mode": "100644", "type": "blob", "sha": index_blob["sha"]})
    tree_result = api("POST", "git/trees", {"tree": tree})
    commit = api("POST", "git/commits", {"tree": tree_result["sha"], "parents": [parent],
                 "message": "Preserve complete actual fixed-shape ABBA packets in bounded read-only custody"})
    ref = api("POST", "git/refs", {"ref": "refs/heads/" + branch, "sha": commit["sha"]})
    require(ref["ref"] == "refs/heads/" + branch and ref["object"]["sha"] == commit["sha"],
            "new custody ref identity differs")
    return {"branch": branch, "commit": commit["sha"], "tree": tree_result["sha"],
            "index": {**pin(raw_index), "git_blob": index_blob["sha"]},
            "files": len(files), "chunks": count, "raw_bytes": total,
            "only_new_data_ref_created": True}

def main():
    started = time.monotonic()
    deadline = started + BUDGET
    output = Path(sys.argv[1]).absolute()
    output.mkdir(mode=0o700)
    report = {"schema": "hepta.vm.fixed-shape-actual-artifact-readback.v1",
              "status": "HOLD", "original_run": RUN, "original_head": HEAD,
              "original_artifact": ARTIFACT, "budget_seconds": BUDGET,
              "download_seconds": DOWNLOAD, "vm_executed": False,
              "original_gates_rerun": False, "whole_qualification": False}
    def remaining():
        value = deadline - time.monotonic()
        require(value > 0, "readback absolute budget exhausted")
        return value
    try:
        for label, endpoint in (("run", f"actions/runs/{RUN}"), ("artifact", f"actions/artifacts/{ARTIFACT}")):
            raw = subprocess.run(["gh", "api", f"repos/{REPO}/{endpoint}"], check=True,
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                 timeout=min(30, remaining())).stdout
            require(len(raw) <= 1 << 20, "metadata bound")
            value = decode(raw)
            save(output / (label + "-api.json"), raw)
            report[label + "_api"] = pin(raw)
            if label == "run":
                require(value["id"] == RUN and value["head_sha"] == HEAD
                        and value["status"] == "completed" and value["conclusion"] == "success",
                        "actual diagnostic run identity or terminal differs")
            else:
                require(value["id"] == ARTIFACT and value["size_in_bytes"] == ZIP_BYTES
                        and value["digest"] == "sha256:" + ZIP_SHA and value["expired"] is False
                        and value["workflow_run"]["id"] == RUN
                        and value["workflow_run"]["head_sha"] == HEAD,
                        "actual artifact binding differs")
        archive = output / "actual.zip"
        with archive.open("xb") as stream:
            result = subprocess.run(["gh", "api", f"repos/{REPO}/actions/artifacts/{ARTIFACT}/zip"],
                                    stdout=stream, stderr=subprocess.PIPE,
                                    timeout=min(DOWNLOAD, remaining()))
            stream.flush()
            os.fsync(stream.fileno())
        require(result.returncode == 0, "artifact download failed")
        save(output / "download.stderr", result.stderr)
        fd = os.open(archive, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        try:
            initial = os.fstat(fd)
            require(stat.S_ISREG(initial.st_mode) and initial.st_nlink == 1
                    and initial.st_size == ZIP_BYTES, "download is not exact ordinary ZIP")
            digest = hashlib.sha256()
            while True:
                remaining()
                data = os.read(fd, 1 << 20)
                if not data:
                    break
                digest.update(data)
            require(digest.hexdigest() == ZIP_SHA, "complete official ZIP SHA differs")
            require(stamp(os.fstat(fd)) == stamp(initial) == stamp(archive.lstat()), "ZIP changed")
            os.lseek(fd, 0, os.SEEK_SET)
            inventory, retained, names, logical = [], {}, set(), 0
            with os.fdopen(os.dup(fd), "rb") as held, zipfile.ZipFile(held) as z:
                infos = z.infolist()
                require(0 < len(infos) <= 30000, "ZIP member count bound")
                for info in infos:
                    remaining()
                    name = info.filename
                    path = PurePosixPath(name)
                    require(name not in names and not path.is_absolute()
                            and all(part not in ("", ".", "..") for part in path.parts)
                            and "\\" not in name and "\0" not in name, "ZIP namespace differs")
                    names.add(name)
                    require(not info.flag_bits & 1, "encrypted ZIP member")
                    logical += info.file_size
                    require(logical <= 2 << 30, "complete decoded ZIP logical bound")
                    digest, actual, buffers = hashlib.sha256(), 0, []
                    keep = name in PACKETS
                    with z.open(info) as member:
                        while True:
                            remaining()
                            data = member.read(1 << 20)
                            if not data:
                                break
                            actual += len(data)
                            digest.update(data)
                            if keep:
                                require(actual <= 8 << 20, "original encoded packet bound")
                                buffers.append(data)
                    require(actual == info.file_size, "complete ZIP member bytes differ")
                    inventory.append({"path": name, "bytes": actual, "sha256": digest.hexdigest(),
                                      "crc32": info.CRC, "external_attr": info.external_attr,
                                      "compressed_bytes": info.compress_size})
                    if keep:
                        retained[name] = b"".join(buffers)
            require(set(retained) == set(PACKETS), "exact original full packet set absent")
            require(stamp(os.fstat(fd)) == stamp(initial) == stamp(archive.lstat()), "ZIP changed after all members")
            os.lseek(fd, 0, os.SEEK_SET)
            digest = hashlib.sha256()
            while True:
                remaining()
                data = os.read(fd, 1 << 20)
                if not data:
                    break
                digest.update(data)
            require(digest.hexdigest() == ZIP_SHA
                    and stamp(os.fstat(fd)) == stamp(initial) == stamp(archive.lstat()),
                    "terminal full ZIP read differs")
        finally:
            os.close(fd)
        raw_inventory = encoded(inventory)
        save(output / "complete-zip-inventory.json", raw_inventory)
        report["complete_zip"] = {"bytes": ZIP_BYTES, "sha256": ZIP_SHA, "members": len(inventory),
                                  "logical_bytes": logical, "inventory": pin(raw_inventory),
                                  "all_members_crc_and_sha256_read": True, "extracted": False}
        packet_values = {}
        for name, raw in retained.items():
            require((len(raw), hashlib.sha256(raw).hexdigest()) == PACKETS[name], "original packet whole pin differs")
            packet = decode(raw)
            for label, row in packet["selected_full_reports"].items():
                text = row["text"].encode("utf-8")
                require(pin(text) == {"bytes": row["bytes"], "sha256": row["sha256"]},
                        "selected original full report bytes differ")
            packet_values[name] = packet
            save(output / (name.split("/")[0] + "-complete-report-packet.json"), raw)
        controls_raw = packet_values["candidate-controls/complete-report-packet.json"]["selected_full_reports"]["report.json"]["text"].encode()
        original_raw = packet_values["diagnostic-output/complete-report-packet.json"]["selected_full_reports"]["report.json"]["text"].encode()
        controls, actual = decode(controls_raw), decode(original_raw)
        save(output / "original-controls-report.json", controls_raw)
        save(output / "original-abba-report.json", original_raw)
        require(controls["status"] == "DIAGNOSTIC_READY_WITH_ORIGINAL_SOURCE_HISTORY_HOLD"
                and controls["original_source_history"] == "HOLD"
                and controls["other_actual_controls"] == {"baseline": 25, "candidate": 51},
                "original control scope differs")
        require(actual["status"] == "FIXED_ABBA_COMPLETE_SEMANTICS_EQUAL"
                and len(actual["children"]) == 23 and len(actual["semantic_comparisons"]) == 40
                and actual["original_source_history"] == "HOLD"
                and actual["all_source_controls_passed"] is False
                and actual["declared_component_source_before"] == actual["declared_component_source_after"],
                "original complete ABBA report scope differs")
        children = []
        for row in actual["children"]:
            child_report = row["report"]
            children.append({"label": row["label"], "kind": row["kind"], "lane": row["lane"],
                             "execution_arm": row.get("execution_arm"), "profiled": row["profiled"],
                             "report_fields": sorted(child_report),
                             "report_scalars": {key: value for key, value in child_report.items()
                                                if value is None or type(value) in (str, int, float, bool)},
                             "profile": child_report.get("profile"), "setup": child_report.get("setup")})
        report.update({"status": "COMPLETE_ORIGINAL_ARTIFACT_READBACK",
                       "original_controls_report": pin(controls_raw),
                       "original_abba_report": pin(original_raw),
                       "original_scope_status": actual["status"], "original_source_history": "HOLD",
                       "other_actual_controls": controls["other_actual_controls"],
                       "actual_unprofiled_abba": actual["actual_unprofiled_abba"],
                       "children": children, "semantic_comparisons": actual["semantic_comparisons"],
                       "diagnostic_owner_seconds": actual["seconds"]})
        report["durable_custody"] = publish_custody(output, report, remaining)
        remaining()
    except BaseException as error:
        report["error"] = {"type": type(error).__name__, "message": str(error),
                           "traceback": traceback.format_exc()}
    report["seconds"] = time.monotonic() - started
    first = encoded(report)
    save(output / "report.json", first)
    if time.monotonic() >= deadline:
        save(output / "first-terminal-report.json", first)
        report["status"] = "HOLD"
        report["late_terminal"] = True
        save(output / "report.json", encoded(report))
    raw = encoded(report)
    print("HIA_ABBA_READBACK " + json.dumps(pin(raw), sort_keys=True), flush=True)
    payload = base64.b64encode(raw).decode()
    for offset in range(0, len(payload), 16000):
        print("HIA_ABBA_READBACK_PART " + str(offset // 16000) + " " + payload[offset:offset + 16000], flush=True)
    if time.monotonic() >= deadline:
        save(output / "postflush-late.json", encoded({"status": "HOLD", "seconds": time.monotonic() - started,
                                                   "original_report": pin(raw)}))
        return 1
    return 0 if report["status"] == "COMPLETE_ORIGINAL_ARTIFACT_READBACK" else 1

if __name__ == "__main__":
    sys.exit(main())

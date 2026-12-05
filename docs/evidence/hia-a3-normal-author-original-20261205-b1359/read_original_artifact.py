"""Read the sole original A3 normal-author artifact; execute no archive member."""
import ast
import base64
import gzip
from hashlib import sha1, sha256
import io
import json
import os
from pathlib import PurePosixPath
import resource
import signal
import stat
import struct
import sys
import tarfile
import time
import traceback
import urllib.parse
import urllib.request
import zipfile

HEAD = "49609934d93c888d9cc4b071479319560fc9a962"
TREE = "5403d483b3fb9f8bb33f5fd16f23c29cd0c7e3ad"
RUN = 47456758962
JOB = 145472044710
AID = 15904609852
ZIP_BYTES = 6980936
ZIP_SHA = "c47d070f43f8dac21de3ef5a5e16ab6702925e01e2014b9dc292514ab860de42"
ARCHIVE = "examples/hia_bootstrap/cold_master_archive.hepta"
CONTRACT = "docs/HIA_SELFHOST_CORE_SUPPORT.json"
OLD_CONTRACT_SHA = "5060f77a30084d26c5b48a696d5f3d3bbb1ca7003fd1832f3df68359cf2cfb3a"
EXPECTED = {
    ARCHIVE: {"bytes": 218095, "sha256": "1f19a143d9df440e63ec56b28d7db7f5866aa6708538b53ce9a3ef5057189207",
              "git_blob": "9e25e4121e0c444e3d552cf2112bff8a9b2678b5"},
    CONTRACT: {"bytes": 373314, "sha256": "8273d548a205dff2dd77fbc856674bbd6b1d4eab9a9e0bf576d22f7e205f1986",
               "git_blob": "7e32c511594407ee47770a7b63cc909e84d14ecc"},
}
KEEP = {
    "ci-outcomes.json", "source-identity.json", "native-source-authoring.json", "authored-source.tar",
    "authored/" + ARCHIVE, "authored/" + CONTRACT,
    "normal-archive-author/RESULT.json", "normal-archive-author/cold_master_archive.hepta",
    "normal-archive-author/normal-author.stdout", "normal-archive-author/normal-author.stderr",
    "normal-archive-author/normal-author.owner.json", "normal-archive-author/normal-author.owner.json.request.json",
    "normal-archive-author/normal-author.owner.json.stdout.log", "normal-archive-author/normal-author.owner.json.stderr.log",
    "preparation/report.json", "preparation/native-contract-producer.stdout",
    "preparation/native-contract-producer.stderr", "preparation/contract-producer-input.hiascg",
    "preparation/before-source-pins.json", "preparation/after-source-pins.json",
    "preparation/source-manifest.hiasxm", "preparation/source-manifest.json",
    "preseed/report.json", "original-roots/custody.json", "original-roots/original-roots.json",
}
started = time.monotonic_ns()
deadline = started + 180000000000


def need(value, message):
    if not value:
        raise ValueError(message)


def check_time():
    if time.monotonic_ns() >= deadline:
        raise TimeoutError("original 180-second readonly artifact bound")


def alarm(*args):
    raise TimeoutError("original 180-second readonly artifact alarm")


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest(),
            "git_blob": sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def short(raw):
    return {key: pin(raw)[key] for key in ("bytes", "sha256")}


def object_pairs(rows):
    result = {}
    for key, value in rows:
        need(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def doc(raw):
    return json.loads(raw, object_pairs_hook=object_pairs,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError("nonfinite JSON")))


def encoded(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"),
                       ensure_ascii=True, allow_nan=False) + "\n").encode()


def safe(name):
    path = PurePosixPath(name)
    need(name and not path.is_absolute() and ".." not in path.parts
         and str(path) == name.rstrip("/") and "\0" not in name, "safe original archive path")
    need(path.name != "hia_current_native_agent_loaded.py", "excluded source")
    return path


def read_original_zip(item):
    need(item["id"] == AID and item["size_in_bytes"] == ZIP_BYTES
         and item["digest"] == "sha256:" + ZIP_SHA and item["expired"] is False,
         "original artifact metadata")
    need(item["workflow_run"]["id"] == RUN and item["workflow_run"]["head_sha"] == HEAD,
         "original artifact workflow")
    url = request["download_url"]
    need(urllib.parse.urlsplit(url).scheme == "https", "signed original HTTPS handoff")
    target = io.BytesIO()
    count, digest = 0, sha256()
    with urllib.request.urlopen(url, timeout=30) as response:
        observed_headers = {key: response.headers.get(key) for key in ("Content-Length", "ETag", "Last-Modified")}
        while True:
            check_time()
            block = response.read(1 << 20)
            if not block:
                break
            count += len(block)
            need(count <= ZIP_BYTES, "original ZIP extent")
            digest.update(block)
            target.write(block)
    need(count == ZIP_BYTES and digest.hexdigest() == ZIP_SHA, "complete original ZIP SHA")
    print("HIA_A3_ORIGINAL_ZIP " + json.dumps({"artifact": AID, "bytes": count, "sha256": digest.hexdigest()}),
          flush=True)
    target.seek(0)
    rows, retained, total, retained_size = [], {}, 0, 0
    with zipfile.ZipFile(target) as archive:
        infos = archive.infolist()
        need(len(infos) <= 4096 and len(infos) == len({row.filename for row in infos}), "complete ZIP inventory")
        for info in infos:
            safe(info.filename)
            need(not stat.S_ISLNK(info.external_attr >> 16), "no symlink artifact member")
            if info.is_dir():
                continue
            check_time()
            need(info.file_size <= 128 << 20, "bounded original member")
            total += info.file_size
            need(total <= 512 << 20, "bounded total expanded original bytes")
            keep = info.filename in KEEP
            parts, size, h = [], 0, sha256()
            with archive.open(info) as stream:
                while True:
                    check_time()
                    block = stream.read(1 << 20)
                    if not block:
                        break
                    size += len(block)
                    h.update(block)
                    if keep:
                        parts.append(block)
            need(size == info.file_size, "complete member EOF and ZIP CRC")
            rows.append({"path": info.filename, "bytes": size, "sha256": h.hexdigest(),
                         "crc32": info.CRC, "zip_mode": info.external_attr >> 16,
                         "zip_offset": info.header_offset, "compressed_bytes": info.compress_size})
            if keep:
                retained_size += size
                need(retained_size <= 32 << 20, "bounded exact retained originals")
                retained[info.filename] = b"".join(parts)
    need(set(retained) == KEEP, "every required original member present")
    view = target.getbuffer()
    need(len(view) == ZIP_BYTES and sha256(view).hexdigest() == ZIP_SHA, "ZIP bytes unchanged after all members")
    del view
    target.close()
    return rows, retained, total, observed_headers


def join_originals(rows, kept):
    inventory = {row["path"]: {key: row[key] for key in ("bytes", "sha256")} for row in rows}
    actual = doc(kept["native-source-authoring.json"])
    logged = doc(request["original_authoring_result_json"])
    need(actual == logged and actual["passed"] is True, "original native author result versus exact job log")
    need(actual["source"]["head"] == HEAD and actual["source"]["tree"] == TREE
         and actual["source"]["tracked_status"] == "", "original clean author source tuple")
    need(actual["github_run_id"] == str(RUN) and actual["github_run_attempt"] == "1", "original first run")
    need(actual["source_count"] == 1910 and actual["phase_count"] == 60
         and actual["qualification_nodes"] == 479882, "unchanged original domain")
    for field in ("qualification_granted", "whole_cold_qualified", "whole_native_delivery_qualified",
                  "historical_qualification_reused"):
        need(actual[field] is False, "authoring is not qualification")
    need(set(actual["authored_files"]) == set(EXPECTED), "exact two authored product leaves")
    need(doc(kept["source-identity.json"]) == actual["source"], "original source identity member")
    outcomes = doc(kept["ci-outcomes.json"])
    need(outcomes["expected_head"] == HEAD and outcomes["qualification_granted"] is False,
         "original CI outcome binding")
    for label in ("inputs", "archive_payload_source", "normal_archive_author", "tracing", "preseed", "preparation"):
        need(outcomes["steps"][label] == {"outcome": "success", "conclusion": "success"}, "original step " + label)

    source_outputs = {}
    raw_tar = kept["authored-source.tar"]
    need(len(raw_tar) <= 5 << 20, "bounded original authored tar")
    with tarfile.open(fileobj=io.BytesIO(raw_tar), mode="r:") as tar:
        members = tar.getmembers()
        need(len(members) == 2 and {item.name for item in members} == set(EXPECTED), "complete two-leaf tar")
        for member in members:
            safe(member.name)
            need(member.isfile() and member.mode == 0o644 and member.size == EXPECTED[member.name]["bytes"],
                 "original authored file mode and size")
            stream = tar.extractfile(member)
            need(stream is not None, "original tar member")
            raw = stream.read(member.size + 1)
            need(pin(raw) == EXPECTED[member.name], "whole tar product pin")
            need(raw == kept["authored/" + member.name], "original tar and authored file bytes")
            record = actual["authored_files"][member.name]
            need(record["git_mode"] == "100644" and {k: record[k] for k in EXPECTED[member.name]} == EXPECTED[member.name],
                 "normal author recorded product identity")
            source_outputs[member.name] = raw

    normal = doc(kept["normal-archive-author/RESULT.json"])
    need(normal == doc(request["original_normal_result_json"]) and normal["passed"] is True,
         "normal module result versus exact log")
    need(normal["source_head"] == HEAD and normal["source_tree"] == TREE, "normal module source tuple")
    need(normal["normal_author_work_seconds"] == 120 and normal["normal_author_cleanup_seconds"] == 3,
         "original normal author budget")
    need(kept["normal-archive-author/cold_master_archive.hepta"] == source_outputs[ARCHIVE],
         "normal module complete archive output")
    owner = normal["owner"]
    receipt_raw = kept["normal-archive-author/normal-author.owner.json"]
    receipt = doc(receipt_raw)
    expected_receipt = dict(owner)
    expected_receipt.pop("receipt_sha256")
    expected_receipt.pop("supervisor_returncode")
    need(receipt == expected_receipt and owner["receipt_sha256"] == sha256(receipt_raw).hexdigest(),
         "complete original owner receipt")
    owner_request_raw = kept["normal-archive-author/normal-author.owner.json.request.json"]
    owner_request = doc(owner_request_raw)
    need(sha256(owner_request_raw).hexdigest() == owner["request_sha256"], "original owner request bytes")
    need(owner_request["qualification_seconds"] == 120 and owner_request["cleanup_seconds"] == 3
         and owner_request["deadline_ns"] == owner_request["started_ns"] + 120000000000,
         "original owner endpoint budget")
    need(owner["status"] == "OWNED_PROCESS_COMPLETED" and owner["returncode"] == 0
         and owner["supervisor_returncode"] == 0 and owner["exit_observed_before_deadline"]
         and not owner["timed_out"] and owner["cleanup"]["complete"]
         and owner["cleanup"]["observed_echild"] and owner["cleanup"]["leader_reaped"]
         and not owner["cleanup"]["errors"] and not owner["cleanup"]["remaining_direct_children"],
         "actual normal child and descendants closed")
    caller = request["normal_caller_source"].encode()
    need(pin(caller)["git_blob"] == "d3d4586fd7f26ca921f816eeaa6d686eb02b2b73", "normal caller full source")
    child = [ast.literal_eval(node.value) for node in ast.parse(caller).body
             if isinstance(node, ast.Assign) and any(isinstance(x, ast.Name) and x.id == "CHILD" for x in node.targets)]
    need(len(child) == 1 and owner_request["command"][1:5] == ["-I", "-B", "-c", child[0]]
         and len(owner_request["command"]) == 6, "actual original normal module argv")
    need(owner_request["implementation_sha256"] == request["normal_owner_source_sha256"]
         == owner["implementation_sha256"], "original owner implementation bytes")
    for label in ("stdout", "stderr"):
        raw = kept["normal-archive-author/normal-author." + label]
        need(short(raw) == normal[label], "normal whole " + label)
    need(not kept["normal-archive-author/normal-author.stderr"], "normal stderr empty")

    prep = doc(kept["preparation/report.json"])
    seeds = doc(kept["preseed/report.json"])
    for name, expected in actual["reports"].items():
        need(short(kept[name]) == expected, "whole original report " + name)
    need(prep["passed"] and seeds["passed"] and len(seeds["invocations"]) == 53
         and len(seeds["sources"]) == 14 and len(prep["calls"]) == 9, "all actual original producer calls")
    call_rows = []
    for index, row in enumerate(seeds["invocations"]):
        prefix = PurePosixPath("preseed/calls/%03d-%s" % (index, row["label"]))
        need(row["returncode"] == 0 and row["stderr"]["bytes"] == 0 and row["stdout"]["bytes"] > 0,
             "original preseed call success")
        for field, suffix in (("input", ".stdin.bin"), ("stdout", ".stdout.bin"), ("stderr", ".stderr.bin")):
            path = str(prefix.with_suffix(suffix))
            need(inventory[path] == row[field], "full original preseed stream " + path)
        call_rows.append({"index": index, "label": row["label"], "complete_streams_joined": True})
    for row in prep["calls"]:
        need(row["returncode"] == 0, "original preparation call success")
        for field in ("stdout", "stderr"):
            path = "preparation/" + row["label"] + "." + field
            need(inventory[path] == row[field], "full original preparation stream " + path)

    native = kept["preparation/native-contract-producer.stdout"]
    need(native == source_outputs[CONTRACT] and short(native) == prep["native_contract"], "native output actual contract")
    need(not kept["preparation/native-contract-producer.stderr"], "native producer stderr")
    contract = doc(native)
    wire = kept["preparation/contract-producer-input.hiascg"]
    need(wire[:8] == b"HIASCG01" and len(wire) >= 32, "original producer wire")
    metadata_size, inventory_size, reserved = struct.unpack_from("<3Q", wire, 8)
    need(reserved == 0 and len(wire) == 32 + metadata_size + inventory_size, "complete producer wire extents")
    metadata = doc(wire[32:32 + metadata_size])
    items = wire[32 + metadata_size:]
    need(items[:8] == b"HIASPI01" and struct.unpack_from("<Q", items, 8)[0] == 1910, "original source inventory header")
    at, files = 16, {}
    for index in range(1910):
        need(at + 40 <= len(items), "source inventory row extent")
        size = struct.unpack_from("<Q", items, at)[0]
        digest = items[at + 8:at + 40].hex()
        at += 40
        need(0 < size <= 4096 and at + size <= len(items), "source inventory path extent")
        name = items[at:at + size].decode("ascii")
        safe(name)
        need(name not in files, "source inventory duplicate")
        files[name] = digest
        at += size
    need(at == len(items) and files[CONTRACT] == OLD_CONTRACT_SHA, "complete inventory and old self digest")
    need(metadata["source_identity"]["files"] == {}, "producer metadata has no hand-built source map")
    expected_contract = dict(metadata)
    expected_contract["source_identity"] = dict(metadata["source_identity"])
    expected_contract["source_identity"]["files"] = {name: digest for name, digest in files.items() if name != CONTRACT}
    need(contract == expected_contract, "native result fully matches original metadata and input inventory")
    need(contract["source_identity"]["files"][ARCHIVE] == EXPECTED[ARCHIVE]["sha256"],
         "new archive in native contract")

    manifest = kept["preparation/source-manifest.hiasxm"]
    need(short(manifest) == prep["source_manifest"] and manifest[:8] == b"HIASXM01"
         and struct.unpack_from("<3Q", manifest, 8) == (1910, 1, 0), "complete actual source manifest")
    at, manifest_rows = 32, {}
    after_pins = doc(kept["preparation/after-source-pins.json"])
    for index in range(1910):
        need(at + 48 <= len(manifest), "manifest row extent")
        name_size, file_size = struct.unpack_from("<2Q", manifest, at)
        digest = manifest[at + 16:at + 48].hex()
        at += 48
        need(0 < name_size <= 4096 and at + name_size <= len(manifest), "manifest name extent")
        name = manifest[at:at + name_size].decode("ascii")
        safe(name)
        need(name not in manifest_rows, "manifest duplicate")
        row = {"bytes": file_size, "sha256": digest}
        need(after_pins[name] == row, "complete post-source original pin " + name)
        manifest_rows[name] = row
        at += name_size
    need(at == len(manifest), "complete manifest EOF")
    expected_digests = dict(contract["source_identity"]["files"])
    expected_digests[CONTRACT] = sha256(native).hexdigest()
    need({name: row["sha256"] for name, row in manifest_rows.items()} == expected_digests,
         "native contract / manifest / self output join")
    need(doc(kept["preparation/source-manifest.json"]) == expected_digests, "manifest original JSON projection")
    return {"actual_normal_source_outputs": {name: {**pin(raw), "git_mode": "100644"} for name, raw in source_outputs.items()},
            "normal_owner_complete": True, "preseed_calls_joined": call_rows, "preparation_calls_joined": len(prep["calls"]),
            "source_domain": 1910, "contract_inputs": 1909,
            "phase_count": 60, "qualification_nodes": 479882,
            "native_contract_input_output_whole_join": True,
            "whole_cold_qualified": False, "whole_native_delivery_qualified": False}


resource.setrlimit(resource.RLIMIT_AS, (268435456, 268435456))
resource.setrlimit(resource.RLIMIT_CPU, (60, 60))
signal.signal(signal.SIGALRM, alarm)
signal.alarm(180)
report = {"schema": "hepta.a3-original-native-author-artifact-readback.v1", "passed": False,
          "source_head": HEAD, "source_tree": TREE, "run_id": RUN, "job_id": JOB,
          "artifact_id": AID, "started_ns": started,
          "scope": "complete original ZIP/member reads and source joins only",
          "new_native_or_compiler_executions": 0, "provider_calls": 0,
          "file_writes_by_reader": False, "read_wall_seconds": 180,
          "address_space_bytes": 268435456, "cpu_seconds": 60,
          "original_product_wall_seconds": 180, "original_product_cleanup_seconds": 3}
code = 1
try:
    raw_input = sys.stdin.buffer.read(1048577)
    need(len(raw_input) <= 1048576, "bounded reader request")
    request = doc(raw_input)
    report["public_intent"] = request["public_intent"]
    rows, kept, expanded, headers = read_original_zip(request["metadata"])
    report["zip"] = {"bytes": ZIP_BYTES, "sha256": ZIP_SHA, "members": len(rows),
                     "expanded_bytes": expanded, "complete_members_crc_and_sha": True,
                     "whole_zip_rehashed_after_member_reads": True, "response_headers": headers}
    report["join"] = join_originals(rows, kept)
    report["retained_originals"] = {name: pin(raw) for name, raw in kept.items()}
    bundle = encoded({"schema": "hepta.a3-original-artifact-selected-bytes.v1", "source_head": HEAD,
                      "source_tree": TREE, "run_id": RUN, "job_id": JOB, "artifact_id": AID,
                      "complete_member_inventory": rows,
                      "originals_base64": {name: base64.b64encode(raw).decode("ascii") for name, raw in kept.items()}})
    compressed = gzip.compress(bundle, compresslevel=6, mtime=0)
    report["originals_payload"] = {"raw": pin(bundle), "gzip": pin(compressed),
                                  "format": "gzip JSON, each selected original lossless base64"}
    report["passed"] = True
    code = 0
except BaseException as error:
    report["error"] = {"type": type(error).__name__, "message": str(error)[:512],
                       "http_status_if_actual": getattr(error, "code", None),
                       "traceback": traceback.format_exc()}
finally:
    report["end_ns"] = time.monotonic_ns()
    report["elapsed_ns"] = report["end_ns"] - started
    usage = resource.getrusage(resource.RUSAGE_SELF)
    report["resource_usage"] = {"maxrss_kib_linux": usage.ru_maxrss, "user_cpu_s": usage.ru_utime,
                              "system_cpu_s": usage.ru_stime}
    report["self_endpoint_excludes_final_serialization_and_exit"] = True
    print("HIA_A3_READBACK_RESULT " + encoded(report).decode("ascii").rstrip("\n"), flush=True)
if code == 0:
    print("HIA_A3_ORIGINALS_GZIP_BASE64 " + base64.b64encode(compressed).decode("ascii"), flush=True)
signal.alarm(0)
raise SystemExit(code)

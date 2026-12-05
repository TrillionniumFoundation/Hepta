"""Read only the fixed diagnostic members of the original failed F4 formal ZIP.

The entire original compressed ZIP still receives its complete SHA pass. Only
explicit selected members receive expanded CRC/SHA validation; all other member
expansion is deliberately unknown. This grants no native qualification.
"""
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
import time
import traceback
import types
import zipfile

HEAD = "9aee93004823d66220334aa0157922eaa1ef8226"
TREE = "ed9a0bd801cce6457a94916478af751d33b2fd56"
RUN = 47473064789
JOB = 145525997068
AID = 15911909788
SIZE = 369557467
SHA = "d76ef81f9ca5ffa6ea99df7f4ac2616074213d82526e1819f579e28120efda59"
RANGE_GIT = "f66d4e72fe240b441e256741586e7d2d7cd470ba"
CHAIN_GIT = "acca0dc919208eb241fd03a9553017d3d3fdb4b6"
LOG_GIT = "849e12d63b295fa0d5976ddb307e53aa7ea73e22"
started = time.monotonic_ns()
deadline = started + 180000000000
resource.setrlimit(resource.RLIMIT_AS, (268435456, 268435456))
resource.setrlimit(resource.RLIMIT_CPU, (60, 60))
def timeout(*args):
    raise TimeoutError("fixed original 180-second read budget")
signal.signal(signal.SIGALRM, timeout)
signal.alarm(180)


def need(condition, message):
    if not condition:
        raise ValueError(message)


def check():
    if time.monotonic_ns() >= deadline:
        raise TimeoutError("fixed original 180-second read deadline")


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest(),
            "git_blob": sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def pairs(items):
    result = {}
    for key, value in items:
        need(key not in result, "duplicate original JSON field")
        result[key] = value
    return result


def document(raw):
    return json.loads(raw, object_pairs_hook=pairs,
                      parse_constant=lambda x: (_ for _ in ()).throw(ValueError("nonfinite JSON")))


def encoded(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False) + "\n").encode()


def safe(name):
    path = PurePosixPath(name)
    need(name and not path.is_absolute() and ".." not in path.parts
         and "\0" not in name and str(path) == name.rstrip("/"), "original member safe name")
    need(path.name != "hia_current_native_agent_loaded.py", "excluded member")
    return path


REQUIRED_MEMBERS = (
    "hia-formal-cold.native-cold.observer/build.json",
    "hia-formal-cold.native-cold.observer/native-owner.exec.trace",
    "hia-formal-cold.native-cold/cold/process-owner.receipt",
    "hia-formal-cold.native-cold/00-bootstrap.receipt",
    "hia-formal-cold.native-cold/01-cold.receipt",
)
SELECTED_MEMBER_LIMITS = {
    "hia-formal-cold.native-cold.observer/build.json": 4 << 20,
    "hia-formal-cold.native-cold.observer/native-owner.exec.trace": 16 << 20,
    "hia-formal-cold.native-cold.observer/native-owner.stdout": 4 << 20,
    "hia-formal-cold.native-cold.observer/native-owner.stderr": 4 << 20,
    "hia-formal-cold.native-cold/cold/process-owner.receipt": 1 << 20,
    "hia-formal-cold.native-cold/00-bootstrap.receipt": 1 << 20,
    "hia-formal-cold.native-cold/01-cold.receipt": 1 << 20,
    "hia-formal-cold.native-cold/00-bootstrap.stdout": 4 << 20,
    "hia-formal-cold.native-cold/00-bootstrap.stderr": 4 << 20,
    "hia-formal-cold.native-cold/01-cold.stdout": 4 << 20,
    "hia-formal-cold.native-cold/01-cold.stderr": 4 << 20,
}


def select(name, size):
    safe(name)
    need(type(size) is int and size >= 0, "original member nonnegative size")
    limit = SELECTED_MEMBER_LIMITS.get(name)
    return limit is not None and size <= limit


def selected_scope_controls():
    need(set(REQUIRED_MEMBERS) <= set(SELECTED_MEMBER_LIMITS), "fixed required subset")
    need(len(SELECTED_MEMBER_LIMITS) == 11 and len(REQUIRED_MEMBERS) == 5, "fixed selected denominator")
    for name, limit in SELECTED_MEMBER_LIMITS.items():
        need(select(name, 0) and select(name, limit), "complete selected zero and bound")
        need(not select(name, limit + 1), "oversize selected member is not silently read")
    for name in ("other/report.json", "hia-formal-cold.native-cold/cold/qualification/base/B3.flat",
                 "fresh/other/process-owner.receipt", "hia-formal-cold.native-cold.observer/other.exec.trace"):
        need(not select(name, 0), "no basename or source/executable widening")
    for name, size in (("../fresh/report.json", 0), ("/fresh/report.json", 0),
                       ("fresh/report.json", -1), ("fresh/report.json", True)):
        try:
            select(name, size)
        except ValueError:
            pass
        else:
            raise ValueError("invalid selected scope control admitted")
    return {"exact_selected_names": 11, "required_names": 5,
            "selected_boundaries": 33, "nonselected_names": 4, "refused_inputs": 4,
            "network_requests": 0, "native_executions": 0, "passed": True}


def decode_owner(name, raw):
    if len(raw) < 256 or raw[:8] != b"HIACOR01":
        return None
    words = struct.unpack_from("<32Q", raw)
    extent = len(raw) == 256 + words[16] * 40 + words[18] * 48
    order = words[4] <= words[19] <= words[23]
    cleanup = words[20] == words[19] + 3000000000 and words[23] <= words[20]
    original_limits = words[6:8] == (180, 3000000000) and words[5] == words[4] + 180000000000
    return {
        "original_member": name, "original": pin(raw), "magic": "HIACOR01",
        "format_reference_git": CHAIN_GIT, "complete_receipt_extent_matches": extent,
        "words_u64": list(words), "status_word1": words[1], "child_returncode_word9": words[9],
        "timeout_word10": words[10], "original_180_plus_3_fields_match": original_limits,
        "observed_endpoint_order": order,
        "work_elapsed_ns_if_ordered": words[19] - words[4] if order else None,
        "cleanup_elapsed_ns_if_ordered": words[23] - words[19] if order else None,
        "cleanup_deadline_fields_match": cleanup,
        "observed_cleanup_words": {str(i): words[i] for i in (11, 12, 13, 14, 15, 17, 21, 22, 24)},
        "whole_native_or_parent_qualification_granted": False,
        "scope": "decode of this exact original receipt; not a replacement owner or a private capability",
    }


report = {"schema": "hepta.f4-original-formal-selected-diagnostic-readback.v1",
          "passed": False, "source_head": HEAD, "source_tree": TREE,
          "run_id": RUN, "job_id": JOB, "artifact_id": AID,
          "started_ns": started, "deadline_ns": deadline,
          "read_work_seconds": 180, "read_cpu_seconds": 60,
          "address_space_bytes": 268435456, "native_executions": 0, "provider_calls": 0,
          "file_writes": 0, "original_product_cold_seconds": 180,
          "original_product_cleanup_seconds": 3, "phase_workers": 2, "archive_workers": 1,
          "whole_cold_qualified": False, "whole_native_delivery_qualified": False}
code, compressed, view = 1, None, None
try:
    raw_request = sys.stdin.buffer.read(1048577)
    need(0 < len(raw_request) <= 1048576, "bounded original read request")
    request = document(raw_request)
    intent = request["intent"]
    need(intent["identity"] == "hia-f4-formal-original-selected-read-20261205-b1359-v1", "original reader identity")
    need(intent["head"] == HEAD and intent["tree"] == TREE
         and intent["run"] == RUN and intent["job"] == JOB, "fixed original episode")
    argv = open("/proc/self/cmdline", "rb").read(1048576).split(b"\0")
    need(argv.count(b"-c") == 1, "exact original reader argv")
    actual_source = argv[argv.index(b"-c") + 1]
    need(pin(actual_source) == intent["reader"], "actual reader complete source")
    range_source = request["range_source"].encode()
    chain_source = request["chain_format_reference"].encode()
    original_log = request["original_job_log"].encode()
    need(pin(range_source)["git_blob"] == RANGE_GIT, "fixed complete range transport source")
    need(pin(chain_source)["git_blob"] == CHAIN_GIT, "complete original receipt format source")
    need(pin(original_log)["git_blob"] == LOG_GIT, "complete original failed job log")
    need(str(AID).encode() in original_log and str(SIZE).encode() in original_log
         and SHA.encode() in original_log, "actual original job/artifact log join")
    item = request["artifact"]
    need(item["id"] == AID and item["size_in_bytes"] == SIZE
         and item["digest"] == "sha256:" + SHA and item["expired"] is False,
         "fixed original artifact API identity")
    need(item["workflow_run"]["id"] == RUN and item["workflow_run"]["head_sha"] == HEAD,
         "fixed original artifact source tuple")
    module = types.ModuleType("original_range_transport")
    exec(compile(range_source, "<fixed-original-range-transport>", "exec"), module.__dict__)
    report["intent"] = intent
    report["original_job_log"] = pin(original_log)
    report["original_artifact_api"] = item
    report["private_request_sha256"] = sha256(raw_request).hexdigest()
    need(intent["required_members"] == list(REQUIRED_MEMBERS)
         and intent["selected_member_limits"] == SELECTED_MEMBER_LIMITS,
         "complete frozen diagnostic scope")
    report["selected_scope_controls"] = selected_scope_controls()
    view = module.OriginalArtifactRange(request["download_url"], SIZE, SHA, deadline_ns=deadline)
    print("ORIGINAL_WHOLE_ZIP_SHA_VERIFIED " + json.dumps({"bytes": SIZE, "sha256": SHA}), flush=True)
    rows, kept, total, kept_total = [], {}, 0, 0
    directory_rows = []
    with zipfile.ZipFile(view) as archive:
        infos = archive.infolist()
        need(len(infos) <= 20000 and len({i.filename for i in infos}) == len(infos),
             "bounded complete original ZIP directory")
        names = {i.filename for i in infos}
        for info in infos:
            safe(info.filename)
            need(not stat.S_ISLNK(info.external_attr >> 16), "no original ZIP symlink")
            need(info.file_size <= 512 << 20, "bounded individual declared member")
            total += info.file_size
            need(total <= 4 << 30, "original declared expanded-byte bound")
            directory_rows.append({
                "name": info.filename, "declared_bytes": info.file_size,
                "crc32_from_directory": info.CRC, "compressed_bytes": info.compress_size,
                "compression_method": info.compress_type, "flags": info.flag_bits,
                "local_header_offset": info.header_offset, "external_attr": info.external_attr,
                "directory": info.is_dir(), "expanded_crc_sha_read": False,
            })
        report["missing_required_members"] = [name for name in REQUIRED_MEMBERS if name not in names]
        report["complete_original_central_directory"] = directory_rows
        chosen = [i for i in infos if not i.is_dir() and i.filename in SELECTED_MEMBER_LIMITS]
        need(len(chosen) <= 11, "fixed diagnostic member count")
        for info in chosen:
            need(select(info.filename, info.file_size), "selected member exceeds frozen bound")
            kept_total += info.file_size
        need(kept_total <= 32 << 20, "bounded complete selected original bytes")
        for info in sorted(chosen, key=lambda i: i.header_offset):
            check()
            parts, count, digest = [], 0, sha256()
            with archive.open(info) as member:
                while True:
                    check()
                    chunk = member.read(1 << 20)
                    if not chunk:
                        break
                    count += len(chunk)
                    need(count <= info.file_size, "original selected member extent")
                    digest.update(chunk)
                    parts.append(chunk)
            need(count == info.file_size, "complete selected EOF and original ZIP CRC")
            raw = b"".join(parts)
            kept[info.filename] = raw
            row = {"name": info.filename, "bytes": count, "sha256": digest.hexdigest(),
                   "crc32": info.CRC, "compressed_bytes": info.compress_size,
                   "local_header_offset": info.header_offset, "external_attr": info.external_attr,
                   "selected_full_original_bytes": True}
            rows.append(row)
            report["completed_selected_member_readbacks"] = list(rows)
            if info.filename.endswith(".receipt"):
                print("COMPLETE_SELECTED_RECEIPT_BASE64 " + json.dumps({
                    "name": info.filename, "original": pin(raw),
                    "base64": base64.b64encode(raw).decode("ascii")}, sort_keys=True), flush=True)
        report["zip"] = {
            "bytes": SIZE, "sha256": SHA, "complete_original_compressed_sha": True,
            "complete_central_directory": True, "directory_entries": len(infos),
            "declared_expanded_bytes": total, "expanded_selected_bytes_read": kept_total,
            "selected_member_count": len(rows), "all_selected_member_crc_sha_complete": True,
            "all_member_crc_sha_complete": False,
            "unselected_member_expansion_and_crc": "UNOBSERVED",
        }
    report["transport"] = view.finish_observation()
    report["selected_originals"] = {name: pin(raw) for name, raw in kept.items()}
    owners = []
    for name, raw in kept.items():
        owner = decode_owner(name, raw)
        if owner is not None:
            owners.append(owner)
    report["original_owner_decodes"] = owners
    report["original_owner_count"] = len(owners)
    report["actual_business_result_relabelled"] = False
    report["full_source_or_executable_members_executed"] = False
    originals = encoded({
        "schema": "hepta.f4-original-formal-selected-bytes.v1",
        "source_head": HEAD, "source_tree": TREE, "run_id": RUN, "job_id": JOB,
        "artifact_id": AID, "complete_original_central_directory": directory_rows,
        "complete_selected_member_readbacks": rows,
        "all_archive_members_expanded_crc_sha_read": False,
        "original_selected_bytes_base64": {name: base64.b64encode(raw).decode("ascii") for name, raw in kept.items()},
        "original_opaque_payloads_not_decoded": True,
    })
    need(len(originals) <= 48 << 20, "original output payload bound")
    compressed = gzip.compress(originals, compresslevel=6, mtime=0)
    need(len(compressed) <= 8 << 20, "original compressed output bound")
    report["originals_payload"] = {"raw": pin(originals), "gzip": pin(compressed),
                                  "retention": "whole compressed ZIP SHA plus complete directory; only eleven fixed diagnostic names expanded; selected originals lossless; other expanded CRC/SHA unobserved"}
    report["passed"] = not report["missing_required_members"]
    report["diagnostic_scope_complete"] = report["passed"]
    code = 0 if report["passed"] else 1
except BaseException as error:
    frames = traceback.extract_tb(error.__traceback__)
    message = str(error)
    if "request" in globals() and isinstance(request, dict) and "download_url" in request:
        message = message.replace(request["download_url"], "<private artifact handoff>")
    report["error"] = {"type": type(error).__name__, "message": message[:512],
                       "http_status_if_actual": getattr(error, "code", None),
                       "frames": [{"function": f.name, "line": f.lineno} for f in frames]}
finally:
    if view is not None:
        if report["passed"] is False:
            report["partial_transport_observation"] = {
                "initial_complete_sha_bytes": view.initial_read_bytes,
                "range_bytes": view.range_read_bytes, "completed_ranges": view.range_observations,
                "sticky_failure": view.failed,
            }
        view.close()
    report["ended_ns"] = time.monotonic_ns()
    report["elapsed_ns"] = report["ended_ns"] - started
    usage = resource.getrusage(resource.RUSAGE_SELF)
    report["usage"] = {"maxrss_kib": usage.ru_maxrss, "user_s": usage.ru_utime, "system_s": usage.ru_stime}
    report["self_endpoint_excludes_final_serialization_and_exit"] = True
    raw_report = encoded(report)
    print("READBACK_RESULT_BEGIN", flush=True)
    sys.stdout.buffer.write(raw_report)
    sys.stdout.buffer.flush()
    print("READBACK_RESULT_END", flush=True)
if compressed is not None:
    print("ORIGINALS_GZIP_BASE64 " + base64.b64encode(compressed).decode("ascii"), flush=True)
signal.alarm(0)
raise SystemExit(code)

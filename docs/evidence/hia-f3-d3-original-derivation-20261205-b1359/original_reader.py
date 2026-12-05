"""Read the two original F3 derivation artifacts without executing any member.

This is the first read-only export of the fixed F3 artifacts. It never
resumes or relabels an earlier readback or product request. SHA256/CRC, all tar bytes and Git object identities are read;
unchanged F3 leaves are compared by their exact Git content addresses.
"""
import base64
from hashlib import sha1, sha256
import io
import gzip
import json
import os
from pathlib import Path, PurePosixPath
import resource
import stat
import struct
import sys
import tarfile
import time
import traceback
import urllib.parse
import urllib.request
import zipfile

HEAD = "87a3cdc42a8dcefefa2f2ccfb1ed28b7126f5cb2"
TREE = "44d1bb1819ee4655756edbfec3c11e6885897c8a"
RUN = 47459855940
JOB = 145482433738
ARTIFACTS = {
    15906892737: (508642, "17afa65164e32f65e16f4258ec63c0d6204e700af5de536d11b6e7f87c2144aa"),
    15907017547: (61903529, "49dc4bcaa6b7e13e222d54acf8abe7233d995c117038f5805ee20b316a7e7731"),
}
OBSERVER_ID = "hia-f3-d3-original-readback-20261205-b1359-v1"
MAX_EXPANDED = 4 << 30
started = time.monotonic_ns()
deadline = started + 180_000_000_000


def check_time():
    if time.monotonic_ns() >= deadline:
        raise TimeoutError("fixed read-only artifact deadline")


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest(),
            "git_blob": sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def strict_object(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("duplicate JSON key")
        out[key] = value
    return out


def doc(raw):
    return json.loads(raw, object_pairs_hook=strict_object,
                      parse_constant=lambda x: (_ for _ in ()).throw(ValueError("nonfinite JSON")))


def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2, ensure_ascii=True, allow_nan=False) + "\n").encode()


def safe_member(name):
    path = PurePosixPath(name)
    assert name and not path.is_absolute() and ".." not in path.parts
    assert path.name != "hia_current_native_agent_loaded.py", "excluded source"
    assert str(path) == name.rstrip("/")
    return path


def tree_oid(tree):
    assert tree["truncated"] is False
    rows = tree["tree"]
    assert len(rows) == len({r["path"] for r in rows})
    data = bytearray()
    for row in sorted(rows, key=lambda r: (r["path"] + ("/" if r["type"] == "tree" else "")).encode()):
        assert "/" not in row["path"] and "\0" not in row["path"]
        mode = "40000" if row["type"] == "tree" else row["mode"]
        assert mode in ("40000", "100644", "100755", "120000")
        data.extend(mode.encode() + b" " + row["path"].encode() + b"\0" + bytes.fromhex(row["sha"]))
    return sha1(b"tree " + str(len(data)).encode() + b"\0" + data).hexdigest()


def read_zip(item, wanted):
    check_time()
    artifact = item["metadata"]
    aid = artifact["id"]
    expected_size, expected_sha = ARTIFACTS[aid]
    assert artifact["size_in_bytes"] == expected_size
    assert artifact["digest"] == "sha256:" + expected_sha
    assert artifact["workflow_run"]["id"] == RUN
    assert artifact["workflow_run"]["head_sha"] == HEAD
    url = item["download_url"]
    assert urllib.parse.urlsplit(url).scheme == "https"
    buffer = io.BytesIO()
    count, digest = 0, sha256()
    with urllib.request.urlopen(url, timeout=30) as response:
        response_identity = {key: response.headers.get(key) for key in ("Content-Length", "ETag", "Last-Modified")}
        while True:
            check_time()
            block = response.read(1 << 20)
            if not block:
                break
            count += len(block)
            assert count <= expected_size
            digest.update(block)
            buffer.write(block)
    assert count == expected_size and digest.hexdigest() == expected_sha
    print(json.dumps({"stage": "whole_original_zip", "artifact": aid,
                      "bytes": count, "sha256": digest.hexdigest()}), flush=True)
    rows, retained, total = [], {}, 0
    buffer.seek(0)
    with zipfile.ZipFile(buffer) as archive:
        infos = archive.infolist()
        assert len(infos) <= 20000 and len(infos) == len({i.filename for i in infos})
        for info in infos:
            safe_member(info.filename)
            assert not stat.S_ISLNK(info.external_attr >> 16)
        for info in infos:
            check_time()
            if info.is_dir():
                continue
            assert info.file_size <= 512 << 20
            total += info.file_size
            assert total <= MAX_EXPANDED
            keep = info.filename in wanted
            raw_parts, size, h = [], 0, sha256()
            with archive.open(info) as member:
                while True:
                    check_time()
                    block = member.read(1 << 20)
                    if not block:
                        break
                    h.update(block)
                    size += len(block)
                    if keep:
                        raw_parts.append(block)
            assert size == info.file_size
            row = {"name": info.filename, "bytes": size, "sha256": h.hexdigest(),
                   "crc32": info.CRC, "compressed_bytes": info.compress_size,
                   "external_attr": info.external_attr}
            rows.append(row)
            if keep:
                raw = b"".join(raw_parts)
                assert len(raw) <= 64 << 20
                retained[info.filename] = raw
    assert wanted <= retained.keys(), "required original members absent"
    view = buffer.getbuffer()
    assert len(view) == expected_size and sha256(view).hexdigest() == expected_sha
    view.release()
    buffer.close()
    report = {"artifact": aid, "metadata": artifact, "archive": {"bytes": count, "sha256": digest.hexdigest()},
              "download_response_identity": response_identity,
              "capture_scope": "Private in-process complete byte buffer; whole SHA verified before and after all member reads. No filesystem physical identity is claimed.",
              "member_count": len(rows), "expanded_bytes": total, "members": rows,
              "all_members_complete_crc_and_sha256_read": True}
    print(json.dumps({"stage": "all_original_members", "artifact": aid,
                      "members": len(rows), "expanded_bytes": total}), flush=True)
    return report, retained

def main():
    assert sys.platform == "linux"
    assert resource.getrusage(resource.RUSAGE_SELF).ru_maxrss < 200 * 1024
    resource.setrlimit(resource.RLIMIT_AS, (256 << 20, 256 << 20))
    resource.setrlimit(resource.RLIMIT_CPU, (60, 60))
    os.umask(0o077)
    raw_request = sys.stdin.buffer.read((1 << 20) + 1)
    assert 0 < len(raw_request) <= 1 << 20
    request = doc(raw_request)
    intent = request["intent"]
    assert intent["head"] == HEAD and intent["tree"] == TREE
    assert intent["run"] == RUN and intent["job"] == JOB and intent["attempt"] == 1
    assert intent["host"] == "rog" and intent["observer_id"] == OBSERVER_ID
    assert intent["output_channel"] == "durable_job_stdout"
    assert intent["native_executions"] == intent["model_calls"] == 0
    args = Path("/proc/self/cmdline").read_bytes().split(b"\0")
    assert args.count(b"-c") == 1
    actual_code = args[args.index(b"-c") + 1]
    assert pin(actual_code)["git_blob"] == intent["reader_git_blob"]
    source = intent["source_tree_objects"]
    assert source[""]["sha"] == TREE
    for path, tree in source.items():
        assert tree_oid(tree) == tree["sha"]
        if path:
            parent, _, name = path.rpartition("/")
            ref = next(x for x in source[parent]["tree"] if x["path"] == name)
            assert ref["sha"] == tree["sha"] and ref["type"] == "tree"
    previous = intent["f3_original_leaves"]
    expected = intent["original_log_manifest"]
    assert expected["source"] == {"head": HEAD, "tree": TREE, "tracked_status": ""}
    assert expected["github_run_id"] == str(RUN) and expected["github_run_attempt"] == "1"
    assert expected["source_derivation_only"] is True
    assert expected["whole_cold_qualified"] is False and expected["whole_native_delivery_qualified"] is False
    assert len(expected["files"]) == len(previous) == 13 and expected["files"].keys() == previous.keys()
    for path, old in previous.items():
        parent, _, name = path.rpartition("/")
        leaf = next(x for x in source[parent]["tree"] if x["path"] == name)
        assert leaf == old
    items = {x["metadata"]["id"]: x for x in request["artifacts"]}
    assert set(items) == set(ARTIFACTS)
    delivery_report, delivery = read_zip(items[15906892737],
                                        {"delivery.tar", "delivery-manifest.json", "ci-outcomes.json"})
    manifest_raw = delivery["delivery-manifest.json"]
    manifest = doc(manifest_raw)
    assert manifest == expected
    outcomes = doc(delivery["ci-outcomes.json"])
    assert outcomes["expected_head"] == HEAD and outcomes["source_derivation_only"] is True
    assert outcomes["whole_cold_qualified"] is False and outcomes["whole_native_delivery_qualified"] is False
    assert all(x == {"conclusion": "success", "outcome": "success"} for x in outcomes["steps"].values())
    tar_raw = delivery["delivery.tar"]
    assert len(tar_raw) <= 5 << 20, "original bounded complete delivery tar"
    assert {k: pin(tar_raw)[k] for k in ("bytes", "sha256")} == manifest["archive"]
    original_files, new_manifests = [], {}
    with tarfile.open(fileobj=io.BytesIO(tar_raw), mode="r:") as archive:
        members = archive.getmembers()
        assert len(members) == 13 and len({m.name for m in members}) == 13
        assert {m.name for m in members} == set(manifest["files"])
        for member in members:
            check_time()
            safe_member(member.name)
            assert member.isfile() and not member.issym() and not member.islnk()
            stream = archive.extractfile(member)
            assert stream is not None
            raw = stream.read()
            item = manifest["files"][member.name]
            p = pin(raw)
            assert p == {k: item[k] for k in ("bytes", "sha256", "git_blob")}
            assert member.size == p["bytes"] and member.mode == item["mode"]
            assert item["git_mode"] == ("100755" if member.mode & 0o111 else "100644")
            old = previous[member.name]
            identical = old["sha"] == p["git_blob"]
            assert old["mode"] == item["git_mode"]
            is_manifest = member.name.endswith("/manifest.json")
            assert identical != is_manifest
            if is_manifest:
                raw.decode("utf-8")
                new_manifests[member.name] = {"content": raw.decode("utf-8"), **p}
            original_files.append({"path": member.name, **p, "tar_mode": member.mode,
                                   "git_mode": item["git_mode"], "f3_original_blob": old["sha"],
                                   "unchanged_f3_git_content_address": identical,
                                   "independent_second_reference_byte_comparison": False})
    assert len(new_manifests) == 2
    wanted = set(manifest["reports"]) | {"delivery-manifest.json", "ci-outcomes.json"}
    evidence_report, evidence = read_zip(items[15907017547], wanted)
    assert evidence["delivery-manifest.json"] == manifest_raw
    assert evidence["ci-outcomes.json"] == delivery["ci-outcomes.json"]
    reports = {}
    for name, expected_pin in manifest["reports"].items():
        raw = evidence[name]
        assert {k: pin(raw)[k] for k in ("bytes", "sha256")} == expected_pin
        reports[name] = {"pin": pin(raw), "original_member": name,
                         "complete_original_bytes_sha_verified": True}
    check_time()
    result = {
        "schema": "hepta.hia.f3-d3-original-artifact-readback.v1",
        "passed": True, "source_derivation_only": True, "whole_cold_qualified": False,
        "whole_native_delivery_qualified": False, "production_authority_changed": False,
        "head": HEAD, "tree": TREE, "run": RUN, "job": JOB, "attempt": 1,
        "original_job_log_git_blob": intent["original_job_log_git_blob"],
        "reader": pin(actual_code), "intent": pin(encoded(intent)), "private_request_pin": pin(raw_request),
        "artifacts": [{k: v for k, v in x.items() if k != "members"} for x in (delivery_report, evidence_report)], "original_delivery_manifest": manifest,
        "original_delivery_manifest_bytes": {"content": manifest_raw.decode(), **pin(manifest_raw)},
        "original_ci_outcomes_bytes": {"content": delivery["ci-outcomes.json"].decode(), **pin(delivery["ci-outcomes.json"])},
        "delivery_tar": pin(tar_raw), "delivery_files": original_files,
        "new_manifests": new_manifests, "original_reports": reports,
        "all_13_tar_members_complete_byte_read": True,
        "unchanged_f3_git_content_addresses": 11,
        "changed_original_manifests": 2,
        "unchanged_comparison_scope": "Complete original tar bytes hashed to exact F3 Git tree OIDs; no second downloaded reference byte comparison is claimed.",
        "native_executions": 0, "model_calls": 0, "qualified_parent_created": False,
        "local_unconfirmed_download_replayed_or_relabelled": False,
        "product_cold_work_budget_ns": 180_000_000_000,
        "product_cold_cleanup_budget_ns": 3_000_000_000,
        "phase_workers": 2, "archive_workers": 1,
        "prior_native_timeouts_preserved": True,
        "readonly_started_ns": started, "readonly_ended_ns": time.monotonic_ns(),
        "readonly_deadline_ns": deadline,
        "self_usage": {"user_seconds": resource.getrusage(resource.RUSAGE_SELF).ru_utime,
                       "system_seconds": resource.getrusage(resource.RUSAGE_SELF).ru_stime,
                       "maxrss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},
    }
    originals = {"schema": "hepta.f3-d3-complete-original-reports.v1",
                 "head": HEAD, "tree": TREE, "run": RUN, "job": JOB,
                 "complete_artifact_readbacks": [delivery_report, evidence_report],
                 "original_reports": {name: {"content": raw.decode("utf-8"), **pin(raw)}
                                      for name, raw in evidence.items()},
                 "original_delivery_manifest": {"content": manifest_raw.decode("utf-8"), **pin(manifest_raw)},
                 "original_ci_outcomes": {"content": delivery["ci-outcomes.json"].decode("utf-8"),
                                         **pin(delivery["ci-outcomes.json"])},
                 "new_manifests": new_manifests}
    original_raw = encoded(originals)
    compressed = gzip.compress(original_raw, mtime=0)
    assert len(original_raw) <= 8 << 20 and len(compressed) <= 1 << 20
    result["complete_original_reports_payload"] = {
        "raw_json": pin(original_raw), "gzip": pin(compressed),
        "transport": "base64 in ORIGINAL_REPORTS_GZIP_BASE64 stdout record"}
    result["output_files_created"] = 0
    result["historical_predecessor_failures_preserved"] = {
        "D2_quota_failed_job": "1a2437d0c42-e37d-c2fc",
        "D2_quota_diagnostic_job": "1a2437f54a2-e37d-c333",
        "D2_expired_handoff_evidence_git": "343960327d69c8f20c076eb76602316cbe4d59d8",
        "these_are_not_failures_of_this_first_D3_reader": True,
    }
    result["self_endpoint_excludes_final_serialization_and_exit"] = True
    result["readonly_ended_ns"] = time.monotonic_ns()
    result["self_usage"] = {"user_seconds": resource.getrusage(resource.RUSAGE_SELF).ru_utime,
                            "system_seconds": resource.getrusage(resource.RUSAGE_SELF).ru_stime,
                            "maxrss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
    check_time()
    result_raw = encoded(result)
    print("RESULT_PIN " + json.dumps(pin(result_raw), sort_keys=True), flush=True)
    sys.stdout.buffer.write(b"RESULT_BEGIN\n" + result_raw + b"RESULT_END\n")
    sys.stdout.buffer.flush()
    print("ORIGINAL_REPORTS_GZIP_BASE64 " + base64.b64encode(compressed).decode("ascii"), flush=True)
    print(json.dumps({"stage": "complete_original_readback",
                      "readonly_elapsed_ns": result["readonly_ended_ns"] - started,
                      "native_executions": 0, "whole_cold_qualified": False}), flush=True)


try:
    main()
except BaseException as error:
    frames = traceback.extract_tb(error.__traceback__)
    print(json.dumps({"stage": "original_artifact_readback_failed", "error_type": type(error).__name__,
                      "errno": getattr(error, "errno", None),
                      "frames": [{"function": x.name, "line": x.lineno} for x in frames],
                      "native_executions": 0, "whole_cold_qualified": False}), flush=True)
    raise SystemExit(1)

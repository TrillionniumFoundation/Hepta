"""Read the fixed second CI87 stage selection without replaying qualification.

The independent carrier reads the same immutable archive once. It verifies the
whole archive and retained directory before 58 exact stage-member reads and
13 presence/size-only observations. Previously recovered owner records remain
separate evidence; no archived code or qualification is executed.
"""
from __future__ import annotations

import argparse
import base64
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import stat
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
import zlib

PREFIX = "HIA_EVIDENCE_LOG_V1"
BLOCK_CHARS = 4096
RAW_UNIQUE_CAP = 2950000
DIRECTORY_CAP = 2 << 20
MANIFEST_CAP = 64 << 10
PROTOCOL_CAP = 4400000
ARCHIVE_BYTES = 61078582
ARCHIVE_SHA = "a563e6cea878b683b12532bc82687af70500411352c258573c6cda03e8e53f3f"
REPOSITORY = "TrillionniumFoundation/Hepta"
API_URL = "https://api.github.com/repos/" + REPOSITORY + "/actions/artifacts/16831938678/zip"
BRANCH = "refs/heads/audit/hia-cold-stages-readonly-a6095"
EXACT_NAMES = (
    "hia-cold.cold/qualification.evidence/phase-index.json",
    "hia-cold.cold/qualification.evidence/B0.receipt.json",
    "hia-cold.cold/qualification.evidence/B1.receipt.json",
    "hia-cold.cold/qualification.evidence/B2.receipt.json",
    "hia-cold.cold/qualification.evidence/B3.receipt.json",
    "hia-cold.cold/qualification.evidence/M1.receipt.json",
    "hia-cold.cold/qualification.evidence/M2.receipt.json",
    "hia-cold.cold/qualification.evidence/M3.receipt.json",
    "hia-cold.cold/qualification.evidence/B1.request.json",
    "hia-cold.cold/qualification.evidence/B2.request.json",
    "hia-cold.cold/qualification.evidence/B3.request.json",
    "hia-cold.cold/qualification.evidence/M1.request.json",
    "hia-cold.cold/qualification.evidence/M2.request.json",
    "hia-cold.cold/qualification.evidence/M3.request.json",
    "hia-cold.cold/qualification.evidence/phase-names-original.process.json",
    "hia-cold.cold/qualification.evidence/phase-names-modified.process.json",
    "hia-cold.cold/qualification.evidence/phase-exports-original.process.json",
    "hia-cold.cold/qualification.evidence/phase-exports-modified.process.json",
    "hia-cold.cold/qualification.evidence/phase-chain-original.process.json",
    "hia-cold.cold/qualification.evidence/phase-chain-modified.process.json",
    "hia-cold.cold/qualification.evidence/phase-signed-original.process.json",
    "hia-cold.cold/qualification.evidence/phase-signed-modified.process.json",
    "hia-cold.cold/qualification.evidence/phase-scalar-casts-original.process.json",
    "hia-cold.cold/qualification.evidence/phase-scalar-casts-modified.process.json",
    "hia-cold.cold/qualification.evidence/phase-cli-original.process.json",
    "hia-cold.cold/qualification.evidence/phase-cli-modified.process.json",
    "hia-cold.cold/qualification.evidence/phase-owned-original.process.json",
    "hia-cold.cold/qualification.evidence/phase-owned-modified.process.json",
    "hia-cold.cold/qualification.evidence/phase-capacity-original.process.json",
    "hia-cold.cold/qualification.evidence/phase-capacity-modified.process.json",
    "hia-cold.cold/qualification.evidence/phase-cfg-original.process.json",
    "hia-cold.cold/qualification.evidence/phase-cfg-modified.process.json",
    "hia-cold.cold/qualification.evidence/phase-elf-original.process.json",
    "hia-cold.cold/qualification.evidence/phase-elf-modified.process.json",
    "hia-cold.cold/qualification.evidence/phase-bulk-original.process.json",
    "hia-cold.cold/qualification.evidence/phase-bulk-modified.process.json",
    "hia-cold.cold/qualification.evidence/phase-loan-original.process.json",
    "hia-cold.cold/qualification.evidence/phase-loan-modified.process.json",
    "hia-cold.cold/qualification.evidence/phase-resource-original.process.json",
    "hia-cold.cold/qualification.evidence/phase-resource-modified.process.json",
    "hia-cold.cold/qualification.evidence/phase-tail-original.process.json",
    "hia-cold.cold/qualification.evidence/phase-tail-modified.process.json",
    "hia-cold.cold/qualification.evidence/phase-select-original.process.json",
    "hia-cold.cold/qualification.evidence/phase-select-modified.process.json",
    "hia-cold.cold/qualification.evidence/phase-effects-original.process.json",
    "hia-cold.cold/qualification.evidence/phase-effects-modified.process.json",
    "hia-cold.cold/qualification.evidence/phase-multi-original.request.json",
    "hia-cold.cold/qualification.evidence/phase-multi-modified.request.json",
    "hia-cold.cold/qualification.evidence/phase-multi-original.json",
    "hia-cold.cold/qualification.evidence/phase-multi-original.stdout.log",
    "hia-cold.cold/qualification.evidence/phase-multi-original.stderr.log",
    "hia-cold.cold/qualification.evidence/phase-multi-modified.stdout.log",
    "hia-cold.cold/qualification.evidence/phase-multi-modified.stderr.log",
    "hia-cold.cold/qualification.evidence/phase-runs/multi-modified/modified-multi-reject-loan-parent-and-child-returned-parent-first.request.json",
    "hia-cold.cold/qualification.evidence/phase-runs/multi-modified/modified-multi-reject-loan-parent-and-child-returned-parent-first.receipt.json",
    "hia-cold.cold/qualification.evidence/phase-runs/multi-modified/modified-multi-reject-loan-parent-and-child-returned-parent-first.stdout.log",
    "hia-cold.cold/qualification.evidence/phase-runs/multi-modified/modified-multi-reject-loan-parent-and-child-returned-parent-first.stderr.log",
    "hia-cold.cold/qualification.evidence/phase-runs/multi-modified/modified-multi-reject-loan-wrong-same-type-formal.input.bin",
)
METADATA_NAMES = (
    "hia-cold.cold/qualification.json",
    "hia-cold.cold/qualification.evidence/phase-multi-original.process.json",
    "hia-cold.cold/qualification.evidence/phase-multi-modified.json",
    "hia-cold.cold/qualification.evidence/phase-multi-modified.process.json",
    "hia-cold.cold/qualification.evidence/phase-runs/multi-modified/modified-multi-reject-loan-wrong-same-type-formal.request.json",
    "hia-cold.cold/qualification.evidence/phase-runs/multi-modified/modified-multi-reject-loan-wrong-same-type-formal.receipt.json",
    "hia-cold.cold/qualification.evidence/phase-runs/multi-modified/modified-multi-reject-loan-cfg-join-swaps-formal-origins.input.bin",
    "hia-cold.cold/qualification.evidence/phase-runs/multi-modified/modified-multi-reject-loan-cfg-join-swaps-formal-origins.request.json",
    "hia-cold.cold/qualification.evidence/phase-runs/multi-modified/modified-multi-reject-loan-cfg-join-swaps-formal-origins.receipt.json",
    "hia-cold.cold/qualification.evidence/phase-keyword-original.request.json",
    "hia-cold.cold/qualification.evidence/phase-keyword-modified.request.json",
    "hia-cold.cold/qualification.evidence/phase-explicit-traps-original.request.json",
    "hia-cold.cold/qualification.evidence/phase-explicit-traps-modified.request.json",
)

CONTRACT = json.loads("{\"schema\":\"hia.audit.ci87-cold-stage-reader-plan.v2\",\"enabled\":false,\"controller_parent\":\"824c0a56a5c3308d9d32e14d110ce3f90c31161f\",\"controller_tree_scope\":\"Independent three-file second-stage evidence carrier only, based on the exact completed first reader; no product workflows or product source checkout.\",\"repository\":\"TrillionniumFoundation/Hepta\",\"branch\":\"refs/heads/audit/hia-cold-stages-readonly-a6095\",\"original_run_id\":49438912749,\"original_job_id\":152182977888,\"original_source_commit\":\"97750a09f9de5728e8859a57597ae56b42575571\",\"original_artifact_id\":16831938678,\"original_artifact\":{\"bytes\":61078582,\"sha256\":\"a563e6cea878b683b12532bc82687af70500411352c258573c6cda03e8e53f3f\",\"uploaded_files_observation\":7002},\"original_log\":{\"bytes\":61241,\"sha256\":\"8c19d43096771c9571e25909b7fa35275e6d1736e2141395a6fabd972b816555\",\"git_blob\":\"09bcf29aa1d72f8b4256d644c98ad27557ce6173\"},\"complete_member_names\":[\"hia-cold.cold/qualification.evidence/phase-index.json\",\"hia-cold.cold/qualification.evidence/B0.receipt.json\",\"hia-cold.cold/qualification.evidence/B1.receipt.json\",\"hia-cold.cold/qualification.evidence/B2.receipt.json\",\"hia-cold.cold/qualification.evidence/B3.receipt.json\",\"hia-cold.cold/qualification.evidence/M1.receipt.json\",\"hia-cold.cold/qualification.evidence/M2.receipt.json\",\"hia-cold.cold/qualification.evidence/M3.receipt.json\",\"hia-cold.cold/qualification.evidence/B1.request.json\",\"hia-cold.cold/qualification.evidence/B2.request.json\",\"hia-cold.cold/qualification.evidence/B3.request.json\",\"hia-cold.cold/qualification.evidence/M1.request.json\",\"hia-cold.cold/qualification.evidence/M2.request.json\",\"hia-cold.cold/qualification.evidence/M3.request.json\",\"hia-cold.cold/qualification.evidence/phase-names-original.process.json\",\"hia-cold.cold/qualification.evidence/phase-names-modified.process.json\",\"hia-cold.cold/qualification.evidence/phase-exports-original.process.json\",\"hia-cold.cold/qualification.evidence/phase-exports-modified.process.json\",\"hia-cold.cold/qualification.evidence/phase-chain-original.process.json\",\"hia-cold.cold/qualification.evidence/phase-chain-modified.process.json\",\"hia-cold.cold/qualification.evidence/phase-signed-original.process.json\",\"hia-cold.cold/qualification.evidence/phase-signed-modified.process.json\",\"hia-cold.cold/qualification.evidence/phase-scalar-casts-original.process.json\",\"hia-cold.cold/qualification.evidence/phase-scalar-casts-modified.process.json\",\"hia-cold.cold/qualification.evidence/phase-cli-original.process.json\",\"hia-cold.cold/qualification.evidence/phase-cli-modified.process.json\",\"hia-cold.cold/qualification.evidence/phase-owned-original.process.json\",\"hia-cold.cold/qualification.evidence/phase-owned-modified.process.json\",\"hia-cold.cold/qualification.evidence/phase-capacity-original.process.json\",\"hia-cold.cold/qualification.evidence/phase-capacity-modified.process.json\",\"hia-cold.cold/qualification.evidence/phase-cfg-original.process.json\",\"hia-cold.cold/qualification.evidence/phase-cfg-modified.process.json\",\"hia-cold.cold/qualification.evidence/phase-elf-original.process.json\",\"hia-cold.cold/qualification.evidence/phase-elf-modified.process.json\",\"hia-cold.cold/qualification.evidence/phase-bulk-original.process.json\",\"hia-cold.cold/qualification.evidence/phase-bulk-modified.process.json\",\"hia-cold.cold/qualification.evidence/phase-loan-original.process.json\",\"hia-cold.cold/qualification.evidence/phase-loan-modified.process.json\",\"hia-cold.cold/qualification.evidence/phase-resource-original.process.json\",\"hia-cold.cold/qualification.evidence/phase-resource-modified.process.json\",\"hia-cold.cold/qualification.evidence/phase-tail-original.process.json\",\"hia-cold.cold/qualification.evidence/phase-tail-modified.process.json\",\"hia-cold.cold/qualification.evidence/phase-select-original.process.json\",\"hia-cold.cold/qualification.evidence/phase-select-modified.process.json\",\"hia-cold.cold/qualification.evidence/phase-effects-original.process.json\",\"hia-cold.cold/qualification.evidence/phase-effects-modified.process.json\",\"hia-cold.cold/qualification.evidence/phase-multi-original.request.json\",\"hia-cold.cold/qualification.evidence/phase-multi-modified.request.json\",\"hia-cold.cold/qualification.evidence/phase-multi-original.json\",\"hia-cold.cold/qualification.evidence/phase-multi-original.stdout.log\",\"hia-cold.cold/qualification.evidence/phase-multi-original.stderr.log\",\"hia-cold.cold/qualification.evidence/phase-multi-modified.stdout.log\",\"hia-cold.cold/qualification.evidence/phase-multi-modified.stderr.log\",\"hia-cold.cold/qualification.evidence/phase-runs/multi-modified/modified-multi-reject-loan-parent-and-child-returned-parent-first.request.json\",\"hia-cold.cold/qualification.evidence/phase-runs/multi-modified/modified-multi-reject-loan-parent-and-child-returned-parent-first.receipt.json\",\"hia-cold.cold/qualification.evidence/phase-runs/multi-modified/modified-multi-reject-loan-parent-and-child-returned-parent-first.stdout.log\",\"hia-cold.cold/qualification.evidence/phase-runs/multi-modified/modified-multi-reject-loan-parent-and-child-returned-parent-first.stderr.log\",\"hia-cold.cold/qualification.evidence/phase-runs/multi-modified/modified-multi-reject-loan-wrong-same-type-formal.input.bin\"],\"presence_and_size_only_names\":[\"hia-cold.cold/qualification.json\",\"hia-cold.cold/qualification.evidence/phase-multi-original.process.json\",\"hia-cold.cold/qualification.evidence/phase-multi-modified.json\",\"hia-cold.cold/qualification.evidence/phase-multi-modified.process.json\",\"hia-cold.cold/qualification.evidence/phase-runs/multi-modified/modified-multi-reject-loan-wrong-same-type-formal.request.json\",\"hia-cold.cold/qualification.evidence/phase-runs/multi-modified/modified-multi-reject-loan-wrong-same-type-formal.receipt.json\",\"hia-cold.cold/qualification.evidence/phase-runs/multi-modified/modified-multi-reject-loan-cfg-join-swaps-formal-origins.input.bin\",\"hia-cold.cold/qualification.evidence/phase-runs/multi-modified/modified-multi-reject-loan-cfg-join-swaps-formal-origins.request.json\",\"hia-cold.cold/qualification.evidence/phase-runs/multi-modified/modified-multi-reject-loan-cfg-join-swaps-formal-origins.receipt.json\",\"hia-cold.cold/qualification.evidence/phase-keyword-original.request.json\",\"hia-cold.cold/qualification.evidence/phase-keyword-modified.request.json\",\"hia-cold.cold/qualification.evidence/phase-explicit-traps-original.request.json\",\"hia-cold.cold/qualification.evidence/phase-explicit-traps-modified.request.json\"],\"transfer\":{\"original_artifact_zip_api_requests\":1,\"location_requests\":1,\"redirects_after_location\":0,\"retries\":0,\"job_log_endpoint_requests\":0,\"qualification_replayed\":false,\"run_artifact_provenance\":\"Exact original CI87 artifact identity and CI95 retained complete directory. This second distinct read recovers only the closed stage selection; no qualification replay or run/job metadata endpoint.\"},\"limits\":{\"reader_seconds\":180,\"http_call_seconds\":20,\"workflow_outer_seconds\":210,\"outer_cleanup_seconds\":3,\"job_minutes\":10,\"source_controls_seconds\":30,\"zip_chunk_bytes\":1048576,\"zip_entries\":10000,\"declared_uncompressed_bytes\":2147483648,\"text_file_bytes\":2950000,\"unique_text_and_directory_bytes\":2950000,\"directory_bytes\":2097152,\"manifest_bytes\":65536,\"protocol_bytes\":4400000,\"selected_original_paths\":58,\"metadata_only_paths\":13,\"name_utf8_bytes\":1024,\"block_chars\":4096},\"effects\":{\"zip_extract\":false,\"product_import\":false,\"product_execution\":false,\"native_execution\":false,\"cold_replay\":false,\"subprocess_from_reader\":false,\"ref_write\":false,\"qualification\":false},\"capture\":{\"keep_complete_original_zip\":true,\"keep_partial_transport_on_failure\":true,\"emit_complete_central_directory\":true,\"central_directory_fields\":[\"name\",\"bytes\",\"crc32\"],\"member_crc_coverage\":\"Only completely read selected stage members. All unselected member bodies remain unread; exact whole archive SHA and the retained complete directory pin are verified first.\",\"record_missing_exact_names\":true,\"oversized_or_budget_skipped_members_explicit\":true,\"text_representation\":\"Complete original UTF-8 bytes only; generated full central inventory and presence/size observations are labelled projections. Whole-body SHA deduplication and complete bounded frames; never prefix truncation.\",\"selection_intent\":\"phase-index and B0/B1/B2/B3/M1/M2/M3 receipts; six generation requests; 32 completed-family process receipts; multi family requests, available original report and four streams; last complete modified refusal four records and next 508-byte input.\",\"prior_owner_records\":\"Previously recovered complete original cold report/request/owner/request/four streams stay in CI95 and are not re-labelled as new observations.\",\"declared_selected_member_bytes_upper_bound\":803873,\"directory_plus_selected_bytes_upper_bound\":1790174},\"prior_read\":{\"controller_commit\":\"824c0a56a5c3308d9d32e14d110ce3f90c31161f\",\"controller_tree\":\"76122b9739474f031f513c6ce49c1d8b43834b18\",\"run_id\":49445846988,\"job_id\":152206696469,\"log\":{\"bytes\":1791673,\"sha256\":\"ad1e91215e60a78e5276ccc2971bd3d99d1827e1a3606f8e72d0be3585d77e50\",\"git_blob\":\"3329f1e54bdf3f096028e2e883aae9022ebfea02\"},\"manifest\":{\"bytes\":6126,\"sha256\":\"52f99e291a6b7b1f71698496437d8569a82c7720b8dc7124d1eb070f37a484a4\",\"git_blob\":\"0c39ed39e02bc82fa8d3d47dc5d382d3bec25c06\"},\"central_directory\":{\"bytes\":986301,\"sha256\":\"9d789deec70f96c0816d32e3b97494265723f1450f50ff39577f0c794d465044\",\"git_blob\":\"7aa1ab481047f588128e6e8ecd76fe95f10aa124\"},\"independent_stage_design\":{\"bytes\":28630,\"sha256\":\"aefa3cfc6e622ede8e3699472783c30e49a5fdb0dc8e115d15b8257bb9b2a461\",\"git_blob\":\"1047afa34044ea78fd689702b96694cd52b0b02c\"},\"fixed_selection\":{\"bytes\":17998,\"sha256\":\"ee0ec7898409bf8f9269773f21779ce18304009f5d581a8647828f87f31dbdd4\",\"git_blob\":\"c1599d3942834a17194e353c9982273ebfa0b592\"}}}")


class ReadFailure(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


def require(condition, code):
    if not condition:
        raise ReadFailure(code)


def check_deadline(deadline):
    require(time.monotonic() < deadline, "READER_DEADLINE_EXHAUSTED")


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode("ascii")
                                    + b"\0" + raw).hexdigest()}


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("ascii") + b"\n"


def identity(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid,
            info.st_nlink, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def write_new(path, raw, cap):
    require(len(raw) <= cap, "OUTPUT_SIZE_LIMIT")
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL
                 | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    return pin(raw)


def read_control(path, expected_sha, cap):
    require(path.is_absolute() and path.resolve(strict=True) == path,
            "CONTROL_PATH_NOT_CANONICAL")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    try:
        before = os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                and not before.st_mode & 0o022 and 0 <= before.st_size <= cap,
                "CONTROL_FILE_CONDITIONS")
        with os.fdopen(fd, "rb", closefd=False) as stream:
            raw = stream.read(cap + 1)
        require(len(raw) == before.st_size
                and identity(os.fstat(fd)) == identity(before)
                and identity(path.stat(follow_symlinks=False)) == identity(before),
                "CONTROL_CHANGED_DURING_READ")
        require(pin(raw)["sha256"] == expected_sha, "CONTROL_SHA_MISMATCH")
        return raw
    finally:
        os.close(fd)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def fresh_opener():
    # No ambient proxy or automatic redirect may carry authorization elsewhere.
    return urllib.request.build_opener(
        urllib.request.ProxyHandler({}), NoRedirect())


def api_request(token):
    return urllib.request.Request(API_URL, headers={
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "hia-ci87-cold-failure-read-a6095",
        "Authorization": "Bearer " + token,
    }, method="GET")


def location_request(location):
    parsed = urllib.parse.urlsplit(location)
    require(parsed.scheme == "https" and parsed.hostname
            and parsed.username is None and parsed.password is None
            and parsed.port in (None, 443) and not parsed.fragment,
            "REDIRECT_LOCATION_MUST_BE_HTTPS_WITHOUT_USERINFO")
    # A distinct Request/opener has no Authorization or cookies from the API.
    return urllib.request.Request(location, headers={
        "Accept": "application/octet-stream",
        "User-Agent": "hia-ci87-cold-failure-read-a6095",
    }, method="GET")


def call_timeout(deadline):
    check_deadline(deadline)
    return max(0.01, min(20.0, deadline - time.monotonic()))


def download(root, token, deadline, state):
    write_new(root / "api-requested.json", wire({
        "artifact_id": 16831938678, "run_id_from_fixed_plan": 49438912749,
        "repository": REPOSITORY, "attempt": 1,
        "request_kind": "FIXED_ARTIFACT_ZIP_ONLY", "authorization_to_api_only": True,
        "job_log_endpoint_requested": False}), 16384)
    state["original_artifact_read_attempts"] = 1
    state["api_request_attempts"] = 1
    try:
        response = fresh_opener().open(api_request(token), timeout=call_timeout(deadline))
    except urllib.error.HTTPError as response_error:
        if response_error.code != 302:
            response_error.close()
            raise ReadFailure("ARTIFACT_API_DID_NOT_RETURN_302") from None
        response = response_error
    with response:
        require(response.status == 302, "ARTIFACT_API_DID_NOT_RETURN_302")
        location = response.headers.get("Location")
    require(isinstance(location, str) and 0 < len(location) <= 16384,
            "ARTIFACT_API_LOCATION_MISSING_OR_OVERSIZED")
    request = location_request(location)
    require(not request.has_header("Authorization"), "LOCATION_AUTHORIZATION_FORBIDDEN")
    write_new(root / "api-redirect-received.json", wire({
        "status": 302, "location_https_checked": True, "location_retained": False,
        "authorization_forwarded": False}), 16384)
    write_new(root / "download-requested.json", wire({
        "attempt": 1, "authorization_present": False, "automatic_redirects": False,
        "automatic_retries": 0, "expected_bytes": ARCHIVE_BYTES}), 16384)
    state["location_request_attempts"] = 1
    partial = root / "original.zip.partial"
    fd = os.open(partial, os.O_WRONLY | os.O_CREAT | os.O_EXCL
                 | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
    digest = hashlib.sha256()
    total = 0
    with os.fdopen(fd, "wb") as output:
        # Further redirects are refused. The Location value is never serialized.
        with fresh_opener().open(request, timeout=call_timeout(deadline)) as response:
            require(response.status == 200, "LOCATION_RESPONSE_NOT_200")
            declared = response.headers.get("Content-Length")
            if declared is not None:
                require(declared.isdecimal() and int(declared) == ARCHIVE_BYTES,
                        "ARCHIVE_CONTENT_LENGTH_MISMATCH")
            while True:
                check_deadline(deadline)
                block = response.read(1 << 20)
                if not block:
                    break
                total += len(block)
                require(total <= ARCHIVE_BYTES, "ARCHIVE_EXCEEDS_FIXED_SIZE")
                output.write(block)
                digest.update(block)
                state["downloaded_bytes"] = total
            output.flush()
            os.fsync(output.fileno())
    check_deadline(deadline)
    require(total == ARCHIVE_BYTES and digest.hexdigest() == ARCHIVE_SHA,
            "ARCHIVE_SIZE_OR_SHA_MISMATCH")
    final = root / "original.zip"
    require(not final.exists(), "ORIGINAL_DESTINATION_ALREADY_EXISTS")
    partial.rename(final)
    state["original_download_verified"] = True
    state["archive"] = {"bytes": total, "sha256": digest.hexdigest()}
    write_new(root / "download-complete.json", wire({
        "bytes": total, "sha256": digest.hexdigest(), "complete": True,
        "original_artifact_downloads_this_method": 1, "job_log_endpoint_requests": 0,
        "original_qualification_replayed": False}), 16384)
    return final, location



def add_body(bodies, raw, used, cap):
    observed = pin(raw)
    previous = bodies.get(observed["sha256"])
    require(previous is None or previous == raw, "SHA_IDENTICAL_BUT_BYTES_DIFFER")
    if previous is None and used + len(raw) > cap:
        return False, observed, used
    if previous is None:
        bodies[observed["sha256"]] = raw
        used += len(raw)
    return True, observed, used


def checked_infos(archive, *, exact_count=None, count_cap=4096, total_cap=128 << 20):
    infos = archive.infolist()
    require(len(infos) <= count_cap
            and (exact_count is None or len(infos) == exact_count),
            "ZIP_ENTRY_COUNT_BOUND_OR_MISMATCH")
    names, total = set(), 0
    for info in infos:
        name = info.filename
        require(info.orig_filename == name and 0 < len(name.encode("utf-8")) <= 1024
                and "\0" not in name and "\\" not in name and not name.startswith("/"),
                "ZIP_MEMBER_NAME_OUTSIDE_BOUNDARY")
        clean = name[:-1] if info.is_dir() else name
        require(clean and all(part not in ("", ".", "..") for part in clean.split("/"))
                and name not in names, "ZIP_MEMBER_NAME_NOT_UNIQUE_CANONICAL")
        names.add(name)
        require(info.file_size >= 0 and info.compress_size >= 0,
                "ZIP_MEMBER_SIZE_INVALID")
        total += info.file_size
        require(total <= total_cap, "ZIP_DECLARED_TOTAL_BOUND")
    return infos


def member_readable(info):
    mode = (info.external_attr >> 16) & 0xffff
    return (not info.flag_bits & 1
            and stat.S_IFMT(mode) in (0, stat.S_IFREG, stat.S_IFDIR)
            and info.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED))


def select_texts(archive, infos, names, origin, deadline, protected_values,
                 records, bodies, used, observed=None):
    by_name = {info.filename: info for info in infos}
    for name in names:
        check_deadline(deadline)
        item = {"name": origin + "/" + name, "origin": origin,
                "read_complete": False, "body_emitted": False}
        records.append(item)
        info = by_name.get(name)
        if info is None:
            item["status"] = "ABSENT_EXACT_MEMBER"
            continue
        item["declared_bytes"] = info.file_size
        if observed is not None and name in observed:
            item["outer_crc_pass_pin"] = observed[name]
        if info.is_dir() or not member_readable(info):
            item["status"] = "NOT_READ_NON_TEXT_MEMBER_TYPE"
            continue
        if info.file_size > RAW_UNIQUE_CAP:
            item["status"] = "NOT_EMITTED_SINGLE_TEXT_BOUND_COMPLETE_NOT_TRUNCATED"
            continue
        try:
            raw = archive.read(info)
            require(len(raw) == info.file_size, "SELECTED_MEMBER_LENGTH_MISMATCH")
            item["read_complete"] = True
            item.update(pin(raw))
            if observed is not None and name in observed:
                require(pin(raw) == observed[name], "SELECTED_MEMBER_DIFFERS_FROM_CRC_PASS")
            raw.decode("utf-8", errors="strict")
        except (zipfile.BadZipFile, RuntimeError, UnicodeError, OSError) as error:
            item["status"] = "SELECTED_TEXT_READ_OR_UTF8_FAILED"
            item["error_type"] = type(error).__name__
            continue
        check_deadline(deadline)
        if any(secret and secret in raw for secret in protected_values):
            item["status"] = "NOT_EMITTED_CURRENT_TRANSPORT_SECRET"
            continue
        accepted, observed_pin, used = add_body(bodies, raw, used, RAW_UNIQUE_CAP)
        if not accepted:
            item["status"] = "NOT_EMITTED_UNIQUE_TEXT_BOUND_COMPLETE_NOT_TRUNCATED"
            continue
        item.update(observed_pin)
        item["status"] = "ORIGINAL_MEMBER_COMPLETE"
        item["body_emitted"] = True
    return used


def directory_observations(infos, deadline):
    rows = []
    by_name = {}
    for info in infos:
        check_deadline(deadline)
        require(len(rows) < 10000, "CENTRAL_DIRECTORY_COUNT_BOUND")
        rows.append({"name": info.filename, "bytes": info.file_size,
                     "crc32": f"{info.CRC:08x}"})
        by_name[info.filename] = info
    directory = {
        "schema": "hia.audit.ci87-central-directory.v1",
        "representation": "GENERATED_COMPLETE_CENTRAL_DIRECTORY_PROJECTION",
        "archive": {"bytes": ARCHIVE_BYTES, "sha256": ARCHIVE_SHA},
        "entries": rows, "entry_count": len(rows),
        "uploaded_files_observation": 7002,
        "all_member_bodies_read": False,
    }
    raw = wire(directory)
    require(len(raw) <= DIRECTORY_CAP, "COMPLETE_DIRECTORY_SIZE_BOUND")
    observations = []
    for name in METADATA_NAMES:
        check_deadline(deadline)
        info = by_name.get(name)
        observations.append({
            "name": name, "exists": info is not None,
            "bytes": None if info is None else info.file_size,
            "crc32": None if info is None else f"{info.CRC:08x}",
            "directory": None if info is None else info.is_dir(),
            "body_read": False,
        })
    return raw, observations


def inspect_archive(path, deadline, protected_values, state):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    records, bodies, used = [], {}, 0
    try:
        before = os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                and not before.st_mode & 0o022 and before.st_size == ARCHIVE_BYTES,
                "ORIGINAL_ARCHIVE_FILE_CONDITIONS")
        with os.fdopen(fd, "rb", closefd=False) as stream:
            digest, total = hashlib.sha256(), 0
            while True:
                check_deadline(deadline)
                block = stream.read(1 << 20)
                if not block:
                    break
                total += len(block)
                require(total <= ARCHIVE_BYTES, "ON_DISK_ARCHIVE_SIZE_BOUND")
                digest.update(block)
            require(total == ARCHIVE_BYTES and digest.hexdigest() == ARCHIVE_SHA,
                    "ON_DISK_ARCHIVE_SHA_MISMATCH")
            state["on_disk_archive_verified_before_member_read"] = True
            stream.seek(0)
            with zipfile.ZipFile(stream, "r") as archive:
                infos = checked_infos(archive, count_cap=10000, total_cap=2 << 30)
                directory_raw, metadata = directory_observations(infos, deadline)
                require(pin(directory_raw) == CONTRACT["prior_read"]["central_directory"],
                        "RETAINED_DIRECTORY_IDENTITY_DIFFERS")
                require(not any(secret and secret in directory_raw for secret in protected_values),
                        "DIRECTORY_CONTAINS_CURRENT_TRANSPORT_SECRET")
                directory_pin = write_new(path.parent / "central-directory.json",
                                          directory_raw, DIRECTORY_CAP)
                state["central_directory"] = directory_pin
                state["central_directory_entries"] = len(infos)
                metadata_raw = wire({
                    "schema": "hia.audit.ci87-presence-size.v1",
                    "representation": "GENERATED_EXACT_NAME_METADATA_ONLY",
                    "archive": {"bytes": ARCHIVE_BYTES, "sha256": ARCHIVE_SHA},
                    "observations": metadata,
                })
                state["presence_size"] = write_new(path.parent / "presence-size.json",
                                                   metadata_raw, 16384)
                accepted, observed, used = add_body(bodies, directory_raw, used, RAW_UNIQUE_CAP)
                require(accepted, "COMPLETE_DIRECTORY_BODY_BUDGET")
                records.append({
                    "name": "generated/central-directory.json", "origin": "generated",
                    "representation": "GENERATED_COMPLETE_CENTRAL_DIRECTORY_PROJECTION",
                    "read_complete": True, "body_emitted": True,
                    "status": "GENERATED_DIRECTORY_COMPLETE", **observed,
                })
                used = select_texts(archive, infos, EXACT_NAMES, "original", deadline,
                                    protected_values, records, bodies, used)
        require(identity(os.fstat(fd)) == identity(before)
                and identity(path.stat(follow_symlinks=False)) == identity(before),
                "ORIGINAL_ARCHIVE_CHANGED_DURING_READ")
        state["archive_custody_after_read"] = True
        check_deadline(deadline)
    finally:
        os.close(fd)
    require(len(records) == 59 and used <= RAW_UNIQUE_CAP, "FIXED_SELECTION_TOTAL_BOUND")
    originals = records[1:]
    unavailable = [row["name"] for row in originals if not row["body_emitted"]]
    status = ("ARCHIVE_VERIFIED_STAGE_SELECTION_AND_DIRECTORY_COMPLETE"
              if not unavailable else "ARCHIVE_VERIFIED_SELECTION_LIMITED")
    manifest = {
        "schema": "hia.audit.ci87-cold-stage-log-manifest.v2",
        "status": status, "representation": "GENERATED_SELECTION_MANIFEST",
        "repository": REPOSITORY, "original_run_id": 49438912749,
        "original_job_id": 152182977888, "original_artifact_id": 16831938678,
        "original_source_commit": "97750a09f9de5728e8859a57597ae56b42575571",
        "archive": {"bytes": ARCHIVE_BYTES, "sha256": ARCHIVE_SHA},
        "original_log": CONTRACT["original_log"],
        "prior_read": CONTRACT["prior_read"],
        "selection_intent": CONTRACT["capture"]["selection_intent"],
        "method": state.get("method"), "plan": state.get("plan"),
        "central_directory": directory_pin, "central_directory_entries": len(infos),
        "central_directory_representation": "GENERATED_COMPLETE_CENTRAL_DIRECTORY_PROJECTION",
        "files": records, "unavailable_exact_originals": unavailable,
        "presence_and_size_only": metadata,
        "unique_body_count": len(bodies), "unique_raw_bytes": used,
        "unique_raw_cap": RAW_UNIQUE_CAP, "manifest_cap": MANIFEST_CAP,
        "protocol_cap": PROTOCOL_CAP, "block_chars": BLOCK_CHARS,
        "reader_python_version": sys.version,
        "original_artifact_downloads_this_method": 1,
        "job_log_endpoint_requests_this_method": 0,
        "original_qualification_replayed": False, "qualification_result": None,
        "other_member_bodies": "NOT_READ; the complete exact original ZIP remains in capture",
        "member_crc_coverage": "Only the completely read 58 fixed selected stage members",
        "effects": {"extract": False, "product_import": False, "product_execution": False,
                    "native_execution": False, "subprocess": False, "ref_write": False},
    }
    raw_manifest = wire(manifest)
    require(len(raw_manifest) <= MANIFEST_CAP, "COMPACT_MANIFEST_SIZE_BOUND")
    require(not any(secret and secret in raw_manifest for secret in protected_values),
            "MANIFEST_CONTAINS_CURRENT_TRANSPORT_SECRET")
    state["selected_original_records"] = len(originals)
    state["unique_raw_bytes"] = used
    state["unique_body_count"] = len(bodies)
    state["text_selection_status"] = status
    return manifest, raw_manifest, bodies


def emit_blocks(kind, raw, deadline, digest=None):
    info = pin(raw)
    encoded = base64.b64encode(raw).decode("ascii")
    count = (len(encoded) + BLOCK_CHARS - 1) // BLOCK_CHARS
    check_deadline(deadline)
    if kind == "MANIFEST":
        print(f"{PREFIX} MANIFEST_BEGIN {info['bytes']} {info['sha256']} {info['git_blob']} {count}")
    else:
        if digest != info["sha256"]:
            raise ValueError("deduplicated body identity differs")
        print(f"{PREFIX} BODY_BEGIN {digest} {info['bytes']} {info['git_blob']} {count}")
    for index in range(count):
        check_deadline(deadline)
        block = encoded[index * BLOCK_CHARS:(index + 1) * BLOCK_CHARS]
        if kind == "MANIFEST":
            print(f"{PREFIX} MANIFEST_CHUNK {index} {count} {block}")
        else:
            print(f"{PREFIX} BODY_CHUNK {digest} {index} {count} {block}")
    check_deadline(deadline)
    if kind == "MANIFEST":
        print(f"{PREFIX} MANIFEST_END {info['sha256']} {count}")
    else:
        print(f"{PREFIX} BODY_END {digest} {count}")
    return info


def compose_log(manifest_raw, bodies, status, deadline):
    # Collect the small complete protocol before publishing any body lines.
    with io.StringIO() as captured:
        with contextlib.redirect_stdout(captured):
            manifest_pin = emit_blocks("MANIFEST", manifest_raw, deadline)
            for digest in sorted(bodies):
                emit_blocks("BODY", bodies[digest], deadline, digest)
            print(f"{PREFIX} END {manifest_pin['sha256']} {len(bodies)} "
                  f"{sum(len(raw) for raw in bodies.values())} {status}")
        raw = captured.getvalue().encode("ascii")
    require(len(raw) <= PROTOCOL_CAP, "COMPLETE_PROTOCOL_SIZE_BOUND")
    return raw


def validate_plan(plan):
    expected = dict(CONTRACT)
    expected["enabled"] = True
    require(wire(plan) == wire(expected), "CLOSED_PLAN_NOT_EXPLICITLY_ENABLED")


def source_controls():
    import unittest

    class ColdArtifactSourceControls(unittest.TestCase):
        def test_closed_plan_and_fixed_exact_selection(self):
            self.assertIs(CONTRACT["enabled"], False)
            with self.assertRaises(ReadFailure):
                validate_plan(CONTRACT)
            active = dict(CONTRACT)
            active["enabled"] = True
            validate_plan(active)
            changed = dict(active)
            changed["original_artifact_id"] += 1
            with self.assertRaises(ReadFailure):
                validate_plan(changed)
            self.assertEqual(len(EXACT_NAMES), 58)
            self.assertEqual(len(set(EXACT_NAMES)), 58)
            self.assertEqual(len(METADATA_NAMES), 13)
            changed = json.loads(json.dumps(active))
            changed["prior_read"]["central_directory"]["sha256"] = "0" * 64
            with self.assertRaises(ReadFailure):
                validate_plan(changed)
            self.assertEqual(CONTRACT["prior_read"]["central_directory"]["bytes"], 986301)
            self.assertLessEqual(CONTRACT["capture"]["directory_plus_selected_bytes_upper_bound"],
                                 RAW_UNIQUE_CAP)
            self.assertTrue(set(EXACT_NAMES).isdisjoint(METADATA_NAMES))
            self.assertIn("hia-cold.cold/qualification.json", METADATA_NAMES)
            self.assertEqual(CONTRACT["effects"]["cold_replay"], False)

        def test_full_directory_and_presence_do_not_read_optional_bodies(self):
            stream = io.BytesIO()
            with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_STORED) as archive:
                archive.writestr(EXACT_NAMES[0], b"ordinary report\n")
                archive.writestr(METADATA_NAMES[0], b"metadata only\n")
                archive.writestr("ordinary-unselected.bin", b"unselected")
            with zipfile.ZipFile(io.BytesIO(stream.getvalue()), "r") as archive:
                infos = checked_infos(archive, exact_count=3)
                original_open = archive.open
                def forbidden_open(*args, **kwargs):
                    self.fail("central-directory observation must not open member bodies")
                archive.open = forbidden_open
                raw, observations = directory_observations(infos, time.monotonic() + 5.0)
                archive.open = original_open
            directory = json.loads(raw)
            self.assertEqual(directory["entry_count"], 3)
            self.assertEqual([row["name"] for row in directory["entries"]],
                             [EXACT_NAMES[0], METADATA_NAMES[0], "ordinary-unselected.bin"])
            self.assertEqual(directory["entries"][0]["bytes"], len(b"ordinary report\n"))
            self.assertEqual(directory["entries"][0]["crc32"],
                             f"{zlib.crc32(b'ordinary report' + bytes([10])):08x}")
            self.assertTrue(observations[0]["exists"])
            self.assertEqual(observations[0]["bytes"], len(b"metadata only\n"))
            self.assertTrue(all(row["body_read"] is False for row in observations))
            self.assertTrue(all(row["exists"] is False for row in observations[1:]))

        def test_complete_selected_crc_and_explicit_missing_or_size_limit(self):
            stream = io.BytesIO()
            payload = b"unique ordinary complete body\n"
            with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_STORED) as archive:
                archive.writestr(EXACT_NAMES[0], payload)
                archive.writestr(EXACT_NAMES[1], b"x")
            records, bodies = [], {}
            with zipfile.ZipFile(io.BytesIO(stream.getvalue()), "r") as archive:
                infos = checked_infos(archive, exact_count=2)
                infos[1].file_size = RAW_UNIQUE_CAP + 1
                used = select_texts(archive, infos, EXACT_NAMES[:3], "original",
                                    time.monotonic() + 5.0, (), records, bodies, 0)
            self.assertEqual(used, len(payload))
            self.assertEqual(records[0]["status"], "ORIGINAL_MEMBER_COMPLETE")
            self.assertFalse(records[1]["read_complete"])
            self.assertFalse(records[1]["body_emitted"])
            self.assertEqual(records[2]["status"], "ABSENT_EXACT_MEMBER")
            damaged = bytearray(stream.getvalue())
            at = damaged.index(payload)
            damaged[at] ^= 1
            records, bodies = [], {}
            with zipfile.ZipFile(io.BytesIO(damaged), "r") as archive:
                select_texts(archive, checked_infos(archive), EXACT_NAMES[:1], "original",
                             time.monotonic() + 5.0, (), records, bodies, 0)
            self.assertEqual(records[0]["status"], "SELECTED_TEXT_READ_OR_UTF8_FAILED")
            self.assertFalse(records[0]["body_emitted"])
            self.assertEqual(bodies, {})

        def test_deduplicated_complete_bodies_never_truncate_to_fit(self):
            bodies, original = {}, b"ordinary record\n"
            accepted, original_pin, used = add_body(bodies, original, 0, len(original))
            self.assertTrue(accepted)
            again, same_pin, same_used = add_body(bodies, original, used, len(original))
            self.assertTrue(again)
            self.assertEqual((original_pin, used), (same_pin, same_used))
            accepted_next, next_pin, next_used = add_body(bodies, b"whole next record", used, used)
            self.assertFalse(accepted_next)
            self.assertEqual(next_used, used)
            self.assertEqual(next_pin, pin(b"whole next record"))
            self.assertEqual(list(bodies.values()), [original])

        def test_same_repo_request_never_forwards_authorization(self):
            api = api_request("source-control-token")
            destination = location_request("https://example.invalid/original.zip?ordinary=1")
            self.assertEqual(api.full_url,
                             "https://api.github.com/repos/TrillionniumFoundation/"
                             "Hepta/actions/artifacts/16831938678/zip")
            self.assertEqual(api.get_header("Authorization"), "Bearer source-control-token")
            self.assertFalse(destination.has_header("Authorization"))
            self.assertFalse(destination.has_header("Cookie"))
            self.assertIsNone(NoRedirect().redirect_request(None, None, 302, None, {}, None))
            for url in ("http://example.invalid/a.zip", "https://user:password@example.invalid/a.zip"):
                with self.assertRaises(ReadFailure):
                    location_request(url)

        def test_complete_protocol_roundtrips_without_partial_size_fallback(self):
            global PROTOCOL_CAP
            raw_bodies = (b"", b"ordinary\n", b"r" * 7000)
            bodies = {pin(raw)["sha256"]: raw for raw in raw_bodies}
            raw_manifest = wire({"schema": "source-control-only", "status": "CONTROL"})
            protocol = compose_log(raw_manifest, bodies, "CONTROL", time.monotonic() + 5.0)
            self.assertLessEqual(len(protocol), PROTOCOL_CAP)
            lines = protocol.decode("ascii").splitlines()
            for digest, raw in bodies.items():
                chunks = [line.split(" ")[5] for line in lines
                          if line.startswith(PREFIX + " BODY_CHUNK " + digest + " ")]
                self.assertEqual(base64.b64decode("".join(chunks), validate=True), raw)
            self.assertEqual(lines[-1], f"{PREFIX} END {pin(raw_manifest)['sha256']} "
                             f"{len(bodies)} {sum(map(len, raw_bodies))} CONTROL")
            with self.assertRaises(ReadFailure):
                compose_log(raw_manifest, bodies, "CONTROL", time.monotonic() - 1.0)
            original_cap = PROTOCOL_CAP
            try:
                PROTOCOL_CAP = 64
                captured = io.StringIO()
                with contextlib.redirect_stdout(captured):
                    with self.assertRaises(ReadFailure):
                        compose_log(raw_manifest, bodies, "CONTROL", time.monotonic() + 5.0)
                self.assertEqual(captured.getvalue(), "")
            finally:
                PROTOCOL_CAP = original_cap

    suite = unittest.defaultTestLoader.loadTestsFromTestCase(ColdArtifactSourceControls)
    expected = suite.countTestCases()
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    passed = (expected == 6 and result.testsRun == expected
              and not result.errors and not result.failures and not result.skipped
              and not result.expectedFailures and not result.unexpectedSuccesses
              and result.wasSuccessful())
    print(json.dumps({
        "schema": "hia.audit.ci87-cold-stage-source-controls.v2",
        "tests": result.testsRun, "expected": expected, "success": passed,
        "python_version": sys.version, "network_requests": 0,
        "original_artifact_reads": 0, "product_execution": False,
        "Native_execution": False, "cold_replay": False,
    }, sort_keys=True), flush=True)
    return 0 if passed else 1


def main():
    require(sys.flags.isolated == 1 and sys.dont_write_bytecode,
            "ISOLATED_BYTECODE_FREE_READER_REQUIRED")
    if sys.argv[1:] == ["--source-controls"]:
        return source_controls()
    parser = argparse.ArgumentParser()
    for option in ("plan", "plan-sha256", "reader-sha256", "evidence",
                   "controller-commit", "run-id", "run-attempt", "ref"):
        parser.add_argument("--" + option, required=True)
    args = parser.parse_args()
    began = time.monotonic()
    deadline = began + 180.0
    method_path = Path(__file__).resolve(strict=True)
    method_raw = read_control(method_path, args.reader_sha256, 128 << 10)
    plan_path = Path(args.plan)
    plan_raw = read_control(plan_path, args.plan_sha256, 64 << 10)
    validate_plan(json.loads(plan_raw))
    require(args.ref == BRANCH and args.run_attempt == "1" and args.run_id.isdecimal()
            and int(args.run_id) > 0 and len(args.controller_commit) == 40
            and all(char in "0123456789abcdef" for char in args.controller_commit),
            "FIXED_CONTROLLER_CONTEXT_REQUIRED")
    root = Path(args.evidence)
    require(root.is_absolute() and root.parent.resolve(strict=True) == root.parent
            and not os.path.lexists(root), "NEW_PRIVATE_EVIDENCE_DIRECTORY_REQUIRED")
    root.mkdir(mode=0o700)
    require(stat.S_IMODE(root.stat().st_mode) == 0o700, "EVIDENCE_MODE_REQUIRED")
    state = {
        "schema": "hia.audit.ci87-cold-stage-reader-result.v2",
        "status": "READ_NOT_COMPLETED",
        "controller_commit": args.controller_commit, "run_id": args.run_id,
        "run_attempt": 1, "ref": BRANCH, "method": pin(method_raw), "plan": pin(plan_raw),
        "original_run_id": 49438912749, "original_job_id": 152182977888,
        "original_source_commit": "97750a09f9de5728e8859a57597ae56b42575571",
        "original_artifact_id": 16831938678,
        "original_artifact_read_attempts": 0,
        "complete_original_artifact_downloads": 0,
        "job_log_endpoint_requests_this_method": 0,
        "original_qualification_replayed": False, "qualification_result": None,
        "api_request_attempts": 0, "location_request_attempts": 0, "downloaded_bytes": 0,
        "original_download_verified": False, "body_log_complete": False,
        "python_version": sys.version,
    }
    write_new(root / "start.json", wire(state), 65536)
    token = os.environ.pop("ARCHIVE_API_TOKEN", None)
    location = None
    try:
        require(isinstance(token, str) and 20 <= len(token) <= 8192
                and "\r" not in token and "\n" not in token, "API_TOKEN_NOT_AVAILABLE")
        archive_path, location = download(root, token, deadline, state)
        state["complete_original_artifact_downloads"] = 1
        manifest, manifest_raw, bodies = inspect_archive(
            archive_path, deadline, (token.encode("utf-8"), location.encode("utf-8")), state)
        write_new(root / "selection-manifest.json", manifest_raw, MANIFEST_CAP)
        body_folder = root / "text-bodies"
        body_folder.mkdir(mode=0o700)
        for digest, raw in sorted(bodies.items()):
            check_deadline(deadline)
            write_new(body_folder / (digest + ".utf8"), raw, RAW_UNIQUE_CAP)
        read_control(method_path, args.reader_sha256, 128 << 10)
        read_control(plan_path, args.plan_sha256, 64 << 10)
        state["status"] = manifest["status"]
        state["selected_text_manifest"] = pin(manifest_raw)
        protocol = compose_log(manifest_raw, bodies, manifest["status"], deadline)
        state["protocol_bytes"] = len(protocol)
        write_new(root / "read-result.json", wire(state), 65536)
        check_deadline(deadline)
        sys.stdout.write(protocol.decode("ascii"))
        sys.stdout.flush()
        check_deadline(deadline)
        state["body_log_complete"] = True
        state["seconds"] = time.monotonic() - began
        write_new(root / "result.json", wire(state), 65536)
        check_deadline(deadline)
        return 0 if manifest["status"] == "ARCHIVE_VERIFIED_STAGE_SELECTION_AND_DIRECTORY_COMPLETE" else 2
    except Exception as error:
        # Never stringify HTTP errors, requests, tokens or signed Locations.
        state["status"] = "HOLD_ORIGINAL_ARCHIVE_READ_INCOMPLETE"
        state["failure"] = {
            "type": type(error).__name__,
            "code": error.code if isinstance(error, ReadFailure) else "READER_OPERATION_FAILED",
        }
        state["seconds"] = time.monotonic() - began
        # Preserve failure only within the same original reader window.
        if time.monotonic() < deadline:
            try:
                write_new(root / "failure.json", wire(state), 65536)
            except Exception:
                pass
        print(f"{PREFIX} HOLD_ORIGINAL_ARCHIVE_READ_INCOMPLETE {state['failure']['code']}",
              file=sys.stderr, flush=True)
        return 1
    finally:
        token = None
        location = None


if __name__ == "__main__":
    try:
        exit_code = main()
    except Exception as error:
        print(f"{PREFIX} READER_PREPARATION_FAILED {type(error).__name__}",
              file=sys.stderr, flush=True)
        exit_code = 1
    raise SystemExit(exit_code)

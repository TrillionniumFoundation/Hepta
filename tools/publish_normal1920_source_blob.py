"""Publish one fixed generated source blob from an already completed artifact.

This program reads data, verifies every archived member, and uses Git blob APIs.
It never imports archived/project code, runs tests, executes a product, or writes
a Git ref. Its signed download locations and credential remain in memory only.
"""
from __future__ import annotations

import base64
import hashlib
import http.client
import io
import json
import os
from pathlib import Path
import re
import signal
import ssl
import stat
import time
from urllib.parse import urlsplit
import zipfile

REPOSITORY = "TrillionniumFoundation/Hepta"
REPOSITORY_ID = 1432132756
BRANCH = "audit/hia-current-emit64-source-blob-publish-38b4-v1"
INPUT_RUN = 49922099555
INPUT_HEAD = "4d24274d3374a2ac0ad2397f950fdea9c72d75a9"
ARTIFACT = 17058480101
MANIFEST_SHA256 = "c88e7ca0c730c4d43fbb023287f1f15f8df0573341f97270f4c395e905075ae9"
MANIFEST_BYTES = 11893
API_HOST = "api.github.com"
API_BASE = "/repos/" + REPOSITORY
RUN_PATH = API_BASE + "/actions/runs/" + str(INPUT_RUN)
ARTIFACT_PATH = API_BASE + "/actions/artifacts/" + str(ARTIFACT)
ZIP_PATH = ARTIFACT_PATH + "/zip"
BLOB_PATH = API_BASE + "/git/blobs"
SOURCE_PATH = "tests/fixtures/hia_build_profile_current_package_history_v1.json.gz"
SOURCE_PIN = {"bytes": 13539774,
              "sha256": "69cd103e10d3ea68ab460f4818e0dd468f4a65cb0e9128f9c8da9321a26cc548",
              "git_blob": "6339ef9f78636ae5663fa9a4958f4af568c37257"}
ZIP_PIN = {"bytes": 18783875,
           "sha256": "689f19f47498941407d5368ac80344695100b062a24b894d0ba4e1cabd458c4a",
           "git_blob": "0456225f2dbf98630bf4ca8b4cb43b2f498aa9cf"}
CHECKOUT_FILES = ("INPUT_ARTIFACT.json", "tools/publish_normal1920_source_blob.py",
                  ".github/workflows/publish-current-emit64-source-blob.yml")
STAT_FIELDS = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink",
               "st_size", "st_mtime_ns", "st_ctime_ns")
STEP_SECONDS = 120
REQUEST_SECONDS = 60
JSON_LIMIT = 1048576
RECEIPT_LIMIT = 32768


class Refusal(Exception):
    """Contains a fixed public reason code, never an external error message."""


def require(condition, code):
    if not condition:
        raise Refusal(code)


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def json_bytes(value):
    return (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()


def read_json(raw):
    def unique(rows):
        result = {}
        for key, value in rows:
            require(key not in result, "duplicate_json_key")
            result[key] = value
        return result
    def invalid(unused):
        raise Refusal("non_json_constant")
    return json.loads(raw, object_pairs_hook=unique, parse_constant=invalid)


def capture(path, maximum):
    path = Path(path).absolute()
    require(not any(part.is_symlink() for part in (path, *path.parents)), "redirected_local_input")
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        before = os.fstat(descriptor)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                and before.st_uid == os.geteuid() and 0 <= before.st_size <= maximum,
                "invalid_local_input")
        chunks, count = [], 0
        while True:
            raw = os.read(descriptor, min(1048576, maximum - count + 1))
            if not raw:
                break
            chunks.append(raw); count += len(raw)
            require(count <= before.st_size, "local_input_extent_changed")
        stamp = tuple(getattr(before, key) for key in STAT_FIELDS)
        require(stamp == tuple(getattr(os.fstat(descriptor), key) for key in STAT_FIELDS)
                == tuple(getattr(path.stat(follow_symlinks=False), key) for key in STAT_FIELDS)
                and count == before.st_size, "local_input_identity_changed")
        return b"".join(chunks), stamp
    finally:
        os.close(descriptor)


def write_receipt(name, raw):
    require(name in ("PUBLICATION_RESULT.json", "PUBLICATION_FAILURE.json")
            and len(raw) <= RECEIPT_LIMIT, "receipt_extent_or_name")
    descriptor = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(descriptor, "wb") as stream:
        stream.write(raw); stream.flush(); os.fsync(stream.fileno())
        os.fchmod(stream.fileno(), 0o400)
    require(capture(name, RECEIPT_LIMIT)[0] == raw, "receipt_readback")


def remaining(deadline):
    value = (deadline - time.monotonic_ns()) / 1000000000
    require(value > 0, "step_deadline")
    return min(REQUEST_SECONDS, value)


def connection(host, deadline):
    # No proxy handler, cookie jar, netrc, key-log environment, or redirect
    # machinery is involved. HTTPSConnection does not follow redirects.
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.load_default_certs()
    return http.client.HTTPSConnection(host, port=443, timeout=remaining(deadline), context=context)


def read_response(response, maximum, deadline):
    encoding = response.getheader("Content-Encoding")
    require(encoding in (None, "identity"), "unexpected_http_content_encoding")
    declared = response.getheader("Content-Length")
    if declared is not None:
        require(re.fullmatch(r"[0-9]+", declared) is not None
                and int(declared) <= maximum, "http_content_length")
    chunks, count = [], 0
    while True:
        remaining(deadline)
        raw = response.read(min(1048576, maximum - count + 1))
        if not raw:
            break
        chunks.append(raw); count += len(raw)
        require(count <= maximum, "http_body_extent")
    require(declared is None or int(declared) == count, "http_body_incomplete")
    return b"".join(chunks)


def api_call(path, token, deadline, *, body=None):
    # The only authenticated requests are these fixed repository endpoints.
    method = "GET" if body is None else "POST"
    require((method == "GET" and path in (RUN_PATH, ARTIFACT_PATH, ZIP_PATH))
            or (method == "POST" and path == BLOB_PATH), "api_route_outside_scope")
    require(body is None or len(body) <= 20 * 1048576, "blob_request_extent")
    headers = {"Authorization": "Bearer " + token, "Accept": "application/vnd.github+json",
               "Accept-Encoding": "identity", "X-GitHub-Api-Version": "2022-11-28",
               "User-Agent": "hia-normal1920-exact-source-publisher"}
    if body is not None:
        headers["Content-Type"] = "application/json"
    link = connection(API_HOST, deadline)
    try:
        link.request(method, path, body=body, headers=headers)
        response = link.getresponse()
        if path == ZIP_PATH:
            require(response.status == 302, "artifact_redirect_status")
            location = response.getheader("Location")
            validate_provider_url(location)
            return location
        require(response.status == (200 if body is None else 201), "github_api_status")
        return read_response(response, JSON_LIMIT, deadline)
    finally:
        link.close()


def validate_provider_url(value):
    require(type(value) is str and 1 <= len(value) <= 16384
            and all(32 < ord(character) < 127 for character in value), "invalid_provider_url")
    parsed = urlsplit(value)
    require(parsed.scheme == "https" and parsed.username is None and parsed.password is None
            and parsed.port in (None, 443) and not parsed.fragment, "provider_url_authority")
    host = parsed.hostname or ""
    require(host == "results-receiver.actions.githubusercontent.com"
            or re.fullmatch(r"[a-z0-9]{3,24}\.blob\.core\.windows\.net", host) is not None,
            "provider_host_outside_allowlist")
    require(parsed.path.startswith("/") and not parsed.path.startswith("//"), "provider_path")
    return host, parsed.path + ("?" + parsed.query if parsed.query else "")


def download_original(location, deadline):
    # Start a fresh unauthenticated HTTPS request at every checked hop. Never
    # copy API headers, Authorization, Referer, cookies, or signed locations.
    hosts = []
    for hop in range(2):
        host, target = validate_provider_url(location)
        hosts.append(host)
        link = connection(host, deadline)
        try:
            link.request("GET", target, headers={"Accept": "application/octet-stream",
                         "Accept-Encoding": "identity", "User-Agent": "hia-normal1920-exact-source-publisher"})
            response = link.getresponse()
            if response.status in (301, 302, 303, 307, 308):
                require(hop == 0, "provider_redirect_limit")
                location = response.getheader("Location")
                validate_provider_url(location)
                continue
            require(response.status == 200, "provider_download_status")
            raw = read_response(response, ZIP_PIN["bytes"], deadline)
            require(pin(raw) == ZIP_PIN, "complete_original_zip_pin")
            return raw, hosts
        finally:
            link.close()
    raise Refusal("provider_download_incomplete")


def admit_metadata(manifest, run_raw, artifact_raw):
    run, artifact = read_json(run_raw), read_json(artifact_raw)
    wanted = manifest["original_run"]
    require(run.get("id") == INPUT_RUN and run.get("run_attempt") == 1
            and run.get("head_sha") == INPUT_HEAD and run.get("head_branch") == wanted["head_branch"]
            and run.get("status") == "completed" and run.get("conclusion") == "success"
            and run["repository"]["id"] == REPOSITORY_ID
            and run["repository"]["full_name"] == REPOSITORY
            and run["head_repository"]["id"] == REPOSITORY_ID, "original_run_identity_or_result")
    require(artifact.get("id") == ARTIFACT and artifact.get("name") == manifest["artifact"]["name"]
            and artifact.get("expired") is False and artifact.get("size_in_bytes") == ZIP_PIN["bytes"]
            and artifact.get("digest") == "sha256:" + ZIP_PIN["sha256"]
            and artifact.get("archive_download_url") == "https://" + API_HOST + ZIP_PATH,
            "original_artifact_identity_or_digest")
    basis = artifact["workflow_run"]
    require(basis.get("id") == INPUT_RUN and basis.get("head_sha") == INPUT_HEAD
            and basis.get("head_branch") == wanted["head_branch"]
            and basis.get("repository_id") == basis.get("head_repository_id") == REPOSITORY_ID,
            "artifact_run_binding")


def verify_archive(raw, manifest):
    require(pin(raw) == ZIP_PIN, "original_zip_changed")
    wanted = manifest["members"]
    require(len(wanted) == manifest["complete_members"] == 30
            and sum(row["bytes"] for row in wanted) == manifest["expanded_member_bytes"] == 36701620,
            "complete_member_manifest")
    selected = {row["archive_path"]: row for row in manifest["outputs"]}
    require(len(selected) == 3, "three_original_source_outputs_required")
    output, total = {}, 0
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        actual = archive.infolist()
        require([row.filename for row in actual] == [row["path"] for row in wanted]
                and len({row.filename for row in actual}) == 30, "complete_zip_member_domain")
        for info, expected in zip(actual, wanted):
            name = info.filename
            require(not info.is_dir() and not info.flag_bits & 1
                    and re.fullmatch(r"[A-Za-z0-9_./-]+", name) is not None
                    and all(part not in ("", ".", "..") for part in name.split("/"))
                    and info.compress_type == zipfile.ZIP_DEFLATED, "invalid_original_zip_member")
            require((info.file_size, info.compress_size, info.CRC, info.external_attr >> 16)
                    == tuple(expected[key] for key in ("bytes", "compressed_bytes", "crc32", "mode"))
                    and stat.S_ISREG(expected["mode"]), "zip_member_metadata")
            with archive.open(info) as stream:
                body = stream.read(expected["bytes"] + 1)
                require(not stream.read(1), "zip_member_trailing_data")
            require(pin(body) == {key: expected[key] for key in ("bytes", "sha256", "git_blob")},
                    "complete_zip_member_pin")
            total += len(body)
            if name in selected:
                require(pin(body) == {key: selected[name][key] for key in ("bytes", "sha256", "git_blob")},
                        "generated_source_pin")
                output[selected[name]["path"]] = body
    require(total == 36701620 and len(output) == 3 and pin(output[SOURCE_PATH]) == SOURCE_PIN,
            "complete_source_output_binding")
    return output


def post_blob(raw, encoding, token, deadline):
    require(encoding in ("base64", "utf-8"), "blob_encoding")
    text = base64.b64encode(raw).decode("ascii") if encoding == "base64" else raw.decode("utf-8")
    body = json.dumps({"content": text, "encoding": encoding}, separators=(",", ":")).encode()
    result = read_json(api_call(BLOB_PATH, token, deadline, body=body))
    expected = pin(raw)
    require(result.get("sha") == expected["git_blob"]
            and result.get("url") == "https://" + API_HOST + BLOB_PATH + "/" + expected["git_blob"],
            "github_created_blob_identity")
    return expected


def check_event():
    require(os.environ.get("GITHUB_REPOSITORY") == REPOSITORY
            and os.environ.get("GITHUB_EVENT_NAME") == "push"
            and os.environ.get("GITHUB_REF") == "refs/heads/" + BRANCH
            and os.environ.get("GITHUB_RUN_ATTEMPT") == "1", "publisher_event_identity")
    head = os.environ.get("GITHUB_SHA", "")
    require(re.fullmatch(r"[0-9a-f]{40}", head) is not None and head != "0" * 40, "publisher_head")
    event = read_json(capture(os.environ["GITHUB_EVENT_PATH"], 2 * JSON_LIMIT)[0])
    require(event.get("created") is True and event.get("deleted") is False
            and event.get("forced") is False and event.get("after") == head
            and event.get("ref") == "refs/heads/" + BRANCH
            and event["repository"]["id"] == REPOSITORY_ID
            and event["repository"]["full_name"] == REPOSITORY, "publisher_push_is_not_first_creation")
    require(capture(".git/HEAD", 256)[0].decode().strip() == head, "checkout_is_not_exact_event_head")
    return head


def main():
    started = time.monotonic_ns(); deadline = started + STEP_SECONDS * 1000000000
    state = {"schema": "hepta.normal1920.data-publication-status.v1", "status": "FAIL",
             "stage": "local_identity", "blob_post_attempted": False,
             "blob_publication_confirmed": False, "receipt_post_attempted": False,
             "receipt_publication_confirmed": False}
    token = None
    def alarm(unused_signum, unused_frame):
        raise Refusal("step_deadline")
    signal.signal(signal.SIGALRM, alarm)
    signal.alarm(STEP_SECONDS)
    try:
        head = check_event()
        before = {name: capture(name, JSON_LIMIT) for name in CHECKOUT_FILES}
        require(len(before["INPUT_ARTIFACT.json"][0]) == MANIFEST_BYTES
                and hashlib.sha256(before["INPUT_ARTIFACT.json"][0]).hexdigest() == MANIFEST_SHA256,
                "fixed_artifact_manifest_pin")
        require(hashlib.sha256(before[CHECKOUT_FILES[1]][0]).hexdigest()
                == os.environ.get("HIA_EXPECTED_PUBLISHER_SHA256"), "fixed_publisher_source_pin")
        manifest = read_json(before["INPUT_ARTIFACT.json"][0])
        token = os.environ.pop("HIA_ARTIFACT_PUBLISH_TOKEN", None)
        require(type(token) is str and 1 <= len(token) <= 4096
                and re.fullmatch(r"[A-Za-z0-9_.-]+", token) is not None, "github_token_unavailable")
        state["stage"] = "original_metadata"
        run_raw = api_call(RUN_PATH, token, deadline)
        artifact_raw = api_call(ARTIFACT_PATH, token, deadline)
        admit_metadata(manifest, run_raw, artifact_raw)
        state["stage"] = "original_archive"
        location = api_call(ZIP_PATH, token, deadline)
        raw, provider_hosts = download_original(location, deadline)
        location = None
        outputs = verify_archive(raw, manifest)
        require(before == {name: capture(name, JSON_LIMIT) for name in CHECKOUT_FILES}, "publisher_sources_changed")
        state["stage"] = "source_blob_post"
        state["blob_post_attempted"] = True
        published = post_blob(outputs[SOURCE_PATH], "base64", token, deadline)
        state["blob_publication_confirmed"] = True
        state["source_blob"] = published
        require(before == {name: capture(name, JSON_LIMIT) for name in CHECKOUT_FILES}, "publisher_sources_changed_after_post")
        receipt = {
            "schema": "hepta.normal1920.exact-source-blob-publication.v1",
            "status": "SOURCE_BLOB_PUBLISHED", "repository": REPOSITORY,
            "publisher_head": head, "publisher_run_id": os.environ["GITHUB_RUN_ID"],
            "publisher_attempt": 1, "source_input": manifest["source_input"],
            "input_run_id": INPUT_RUN, "input_run_head": INPUT_HEAD, "artifact_id": ARTIFACT,
            "original_zip": ZIP_PIN, "complete_members_read": 30, "expanded_member_bytes": 36701620,
            "fixed_input_manifest": pin(before["INPUT_ARTIFACT.json"][0]),
            "original_run_metadata": pin(run_raw), "original_artifact_metadata": pin(artifact_raw),
            "generated_outputs": manifest["outputs"], "published_source": {"path": SOURCE_PATH, **published},
            "provider_hosts_only": provider_hosts, "authorization_forwarded_to_provider": False,
            "signed_download_location_retained": False,
            "publisher_source_pins": {name: pin(value[0]) for name, value in before.items()},
            "publisher_sources_unchanged": True, "elapsed_ns": time.monotonic_ns() - started,
            "limits": {"job_minutes": 5, "step_seconds": STEP_SECONDS, "request_seconds": REQUEST_SECONDS},
            "scope": {"source_data_only": True, "source_bytes_unchanged": True,
                      "small_source_blobs_published_by_this_call": False,
                      "project_or_target_or_native_or_tests_executed": False,
                      "git_refs_written": False, "whole_cold_qualified": False,
                      "whole_native_delivery_qualified": False}}
        receipt_raw = json_bytes(receipt)
        write_receipt("PUBLICATION_RESULT.json", receipt_raw)
        state["stage"] = "derived_receipt_post"
        state["receipt_post_attempted"] = True
        state["receipt_blob"] = post_blob(receipt_raw, "utf-8", token, deadline)
        state["receipt_publication_confirmed"] = True
        state.update(status="PASS", stage="complete", publisher_head=head)
        print(json.dumps(state, sort_keys=True))
        return 0
    except BaseException as error:
        # Never serialize the external exception, headers, response body, URL,
        # stack frame, request object, or token. A missing POST response leaves
        # publication UNKNOWN rather than claiming that no blob was written.
        state["error_type"] = type(error).__name__
        if isinstance(error, Refusal):
            state["reason_code"] = error.args[0]
        state["source_post_result_may_be_unknown"] = state["blob_post_attempted"] and not state["blob_publication_confirmed"]
        state["receipt_post_result_may_be_unknown"] = state["receipt_post_attempted"] and not state["receipt_publication_confirmed"]
        try:
            write_receipt("PUBLICATION_FAILURE.json", json_bytes(state))
        except BaseException:
            state["failure_receipt_retained"] = False
        print(json.dumps(state, sort_keys=True))
        return 1
    finally:
        signal.alarm(0)
        token = None


if __name__ == "__main__":
    raise SystemExit(main())

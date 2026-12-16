"""Prepare one fixed prior Actions artifact as local input data.

All future result identities remain unbound. A reviewed successor must bind a
real successful normal run before token access, networking, or output creation.
This program only reads authenticated GitHub and checked provider GET endpoints.
It never imports project/archive code, starts processes, writes Git objects/refs,
or grants native, construction, cold, installed, or delivery qualification.
"""
from __future__ import annotations

import argparse
import hashlib
import http.client
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import signal
import ssl
import stat
import time
from urllib.parse import urlsplit
import zipfile

REPOSITORY = "TrillionniumFoundation/Hepta"
REPOSITORY_ID = 1432132756
API_HOST = "api.github.com"
API_BASE = "/repos/" + REPOSITORY

# No runtime override exists. These are deliberately unbound together with
# every future result identity in the fixed, adjacent INPUT_ARTIFACT.json.
MANIFEST_PIN = {'bytes': 111699,
 'git_blob': 'c28c4b35ecb3f352b82a939154e8eafce4d1c675',
 'sha256': '9f8c08e64edc0ef0fcac479cbd8944ed3a75a56894530f98f57712d5905b798e'}
RUNNER_BRANCH = 'audit/hia-current-emit64-construct-export-38b4-v1'
WORKFLOW_PATH = '.github/workflows/hia-current-emit64-construct-export.yml'

STAT_FIELDS = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink",
               "st_size", "st_mtime_ns", "st_ctime_ns")
STEP_SECONDS = 120
REQUEST_SECONDS = 60
JSON_LIMIT = 1048576
MANIFEST_LIMIT = 2 * 1048576
ARCHIVE_LIMIT = 256 * 1048576
MEMBER_LIMIT = 256 * 1048576
EXPANDED_LIMIT = 1024 * 1048576
MEMBER_COUNT_LIMIT = 4096
RECEIPT_LIMIT = 32768
USER_AGENT = "hia-fixed-prior-artifact-data-transport"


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


def valid_digest(value, digits):
    return (type(value) is str and re.fullmatch("[0-9a-f]{%d}" % digits, value) is not None
            and value != "0" * digits)


def valid_pin(value, maximum, *, positive=False):
    return (type(value) is dict and set(value) == {"bytes", "sha256", "git_blob"}
            and type(value["bytes"]) is int and int(positive) <= value["bytes"] <= maximum
            and valid_digest(value["sha256"], 64) and valid_digest(value["git_blob"], 40))


def valid_relative(value):
    return (type(value) is str and re.fullmatch(r"[A-Za-z0-9_./-]+", value) is not None
            and all(part not in ("", ".", "..") for part in value.split("/")))


def admit_manifest(raw):
    require(pin(raw) == MANIFEST_PIN, "fixed_manifest_pin")
    value = read_json(raw)
    require(type(value) is dict and set(value) == {
        "schema", "run_id", "job_id", "run_attempt", "runner_head", "runner_tree",
        "source_head", "source_tree", "original_source_path", "artifact", "artifact_id",
        "members", "transport"}, "fixed_manifest_shape")
    require(value["schema"] == "hepta.actions.original-artifact-inventory.v1"
            and json_bytes(value) == raw, "fixed_manifest_encoding")
    transport = value["transport"]
    require(type(transport) is dict and set(transport) == {
        "binding_status", "repository", "repository_id", "runner_branch", "artifact_name",
        "complete_members", "expanded_member_bytes"}, "transport_manifest_shape")
    require(transport["binding_status"] == "BOUND", "future_artifact_is_unbound")
    require(transport["repository"] == REPOSITORY and transport["repository_id"] == REPOSITORY_ID,
            "input_repository_identity")
    require(all(type(value[key]) is int and value[key] > 0 for key in ("run_id", "job_id", "artifact_id"))
            and type(value["run_attempt"]) is int and value["run_attempt"] == 1,
            "input_run_job_artifact_identity")
    require(all(valid_digest(value[key], 40) for key in (
        "runner_head", "runner_tree", "source_head", "source_tree")), "input_source_or_runner_identity")
    require(valid_relative(transport["runner_branch"])
            and transport["runner_branch"].startswith("audit/")
            and type(transport["artifact_name"]) is str
            and re.fullmatch(r"[A-Za-z0-9_.-]{1,255}", transport["artifact_name"]) is not None,
            "input_branch_or_artifact_name")
    original = value["original_source_path"]
    require(type(original) is str and original.startswith("/")
            and valid_relative(original[1:]) and PurePosixPath(original).as_posix() == original,
            "original_source_locator")
    require(valid_pin(value["artifact"], ARCHIVE_LIMIT, positive=True), "fixed_archive_pin")
    wanted = value["members"]
    require(type(wanted) is list and type(transport["complete_members"]) is int
            and 1 <= transport["complete_members"] <= MEMBER_COUNT_LIMIT
            and len(wanted) == transport["complete_members"], "complete_member_count")
    names, total = set(), 0
    for row in wanted:
        require(type(row) is dict and set(row) == {
            "path", "bytes", "sha256", "git_blob", "compressed_bytes", "crc32", "mode"},
            "member_manifest_shape")
        name = row["path"]
        require(valid_relative(name) and name not in names, "member_manifest_path")
        names.add(name)
        require(valid_pin({key: row[key] for key in ("bytes", "sha256", "git_blob")}, MEMBER_LIMIT),
                "member_manifest_pin")
        require(type(row["compressed_bytes"]) is int
                and 0 <= row["compressed_bytes"] <= value["artifact"]["bytes"]
                and type(row["crc32"]) is int and 0 <= row["crc32"] <= 0xffffffff
                and type(row["mode"]) is int and 0 <= row["mode"] <= 0xffff
                and stat.S_ISREG(row["mode"]), "member_manifest_metadata")
        total += row["bytes"]
        require(total <= EXPANDED_LIMIT, "expanded_member_limit")
    require(type(transport["expanded_member_bytes"]) is int
            and total == transport["expanded_member_bytes"], "expanded_manifest_extent")
    require({"RESULT.json", "preparation/report.json", "fresh-preseed/report.json", "DRIVER.py"}
            <= names, "original_normal_receipts_missing")
    return value


def api_get(path, routes, token, deadline):
    # No caller-selectable host or method; no POST, Git blob, or ref operation.
    require(path in routes.values(), "api_route_outside_fixed_input")
    headers = {"Authorization": "Bearer " + token, "Accept": "application/vnd.github+json",
               "Accept-Encoding": "identity", "X-GitHub-Api-Version": "2022-11-28",
               "User-Agent": USER_AGENT}
    link = connection(API_HOST, deadline)
    try:
        link.request("GET", path, headers=headers)
        response = link.getresponse()
        if path == routes["zip"]:
            require(response.status == 302, "artifact_redirect_status")
            location = response.getheader("Location")
            validate_provider_url(location)
            return location
        require(response.status == 200, "github_api_status")
        return read_response(response, JSON_LIMIT, deadline)
    finally:
        link.close()


def download_original(location, expected, deadline):
    # Every checked hop starts a fresh unauthenticated request. The signed URL
    # stays in memory; API headers, response headers, and URLs are not retained.
    hosts = []
    for hop in range(2):
        host, target = validate_provider_url(location)
        hosts.append(host)
        link = connection(host, deadline)
        try:
            link.request("GET", target, headers={"Accept": "application/octet-stream",
                         "Accept-Encoding": "identity", "User-Agent": USER_AGENT})
            response = link.getresponse()
            if response.status in (301, 302, 303, 307, 308):
                require(hop == 0, "provider_redirect_limit")
                location = response.getheader("Location")
                validate_provider_url(location)
                continue
            require(response.status == 200, "provider_download_status")
            raw = read_response(response, expected["bytes"], deadline)
            require(pin(raw) == expected, "complete_original_zip_pin")
            return raw, hosts
        finally:
            link.close()
    raise Refusal("provider_download_incomplete")


def admit_metadata(manifest, routes, run_raw, artifact_raw):
    run, artifact = read_json(run_raw), read_json(artifact_raw)
    wanted = manifest["transport"]
    require(run.get("id") == manifest["run_id"] and run.get("run_attempt") == 1
            and run.get("head_sha") == manifest["runner_head"]
            and run.get("head_branch") == wanted["runner_branch"]
            and run.get("status") == "completed" and run.get("conclusion") == "success"
            and run["repository"]["id"] == REPOSITORY_ID
            and run["repository"]["full_name"] == REPOSITORY
            and run["head_repository"]["id"] == REPOSITORY_ID
            and run["head_repository"]["full_name"] == REPOSITORY, "original_run_identity_or_result")
    require(artifact.get("id") == manifest["artifact_id"]
            and artifact.get("name") == wanted["artifact_name"]
            and artifact.get("expired") is False
            and artifact.get("size_in_bytes") == manifest["artifact"]["bytes"]
            and artifact.get("digest") == "sha256:" + manifest["artifact"]["sha256"]
            and artifact.get("archive_download_url") == "https://" + API_HOST + routes["zip"],
            "original_artifact_identity_or_digest")
    basis = artifact["workflow_run"]
    require(basis.get("id") == manifest["run_id"] and basis.get("head_sha") == manifest["runner_head"]
            and basis.get("head_branch") == wanted["runner_branch"]
            and basis.get("repository_id") == basis.get("head_repository_id") == REPOSITORY_ID,
            "artifact_run_binding")


def verify_archive(raw, manifest, deadline):
    require(pin(raw) == manifest["artifact"], "original_zip_changed")
    wanted = manifest["members"]
    total = 0
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        actual = archive.infolist()
        require([row.filename for row in actual] == [row["path"] for row in wanted]
                and len(actual) == len({row.filename for row in actual}), "complete_zip_member_domain")
        for info, expected in zip(actual, wanted):
            remaining(deadline)
            require(not info.is_dir() and not info.flag_bits & 1
                    and valid_relative(info.filename)
                    and info.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED),
                    "invalid_original_zip_member")
            require((info.file_size, info.compress_size, info.CRC, info.external_attr >> 16)
                    == tuple(expected[key] for key in ("bytes", "compressed_bytes", "crc32", "mode"))
                    and stat.S_ISREG(expected["mode"]), "zip_member_metadata")
            with archive.open(info) as stream:
                body = stream.read(expected["bytes"] + 1)
                require(not stream.read(1), "zip_member_trailing_data")
            require(pin(body) == {key: expected[key] for key in ("bytes", "sha256", "git_blob")},
                    "complete_zip_member_pin")
            total += len(body)
    require(total == manifest["transport"]["expanded_member_bytes"], "complete_expanded_extent")
    return {"members": len(wanted), "expanded_bytes": total,
            "all_member_bytes_read": True, "members_extracted": False}


def check_event(root):
    require(os.environ.get("GITHUB_REPOSITORY") == REPOSITORY
            and os.environ.get("GITHUB_EVENT_NAME") == "push"
            and os.environ.get("GITHUB_REF") == "refs/heads/" + RUNNER_BRANCH
            and os.environ.get("GITHUB_RUN_ATTEMPT") == "1", "transport_event_identity")
    head = os.environ.get("GITHUB_SHA", "")
    run_id = os.environ.get("GITHUB_RUN_ID", "")
    require(valid_digest(head, 40) and re.fullmatch(r"[1-9][0-9]*", run_id) is not None,
            "transport_runner_identity")
    event_raw, unused_event_stamp = capture(os.environ["GITHUB_EVENT_PATH"], 2 * JSON_LIMIT)
    event = read_json(event_raw)
    require(event.get("created") is True and event.get("deleted") is False
            and event.get("forced") is False and event.get("after") == head
            and event.get("ref") == "refs/heads/" + RUNNER_BRANCH
            and event["repository"]["id"] == REPOSITORY_ID
            and event["repository"]["full_name"] == REPOSITORY, "transport_push_is_not_first_creation")
    head_input = capture(root / ".git/HEAD", 256)
    require(head_input[0].decode().strip() == head, "checkout_is_not_exact_event_head")
    return {"head": head, "run_id": int(run_id), "attempt": 1,
            "event_pin": pin(event_raw)}, head_input


def output_parent(output_text, root):
    output = Path(output_text)
    require(output.is_absolute() and str(output) == output_text
            and valid_relative(output_text[1:]), "output_must_be_normal_absolute_path")
    temporary = Path(os.environ.get("RUNNER_TEMP", ""))
    require(temporary.is_absolute() and output.parent == temporary
            and output != root and root not in output.parents and output not in root.parents,
            "output_must_be_new_direct_runner_temp_child")
    require(not any(part.is_symlink() for part in (temporary, *temporary.parents))
            and not output.exists() and not output.is_symlink(), "output_parent_or_existing_target")
    descriptor = os.open(temporary, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    info = os.fstat(descriptor)
    try:
        require(stat.S_ISDIR(info.st_mode) and info.st_uid == os.geteuid()
                and (info.st_dev, info.st_ino) == (temporary.lstat().st_dev, temporary.lstat().st_ino),
                "unowned_or_changed_output_parent")
        return output, descriptor, (info.st_dev, info.st_ino)
    except BaseException:
        os.close(descriptor)
        raise


def write_local(directory, descriptor, name, raw, maximum):
    require(re.fullmatch(r"[A-Za-z0-9_.-]+", name) is not None
            and name not in (".", "..") and len(raw) <= maximum, "local_output_name_or_extent")
    file_descriptor = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
                              0o600, dir_fd=descriptor)
    with os.fdopen(file_descriptor, "wb") as stream:
        stream.write(raw); stream.flush(); os.fsync(stream.fileno())
        os.fchmod(stream.fileno(), 0o400)
    observed, identity = capture(directory / name, maximum)
    require(observed == raw, "complete_local_output_readback")
    return {"path": name, **pin(raw), "physical_stamp": identity}


def main():
    started = time.monotonic_ns(); deadline = started + STEP_SECONDS * 1000000000
    state = {"schema": "hepta.fixed-prior-artifact.transport-status.v1", "status": "FAIL",
             "stage": "binding", "input_bound": False, "network_attempted": False,
             "output_created": False, "transport_complete": False,
             "project_or_target_executed": False, "git_objects_or_refs_written": False}
    token = location = None
    parent_descriptor = output_descriptor = normal_descriptor = None
    def alarm(unused_signum, unused_frame):
        raise Refusal("step_deadline")
    signal.signal(signal.SIGALRM, alarm)
    signal.alarm(STEP_SECONDS)
    try:
        # Deliberately before environment/token reads, any HTTP connection,
        # output-parent opening, or output creation.
        require(valid_pin(MANIFEST_PIN, MANIFEST_LIMIT, positive=True)
                and valid_relative(RUNNER_BRANCH) and RUNNER_BRANCH.startswith("audit/")
                and valid_relative(WORKFLOW_PATH) and WORKFLOW_PATH.startswith(".github/workflows/")
                and WORKFLOW_PATH.endswith(".yml"), "future_artifact_binding_unavailable")
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--output", required=True)
        arguments = parser.parse_args()
        root = Path(__file__).absolute().parent
        require(Path(__file__).name == "prepare_prior_artifact.py", "fixed_transport_source_path")
        names = ("INPUT_ARTIFACT.json", "observe_native_construct_export.py",
                 "prepare_prior_artifact.py", WORKFLOW_PATH)
        before = {name: capture(root / name, MANIFEST_LIMIT if name == names[0] else JSON_LIMIT)
                  for name in names}
        manifest = admit_manifest(before[names[0]][0])
        require(hashlib.sha256(before["prepare_prior_artifact.py"][0]).hexdigest()
                == os.environ.get("HIA_EXPECTED_TRANSPORT_SHA256"), "fixed_transport_source_pin")
        current, head_before = check_event(root)
        require(current["run_id"] != manifest["run_id"] and current["head"] != manifest["runner_head"],
                "prior_artifact_must_be_separate_actual_run")
        state["input_bound"] = True
        output, parent_descriptor, parent_identity = output_parent(arguments.output, root)
        routes = {"run": API_BASE + "/actions/runs/" + str(manifest["run_id"]),
                  "artifact": API_BASE + "/actions/artifacts/" + str(manifest["artifact_id"])}
        routes["zip"] = routes["artifact"] + "/zip"
        token = os.environ.pop("HIA_ARTIFACT_READ_TOKEN", None)
        require(type(token) is str and 1 <= len(token) <= 4096
                and re.fullmatch(r"[A-Za-z0-9_.-]+", token) is not None, "github_token_unavailable")
        state.update(stage="original_metadata", network_attempted=True)
        run_raw = api_get(routes["run"], routes, token, deadline)
        artifact_raw = api_get(routes["artifact"], routes, token, deadline)
        admit_metadata(manifest, routes, run_raw, artifact_raw)
        state["stage"] = "original_archive"
        location = api_get(routes["zip"], routes, token, deadline)
        archive_raw, provider_hosts = download_original(location, manifest["artifact"], deadline)
        location = token = None
        archive_review = verify_archive(archive_raw, manifest, deadline)
        require(before == {name: capture(root / name, MANIFEST_LIMIT if name == names[0] else JSON_LIMIT)
                           for name in names}, "transport_sources_changed")
        require(capture(root / ".git/HEAD", 256) == head_before, "transport_checkout_head_changed")
        require((output.parent.lstat().st_dev, output.parent.lstat().st_ino) == parent_identity,
                "output_parent_identity_changed")
        remaining(deadline)
        state["stage"] = "local_delivery"
        os.mkdir(output.name, mode=0o700, dir_fd=parent_descriptor)
        state["output_created"] = True
        output_descriptor = os.open(output.name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC,
                                    dir_fd=parent_descriptor)
        os.mkdir("normal", mode=0o700, dir_fd=output_descriptor)
        normal_descriptor = os.open("normal", os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC,
                                    dir_fd=output_descriptor)
        payloads = (
            (output / "normal", normal_descriptor, "actions-original.zip", archive_raw, ARCHIVE_LIMIT),
            (output / "normal", normal_descriptor, "ARTIFACT_MANIFEST.json", before[names[0]][0], MANIFEST_LIMIT),
            (output, output_descriptor, "ORIGINAL_RUN.json", run_raw, JSON_LIMIT),
            (output, output_descriptor, "ORIGINAL_ARTIFACT.json", artifact_raw, JSON_LIMIT),
        )
        delivered = {}
        for directory, descriptor, name, raw, maximum in payloads:
            remaining(deadline)
            row = write_local(directory, descriptor, name, raw, maximum)
            relative = str((directory / name).relative_to(output))
            row["path"] = relative
            delivered[relative] = row
        for directory, unused_descriptor, name, raw, maximum in payloads:
            observed, identity = capture(directory / name, maximum)
            relative = str((directory / name).relative_to(output))
            require(observed == raw and identity == delivered[relative]["physical_stamp"],
                    "delivered_input_changed")
        require(before == {name: capture(root / name, MANIFEST_LIMIT if name == names[0] else JSON_LIMIT)
                           for name in names}, "transport_sources_changed_after_delivery")
        require(capture(root / ".git/HEAD", 256) == head_before, "transport_head_changed_after_delivery")
        receipt = {"schema": "hepta.fixed-prior-artifact.transport-result.v1", "status": "PASS",
            "classification": "ORIGINAL_DATA_TRANSPORT_ONLY", "repository": REPOSITORY,
            "transport_runner": current, "input_run_id": manifest["run_id"],
            "input_job_id_locator": manifest["job_id"], "input_attempt": 1,
            "input_runner_head": manifest["runner_head"], "input_artifact_id": manifest["artifact_id"],
            "input_source_head": manifest["source_head"], "input_source_tree": manifest["source_tree"],
            "original_zip": manifest["artifact"], "fixed_manifest": MANIFEST_PIN,
            "archive_readback": archive_review, "delivered_files": delivered,
            "transport_sources": {name: pin(value[0]) for name, value in before.items()},
            "transport_sources_unchanged": True, "provider_hosts_only": provider_hosts,
            "authorization_forwarded_to_provider": False, "signed_download_location_retained": False,
            "job_metadata_independently_fetched": False,
            "elapsed_ns_before_receipt": time.monotonic_ns() - started,
            "limits": {"data_step_seconds": STEP_SECONDS, "request_seconds": REQUEST_SECONDS,
                       "native_owner_limits_changed": False},
            "scope": {"data_transport_only": True, "original_zip_bytes_unchanged": True,
                      "fixed_manifest_bytes_unchanged": True, "project_or_target_or_native_or_tests_executed": False,
                      "git_objects_or_refs_written": False, "prior_native_admission_replaced": False,
                      "normal_preparation_admitted": False, "construction_qualified": False,
                      "whole_cold_qualified": False, "installed_rebuild_qualified": False,
                      "whole_native_delivery_qualified": False}}
        remaining(deadline)
        # Success is written last, after every local input/source readback.
        write_local(output, output_descriptor, "TRANSPORT_RESULT.json", json_bytes(receipt), RECEIPT_LIMIT)
        state.update(status="PASS", stage="complete", transport_complete=True)
        print(json.dumps(state, sort_keys=True))
        return 0
    except BaseException as error:
        # Never serialize external exception text, URLs, request objects,
        # response bodies, headers, stack frames, or credentials.
        state["error_type"] = type(error).__name__
        if isinstance(error, Refusal):
            state["reason_code"] = error.args[0]
        print(json.dumps(state, sort_keys=True))
        return 1
    finally:
        signal.alarm(0)
        token = location = None
        for descriptor in (normal_descriptor, output_descriptor, parent_descriptor):
            if descriptor is not None:
                os.close(descriptor)


if __name__ == "__main__":
    raise SystemExit(main())

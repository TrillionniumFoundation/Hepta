"""Materialize the two fixed original artifacts for the exact048 worker producer.

This is metadata and byte supply, not cold/native/device qualification.
Unknown artifact identity refuses before download or historical path creation.
All six reviewed producer methods are reused byte-for-byte.
"""
from __future__ import annotations
import argparse
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path, PurePosixPath
import platform
import re
import signal
import stat
import subprocess
import sys
import time
import traceback
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from platform_producer_common import (
    COMMIT, TREE, FILES, SOURCE_BYTES, ROLES, TARGETS, FLAG_ORDER,
    PROFILE, OWNER_SHA, require, digest, wire, document, check_deadline,
    identity, private_directory, new_directory, read_file, exact_ref,
    save, save_json, method_inputs, git_metadata, source_snapshot,
    tool_snapshot, reject_ambient, flags, clean_env,
)

REPOSITORY = "TrillionniumFoundation/Hepta"
BRANCH = "refs/heads/audit/048-six-owner-platform-dependency-modes-a6095"
CONTROLLER_PARENT = "a229547ddc8dd7cbe84172b55db925e9620c7798"
ORIGINAL_ROOT = Path("/home/runner/work/_temp")
PYTHON_ARGV = "/opt/hostedtoolcache/Python/3.14.10/x64/bin/python"
PYTHON_RESOLVED = "/opt/hostedtoolcache/Python/3.14.10/x64/bin/python3.14"
PYTHON_PROVISION_SHA = "96fc9d39493585803a905238d5663189ef5e075ca23ed36f010aad974a7e8f87"
METHODS_SHA = "27bb3fb8fe6c2d3a6f859e550c84d7895ce0088333440c0ec36ab80e62e126ba"
NESTED_PATH = "retained-original-root/hia-cold.cold/qualification.json"
NESTED_BYTES = 33390025
NESTED_SHA = "ed3c314527fcd69d94c4d46a543525456aa933b7464e968dca3791a7c6c0e6d5"
NESTED_GIT = "157031fedf1af83297de3240f34bbc3bbc4e9128"
MAX_ZIP = 5 << 20
MAX_RAW = 32 << 20
PREPARE_SECONDS = 90
DEADLINE = None
OUTPUT = None
HTTP = []
COMMANDS = []


def remaining(cap=10.0):
    check_deadline(DEADLINE)
    return min(cap, (DEADLINE - time.monotonic_ns()) / 1e9)


def safe_relative(name):
    require(type(name) is str and name and "\\" not in name and "\0" not in name,
            "ordinary relative artifact member")
    p = PurePosixPath(name)
    require(not p.is_absolute() and p.as_posix() == name
            and all(x not in ("", ".", "..") for x in p.parts), "canonical artifact member")
    return p.parts


def make_parent(root, name):
    parts = safe_relative(name)
    parent = private_directory(root)
    for part in parts[:-1]:
        candidate = parent / part
        if not candidate.exists():
            candidate.mkdir(mode=0o700)
        parent = private_directory(candidate)
    return parent / parts[-1]


def current_ref(path, limit=64 << 20, **kwargs):
    _raw, observed = read_file(path, limit, **kwargs)
    return {key: observed[key] for key in ("path", "bytes", "sha256")}


def sha_blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def command(argv, cwd, label, env=None):
    """One bounded metadata command; group cleanup, not a descendant proof."""
    require(type(argv) is list and argv and all(type(x) is str for x in argv), "metadata argv")
    require(re.fullmatch("[a-z0-9-]+", label), "metadata command label")
    require(remaining(90) > 3, "metadata command cleanup reservation")
    folder = new_directory(OUTPUT / "commands" / label)
    p = None
    stdout = stderr = b""
    result = {"argv": argv, "cwd": str(cwd), "command_seconds": 10,
              "cleanup_seconds": 3, "timed_out": False,
              "status": "FAIL", "whole_descendant_cleanup_proved": False}
    failure = None
    try:
        p = subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
        timeout = min(10.0, remaining(90) - 3.0)
        try:
            stdout, stderr = p.communicate(timeout=timeout)
        except subprocess.TimeoutExpired as error:
            result["timed_out"] = True
            if error.output is not None:
                stdout = error.output
            if error.stderr is not None:
                stderr = error.stderr
            raise
        result.update(returncode=p.returncode, status="RETURNED", streams_complete=True)
    except BaseException as error:
        failure = error
        result.update(error_type=type(error).__name__, error=str(error), streams_complete=False)
    finally:
        cleanup_start = time.monotonic_ns()
        if p is not None and p.poll() is None:
            try:
                os.killpg(p.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            try:
                out, err = p.communicate(timeout=1.0)
                if out is not None:
                    stdout = out
                if err is not None:
                    stderr = err
            except subprocess.TimeoutExpired as error:
                if error.output is not None:
                    stdout = error.output
                if error.stderr is not None:
                    stderr = error.stderr
                try:
                    os.killpg(p.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                try:
                    left = max(0.001, 3 - (time.monotonic_ns() - cleanup_start) / 1e9)
                    out, err = p.communicate(timeout=left)
                    if out is not None:
                        stdout = out
                    if err is not None:
                        stderr = err
                except subprocess.TimeoutExpired as last:
                    if last.output is not None:
                        stdout = last.output
                    if last.stderr is not None:
                        stderr = last.stderr
                    result["cleanup_complete"] = False
        result.setdefault("cleanup_complete", p is None or p.poll() is not None)
        result["returncode"] = None if p is None else p.poll()
        result["stdout"] = save(folder / "stdout.bin", stdout)
        result["stderr"] = save(folder / "stderr.bin", stderr)
        COMMANDS.append(save_json(folder / "result.json", result))
    if failure is not None:
        raise failure
    require(result["returncode"] == 0 and result["cleanup_complete"]
            and len(stdout) <= 4 << 20 and not stderr, "metadata command failed or emitted stderr")
    check_deadline(DEADLINE)
    return stdout


def prepare_python_environment(config, result):
    """Measure first; provision only one exact file, never weaken formal read_file."""
    state = {"schema": "hepta.audit.host048-python-environment.v1", "status": "FAIL",
        "original_failure_stat_inherited": False, "original_failed_conjunct": "UNKNOWN_UNRECORDED",
        "fixed_argv": PYTHON_ARGV, "fixed_resolved": PYTHON_RESOLVED,
        "actual_uid": os.getuid(), "actual_euid": os.geteuid(),
        "actual_sudo_root_observed": None, "privileged_operation_requested": False,
        "changed_libraries": False, "changed_source": False,
        "qualification": False, "content_write_operations": 0}
    result["python_environment"] = state
    namespace = None
    before_raw = before = None
    try:
        check_deadline(DEADLINE)
        require(config.get("python_provision_helper_sha256") == PYTHON_PROVISION_SHA,
                "frozen single-file provisioning helper required")
        require(config.get("python_provision_observations") is None,
                "new runner observations must not be inherited")
        helper_path = Path(__file__).resolve().parent / "provision_hosted_python.py"
        helper_raw, helper_info = read_file(helper_path, 1 << 20)
        require(helper_info["sha256"] == PYTHON_PROVISION_SHA,
                "single-file provisioning helper bytes differ")
        state["helper"] = save(OUTPUT / "python-provision-helper.original.py", helper_raw)
        namespace = {"__name__": "_host048_python_custody_observer", "__file__": str(helper_path)}
        # The same frozen source is used for unprivileged observation and the
        # bounded sudo -n child. Its __main__ entry does not run in this namespace.
        exec(compile(helper_raw, str(helper_path), "exec"), namespace)
        state["argv_lstat"] = identity(Path(PYTHON_ARGV).lstat())
        resolved = Path(PYTHON_ARGV).resolve(strict=True)
        state["observed_resolved"] = str(resolved)
        require(str(resolved) == PYTHON_RESOLVED
                and Path(sys.executable).resolve(strict=True) == resolved,
                "only the exact original cached interpreter is eligible")
        state["before_trace"] = {}
        before_raw, before = namespace["capture"](PYTHON_RESOLVED, DEADLINE, state["before_trace"])
        state["before"] = before
        state["before_bytes"] = save(OUTPUT / "python-before.bin", before_raw)
        state["before_record"] = save_json(OUTPUT / "python-before.json", before)
        current_uid = os.geteuid()
        require(os.getuid() == current_uid and current_uid > 0,
                "ordinary isolated runner identity required")
        initially_compliant = before["stat"][3] == 0 and not before["stat"][2] & 0o022
        if not initially_compliant:
            require(os.environ.get("RUNNER_ENVIRONMENT") == "github-hosted",
                    "ownership provisioning is confined to an actual GitHub-hosted runner")
            require(before["stat"][3] in (0, current_uid) and before["stat"][5] == 1
                    and stat.S_IMODE(before["stat"][2]) in (0o755, 0o757, 0o775, 0o777),
                    "only the observed current-user/root single-link 0755-plus-write file may change")
        clean_tmp = new_directory(OUTPUT / "python-eligibility-tmp")
        closed = clean_env(clean_tmp)
        require(set(closed) == {"PATH", "LANG", "LC_ALL", "PYTHONDONTWRITEBYTECODE", "TMPDIR"},
                "exact original closed environment without GitHub credentials")
        probe = command([PYTHON_ARGV, "-B", "-c",
            "import json,os,platform,sys;print(json.dumps({'version':platform.python_version(),"
            "'implementation':platform.python_implementation(),'resolved':os.path.realpath(sys.executable)},"
            "sort_keys=True))"], OUTPUT, "clean-python-before-provision", closed)
        require(document(probe) == {"version": "3.14.10", "implementation": "CPython",
                                    "resolved": PYTHON_RESOLVED},
                "same fixed Python must work in the original closed environment before provisioning")
        state["closed_environment_before"] = {"status": "PASS", "argv_path": PYTHON_ARGV,
            "version": "3.14.10", "result_sha256": hashlib.sha256(probe).hexdigest(),
            "environment_keys": sorted(closed)}
        if initially_compliant:
            state["operation"] = "NONE_ALREADY_MATCHES_ORIGINAL_TRUSTED_PYTHON_CLASS"
            state["actual_sudo_root_observed"] = False
        else:
            state["bootstrap_alias_lstat"] = identity(Path("/usr/bin/python3").lstat())
            bootstrap = Path("/usr/bin/python3").resolve(strict=True)
            require(str(bootstrap) == "/usr/bin/python3.14", "fixed preinstalled stdlib bootstrap")
            state["root_tools"], state["root_tool_lstats"] = {}, {}
            state["sudo_alias_before_trace"] = {}
            sudo_alias = namespace["observe_sudo_alias"](DEADLINE, state["sudo_alias_before_trace"])
            state["sudo_alias_before"] = sudo_alias
            sudo = sudo_alias["resolved"]
            for label, fixed in (("bootstrap", str(bootstrap)), ("sudo", sudo)):
                state["root_tool_lstats"][label] = identity(Path(fixed).lstat())
                _tool_raw, tool = read_file(fixed, 32 << 20, trusted_python=True)
                require(tool["stat"][2] & 0o111, "root bootstrap tool must be executable")
                state["root_tools"][label] = tool
            state["sudo_alias_before_exec_trace"] = {}
            require(namespace["observe_sudo_alias"](DEADLINE, state["sudo_alias_before_exec_trace"])
                    == sudo_alias, "fixed sudo alias changed before the root request")
            request = {"schema": "hepta.audit.host048-python-root-request.v1",
                "target": PYTHON_RESOLVED, "caller_uid": current_uid, "deadline_ns": DEADLINE,
                "before": before, "bootstrap": state["root_tools"]["bootstrap"],
                "sudo": state["root_tools"]["sudo"], "sudo_alias": sudo_alias}
            request_raw = wire(request)
            state["request"] = save(OUTPUT / "python-root-request.json", request_raw)
            state["privileged_operation_requested"] = True
            state["operation"] = "ACTUAL_SUDO_SAME_FD_UID_ZERO_REMOVE_ONLY_022"
            try:
                # No shell, no env preservation and no GitHub token. The child
                # records effective UID0/SUDO_UID before its only permitted mutation.
                returned = command([sudo, "-n", "--", str(bootstrap),
                    "-I", "-S", "-B", "-c", helper_raw.decode("utf-8"),
                    request_raw.decode("utf-8")], OUTPUT, "provision-fixed-python", closed)
                child = document(returned)
                state["root_report"] = save(OUTPUT / "python-root-report.json", returned)
                require(child.get("schema") == "hepta.audit.host048-python-root-provision.v1"
                        and child.get("status") == "PROVISIONED"
                        and child.get("actual_uid") == 0 and child.get("actual_euid") == 0
                        and child.get("sudo_uid") == current_uid
                        and child.get("sudo_alias_binding") == sudo_alias
                        and child.get("original_deadline_ns") == DEADLINE
                        and child.get("before") == before
                        and child.get("final_path_matches_fd") is True
                        and child.get("content_write_operations") == 0,
                        "actual root helper must preserve the complete original before binding")
                expected_operations = []
                if before["stat"][3] != 0:
                    expected_operations.append({"operation": "fchown", "uid": 0, "gid": -1,
                                                "state": "RETURNED"})
                if before["stat"][2] & 0o022:
                    expected_operations.append({"operation": "fchmod",
                        "mode": stat.S_IMODE(before["stat"][2]) & ~0o022, "state": "RETURNED"})
                require(child.get("operations") == expected_operations,
                        "helper performed a different metadata operation")
                state["actual_sudo_root_observed"] = True
            finally:
                # On any original child failure, retain the current observation
                # when still within the same deadline. Never undo a narrowing or
                # label a partial change as a successful environment preparation.
                try:
                    check_deadline(DEADLINE)
                    state["after_trace"] = {}
                    after_raw, after = namespace["capture"](
                        PYTHON_RESOLVED, DEADLINE, state["after_trace"])
                    state["after"] = after
                    state["after_bytes"] = save(OUTPUT / "python-after.bin", after_raw)
                    state["after_record"] = save_json(OUTPUT / "python-after.json", after)
                except BaseException as error:
                    state["after_observation_error"] = {
                        "type": type(error).__name__, "message": str(error)}
            require("after" in state and "after_observation_error" not in state,
                    "complete after observation required")
            require(child.get("after") == state["after"]
                    and child.get("final_fd_stat") == state["after"]["stat"],
                    "original root report must match the unprivileged after read")
            for label, fixed in (("bootstrap", str(bootstrap)), ("sudo", sudo)):
                _tool_raw, again = read_file(fixed, 32 << 20, trusted_python=True)
                require(again == state["root_tools"][label], "root bootstrap tool changed")
            state["sudo_alias_after_trace"] = {}
            require(namespace["observe_sudo_alias"](DEADLINE, state["sudo_alias_after_trace"])
                    == sudo_alias, "fixed sudo alias changed after the root request")
        if initially_compliant:
            state["after_trace"] = {}
            after_raw, after = namespace["capture"](PYTHON_RESOLVED, DEADLINE, state["after_trace"])
            state["after"] = after
            state["after_bytes"] = save(OUTPUT / "python-after.bin", after_raw)
            state["after_record"] = save_json(OUTPUT / "python-after.json", after)
        expected = list(before["stat"])
        if not initially_compliant:
            expected[2] &= ~0o022
            expected[3] = 0
        require(after_raw == before_raw and state["after"]["bytes"] == before["bytes"]
                and state["after"]["sha256"] == before["sha256"],
                "complete executable bytes must be unchanged")
        require(state["after"]["stat"][:8] == expected[:8]
                and (state["after"]["stat"][8] == expected[8] if initially_compliant
                     else state["after"]["stat"][8] >= before["stat"][8]),
                "unexpected filesystem metadata changed")
        # This is the original formal guard. The observation/provisioning class
        # cannot authorize the producer and is never used for source/evidence.
        trusted_raw, trusted = read_file(resolved, 32 << 20, trusted_python=True)
        require(trusted_raw == before_raw and trusted == state["after"],
                "original trusted_python guard and exact after identity must both pass")
        state["status"] = "PREPARED_ORIGINAL_ROOT_CLASS"
        check_deadline(DEADLINE)
        return resolved, {key: trusted[key] for key in ("path", "bytes", "sha256")}
    except BaseException as error:
        state["status"] = "FAIL"
        state["error"] = {"type": type(error).__name__, "message": str(error),
                          "traceback": traceback.format_exc()}
        raise
    finally:
        result["python_environment_record"] = save_json(
            OUTPUT / "python-environment.original.json", state)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


OPENER = urllib.request.build_opener(NoRedirect())


def api_get(path, label, token):
    require(path.startswith("/repos/" + REPOSITORY + "/")
            and ".." not in path and "#" not in path, "same-repository fixed API")
    url = "https://api.github.com" + path
    request = urllib.request.Request(url, headers={
        "Authorization": "Bearer " + token, "Accept": "application/vnd.github+json",
        "User-Agent": "Hepta-platform-materials/1", "X-GitHub-Api-Version": "2022-11-28"})
    chunks, count = [], 0
    row = {"api_path": path, "retries": 0}
    HTTP.append(row)
    try:
        with OPENER.open(request, timeout=remaining()) as response:
            require(response.status == 200 and response.geturl() == url, "exact API response")
            while True:
                remaining()
                block = response.read(min(65536, (4 << 20) + 1 - count))
                if not block:
                    break
                count += len(block)
                require(count <= 4 << 20, "API collection exceeds4MiB")
                chunks.append(block)
        raw = b"".join(chunks)
        row.update(status=200, complete=True, raw=save(OUTPUT / "api" / (label + ".json"), raw))
        return document(raw)
    except BaseException as error:
        raw = b"".join(chunks)
        row.update(complete=False, error_type=type(error).__name__,
                   raw=save(OUTPUT / "api" / (label + ".partial"), raw))
        raise RuntimeError("fixed API capture failed: " + label + ":" + type(error).__name__) from None


def exact_collection(value, key, fixed_id):
    require(type(value) is dict and type(value.get("total_count")) is int
            and type(value.get(key)) is list and value["total_count"] == len(value[key])
            and 0 < len(value[key]) <= 100, "complete one-page original API collection")
    values = value[key]
    require(all(type(x) is dict and type(x.get("id")) is int for x in values)
            and len({x["id"] for x in values}) == len(values), "unique original collection IDs")
    selected = [x for x in values if x["id"] == fixed_id]
    require(len(selected) == 1, "exact original ID must occur once")
    return selected[0]


def check_step(job, name):
    rows = [x for x in job["steps"] if x["name"] == name]
    require(len(rows) == 1 and rows[0]["status"] == "completed"
            and rows[0]["conclusion"] == "success", "original read/upload step failed")


def artifact_identity(config, label, token):
    for key in ("artifact_id", "run_id", "job_id", "run_attempt", "zip_bytes"):
        require(type(config.get(key)) is int and config[key] > 0, "pending artifact integer")
    require(config["zip_bytes"] <= MAX_ZIP and digest(config.get("zip_sha256"))
            and digest(config.get("head_sha"), 40), "pending artifact identity")
    base = "/repos/" + REPOSITORY + "/actions/runs/" + str(config["run_id"])
    run = api_get(base + "/attempts/" + str(config["run_attempt"]), label + "-run", token)
    jobs = api_get(base + "/jobs?per_page=100", label + "-jobs", token)
    artifacts = api_get(base + "/artifacts?per_page=100", label + "-artifacts", token)
    job = exact_collection(jobs, "jobs", config["job_id"])
    artifact = exact_collection(artifacts, "artifacts", config["artifact_id"])
    require(run["id"] == config["run_id"] and run["run_attempt"] == config["run_attempt"]
            and run["repository"]["full_name"] == REPOSITORY
            and run["head_sha"] == config["head_sha"]
            and run["status"] == "completed" and run["conclusion"] == "success",
            "original material supplier run did not complete successfully")
    require(job["run_id"] == config["run_id"] and job["run_attempt"] == config["run_attempt"]
            and job["head_sha"] == config["head_sha"] and job["status"] == "completed"
            and job["conclusion"] == "success", "original material supplier job failed")
    check_step(job, config["read_step"])
    check_step(job, config["upload_step"])
    require(artifact["name"] == config["name"] and artifact["expired"] is False
            and artifact["size_in_bytes"] == config["zip_bytes"]
            and artifact["digest"] == "sha256:" + config["zip_sha256"]
            and artifact["workflow_run"]["id"] == config["run_id"]
            and artifact["workflow_run"]["head_sha"] == config["head_sha"],
            "fixed supplier artifact mismatch")
    return {"run": run["id"], "job": job["id"], "artifact": artifact["id"],
            "head_sha": run["head_sha"], "status": "ORIGINAL_SUPPLIER_SUCCESS"}


def download(config, label, token):
    path = "/repos/" + REPOSITORY + "/actions/artifacts/" + str(config["artifact_id"]) + "/zip"
    request = urllib.request.Request("https://api.github.com" + path, headers={
        "Authorization": "Bearer " + token, "Accept": "application/vnd.github+json",
        "User-Agent": "Hepta-platform-materials/1", "X-GitHub-Api-Version": "2022-11-28"})
    row = {"api_path": path, "retries": 0, "authorization_forwarded": False}
    HTTP.append(row)
    try:
        with OPENER.open(request, timeout=remaining()):
            raise ValueError("expected artifact302")
    except urllib.error.HTTPError as response:
        require(response.code == 302, "artifact API response")
        location = response.headers.get("Location")
        require(type(location) is str, "artifact redirect absent")
        parsed = urllib.parse.urlsplit(location)
        require(parsed.scheme == "https" and parsed.hostname and parsed.port in (None, 443)
                and not parsed.username and not parsed.password and not parsed.fragment
                and any(parsed.hostname.endswith(x) and parsed.hostname != x[1:]
                        for x in (".blob.core.windows.net", ".amazonaws.com")),
                "fixed API issued storage host refused")
        row["storage_host"] = parsed.hostname
    partial = OUTPUT / "transport" / (label + ".zip.partial")
    total, h = 0, hashlib.sha256()
    try:
        fd = os.open(partial, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "wb") as target:
            req = urllib.request.Request(location, headers={"User-Agent": "Hepta-platform-materials/1"})
            with OPENER.open(req, timeout=remaining()) as response:
                require(response.status == 200 and response.geturl() == location, "single storage response")
                length = response.headers.get("Content-Length")
                require(length is None or int(length) == config["zip_bytes"], "storage size")
                while True:
                    remaining()
                    block = response.read(min(65536, config["zip_bytes"] + 1 - total))
                    if not block:
                        break
                    total += len(block)
                    require(total <= config["zip_bytes"], "fixed ZIP overflow")
                    h.update(block)
                    target.write(block)
            target.flush()
            os.fsync(target.fileno())
    except BaseException as error:
        row.update(complete=False, bytes=total, prefix_sha256=h.hexdigest(),
                   error_type=type(error).__name__)
        raise RuntimeError("fixed storage read failed:" + label + ":" + type(error).__name__) from None
    require(total == config["zip_bytes"] and h.hexdigest() == config["zip_sha256"], "complete ZIP identity")
    final = partial.with_suffix("")
    require(not final.exists(), "new fixed transport path")
    partial.rename(final)
    observed = current_ref(final, MAX_ZIP)
    require(observed["bytes"] == total and observed["sha256"] == config["zip_sha256"], "ZIP custody")
    row.update(complete=True, bytes=total, sha256=h.hexdigest())
    return final


def extract_archive(path, config, label):
    destination = new_directory(OUTPUT / "materials" / label)
    expected = config["members"]
    require(type(expected) is dict and expected, "closed supplied ZIP member map")
    optional_dirs = set(config.get("optional_empty_directories", []))
    observed = {}
    total = 0
    with zipfile.ZipFile(path, "r") as archive:
        infos = archive.infolist()
        require(len(infos) <= config["maximum_members"], "fixed member count")
        names = [x.filename for x in infos]
        require(len(names) == len(set(names)), "duplicate supplied ZIP members")
        regular_names = set()
        for info in infos:
            remaining()
            directory = info.is_dir()
            name = info.filename[:-1] if directory else info.filename
            safe_relative(name)
            kind = stat.S_IFMT(info.external_attr >> 16)
            require(not info.flag_bits & 1 and info.compress_type in (0, 8),
                    "encrypted or unsupported supplied member")
            if directory:
                require(info.filename in optional_dirs and info.file_size == 0
                        and kind in (0, stat.S_IFDIR), "unlisted or nonempty directory")
            else:
                require(kind in (0, stat.S_IFREG) and info.filename in expected,
                        "nonordinary or unlisted supplied file")
                regular_names.add(info.filename)
                fixed = expected[info.filename]
                limit = NESTED_BYTES if label == "nested" and info.filename == NESTED_PATH else 16 << 20
                require(0 <= info.file_size <= limit, "supplied member raw bound")
                if fixed.get("bytes") is not None:
                    require(info.file_size == fixed["bytes"], "frozen supplied member size")
                total += info.file_size
                require(total <= MAX_RAW, "single supplied ZIP total raw limit")
        require(regular_names == set(expected), "missing exact supplied members")
        for info in infos:
            remaining()
            if info.is_dir():
                require(archive.read(info) == b"", "empty directory CRC")
                continue
            fixed = expected[info.filename]
            target = make_parent(destination, info.filename)
            count, h = 0, hashlib.sha256()
            git = hashlib.sha1(b"blob " + str(info.file_size).encode() + b"\0")
            fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
            with os.fdopen(fd, "wb") as output, archive.open(info, "r") as source:
                while True:
                    remaining()
                    block = source.read(min(65536, info.file_size + 1 - count))
                    if not block:
                        break
                    count += len(block)
                    require(count <= info.file_size, "supplied raw overflow")
                    h.update(block)
                    git.update(block)
                    output.write(block)
                output.flush()
                os.fsync(output.fileno())
            require(count == info.file_size, "complete supplied member")
            if fixed.get("sha256") is not None:
                require(h.hexdigest() == fixed["sha256"], "frozen supplied member SHA")
            if fixed.get("git_blob") is not None:
                require(git.hexdigest() == fixed["git_blob"], "frozen supplied member Git blob")
            ref = current_ref(target, NESTED_BYTES if info.filename == NESTED_PATH else 16 << 20)
            require(ref["bytes"] == count and ref["sha256"] == h.hexdigest(), "supplied copy custody")
            observed[info.filename] = {**ref, "git_blob": git.hexdigest(),
                "crc32": info.CRC, "CRC_checked": True}
    return destination, observed


def check_readbacks(config, small, nested):
    small_root, small_records = small
    nested_root, nested_records = nested
    raw, _ = read_file(small_root / "readback-result.json", 1 << 20)
    original = document(raw)
    require(original["status"] == "COMPLETE" and original["transport_deadline_met"] is True
            and original["reader_run_id"] == str(config["small"]["run_id"])
            and original["reader_run_attempt"] == str(config["small"]["run_attempt"])
            and original["reader_commit"] == config["small"]["head_sha"]
            and original["original_artifact_id"] == 16631267010
            and original["expected_original_zip_bytes"] == 874179361
            and original["expected_original_zip_sha256"] ==
                "95505d576512109ce7993308bbd9975ee3ee600f097aa952c3d961db136da33a"
            and original["source_tree"] == TREE and not original["missing_required"]
            and original["members"] == config["historical_members"],
            "complete original54 selector/53raw provenance")
    raw, _ = read_file(nested_root / "readback-result.json", 1 << 20)
    retained = document(raw)
    require(retained["schema"] == "hepta.audit.original-ci-artifact-nested-material.v1"
            and retained["status"] == "COMPLETE" and retained["transport_deadline_met"] is True
            and retained["reader_run_id"] == str(config["nested"]["run_id"])
            and retained["reader_run_attempt"] == str(config["nested"]["run_attempt"])
            and retained["reader_commit"] == config["nested"]["head_sha"]
            and retained["original_artifact_id"] == 16631267010
            and retained["expected_original_zip_bytes"] == original["expected_original_zip_bytes"]
            and retained["expected_original_zip_sha256"] == original["expected_original_zip_sha256"]
            and retained["source_tree"] == TREE and retained["members"]
            and len(retained["members"]) == 1 and not retained["missing_required"]
            and retained["original_receipt_paths_rewritten"] is False
            and retained["original_absolute_locations_materialized"] is False
            and retained["original_qualification_status_recomputed"] is False,
            "complete original nested supply provenance")
    row = retained["members"][0]
    actual = nested_records[NESTED_PATH]
    require(row["member"] == "hia-cold.cold/qualification.json"
            and row["mode"] == "artifact_only" and row["required"] is True
            and row["present"] is True and row["preserved_complete_raw_copy"] is True
            and row["reader_copy"] == NESTED_PATH
            and row["original_archive_member_path"] ==
                str(ORIGINAL_ROOT / "hia-cold.cold/qualification.json")
            and row["original_bytes_rewritten"] is False
            and row["original_json_parsed"] is False
            and row["bytes"] == NESTED_BYTES and row["sha256"] == NESTED_SHA
            and row["git_blob"] == NESTED_GIT
            and actual["bytes"] == NESTED_BYTES and actual["sha256"] == NESTED_SHA
            and actual["git_blob"] == NESTED_GIT
            and row["retained_copy_readback"]["complete_raw_copy_readback"] is True,
            "exact full nested bytes and supplier readback")
    historical = original["members"][1]
    require(historical["mode"] == "hash_only" and historical["bytes_returned"] is False
            and historical["bytes"] == row["bytes"] and historical["sha256"] == row["sha256"]
            and historical["git_blob"] == row["git_blob"], "old hash-only/new raw relation")
    return original, retained


def materialize_originals(config, small, nested):
    root = private_directory(ORIGINAL_ROOT)
    require(Path(os.environ["RUNNER_TEMP"]) == root, "same historical GitHub temp root required")
    selected = config["historical_members"]
    require(len(selected) == 54 and sum(x["mode"] == "raw" for x in selected) == 53
            and selected[1]["mode"] == "hash_only", "fixed original member inventory")
    for name in ("hia-cold.json", "hia-cold.cold", "core-json-arm64-composition-fixture"):
        path = root / name
        require(not path.exists() and not path.is_symlink(), "historical path already occupied")
    written = {}
    for row in selected:
        remaining()
        member = row["member"]
        parts = safe_relative(member)
        require(parts[0] in ("hia-cold.json", "hia-cold.cold", "core-json-arm64-composition-fixture"),
                "historical destination outside exact roots")
        if row["mode"] == "raw":
            source = small[0] / row["reader_copy"]
        else:
            require(member == "hia-cold.cold/qualification.json", "only fixed nested missing raw")
            source = nested[0] / NESTED_PATH
        before = current_ref(source)
        require(before["bytes"] == row["bytes"] and before["sha256"] == row["sha256"],
                "original retained bytes changed before materialization")
        target = make_parent(root, member)
        count, h = 0, hashlib.sha256()
        st = source.lstat()
        source_fd = os.open(source, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
        with os.fdopen(source_fd, "rb") as src:
            require(identity(os.fstat(src.fileno())) == identity(st), "original copy opened different file")
            target_fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
            with os.fdopen(target_fd, "wb") as dst:
                while True:
                    remaining()
                    block = src.read(min(65536, row["bytes"] + 1 - count))
                    if not block:
                        break
                    count += len(block)
                    require(count <= row["bytes"], "original copy overflow")
                    h.update(block)
                    dst.write(block)
                dst.flush()
                os.fsync(dst.fileno())
            require(identity(os.fstat(src.fileno())) == identity(st), "original copy source changed")
        require(identity(source.lstat()) == identity(st)
                and count == row["bytes"] and h.hexdigest() == row["sha256"], "original full copy")
        ref = current_ref(target)
        require(ref["bytes"] == row["bytes"] and ref["sha256"] == row["sha256"], "historical copy readback")
        written[member] = ref
    return written


def prepare_jsonschema_script_environment(config, result):
    """Narrow one fixed entry-point mode; preserve the original dependency guard."""
    fixed = "/opt/hostedtoolcache/Python/3.14.10/x64/bin/jsonschema"
    expected_policy = {
        "schema": "hepta.audit.host048-jsonschema-script-mode-policy.v1",
        "path": fixed, "distribution": "jsonschema", "version": "4.26.0",
        "allowed_modes_octal": ["0755", "0757", "0775", "0777"],
        "remove_mode_bits_octal": "0022", "maximum_bytes": 4096,
        "mutation_requires_current_euid_owner": True,
        "content_write_allowed": False, "owner_change_allowed": False,
        "sudo_allowed": False, "recursive_change_allowed": False,
        "observations": None,
    }
    state = {
        "schema": "hepta.audit.host048-jsonschema-script-environment.v1",
        "status": "FAIL", "phase": "policy", "path": fixed,
        "actual_uid": os.getuid(), "actual_euid": os.geteuid(),
        "before": None, "after": None, "mode_calls_attempted": 0,
        "mode_calls_returned": 0, "confirmed_mode_changes": None,
        "content_write_operations": 0, "owner_change_operations": 0,
        "sudo_operations": 0, "recursive_operations": 0,
        "original_dependency_guard_passed": False,
        "all_dependency_checks_complete": False, "qualification": False,
        "other_dependencies": "NOT_OBSERVED_BY_THIS_FUNCTION",
    }
    result["jsonschema_script_environment"] = state
    path, fd = Path(fixed), None

    def parents():
        remaining()
        rows = []
        for parent in reversed(path.parents):
            remaining()
            current = parent.lstat()
            require(stat.S_ISDIR(current.st_mode), "fixed script parent must not be a symlink")
            rows.append({"path": str(parent), "stat": identity(current)})
        require(path.resolve(strict=True) == path, "fixed script must have no symlink component")
        return rows

    try:
        remaining()
        require(config.get("jsonschema_script_mode_policy") == expected_policy,
                "exact single-script mode policy required")
        uid = os.geteuid()
        require(os.getuid() == uid and uid > 0
                and os.environ.get("GITHUB_ACTIONS") == "true"
                and os.environ.get("RUNNER_ENVIRONMENT") == "github-hosted",
                "ordinary actual GitHub-hosted runner required")
        state["phase"] = "distribution-entry"
        distribution = importlib.metadata.distribution("jsonschema")
        require(distribution.version == "4.26.0" and distribution.files is not None,
                "fixed JSONSchema distribution and file inventory required")
        matches = []
        for item in distribution.files:
            remaining()
            located = Path(distribution.locate_file(item))
            require(located.is_absolute(), "distribution must locate absolute installed files")
            if os.path.normpath(str(located)) == fixed:
                require(located.resolve(strict=True) == path,
                        "distribution entry must resolve to the fixed script")
                matches.append({"item": str(item), "located_path": str(located)})
        require(len(matches) == 1, "one actual distribution.files entry for fixed script required")
        state["distribution"] = {"name": "jsonschema", "version": distribution.version,
                                  "entry": matches[0]}
        state["phase"] = "before-capture"
        state["parents_before"] = parents()
        before = path.lstat()
        before_stat = identity(before)
        state["named_before_stat"] = before_stat
        mode = stat.S_IMODE(before.st_mode)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                and before.st_uid in (0, uid) and 0 < before.st_size <= 4096
                and mode in (0o755, 0o757, 0o775, 0o777),
                "only fixed ordinary single-link 0755-plus-write script is eligible")
        wanted = mode & ~0o022
        if mode != wanted:
            require(before.st_uid == uid, "only current-euid-owned script may be narrowed")
        remaining()
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
        require(identity(os.fstat(fd)) == before_stat, "fixed script changed before FD capture")
        with os.fdopen(fd, "rb", closefd=False) as stream:
            before_raw = stream.read(4097)
        require(len(before_raw) == before.st_size
                and identity(os.fstat(fd)) == before_stat
                and identity(path.lstat()) == before_stat
                and parents() == state["parents_before"],
                "complete stable before capture required")
        state["before"] = {"path": fixed, "bytes": len(before_raw),
                           "sha256": hashlib.sha256(before_raw).hexdigest(),
                           "git_blob": sha_blob(before_raw), "stat": before_stat}
        state["before_bytes"] = save(OUTPUT / "jsonschema-script-before.bin", before_raw)
        state["before_record"] = save_json(OUTPUT / "jsonschema-script-before.json", state["before"])
        state["phase"] = "same-fd-mode"
        remaining()
        require(identity(os.fstat(fd)) == before_stat and identity(path.lstat()) == before_stat
                and parents() == state["parents_before"], "script changed before optional fchmod")
        if mode != wanted:
            state["operation"] = {"name": "fchmod", "before_mode": mode, "requested_mode": wanted}
            remaining()
            state["mode_calls_attempted"] = 1
            os.fchmod(fd, wanted)
            state["mode_calls_returned"] = 1
        else:
            state["operation"] = {"name": "NONE_ALREADY_NON022", "mode": mode}
        state["phase"] = "after-capture"
        remaining()
        after_stat = identity(os.fstat(fd))
        state["fd_after_mode_stat"] = after_stat
        expected = list(before_stat)
        expected[2] &= ~0o022
        require(after_stat[:8] == expected[:8]
                and (mode != wanted or after_stat == before_stat),
                "only the requested mode and its ctime may change")
        os.lseek(fd, 0, os.SEEK_SET)
        with os.fdopen(fd, "rb", closefd=False) as stream:
            after_raw = stream.read(4097)
        state["fd_after_capture_stat"] = identity(os.fstat(fd))
        state["named_after_capture_stat"] = identity(path.lstat())
        state["parents_after"] = parents()
        state["after"] = {"path": fixed, "bytes": len(after_raw),
                          "sha256": hashlib.sha256(after_raw).hexdigest(),
                          "git_blob": sha_blob(after_raw), "stat": after_stat}
        state["after_bytes"] = save(OUTPUT / "jsonschema-script-after.bin", after_raw)
        state["after_record"] = save_json(OUTPUT / "jsonschema-script-after.json", state["after"])
        require(after_raw == before_raw and state["fd_after_capture_stat"] == after_stat
                and state["named_after_capture_stat"] == after_stat
                and state["parents_after"] == state["parents_before"],
                "same-FD complete bytes and named after identity must agree")
        state["confirmed_mode_changes"] = int(mode != wanted)
        state["phase"] = "unchanged-dependency-read-file"
        remaining()
        accepted_raw, accepted = read_file(path, 4096, dependency=True)
        require(accepted_raw == before_raw
                and accepted == {key: state["after"][key] for key in ("path", "bytes", "sha256", "stat")}
                and identity(os.fstat(fd)) == after_stat and identity(path.lstat()) == after_stat
                and parents() == state["parents_before"],
                "original dependency guard and same after custody must pass")
        state["original_dependency_guard_passed"] = True
        state["accepted_by_original_guard"] = accepted
        state["status"], state["phase"] = "PREPARED_FIXED_ENTRY_ONLY", "complete"
        remaining()
        result["jsonschema_script_environment_record"] = save_json(
            OUTPUT / "jsonschema-script-environment.original.json", state)
        remaining()
    except BaseException as error:
        state["status"] = "FAIL"
        state["failed_phase"] = state["phase"]
        state["error"] = {"type": type(error).__name__, "message": str(error),
                          "traceback": traceback.format_exc()}
        # No rollback, second mutation, privilege escalation or continuation.
        # A failure before after-capture leaves confirmed_mode_changes unknown.
        try:
            if time.monotonic_ns() < DEADLINE and "jsonschema_script_environment_record" not in result:
                result["jsonschema_script_environment_record"] = save_json(
                    OUTPUT / "jsonschema-script-environment.original.json", state)
            elif "jsonschema_script_environment_record" not in result:
                state["record_not_attempted"] = "original deadline exhausted"
        except BaseException as record_error:
            state["record_error"] = {"type": type(record_error).__name__, "message": str(record_error)}
        raise
    finally:
        if fd is not None:
            os.close(fd)


def dependency_mode_policy():
    # Versions other than jsonschema were observations in a229, not old pins.
    # This new repair policy closes eligibility to those exact observed versions.
    return {
        "schema": "hepta.audit.host048-closed-dependency-mode-policy.v1",
        "distributions": {
            "jsonschema": "4.26.0", "jsonschema-specifications": "2025.9.1",
            "referencing": "0.37.0", "rpds-py": "2026.9.1", "attrs": "26.1.0",
        },
        "site_packages": "/opt/hostedtoolcache/Python/3.14.10/x64/lib/python3.14/site-packages",
        "fixed_script": "/opt/hostedtoolcache/Python/3.14.10/x64/bin/jsonschema",
        "remove_mode_bits_octal": "0022", "per_file_bytes": 32 << 20,
        "aggregate_bytes": 128 << 20, "maximum_file_count": 2000,
        "mutation_requires_current_euid_owner": True,
        "mutation_requires_single_link": True, "mutation_special_bits_allowed": False,
        "content_write_allowed": False, "owner_change_allowed": False,
        "sudo_allowed": False, "recursive_change_allowed": False,
        "observations": None,
    }


def dependency_entries(policy):
    """Freeze only the original five distributions' retained ordinary entries."""
    names = ("jsonschema", "jsonschema-specifications", "referencing", "rpds-py", "attrs")
    distributions, entries = {}, {}
    root = Path(policy["site_packages"])
    for name in names:
        remaining()
        distribution = importlib.metadata.distribution(name)
        require(distribution.files is not None, "dependency file inventory absent")
        version = distribution.version
        distributions[name] = version
        require(version == policy["distributions"][name],
                "new dependency repair requires the exact previously observed version: " + name)
        for item in distribution.files:
            remaining()
            text = str(item)
            if text.endswith((".pyc", ".pyo")) or Path(text).name in {
                    "RECORD", "INSTALLER", "direct_url.json", "REQUESTED"}:
                continue
            located = Path(distribution.locate_file(item))
            require(located.is_absolute() and not any(ord(ch) < 32 or ord(ch) == 127
                    for ch in str(located)), "dependency located path must be ordinary absolute text")
            normalized = Path(os.path.normpath(str(located)))
            resolved = located.resolve(strict=True)
            require(resolved == normalized and resolved.resolve(strict=True) == resolved,
                    "dependency member may not resolve through a symlink")
            require(resolved == Path(policy["fixed_script"]) or root in resolved.parents,
                    "dependency member outside the fixed script/site-packages boundary")
            entries.setdefault(str(resolved), []).append({
                "distribution": name, "version": version,
                "item": text, "located_path": str(located), "resolved_path": str(resolved),
            })
            require(len(entries) <= 2000, "original dependency file-count bound")
    require(distributions == policy["distributions"] and 1 <= len(entries) <= 2000,
            "closed original dependency set and original file-count bound")
    return distributions, {
        path: sorted(rows, key=lambda row: (row["distribution"], row["item"], row["located_path"]))
        for path, rows in sorted(entries.items())
    }


def dependency_parents(path):
    remaining()
    rows = []
    for parent in reversed(path.parents):
        remaining()
        current = parent.lstat()
        require(stat.S_ISDIR(current.st_mode) and current.st_uid in (0, os.geteuid()),
                "dependency parent must be an ordinary root/current-user directory")
        rows.append({"path": str(parent), "stat": identity(current)})
    require(path.resolve(strict=True) == path, "dependency path contains a symlink")
    return rows


def prepare_dependency_file(path_text, frozen, index, observation):
    """One closed member, one FD, optional removal of 022, then the old guard."""
    path, fd = Path(path_text), None
    state = {
        "schema": "hepta.audit.host048-closed-dependency-file.v1",
        "index": index, "path": path_text, "status": "FAIL", "phase": "before-capture",
        "membership": frozen["membership"], "frozen_named_stat": frozen["stat"],
        "before": None, "after": None, "mode_calls_attempted": 0,
        "mode_calls_returned": 0, "confirmed_mode_changes": None,
        "content_write_operations": 0, "owner_change_operations": 0,
        "sudo_operations": 0, "recursive_operations": 0,
        "original_dependency_guard_passed": False, "read_file_returned": False,
        "qualification": False,
    }
    observation["current"] = state
    folder = new_directory(OUTPUT / "dependency-provision" / ("%04d" % index))
    record = None
    try:
        remaining()
        before = path.lstat()
        before_stat = identity(before)
        state["named_before_stat"] = before_stat
        state["parents_before"] = dependency_parents(path)
        require(before_stat == frozen["stat"] and state["parents_before"] == frozen["parents"],
                "closed dependency identity changed before capture")
        mode = stat.S_IMODE(before.st_mode)
        wanted = mode & ~0o022
        require(stat.S_ISREG(before.st_mode) and before.st_uid in (0, os.geteuid())
                and before.st_nlink >= 1 and 0 <= before.st_size <= 32 << 20,
                "ordinary dependency with original owner and size class required")
        if mode != wanted:
            require(before.st_uid == os.geteuid() and before.st_nlink == 1
                    and not mode & 0o7000,
                    "only a current-user single-link nonspecial dependency may be narrowed")
        remaining()
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
        require(identity(os.fstat(fd)) == before_stat, "dependency changed before FD capture")
        with os.fdopen(fd, "rb", closefd=False) as stream:
            before_raw = stream.read((32 << 20) + 1)
        require(len(before_raw) == before.st_size and identity(os.fstat(fd)) == before_stat
                and identity(path.lstat()) == before_stat
                and dependency_parents(path) == state["parents_before"],
                "complete stable dependency before capture required")
        state["before"] = {"path": path_text, "bytes": len(before_raw),
                          "sha256": hashlib.sha256(before_raw).hexdigest(),
                          "git_blob": sha_blob(before_raw), "stat": before_stat}
        remaining()
        state["before_bytes"] = save(folder / "before.bin", before_raw)
        remaining()
        state["before_record"] = save_json(folder / "before.json", state["before"])
        # A complete create-only before copy exists before any fchmod is attempted.
        state["phase"] = "same-fd-mode"
        remaining()
        require(identity(os.fstat(fd)) == before_stat and identity(path.lstat()) == before_stat
                and dependency_parents(path) == state["parents_before"],
                "dependency changed before optional fchmod")
        if mode != wanted:
            state["operation"] = {"name": "fchmod", "before_mode": mode, "requested_mode": wanted}
            state["operation_request"] = save_json(folder / "fchmod-request.json", {
                "schema": "hepta.audit.host048-dependency-fchmod-request.v1",
                "path": path_text, "before": state["before"],
                "before_bytes": state["before_bytes"], "operation": state["operation"],
                "call_returned": None, "mutation_confirmed": None,
                "request_is_not_a_call_or_completion_receipt": True,
            })
            remaining()
            require(identity(os.fstat(fd)) == before_stat and identity(path.lstat()) == before_stat
                    and dependency_parents(path) == state["parents_before"],
                    "dependency changed after request preservation")
            state["mode_calls_attempted"] = 1
            observation["mode_calls_attempted"] += 1
            os.fchmod(fd, wanted)
            state["mode_calls_returned"] = 1
            observation["mode_calls_returned"] += 1
        else:
            state["operation"] = {"name": "NONE_ALREADY_NON022", "mode": mode}
        state["phase"] = "after-capture"
        remaining()
        after_stat = identity(os.fstat(fd))
        state["fd_after_mode_stat"] = after_stat
        expected = list(before_stat)
        expected[2] &= ~0o022
        require(after_stat[:8] == expected[:8]
                and (mode != wanted or after_stat == before_stat),
                "only requested dependency mode and its ctime may change")
        os.lseek(fd, 0, os.SEEK_SET)
        with os.fdopen(fd, "rb", closefd=False) as stream:
            after_raw = stream.read((32 << 20) + 1)
        state["fd_after_capture_stat"] = identity(os.fstat(fd))
        state["named_after_capture_stat"] = identity(path.lstat())
        state["parents_after"] = dependency_parents(path)
        state["after"] = {"path": path_text, "bytes": len(after_raw),
                         "sha256": hashlib.sha256(after_raw).hexdigest(),
                         "git_blob": sha_blob(after_raw), "stat": after_stat}
        remaining()
        state["after_bytes"] = save(folder / "after.bin", after_raw)
        remaining()
        state["after_record"] = save_json(folder / "after.json", state["after"])
        require(after_raw == before_raw and state["fd_after_capture_stat"] == after_stat
                and state["named_after_capture_stat"] == after_stat
                and state["parents_after"] == state["parents_before"],
                "same-FD dependency bytes and named after identity must agree")
        state["phase"] = "unchanged-dependency-read-file"
        remaining()
        accepted_raw, accepted = read_file(path, 32 << 20, dependency=True)
        state["read_file_returned"] = True
        require(accepted_raw == before_raw
                and accepted == {key: state["after"][key] for key in ("path", "bytes", "sha256", "stat")}
                and identity(os.fstat(fd)) == after_stat and identity(path.lstat()) == after_stat
                and dependency_parents(path) == state["parents_before"],
                "original dependency guard and same after custody must pass")
        state["original_dependency_guard_passed"] = True
        state["accepted_by_original_guard"] = accepted
        state["confirmed_mode_changes"] = int(mode != wanted)
        observation["confirmed_mode_changes"] += int(mode != wanted)
        observation["complete_before_after_files"] += 1
        state["status"], state["phase"] = "PREPARED_AND_ORIGINAL_GUARD_ACCEPTED", "complete"
        remaining()
        record = save_json(folder / "record.json", state)
        observation["file_records"].append({"path": path_text, "record": record})
        remaining()
        return {key: accepted[key] for key in ("path", "bytes", "sha256")}
    except BaseException as error:
        state["status"] = "FAIL"
        state["failed_phase"] = state["phase"]
        state["error"] = {"type": type(error).__name__, "message": str(error),
                          "traceback": traceback.format_exc()}
        if time.monotonic_ns() < DEADLINE:
            try:
                state["post_failure_named_stat"] = identity(path.lstat())
                if fd is not None:
                    state["post_failure_held_fd_stat"] = identity(os.fstat(fd))
                state["post_failure_stat_scope"] = "This helper's held FD, not read_file's internal FD."
            except BaseException as stat_error:
                state["post_failure_stat_error"] = {"type": type(stat_error).__name__, "message": str(stat_error)}
        else:
            state["post_failure_stat_not_attempted"] = "original deadline exhausted"
        # A failed fchmod or postcheck is not counted as a confirmed change.
        # Preserve attempted/returned counters; never retry, roll back or continue.
        try:
            if record is None and time.monotonic_ns() < DEADLINE:
                record = save_json(folder / "record.json", state)
                observation["file_records"].append({"path": path_text, "record": record})
            elif record is None:
                state["record_not_attempted"] = "original deadline exhausted"
        except BaseException as record_error:
            state["record_error"] = {"type": type(record_error).__name__, "message": str(record_error)}
        raise
    finally:
        if fd is not None:
            os.close(fd)


def observe_dependencies(config, result):
    # The old reader is unchanged. This explicitly separate environment step
    # may remove only 022 from a closed, fully captured member before that reader.
    observation = {
        "schema": "hepta.audit.host048-dependency-observation.v2",
        "status": "INCOMPLETE", "phase": "policy",
        "actual_uid": os.getuid(), "actual_euid": os.geteuid(),
        "read_file_class": "dependency", "per_file_bytes": 32 << 20,
        "aggregate_bytes": 128 << 20, "maximum_file_count": 2000,
        "guard_unchanged": True, "content_write_operations": 0,
        "owner_change_operations": 0, "sudo_operations": 0, "recursive_operations": 0,
        "mode_calls_attempted": 0, "mode_calls_returned": 0, "confirmed_mode_changes": 0,
        "complete_before_after_files": 0, "file_records": [], "current": None,
        "all_dependency_checks_complete": False,
        "failed_guard_conjunct": None, "accepted_count": 0, "accepted_bytes": 0,
        "original_130_file_modes_inherited": False, "qualification": False,
        "stat_scope": "Fresh named/FD snapshots; same-FD per-file mutation and unchanged read_file.",
    }
    result["dependency_observation"] = observation
    try:
        remaining()
        policy = dependency_mode_policy()
        require(config.get("dependency_mode_policy") == policy, "exact closed dependency mode policy")
        uid = os.geteuid()
        require(os.getuid() == uid and uid > 0
                and os.environ.get("GITHUB_ACTIONS") == "true"
                and os.environ.get("RUNNER_ENVIRONMENT") == "github-hosted",
                "ordinary actual GitHub-hosted runner required")
        observation["phase"] = "distribution-inventory"
        distributions, entries = dependency_entries(policy)
        observation["distributions"] = distributions
        observation["jsonschema_version"] = distributions["jsonschema"]
        observation["file_count"] = len(entries)
        frozen, total_declared = {}, 0
        for path_text, membership in entries.items():
            remaining()
            observation["phase"] = "closed-inventory-lstat"
            observation["current"] = {"path": path_text, "membership": membership}
            path = Path(path_text)
            before = path.lstat()
            observation["current"]["named_stat"] = identity(before)
            require(stat.S_ISREG(before.st_mode) and before.st_uid in (0, uid)
                    and before.st_nlink >= 1 and 0 <= before.st_size <= 32 << 20,
                    "closed dependency inventory has unexpected type/owner/link/size")
            mode = stat.S_IMODE(before.st_mode)
            if mode & 0o022:
                require(before.st_uid == uid and before.st_nlink == 1 and not mode & 0o7000,
                        "writable dependency is outside the narrow repair class")
            total_declared += before.st_size
            require(total_declared <= 128 << 20, "closed dependency inventory exceeds original total bound")
            frozen[path_text] = {"membership": membership, "stat": identity(before),
                                 "parents": dependency_parents(path)}
        observation["closed_inventory"] = save_json(OUTPUT / "dependency-closed-inventory.json", {
            "schema": "hepta.audit.host048-closed-dependency-inventory.v1",
            "distributions": distributions, "entries": frozen,
            "file_count": len(frozen), "declared_bytes": total_declared,
            "actual_modes_observed_in_this_run": True, "qualification": False,
        })
        remaining()
        new_directory(OUTPUT / "dependency-provision")
        records, total = [], 0
        for path_text, row in frozen.items():
            remaining()
            observation["phase"] = "same-fd-dependency-preparation"
            info = prepare_dependency_file(path_text, row, len(records), observation)
            total += info["bytes"]
            require(total <= 128 << 20, "dependency total bound")
            records.append(info)
            observation["accepted_count"] = len(records)
            observation["accepted_bytes"] = total
        observation["phase"] = "closed-inventory-recheck"
        require(dependency_entries(policy) == (distributions, entries)
                and total == total_declared
                and observation["complete_before_after_files"] == len(frozen)
                and observation["confirmed_mode_changes"] == observation["mode_calls_returned"]
                    == observation["mode_calls_attempted"],
                "dependency membership/version or complete capture count changed")
        observation["closed_inventory_rechecked"] = True
        observation["all_dependency_checks_complete"] = True
        observation.update(status="OBSERVED_UNDER_UNCHANGED_GUARD", phase="complete")
        return {"schema": "hepta.audit.python-jsonschema-files.v1",
                "distributions": distributions, "files": records}
    except BaseException as error:
        observation["status"] = "FAIL"
        observation["error"] = {"type": type(error).__name__, "message": str(error),
                                "traceback": traceback.format_exc()}
        # An original guard or provision failure terminates preparation. It
        # authorizes no further mutation, retry, privilege change or producer.
        raise


def observe_source(source, git):
    source = private_directory(source)
    before = git_metadata(source)
    index = source / ".git/index"
    raw, original_index = read_file(index, 8 << 20)
    private_index = OUTPUT / "source-audit.index"
    save(private_index, raw)
    env = {**os.environ, "GIT_OPTIONAL_LOCKS": "0", "GIT_INDEX_FILE": str(private_index)}
    head = command([git, "-C", str(source), "rev-parse", "HEAD"], source, "source-head", env)
    require(head == (COMMIT + "\n").encode(), "actual detached source commit differs")
    direct_head, _ = read_file(source / ".git/HEAD", 4096)
    require(direct_head == head, "source checkout must be genuinely detached at048")
    tree = command([git, "-C", str(source), "write-tree"], source, "source-tree", env)
    require(tree == (TREE + "\n").encode(), "actual source index tree differs")
    staged = command([git, "-C", str(source), "ls-files", "--stage", "-z"],
                     source, "source-stage", env)
    require(staged.endswith(b"\0"), "complete NUL source stage inventory")
    rows = {}
    for raw_row in staged[:-1].split(b"\0"):
        remaining()
        left, raw_name = raw_row.split(b"\t", 1)
        mode, expected_blob, stage = left.decode("ascii").split(" ")
        name = raw_name.decode("utf-8")
        safe_relative(name)
        require(stage == "0" and mode in ("100644", "100755") and digest(expected_blob, 40)
                and name not in rows, "ordinary unique stage0 source")
        path = source.joinpath(*PurePosixPath(name).parts)
        for parent in reversed(path.parents):
            if parent == source or source in parent.parents:
                private_directory(parent)
        body, info = read_file(path, 16 << 20)
        actual_mode = "100755" if info["stat"][2] & 0o111 else "100644"
        require(mode == actual_mode and sha_blob(body) == expected_blob, "Git-index/raw source mismatch")
        rows[name] = {"mode": mode, "size": len(body), "sha256": info["sha256"], "git_blob": expected_blob}
    require(len(rows) == FILES and sum(x["size"] for x in rows.values()) == SOURCE_BYTES,
            "exact048 complete source count/bytes")
    names = set()
    for parent, dirs, files in os.walk(source, followlinks=False):
        remaining()
        parent = Path(parent)
        if parent == source and ".git" in dirs:
            dirs.remove(".git")
        for name in dirs:
            private_directory(parent / name)
        for name in files:
            path = parent / name
            require(stat.S_ISREG(path.lstat().st_mode), "nonordinary source inventory")
            names.add(path.relative_to(source).as_posix())
    require(names == set(rows) and git_metadata(source) == before, "source inventory or donor metadata changed")
    raw_after, index_after = read_file(index, 8 << 20)
    require(raw_after == raw and index_after == original_index, "live index changed")
    return rows, before


def capacity_observation():
    st = os.statvfs(OUTPUT)
    require(st.f_bavail * st.f_frsize >= 1 << 30, "insufficient observed task capacity")
    require(not st.f_flag & getattr(os, "ST_NOEXEC", 8), "ordinary hosted task filesystem is noexec")
    path = OUTPUT / "capacity-probe.bin"
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    initial = os.fstat(fd)
    count = 0
    try:
        block = bytes(1 << 20)
        with os.fdopen(fd, "wb", closefd=False) as stream:
            for _ in range(256):
                remaining()
                stream.write(block)
                count += len(block)
            stream.flush()
            os.fsync(fd)
        final = os.fstat(fd)
        require(final.st_size == 256 << 20 and final.st_ino == initial.st_ino
                and final.st_dev == initial.st_dev and final.st_uid == os.geteuid()
                and final.st_nlink == 1, "actual owned allocation probe")
    finally:
        final = os.fstat(fd)
        os.close(fd)
        now = path.lstat()
        require(identity(now) == identity(final), "probe identity before unlink changed")
        path.unlink()
    return {"allocated_and_released_bytes": count, "statvfs_available_before": st.f_bavail * st.f_frsize,
            "noexec": False, "same_inode_owned_probe_only": True,
            "future_capacity_guaranteed": False}


def make_input(config, source, mapping, metadata, dependencies, written):
    template_path = Path(__file__).resolve().parent / "input-spec.template.json"
    raw, observed = read_file(template_path, 1 << 20)
    require(observed["sha256"] ==
            "a96c89e597fc586543de1477d34a93bef67105e273f4ae15b87ecb9112af02cb",
            "original disabled input template differs")
    spec = document(raw)
    source_map = save_json(OUTPUT / "source-map.json", mapping)
    dependency_ref = save_json(OUTPUT / "python-dependencies.json", dependencies)
    python = Path(PYTHON_ARGV).resolve(strict=True)
    resolved = current_ref(python, 32 << 20, trusted_python=True)
    require(Path(sys.executable).resolve(strict=True) == python
            and platform.python_implementation() == "CPython"
            and platform.python_version() == "3.14.10", "real hosted interpreter mismatch")
    spec["source"].update(root=str(source), manifest=source_map, git_metadata=metadata)
    spec["python"] = {"argv_path": PYTHON_ARGV, "resolved": resolved, "version": "3.14.10"}
    spec["dependency_inventory"] = dependency_ref
    spec["cold"] = {"outer": written["hia-cold.json"],
        "nested": written["hia-cold.cold/qualification.json"],
        "compiler": written["hia-cold.cold/qualification.evidence/B3.image.bin"],
        "generations": [written["hia-cold.cold/qualification.evidence/" + name + ".image.bin"]
                        for name in ("B1", "B2", "B3", "M1", "M2", "M3")]}
    spec["selection"] = written["core-json-arm64-composition-fixture/selection.json"]
    selection_raw, _ = exact_ref(spec["selection"], limit=1 << 20)
    selection = document(selection_raw)
    require(selection["owner_profile"] == PROFILE
            and selection["scope"] == "MATCHING_SOURCE_COLD_SIX_OWNER_RAW_CORE_INTAKE",
            "fixed original six-owner scope")
    by_path = {value["path"]: value for value in written.values()}
    for role in ROLES:
        owner = selection[role]
        manifest = owner["manifest_path"]
        image = owner["image_path"]
        build = str(Path(manifest).parent / "build.json")
        require(manifest in by_path and image in by_path and build in by_path,
                "six owner original path missing from supplied allowlist")
        spec["owners"][role] = {"manifest": by_path[manifest], "image": by_path[image],
                               "build": by_path[build]}
    for i, target in enumerate(TARGETS):
        prefix = "core-json-arm64-composition-fixture/actual-native-owner-worker-" + str(i) + "/"
        selected = {"stdout": written[prefix + "0.stdout"],
                    "stderr": written[prefix + "0.stderr"],
                    "commands": written[prefix + "commands.json"]}
        stdout, _ = exact_ref(selected["stdout"], limit=1 << 20)
        pins = document(stdout)
        require(pins == config["original_installation_pins"][target], "original worker pins")
        selected["pins"] = pins
        spec["installations"][target] = selected
        commands_raw, _ = exact_ref(selected["commands"], limit=4 << 20)
        original_query = document(commands_raw)[0]
        require(original_query["argv"] ==
            [PYTHON_ARGV, "-B", "-m", "hepta.hia_agent_worker", "--installation-manifest",
             *flags(selection, target)], "original query interpreter/owner paths differ")
    return spec


def main():
    global OUTPUT, DEADLINE
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    parser.add_argument("config_sha256")
    args = parser.parse_args()
    started = time.monotonic_ns()
    DEADLINE = started + PREPARE_SECONDS * 1_000_000_000
    os.umask(0o077)
    require(sys.dont_write_bytecode and sys.platform == "linux"
            and platform.machine() == "x86_64", "real Linux x86_64 -B preparation")
    reject_ambient()
    raw, input_ref = read_file(args.config, 2 << 20)
    require(digest(args.config_sha256) and input_ref["sha256"] == args.config_sha256,
            "frozen hosted material input")
    config = document(raw)
    require(config["schema"] == "hepta.audit.048-platform-hosted-materials.v1"
            and config["enabled"] is True and config["artifact_bindings_finalized"] is True
            and config["environment_bindings_inherited"] is False
            and config["repository"] == REPOSITORY
            and config["source"] == {"commit": COMMIT, "tree": TREE, "files": FILES, "bytes": SOURCE_BYTES}
            and config["methods_sha256"] == METHODS_SHA, "disabled or incorrect hosted input")
    require(os.environ.get("GITHUB_ACTIONS") == "true"
            and os.environ.get("GITHUB_REPOSITORY") == REPOSITORY
            and os.environ.get("GITHUB_EVENT_NAME") == "push"
            and os.environ.get("GITHUB_REF") == BRANCH, "separate exact hosted controller")
    require(sys.version_info[:3] == (3, 14, 10), "original hosted Python version")
    for key in ("artifact_id", "zip_bytes"):
        require(type(config["nested"].get(key)) is int and config["nested"][key] > 0,
                "full nested actual artifact is unbound")
    require(digest(config["nested"].get("zip_sha256"))
            and config["nested"]["zip_bytes"] <= MAX_ZIP,
            "full nested actual ZIP is unbound or exceeds frozen transport cap")
    require(config["small"]["artifact_id"] == 16637220805
            and config["small"]["zip_bytes"] == 1757498
            and config["small"]["zip_sha256"] ==
                "f83632ce899ae222607ff976557f1e6d7763586ce8b69f94554e17f2b864c4e7"
            and config["small"]["run_id"] == 49019359107
            and config["small"]["job_id"] == 150777029871
            and config["small"]["head_sha"] == "8dbf67c2cf57c87ea99b5c54a43480be36e561bd"
            and config["nested"]["run_id"] == 49030112258
            and config["nested"]["job_id"] == 150811842137
            and config["nested"]["head_sha"] == "f23c6608ce658182093bb7e808a1b845f85bc215",
            "fixed two supplier task identities")
    run, attempt = os.environ["GITHUB_RUN_ID"], os.environ["GITHUB_RUN_ATTEMPT"]
    require(run.isdecimal() and attempt.isdecimal(), "actual hosted run/attempt")
    root = private_directory(ORIGINAL_ROOT)
    require(Path(os.environ["RUNNER_TEMP"]) == root, "historical path requires original temp layout")
    workspace = private_directory(Path(os.environ["GITHUB_WORKSPACE"]))
    source = private_directory(workspace / "source-048")
    directory = private_directory(Path(__file__).resolve().parent)
    require(directory == workspace / "controller/audit-controller",
            "exact independent controller method location")
    current, self_info = read_file(__file__, 1 << 20)
    require(self_info["sha256"] == config["prepare_sha256"], "hosted method bytes differ")
    methods = method_inputs(directory, METHODS_SHA)
    OUTPUT = new_directory(root / ("hepta-048-platform-hosted-" + run + "-" + attempt))
    for name in ("api", "commands", "transport", "materials"):
        new_directory(OUTPUT / name)
    save(OUTPUT / "hosted-input.original.json", raw)
    save(OUTPUT / "hosted-prepare.original.py", current)
    result = {"schema": "hepta.audit.048-platform-hosted-materials-result.v1", "status": "FAIL",
        "metadata_only": True, "new_cold": 0, "new_compiler_entries": 0, "new_worker_calls": 0,
        "new_solver": 0, "target_execution": 0, "qualification_transfer": False,
        "budget_seconds": PREPARE_SECONDS, "capture_cleanup_seconds": 3,
        "source_commit": COMMIT, "source_tree": TREE,
        "controller_commit": os.environ["GITHUB_SHA"], "run_id": run, "run_attempt": attempt,
        "raw_continuous_historical_custody_proved": False,
        "original_JSON_rewritten": False, "historical_paths_are_new_current_copies": True}
    try:
        import shutil
        git_argv = shutil.which("git")
        require(git_argv is not None, "preinstalled Git required")
        git = str(Path(git_argv).resolve(strict=True))
        git_before = current_ref(git, 32 << 20, dependency=True)
        controller = directory.parent
        controller_head = command([git, "-C", str(controller), "rev-parse", "HEAD"],
                                  controller, "controller-head")
        require(controller_head == (os.environ["GITHUB_SHA"] + "\n").encode(),
                "actual controller checkout differs")
        controller_parent = command([git, "-C", str(controller), "show", "-s", "--format=%P", "HEAD"],
                                    controller, "controller-parent")
        require(controller_parent == (CONTROLLER_PARENT + "\n").encode(),
                "independent controller must retain the exact failed dependency-observation parent")
        result["capacity"] = capacity_observation()
        mapping, metadata = observe_source(source, git)
        result["source_files"] = len(mapping)
        result["source_bytes"] = sum(x["size"] for x in mapping.values())
        # Observe the selected system executable before importing dependencies.
        resolved_python, python_before = prepare_python_environment(config, result)
        require(Path(sys.executable).resolve(strict=True) == resolved_python,
                "running interpreter is not the original hosted argv")
        clean_tmp = new_directory(OUTPUT / "clean-python-tmp")
        probe = command([PYTHON_ARGV, "-B", "-c",
            "import json,os,platform,sys;print(json.dumps({'version':platform.python_version(),"
            "'implementation':platform.python_implementation(),'resolved':os.path.realpath(sys.executable)},"
            "sort_keys=True))"], OUTPUT, "clean-python", clean_env(clean_tmp))
        require(document(probe) == {"version": "3.14.10", "implementation": "CPython",
                                    "resolved": str(resolved_python)},
                "same Python cannot start under original closed producer environment")
        prepare_jsonschema_script_environment(config, result)
        dependencies = observe_dependencies(config, result)
        token = os.environ.get("GH_READ_TOKEN")
        require(type(token) is str and token, "scoped Actions read token required")
        supplier_results = {}
        supplied = {}
        for label in ("small", "nested"):
            supplier_results[label] = artifact_identity(config[label], label, token)
            archive = download(config[label], label, token)
            supplied[label] = extract_archive(archive, config[label], label)
        # No token is propagated into the original producer's clean environment.
        check_readbacks(config, supplied["small"], supplied["nested"])
        written = materialize_originals(config, supplied["small"], supplied["nested"])
        save_json(OUTPUT / "materialized-originals.json", written)
        spec = make_input(config, source, mapping, metadata, dependencies, written)
        source_now = source_snapshot(spec, directory, DEADLINE)
        tools = tool_snapshot(spec, DEADLINE)
        require(source_now["map"] == mapping and source_now["git_metadata"] == metadata,
                "whole source changed during materialization")
        require(current_ref(git, 32 << 20, dependency=True) == git_before
                and current_ref(resolved_python, 32 << 20, trusted_python=True) == python_before
                and method_inputs(directory, METHODS_SHA) == methods, "tool/method identity changed")
        spec_ref = save_json(OUTPUT / "input-spec.json", spec)
        launch = {"schema": "hepta.audit.platform-producer-launch.v1",
            "producer_commit": COMMIT, "producer_tree": TREE, "methods_sha256": METHODS_SHA,
            "input_spec": spec_ref, "task_root": str(OUTPUT / "qualification"), "enabled": True}
        check_deadline(DEADLINE)
        launch_ref = save_json(OUTPUT / "launch.json", launch)
        result.update(status="MATERIALS_PREPARED", source_map=spec["source"]["manifest"],
            actual_tools=tools, git_tool=git_before, original_suppliers=supplier_results,
            input_spec=spec_ref, launch=launch_ref,
            original_cold_and_selected_owner_admission="PENDING_ORIGINAL_BINDER",
            complete_nested_bytes_materialized=True, all54_original_members_materialized=True,
            current_environment_measured=True, producer_has_not_run=True)
    except BaseException as error:
        result["error"] = {"type": type(error).__name__, "message": str(error),
                           "traceback": traceback.format_exc()}
    result.update(http=HTTP, commands=COMMANDS,
        elapsed_seconds=(time.monotonic_ns() - started) / 1e9,
        before_final_publication_within_budget=time.monotonic_ns() < DEADLINE)
    if not result["before_final_publication_within_budget"]:
        result["status"] = "FAIL"
    summary = save_json(OUTPUT / "preparation-summary.json", result)
    print("HIA_PLATFORM_MATERIALS " + json.dumps({
        "status": result["status"], "summary": summary, "launch": result.get("launch"),
        "producer_has_not_run": True}, sort_keys=True), flush=True)
    check_deadline(DEADLINE)
    return 0 if result["status"] == "MATERIALS_PREPARED" else 1


if __name__ == "__main__":
    raise SystemExit(main())

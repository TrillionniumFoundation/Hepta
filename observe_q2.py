"""Observe the two current Q2 catalogs using retained, actual HIA executables.

Download and native observation are separate processes. This is an 18-call
catalog semantics check, not a full release-DAG or installed qualification.
"""
from __future__ import annotations

import argparse
import ctypes
import fcntl
import gzip
from hashlib import sha1, sha256
import io
import json
import os
from pathlib import Path
import platform
import resource
import stat
import struct
import subprocess
import sys
import time
import traceback
from types import ModuleType
import urllib.error
import urllib.parse
import urllib.request
import zipfile

SELF = Path(__file__).resolve(strict=True)
EXECUTED = SELF.read_bytes()
SOURCE_HEAD = "b8ed2f03b2b6a58de95e874f7b901176457bafa6"
SOURCE_TREE = "396ce9f75aee5578bf363004753321dc8da22006"
ARTIFACT_ID = 16835665859
ARTIFACT = {"bytes": 95072138, "sha256": "139fdda56211919c1812cdec0e26f514f1e304c9cc1bb2f0f8b38717128f2234"}
OWNER = "tools/hia_selfhost_process_owner.py"
OWNER_PIN = {"bytes": 17601, "sha256": "36946082b3345f45ee2b28f1f810a22936d182a586cd0404154dfb01b3bd53a2"}
AUTHOR = "tools/hia_current_public_proof_release_sources.py"
AUTHOR_PIN = {"bytes": 28466, "sha256": "bdcea6938e41b9a8c83b6fdc5d68f6f40c6fe3205ca3562b7da68c07c8a52865"}
PROFILE = "docs/HIA_CURRENT_PUBLIC_PROOF_RELEASE_SOURCES_V1.json"
PROFILE_PIN = {"bytes": 37169, "sha256": "ed6cf092f167b70e684a28d89e66079becd38f62f12eb0104c57deb4eb64d919"}
BOOT = "examples/hia_bootstrap/"
CATALOGS = {"proof": BOOT + "background_rank_proof_depot_catalog.hepta",
            "constructor": BOOT + "native_runtime_depot_resource_catalog.hepta"}
SOURCES = {
    "previous-proof": {"bytes": 6705, "sha256": "4bd9a3196b46943b89779fecf24d7977da642be2f450f1352e754f6d595f24f1"},
    "current-proof": {"bytes": 6705, "sha256": "fe9aa8fe11a1bd719b99aff0a211594a8c3fdff272dd6bf6b94b9b7c1d8d6578"},
    "previous-constructor": {"bytes": 16317, "sha256": "d90dd781b79c2e6eb0b2dfcedf9b5f62e106c625ac39df96a0f228f89358f47b"},
    "current-constructor": {"bytes": 16317, "sha256": "8bed0fca4da100639adebd0587dfc6e6e48f2be6303ca014792ecb6e1fe49ac3"},
}
ASSETS = {
    "builder": {"bytes": 823345, "sha256": "5e1228727bb9e72077defc5b2bf8fe818b5440361e7b3442372a19bc0fe7b624"},
    "small-kit": {"bytes": 707483, "sha256": "6d1c59e8560abaf0a0a2136e7c31159dcc657008e3b50ce7f9ed7626d4a90e82"},
    "compiler": {"bytes": 650214, "sha256": "66494bfb1bd0824bf956e25c387d1cd38950a1b26445de92b685f07293dfdb9a"},
}
PRODUCTS = {
    "previous-scalar": {"bytes": 3481995, "sha256": "70723c58b11223654bfa000a31ad07c1688014e00e479148cb38bd221ee18a09"},
    "current-scalar": {"bytes": 3483371, "sha256": "702d12b391a6d0083a68b533684bd04023caa0a216918e797401dc1ef674c642"},
    "previous-proof": {"bytes": 16531964, "sha256": "9541597c3370aa4648eec7e14473f274e804b92ae147157ef16d96a07e77eda1"},
    "current-proof": {"bytes": 16538812, "sha256": "4cf037d1aba3c66798fff91b42df2bf9f5c07d515825b54631f27ab986501056"},
    "previous-constructor": {"bytes": 6365897, "sha256": "9b944c56b8ce692931456e94980c2344e3effdda242d1268460ecd400f150251"},
    "current-constructor": {"bytes": 6369993, "sha256": "89f26a2bb68837872d47d4323aee5836d6eabc063f2baa6145026d487c33ed8b"},
}
QUERY_MAGIC = {"proof": 3625753186997979464, "constructor": 3625753148544600392}
REPLY_MAGIC = {"proof": 3621249587370608968, "constructor": 3621249548917229896}
PRODUCT_NAMES = {"proof": b"hia-rank-public-proof.bin", "constructor": b"hia-nominal-constructor",
                 "scalar": b"hia-native-scalar-proof"}
FALSE_CLAIMS = ("full_release_graph_qualified", "whole_native_release_qualified", "whole_cold_qualified",
                "installed_release_qualified", "worker_qualified", "production_activated",
                "historical_qualification_transferred", "whole_language_soundness_proved")
NATIVE_SECONDS, CALL_SECONDS, CLEANUP_SECONDS = 180, 120, 3


def require(ok, message):
    if not ok:
        raise ValueError(message)


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def git_blob(raw):
    return sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def document(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, "duplicate JSON key")
            result[key] = value
        return result
    return json.loads(raw, object_pairs_hook=pairs,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))


def create(path, raw, mode=0o400):
    path = Path(path)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, mode)
    with os.fdopen(fd, "wb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    actual, _ = capture(path, max(len(raw), 1))
    require(actual == raw, "complete written bytes differ: " + str(path))


def checkpoint(path, value):
    temporary = Path(str(path) + ".next")
    create(temporary, encoded(value), 0o600)
    os.replace(temporary, path)


def stamp(info):
    return {name: getattr(info, name) for name in
            ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns")}


def capture(path, limit=4 << 20):
    path = Path(path)
    named = path.lstat()
    require(stat.S_ISREG(named.st_mode) and named.st_nlink == 1 and 0 <= named.st_size <= limit,
            "nonordinary or oversized input: " + str(path))
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        opened = os.fstat(fd)
        require(stamp(named) == stamp(opened), "input changed before capture: " + str(path))
        pieces, size = [], 0
        while True:
            piece = os.read(fd, min(1 << 20, limit + 1 - size))
            if not piece:
                break
            pieces.append(piece)
            size += len(piece)
            require(size <= limit, "input grew beyond its bound: " + str(path))
        raw = b"".join(pieces)
        require(len(raw) == opened.st_size and stamp(opened) == stamp(os.fstat(fd)) == stamp(path.lstat()),
                "input changed during capture: " + str(path))
        return raw, {"path": str(path), "limit": limit, **pin(raw), "stamp": stamp(opened)}
    finally:
        os.close(fd)


def observe_all(inputs):
    """Every registered input is visited even when an earlier read fails."""
    rows = []
    for before in inputs:
        row = {"path": before["path"], "unchanged": False}
        try:
            _, after = capture(before["path"], before["limit"])
            row.update(after=after, unchanged=after == before)
        except BaseException as error:
            row["error"] = type(error).__name__ + ": " + str(error)
        rows.append(row)
    return rows


def harden():
    require(sys.platform == "linux" and os.uname().machine == "x86_64", "this Q2 observer requires Linux x86-64")
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    libc = ctypes.CDLL(None, use_errno=True)
    libc.prctl.restype = ctypes.c_int
    require(libc.prctl(4, 0, 0, 0, 0) == 0 and libc.prctl(3, 0, 0, 0, 0) == 0,
            "observer dumpability guard failed")
    require(resource.getrlimit(resource.RLIMIT_CORE) == (0, 0), "core limit readback differs")
    return {"observer_dumpable": 0, "rlimit_core": [0, 0],
            "native_exec_dumpability_claimed": False,
            "note": "Linux exec may reset dumpability; the token process has already exited before native exec."}


def clean_environment():
    # Do not copy the caller's environment into the owner or a native child.
    return {"PATH": "/usr/bin:/bin", "LANG": "C", "LC_ALL": "C", "PYTHONDONTWRITEBYTECODE": "1"}


def git(root, *arguments):
    env = {**clean_environment(), "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null",
           "GIT_TERMINAL_PROMPT": "0", "GIT_OPTIONAL_LOCKS": "0"}
    result = subprocess.run(["/usr/bin/git", "-C", str(root), *arguments], stdin=subprocess.DEVNULL,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, timeout=30)
    require(result.returncode == 0 and not result.stderr, "read-only Git command failed")
    return result.stdout


def source_state(root):
    state = {"head": git(root, "rev-parse", "HEAD").decode().strip(),
             "tree": git(root, "rev-parse", "HEAD^{tree}").decode().strip(),
             "status": git(root, "status", "--porcelain=v1", "--untracked-files=all").decode()}
    require(state == {"head": SOURCE_HEAD, "tree": SOURCE_TREE, "status": ""}, "exact clean source commit differs")
    return state


def load_module(name, path, raw):
    module = ModuleType(name)
    module.__file__ = str(path)
    module.__package__ = ""
    exec(compile(raw, str(path), "exec", dont_inherit=True), module.__dict__)
    return module


def artifact_assets(raw):
    require(pin(raw) == ARTIFACT, "whole original construction artifact differs")
    expected = {**ASSETS, **{k: v for k, v in PRODUCTS.items() if k.startswith("current-")}}
    found = {}
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        entries = archive.infolist()
        names = [item.filename for item in entries]
        require(len(entries) == 145 and len(names) == len(set(names)), "original ZIP member domain differs")
        require(sum(item.file_size for item in entries) == 163963932, "original expanded extent differs")
        for label, expected_pin in expected.items():
            name = "construction/native-cas/" + expected_pin["sha256"] + ".gz"
            info = archive.getinfo(name)
            require(not info.is_dir() and not info.flag_bits & 1 and info.file_size <= 24 << 20,
                    "selected native CAS member differs")
            compressed = archive.read(info)
            with gzip.GzipFile(fileobj=io.BytesIO(compressed), mode="rb") as stream:
                value = stream.read(expected_pin["bytes"] + 1)
                require(not stream.read(1), "native CAS member exceeds its complete extent")
            require(pin(value) == expected_pin, "complete native CAS image differs: " + label)
            found[label] = value
    return found


def query_wire(kind, record_id):
    require(kind in CATALOGS and record_id in ((1,) if kind == "proof" else (1, 2, 3, 4)),
            "query outside the exact Q2 observation domain")
    return struct.pack("<16Q", QUERY_MAGIC[kind], record_id, *([0] * 14))


def inspect_reply(kind, record_id, raw):
    require(128 < len(raw) <= 256, "Q2 reply has an invalid complete extent")
    header = struct.unpack_from("<8Q", raw)
    require(header[0] == REPLY_MAGIC[kind] and header[1] == record_id and header[5] == record_id
            and header[3] == header[6] == len(raw) - 128 and header[4] == header[7] == 0
            and raw[96:128] == bytes(32), "Q2 reply header/reserved bytes differ")
    require(all(32 <= value < 127 for value in raw[128:]), "Q2 reply name is not bounded ASCII")
    return {"record_id": record_id, "product_bytes": header[2], "product_sha256": raw[64:96].hex(),
            "name": raw[128:].decode("ascii"), **pin(raw)}


def compare_replies(replies):
    expected_keys = {(generation, kind, record_id) for generation in ("previous", "current")
                     for kind in CATALOGS for record_id in ((1,) if kind == "proof" else (1, 2, 3, 4))}
    require(set(replies) == expected_keys, "complete ten-query inventory differs")
    rows = []
    for kind in CATALOGS:
        for record_id in ((1,) if kind == "proof" else (1, 2, 3, 4)):
            old, new = (replies[(generation, kind, record_id)] for generation in ("previous", "current"))
            left, right = inspect_reply(kind, record_id, old), inspect_reply(kind, record_id, new)
            product = "scalar" if (kind, record_id) == ("constructor", 2) else kind
            identity_changed = record_id == 1 or (kind, record_id) == ("constructor", 2)
            if identity_changed:
                require(old[:16] == new[:16] and old[24:64] == new[24:64] and old[96:] == new[96:],
                        "Q2 selected record changed outside length/SHA fields")
                for generation, raw, parsed in (("previous", old, left), ("current", new, right)):
                    expected = PRODUCTS[generation + "-" + product]
                    require(parsed["product_bytes"] == expected["bytes"]
                            and raw[64:96] == bytes.fromhex(expected["sha256"])
                            and raw[128:] == PRODUCT_NAMES[product], "Q2 record does not bind the actual selected product")
                require(old[16:24] != new[16:24] and old[64:96] != new[64:96], "Q2 new identity did not change")
            else:
                require(old == new, "unselected constructor Q2 record changed")
            rows.append({"kind": kind, "record_id": record_id, "previous": left, "current": right,
                         "only_length_and_sha_changed": identity_changed, "complete_bytes_unchanged": old == new})
    return rows


def run_sealed(program, operation, wire, directory, timeout):
    # Same memfd/seal and operation argv ABI as build_hia_source_build._run_captured.
    fd = os.memfd_create("hia-current-q2", os.MFD_ALLOW_SEALING)
    try:
        at = 0
        while at < len(program):
            amount = os.write(fd, program[at:])
            require(amount > 0, "short native image write")
            at += amount
        fcntl.fcntl(fd, fcntl.F_ADD_SEALS, 15)
        require(fcntl.fcntl(fd, fcntl.F_GET_SEALS) & 15 == 15, "native memfd seals differ")
        argv = ["/proc/self/fd/" + str(fd)] + ([] if operation is None else [operation])
        return subprocess.run(argv, input=wire, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              cwd=directory, env={"PATH": ""}, pass_fds=(fd,), timeout=timeout)
    finally:
        os.close(fd)


def native_call(calls, output, label, program, operation, wire, deadline_ns):
    index = len(calls)
    call_dir = output / ("call-%02d-" % index + label)
    call_dir.mkdir(mode=0o700)
    create(call_dir / "request.bin", wire)
    row = {"ordinal": index, "label": label, "program": pin(program), "operation": operation,
           "input": pin(wire), "status": "intent", "returncode": None, "streams_complete": False}
    calls.append(row)
    checkpoint(output / "native-calls.json", calls)
    start = time.monotonic()
    error = None
    try:
        left = (deadline_ns - time.monotonic_ns()) / 1e9
        require(left > 0, "original 180-second component deadline reached")
        row["call_timeout_seconds"] = min(CALL_SECONDS, left)
        result = run_sealed(program, operation, wire, output, row["call_timeout_seconds"])
        row.update(status="returned", returncode=result.returncode, streams_complete=True)
        for name in ("stdout", "stderr"):
            raw = getattr(result, name)
            create(call_dir / (name + ".bin"), raw)
            row[name] = pin(raw)
        require(result.returncode == 0 and not result.stderr and result.stdout, "native Q2 call refused: " + label)
        require(time.monotonic_ns() < deadline_ns, "native Q2 return exceeded the original component deadline")
        return result.stdout
    except BaseException as caught:
        error = caught
        row.update(status="exception", error=type(caught).__name__ + ": " + str(caught))
        for name in ("stdout", "stderr"):
            raw = getattr(caught, name, None)
            if type(raw) is bytes and name not in row:
                try:
                    create(call_dir / (name + ".bin"), raw)
                    row[name] = pin(raw)
                except BaseException as retention_error:
                    row[name + "_retention_error"] = type(retention_error).__name__ + ": " + str(retention_error)
        raise
    finally:
        row["seconds"] = time.monotonic() - start
        try:
            checkpoint(output / "native-calls.json", calls)
        except BaseException as save_error:
            row["save_error"] = type(save_error).__name__ + ": " + str(save_error)
            if error is None:
                raise


def native(args):
    guards = harden()
    require("HIA_ARTIFACT_TOKEN" not in os.environ, "token-bearing native observer refused")
    raw, request_observation = capture(args.request)
    require(sha256(raw).hexdigest() == args.request_sha256, "native request identity differs")
    request = document(raw)
    require(request["schema"] == "hepta.hia.current-q2-native-request.v1"
            and request["source_head"] == SOURCE_HEAD and pin(EXECUTED) == request["observer"], "native observer binding differs")
    output = Path(request["output"])
    require(output.is_dir(), "native output directory missing")
    expected = {**ASSETS, **SOURCES}
    require(set(request["inputs"]) == set(expected), "native input domain differs")
    inputs, payloads = [request_observation], {}
    report = {"schema": "hepta.hia.current-q2-native-observation.v1", "passed": False, "guards": guards,
              "source_head": SOURCE_HEAD, "native_seconds": NATIVE_SECONDS, "call_seconds": CALL_SECONDS,
              "cleanup_seconds": CLEANUP_SECONDS, **{name: False for name in FALSE_CLAIMS}}
    calls, error = [], None
    try:
        owner_raw, owner_observation = capture(args.owner_request)
        inputs.append(owner_observation)
        owner = document(owner_raw)
        require(owner["qualification_seconds"] == NATIVE_SECONDS and owner["cleanup_seconds"] == CLEANUP_SECONDS
                and owner["implementation_sha256"] == OWNER_PIN["sha256"], "original native owner budget or source differs")
        deadline_ns = owner["deadline_ns"]
        require(type(deadline_ns) is int and owner["started_ns"] < time.monotonic_ns() < deadline_ns,
                "original native deadline is unavailable")
        for name, expected_pin in expected.items():
            data, observation = capture(request["inputs"][name]["path"])
            inputs.append(observation)
            require(observation == request["inputs"][name] and pin(data) == expected_pin,
                    "native input identity differs: " + name)
            payloads[name] = data
        executables, replies = {}, {}
        for generation in ("previous", "current"):
            for kind in CATALOGS:
                label = generation + "-" + kind
                flat = native_call(calls, output, label + "-compile", payloads["builder"], "compile",
                                   payloads[label], deadline_ns)
                require(0 < len(flat) <= 1 << 20, "native flat catalog exceeds its original bound")
                wire = b"HIANPF01" + struct.pack("<QQ", 1, len(flat)) + flat
                executable = native_call(calls, output, label + "-build", payloads["small-kit"], "build", wire, deadline_ns)
                require(executable.startswith(b"\x7fELF") and executable.endswith(flat) and len(executable) <= 2 << 20,
                        "actual small-kit output does not contain the complete selected flat catalog")
                executables[label] = executable
        for generation in ("previous", "current"):
            for kind in CATALOGS:
                for record_id in ((1,) if kind == "proof" else (1, 2, 3, 4)):
                    label = generation + "-" + kind
                    replies[(generation, kind, record_id)] = native_call(
                        calls, output, label + "-query-%d" % record_id, executables[label], None,
                        query_wire(kind, record_id), deadline_ns)
        report["records"] = compare_replies(replies)
        require(len(calls) == 18 and all(row["status"] == "returned" and row["returncode"] == 0
                                       and row["stderr"]["bytes"] == 0 for row in calls), "exact successful 18-call domain differs")
        report["semantics_passed"] = True
    except BaseException as caught:
        error = caught
        report.update(error=type(caught).__name__ + ": " + str(caught), traceback=traceback.format_exc())
    finally:
        after = observe_all(inputs)
        report.update(native_calls=len(calls), inputs_after=after,
                      complete_registered_inputs_unchanged=all(row["unchanged"] for row in after))
        report["passed"] = error is None and report.get("semantics_passed") is True and report["complete_registered_inputs_unchanged"]
        try:
            create(output / "RESULT.json", encoded(report))
        except BaseException:
            if error is None:
                raise
        if error is not None:
            raise error
    return 0 if report["passed"] else 1


def observe(args):
    guards = harden()
    require("HIA_ARTIFACT_TOKEN" not in os.environ, "token process must exit before native observation")
    image_labels = {name: os.environ.get(name) for name in ("ImageOS", "ImageVersion")}
    # run_owned intentionally keeps its original implementation. Its supervisor
    # inherits this already-cleared environment; its qualification child gets
    # the explicit same whitelist, and ELF children receive only PATH="".
    os.environ.clear()
    os.environ.update(clean_environment())
    require(sha256(EXECUTED).hexdigest() == args.observer_sha256, "reviewed observer source differs")
    root = args.source.resolve(strict=True)
    output = args.output.absolute()
    require(not output.is_relative_to(root) and not root.is_relative_to(output), "private output must be outside source")
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    retained = output / "inputs"
    retained.mkdir(mode=0o700)
    native_output = output / "native"
    native_output.mkdir(mode=0o700)
    inputs, source_bytes, error = [], {}, None
    report = {"schema": "hepta.hia.current-q2-observation.v1", "passed": False,
              "scope": "TWO_CATALOGS_EIGHT_BUILD_CALLS_TEN_QUERIES", "source_head": SOURCE_HEAD,
              "source_tree": SOURCE_TREE, "observer": pin(EXECUTED), "guards": guards,
              "artifact_id": ARTIFACT_ID, "artifact": ARTIFACT, "original_110_calls_reexecuted": False,
              "native_seconds": NATIVE_SECONDS, "call_seconds": CALL_SECONDS, "cleanup_seconds": CLEANUP_SECONDS,
              **{name: False for name in FALSE_CLAIMS}}

    def take(path, limit=4 << 20):
        data, observation = capture(path, limit)
        inputs.append(observation)
        return data

    try:
        require(take(SELF) == EXECUTED, "executing observer changed")
        os_release_path = Path("/etc/os-release").resolve(strict=True)
        os_release = take(os_release_path, 65536).decode("utf-8")
        release_fields = dict(line.split("=", 1) for line in os_release.splitlines() if "=" in line and not line.startswith("#"))
        report["runtime"] = {"python_version": sys.version, "python_compiler": platform.python_compiler(),
            "python_selection": "3.14.10", "python_executable": str(Path(sys.executable).resolve(strict=True)),
            "machine": os.uname().machine, "kernel": os.uname().release, "os_release": os_release,
            "image_labels": image_labels, "original_runner_image": "20261129.29.1",
            "same_original_runner_image_label": image_labels["ImageVersion"] == "20261129.29.1",
            "original_python_binary_identity_recorded": False, "byte_identical_host_environment_claimed": False}
        require(sys.version_info[:3] == (3, 14, 10) and release_fields.get("ID", "").strip('"') == "ubuntu"
                and release_fields.get("VERSION_ID", "").strip('"') == "24.04" and image_labels["ImageOS"] == "ubuntu24",
                "original Ubuntu 24.04 / Python 3.14.10 runner selection differs")
        report["source_before"] = source_state(root)
        author_raw = take(root / AUTHOR)
        owner_raw = take(root / OWNER)
        require(pin(author_raw) == AUTHOR_PIN and pin(owner_raw) == OWNER_PIN, "reviewed author/owner source differs")
        author = load_module("q2_reviewed_author", root / AUTHOR, author_raw)
        require(pin(take(root / PROFILE)) == PROFILE_PIN, "explicit source profile differs")
        paths = (AUTHOR, OWNER, PROFILE, *author.PATHS, *author.EVIDENCE_PINS)
        require(len(paths) == len(set(paths)) == 11, "selected source input inventory differs")
        for path in paths:
            raw = take(root / path)
            require(git(root, "cat-file", "blob", SOURCE_HEAD + ":" + path) == raw,
                    "actual selected source differs from fixed Git blob: " + path)
            source_bytes[path] = raw
        previous, profile = author.predecessors(lambda path: source_bytes[path])
        require(all(profile[name] is False for name in author.FALSE_CLAIMS), "source qualification boundary differs")
        report["selected_source_inputs"] = {path: {**pin(raw), "git_blob": git_blob(raw)} for path, raw in source_bytes.items()}
        artifact_raw = take(args.artifact.resolve(strict=True), ARTIFACT["bytes"])
        assets = artifact_assets(artifact_raw)
        report["complete_current_product_bytes_read"] = {kind: pin(assets["current-" + kind]) for kind in PRODUCT_NAMES}
        payloads = {name: assets[name] for name in ASSETS}
        for kind, path in CATALOGS.items():
            payloads["previous-" + kind] = previous[path]
            payloads["current-" + kind] = source_bytes[path]
        prepared = {}
        for name, raw in payloads.items():
            require(pin(raw) == {**ASSETS, **SOURCES}[name], "complete selected native input differs: " + name)
            path = retained / (name + ".bin")
            create(path, raw)
            _, observation = capture(path)
            inputs.append(observation)
            prepared[name] = observation
        request = {"schema": "hepta.hia.current-q2-native-request.v1", "source_head": SOURCE_HEAD,
                   "observer": pin(EXECUTED), "inputs": prepared, "output": str(native_output)}
        request_path = output / "NATIVE_REQUEST.json"
        create(request_path, encoded(request))
        request_raw = take(request_path)
        create(output / "INPUTS_BEFORE.json", encoded(inputs))
        owner = load_module("q2_original_owner", root / OWNER, owner_raw)
        receipt = output / "OWNER.json"
        command = [sys.executable, "-I", "-S", "-B", str(SELF), "native", "--request", str(request_path),
                   "--request-sha256", sha256(request_raw).hexdigest(), "--owner-request", str(receipt) + ".request.json"]
        returned = owner.run_owned(command, cwd=native_output, env=clean_environment(),
                                  stdout_path=output / "native.stdout", stderr_path=output / "native.stderr",
                                  receipt_path=receipt, qualification_seconds=NATIVE_SECONDS, cleanup_seconds=CLEANUP_SECONDS)
        report["owner"] = returned
        create(output / "OWNER_RETURNED.json", encoded(returned))
        require(returned["status"] == "OWNED_PROCESS_COMPLETED" and returned["returncode"] == 0
                and returned["qualification_seconds"] == NATIVE_SECONDS and returned["cleanup_seconds"] == CLEANUP_SECONDS
                and returned["exit_observed_before_deadline"] and not returned["timed_out"]
                and returned["cleanup"]["complete"] and returned["cleanup"]["observed_echild"], "native owner did not complete")
        inner_raw, _ = capture(native_output / "RESULT.json")
        inner = document(inner_raw)
        report["native_result"] = pin(inner_raw)
        require(inner["passed"] is True and inner["native_calls"] == 18 and all(inner[name] is False for name in FALSE_CLAIMS),
                "complete native Q2 semantic result differs")
        report["native_semantics_passed"] = True
    except BaseException as caught:
        error = caught
        report.update(error=type(caught).__name__ + ": " + str(caught), traceback=traceback.format_exc())
    finally:
        after = observe_all(inputs)
        report["inputs_after"] = after
        report["complete_registered_inputs_unchanged"] = all(row["unchanged"] for row in after)
        try:
            report["source_after"] = source_state(root)
            report["source_unchanged"] = report.get("source_before") == report["source_after"]
        except BaseException as observation_error:
            report.update(source_unchanged=False, source_after_error=type(observation_error).__name__ + ": " + str(observation_error))
        streams = {}
        for relative in ("native.stdout", "native.stderr", "OWNER.json", "OWNER.json.request.json",
                         "OWNER.json.stdout.log", "OWNER.json.stderr.log", "native/RESULT.json", "native/native-calls.json"):
            try:
                _, observed = capture(output / relative, 8 << 20)
                streams[relative] = observed
            except BaseException as stream_error:
                streams[relative] = {"error": type(stream_error).__name__ + ": " + str(stream_error)}
        report["terminal_observations"] = streams
        report["passed"] = (error is None and report.get("native_semantics_passed") is True
                            and report["complete_registered_inputs_unchanged"] and report["source_unchanged"]
                            and all("error" not in value for value in streams.values())
                            and all(streams[name].get("bytes") == 0 for name in
                                    ("native.stdout", "native.stderr", "OWNER.json.stdout.log", "OWNER.json.stderr.log")))
        try:
            create(output / "RESULT.json", encoded(report))
        except BaseException:
            if error is None:
                raise
        if error is not None:
            raise error
    print(json.dumps({"passed": report["passed"], "source_head": SOURCE_HEAD, "native_calls": 18 if report.get("native_semantics_passed") else None}))
    return 0 if report["passed"] else 1


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, msg, headers, newurl):
        return None


def download(args):
    guards = harden()
    token = os.environ.pop("HIA_ARTIFACT_TOKEN", "")
    require(bool(token), "read-only artifact token is required only in the separate download process")
    url = "https://api.github.com/repos/TrillionniumFoundation/Hepta/actions/artifacts/%d/zip" % ARTIFACT_ID
    request = urllib.request.Request(url, headers={"Authorization": "Bearer " + token,
        "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"})
    token = None
    response = None
    try:
        try:
            response = urllib.request.build_opener(NoRedirect()).open(request, timeout=60)
        except urllib.error.HTTPError as redirect:
            require(redirect.code in (301, 302, 303, 307, 308), "artifact API did not return an authorized download")
            target = redirect.headers.get("Location", "")
            redirect.close()
            parsed = urllib.parse.urlsplit(target)
            require(parsed.scheme == "https" and parsed.hostname and not parsed.username and not parsed.password,
                    "artifact redirect is not an HTTPS resource")
            # The signed download request contains no Authorization header.
            response = urllib.request.urlopen(urllib.request.Request(target), timeout=60)
        finally:
            request.remove_header("Authorization")
        with response:
            raw = response.read(ARTIFACT["bytes"] + 1)
            require(pin(raw) == ARTIFACT and not response.read(1), "complete original artifact download differs")
        args.artifact.parent.mkdir(mode=0o700, parents=True, exist_ok=False)
        create(args.artifact, raw)
        create(args.artifact.parent / "DOWNLOAD.json", encoded({"artifact_id": ARTIFACT_ID, **ARTIFACT,
            "guards": guards, "native_executed": False, "authorization_forwarded_to_signed_download": False}))
        print(json.dumps({"artifact_id": ARTIFACT_ID, **ARTIFACT, "native_executed": False}))
        return 0
    finally:
        request.remove_header("Authorization")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="mode", required=True)
    acquire = commands.add_parser("download")
    acquire.add_argument("--artifact", type=Path, required=True)
    observer = commands.add_parser("observe")
    observer.add_argument("--source", type=Path, required=True)
    observer.add_argument("--artifact", type=Path, required=True)
    observer.add_argument("--output", type=Path, required=True)
    observer.add_argument("--observer-sha256", required=True)
    child = commands.add_parser("native")
    child.add_argument("--request", type=Path, required=True)
    child.add_argument("--request-sha256", required=True)
    child.add_argument("--owner-request", type=Path, required=True)
    args = parser.parse_args()
    return {"download": download, "observe": observe, "native": native}[args.mode](args)


if __name__ == "__main__":
    raise SystemExit(main())

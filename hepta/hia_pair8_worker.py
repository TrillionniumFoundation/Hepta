"""Explicit one-shot Worker review of a retained inline Pair8 package.

This protocol never dispatches an MCP tool. It accepts one server-issued input
artifact from a completed hia_artifact operation in the selected Worker store.
It has no image execution, installation, optimizer or deployment authority.
"""
from __future__ import annotations

import argparse
from contextlib import closing
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import sys

from .hia_agent_contract import VERSION, installation_manifest
from .hia_agent_store import canonical_digest, decode_data, digest, stable_read, wire
from .hia_pair8_package import PROFILE, _exclusive, recheck_pair8_package

REQUEST = "hepta.hia.worker.pair8-review-request.v1"
REPORT = "hepta.hia.worker.pair8-review-report.v1"
LIMIT = 65536
MAX_REQUEST = 4096


def _require(ok):
    if not ok:
        raise ValueError("Pair8 Worker review admission failed")


def request_bytes(installation, artifact_profile, artifact, upload_request_key):
    """Canonical, bounded operator request for an existing ordinary Worker upload."""
    request = dict(schema=REQUEST, profile=PROFILE, installation=installation,
                   artifact_profile=artifact_profile, artifact=artifact, upload_request_key=upload_request_key)
    request["request_sha256"] = digest(request)
    data = wire(request) + b"\n"
    _require(len(data) <= MAX_REQUEST)
    return data


def _identity(path, *, directory=False):
    info = path.lstat()
    _require(path == path.resolve(strict=True) and info.st_uid == os.geteuid() and not info.st_mode & 0o022)
    if directory:
        _require(stat.S_ISDIR(info.st_mode))
    else:
        _require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1)
    return info.st_dev, info.st_ino


def _reference(ref):
    _require(type(ref) is dict and set(ref) == {"id", "sha256", "uri"} and canonical_digest(ref["sha256"])
             and re.fullmatch("a-[0-9a-f]{32}", ref["id"]) and re.fullmatch("hia://artifacts/[0-9a-f]{32}", ref["uri"]))


def _file(db, files, ref, kind):
    _reference(ref)
    row, = db.execute("SELECT sha256,uri,kind,metadata,content_key FROM artifacts WHERE id=?", (ref["id"],))
    key = digest(dict(sha256=ref["sha256"], kind=kind, metadata={}))
    _require(row == (ref["sha256"], ref["uri"], kind, "{}", key))
    path = files / ref["sha256"]
    identity = _identity(path)
    observed = path.lstat()
    _require(not observed.st_mode & 0o222)
    data = stable_read(path, LIMIT)
    _require(sha256(data).hexdigest() == ref["sha256"] and identity == _identity(path))
    return data, (identity, observed.st_ctime_ns, observed.st_mtime_ns)


def _snapshot(root, request):
    """Read only. Require the exact input kind, root-bound profile and completed upload journal."""
    files, database = root / "artifacts", root / "state.sqlite3"

    def namespace():
        original = _identity(root, directory=True), _identity(files, directory=True), _identity(database)
        for suffix in ("-wal", "-shm", "-journal"):
            sidecar = Path(str(database) + suffix)
            if os.path.lexists(sidecar):
                _identity(sidecar)
        return original

    identity = namespace()
    profile, ref = request["artifact_profile"], request["artifact"]
    with closing(sqlite3.connect(database.as_uri() + "?mode=ro", uri=True, timeout=2)) as db:
        db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 1 << 20)
        db.execute("PRAGMA query_only=ON")
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("BEGIN")
        (issued,), = db.execute("SELECT artifact FROM profiles WHERE id=? AND sha256=?",
                                (profile["id"], profile["sha256"]))
        profile_ref = decode_data(issued)
        _require(profile_ref["sha256"] == profile["sha256"])
        _, profile_identity = _file(db, files, profile_ref, "profile")
        raw, file_identity = _file(db, files, ref, "input")
        key = request["upload_request_key"]
        args = dict(request_key=key, catalog_sha256=request["installation"]["catalog_sha256"],
                    artifact_profile=profile, source=dict(kind="utf8", text=raw.decode("utf-8")))
        upload = digest(dict(tool="hia_artifact", arguments=args))
        original, = db.execute("SELECT digest,tool,state,response FROM requests WHERE key=?",
                               (digest(dict(tool="hia_artifact", key=key)),))
        response = dict(contract_version=VERSION, request_id="r-" + upload, status="completed",
                        result=dict(artifact=ref, byte_length=str(len(raw)),
                                    content_admitted_as_program=False, execution_authority_granted=False))
        _require(original == (upload, "hia_artifact", "completed", wire(response).decode()))
    _require(namespace() == identity)
    return raw, upload, identity, issued, profile_identity, file_identity


def _review(args, stream):
    _exclusive()
    _require(args.pair8_package_review_profile == PROFILE and args.request_json_stdin is True)
    installation = installation_manifest()
    expected = {k+"_sha256": getattr(args, "expected_"+k+"_sha256") for k in ("worker", "backend", "catalog")}
    _require(expected == installation and canonical_digest(args.expected_package_sha256))
    root = args.artifact_root
    _require(root.is_dir() and root.resolve(strict=True) == root)
    body = dict(schema="hepta.hia.agent.artifact-profile.v1", inline_utf8_characters=LIMIT,
                max_path_bytes=8 * 1024**2, path_root_count=1, path_roots_sha256=digest([str(root)]),
                symlink_capture=False, path_authority="administrator configured roots only")
    profile = dict(id="hia-artifact-v1", sha256=digest(body))
    raw = stream.read(MAX_REQUEST+1)
    _require(0 < len(raw) <= MAX_REQUEST)
    request = decode_data(raw)
    ref, key = request["artifact"], request["upload_request_key"]
    _reference(ref)
    _require(re.fullmatch("[A-Za-z0-9][A-Za-z0-9_.:/-]{0,191}", key)
             and ref["sha256"] == args.expected_package_sha256
             and raw == request_bytes(installation, profile, ref, key))
    before = _snapshot(args.state_root, request)
    report = dict(schema=REPORT, profile=PROFILE, installation=installation, artifact=ref, artifact_profile=profile,
                  request_sha256=request["request_sha256"], upload_request_sha256=before[1],
                  package_sha256=ref["sha256"], package_bytes=len(before[0]), artifact_executed=False,
                  execution_authority=False, deployment_authority=False, release_qualified=False)
    try:
        review = recheck_pair8_package(before[0], expected_sha256=args.expected_package_sha256)
    except ValueError as exc:
        if str(exc) != "E_HIA_PAIR8_PACKAGE: fresh checked package differs":
            raise
        report.update(status="rejected", code="E_HIA_PAIR8_PACKAGE", reason="fresh checked package differs")
    else:
        report.update(status="verified", review=review)
    _exclusive()
    _require(before == _snapshot(args.state_root, request) and installation_manifest() == installation)
    return report


def review_command(argv):
    """Separate parser to keep ordinary tool dispatch and all producer modes disjoint."""
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--pair8-package-review-profile", choices=(PROFILE,), required=True)
    parser.add_argument("--request-json-stdin", action="store_true", required=True)
    for key in ("state-root", "artifact-root"):
        parser.add_argument("--" + key, required=True, type=Path)
    for key in ("worker", "backend", "catalog", "package"):
        parser.add_argument("--expected-" + key + "-sha256", required=True)
    args = parser.parse_args(argv)
    try:
        flags = [arg.partition("=")[0] for arg in argv if arg.startswith("--")]
        _require(len(set(flags)) == len(flags))
        report = _review(args, sys.stdin.buffer)
        data = wire(report)
    except (ValueError, TypeError, KeyError, AttributeError, IndexError, ImportError, OSError,
            RecursionError, OverflowError, RuntimeError, sqlite3.Error):
        # Never echo paths, original bytes or an untrusted correlation on admission failure.
        sys.stdout.buffer.write(json.dumps(dict(schema=REPORT, status="rejected",
            code="E_HIA_PAIR8_WORKER_REVIEW", execution_authority=False, deployment_authority=False,
            release_qualified=False), sort_keys=True, separators=(",", ":")).encode() + b"\n")
        return 2
    sys.stdout.buffer.write(data + b"\n")
    return 0 if report["status"] == "verified" else 2

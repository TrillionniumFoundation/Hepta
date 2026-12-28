"""Opt-in Pair8 publication guard for live, ordinary Worker state.

Consume the original Core proof through the existing HIA verifier. Reopen the
uploaded package through the selected Worker verification protocol. Neither
operation can mint a native build, turn a package into execution authority,
or substitute for the load observations required by hia-checked-release-v1.
"""
from __future__ import annotations

from contextlib import closing, contextmanager
from copy import copy
from hashlib import sha256
import io
import os
from pathlib import Path
import re
import sqlite3
import tempfile
import time
from types import SimpleNamespace

from . import hia_pair8_worker as worker
from .hia_agent_store import AgentStore, canonical_digest, decode_data, digest, wire
from .hia_assurance_profile import PROFILE as RELEASE, REQUIRED_CLAIMS
from .hia_pair8_package import PROFILE, _exclusive, _require

_REQUIRED = ("worker_state_root", "worker_artifact_root", "worker_review_request",
             "worker_review_report", "expected_worker_review_sha256",
             "worker_verification_key", "expected_core_receipt_sha256")


def add_arguments(parser, *, native=False):
    from argparse import Action, ArgumentError

    class Once(Action):
        def __call__(self, parser, namespace, values, option_string=None):
            if getattr(namespace, self.dest, None) is not None:
                raise ArgumentError(self, "duplicate Worker publication selection")
            setattr(namespace, self.dest, values)

    group = parser.add_argument_group("Optional original Worker proof gate for static publication")
    for name in ("worker-state-root", "worker-artifact-root", "worker-review-request", "worker-review-report"):
        group.add_argument("--"+name, action=Once, type=Path)
    group.add_argument("--expected-worker-review-sha256", action=Once, help="Trusted SHA-256 of the exact successful Worker stdout")
    group.add_argument("--worker-verification-key", action=Once, help="Original hia_verify request key")
    group.add_argument("--expected-core-receipt-sha256", action=Once, help="Digest of the issued Core verification receipt")
    group.add_argument("--core-state-root", action=Once, type=Path, help="Only when hia_verify used a separate Worker store")
    if native:
        group = parser.add_argument_group("Optional static native build for a Worker-reviewed package")
        roots = group.add_mutually_exclusive_group()
        roots.add_argument("--new-native-build-root", type=Path, action=Once, help="New private static build store")
        roots.add_argument("--recheck-native-build-root", type=Path, action=Once, help="Existing static build store")
        for name in ("linker", "build-receipt", "refinement-receipt"):
            group.add_argument("--expected-"+name+"-sha256", action=Once)
        group = parser.add_argument_group("Optional ordinary frozen baseline on retained native replay")
        group.add_argument("--baseline-request-prefix", action=Once, help="Worker keys for the frozen evaluation inputs")
        for name in ("equivalence", "build", "refinement"):
            group.add_argument("--expected-baseline-"+name+"-sha256", action=Once)


def selected(args):
    wanted = [getattr(args, name, None) is not None for name in _REQUIRED]
    enabled = any(wanted) or getattr(args, "core_state_root", None) is not None
    if enabled:
        _require(all(wanted), "Worker publication requires both original proof selections and pins")
        _require(canonical_digest(args.expected_core_receipt_sha256)
                 and canonical_digest(args.expected_worker_review_sha256)
                 and re.fullmatch("[A-Za-z0-9][A-Za-z0-9_.:/-]{0,191}", args.worker_verification_key),
                 "invalid Worker publication pin or verification key")
    return enabled


class _ProofStore(AgentStore):
    """Borrow only an existing read transaction. No bootstrap or repair in the selected namespace."""
    def __init__(self, root, db):
        self.root, self.artifacts, self.db = root, root/"artifacts", db
        self.observed = {}

    def put(self, *args, **kwargs):
        raise ValueError("read-only Worker proof snapshot")

    def get(self, ref, *, kind=None):
        worker._reference(ref)
        path = self.artifacts/ref["sha256"]
        identity = worker._identity(path)
        info = path.lstat()
        _require(not info.st_mode & 0o222 and info.st_size <= 1 << 20, "invalid retained proof artifact")
        result = super().get(ref, kind=kind)
        row, = self.db.execute("SELECT kind,content_key,metadata FROM artifacts WHERE id=?", (ref["id"],))
        key = digest(dict(sha256=ref["sha256"], kind=row["kind"], metadata=result[1]))
        _require(row["content_key"] == key and row["metadata"] == wire(result[1]).decode(),
                 "proof artifact metadata changed")
        stamp = (identity, info.st_ctime_ns, info.st_mtime_ns, key)
        _require(worker._identity(path) == identity and self.observed.setdefault(ref["id"], stamp) == stamp,
                 "retained proof artifact changed")
        return result

    def check_profile(self, ref, expected):
        body = super().check_profile(ref, expected)
        _require(digest(body) == ref["sha256"], "original profile changed")
        return body


def _release_scope(service):
    """Consume matching discovery from the original Worker, including its explicit unavailability."""
    expected = service.resources["checked_release"]["sha256"]
    key = digest(dict(sha256=expected, kind="discovery", metadata={}))
    row, = service.store.db.execute("SELECT id,uri,sha256 FROM artifacts WHERE content_key=?", (key,))
    profile, _ = service.store.get_json(dict(row), kind="discovery")
    _require(digest(profile) == expected and profile["profile"] == RELEASE and profile["available"] is False
             and profile["installation"] == service.identities and profile["execution_profile"] is None
             and profile["required_claims"] == list(REQUIRED_CLAIMS)
             and profile["claims"]["execution_authority_granted"] is False,
             "different checked release authority")
    return dict(checked_release_profile=profile["profile"], checked_release_available=profile["available"],
                checked_release_sha256=expected, required_claims=profile["required_claims"],
                outstanding=[name for name in profile["obligations"] if name != "core_admission"])


def _original_core(service, key, pin, doc):
    """Resolve the terminal by its existing journal key and require the independent receipt pin."""
    db = service.store.db
    row, = db.execute("SELECT digest,tool,state,response FROM requests WHERE key=?",
                      (digest(dict(tool="hia_verify", key=key)),))
    _require(row["tool"] == "hia_verify" and row["state"] == "completed", "unfinished Core verification")
    response = decode_data(row["response"])
    result = response["result"]
    ref = result["verification_receipt"]
    _require(row["response"] == wire(response).decode() and ref["sha256"] == pin
             and response["status"] == "completed" and result["adopted"] is False
             and response["request_id"] == "r-"+row["digest"], "different Core receipt")
    record, _ = service.store.get_json(ref, kind="verification-receipt")
    checks = record["checks"]
    claims = [item["claim"] for item in checks]
    _require(len(claims) == 2 and set(claims) == {"core_admission", "behavior_equivalence"}
             and record["subject"] == {"kind": "core"}
             and record["validation_profile"] == service.profiles["validation"]
             and all(item["status"] == "proved" and item["global_safety_proved"] is False
                     and item["execution_authority_granted"] is False for item in checks),
             "missing or unproved Worker Core claims")
    args = dict(request_key=key, catalog_sha256=service.catalog_sha256, context=record["context"], claims=claims,
                candidate=record["candidate"], base_program=record["base_program"],
                subject=record["subject"], validation_profile=record["validation_profile"])
    _require(digest(service._journal_request_binding("hia_verify", args)) == row["digest"]
             and wire(checks) == wire(result["checks"]), "changed Worker verification request or scope")
    service._replay_verification(response, args)
    context = service._context(record["context"])
    metadata, = db.execute("SELECT created_ns,artifact FROM contexts WHERE id=?", (record["context"]["id"],))
    _require(decode_data(metadata["artifact"])["sha256"] == record["context"]["sha256"]
             and 0 < int(metadata["created_ns"]) <= time.time_ns(), "changed Worker context")
    service.store.observed["context"] = tuple(metadata)
    service.store.observed["verification"] = digest(response)
    service._budget(context)
    for name, field in (("base", "base_program"), ("candidate", "candidate")):
        raw, owner = service.store.get(record[field], kind="core")
        _require(owner == dict(context=record["context"]) and raw.hex() == doc["subjects"][name]
                 and record[name+"_core_sha256"] == doc["subject_sha256"][name], "different Worker Core subject")
    check, = [item for item in checks if item["claim"] == "behavior_equivalence"]
    proof, _ = service.store.get_json(check["evidence_artifact"], kind="verification-evidence")
    return dict(request_sha256=row["digest"], receipt_sha256=pin, context_sha256=record["context"]["sha256"],
                claims=claims, **_match_behavior(check, proof, doc))


def _match_behavior(check, proof, doc):
    """Require the exact original proof method, even for reflexive Core pairs."""
    binding = {k: v for k, v in check.items() if k not in ("evidence_artifact", "assumptions_artifact")}
    pin = check["evidence_artifact"]["sha256"]
    _require(wire(proof["proof_binding"]) == wire(binding) and digest(proof) == pin,
             "changed equivalence evidence")
    if doc["subjects"]["base"] == doc["subjects"]["candidate"]:
        raw = bytes.fromhex(doc["subjects"]["base"])
        identity = sha256(raw).hexdigest()
        expected = dict(method="canonical_core_identity", all_inputs=True,
                        base_sha256=identity, candidate_sha256=identity, proof_binding=binding)
        _require(doc["subject_sha256"]["base"] == doc["subject_sha256"]["candidate"] == identity
                 and wire(proof) == wire(expected), "missing exact Core identity evidence")
        return dict(method="canonical_core_identity", evidence_sha256=pin, worker_core_queries=0)
    _require(proof.get("method") != "canonical_core_identity", "identity cannot prove different programs")
    body = {k: v for k, v in proof.items() if k not in ("proof_binding", "verification_sha256")}
    supplied = doc["proof"]
    _require(digest(body) == proof["verification_sha256"] and body["status"] == "verified"
             and body["profile"] == supplied["core_profile"]
             and body["checker_sha256"] == supplied["core_checker_sha256"]
             and body["policy_sha256"] == supplied["policy_sha256"]
             and not body["preconditions"] and not body["model_obligations"]
             and wire({k:v for k,v in body["solver"].items() if k != "library_path"}) == wire(supplied["solver"]),
             "Core proof selection differs from the supplied package")
    queries = [dict(name=f"core_{i}", result=item["result"], query_sha256=item["smt2_sha256"], smt2=item["smt2"])
               for i, item in enumerate(body["obligations"])]
    _require(wire(queries) == wire(supplied["core_queries"]), "Worker Core queries differ from fresh package queries")
    return dict(verification_sha256=proof["verification_sha256"])


@contextmanager
def _read_snapshot(root, service):
    """Read original bytes only. Never bootstrap or repair a retained proof namespace."""
    database = root/"state.sqlite3"

    def namespace():
        original = (worker._identity(root, directory=True), worker._identity(root/"artifacts", directory=True),
                    worker._identity(database))
        for suffix in ("-wal", "-shm", "-journal"):
            sidecar = Path(str(database)+suffix)
            if os.path.lexists(sidecar):
                worker._identity(sidecar)
        return original

    identity = namespace()
    with closing(sqlite3.connect(database.as_uri()+"?mode=ro", uri=True, timeout=2)) as db:
        db.row_factory = sqlite3.Row
        db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 1 << 20)
        db.execute("PRAGMA query_only=ON")
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("BEGIN")
        consumer = copy(service)
        consumer.store = _ProofStore(root, db)
        yield consumer, identity
    _require(namespace() == identity, "original proof store changed")


def _core_snapshot(root, args, doc, installation):
    from .hia_agent_service import HIAAgentService
    # Generate the current profile identities in disposable state only. The
    # original proof consumer reads every retained reference from the live DB.
    with tempfile.TemporaryDirectory(prefix="hia-pair8-profiles-") as fresh, closing(
            HIAAgentService(fresh, artifact_roots=[args.worker_artifact_root])) as service:
        _require(service.identities == installation, "Worker implementation changed")
        with _read_snapshot(root, service) as (consumer, identity):
            proof = _original_core(consumer, args.worker_verification_key, args.expected_core_receipt_sha256, doc)
            scope = _release_scope(consumer)
            observed = consumer.store.observed
    return dict(proof=proof, identity=identity, observed=observed, scope=scope)


def guard(args, payload, receipt, capture):
    """Return public static evidence and a mandatory pre/post-publication callback."""
    request_bytes = capture(args.worker_review_request, worker.MAX_REQUEST)
    report_bytes = capture(args.worker_review_report, 8192)
    _require(sha256(report_bytes).hexdigest() == args.expected_worker_review_sha256,
             "different pinned Worker report")
    root = args.core_state_root if args.core_state_root is not None else args.worker_state_root
    installation = worker.installation_manifest()
    doc = decode_data(payload)
    request = decode_data(request_bytes)
    selected_worker = SimpleNamespace(
        state_root=args.worker_state_root, artifact_root=args.worker_artifact_root,
        pair8_package_review_profile=PROFILE, request_json_stdin=True, expected_package_sha256=sha256(payload).hexdigest(),
        **{"expected_"+k:v for k,v in installation.items()})

    def snapshot():
        _exclusive()
        upload = worker._snapshot(args.worker_state_root, request)
        _require(upload[0] == payload, "original Worker package differs from this output")
        core = _core_snapshot(root, args, doc, installation)
        _require(worker.installation_manifest() == installation, "Worker installation changed")
        return upload, core

    def checked_snapshot():
        try:
            return snapshot()
        except (KeyError, IndexError, TypeError, AttributeError, OverflowError,
                RuntimeError, RecursionError, sqlite3.Error) as exc:
            raise ValueError("E_HIA_PAIR8_PACKAGE: missing or changed Worker proof inputs") from exc

    try:
        actual = worker._review(selected_worker, io.BytesIO(request_bytes))
        _require(wire(actual)+b"\n" == report_bytes and actual["status"] == "verified"
                 and wire(actual["review"]) == wire(receipt), "review report is not the fresh Worker result")
    except (KeyError, IndexError, TypeError, AttributeError, OverflowError,
            RuntimeError, RecursionError, sqlite3.Error) as exc:
        raise ValueError("E_HIA_PAIR8_PACKAGE: invalid Worker review") from exc
    before = checked_snapshot()

    def unchanged():
        _require(checked_snapshot() == before, "Worker evidence changed during publication")

    _, core = before
    evidence = dict(schema="hepta.hia.pair8-worker-evidence.v1", installation=installation,
        **core["scope"], core_verification=core["proof"], review_sha256=args.expected_worker_review_sha256,
        review_request_sha256=actual["request_sha256"], upload_request_sha256=actual["upload_request_sha256"],
        package_sha256=actual["package_sha256"], subject_sha256=receipt["subject_sha256"],
        supplied_image_reverified=True, native_build_receipt_checked=False, loaded_bytes_bound=False,
        evaluation_baseline_bound=False, slot_adopted=False,
        execution_authority=False, deployment_authority=False, release_qualified=False)
    return evidence, unchanged

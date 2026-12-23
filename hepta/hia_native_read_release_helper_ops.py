"""Private, fixed native Read v2 journal operations for original owners.

The bootstrap loads this module from captured, pinned source bytes. This
interface cannot release a lease, recover a pending intent, launch a Worker,
retire a release, or delete an installation.
"""
from __future__ import annotations
from . import hia_installed_release_ledger_protocol as p
from .hia_installed_release_ledger_native import NativeInstalledReleaseLedger
from .hia_installed_release_journal import LedgerCustodyError, LedgerRecoveryRequired
from .hia_native_read_release_journal import NativeReadReleaseJournal

REQUEST_SCHEMA = "hepta.hia.installed-release-ledger-helper-request.v2"
RESULT_SCHEMA = "hepta.hia.installed-release-ledger-helper-result.v2"
OPERATIONS = ("bind_first_owner", "observe", "fence_original")
REQUEST_FIELDS = {"schema", "operation", "subject_sha256", "lease_sha256",
                  "body_sha256", "job_sha256"}


def request(value, subject_sha256):
    if type(value) is not dict or set(value) != REQUEST_FIELDS:
        raise ValueError("closed original-owner request required")
    if value["schema"] != REQUEST_SCHEMA or value["operation"] not in OPERATIONS:
        raise ValueError("unsupported original-owner operation")
    for name in ("subject_sha256", "lease_sha256", "body_sha256", "job_sha256"):
        if p.digest_bytes(value[name]) == p.ZERO:
            raise ValueError("nonzero original-owner binding required")
    if value["subject_sha256"] != subject_sha256:
        raise ValueError("request cannot select another installed Worker subject")
    return dict(value)


def _observation(journal, owner):
    observed = journal.observe()
    if observed["intent"] is not None:
        raise LedgerRecoveryRequired("original pending intent requires separate operator reconciliation")
    state = p.snapshot(observed["state"])
    row = None
    if owner is not None:
        row = next((row for row in state["leases"]
                    if row["lease"] == owner["lease_sha256"]), None)
        if row is not None:
            if (row["body"] != owner["body_sha256"]
                    or row["job"] not in (p.ZERO.hex(), owner["job_sha256"])):
                raise LedgerCustodyError("retained original lease/body/job differs")
    return observed["state"], state, row


def operate(config, subject_raw, image_raw, owner, guard, *, initialize_offline=False):
    """Apply only the fixed original-owner slice, with no automatic recovery."""
    policy = NativeInstalledReleaseLedger(
        image_raw, config["policy_image"]["sha256"], config["policy_source"]["sha256"])
    guard()
    changed = False
    with NativeReadReleaseJournal(
            config["journal_root"], subject_raw, config["authority_sha256"],
            policy, create=initialize_offline) as journal:
        raw, state, row = _observation(journal, owner)
        if initialize_offline:
            operation, status = "initialize_offline", "INITIALIZED"
            changed = True
        else:
            operation = owner["operation"]
            bindings = {"lease": p.digest_bytes(owner["lease_sha256"]),
                        "body": p.digest_bytes(owner["body_sha256"])}
            if operation == "bind_first_owner":
                guard()
                receipt = journal.apply_observed(p.ACQUIRE, **bindings)
                changed |= receipt.changed
                guard()
                receipt = journal.apply_observed(
                    p.BIND, **bindings, job=p.digest_bytes(owner["job_sha256"]))
                changed |= receipt.changed
            elif operation == "fence_original":
                # An unbound reservation remains charged. A supplied job cannot
                # turn it into an authenticated never-submitted observation.
                if row is None or row["job"] != owner["job_sha256"]:
                    raise LedgerCustodyError("only the retained bound original job can be fenced")
                guard()
                receipt = journal.apply_observed(
                    p.UNKNOWN, **bindings, job=p.digest_bytes(owner["job_sha256"]))
                changed |= receipt.changed
            raw, state, row = _observation(journal, owner)
            if operation == "bind_first_owner":
                if row is None or row["state"] != p.BOUND or row["job"] != owner["job_sha256"]:
                    raise LedgerCustodyError("original native bind did not retain its complete job")
                status = "BOUND"
            elif operation == "fence_original":
                if row is None or row["state"] != p.FENCED:
                    raise LedgerCustodyError("original native fence was not retained")
                status = "FENCED"
            else:
                status = "ABSENT" if row is None else "OBSERVED"
        guard()
        from hashlib import sha256
        return {
            "schema": RESULT_SCHEMA, "operation": operation, "status": status,
            "subject_sha256": journal.subject, "collection_sha256": journal.collection,
            "worker_inventory_sha256": journal.inventory, "authority_sha256": journal.authority,
            "sequence": state["sequence"], "phase": state["phase"],
            "current_reference": state["current_reference"],
            "rollback_reference": state["rollback_reference"],
            "state_sha256": sha256(raw).hexdigest(), "state_bytes": len(raw),
            "lease_sha256": None if owner is None else owner["lease_sha256"],
            "body_sha256": None if owner is None else owner["body_sha256"],
            "job_sha256": None if owner is None else owner["job_sha256"],
            "retained_lease": row, "changed": changed, "pending_intent": False,
            "recovered_original_update": False,
            "process_launch_authorized": False,
            "installed_release_deletion_authorized": False,
        }


# A separate protocol selected only by the fixed declared-domain bootstrap.
# The original v2 request and operation functions above remain unchanged.
DECLARED_CONFIG_SCHEMA = "hepta.hia.installed-release-ledger-helper-config.v3"
DECLARED_CONFIG_FIELDS = {"schema", "subject", "policy_image", "policy_source", "helper",
                          "authority_sha256", "journal_root", "modules", "evidence_domain"}
DECLARED_REQUEST_SCHEMA = "hepta.hia.installed-release-ledger-helper-request.v3"
DECLARED_RESULT_SCHEMA = "hepta.hia.installed-release-ledger-helper-result.v3"
DECLARED_REQUEST_FIELDS = REQUEST_FIELDS | {"evidence_domain_sha256"}


def request_in_domain(value, subject_sha256, expected_domain_sha256):
    """Close the new request against an independently frozen declaration pin."""
    if type(value) is not dict or set(value) != DECLARED_REQUEST_FIELDS:
        raise ValueError("closed declared-domain original-owner request required")
    if value["schema"] != DECLARED_REQUEST_SCHEMA or value["operation"] not in OPERATIONS:
        raise ValueError("unsupported declared-domain original-owner operation")
    for name in ("subject_sha256", "lease_sha256", "body_sha256", "job_sha256",
                 "evidence_domain_sha256"):
        if p.digest_bytes(value[name]) == p.ZERO:
            raise ValueError("nonzero declared original-owner binding required")
    if p.digest_bytes(expected_domain_sha256) == p.ZERO:
        raise ValueError("nonzero independent declaration pin required")
    if value["subject_sha256"] != subject_sha256:
        raise ValueError("request cannot select another installed Worker subject")
    if value["evidence_domain_sha256"] != expected_domain_sha256:
        raise ValueError("request cannot select another evidence declaration")
    return dict(value)


def operate_in_domain(config, subject_raw, image_raw, owner, guard, *,
                      domain_raw, expected_domain_sha256, initialize_offline=False):
    """The original native transitions under an independently pinned domain."""
    from hashlib import sha256
    from .hia_native_read_release_subject import validate_subject_in_domain
    if (type(config) is not dict or set(config) != DECLARED_CONFIG_FIELDS
            or config["schema"] != DECLARED_CONFIG_SCHEMA
            or type(config["evidence_domain"]) is not dict
            or set(config["evidence_domain"]) != {"path", "sha256"}
            or config["evidence_domain"]["sha256"] != expected_domain_sha256):
        raise ValueError("closed independently pinned declared helper configuration required")
    validate_subject_in_domain(subject_raw, domain_raw, expected_domain_sha256)
    if initialize_offline:
        if owner is not None:
            raise ValueError("offline initialization accepts no owner request")
    else:
        owner = request_in_domain(owner, sha256(subject_raw).hexdigest(), expected_domain_sha256)
    policy = NativeInstalledReleaseLedger(
        image_raw, config["policy_image"]["sha256"], config["policy_source"]["sha256"])
    guard()
    changed = False
    with NativeReadReleaseJournal(
            config["journal_root"], subject_raw, config["authority_sha256"],
            policy, create=initialize_offline, declared_domain_raw=domain_raw,
            expected_domain_sha256=expected_domain_sha256) as journal:
        raw, state, row = _observation(journal, owner)
        if initialize_offline:
            operation, status = "initialize_offline", "INITIALIZED"
            changed = True
        else:
            operation = owner["operation"]
            bindings = {"lease": p.digest_bytes(owner["lease_sha256"]),
                        "body": p.digest_bytes(owner["body_sha256"])}
            if operation == "bind_first_owner":
                guard()
                receipt = journal.apply_observed(p.ACQUIRE, **bindings)
                changed |= receipt.changed
                guard()
                receipt = journal.apply_observed(
                    p.BIND, **bindings, job=p.digest_bytes(owner["job_sha256"]))
                changed |= receipt.changed
            elif operation == "fence_original":
                # An unbound reservation remains charged. A supplied job cannot
                # turn it into an authenticated never-submitted observation.
                if row is None or row["job"] != owner["job_sha256"]:
                    raise LedgerCustodyError("only the retained bound original job can be fenced")
                guard()
                receipt = journal.apply_observed(
                    p.UNKNOWN, **bindings, job=p.digest_bytes(owner["job_sha256"]))
                changed |= receipt.changed
            raw, state, row = _observation(journal, owner)
            if operation == "bind_first_owner":
                if row is None or row["state"] != p.BOUND or row["job"] != owner["job_sha256"]:
                    raise LedgerCustodyError("original native bind did not retain its complete job")
                status = "BOUND"
            elif operation == "fence_original":
                if row is None or row["state"] != p.FENCED:
                    raise LedgerCustodyError("original native fence was not retained")
                status = "FENCED"
            else:
                status = "ABSENT" if row is None else "OBSERVED"
        guard()
        from hashlib import sha256
        return {
            "schema": DECLARED_RESULT_SCHEMA, "operation": operation, "status": status,
            "evidence_domain": {"bytes": len(domain_raw), "sha256": expected_domain_sha256},
            "subject_sha256": journal.subject, "collection_sha256": journal.collection,
            "worker_inventory_sha256": journal.inventory, "authority_sha256": journal.authority,
            "sequence": state["sequence"], "phase": state["phase"],
            "current_reference": state["current_reference"],
            "rollback_reference": state["rollback_reference"],
            "state_sha256": sha256(raw).hexdigest(), "state_bytes": len(raw),
            "lease_sha256": None if owner is None else owner["lease_sha256"],
            "body_sha256": None if owner is None else owner["body_sha256"],
            "job_sha256": None if owner is None else owner["job_sha256"],
            "retained_lease": row, "changed": changed, "pending_intent": False,
            "recovered_original_update": False,
            "process_launch_authorized": False,
            "installed_release_deletion_authorized": False,
        }

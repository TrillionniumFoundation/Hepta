"""Exact package-source changes made by the December 9 audit.

The physical manifest remains in the caller's capture. Only its fully checked
predecessor is supplied to the retained package reader. This relation records
source packaging and authoring names; it transfers no execution qualification.
"""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path

SELF = "tools/hia_audit_package_successor.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
PROFILE = "tests/fixtures/hia_audit_package_successor_v1.json"
PROFILE_PIN = {'bytes': 6564, 'sha256': '35d7c3a21c61ad76218013718d6ed032b965fc82a947a4329135c9487dc14faa'}
MANIFEST = "MANIFEST.in"
CONTRACT = "docs/HIA_SELFHOST_CORE_SUPPORT.json"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pin(raw):
    require(type(raw) is bytes, "audit source relation requires immutable bytes")
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def profile(read):
    require(read(SELF) == EXECUTED_SOURCE,
            "audit source relation differs from the executing helper")
    raw = read(PROFILE)
    require(pin(raw) == PROFILE_PIN, "complete audit package profile differs")
    value = json.loads(raw)
    require(value["schema"] == "hepta.hia.audit-package-source-successor.v1"
            and value["base_commit"] == "7dffa867f8fa6cea68ecc1eafb373196850c0468"
            and value["native_source_identity_changed"] is False
            and value["native_execution_claimed"] is False
            and value["whole_native_delivery_qualified"] is False,
            "audit package profile changed its source-only scope")
    require(pin(read(CONTRACT)) == value["unchanged_native_contract"],
            "audit packaging relation cannot qualify a changed native contract")
    return value


def project(raw, relation, *, reverse):
    """Apply complete fixed byte splices, checking both source endpoints."""
    before, after = ("after", "before") if reverse else ("before", "after")
    require(pin(raw) == relation[before], "complete audit manifest endpoint differs")
    old, new = ("new", "old") if reverse else ("old", "new")
    result, cursor = [], 0
    for edit in relation["edits"]:
        offset = edit[old + "_offset"]
        previous = bytes.fromhex(edit[old + "_hex"])
        following = bytes.fromhex(edit[new + "_hex"])
        require(type(offset) is int and cursor <= offset <= len(raw)
                and raw[offset:offset + len(previous)] == previous,
                "audit manifest splice differs or overlaps")
        result.extend((raw[cursor:offset], following))
        cursor = offset + len(previous)
    result = b"".join((*result, raw[cursor:]))
    require(pin(result) == relation[after], "complete reconstructed audit manifest differs")
    return result


def manifest_predecessor(raw, read):
    selected = profile(read)
    relation = selected["manifest_relation"]
    previous = project(raw, relation, reverse=True)
    require(project(previous, relation, reverse=False) == raw,
            "audit manifest forward replay differs")
    return previous


def _names(raw):
    lines = raw.decode("utf-8").splitlines()
    require(all(not line.strip() or line.startswith("#") or line.startswith("include ")
                for line in lines), "audit manifest has an undeclared directive")
    names = [line.removeprefix("include ") for line in lines if line.startswith("include ")]
    require(len(names) == len(set(names)), "audit manifest has duplicate members")
    return names


def extend_caller_profile(previous, read, extend_previous):
    """Compose the unchanged older reader with explicitly reviewed new inputs."""
    selected = profile(read)
    current = read(MANIFEST)
    prior = manifest_predecessor(current, read)

    def retained_read(name):
        return prior if name == MANIFEST else read(name)

    result = deepcopy(extend_previous(previous, retained_read))
    require(result["current_manifest"] == pin(prior),
            "retained package reader selected a different manifest")
    fields = ("original_sdist_support", "additional_sdist_support")
    old_names = set(_names(prior))
    renamed_old, renamed_new = set(), set()
    for row in selected["source_renames"]:
        old, new = row["before"], row["after"]
        require(old != new and old not in renamed_old and new not in renamed_new
                and sum(result[field].count(old) for field in fields) == 1
                and all(new not in result[field] for field in fields),
                "audit authoring rename is not an exact single package member")
        require(pin(read(new)) == row["unchanged_bytes"],
                "renamed authoring template changed its bytes")
        for field in fields:
            result[field] = [new if name == old else name for name in result[field]]
        renamed_old.add(old)
        renamed_new.add(new)
    added = selected["additional_sdist_support"]
    require(type(added) is list and added == sorted(set(added))
            and not set(added).intersection(old_names | renamed_new),
            "audit support additions overlap existing source members")
    result["additional_sdist_support"] += added
    require(set(_names(current)) == (old_names - renamed_old) | renamed_new | set(added),
            "audit manifest changed an undeclared package member")
    result["current_manifest"] = pin(current)
    result["audit_package_input_successor"] = {
        "profile": {"path": PROFILE, **PROFILE_PIN},
        "physical_manifest": pin(current),
        "retained_manifest": pin(prior),
        "complete_inverse_and_forward_replay_verified": True,
        "physical_capture_rewritten": False,
        "native_execution_claimed": False,
        "whole_native_delivery_qualified": False,
    }
    return result

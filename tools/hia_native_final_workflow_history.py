"""Complete workflow data history for the explicitly selected final source.

The two physical workflow files retain their current bytes. Each intervening
public Git version is recovered and checked in both directions before the
unchanged service reader receives its exact historical endpoint. This module
does not run a workflow, replace a physical capture, or transfer qualification.
"""
from __future__ import annotations

from hashlib import sha1, sha256
import json
from pathlib import Path
import re

from tools import hia_audit_package_successor as splices
from tools import hia_service_source_history as previous


ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_native_final_workflow_history.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
FIXTURE = "tests/fixtures/hia_native_final_workflow_history_v1.json"
FIXTURE_PIN = (34062, "8a82bb9c1afab7dc39fc28600fdcfbc97948486370e4a766f5481f7352bf83e5")
SCHEMA = "hepta.hia.native-final-workflow-history.v1"
SOURCE_HEAD = "66217b4d163341a0f90a2d26f0735dd4a3325a39"
AUTHORITY = "docs/HIA_NATIVE_SOURCE_AUTHORITY.json"
AUTHORITY_PROFILE = "native-proof-retirement-register-source-v1"
AUTHORITY_PIN = (112859, "f9ee94c7937c40ef68aacac70bcebd9a799ea920e22d99f90fced558f2d380ec")
CURRENT = {
    ".github/workflows/hia-native-source-derivation.yml":
        (38204, "9fe00c708a438a8caa369bdd92d333d35917a2837fd80b628db3b8834547eec7"),
    ".github/workflows/hia-release-input-custody.yml":
        (15728, "1c11c2376d520bf24cb74d98c016bdad36ee267b451bad3f554d221d08736848"),
}
VERSION_COUNTS = {
    ".github/workflows/hia-native-source-derivation.yml": 7,
    ".github/workflows/hia-release-input-custody.yml": 2,
}
READER_PINS = {
    "tools/hia_service_source_history.py":
        (2892, "8d128973203aeb2cbbeb9821ed92824b2f7db4f97f6bb21ceb3eeae0891bcd32"),
    "tools/hia_audit_package_successor.py":
        (5844, "cd19dc5736b603b41093559480c995b0a362b1ead1f5882f37b9e431572cec10"),
    "tests/fixtures/hia_service_source_profile_v1.json":
        (14169, "12dd3b54546e3d456a739d96dd74084fd6f5f221ab3a96550f85f9d894e3bfe2"),
}
RETAINED_RELATIONS = {
    "tests/fixtures/hia_current_source_derivation_v1.json":
        (14924, "87d2d376ace6be0f43781364e364356025bade91a2b34ddbe55e9c068b743677"),
    "tests/fixtures/hia_generation_source_derivation_v1.json":
        (9668, "71262f25731980b1687f976bcbd2df6d883d8c28e9cf8f4d5fc05b212a835144"),
}
FALSE_FIELDS = (
    "physical_capture_rewritten", "native_execution_claimed",
    "historical_qualification_transferred", "whole_cold_qualified",
    "whole_native_delivery_qualified",
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pin(raw):
    require(type(raw) is bytes, "complete immutable workflow bytes required")
    return len(raw), sha256(raw).hexdigest()


def mapping_pin(raw):
    return dict(zip(("bytes", "sha256"), pin(raw)))


def canonical(value):
    return (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()


def _read(name):
    return (ROOT / name).read_bytes()


def load_relation(read=None):
    read = _read if read is None else read
    require(read(SELF) == EXECUTED_SOURCE, "executing workflow history reader differs")
    require(Path(previous.__file__).resolve() == ROOT / "tools/hia_service_source_history.py"
            and Path(splices.__file__).resolve() == ROOT / "tools/hia_audit_package_successor.py",
            "workflow history imported another retained reader")
    for name, expected in {**READER_PINS, **RETAINED_RELATIONS}.items():
        require(pin(read(name)) == expected, "complete retained workflow source differs: " + name)
    require(pin(read(AUTHORITY)) == AUTHORITY_PIN, "final workflow authority domain differs")
    raw = read(FIXTURE)
    require(pin(raw) == FIXTURE_PIN, "complete final workflow history fixture differs")
    value = json.loads(raw)
    require(type(value) is dict and set(value) == {
        "schema", "source_head", "native_authority_profile", "native_authority",
        "scope", "files", "retained_relations", *FALSE_FIELDS}
        and canonical(value) == raw and value["schema"] == SCHEMA
        and value["source_head"] == SOURCE_HEAD
        and value["native_authority_profile"] == AUTHORITY_PROFILE
        and value["native_authority"] == dict(zip(("bytes", "sha256"), AUTHORITY_PIN))
        and all(value[name] is False for name in FALSE_FIELDS)
        and type(value["files"]) is dict and set(value["files"]) == set(CURRENT),
        "final workflow history changed its complete source-only scope")
    require(value["retained_relations"] == [
        {"path": name, **dict(zip(("bytes", "sha256"), expected))}
        for name, expected in RETAINED_RELATIONS.items()],
        "complete current/generation history inventory differs")
    for name, row in value["files"].items():
        require(type(row) is dict and set(row) == {"versions", "relations"}
                and type(row["versions"]) is list
                and len(row["versions"]) == VERSION_COUNTS[name]
                and type(row["relations"]) is list
                and len(row["relations"]) + 1 == len(row["versions"]),
                "complete intermediate workflow inventory differs: " + name)
        for version in row["versions"]:
            require(type(version) is dict and set(version) == {
                "source_commit", "source_tree", "git_blob", "bytes", "sha256"}
                and type(version["bytes"]) is int and version["bytes"] > 0
                and all(type(version[field]) is str
                        and re.fullmatch("[0-9a-f]{40}", version[field])
                        for field in ("source_commit", "source_tree", "git_blob"))
                and type(version["sha256"]) is str
                and re.fullmatch("[0-9a-f]{64}", version["sha256"]),
                "complete Git workflow endpoint identity differs")
        first, last = row["versions"][0], row["versions"][-1]
        require((first["bytes"], first["sha256"]) == previous.IDENTITIES[name][1]
                and (last["bytes"], last["sha256"]) == CURRENT[name],
                "service/current workflow endpoint differs")
        for index, relation in enumerate(row["relations"]):
            require(type(relation) is dict and set(relation) == {"before", "after", "edits"}
                    and type(relation["edits"]) is list and relation["edits"],
                    "complete workflow splice relation required")
            for role, version in (("before", row["versions"][index]),
                                  ("after", row["versions"][index + 1])):
                require(relation[role] == {key: version[key] for key in ("bytes", "sha256")},
                        "intermediate workflow relation endpoint differs")
    return value


def _checked_version(raw, identity):
    require(mapping_pin(raw) == {key: identity[key] for key in ("bytes", "sha256")},
            "complete intermediate workflow bytes differ")
    blob = sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    require(blob == identity["git_blob"], "complete intermediate Git workflow blob differs")


def workflow_versions(name, raw=None, *, read=None):
    """Recover every complete public endpoint without changing physical files."""
    read = _read if read is None else read
    relation = load_relation(read)
    require(name in CURRENT, "registered complete workflow history required")
    physical = read(name) if raw is None else raw
    row = relation["files"][name]
    _checked_version(physical, row["versions"][-1])
    values = [physical]
    for index in reversed(range(len(row["relations"]))):
        edge = row["relations"][index]
        predecessor = splices.project(values[-1], edge, reverse=True)
        require(splices.project(predecessor, edge, reverse=False) == values[-1],
                "complete intermediate workflow forward replay differs")
        _checked_version(predecessor, row["versions"][index])
        values.append(predecessor)
    values.reverse()
    # Preserve the original service fixture and its full inverse/forward checks.
    old = previous.workflow_predecessor(name, values[0])
    require(pin(old) == previous.IDENTITIES[name][0],
            "unchanged service reader recovered another predecessor")
    by_pin = {(len(value), sha256(value).hexdigest()): value for value in values}
    for fixture in RETAINED_RELATIONS:
        retained = json.loads(read(fixture))["workflow"]
        if retained["path"] != name:
            continue
        before = by_pin.get((retained["before"]["bytes"], retained["before"]["sha256"]))
        after = by_pin.get((retained["after"]["bytes"], retained["after"]["sha256"]))
        require(before is not None and after is not None,
                "retained current/generation endpoint missing from complete history")
        require(splices.project(before, retained, reverse=False) == after
                and splices.project(after, retained, reverse=True) == before,
                "unchanged current/generation workflow relation differs")
    return tuple((dict(identity), value) for identity, value in zip(row["versions"], values, strict=True))


def service_workflow(name, raw=None, *, read=None):
    """Supply the old service reader's exact endpoint as historical data only."""
    return workflow_versions(name, raw, read=read)[0][1]


def workflow_predecessor(name, raw=None, *, read=None):
    """Compose with, rather than modify, the complete original service reader."""
    return previous.workflow_predecessor(name, service_workflow(name, raw, read=read))


def observation(read=None):
    read = _read if read is None else read
    result = {}
    for name in CURRENT:
        versions = workflow_versions(name, read=read)
        result[name] = {
            "physical": mapping_pin(versions[-1][1]),
            "service_endpoint": mapping_pin(versions[0][1]),
            "pre_service_endpoint": mapping_pin(previous.workflow_predecessor(name, versions[0][1])),
            "public_versions": [identity for identity, _ in versions],
            "complete_inverse_and_forward_replay_verified": True,
        }
    return {"schema": SCHEMA, "source_head": SOURCE_HEAD,
            "files": result, **{name: False for name in FALSE_FIELDS}}

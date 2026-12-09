"""F7-only package source lineage, closed only by actual native contract output.

The December 9 v1 package helper and profile are immutable predecessors. Their
old manifest and native contract are named data views; physical caller captures
are never replaced. A pending profile admits source-history inspection only.
"""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path

from tools import hia_audit_package_successor as audit

SELF = "tools/hia_f7_package_successor.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
PROFILE = "tests/fixtures/hia_f7_package_source_successor_v1.json"
PROFILE_PIN = {'bytes': 16874, 'sha256': 'e11483357fb5f2ba27105dfd969a3e0ddbe2a2e4103e69e0d8ee4d6e8e5b3d76'}
EVIDENCE = "tests/fixtures/hia_f7_native_contract_production_v1.json"
BASE_COMMIT = "9380a296548a6f85f16686d3ad4d984e116dbeae"
INTEGRATION_PARENT = "183e4a014b453c92f6f9769527005381dd1b327b"
MANIFEST, CONTRACT = audit.MANIFEST, audit.CONTRACT
GRAPH = "examples/hia_bootstrap/release_stage_background_core.hiastd"
AUTHORITY = "docs/HIA_NATIVE_SOURCE_AUTHORITY.json"
PREVIOUS_SOURCES = {
    "MANIFEST.in": {
        "bytes": 211001,
        "sha256": "342a43dfb723af78a0d923c98a87c45be8fbbc99e381544324d27c74464ec47c"
    },
    "examples/hia_bootstrap/release_stage_background_core.hiastd": {
        "bytes": 176889,
        "sha256": "6d57143d20f7a48c174baf614d7e87467f93f0853fdc3131d339099f217a02aa"
    },
    "tests/hia_current_caller_input_profile.py": {
        "bytes": 18497,
        "sha256": "b7679e6a09fb933303d4e2403e0baec118254dcf30182471a723e13af3df37c2"
    },
    "tests/test_hia_audit_package_successor.py": {
        "bytes": 14627,
        "sha256": "01903f8a09bbf22b25af53b295c120b5505f93dca14c034048be5474c7eb0ecf"
    },
    "tests/test_hia_borrowed_u64_bindings.py": {
        "bytes": 5950,
        "sha256": "8edaac8af01ecf2d6a8056e64d77cd888b263f32884f52a232f87a5042db42da"
    },
    "tests/test_hia_borrowed_u64_ndu.py": {
        "bytes": 13902,
        "sha256": "e982321e5f4b9ba78f5f48c12ec31eeaf4fa9908ffd634b15e24f704f74612f8"
    },
    "tools/hia_borrowed_u64_ndu.py": {
        "bytes": 17463,
        "sha256": "61628a55a4eb90dea1f1b88a2c9d701d91c1558c13ecfc357e252c9756ca5bb5"
    },
    "tools/hia_borrowed_u64_preparation_receipt.py": {
        "bytes": 4952,
        "sha256": "c6beea092d8968f9f29440de964c2890a93427c742b4e4f9da407d9caf1eaf3a"
    },
    "tools/hia_borrowed_u64_prepare.py": {
        "bytes": 6581,
        "sha256": "a1efeb429a4ba0f027620deb6a00a1c2f05fc0c83205d99d200a8b05c14ca538"
    },
    "tools/hia_selfhost_contract.py": {
        "bytes": 374896,
        "sha256": "ddaf20e3886d88d23c6d5728693dd68fe03310ec83a0ee49f1d5c30dc62621d3"
    }
}
IMMUTABLE_V1 = {
    "tests/fixtures/hia_audit_package_successor_v1.json": {
        "bytes": 7080,
        "sha256": "6d99aced67b3ba5c33801aed66aebdebe512f6e1766cc077aa6cf751548d9098"
    },
    "tools/hia_audit_package_successor.py": {
        "bytes": 5844,
        "sha256": "cd19dc5736b603b41093559480c995b0a362b1ead1f5882f37b9e431572cec10"
    }
}
PREVIOUS_CONTRACT = {"bytes": 374467, "sha256": "06971b62d1be4f945e083b51a6de720b38fab7e7fb1e3cbd2cfc26eacc26e442"}
AUTHORITY_PIN = {"bytes": 115145, "sha256": "1f30383fb4fe89048a101bad22135d5bee8a5aeec080f05ec9911e6c3a837c48"}
CURRENT_GRAPH = {"bytes": 177769, "sha256": "5089b857e6c834df418bf0ab36849075724c46829e9d7ee377fb8692c975419f"}
ADDITIONAL_SUPPORT = tuple(sorted((
    "docs/HIA_NATIVE_BACKGROUND_ERROR_STATUS.md",
    "docs/HIA_NATIVE_BACKGROUND_ERROR_STATUS_V1.json",
    "docs/HIA_F7_PACKAGE_SOURCE_SUCCESSOR.md",
    "tests/test_hia_background_error_status.py",
    "tests/test_hia_native_default_process_group.py",
    "tests/test_hia_native_cold_construct_process.py",
    "tests/test_hia_f7_package_successor.py",
    SELF, PROFILE, EVIDENCE,
    "tools/hia_background_error_status.py",
    "tools/generate_hia_f7_package_successor.py",
)))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pin(raw):
    require(type(raw) is bytes, "F7 lineage requires immutable complete bytes")
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def canonical(value):
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()


def roundtrip(raw, relation):
    previous = audit.project(raw, relation, reverse=True)
    require(audit.project(previous, relation, reverse=False) == raw,
            "F7 source forward replay differs")
    return previous


def validate_contract_successor(previous, current):
    """Only the completed background graph may alter the native declaration."""
    require(pin(previous) == PREVIOUS_CONTRACT, "complete pre-F7 native contract differs")
    before, after = json.loads(previous), json.loads(current)
    old, new = before["source_identity"]["files"], after["source_identity"]["files"]
    require(len(old) == len(new) == 1910 and set(old) == set(new)
            and {name for name in old if old[name] != new[name]} == {GRAPH}
            and old[GRAPH] == PREVIOUS_SOURCES[GRAPH]["sha256"]
            and new[GRAPH] == CURRENT_GRAPH["sha256"],
            "F7 native contract changed another source or the original domain")
    restored = deepcopy(after)
    restored["source_identity"]["files"] = old
    require(restored == before, "F7 native contract changed a nonidentity declaration")


def validate_production(evidence, current):
    """Read bounded actual-producer records; this is not release qualification."""
    require(type(evidence) is dict
            and evidence.get("schema") == "hepta.hia.f7-native-contract-production.v1"
            and evidence.get("status") == "native_produced"
            and evidence.get("whole_native_delivery_qualified") is False,
            "F7 native contract production is pending or has an invalid scope")
    report, preseed = evidence["preparation"], evidence["preseed"]
    require(report["schema"] == "hepta.hia.current-native-source-preparation.v1"
            and report["passed"] is True and preseed["passed"] is True
            and report["target_or_successor_compiler_used"] is False
            and preseed["target_or_successor_compiler_used"] is False
            and report["whole_cold_qualified"] is False
            and report["whole_native_delivery_qualified"] is False
            and report["source_count"] == 1911 and report["phase_count"] == 60
            and report["plan_regeneration_twice_exact"] is True
            and report["source_authority"] == AUTHORITY_PIN
            and report["native_contract"] == pin(current),
            "complete native preparation record differs")
    product = report["native_producer"]
    require(product == preseed["products"]["hia-source-contract"],
            "native producer differs from the original preseed product")
    rows = [row for row in report["calls"] if row["label"] == "native-contract-producer"]
    require(len(rows) == 1, "one actual native contract invocation is required")
    row = rows[0]
    ownership = row["process_ownership"]
    require(row["argv"] == [product["path"]] and row["returncode"] == 0
            and row["stdout"] == pin(current)
            and row["input"] == evidence["producer_input"]
            and ownership["status"] == "OWNED_PROCESS_COMPLETED"
            and ownership["preparation_completed"] is True
            and ownership["cleanup"]["complete"] is True
            and ownership["cleanup"]["observed_echild"] is True
            and ownership["work_deadline_ns"] - ownership["work_started_ns"] == 30_000_000_000,
            "actual native producer output, ownership, or original deadline differs")
    owner_raw = bytes.fromhex(evidence["producer_owner_hex"])
    request_raw = bytes.fromhex(evidence["producer_request_hex"])
    owner, request = json.loads(owner_raw), json.loads(request_raw)
    require(pin(owner_raw)["sha256"] == ownership["receipt_sha256"]
            and pin(request_raw)["sha256"] == owner["request_sha256"]
            and owner["status"] == ownership["status"]
            and owner["returncode"] == 0
            and owner["cleanup"] == ownership["cleanup"]
            and request["qualification_seconds"] == 30
            and request["cleanup_seconds"] == 3,
            "complete native producer owner/request records differ")


def source_profile(read):
    """Verify the complete source relation without treating a draft as a seal."""
    require(read(SELF) == EXECUTED_SOURCE, "F7 source reader differs from executed bytes")
    raw = read(PROFILE)
    require(PROFILE_PIN is not None and pin(raw) == PROFILE_PIN,
            "complete F7 source profile differs")
    value = json.loads(raw)
    require(canonical(value) == raw
            and value["schema"] == "hepta.hia.f7-package-source-successor.v1"
            and value["base_commit"] == BASE_COMMIT
            and value["integration_parent"] == INTEGRATION_PARENT
            and value["status"] in ("pending_native_contract", "native_contract_bound")
            and value["native_execution_claimed"] is False
            and value["whole_native_delivery_qualified"] is False
            and value["additional_sdist_support"] == list(ADDITIONAL_SUPPORT),
            "F7 package source domain or claim differs")
    for name, expected in IMMUTABLE_V1.items():
        require(pin(read(name)) == expected, "original v1 package input changed: " + name)
    require(pin(read(AUTHORITY)) == AUTHORITY_PIN, "native source authority changed")
    relations = value["source_relations"]
    require(set(relations) == set(PREVIOUS_SOURCES), "complete F7 source predecessor domain differs")
    for name, expected in PREVIOUS_SOURCES.items():
        row = relations[name]
        require(row["path"] == name and row["before"] == expected,
                "complete original source endpoint differs: " + name)
        roundtrip(read(name), row)
    require(pin(read(GRAPH)) == CURRENT_GRAPH, "completed F7 graph changed")
    added = value["added_source_pins"]
    require(set(added) == set(ADDITIONAL_SUPPORT) - {SELF, PROFILE, EVIDENCE},
            "F7 added source custody domain differs")
    for name, expected in added.items():
        require(pin(read(name)) == expected, "added package source changed: " + name)
    current_manifest = read(MANIFEST)
    prior_manifest = roundtrip(current_manifest, relations[MANIFEST])
    require(current_manifest == prior_manifest + b"".join(
        ("include " + name + "\n").encode() for name in ADDITIONAL_SUPPORT),
        "F7 manifest is not its complete exact append-only successor")
    evidence_raw = read(EVIDENCE)
    require(pin(evidence_raw) == value["native_production_record"],
            "complete F7 native production record differs")
    evidence = json.loads(evidence_raw)
    if value["status"] == "pending_native_contract":
        require(value["contract_relation"] is None
                and evidence == {"schema": "hepta.hia.f7-native-contract-production.v1",
                                 "status": "pending_native_contract",
                                 "whole_native_delivery_qualified": False},
                "pending F7 profile fabricated a contract relation")
    else:
        row = value["contract_relation"]
        require(row["path"] == CONTRACT and row["before"] == PREVIOUS_CONTRACT,
                "F7 contract relation original endpoint differs")
        current = read(CONTRACT)
        previous = roundtrip(current, row)
        validate_contract_successor(previous, current)
        validate_production(evidence, current)
    return value


def profile(read):
    value = source_profile(read)
    require(value["status"] == "native_contract_bound",
            "F7 package remains pending actual native-produced contract and receipt")
    return value


def retained_v1_reader(read, *, selected=None):
    """Explicit historical data view; never alter a physical Capture.rows map."""
    selected = source_profile(read) if selected is None else selected
    names = (MANIFEST, "tests/test_hia_borrowed_u64_ndu.py",
             "tests/test_hia_audit_package_successor.py")
    previous = {name: roundtrip(read(name), selected["source_relations"][name]) for name in names}
    current_contract = read(CONTRACT)
    if selected["status"] == "native_contract_bound":
        previous[CONTRACT] = roundtrip(current_contract, selected["contract_relation"])
    else:
        require(pin(current_contract) == PREVIOUS_CONTRACT,
                "unsealed changed native contract cannot enter the original v1 reader")
        previous[CONTRACT] = current_contract

    def retained_read(name):
        return previous[name] if name in previous else read(name)

    return retained_read


def manifest_predecessor(raw, read):
    selected = profile(read)
    require(raw == read(MANIFEST), "F7 manifest is not the physical captured input")
    retained_read = retained_v1_reader(read, selected=selected)
    return audit.manifest_predecessor(retained_read(MANIFEST), retained_read)


def extend_caller_profile(previous, read, extend_previous):
    selected = profile(read)
    retained_read = retained_v1_reader(read, selected=selected)
    result = audit.extend_caller_profile(previous, retained_read, extend_previous)
    prior = retained_read(MANIFEST)
    require(result["current_manifest"] == pin(prior), "original v1 manifest selection differs")
    added = list(ADDITIONAL_SUPPORT)
    existing = set(result["original_sdist_support"]) | set(result["additional_sdist_support"])
    require(not existing.intersection(added), "F7 support addition overlaps the original domain")
    result["additional_sdist_support"] += added
    result["current_manifest"] = pin(read(MANIFEST))
    result["f7_package_input_successor"] = {
        "profile": {"path": PROFILE, **PROFILE_PIN},
        "physical_manifest": pin(read(MANIFEST)), "retained_manifest": pin(prior),
        "physical_contract": pin(read(CONTRACT)), "retained_contract": PREVIOUS_CONTRACT,
        "complete_inverse_and_forward_replay_verified": True,
        "physical_capture_rewritten": False, "native_execution_claimed": False,
        "whole_native_delivery_qualified": False,
    }
    return result

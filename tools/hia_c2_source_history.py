"""Exact data-only history for the current C2 preparation and phase metadata.

Only the reviewed complete physical successors are admitted. Every byte splice
has a complete predecessor digest and a complete forward replay. The returned
historical bytes are comparison inputs; preparation callers compile the actual
current AST, including source-phase generation and owned process supervision.
This relation grants no cold qualification or current execution receipt.
"""
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = "tests/fixtures/hia_c2_source_history/successor_v1.json"
FIXTURE_PIN = (13096, '93acd3d85bc3d8ea8c94ba89b10c1875a3062743a9b6a8aa43086ab52095fd75')
SCHEMA = "hepta.hia.c2-source-history.v1"
HISTORICAL_COMMIT = "150231d03a58f2ecbc39ead56319219a6652c3df"
PHYSICAL_BASE_COMMIT = "a0e58aa512801865def53aed8f5110d616342e1d"
REVISION = "source-phase-framing-owned-preparation-and-failure-products-v2"
PREPARATION = "tools/hia_native_cold_prepare.py"
METADATA = "docs/HIA_NATIVE_SELFHOST_METADATA.json"
FRONTEND_PROFILE = "tools/hia_front_inline_c2_profile.py"
COMBINED_TESTS = "tests/test_hia_front_word_c2_profile.py"
RETAINED_TEST_FIXTURE = "tests/fixtures/hia_c2_source_history/combined_profile_150231d.py.txt"
NORMAL_WORKFLOW = ".github/workflows/hia-native-source-derivation.yml"
COLD_WORKFLOW = ".github/workflows/hia-front-word-c2-cold-profile.yml"
WORKFLOW_TESTS = "tests/test_hia_front_word_c2_workflow.py"
RETAINED_WORKFLOW_TEST_FIXTURE = "tests/fixtures/hia_c2_source_history/combined_workflow_150231d.py.txt"
PRIOR_PREPARE = (12785, "586768b073e5338fa00ab4230e57e7d369c4524b42fc1477ee2cb2beb417b2cf")
CURRENT_PREPARE = (13516, '51de10c4b71bbab74172d114a74126d1cb3e1c7404c3f75a88395d31d962a531')
PRIOR_PHASE_CATALOG = (10674, "016f1642c7b46d513c125c688d0d1972c36a035e3e945d9672188c9e6f271963")
CURRENT_PHASE_CATALOG = (10674, "06371382e3450724ec04843a3903c8befb05665c3e029394194fe9632fe795ef")
CURRENT_QUALIFICATION_NODES = 479890
IDENTITIES = {'tools/hia_native_cold_prepare.py': ((12785,
                                       '586768b073e5338fa00ab4230e57e7d369c4524b42fc1477ee2cb2beb417b2cf'),
                                      (13516,
                                       '51de10c4b71bbab74172d114a74126d1cb3e1c7404c3f75a88395d31d962a531')),
 'docs/HIA_NATIVE_SELFHOST_METADATA.json': ((139986,
                                             '6b83f6206d4a6acb1fcf59b028ec6f702487fdf3dcdc171cf9a17ac2010adc8d'),
                                            (139986,
                                             '330ac87af04ae385254f440207729c718816a20472a27ad89105beb5ed567b4d')),
 'tools/hia_front_inline_c2_profile.py': ((10908,
                                           'ed3bf939885294d98c5eba655f7f0236f5ade55c7ed114346feb2231a829c61e'),
                                          (10952,
                                           '6ce3aa85312f08af468401207a16f30807cc5588bfbb070dd5c10f2982254a52')),
 'tests/test_hia_front_word_c2_profile.py': ((9022,
                                              'e311848c7c740bf64524aa22ced4d914b77930841d8ef73b314e4f176cd4e1bb'),
                                             (9169,
                                              '5ab5317b68b9bbebaa4bfe0e116c2e118b5b074c1327bb933738cd7dca61c71f')),
 '.github/workflows/hia-native-source-derivation.yml': ((28717,
                                                         '237790b0f9b1bbac85f030312e86421532e87a2d168ecf036b204883ea00fd93'),
                                                        (30202,
                                                         '8a68436c93568690577d44e597eeb267d052521ba509d5ceacc2774b3563fe6c')),
 '.github/workflows/hia-front-word-c2-cold-profile.yml': ((20097,
                                                           '1f3762c2a27eccbeaab2e3399fb78fbefdaae8e0936bbe0ae32f5fe80a64481c'),
                                                          (20913,
                                                           'c285dddf92d8db085f4bca5018c407b6a8ee98ea4a9ba3bc07827c8d5ebe2845')),
 'tests/test_hia_front_word_c2_workflow.py': ((18911,
                                               '24196bcca29ae7dbec8ec0898f7c189e7f1fd9157f7648a9216a1509d8de1cc0'),
                                              (19115,
                                               'e20992edebc998d5cf671551dc8b90ef6ccbfdef633d988959073edc14cd3f76'))}


def pin(raw):
    if type(raw) is not bytes:
        raise ValueError("C2 source history requires complete immutable bytes")
    return len(raw), sha256(raw).hexdigest()


def _require(ok, why):
    if not ok:
        raise ValueError(why)


def _relation():
    raw = (ROOT / FIXTURE).read_bytes()
    _require(pin(raw) == FIXTURE_PIN, "complete C2 source history fixture changed")
    value = json.loads(raw)
    _require(type(value) is dict and set(value) == {
        "schema", "historical_commit", "physical_base_commit", "revision",
        "qualification_granted", "records"}
        and value["schema"] == SCHEMA
        and value["historical_commit"] == HISTORICAL_COMMIT
        and value["physical_base_commit"] == PHYSICAL_BASE_COMMIT
        and value["revision"] == REVISION
        and value["qualification_granted"] is False
        and type(value["records"]) is dict
        and set(value["records"]) == set(IDENTITIES),
        "C2 source history relation scope differs")
    return value["records"]


def _restore(name, physical):
    _require(name in IDENTITIES, "unregistered C2 source history input")
    old_pin, current_pin = IDENTITIES[name]
    _require(pin(physical) == current_pin,
             "unreviewed physical C2 source: " + name)
    record = _relation()[name]
    _require(type(record) is dict and set(record) == {"historical", "physical", "hunks"}
             and record["historical"] == list(old_pin)
             and record["physical"] == list(current_pin)
             and type(record["hunks"]) is list and record["hunks"],
             "C2 complete source record differs: " + name)
    parts, decoded = [], []
    old_at = new_at = 0
    for hunk in record["hunks"]:
        _require(type(hunk) is dict and set(hunk) == {
            "old_offset", "new_offset", "old_text", "new_text"}
            and type(hunk["old_offset"]) is int
            and type(hunk["new_offset"]) is int
            and hunk["old_offset"] >= old_at and hunk["new_offset"] >= new_at
            and type(hunk["old_text"]) is str and type(hunk["new_text"]) is str,
            "C2 source splice coordinates differ: " + name)
        old = hunk["old_text"].encode("utf-8")
        new = hunk["new_text"].encode("utf-8")
        offset = hunk["new_offset"]
        gap = offset - new_at
        _require(old != new and hunk["old_offset"] == old_at + gap
                 and offset + len(new) <= len(physical)
                 and physical[offset:offset + len(new)] == new,
                 "C2 source splice does not match physical bytes: " + name)
        parts.extend((physical[new_at:offset], old))
        decoded.append((hunk["old_offset"], old, new))
        old_at, new_at = hunk["old_offset"] + len(old), offset + len(new)
    parts.append(physical[new_at:])
    historical = b"".join(parts)
    _require(pin(historical) == old_pin,
             "complete historical C2 source differs: " + name)
    parts, at = [], 0
    for offset, old, new in decoded:
        _require(historical[offset:offset + len(old)] == old,
                 "C2 forward replay predecessor differs: " + name)
        parts.extend((historical[at:offset], new))
        at = offset + len(old)
    _require(b"".join((*parts, historical[at:])) == physical,
             "complete physical C2 source replay differs: " + name)
    return historical


def preparation_predecessor(physical):
    """Authenticate current preparation and return its non-executable old view."""
    return _restore(PREPARATION, physical)


def metadata_predecessor(physical):
    """Return the exact old metadata solely for retained historical assertions."""
    return _restore(METADATA, physical)


def _catalog_bytes(entries):
    _require(type(entries) is list, "complete ordered C2 phase catalog required")
    return json.dumps(entries, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("utf-8")


def reviewed_phase_catalog(entries, *, metadata=None):
    """Require the exact physical catalog and return its fixed current node count.

    Canonical JSON binds all sixty ordered records, every field and its type.
    The same records must belong to the exact current metadata whose complete
    source relation restores the old catalog. No execution receipt is created.
    Independent standard-library readers can use CURRENT_PHASE_CATALOG with the
    explicit encoding above without importing this development history reader.
    """
    raw = _catalog_bytes(entries)
    _require(pin(raw) == CURRENT_PHASE_CATALOG,
             "unreviewed complete current C2 phase catalog")
    physical = (ROOT / METADATA).read_bytes() if metadata is None else metadata
    historical = metadata_predecessor(physical)
    current = json.loads(physical)["native_cold_qualification"]["phase_plan_catalog"]
    prior = json.loads(historical)["native_cold_qualification"]["phase_plan_catalog"]
    _require(_catalog_bytes(current) == raw
             and pin(_catalog_bytes(prior)) == PRIOR_PHASE_CATALOG,
             "C2 catalog does not match its complete metadata source relation")
    return CURRENT_QUALIFICATION_NODES


def frontend_profile_predecessor(physical):
    """Keep the original whole-author pin after reviewing the current successor."""
    return _restore(FRONTEND_PROFILE, physical)


def combined_test_predecessor(physical):
    """Recover every original test statement and compare its frozen Git bytes."""
    historical = _restore(COMBINED_TESTS, physical)
    fixture = (ROOT / RETAINED_TEST_FIXTURE).read_bytes()
    _require(pin(fixture) == IDENTITIES[COMBINED_TESTS][0] and fixture == historical,
             "complete original C2 test fixture changed")
    return historical


def workflow_predecessor(name, physical):
    """Check the current delivery gate before its older complete workflow inverses."""
    _require(name in (NORMAL_WORKFLOW, COLD_WORKFLOW), "registered current C2 workflow required")
    return _restore(name, physical)


def workflow_test_predecessor(physical):
    """Recover the entire prior workflow test, including its old numeric control."""
    historical = _restore(WORKFLOW_TESTS, physical)
    fixture = (ROOT / RETAINED_WORKFLOW_TEST_FIXTURE).read_bytes()
    _require(pin(fixture) == IDENTITIES[WORKFLOW_TESTS][0] and fixture == historical,
             "complete original C2 workflow test fixture changed")
    return historical

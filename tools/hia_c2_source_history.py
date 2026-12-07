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
import struct

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = "tests/fixtures/hia_c2_source_history/successor_v1.json"
FIXTURE_PIN = (16247, '84a890f01042b2aba27ed918f06d50e8a16358181beb87f764db9f677a32c03e')
SCHEMA = "hepta.hia.c2-source-history.v1"
HISTORICAL_COMMIT = "150231d03a58f2ecbc39ead56319219a6652c3df"
PHYSICAL_BASE_COMMIT = "f1254cf7c6787ea2a44721d715a8349064ae7c5c"
REVISION = "source-phase-framing-owned-preparation-products-recipes-and-core-v4"
PREPARATION = "tools/hia_native_cold_prepare.py"
METADATA = "docs/HIA_NATIVE_SELFHOST_METADATA.json"
FRONTEND_PROFILE = "tools/hia_front_inline_c2_profile.py"
FRONTEND_AUTHOR = "tools/generate_hia_front_inline_c2_profile.py"
COMBINED_TESTS = "tests/test_hia_front_word_c2_profile.py"
RETAINED_TEST_FIXTURE = "tests/fixtures/hia_c2_source_history/combined_profile_150231d.py.txt"
NORMAL_WORKFLOW = ".github/workflows/hia-native-source-derivation.yml"
COLD_WORKFLOW = ".github/workflows/hia-front-word-c2-cold-profile.yml"
WORKFLOW_TESTS = "tests/test_hia_front_word_c2_workflow.py"
RETAINED_WORKFLOW_TEST_FIXTURE = "tests/fixtures/hia_c2_source_history/combined_workflow_150231d.py.txt"
PRIOR_PREPARE = (12785, "586768b073e5338fa00ab4230e57e7d369c4524b42fc1477ee2cb2beb417b2cf")
CURRENT_PREPARE = (13516, '51de10c4b71bbab74172d114a74126d1cb3e1c7404c3f75a88395d31d962a531')
PRIOR_PHASE_CATALOG = (10674, "016f1642c7b46d513c125c688d0d1972c36a035e3e945d9672188c9e6f271963")
CURRENT_PHASE_CATALOG = (10674, "87686e9a518a7eec49575526e030ba8065910a50f183cb28154b55b5a429a36b")
CURRENT_QUALIFICATION_NODES = 479890
# The complete current recipes preserve their original topology. Only the two
# source-authored framing counts change; the 55-root ancestor stays historical.
RECIPE_NODE_ROWS = ((4, "reference-names", 8220, 8224), (21, "base", 3394, 3398))
RECIPE_IDENTITIES = {
    "examples/hia_bootstrap/cold_front_inline_c2/cold_bundle_recipe.hiadat": (
        57,
        (306400, "2350bce6c65ee0c48e77ca6952f731e99d3247dffa55189d112cef67153814b9"),
        (306400, "5c420fee1e22cea8b009bd4688f9a1c21d86e80230e5f8ed2be81be90ecef9c6")),
    "examples/hia_bootstrap/cold_front_word_c2/cold_bundle_recipe.hiadat": (
        59,
        (307168, "b8df5dfd62bb9bf61deb7f3d5097f50762f72097704901ce67a0436e3d6e97ed"),
        (307168, "33ee198adf20b1fdab5d7b6f989c2d7d9f3a05aa8c92374b57aa26ecaf6b9122")),
}
IDENTITIES = {'tools/hia_native_cold_prepare.py': ((12785,
                                       '586768b073e5338fa00ab4230e57e7d369c4524b42fc1477ee2cb2beb417b2cf'),
                                      (13516,
                                       '51de10c4b71bbab74172d114a74126d1cb3e1c7404c3f75a88395d31d962a531')),
 'docs/HIA_NATIVE_SELFHOST_METADATA.json': ((139986,
                                             '6b83f6206d4a6acb1fcf59b028ec6f702487fdf3dcdc171cf9a17ac2010adc8d'),
                                            (139986,
                                             'e0f6769b8d3771dbaa1712e7d6b197b60edff74a95d1f4509d8725f672f4b2b9')),
 'tools/hia_front_inline_c2_profile.py': ((10908,
                                           'ed3bf939885294d98c5eba655f7f0236f5ade55c7ed114346feb2231a829c61e'),
                                          (11155, 'bbd4e7ce5eb594f9b48edb1f6a053451114b15543659cb6cf0f596723ecf6a59')),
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
                                               'e20992edebc998d5cf671551dc8b90ef6ccbfdef633d988959073edc14cd3f76')),
 'tools/generate_hia_front_inline_c2_profile.py': ((2188, 'a7595ee3b982cba975287431e898393a32516c8684af0fab510eb8463b2fdbf3'), (3474, '38fee37fe7a34a66b2fe364ddf925e6b9c7cafccf92c4997bc7a035e38ecffaa'))}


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


def cold_readback_predecessor(physical):
    """Retain the old complete gate after binding the current compiler source.

    This exact relation changes only the stale final compiler identity. The
    original compiler pin, phase checks, time budgets and delivery scope remain
    independently recoverable through the immutable v1 relation below.
    """
    _require(pin(physical) == (
        21395, "2cedbec97a9084ce58f6aa1725092acc0aeb2d0c9acd56558dd846dd7b24db6f"),
        "unreviewed physical C2 compiler readback")
    before = (
        "          expected = {'bytes': 641344, 'sha256': 'acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9'}\n"
    ).encode()
    after = (
        "          # The current source-owned compiler is independently pinned by the\n"
        "          # NDU construction and installed-resource successor contracts.\n"
        "          compiler_source = (Path(os.environ['GITHUB_WORKSPACE']) / 'examples/hia_bootstrap/selfhost.hepta').read_bytes()\n"
        "          assert {'bytes': len(compiler_source), 'sha256': sha256(compiler_source).hexdigest()} == {\n"
        "              'bytes': 474309, 'sha256': '658c26bc76979999701c7f94d52bf65bf27d94bbb50c70c3a915c69b32b0d48e'}\n"
        "          expected = {'bytes': 645560, 'sha256': '0cd520f5960a879313d4f93c760b00db5ca73988d41b30b1cc4ee8c66014dad2'}\n"
    ).encode()
    _require(physical.count(after) == 1, "complete C2 compiler readback relation differs")
    predecessor = physical.replace(after, before)
    _require(pin(predecessor) == IDENTITIES[COLD_WORKFLOW][1]
             and predecessor.count(before) == 1
             and predecessor.replace(before, after) == physical,
             "complete C2 compiler readback inverse/forward differs")
    return predecessor


NORMAL_DEPENDENCY_STEP = (
    "      - name: Install declared source gate dependency\n"
    "        id: source_gate_dependency\n"
    "        run: python -m pip install --disable-pip-version-check 'jsonschema==4.26.0'\n"
).encode()
NORMAL_DEPENDENCY_CURRENT = (30375,
    "87287cf0d1e3fa05c605b6f0c601276d15ab20a84bcc35afac24653f93f1324f")


def normal_dependencies_predecessor(physical):
    """Retain every original source gate while declaring its schema dependency."""
    _require(pin(physical) == NORMAL_DEPENDENCY_CURRENT,
             "unreviewed physical C2 source gate dependency workflow")
    _require(physical.count(NORMAL_DEPENDENCY_STEP) == 1,
             "complete C2 source gate dependency step differs")
    anchor = b"      - name: Bind the clean exact source and original construction roots\n"
    predecessor = physical.replace(NORMAL_DEPENDENCY_STEP, b"", 1)
    _require(pin(predecessor) == IDENTITIES[NORMAL_WORKFLOW][1]
             and predecessor.count(anchor) == 1
             and predecessor.replace(anchor, NORMAL_DEPENDENCY_STEP + anchor, 1) == physical,
             "complete C2 source gate dependency inverse/forward differs")
    return predecessor


def _restore(name, physical):
    _require(name in IDENTITIES, "unregistered C2 source history input")
    if name == COLD_WORKFLOW:
        physical = cold_readback_predecessor(physical)
    elif name == NORMAL_WORKFLOW:
        physical = normal_dependencies_predecessor(physical)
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


def _recipe_nodes(name, raw, *, forward):
    _require(name in RECIPE_IDENTITIES, "registered current C2 recipe required")
    roots, historical, physical = RECIPE_IDENTITIES[name]
    expected, target = (historical, physical) if forward else (physical, historical)
    _require(pin(raw) == expected, "unreviewed complete C2 recipe: " + name)
    _require(raw[:8] == b"HIAQBT01"
             and struct.unpack_from("<3Q", raw, 16) == (roots, 60, 907),
             "current C2 recipe topology differs")
    result = bytearray(raw)
    for index, label, before, after in RECIPE_NODE_ROWS:
        at = 256 + (roots + index) * 384
        size = struct.unpack_from("<Q", raw, at + 168)[0]
        old, new = (before, after) if forward else (after, before)
        _require(raw[at:at + size] == label.encode("ascii")
                 and struct.unpack_from("<Q", raw, at + 104)[0] == old,
                 "reviewed C2 recipe source-framing field differs")
        struct.pack_into("<Q", result, at + 104, new)
    result = bytes(result)
    _require(pin(result) == target, "complete C2 recipe node relation differs")
    return result


def recipe_successor(name, historical):
    """Author the two reviewed phase counts after complete prior composition."""
    physical = _recipe_nodes(name, historical, forward=True)
    _require(_recipe_nodes(name, physical, forward=False) == historical,
             "complete C2 recipe inverse replay differs")
    return physical


def recipe_predecessor(name, physical):
    """Recover every old recipe byte solely for explicit historical checks."""
    historical = _recipe_nodes(name, physical, forward=False)
    _require(_recipe_nodes(name, historical, forward=True) == physical,
             "complete C2 recipe forward replay differs")
    return historical


def reviewed_recipe_nodes(name, physical, *, root=ROOT):
    """Bind all sixty current recipe counts to the actual captured source plans.

    This development preflight catches stale recipe records before native
    construction. The native descriptor still independently checks every actual
    inventory and source manifest; this check creates no execution receipt.
    """
    recipe_predecessor(name, physical)
    root = Path(root)
    metadata = (root / METADATA).read_bytes()
    catalog = json.loads((root / "docs/HIA_COLD_PLAN_CATALOG.json").read_bytes())
    reviewed_phase_catalog(catalog, metadata=metadata)
    roots = RECIPE_IDENTITIES[name][0]
    for index, row in enumerate(catalog):
        at = 256 + (roots + index) * 384
        name_size = struct.unpack_from("<Q", physical, at + 168)[0]
        path_size = struct.unpack_from("<Q", physical, at + 176)[0]
        path = "examples/hia_bootstrap/cold_plans/" + row["id"] + ".hiacases"
        _require(physical[at:at + name_size] == row["id"].encode("ascii")
                 and physical[at + 256:at + 256 + path_size] == path.encode("ascii")
                 and struct.unpack_from("<Q", physical, at + 104)[0] == row["node_count"],
                 "current C2 recipe phase differs from actual catalog: " + row["id"])
        plan = (root / path).read_bytes()
        _require(len(plan) >= 32 and plan[:8] == b"HIAQPL01"
                 and struct.unpack_from("<3Q", plan, 8) == (row["node_count"], 0, 0)
                 and sha256(plan).hexdigest() == row["plan_sha256"],
                 "current C2 recipe source plan differs: " + row["id"])
    return CURRENT_QUALIFICATION_NODES


def frontend_profile_predecessor(physical):
    """Keep the original whole-author pin after reviewing the current successor."""
    return _restore(FRONTEND_PROFILE, physical)


def frontend_author_predecessor(physical):
    """Keep the full prior authority author alongside the explicit recipe mode."""
    return _restore(FRONTEND_AUTHOR, physical)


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

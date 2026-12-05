"""Exact predecessor bytes for the host component-custody migration.

This data-only reader changes no original observation or native authority.
Existing historical readers still validate the complete predecessor against
their own fixed pins after these five reviewed builder edits are reversed.
"""
from hashlib import sha256
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FIXTURE = 'tests/fixtures/hia_component_authoring_successor_v1.json'
FIXTURE_SHA256 = '5aa32081d30e10ef29edec087c209031b21e617d9d00dcdb6338f404b01f2f5d'


# Newer inputs retain their separate whole-file fixtures. The existing 28-file
# authoring relation and every original expected predecessor remain unchanged.
CURRENT_INPUTS = {
    'tests/test_hia_agent_installed_resources.py': {
        "current": {
            "bytes": 104564,
            "sha256": "4e200feddf33e250d3d53d30e71a491c53ef081044f10905f85e375cfab622df"
        },
        "fixture": "tests/fixtures/hia_installed_resource_successors_v2.json",
        "fixture_pin": {
            "bytes": 255961,
            "sha256": "12f8de1c75026713cd2b4a2d46c972a5c3dee4fecb7192c220bf3506f505f2da"
        },
        "schema": "hepta.hia.installed-resource-successors.v2"
    },
    "tools/build_hia_service_bootstrap.py": {
        "current": {
            "bytes": 10309,
            "sha256": "0ac4ce2869a61fc7c4b9a86aa07bf92ea4b28cbc39651a0fa841adb1cf28469e"
        },
        "fixture": "tests/fixtures/hia_core_component_authoring_v1.json",
        "fixture_pin": {
            "bytes": 18735,
            "sha256": "9f8f0833b790d260fdfb7583758082b797009fd1f1a122854b3aa0a1fec1f39e"
        },
        "schema": "hepta.hia.core-component-authoring-history.v1"
    },
    "tools/build_hia_service_context.py": {
        "current": {
            "bytes": 5736,
            "sha256": "16f50573777652d5412fb4a381ae9a120f7e06d0e55b4ba354f1d3ad2f7245a0"
        },
        "fixture": "tests/fixtures/hia_core_component_authoring_v1.json",
        "fixture_pin": {
            "bytes": 18735,
            "sha256": "9f8f0833b790d260fdfb7583758082b797009fd1f1a122854b3aa0a1fec1f39e"
        },
        "schema": "hepta.hia.core-component-authoring-history.v1"
    },
    "tools/build_hia_store_artifact_profile.py": {
        "current": {
            "bytes": 7697,
            "sha256": "341b04b6464471367e51d2e1c201513d0ba6535f523275321b5850684c21e5f9"
        },
        "fixture": "tests/fixtures/hia_core_component_authoring_v1.json",
        "fixture_pin": {
            "bytes": 18735,
            "sha256": "9f8f0833b790d260fdfb7583758082b797009fd1f1a122854b3aa0a1fec1f39e"
        },
        "schema": "hepta.hia.core-component-authoring-history.v1"
    },
    "tools/build_hia_store_file_capture.py": {
        "current": {
            "bytes": 9143,
            "sha256": "f297be7d25d692944610306b37c4839feb9f0da64e8505071e56c80270a104b7"
        },
        "fixture": "tests/fixtures/hia_core_component_authoring_v1.json",
        "fixture_pin": {
            "bytes": 18735,
            "sha256": "9f8f0833b790d260fdfb7583758082b797009fd1f1a122854b3aa0a1fec1f39e"
        },
        "schema": "hepta.hia.core-component-authoring-history.v1"
    },
    "tools/build_hia_store_transaction.py": {
        "current": {
            "bytes": 7176,
            "sha256": "10fc790cee5445b533d869804ab21b036974164c3cc2006b15593092645beed5"
        },
        "fixture": "tests/fixtures/hia_core_component_authoring_v1.json",
        "fixture_pin": {
            "bytes": 18735,
            "sha256": "9f8f0833b790d260fdfb7583758082b797009fd1f1a122854b3aa0a1fec1f39e"
        },
        "schema": "hepta.hia.core-component-authoring-history.v1"
    },
    "tools/build_hia_evaluation.py": {
        "current": {
            "bytes": 5009,
            "sha256": "5416816ff26d34a6c1a3e9745560a7b4058a6a4f8b30b008dc40f40407d78e97"
        },
        "fixture": "tests/fixtures/hia_evaluation_component_install_inputs_v1.json",
        "fixture_pin": {
            "bytes": 1298,
            "sha256": "9576a1d5a6890e77a386223a1ceb99dcd2bcfb74facc65b69521b2346fe442c5"
        },
        "schema": "hepta.hia.evaluation-component-install-inputs-history.v1"
    }
}
ENGINE = 'tools/hia_frozen_component_sources.py'
ENGINE_PIN = {'bytes': 15561, 'sha256': '60a30ab07d6c58ef0523531636a3250cc9e75402bffe75a07115012efa5d0774'}

CALLER_VIEW = 'tools/hia_caller_view_source_history.py'
CALLER_VIEW_PIN = {'bytes': 12966, 'sha256': 'b3d3046167f13d7a5a61e07c64b7159f2c670beabf4ef5141e1997f087da59e5'}
NATIVE_COLD = 'tools/hia_native_cold_caller_history.py'
NATIVE_COLD_PIN = {'bytes': 44659, 'sha256': '0beac4d7b6f9ca0f87aa7b8f6b63cf2ec0a234228e7358d8ff0f33f8e78ee6e1'}
EXECUTION_BUDGET = 'tests/test_hia_execution_budget_native.py'
EXECUTION_BUDGET_CURRENT = {'bytes': 59209, 'sha256': '0643d25bd07bcf3a48b9b40e20c9c11f373e5e9c46f090eb812aa1fa80daff78'}


PROOF_SOURCE_READER_PIN = {'bytes': 4000, 'sha256': '96cbd4f82fd93212e7dd726aaecb575c0390b4223b2a86e8cefc9b6ede5f92b7'}
SUPPORT_SOURCE_READER_PIN = {'bytes': 4598, 'sha256': '6a7d5dab2faeba880fc4be117f16526007c36f44cbb832ac8c430eebfadd803f'}


def _pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def _current_predecessor(name, raw, *, root, take):
    # These additive current layers retain the complete older authorities.
    # The outer capture still holds physical bytes; only this named view is old.
    if name == 'tests/test_hia_agent_native_proof_contract.py':
        from tools import hia_agent_proof_source_history as proof
        if _pin(raw) == proof.CURRENT:
            helper = take(root / proof.SELF)
            if _pin(helper) != PROOF_SOURCE_READER_PIN:
                raise ValueError('proof caller source-history reader differs')
            proof.verify_executed_source(helper)
            if take(root / name) != raw:
                raise ValueError('proof caller argument differs from its captured source')
            raw, _ = proof.predecessor(raw)
    if name == 'tests/test_hia_agent_installed_resources.py':
        from tools import hia_source_support_history as support
        if _pin(raw) == support.RELATION['current']:
            helper = take(root / support.SELF)
            if _pin(helper) != SUPPORT_SOURCE_READER_PIN:
                raise ValueError('support registration source-history reader differs')
            support.verify_executed_source(helper)
            physical, prior = raw, support.predecessor(raw)
            outer_take = take
            def prior_take(path):
                observed = outer_take(path)
                if Path(path) == root / name:
                    if observed != physical:
                        raise ValueError('support registration physical source changed')
                    return prior
                return observed
            raw, take = prior, prior_take
    if name == EXECUTION_BUDGET and _pin(raw) == EXECUTION_BUDGET_CURRENT:
        helper = take(root / CALLER_VIEW)
        if _pin(helper) != CALLER_VIEW_PIN:
            raise ValueError('execution budget caller-view reader differs')
        from tools import hia_caller_view_source_history as caller_view
        if Path(caller_view.__file__).read_bytes() != helper:
            raise ValueError('execution budget imported another caller-view reader')
        projected, history = caller_view.prepare(root, {name: raw}, take=take)
        if history is None:
            raise ValueError('execution budget caller-view relation is absent')
        cold_history = None
        try:
            cold_bytes = take(root / NATIVE_COLD)
            if _pin(cold_bytes) != NATIVE_COLD_PIN:
                raise ValueError('execution budget native-cold reader differs')
            from tools import hia_native_cold_caller_history as native_cold
            if Path(native_cold.__file__).read_bytes() != cold_bytes:
                raise ValueError('execution budget imported another native-cold reader')
            if _pin(projected[name]) != native_cold.KNOWN_CURRENT.get(name):
                raise ValueError('execution budget native-cold predecessor differs')
            projected, cold_history = native_cold.prepare(
                root, projected, take=history['prior_take'])
            return projected[name]
        finally:
            if cold_history is not None:
                native_cold.verify_unchanged(cold_history)
            caller_view.verify_unchanged(history)
    spec = CURRENT_INPUTS.get(name)
    if spec is None or _pin(raw) != spec['current']:
        return raw
    if take(root / name) != raw:
        raise ValueError('current component authoring argument differs from its physical source')
    path = root / spec['fixture']
    frozen = take(path)
    if _pin(frozen) != spec['fixture_pin']:
        raise ValueError('fixed current component authoring fixture differs')
    value = json.loads(frozen)
    if (value.get('schema') != spec['schema']
            or value.get('original_fixed_fixtures_modified') is not False
            or value.get('historical_projection_is_physical_source') is not False):
        raise ValueError('current component authoring history scope differs')
    from tools import hia_frozen_component_sources as engine
    engine_raw = take(root / ENGINE)
    if _pin(engine_raw) != ENGINE_PIN or Path(engine.__file__).read_bytes() != engine_raw:
        raise ValueError('current component authoring inverse reader differs')
    row = value['files'][name]
    return engine.history_inverse(raw, row,
        {'bytes': row['old_bytes'], 'sha256': row['old_sha256']})


def _captured_records(*, root=None, take=Path.read_bytes):
    root = ROOT if root is None else Path(root)
    path = root / FIXTURE
    raw = take(path)
    if sha256(raw).hexdigest() != FIXTURE_SHA256:
        raise ValueError('fixed component authoring history differs')
    value = json.loads(raw)
    if (value['schema'] != 'hepta.hia.component-authoring-successor.v1'
            or value['predecessor_commit'] != '060ce11be28009e3769633bf43aeee16aa9a5414'
            or len(value['files']) != 28):
        raise ValueError('component authoring history scope differs')
    return value['files'], path, raw


def _records(*, root=None, take=Path.read_bytes):
    records, path, frozen = _captured_records(root=root, take=take)
    if take(path) != frozen:
        raise ValueError('component authoring fixture changed at terminal readback')
    return records


def predecessor(name, raw, *, root=None, take=Path.read_bytes):
    """Unwrap the exact new builder; leave every other input to its prior gate."""
    root = ROOT if root is None else Path(root)
    captured = {}

    def capture(path):
        data = take(path)
        if path in captured and captured[path] != data:
            raise ValueError('current component authoring input changed between captures')
        captured[path] = data
        return data

    raw = _current_predecessor(name, raw, root=root, take=capture)
    records, path, frozen = _captured_records(root=root, take=take)
    try:
        record = records.get(name)
        if record is None or sha256(raw).hexdigest() != record['new_sha256']:
            return raw
        if len(raw) != record['new_bytes']:
            raise ValueError('component authoring successor length differs')
        pieces, new_at, old_at = [], 0, 0
        for hunk in record['hunks']:
            before, after = bytes.fromhex(hunk['old_hex']), bytes.fromhex(hunk['new_hex'])
            offset = hunk['new_offset']
            gap = offset - new_at
            if (type(offset) is not int or type(hunk['old_offset']) is not int
                    or gap < 0 or hunk['old_offset'] != old_at + gap or before == after
                    or raw[offset:offset + len(after)] != after):
                raise ValueError('component authoring exact source splice differs')
            pieces.extend((raw[new_at:offset], before))
            new_at, old_at = offset + len(after), hunk['old_offset'] + len(before)
        original = b''.join((*pieces, raw[new_at:]))
        if (len(original) != record['old_bytes']
                or sha256(original).hexdigest() != record['old_sha256']):
            raise ValueError('complete component authoring predecessor differs')
        return original
    finally:
        if take(path) != frozen:
            raise ValueError('component authoring fixture changed at terminal readback')
        for current_path, current_raw in captured.items():
            if take(current_path) != current_raw:
                raise ValueError('current component authoring input changed at terminal readback')

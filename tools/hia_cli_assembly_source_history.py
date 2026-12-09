"""Complete CLI predecessors for the explicit assembly-input successor.

Actual production sources and the added native comparison test remain current.
Only retained source comparisons receive these exact predecessor bytes. Both
steps replay completely, and neither transfers product qualification.
"""
import base64
from hashlib import sha256
import json
from pathlib import Path
import zlib

SOURCE = 'tools/hia_cli_assembly_source_history.py'
EXECUTED_SOURCE = Path(__file__).read_bytes()
FIXTURE = 'tests/fixtures/hia_cli_assembly_source_successor.json'
FIXTURE_PIN = {'bytes': 67567, 'sha256': 'd8394cd248caeefa24bfdd4f137cbb5353163b73c61e3644c06cd61fcee98f83'}
DISCOVERY = 'tests/fixtures/hia_cli_discovery_aarch64_source_successor.json'
DISCOVERY_PIN = {'bytes': 266103, 'sha256': '1091627bb8296477e3eb47f5645eca69aac69f59c608cfa29d09865250c93c33'}
ENGINE = 'tools/hia_frozen_component_sources.py'
ENGINE_PIN = {'bytes': 15561, 'sha256': '60a30ab07d6c58ef0523531636a3250cc9e75402bffe75a07115012efa5d0774'}
PREDECESSORS = {
    'hepta/cli.py': {'bytes': 15440, 'sha256': '0c63e764809ccccd3fac90c61ce7e173d3c67a2606c7e8db803450e8fbbebbaa'},
    'tests/test_hia_cli_native.py': {'bytes': 57286, 'sha256': '9f1a5b0db2be30230c20a455e5a35d50169fee2a537f037333068c2ee4c3af91'},
}
PREDECESSOR_COMMITS = {
    'hepta/cli.py': 'ee88ad054991251a11a01c6161c88bc01714ec06',
    'tests/test_hia_cli_native.py': 'e108c77b530e675364b7f11319d86b83ade7bfec',
}
PATHS = tuple(PREDECESSORS)


def pin(raw):
    if type(raw) is not bytes:
        raise ValueError('CLI assembly history requires complete immutable bytes')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def project(root, name, data, *, take=Path.read_bytes):
    """Return the exact immediate predecessor and its composed discovery inverse."""
    from tools import hia_frozen_component_sources as engine

    pin(data)
    if name not in PATHS:
        raise ValueError('CLI assembly history path is outside its fixed scope')
    root, captured = Path(root), {}
    def capture(relative):
        raw = take(root / relative)
        pin(raw)
        if relative in captured and captured[relative] != raw:
            raise ValueError('CLI assembly history input changed between captures')
        captured[relative] = raw
        return raw
    try:
        if capture(name) != data:
            raise ValueError('CLI assembly history data differs from its physical capture')
        if capture(SOURCE) != EXECUTED_SOURCE:
            raise ValueError('CLI assembly history reader differs from executed bytes')
        helper, frozen_raw, raw = capture(ENGINE), capture(DISCOVERY), capture(FIXTURE)
        if (pin(helper) != ENGINE_PIN or Path(engine.__file__).read_bytes() != helper
                or pin(frozen_raw) != DISCOVERY_PIN or pin(raw) != FIXTURE_PIN):
            raise ValueError('CLI assembly history complete source authority changed')
        value, frozen = json.loads(raw), json.loads(frozen_raw)
        if (set(value) != {'schema', 'scope', 'current_source_commit',
                          'predecessor_source_commits', 'discovery_fixture',
                          'cold_qualification_transferred', 'whole_native_delivery_qualified', 'files'}
                or value['schema'] != 'hepta.hia.cli-assembly-source-successor.v1'
                or value['scope'] != 'EXPLICIT_ASSEMBLY_INPUT_WITH_COMPLETE_CLI_PREDECESSORS'
                or value['current_source_commit'] != '4e8ca1a0e692f8c799911519262c67f96d29707a'
                or value['predecessor_source_commits'] != PREDECESSOR_COMMITS
                or value['discovery_fixture'] != {'path': DISCOVERY, **DISCOVERY_PIN}
                or value['cold_qualification_transferred'] is not False
                or value['whole_native_delivery_qualified'] is not False
                or set(value['files']) != set(PATHS)
                or set(value['files'][name]) != {'to_predecessor', 'to_original'}):
            raise ValueError('CLI assembly history source relation scope differs')
        row = value['files'][name]
        prior = engine.history_inverse(data, row['to_predecessor'], PREDECESSORS[name])
        frozen_row = frozen['files'][name]
        relation_raw = zlib.decompress(base64.b64decode(frozen_row['relation_zlib_base64'], validate=True))
        if pin(relation_raw) != {'bytes': frozen_row['relation_bytes'], 'sha256': frozen_row['relation_sha256']}:
            raise ValueError('CLI assembly history discovery relation changed')
        relation = json.loads(relation_raw)
        original_pin = {'bytes': relation['old_bytes'], 'sha256': relation['old_sha256']}
        original = engine.history_inverse(prior, relation, original_pin)
        if engine.history_inverse(data, row['to_original'], original_pin) != original:
            raise ValueError('CLI assembly history composed inverse differs')
        return prior, row['to_original']
    finally:
        for relative, raw in tuple(captured.items()):
            if capture(relative) != raw:
                raise ValueError('CLI assembly history input changed at terminal readback')


def predecessor(root, name, data, *, take=Path.read_bytes):
    pin(data)
    if name not in PATHS:
        return data
    return project(root, name, data, take=take)[0]

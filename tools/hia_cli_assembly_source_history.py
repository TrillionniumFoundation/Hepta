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
NATIVE_SOURCE = 'hepta/hia_cli_native.py'
NATIVE_CURRENT = {'bytes': 29536, 'sha256': '7502e6c1891d5754c010d48f6f9b00c5131d3bc8439b5dd05cc176904c31203e'}
NATIVE_PREDECESSOR = {'bytes': 29441, 'sha256': '5343ade1cc156af32244b13e2170a47f08dd789791c75df65872b5b344d47563'}
NATIVE_SOURCE_COMMITS = {
    'current': 'c1cc9bb4e2d4a27932845d0785bfa2b2a394bf66',
    'previous': 'b8e40d98a4ac40d71456b58b33f6d861cc65c77c',
}
NATIVE_GIT_BLOBS = {
    'current': '5c6e593bb87b02c048f0c70ee4fab62d6cb8dbbf',
    'previous': '6f3b8d3712542c25af779a0104ee7fae139d48f9',
}
NATIVE_CAPTURE = 'tests/hia_current_caller_input_profile.py'
NATIVE_CAPTURE_PIN = {'bytes': 18508, 'sha256': 'f0e0acf4e363fda4413c01fd07d10ba2ba6aa98efa74334da1c9dceefe56aef1'}
NATIVE_OLD_EFFECT = b'            result = self.common["verify_program"](value(a))\n'
NATIVE_NEW_EFFECT = (
    b'            from .hia_program_tools import verify_program_input\n'
    b'            result = verify_program_input(value(a), verifier=self.common["verify_program"])\n'
)
NATIVE_RELATION = {
    'old_bytes': NATIVE_PREDECESSOR['bytes'], 'old_sha256': NATIVE_PREDECESSOR['sha256'],
    'new_bytes': NATIVE_CURRENT['bytes'], 'new_sha256': NATIVE_CURRENT['sha256'],
    'hunks': [{'old_offset': 17678, 'new_offset': 17678,
               'old_hex': NATIVE_OLD_EFFECT.hex(), 'new_hex': NATIVE_NEW_EFFECT.hex()}],
}


def pin(raw):
    if type(raw) is not bytes:
        raise ValueError('CLI assembly history requires complete immutable bytes')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def native_bridge_predecessor(root, data, *, take=Path.read_bytes):
    """Return the exact pre-assembly bridge and its live physical input guard.

    The caller must verify the guard again after consuming the old CLI profiles.
    The separately pinned two-source discovery fixture remains unchanged.
    """
    from hashlib import sha1
    from tests import hia_current_caller_input_profile as custody
    from tools import hia_frozen_component_sources as engine

    if pin(data) != NATIVE_CURRENT:
        raise ValueError('CLI native assembly complete current source differs')
    capture = custody.Capture(root, take=take)
    if (capture.read(NATIVE_SOURCE) != data
            or capture.read(SOURCE) != EXECUTED_SOURCE
            or Path(__file__).read_bytes() != EXECUTED_SOURCE):
        raise ValueError('CLI native assembly physical source or executing reader differs')
    capture_raw, engine_raw = capture.read(NATIVE_CAPTURE), capture.read(ENGINE)
    from tools.hia_native_final_component_package import original_public_caller_source
    historical_capture = original_public_caller_source(root, capture_raw, capture.read)
    if (pin(historical_capture) != NATIVE_CAPTURE_PIN
            or custody._EXECUTED_SOURCE != capture_raw
            or custody._EXECUTED_PATH.read_bytes() != capture_raw
            or pin(engine_raw) != ENGINE_PIN
            or Path(engine.__file__).read_bytes() != engine_raw):
        raise ValueError('CLI native assembly physical custody or inverse engine differs')
    prior = engine.history_inverse(data, NATIVE_RELATION, NATIVE_PREDECESSOR)
    blob = lambda raw: sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
    if {'current': blob(data), 'previous': blob(prior)} != NATIVE_GIT_BLOBS:
        raise ValueError('CLI native assembly complete Git source identities differ')
    capture.verify()
    return prior, capture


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

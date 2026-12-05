"""Explicit historical source views for unchanged scoped and Evaluation controls.

Current entry-point qualification is separate. This fixture keeps physical
captures, verifies complete source inverses, and writes only a fresh test-owned
view. Its consumers retain every original test method and budget.
"""
from contextlib import contextmanager, ExitStack
from hashlib import sha256
import ast
import json
import importlib
import importlib.util
import sys
from pathlib import Path, PurePosixPath
import tempfile

SELF = 'tests/hia_scoped_evaluation_cold_preparation.py'
FIXTURE = 'tests/fixtures/hia_scoped_evaluation_cold_preparation_v2.json'
FIXTURE_SHA256 = 'e6fecc1612e11889ee2750985d0e7fe1640cb083f45f157acc1f4230e8411e89'
PREVIOUS_FIXTURE = 'tests/fixtures/hia_scoped_evaluation_cold_preparation_v1.json'
PREVIOUS_FIXTURE_PIN = {'bytes': 40763, 'sha256': '3b16b8a76f356df199da6ec95bb57b688351fd3482e34ef9fda5c59cc1e9b100'}
UPDATED_QUALIFIERS = ('tools/qualify_hia_service_discovery_callers.py', 'tools/qualify_hia_service_verification_callers.py')
_EXECUTED_PATH = Path(__file__).resolve()
_EXECUTED_SOURCE = _EXECUTED_PATH.read_bytes()
COLD = 'tools/hia_native_cold_caller_history.py'
COLD_PIN = {'bytes': 44659, 'sha256': '0beac4d7b6f9ca0f87aa7b8f6b63cf2ec0a234228e7358d8ff0f33f8e78ee6e1'}
COMPOSITION = 'tools/hia_native_cold_composition_history.py'
COMPOSITION_PIN = {'bytes': 10987, 'sha256': 'c5a53a1adf23dfefb8f24f3a8cc82d7cf64324362746ac5d25be2f2a663d7b28'}
ENGINE = 'tools/hia_frozen_component_sources.py'
ENGINE_PIN = {'bytes': 15561, 'sha256': '60a30ab07d6c58ef0523531636a3250cc9e75402bffe75a07115012efa5d0774'}
COMPONENT_AUTHORING = 'tests/hia_component_authoring_history.py'
RESOURCE_HISTORY = 'tests/hia_installed_resource_history.py'
RESOURCE_HISTORY_PIN = {'bytes': 20746, 'sha256': '3b2b829b58f206a74ba1aa010c5349c3d7610a3d63a8b8473a277a91a652be3e'}
RESOURCE_HISTORY_SOURCE_SUCCESSOR = {'old_bytes': 20746, 'old_sha256': '3b2b829b58f206a74ba1aa010c5349c3d7610a3d63a8b8473a277a91a652be3e', 'new_bytes': 26140, 'new_sha256': 'd0f7c891c9b813a1cb741e3c0b826943ab1cd2d16ad2e129f2ecbb7b34a90686', 'hunks': [{'old_offset': 1057, 'new_offset': 1057, 'old_hex': '', 'new_hex': '0a2320412073657061726174652063757272656e7420736f75726365206c617965723b207468652076312f76322066697874757265732061626f7665207374617920696d6d757461626c652e0a535550504f52545f534f555243455f524541444552203d2027746f6f6c732f6869615f736f757263655f737570706f72745f686973746f72792e7079270a535550504f52545f534f555243455f5245414445525f50494e203d207b276279746573273a20343539382c2027736861323536273a202736613764356461623266616562613838306663346265313137663136353236303037633336663434636262383332616338633433306565626661646438303366277d0a434f4d504f4e454e545f534f555243455f535543434553534f52203d207b2763757272656e74273a207b276279746573273a2031323638322c0a2020202020202020202020202027736861323536273a202765303635316162666534326563623761636531323739653035666539653032343632646330613661653338633739326266643764353032386461313366663733277d2c0a20276f726967696e616c273a207b276279746573273a2031303833312c0a202020202020202020202020202027736861323536273a202765343730336232613937363033343231646662643166346534613763393566393265316236306433623436363564666361653738656464646230366234363062277d2c0a202773706c69636573273a205b7b276166746572273a202250524f4f465f534f555243455f5245414445525f50494e203d207b276279746573273a20343030302c2027736861323536273a20220a2020202020202020202020202020202020202020202020222739366362643466383266643933323132653764643732366161656362353735633033393062343232336232613836653863656663396236656465356639326237277d5c6e220a202020202020202020202020202020202020202020202022535550504f52545f534f555243455f5245414445525f50494e203d207b276279746573273a20343539382c2027736861323536273a20220a2020202020202020202020202020202020202020202020222736613764356461623266616562613838306663346265313137663136353236303037633336663434636262383332616338633433306565626661646438303366277d5c6e220a2020202020202020202020202020202020202020202020275c6e270a2020202020202020202020202020202020202020202020275c6e272c0a2020202020202020202020202020276265666f7265273a2027272c0a2020202020202020202020202020276f6666736574273a20343931347d2c0a202020202020202020202020207b276166746572273a202720202020232054686573652061646469746976652063757272656e74206c61796572732072657461696e2074686520636f6d706c657465206f6c64657220270a202020202020202020202020202020202020202020202027617574686f7269746965732e5c6e270a202020202020202020202020202020202020202020202027202020202320546865206f757465722063617074757265207374696c6c20686f6c647320706879736963616c2062797465733b206f6e6c792074686973206e616d6564207669657720270a2020202020202020202020202020202020202020202020276973206f6c642e5c6e270a202020202020202020202020202020202020202020202022202020206966206e616d65203d3d202774657374732f746573745f6869615f6167656e745f6e61746976655f70726f6f665f636f6e74726163742e7079273a5c6e220a202020202020202020202020202020202020202020202027202020202020202066726f6d20746f6f6c7320696d706f7274206869615f6167656e745f70726f6f665f736f757263655f686973746f72792061732070726f6f665c6e270a20202020202020202020202020202020202020202020202720202020202020206966205f70696e2872617729203d3d2070726f6f662e43555252454e543a5c6e270a20202020202020202020202020202020202020202020202720202020202020202020202068656c706572203d2074616b6528726f6f74202f2070726f6f662e53454c46295c6e270a2020202020202020202020202020202020202020202020272020202020202020202020206966205f70696e2868656c7065722920213d2050524f4f465f534f555243455f5245414445525f50494e3a5c6e270a2020202020202020202020202020202020202020202020222020202020202020202020202020202072616973652056616c75654572726f72282770726f6f662063616c6c657220736f757263652d686973746f72792072656164657220220a2020202020202020202020202020202020202020202020226469666665727327295c6e220a20202020202020202020202020202020202020202020202720202020202020202020202070726f6f662e7665726966795f65786563757465645f736f757263652868656c706572295c6e270a20202020202020202020202020202020202020202020202720202020202020202020202069662074616b6528726f6f74202f206e616d652920213d207261773a5c6e270a2020202020202020202020202020202020202020202020222020202020202020202020202020202072616973652056616c75654572726f72282770726f6f662063616c6c657220617267756d656e7420646966666572732066726f6d2069747320220a202020202020202020202020202020202020202020202022636170747572656420736f7572636527295c6e220a2020202020202020202020202020202020202020202020272020202020202020202020207261772c205f203d2070726f6f662e7072656465636573736f7228726177295c6e270a202020202020202020202020202020202020202020202022202020206966206e616d65203d3d202774657374732f746573745f6869615f6167656e745f696e7374616c6c65645f7265736f75726365732e7079273a5c6e220a202020202020202020202020202020202020202020202027202020202020202066726f6d20746f6f6c7320696d706f7274206869615f736f757263655f737570706f72745f686973746f727920617320737570706f72745c6e270a20202020202020202020202020202020202020202020202220202020202020206966205f70696e2872617729203d3d20737570706f72742e52454c4154494f4e5b2763757272656e74275d3a5c6e220a20202020202020202020202020202020202020202020202720202020202020202020202068656c706572203d2074616b6528726f6f74202f20737570706f72742e53454c46295c6e270a2020202020202020202020202020202020202020202020272020202020202020202020206966205f70696e2868656c7065722920213d20535550504f52545f534f555243455f5245414445525f50494e3a5c6e270a2020202020202020202020202020202020202020202020222020202020202020202020202020202072616973652056616c75654572726f722827737570706f727420726567697374726174696f6e20736f757263652d686973746f727920220a202020202020202020202020202020202020202020202022726561646572206469666665727327295c6e220a202020202020202020202020202020202020202020202027202020202020202020202020737570706f72742e7665726966795f65786563757465645f736f757263652868656c706572295c6e270a202020202020202020202020202020202020202020202027202020202020202020202020706879736963616c2c207072696f72203d207261772c20737570706f72742e7072656465636573736f7228726177295c6e270a2020202020202020202020202020202020202020202020272020202020202020202020206f757465725f74616b65203d2074616b655c6e270a202020202020202020202020202020202020202020202027202020202020202020202020646566207072696f725f74616b652870617468293a5c6e270a202020202020202020202020202020202020202020202027202020202020202020202020202020206f62736572766564203d206f757465725f74616b652870617468295c6e270a2020202020202020202020202020202020202020202020272020202020202020202020202020202069662050617468287061746829203d3d20726f6f74202f206e616d653a5c6e270a20202020202020202020202020202020202020202020202720202020202020202020202020202020202020206966206f6273657276656420213d20706879736963616c3a5c6e270a20202020202020202020202020202020202020202020202220202020202020202020202020202020202020202020202072616973652056616c75654572726f722827737570706f727420726567697374726174696f6e20706879736963616c20220a202020202020202020202020202020202020202020202022736f75726365206368616e67656427295c6e220a202020202020202020202020202020202020202020202027202020202020202020202020202020202020202072657475726e207072696f725c6e270a2020202020202020202020202020202020202020202020272020202020202020202020202020202072657475726e206f627365727665645c6e270a2020202020202020202020202020202020202020202020272020202020202020202020207261772c2074616b65203d207072696f722c207072696f725f74616b655c6e272c0a2020202020202020202020202020276265666f7265273a2027272c0a2020202020202020202020202020276f6666736574273a20353034397d5d7d0a'}, {'old_offset': 3581, 'new_offset': 7186, 'old_hex': '', 'new_hex': '646566205f63757272656e745f776974685f737570706f727428636170747572652c20737570706c6965643d4e6f6e65293a0a20202020222222436f6d706f736520746865206578706c69636974206164646974696f6e207769746820696d6d757461626c652076322077686f6c652d736f7572636520656e64706f696e74732e2222220a2020202076616c7565203d205f63757272656e7428636170747572652e726561642843555252454e545f4649585455524529290a20202020706879736963616c203d20636170747572652e726561642850415448290a2020202066726f6d20746f6f6c7320696d706f7274206869615f736f757263655f737570706f72745f686973746f727920617320737570706f72740a2020202069662028737570706c696564206973206e6f74204e6f6e6520616e642070696e28737570706c69656429203d3d20737570706f72742e52454c4154494f4e5b2763757272656e74275d0a202020202020202020202020616e6420706879736963616c20213d20737570706c696564293a0a202020202020202072616973652056616c75654572726f722827737570706f727420726567697374726174696f6e2063616c6c657220646966666572732066726f6d2069747320706879736963616c20736f7572636527290a2020202069662070696e28706879736963616c2920213d20737570706f72742e52454c4154494f4e5b2763757272656e74275d3a0a202020202020202072657475726e2076616c75650a2020202068656c706572203d20636170747572652e7265616428535550504f52545f534f555243455f524541444552290a2020202069662070696e2868656c7065722920213d20535550504f52545f534f555243455f5245414445525f50494e3a0a202020202020202072616973652056616c75654572726f722827636f6d706c65746520737570706f727420726567697374726174696f6e20726561646572206469666665727327290a20202020737570706f72742e7665726966795f65786563757465645f736f757263652868656c706572290a2020202072657461696e6564203d20737570706f72742e7072656465636573736f7228706879736963616c290a20202020666f72206b657920696e20282763757272656e745f63616c6c65725f72656c6174696f6e272c202762696e64696e675f63616c6c65725f72656c6174696f6e27293a0a20202020202020207265636f7264203d2076616c75655b6b65795d0a20202020202020206f726967696e616c203d205f726576657273652872657461696e65642c207265636f7264290a202020202020202076616c75655b6b65795d203d20737570706f72742e657874656e645f7265636f726428706879736963616c2c2072657461696e65642c206f726967696e616c2c207265636f7264290a20202020202020206966205f7265766572736528706879736963616c2c2076616c75655b6b65795d2920213d206f726967696e616c3a0a20202020202020202020202072616973652056616c75654572726f722827737570706f727420726567697374726174696f6e20636f6d706f73656420696e7665727365206368616e67656420616e206f6c6420656e64706f696e7427290a2020202076616c75655b27737570706f72745f726567697374726174696f6e5f737563636573736f72275d203d207b0a202020202020202027726561646572273a207b2770617468273a20535550504f52545f534f555243455f5245414445522c202a2a535550504f52545f534f555243455f5245414445525f50494e7d2c0a20202020202020202772657461696e65645f63757272656e74273a206469637428737570706f72742e52454c4154494f4e5b276f726967696e616c275d292c0a202020202020202027706879736963616c5f63757272656e74273a206469637428737570706f72742e52454c4154494f4e5b2763757272656e74275d292c0a2020202020202020276164646974696f6e616c5f737570706f7274273a206c69737428737570706f72742e4144444954494f4e414c5f535550504f5254292c0a2020202020202020276f726967696e616c5f66697865645f66697874757265735f6d6f646966696564273a2046616c73652c0a202020202020202027686973746f726963616c5f70726f6a656374696f6e5f69735f706879736963616c5f736f75726365273a2046616c73652c0a202020207d0a2020202072657475726e2076616c75650a0a0a'}, {'old_offset': 3708, 'new_offset': 8960, 'old_hex': '202020202020202072657475726e205f63757272656e7428636170747572652e726561642843555252454e545f4649585455524529290a', 'new_hex': '202020202020202072657475726e205f63757272656e745f776974685f737570706f72742863617074757265290a'}, {'old_offset': 5543, 'new_offset': 10786, 'old_hex': '202020202020202076616c7565203d205f63757272656e7428636170747572652e726561642843555252454e545f4649585455524529290a', 'new_hex': '202020202020202076616c7565203d205f63757272656e745f776974685f737570706f727428636170747572652c2064617461290a'}, {'old_offset': 6199, 'new_offset': 11439, 'old_hex': '202020202020202076616c7565203d205f63757272656e7428636170747572652e726561642843555252454e545f4649585455524529290a', 'new_hex': '202020202020202076616c7565203d205f63757272656e745f776974685f737570706f727428636170747572652c2064617461290a'}, {'old_offset': 8380, 'new_offset': 13617, 'old_hex': '', 'new_hex': '2020202020202020706879736963616c203d20646174610a202020202020202069662070696e286461746129203d3d20434f4d504f4e454e545f534f555243455f535543434553534f525b2763757272656e74275d3a0a20202020202020202020202064617461203d205f7265766572736528646174612c20434f4d504f4e454e545f534f555243455f535543434553534f52290a'}, {'old_offset': 8434, 'new_offset': 13820, 'old_hex': '20202020202020202020202072657475726e20646174610a2020202020202020696620636170747572652e7265616428434f4d504f4e454e545f504154482920213d20646174613a0a', 'new_hex': '20202020202020202020202072657475726e20706879736963616c0a2020202020202020696620636170747572652e7265616428434f4d504f4e454e545f504154482920213d20706879736963616c3a0a'}]}
CALLER_VIEW = 'tools/hia_caller_view_source_history.py'
CALLER_VIEW_PIN = {'bytes': 12966, 'sha256': 'b3d3046167f13d7a5a61e07c64b7159f2c670beabf4ef5141e1997f087da59e5'}
EXECUTION_BUDGET = 'tests/test_hia_execution_budget_native.py'
JOURNAL = 'tests/test_hia_agent_journal_native.py'
COLD_COMPILER = 'tools/hia_cold_compiler.py'
COLD_COMPILER_CURRENT = {'bytes': 10874, 'sha256': 'd5b1a0c3a7bf212afafae976705d1abf60679437d0febcefe93ad1dcb86aa38a'}
COLD_COMPILER_READER = 'tools/hia_current_source_generation.py'
EXECUTION_BUDGET_CURRENT = {'bytes': 59209, 'sha256': '0643d25bd07bcf3a48b9b40e20c9c11f373e5e9c46f090eb812aa1fa80daff78'}
TESTS = {
    'scoped': 'tests/test_hia_scoped_caller_source_history.py',
    'evaluation': 'tests/test_hia_evaluation_caller_admission.py',
}
QUALIFIERS = (
    'tools/qualify_hia_service_discovery_callers.py',
    'tools/qualify_hia_service_verification_callers.py',
    'tools/qualify_hia_evaluation_callers.py',
)


def pin(raw):
    if type(raw) is not bytes:
        raise ValueError('source fixture requires complete immutable bytes')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def _name(value):
    if (type(value) is not str or not value or '\\' in value or '\0' in value
            or str(PurePosixPath(value)) != value or PurePosixPath(value).is_absolute()
            or any(part in ('', '.', '..', '.git') for part in value.split('/'))):
        raise ValueError('source fixture path is not canonical')
    return value


def _test_methods(raw):
    tree = ast.parse(raw)
    return {node.name: ast.get_source_segment(raw.decode(), node)
            for node in ast.walk(tree)
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            and node.name.startswith('test_')}


@contextmanager
def _historical_budget_metadata(root, stage, physical, comparison):
    """Expose the exact retained declaration, without executing any test method."""
    name = 'tests.test_hia_execution_budget_native'
    current = importlib.import_module(name)
    path = Path(current.__file__).resolve(strict=True)
    if path != root / EXECUTION_BUDGET or path.read_bytes() != physical:
        raise ValueError('evaluation metadata module differs from its actual captured source')
    parent = sys.modules['tests']
    child = 'test_hia_execution_budget_native'
    existed, previous = child in vars(parent), vars(parent).get(child)
    old_bytecode = sys.dont_write_bytecode
    selected = stage / EXECUTION_BUDGET
    if selected.read_bytes() != comparison:
        raise ValueError('evaluation retained metadata source differs')
    spec = importlib.util.spec_from_file_location(name, selected)
    historical = importlib.util.module_from_spec(spec)
    try:
        sys.dont_write_bytecode = True
        sys.modules[name] = historical
        setattr(parent, child, historical)
        spec.loader.exec_module(historical)
        sys.dont_write_bytecode = old_bytecode
        yield
        if (sys.modules.get(name) is not historical or getattr(parent, child, None) is not historical
                or Path(historical.__file__).resolve(strict=True) != selected
                or selected.read_bytes() != comparison):
            raise ValueError('evaluation retained metadata binding changed')
    finally:
        sys.dont_write_bytecode = old_bytecode
        sys.modules[name] = current
        if existed:
            setattr(parent, child, previous)
        else:
            vars(parent).pop(child, None)
        if Path(current.__file__).resolve(strict=True) != path or path.read_bytes() != physical:
            raise ValueError('evaluation current metadata source changed at terminal')


@contextmanager
def _historical_proof_metadata(root, stage, physical, comparison):
    """Expose the exact retained declaration, without executing any test method."""
    name = 'tests.test_hia_agent_native_proof_contract'
    current = importlib.import_module(name)
    path = Path(current.__file__).resolve(strict=True)
    if path != root / 'tests/test_hia_agent_native_proof_contract.py' or path.read_bytes() != physical:
        raise ValueError('proof metadata module differs from its actual captured source')
    parent = sys.modules['tests']
    child = 'test_hia_agent_native_proof_contract'
    existed, previous = child in vars(parent), vars(parent).get(child)
    old_bytecode = sys.dont_write_bytecode
    selected = stage / 'tests/test_hia_agent_native_proof_contract.py'
    if selected.read_bytes() != comparison:
        raise ValueError('proof retained metadata source differs')
    spec = importlib.util.spec_from_file_location(name, selected)
    historical = importlib.util.module_from_spec(spec)
    try:
        sys.dont_write_bytecode = True
        sys.modules[name] = historical
        setattr(parent, child, historical)
        spec.loader.exec_module(historical)
        sys.dont_write_bytecode = old_bytecode
        yield
        if (sys.modules.get(name) is not historical or getattr(parent, child, None) is not historical
                or Path(historical.__file__).resolve(strict=True) != selected
                or selected.read_bytes() != comparison):
            raise ValueError('proof retained metadata binding changed')
    finally:
        sys.dont_write_bytecode = old_bytecode
        sys.modules[name] = current
        if existed:
            setattr(parent, child, previous)
        else:
            vars(parent).pop(child, None)
        if Path(current.__file__).resolve(strict=True) != path or path.read_bytes() != physical:
            raise ValueError('proof current metadata source changed at terminal')


@contextmanager
def historical_view(root, domain, *, take=Path.read_bytes):
    if type(domain) is not str or domain not in TESTS:
        raise ValueError('unknown historical source-test domain')
    root = Path(root).resolve(strict=True)
    captured = {}

    def capture(path):
        path = Path(path)
        name = _name(path.relative_to(root).as_posix())
        raw = take(root / name)
        pin(raw)
        if name in captured and captured[name] != raw:
            raise ValueError('source fixture physical input changed: ' + name)
        captured[name] = raw
        return raw

    if (capture(root / SELF) != _EXECUTED_SOURCE
            or _EXECUTED_PATH.read_bytes() != _EXECUTED_SOURCE):
        raise ValueError('source fixture executing reader differs')
    frozen = capture(root / FIXTURE)
    if sha256(frozen).hexdigest() != FIXTURE_SHA256:
        raise ValueError('source fixture fixed complete relation changed')
    authority = json.loads(frozen)
    previous_frozen = capture(root / PREVIOUS_FIXTURE)
    if pin(previous_frozen) != PREVIOUS_FIXTURE_PIN:
        raise ValueError('source fixture previous complete authority changed')
    previous = json.loads(previous_frozen)
    original_fields = {
        'base_commit', 'domains', 'files', 'native_product_execution_claimed',
        'original_test_methods_modified', 'schema'}
    if (type(previous) is not dict or set(previous) != original_fields
            or previous.get('schema') != 'hepta.hia.scoped-evaluation-cold-test-preparation.v1'
            or type(authority) is not dict
            or set(authority) != original_fields | {'previous_authority', 'updated_paths'}
            or authority.get('previous_authority') != {
                'path': PREVIOUS_FIXTURE, **PREVIOUS_FIXTURE_PIN}
            or authority.get('updated_paths') != list(UPDATED_QUALIFIERS)
            or type(authority.get('files')) is not dict
            or set(authority['files']) != set(previous['files'])):
        raise ValueError('source fixture successor authority scope differs')
    for field in ('base_commit', 'domains', 'native_product_execution_claimed',
                  'original_test_methods_modified'):
        if authority[field] != previous[field]:
            raise ValueError('source fixture changed a retained authority field: ' + field)
    for name, old_row in previous['files'].items():
        new_row = authority['files'][name]
        if name in UPDATED_QUALIFIERS:
            if (type(new_row) is not dict or set(new_row) != set(old_row)
                    or any(new_row[field] != old_row[field]
                           for field in ('old_bytes', 'old_sha256'))
                    or new_row == old_row):
                raise ValueError('source fixture changed an original qualifier endpoint: ' + name)
        elif new_row != old_row:
            raise ValueError('source fixture changed an unrelated complete relation: ' + name)
    if (type(authority) is not dict
            or authority.get('schema') != 'hepta.hia.scoped-evaluation-cold-test-preparation.v2'
            or authority.get('base_commit') != '322d93c44587986248bac21ad37243fa266517fc'
            or authority.get('original_test_methods_modified') is not False
            or authority.get('native_product_execution_claimed') is not False
            or set(authority.get('files', {})) != {*TESTS.values(), *QUALIFIERS}
            or set(authority.get('domains', {})) != set(TESTS)):
        raise ValueError('source fixture fixed domain differs')
    engine_bytes = capture(root / ENGINE)
    if pin(engine_bytes) != ENGINE_PIN:
        raise ValueError('source fixture immutable inverse engine differs')
    from tools import hia_frozen_component_sources as engine
    if Path(engine.__file__).read_bytes() != engine_bytes:
        raise ValueError('source fixture imported another inverse engine')
    for name, row in authority['files'].items():
        physical = capture(root / name)
        current = {'bytes': row['new_bytes'], 'sha256': row['new_sha256']}
        previous = {'bytes': row['old_bytes'], 'sha256': row['old_sha256']}
        if pin(physical) != current:
            raise ValueError('unreviewed source fixture consumer: ' + name)
        restored = engine.history_inverse(physical, row, previous)
        if name in TESTS.values() and _test_methods(restored) != _test_methods(physical):
            raise ValueError('source fixture changed an original test method')
    row = authority['domains'][domain]
    if (set(row) != {'inputs', 'callers', 'reviewed_callers'}
            or type(row['inputs']) is not dict
            or type(row['callers']) is not list or len(set(row['callers'])) != len(row['callers'])
            or not set(row['callers']) <= set(row['inputs'])
            or set(row['reviewed_callers']) != set(row['callers'])):
        raise ValueError('source fixture caller inventory differs')
    values = {name: capture(root / _name(name)) for name in row['inputs']}
    proof_source_review = None
    proof_name = 'tests/test_hia_agent_native_proof_contract.py'
    if (proof_name in values and pin(values[proof_name]) == {
            'bytes': 25975,
            'sha256': 'b11263806603e5c3c28c14f2ff5a3633bdf18405444744cdac99d2c013936bcb'}):
        proof_reader = capture(root / 'tools/hia_agent_proof_source_history.py')
        if pin(proof_reader) != {'bytes': 4000,
                'sha256': '96cbd4f82fd93212e7dd726aaecb575c0390b4223b2a86e8cefc9b6ede5f92b7'}:
            raise ValueError('source fixture proof caller relation changed')
        from tools import hia_agent_proof_source_history as proof_history
        proof_history.verify_executed_source(proof_reader)
        values[proof_name], proof_source_review = proof_history.predecessor(values[proof_name])
    caller_view, caller_history = None, None
    caller_name = EXECUTION_BUDGET if domain == 'evaluation' else JOURNAL
    if (caller_name in values
            and pin(values[caller_name]) != row['inputs'][caller_name]):
        caller_bytes = capture(root / CALLER_VIEW)
        if pin(caller_bytes) != CALLER_VIEW_PIN:
            raise ValueError(domain + ' caller-view source reader differs')
        from tools import hia_caller_view_source_history as caller_view
        if Path(caller_view.__file__).read_bytes() != caller_bytes:
            raise ValueError(domain + ' imported another caller-view reader')
        projected, caller_history = caller_view.prepare(
            root, {caller_name: values[caller_name]}, take=capture)
        if caller_history is None:
            raise ValueError(domain + ' caller relation is unreviewed')
        values[caller_name] = projected[caller_name]
    resource_history = None
    if (domain == 'evaluation' and COMPONENT_AUTHORING in values
            and pin(values[COMPONENT_AUTHORING]) != row['inputs'][COMPONENT_AUTHORING]):
        resource_bytes = capture(root / RESOURCE_HISTORY)
        retained_history = resource_bytes
        successor = RESOURCE_HISTORY_SOURCE_SUCCESSOR
        if pin(resource_bytes) == {'bytes': successor['new_bytes'], 'sha256': successor['new_sha256']}:
            engine_raw = capture(root / ENGINE)
            from tools import hia_frozen_component_sources as engine
            if pin(engine_raw) != ENGINE_PIN or Path(engine.__file__).read_bytes() != engine_raw:
                raise ValueError('installed resource reader inverse engine differs')
            retained_history = engine.history_inverse(resource_bytes, successor, RESOURCE_HISTORY_PIN)
        if pin(retained_history) != RESOURCE_HISTORY_PIN:
            raise ValueError('installed resource source-history reader differs')
        from tests import hia_installed_resource_history as resource_history
        if Path(resource_history.__file__).read_bytes() != resource_bytes:
            raise ValueError('installed resource source-history imported another reader')
        values[COMPONENT_AUTHORING] = resource_history.component_authoring_predecessor(
            COMPONENT_AUTHORING, values[COMPONENT_AUTHORING], root=root, take=capture)
    compiler_reader, compiler_reader_bytes, compiler_review = None, None, None
    if (COLD_COMPILER in values and pin(values[COLD_COMPILER]) != row['inputs'][COLD_COMPILER]):
        physical_compiler = values[COLD_COMPILER]
        if pin(physical_compiler) != COLD_COMPILER_CURRENT:
            raise ValueError('source fixture complete cold compiler successor is unreviewed')
        compiler_reader_bytes = capture(root / COLD_COMPILER_READER)
        from tools import hia_current_source_generation as compiler_reader
        if Path(compiler_reader.__file__).read_bytes() != compiler_reader_bytes:
            raise ValueError('source fixture imported another cold compiler history reader')
        restored = compiler_reader.cold_compiler_source_predecessor(physical_compiler)
        if pin(restored) != row['inputs'][COLD_COMPILER]:
            raise ValueError('source fixture cold compiler predecessor differs from its fixed authority')
        values[COLD_COMPILER] = restored
        compiler_review = {
            'scope': 'EXPLICIT_RETAINED_COLD_COMPILER_SOURCE_DATA_ONLY',
            'physical_source': pin(physical_compiler), 'comparison_source': pin(restored),
            'executed_reader_source': pin(compiler_reader_bytes),
            'complete_inverse_and_forward_replay_verified': True,
            'physical_capture_rewritten': False, 'native_qualification_transferred': False,
        }
    if {name: pin(data) for name, data in values.items()} != row['inputs']:
        raise ValueError('source fixture complete support input changed')
    from tools import hia_native_cold_caller_history as cold
    from tools import hia_native_cold_composition_history as composition
    cold_bytes, composition_bytes = capture(root / COLD), capture(root / COMPOSITION)
    if (pin(cold_bytes) != COLD_PIN or pin(composition_bytes) != COMPOSITION_PIN
            or Path(cold.__file__).read_bytes() != cold_bytes
            or Path(composition.__file__).read_bytes() != composition_bytes):
        raise ValueError('source fixture imported another physical history reader')
    projected = dict(values)
    cold_histories, composition_histories = [], []
    for name in row['callers']:
        selected = values[name]
        selected_take = (caller_history['prior_take']
                         if name == caller_name and caller_history is not None
                         else capture)
        if pin(selected) == composition.CURRENT.get(name):
            previous, history = composition.prepare(root, {name: selected}, take=selected_take)
            if history is None:
                raise ValueError('source fixture current composition lost its review')
            selected, selected_take = previous[name], history['prior_take']
            composition_histories.append(history)
        if pin(selected) == cold.KNOWN_CURRENT.get(name):
            previous, history = cold.prepare(root, {name: selected}, take=selected_take)
            selected, selected_take = previous[name], history['prior_take']
            cold_histories.append(history)
        if pin(selected) != row['reviewed_callers'][name]:
            raise ValueError('source fixture did not restore the complete reviewed caller: ' + name)
        projected[name] = selected
    # Every lazily consumed authority remains an actual capture; only callers
    # with a verified full-file relation are replaced in the historical view.
    view = {**captured, **projected}
    review = {
        'schema': 'hepta.hia.scoped-evaluation-cold-test-preparation-review.v1',
        'domain': domain, 'physical_root': str(root),
        'actual_captured_files': {n: pin(b) for n, b in captured.items()},
        'historical_view_files': {n: pin(b) for n, b in view.items()},
        'reviewed_callers': dict(row['reviewed_callers']),
        'native_cold_reviews': [h['review'] for h in cold_histories],
        'composition_reviews': [h['review'] for h in composition_histories],
        'caller_view_review': caller_history['review'] if caller_history is not None else None,
        'cold_compiler_source_review': compiler_review,
        'proof_source_review': proof_source_review,
        'retained_budget_metadata_only': domain == 'evaluation',
        'retained_proof_metadata_only': domain == 'scoped' and proof_source_review is not None,
        'historical_test_methods_executed': False,
        'current_budget_suite_qualification_transferred': False,
        'physical_capture_rewritten': False,
        'historical_view_is_current_repository': False,
        'native_product_execution_claimed': False,
        'original_test_methods_modified': False,
        'terminal_reread_identical': False,
    }
    try:
        with tempfile.TemporaryDirectory(prefix='hia-scoped-evaluation-source-view-') as directory:
            stage = Path(directory)
            for name, raw in view.items():
                target = stage / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(raw)
            for name in ('tools/__init__.py', 'tests/__init__.py'):
                if not (stage / name).exists():
                    (stage / name).write_bytes(b'')
            with ExitStack() as metadata:
                if domain == 'evaluation':
                    metadata.enter_context(_historical_budget_metadata(
                        root, stage, captured[EXECUTION_BUDGET], view[EXECUTION_BUDGET]))
                if domain == 'scoped' and proof_source_review is not None:
                    metadata.enter_context(_historical_proof_metadata(
                        root, stage, captured[proof_name], view[proof_name]))
                yield stage, review
            for name, raw in view.items():
                if (stage / name).read_bytes() != raw:
                    raise ValueError('declared historical source view changed: ' + name)
    finally:
        if caller_history is not None and domain == 'evaluation':
            caller_view.verify_unchanged(caller_history)
        for history in cold_histories:
            cold.verify_unchanged(history)
        for history in composition_histories:
            composition.verify_unchanged(history)
        for name, raw in tuple(captured.items()):
            if capture(root / name) != raw:
                raise ValueError('source fixture changed at terminal: ' + name)
        if (resource_history is not None
                and Path(resource_history.__file__).read_bytes() != resource_bytes):
            raise ValueError('installed resource source-history reader changed at terminal')
        if caller_history is not None and domain == 'scoped':
            caller_view.verify_unchanged(caller_history)
        if (compiler_reader is not None
                and Path(compiler_reader.__file__).read_bytes() != compiler_reader_bytes):
            raise ValueError('cold compiler source-history reader changed at terminal')
        if _EXECUTED_PATH.read_bytes() != _EXECUTED_SOURCE:
            raise ValueError('source fixture executing reader changed at terminal')
        review['terminal_reread_identical'] = True


def install_view(test_class, namespace, *, domain):
    physical_root = Path(namespace['ROOT']).resolve(strict=True)
    stack = ExitStack()
    try:
        stage, review = stack.enter_context(historical_view(physical_root, domain))
        namespace['ROOT'] = stage
        stack.callback(namespace.__setitem__, 'ROOT', physical_root)
        test_class.historical_source_view_review = review
        test_class.addClassCleanup(stack.close)
    except BaseException:
        stack.close()
        raise

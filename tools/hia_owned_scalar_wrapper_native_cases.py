"""Freeze exact owned-wrapper native cases before loading an executable image.

The retained 122-row oracle is never regenerated or replaced by this module.
Complete callers use the unchanged ordinary Emitter as an independent oracle.
"""
from __future__ import annotations
import ast
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
from tools import hia_owned_scalar_wrapper_cases as retained

SCHEMA = 'hepta.hia.owned-wrapper-native-plan.v1'
RAW_GROUPS = (
    ('ordinary', 44), ('refusal', 16), ('code-budget', 42), ('indices', 2),
    ('large-indices', 5), ('large-frame', 6), ('large-exports', 2),
    ('number-lexemes', 5),
)
WHOLE_LABELS = (
    'empty', 'scalar', 'unit-result', 'register-stack',
    'multiple-entrypoints', 'subset-entrypoints', 'too-many-entrypoints',
)
LARGE_LABELS = (
    'internal-index-99', 'internal-index-100', 'internal-index-999',
    'internal-index-1000', 'internal-index-1023',
    'frame-params-511', 'frame-params-512', 'frame-params-513',
    'frame-params-8190', 'frame-params-8191', 'frame-params-8192',
    'all-exports-128', 'all-exports-129',
)
ORIGINAL_AST = {
    '_reference_normalize': '383deded1f5f953b1a36303d2407eb74743146cef5f25b12d894bce1d4b9fe28',
    '_reference_prologue': 'a2c2bb431a87db58c27dec5057b4e7622caa294ac196a71fc7863189c0f948e7',
    '_Function': 'bd963b7c9795741dbd01918536f0c64b81e41736963a8a0fa9d3168dd58e08f3',
    '_Emitter': 'bfa5fea785d8d86ddb67252edbbc4f55c2511f7da56c1e21d6a22e11cf3d3584',
}
LIMITS = {
    'wall_seconds_per_group': 20, 'cleanup_seconds': 3, 'cpu_seconds': 10,
    'address_bytes': 256 << 20, 'stack_bytes': 8 << 20,
    'file_bytes': 16 << 20, 'descriptors': 32,
    'stdout_stderr_bytes_each': 1 << 20,
}
EXPECTED_NATIVE_ENTRIES = 287
EXPECTED_GROUPS = 10
EXPECTED_PROTOCOL_OBSERVATIONS = 120
EXPECTED_PROTOCOL_NATIVE_ENTRIES = 30

def digest(raw):
    return sha256(raw).hexdigest()

def wire(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'),
                       ensure_ascii=True, allow_nan=False) + '\n').encode('ascii')

def exception_record(error):
    if error is None:
        return None
    return {'type': type(error).__module__ + '.' + type(error).__qualname__,
            'args': list(error.args)}

def protocol_plan():
    observations = ['protocol/valid-frame']
    observations += ['protocol/header/' + str(i) for i in range(32)]
    observations += ['protocol/row/' + str(i) for i in range(16)]
    observations += ['protocol/byte/' + n for n in (
        'call-opcode', 'call-placeholder', 'export-name', 'internal-symbol')]
    observations += ['protocol/state/' + n for n in ('empty', 'truncated', 'appended', 'mutable')]
    observations += ['protocol/status/' + n for n in ('boolean', 'refusal', 'abi', 'negative', 'overflow')]
    observations += ['protocol/binding/' + n for n in (
        'input-size', 'input-hash', 'source-hash', 'challenge',
        'state-size', 'arena-size', 'image-hash', 'observation')]
    observations += ['protocol/custody/' + n for n in ('input', 'source', 'image')]
    observations += ['protocol/opaque-hashes-require-caller-custody']
    abi = ['protocol/abi/' + n for n in (
        'short-state-one', 'short-arena-one', 'short-state-255',
        'short-arena-127', 'invalid-base', 'invalid-budget')]
    files = ['protocol/file/' + n + '/' + change for n in ('source', 'image', 'manifest')
             for change in ('bytes', 'replacement', 'mode', 'symlink')]
    file_errors = ['protocol/file-error/' + n for n in ('source', 'image', 'manifest')]
    loaded = ['protocol/loaded/' + n for n in (
        'owner', 'mapping', 'address', 'size', 'entry', 'identity', 'closed')]
    observations += abi + files + file_errors + loaded + ['protocol/clean-exception']
    observations += ['protocol/before-entry/' + n for n in (
        'mutable-input', 'text-input', 'over-byte-input', 'boolean-base',
        'negative-base', 'over-base', 'text-base')]
    observations += ['protocol/before-mapping/' + n for n in ('pin', 'schema', 'source', 'image')]
    observations += ['protocol/profile/' + n for n in (
        'machine-plan', 'foreign-exports', 'scan-simd', 'binary64', 'wrong-selection', 'overlap')]
    calls = ['protocol/valid-frame', *abi, *files, *file_errors, *loaded,
             'protocol/clean-exception']
    assert len(observations) == len(set(observations)) == EXPECTED_PROTOCOL_OBSERVATIONS
    assert len(calls) == len(set(calls)) == EXPECTED_PROTOCOL_NATIVE_ENTRIES
    return {
        'observations': observations, 'native_entry_labels': calls,
        'short_buffer_semantics': {
            'short-state-one': 'ABI after header initialization; prefix outside trailer and arena unchanged',
            'short-arena-one': 'ABI after header initialization; prefix outside trailer and arena unchanged',
            'short-state-255': 'ABI before initialization; all allocations unchanged',
            'short-arena-127': 'ABI before initialization; all allocations unchanged',
            'invalid-base': 'ABI before initialization; all allocations unchanged',
            'invalid-budget': 'ABI before initialization; all allocations unchanged',
        },
        'frame_scope': 'structural same-invocation records; valid-looking external hashes require caller custody',
        'file_mutations': 'fresh private copies only; original checkout and build artifacts never mutated',
    }

def _write(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as handle:
        handle.write(raw)
        handle.flush()
        os.fsync(handle.fileno())
    assert path.read_bytes() == raw
    return {'path': str(path), 'bytes': len(raw), 'sha256': digest(raw)}

def freeze(context):
    from hepta import hia_program_native as native
    from hepta import hia_owned_scalar_wrapper_selection as selected
    from hepta.hia_program import verify_program
    from unittest.mock import patch
    base = context['base']
    assert selected._ACTIVE.get() is None
    nodes = {n.name: n for n in ast.parse((ROOT / 'hepta/hia_program_native.py').read_bytes()).body
             if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    # Retain the original complete AST pin on Python 3.13+, whose default
    # dump omits empty list fields. Python 3.12 has no show_empty keyword.
    dump_options = {'show_empty': True} if sys.version_info >= (3, 13) else {}
    observed_ast = {name: digest(ast.dump(nodes[name], include_attributes=False,
                                         **dump_options).encode())
                    for name in ORIGINAL_AST}
    assert observed_ast == ORIGINAL_AST
    original = retained.load_frozen()
    rows = original['cases']
    assert len(rows) == 122 and sum(row['vm'] for row in rows) == 109
    assert tuple(row['label'] for row in rows if not row['vm']) == LARGE_LABELS
    fixtures = base / 'fixtures'
    fixtures.mkdir(mode=0o700)
    original_bytes = retained.fixture_path().read_bytes()
    assert digest(original_bytes) == retained.FIXTURE_SHA256
    retained_copy = _write(fixtures / 'retained-122.v1.json.gz', original_bytes)
    retained_copy['path'] = str(Path(retained_copy['path']).relative_to(base))
    for row in rows:
        raw = bytes.fromhex(row['input_hex'])
        actual = retained.reference(raw, row['base_offset'])
        assert actual == row['reference'], row['label']
        assert digest(retained.wire(actual)) == row['reference_sha256']
    groups = []
    for group, count in RAW_GROUPS:
        subset = [row for row in rows if row['group'] == group]
        assert len(subset) == count
        saved = _write(fixtures / (group + '.json'), wire(subset))
        saved['path'] = str(Path(saved['path']).relative_to(base))
        labels = [row['label'] + '/' + mode for row in subset for mode in ('direct', 'selection')]
        groups.append({'group': group, 'kind': 'raw', 'cases': count,
                       'native_entries': 2 * count, 'observations': 2 * count,
                       'native_entry_labels': labels, 'observation_labels': labels,
                       **saved})
    whole = []
    for label, doc in retained.whole_programs():
        checked = verify_program(doc)
        item = {'label': label, 'core_sha256': checked.sha256,
                'input_hex': checked.canonical_bytes.hex(),
                'input_sha256': digest(checked.canonical_bytes), 'input_bytes': len(checked.canonical_bytes)}
        boundaries = []
        original_wrapper = native._Emitter.wrapper
        def observed_wrapper(emitter, function):
            boundaries.append([function['name'], len(emitter.c.data)])
            return original_wrapper(emitter, function)
        try:
            with patch.object(native._Emitter, 'wrapper', observed_wrapper):
                emitted = native.emit_program_machine(checked)
        except Exception as error:
            assert label == 'too-many-entrypoints'
            item.update(exception=exception_record(error), native_entries=1)
        else:
            assert label != 'too-many-entrypoints'
            assert emitted.implementation_sha256
            assert emitted.input_sha256 == item['input_sha256']
            obj = _write(fixtures / ('whole-' + label + '.o'), emitted.object_bytes)
            obj['path'] = str(Path(obj['path']).relative_to(base))
            item.update(exception=None, native_entries=2, original_object=obj,
                        text_hex=emitted.text_bytes.hex(),
                        object_sha256=emitted.sha256, exports=list(emitted.exports),
                        profile=emitted.profile, target=emitted.target,
                        function_frames=[list(pair) for pair in emitted.function_frames],
                        machine_plan_sha256=emitted.machine_plan_sha256,
                        foreign_buffer_exports=[list(pair) for pair in emitted.foreign_buffer_exports],
                        original_implementation_sha256=emitted.implementation_sha256)
        assert len(boundaries) == len(doc['functions']) and boundaries
        item['wrapper_base'] = boundaries[0][1]
        item['original_wrapper_boundaries'] = boundaries
        item['raw_wrapper_reference'] = retained.reference(checked.canonical_bytes, item['wrapper_base'])
        whole.append(item)
    assert tuple(row['label'] for row in whole) == WHOLE_LABELS
    assert sum(row['native_entries'] for row in whole) == 13
    saved = _write(fixtures / 'whole-emitters.json', wire(whole))
    saved['path'] = str(Path(saved['path']).relative_to(base))
    labels = ['whole/' + row['label'] + '/' + mode for row in whole
              for mode in (('emit', 'reemit') if row['native_entries'] == 2 else ('emit',))]
    groups.append({'group': 'whole-emitters', 'kind': 'whole', 'cases': 7,
                   'native_entries': 13, 'observations': 7, 'native_entry_labels': labels,
                   'observation_labels': ['whole/' + row['label'] for row in whole], **saved})
    protocol = protocol_plan()
    groups.append({'group': 'protocol-and-custody', 'kind': 'protocol',
                   'native_entries': EXPECTED_PROTOCOL_NATIVE_ENTRIES,
                   'observations': EXPECTED_PROTOCOL_OBSERVATIONS,
                   'native_entry_labels': protocol['native_entry_labels'],
                   'observation_labels': protocol['observations']})
    assert len(groups) == EXPECTED_GROUPS
    assert sum(row['native_entries'] for row in groups) == EXPECTED_NATIVE_ENTRIES
    plan = {
        'schema': SCHEMA, 'status': 'FIXED_BEFORE_NATIVE_EXECUTION',
        'base_commit': context['expected_commit'], 'original_ast': observed_ast,
        'retained_fixture': retained_copy, 'raw_cases': 122, 'raw_modes': ['direct', 'selection'],
        'retained_large_native_cases': list(LARGE_LABELS), 'whole_callers': 7,
        'total_native_entries': EXPECTED_NATIVE_ENTRIES,
        'total_observations': sum(row['observations'] for row in groups),
        'groups': groups, 'protocol': protocol, 'limits': LIMITS,
        'native_calls_started': 0,
        'scope': 'explicit canonical scalar wrappers only; target objects are emitted but never executed',
        'retired_generic_object_primitives': 0, 'retired_generic_adapters': 0,
        'whole_core_selfhost_proved': False, 'default_selection_changed': False,
    }
    _write(base / 'plan.json', wire(plan))
    return plan

def main():
    from tools.qualify_hia_owned_scalar_wrappers import fixture_context
    context = fixture_context()
    plan = freeze(context)
    print(json.dumps({'status': plan['status'], 'raw_cases': plan['raw_cases'],
                      'groups': len(plan['groups']), 'native_entries_planned': plan['total_native_entries'],
                      'native_calls_started': 0}, sort_keys=True), flush=True)

if __name__ == '__main__':
    main()

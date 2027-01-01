"""Freeze program-structure fixtures before native compilation.

Only preparation calls the independent Python reference. Native children use
retained expected tuples and never run host input policy.
"""
from __future__ import annotations
from pathlib import Path
import base64
import copy
import gzip
import json
import random
import sys
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ''}:
    sys.path.insert(0, str(ROOT))

def error_record(expected):
    if expected is None:
        return None
    return {'type': expected[0].__module__ + '.' + expected[0].__qualname__,
            'code': expected[1], 'message': expected[2],
            'location': None if expected[3] is None else [list(x) for x in expected[3]],
            'related_values': list(expected[4])}

def tuple_bytes(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'),
                      ensure_ascii=False).encode('utf-8')

def protocol_plan():
    """Exact order and denominators, fixed before any native entry."""
    baselines = (
        ('nested', 'fixed', 'protocol-parameter-duplicate-v8'),
        ('raw-name', 'names', 'protocol-raw-name'),
        ('duplicate', 'fixed', 'duplicate-nonzero-previous-index'),
        ('fields', 'fixed', 'program-fields-exports'),
        ('success', 'fixed', 'accepted'),
        ('anonymous', 'fixed', 'protocol-anonymous-function'),
    )
    labels = ['native-packet-' + name for name, _, _ in baselines]
    labels += ['outer-word-' + str(i) for i in
               (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 23)]
    labels += ['embedded-word-' + str(i) for i in
               (2, 3, 4, 5, 6, 7, 8, 9, 11, 12, 13, 16, 18, 19, 21, 33, 39)]
    labels += ['binding-' + name for name in ('tag', 'flags', 'length')]
    labels += ['packet-shape-' + str(i) for i in range(3)]
    labels += ['returned-type-or-status-' + str(i) for i in range(4)]
    labels += ['outer-before-projection-' + str(i) for i in (2, 4, 5, 6, 12, 14, 17, 19)]
    labels += ['outer-before-projection-short-frame']
    labels += ['embedded-arena-' + str(i) for i in range(0, 64, 8)]
    labels += ['raw-span-' + str(i) for i in range(3)]
    labels += ['raw-arena-' + str(i) for i in range(0, 64, 8)]
    labels += ['raw-invalid-UTF8']
    labels += ['duplicate-position-' + str(i) for i in range(2)]
    labels += ['duplicate-name-too-long', 'fields-auxiliary', 'fields-nested-status']
    labels += ['success-nonzero-' + str(i) for i in range(3)]
    labels += ['anonymous-location-mode-' + str(i) for i in (1, 2)]
    labels += ['overlapping-copied-frame', 'short-state', 'short-arena']
    labels += ['public-over-byte-' + name for name in ('direct', 'selection')]
    labels += ['raw-ABI-HIA-BYTE_LIMIT', 'wrong-manifest-hash']
    for kind in ('source', 'image', 'manifest'):
        labels += ['real-during-call-drift-' + kind, 'custody-' + kind + '-mapped-original-bytes']
    native = ['native-packet-' + name for name, _, _ in baselines]
    native += ['short-state', 'short-arena', 'raw-ABI-HIA-BYTE_LIMIT']
    native += ['real-during-call-drift-' + kind for kind in ('source', 'image', 'manifest')]
    assert len(labels) == len(set(labels)) == 106 and len(native) == 12
    return {'baselines': [list(row) for row in baselines],
            'observation_labels': labels, 'native_entry_labels': native}

def build_groups():
    from tests.test_hia_program_admission_result import VALID, VALID_FUNCTION, cases, wire, reference
    from tools.generate_hia_function_shape import TYPES
    from hashlib import sha256
    digest = lambda value: sha256(value).hexdigest()
    groups = {}
    def add(group, label, value, *, raw=False):
        payload = value if raw else wire(value)
        expected = error_record(reference(payload))
        expected_raw = tuple_bytes(expected)
        groups.setdefault(group, []).append({
            'label': label, 'input_bytes': len(payload), 'input_sha256': digest(payload),
            'input_base64': base64.b64encode(payload).decode(),
            'expected': expected, 'expected_bytes': len(expected_raw),
            'expected_sha256': digest(expected_raw)})
    for label, raw in cases():
        add('fixed', label, raw, raw=True)
    value = copy.deepcopy(VALID)
    value['functions'].insert(0, copy.deepcopy(VALID_FUNCTION))
    value['functions'][0]['name'] = 'prior'
    value['functions'][1]['params'] *= 2
    add('fixed', 'protocol-parameter-duplicate-v8', value)
    value = copy.deepcopy(VALID)
    value['functions'] = [None]
    add('fixed', 'protocol-anonymous-function', value)
    raw_json = (b'', b'{', b'\xff', b'"\x00"', b'"\\x"', b'"\\ud800"',
                b'"\\udc00"', b'"\\ud800x"', b'[0 0]', b'{"x":0,"x":"\\x"}',
                b'{"x" 0}', b'0 0', b'1.5', b'NaN',
                b'[' * 64 + b'0' + b']' * 64,
                b'[' * 65 + b'0' + b']' * 65)
    for i, raw in enumerate(raw_json):
        add('json', 'grammar-' + str(i), raw, raw=True)
    for i, value in enumerate((None, False, 0, [], {}, 'x')):
        add('json', 'wrong-root-' + str(i), value)
    value = copy.deepcopy(VALID)
    value['functions'][0]['name'] = 'NAME_TOKEN'
    for i, spelling in enumerate((b'"\\u96ea"', b'"\\ud834\\udd1e"', b'"\\u0000"',
                                   b'"a\\\\b"', b'"a\\"b"')):
        add('json', 'escaped-original-name-' + str(i),
            wire(value).replace(b'"NAME_TOKEN"', spelling), raw=True)
    add('json', 'escaped-keys',
        wire(VALID).replace(b'"schema"', b'"sch\\u0065ma"').replace(b'"name"', b'"na\\u006de"'),
        raw=True)

    for version in range(1, 10):
        group = 'features-' + str((version - 1) // 3 + 1)
        value = copy.deepcopy(VALID)
        value['schema'] = 'hepta.hia.program.v' + str(version)
        add(group, 'version-' + str(version), value)
        for typ in TYPES:
            value = copy.deepcopy(value)
            fn = value['functions'][0]
            fn['params'][0]['type'] = fn['blocks'][0]['params'][0]['type'] = typ
            fn['returns'] = [typ]
            fn.pop('return_loans', None)
            add(group, 'type-' + str(version) + '-' + typ + '-implicit', value)
            fn['return_loans'] = ['x' if typ in ('readbuf', 'mutbuf') else None]
            add(group, 'type-' + str(version) + '-' + typ + '-declared', value)
            fn['return_loans'] = ['missing']
            add(group, 'type-' + str(version) + '-' + typ + '-missing-origin', value)
    names = (None, False, 0, [], {}, '', '雪', '𝄞', '\0', 'bad-name',
             'x' * 128, 'x' * 129, '雪' * 129, 'z' * 513, '__hia_private', 'malloc')
    for i, name in enumerate(names):
        for extra in (False, True):
            value = copy.deepcopy(VALID)
            prior = copy.deepcopy(VALID_FUNCTION)
            prior['name'] = 'prior'
            fn = value['functions'][0]
            fn['name'] = name
            if extra:
                fn['extra'] = 0
            value['functions'] = [prior, fn]
            add('names', 'raw-function-name-' + str(i) + '-extra-' + str(extra), value)
    value = copy.deepcopy(VALID)
    value['functions'][0]['name'] = '雪𝄞' * 65
    add('names', 'protocol-raw-name', value)

    alternatives = (None, False, 0, 'bad-name', [], {}, ['missing', 'missing'])
    for key in ('schema', 'module', 'functions', 'exports'):
        for i, alternative in enumerate(alternatives):
            value = copy.deepcopy(VALID)
            value[key] = copy.deepcopy(alternative)
            add('structure', 'root-' + key + '-' + str(i), value)
        value = copy.deepcopy(VALID)
        if key in value:
            del value[key]
        add('structure', 'root-without-' + key, value)
    value = {'extra': 0, 'schema': 'bad', 'module': 'bad-name', 'functions': [], 'exports': None}
    for step, repair in enumerate((None, 'extra', 'schema', 'module', 'functions')):
        if repair == 'extra':
            del value['extra']
        elif repair == 'schema':
            value['schema'] = VALID['schema']
        elif repair == 'module':
            value['module'] = VALID['module']
        elif repair == 'functions':
            value['functions'] = copy.deepcopy(VALID['functions'])
        add('structure', 'outer-first-error-stage-' + str(step), value)

    rng = random.Random(28773)
    for i in range(500):
        value = copy.deepcopy(VALID)
        value['exports'] = ['identity']
        for _ in range(rng.randrange(2, 5)):
            targets = [value]
            functions = value.get('functions')
            if type(functions) is list and functions and type(functions[0]) is dict and functions[0]:
                targets.append(functions[0])
                blocks = functions[0].get('blocks')
                if type(blocks) is list and blocks and type(blocks[0]) is dict and blocks[0]:
                    targets.append(blocks[0])
            target = rng.choice(targets)
            target[rng.choice(tuple(target))] = copy.deepcopy(rng.choice(alternatives))
        add('multifault-' + str(i // 100 + 1), 'fixed-random-' + str(i), value)

    def counts(value):
        pending = [(value, 0)]
        total = maximum_depth = 0
        while pending:
            item, depth = pending.pop()
            total += 1
            maximum_depth = max(maximum_depth, depth)
            if type(item) is dict:
                pending.extend((child, depth + 1) for child in item.values())
            elif type(item) is list:
                pending.extend((child, depth + 1) for child in item)
        return total, maximum_depth
    minimal = {'name': 'f0', 'params': [], 'returns': [], 'effects': [],
               'entry': 'entry', 'blocks': [
                   {'id': 'entry', 'params': [], 'ops': [], 'term': {'op': 'ret', 'values': []}}]}
    value = {'schema': VALID['schema'], 'module': 'full_functions', 'functions': []}
    for i in range(1024):
        fn = copy.deepcopy(minimal)
        fn['name'] = 'f' + str(i)
        value['functions'].append(fn)
    value['exports'] = [fn['name'] for fn in value['functions']]
    add('limits', '1024-functions-and-exports', value)
    fn = copy.deepcopy(minimal)
    fn['name'] = 'extra'
    value['functions'].append(fn)
    add('limits', '1025-functions', value)

    fn = {'name': 'full', 'params': [], 'returns': [], 'effects': [],
          'entry': 'b0', 'blocks': []}
    for i in range(4096):
        term = {'op': 'jump', 'target': 'b' + str(i + 1), 'args': []} if i < 4095 else {'op': 'ret', 'values': []}
        fn['blocks'].append({'id': 'b' + str(i), 'params': [], 'ops': [], 'term': term})
    value = {'schema': VALID['schema'], 'module': 'full_blocks', 'functions': [fn]}
    add('limits', '4096-blocks', value)
    fn['blocks'].append({'id': 'extra', 'params': [], 'ops': [], 'term': {'op': 'ret', 'values': []}})
    add('limits', '4097-blocks', value)

    value = copy.deepcopy(VALID)
    fn = value['functions'][0]
    fn['blocks'][0]['ops'] = [{'op': 'opaque', 'args': [], 'out': [], 'attrs': {'payload': []}}]
    payload = fn['blocks'][0]['ops'][0]['attrs']['payload']
    payload.extend([None] * (262144 - counts(value)[0]))
    assert counts(value)[0] == 262144
    add('limits', '262144-nodes', value)
    payload.append(None)
    assert counts(value)[0] == 262145
    add('limits', '262145-nodes', value)
    attrs = fn['blocks'][0]['ops'][0]['attrs']
    nested = None
    for _ in range(56):
        nested = [nested]
    attrs['payload'] = nested
    assert counts(value)[1] == 64
    add('limits', '64-depth', value)
    attrs['payload'] = [nested]
    assert counts(value)[1] == 65
    add('limits', '65-depth', value)
    attrs['payload'] = ''
    attrs['payload'] = 'x' * ((8 << 20) - len(wire(value)))
    assert len(wire(value)) == 8 << 20
    add('limits', '8388608-byte-structure', value)

    # Full strings are retained in expected/result files. UTF-8 serialization,
    # not ASCII escaping or truncation, keeps each result below the old 16 MiB
    # file ceiling. Different groups keep the original per-owner 20 s / 10 CPU.
    for label, character in (('ascii', 'z'), ('unicode', '雪'), ('nonBMP', '𝄞')):
        value = copy.deepcopy(VALID)
        value['functions'][0]['name'] = ''
        room = (8 << 20) - len(wire(value))
        count, tail = divmod(room, len(character.encode('utf-8')))
        value['functions'][0]['name'] = character * count + 'z' * tail
        assert len(wire(value)) == 8 << 20
        add('name-boundary-' + label, '8388608-byte-original-name-' + label, value)
    for rows in groups.values():
        labels = [row['label'] for row in rows]
        assert len(labels) == len(set(labels))
    return groups

def main():
    from tools.qualify_hia_program_admission_result import (
        fixture_context, digest, save_record, source_snapshot,
        EXPECTED_FIXTURES, EXPECTED_GROUPS, PROTOCOL_OBSERVATIONS, PROTOCOL_NATIVE_CALLS)
    context = fixture_context()
    base = context['base']
    before = source_snapshot(context['expected_commit'])
    groups = build_groups()
    assert len(groups) == EXPECTED_GROUPS - 1
    assert sum(len(rows) for rows in groups.values()) == EXPECTED_FIXTURES
    inventory = []
    for group, rows in groups.items():
        target = base / 'fixtures' / ('group-' + group + '.jsonl.gz')
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as raw_out:
            with gzip.GzipFile(filename='', mode='wb', fileobj=raw_out, mtime=0) as stream:
                for row in rows:
                    stream.write(json.dumps(row, sort_keys=True, separators=(',', ':'),
                                            ensure_ascii=False).encode('utf-8') + b'\n')
        raw = target.read_bytes()
        inventory.append({
            'group': group, 'path': str(target.relative_to(base)),
            'cases': len(rows), 'bytes': len(raw), 'sha256': digest(raw),
            'members': [{k: row[k] for k in ('label', 'input_bytes', 'input_sha256',
                                           'expected_bytes', 'expected_sha256')} for row in rows]})
    after = source_snapshot(context['expected_commit'])
    assert before == after
    save_record(context, 'fixture-preparation.json', {
        'status': 'FIXTURES_ONLY_NO_NATIVE', 'source_before': before, 'source_after': after,
        'groups': inventory})
    plan = {
        'status': 'FIXED_BEFORE_NATIVE_EXECUTION', 'base_commit': before['base_commit'],
        'native_build_route': ['original build_seed', 'original compile_stage B1 seed-shared',
                              'original compile_stage B2 flat', 'B1 equals B2 bytes',
                              'original compile_stage program-admission-result'],
        'compiler_limits': {
            'wall_seconds': 20, 'cpu_seconds': 10, 'address_bytes': 256 << 20,
            'stack_bytes': 8 << 20, 'file_bytes': 16 << 20, 'descriptors': 32,
            'input_output_workspace_bytes_each': 1 << 20},
        'seed_linker_limits': {'identity_wall_seconds': 10, 'link_wall_seconds': 60,
                               'existing_cleanup_seconds': 3},
        'diagnostic_groups': [{k: row[k] for k in ('group', 'path', 'cases', 'bytes', 'sha256')}
                              for row in inventory],
        'diagnostic_calls_per_fixture': 2, 'additional_group': 'protocol-and-custody',
        'protocol_observations': PROTOCOL_OBSERVATIONS,
        'protocol_native_calls': PROTOCOL_NATIVE_CALLS,
        'protocol_plan': protocol_plan(),
        'diagnostic_supervision': {
            'wall_seconds_per_group': 20, 'existing_run_bounded_cleanup_seconds': 3,
            'cpu_seconds': 10, 'address_bytes': 256 << 20, 'stack_bytes': 8 << 20,
            'file_bytes': 16 << 20, 'descriptors': 32,
            'stdout_stderr_bytes_each': 1 << 20,
            'distinction': 'Finite group guards reuse original run_bounded. No independent per-call FFI or MCP owner is claimed.'},
        'tuple_retention': {
            'encoding': 'complete canonical UTF-8 JSON, location as ordered key/value pairs',
            'one_complete_actual_tuple_per_file': True,
            'expected_tuple_complete_in_frozen_fixture': True,
            'parent_independently_compares_full_tuple_with_frozen_fixture': True,
            'single_file_limit_increased': False, 'diagnostic_truncation': False},
        'policy': {
            'no_timeout_retries': True, 'no_budget_increase': True,
            'no_default_selector_changes': True, 'no_execute_or_adopt': True,
            'nonce_is_same_call_tag_not_transferable_proof': True,
            'native_times_are_not_performance_comparisons': True},
        'scope': {
            'component': 'primitive program structure, including function shape and explicit exports',
            'full_decode_and_Core_input_equivalence': False, 'body_or_resource_semantics': False,
            'host_large_integer_materialization': 'Separate _decode boundary, intentionally retained.',
            'wheel_qualification_inherited': False,
            'public_over_byte_guard': 'ValueError before entry; raw-ABI BYTE_LIMIT is separate'},
        'total_fixtures': sum(len(rows) for rows in groups.values()),
        'total_native_calls': 2 * EXPECTED_FIXTURES + PROTOCOL_NATIVE_CALLS,
    }
    save_record(context, 'plan.json', plan)
    print(json.dumps(plan, sort_keys=True))

if __name__ == '__main__':
    main()


"""Read existing observations and freeze a public, explicitly scoped archive.

This script does not execute any retained image, compiler, VM, or test.
The native owner's original inherited environment remains private; the
published request projection is explicitly not the original request bytes.
"""
from __future__ import annotations

import ast
import base64
import difflib
from hashlib import sha1, sha256
import io
import json
from pathlib import Path
import re
import struct
import zipfile

BASE = Path(__file__).resolve().parent
SOURCE = BASE / 'author-source'
ORIGINAL = Path('/workspace/scratch/b1359c98bba6/d2-core-edit-exit4-20261205')
OUT = BASE / 'public-evidence'
OUT.mkdir(exist_ok=True)
PRODUCTS = (
    'tools/generate_hia_nominal_build_hash.py',
    'tools/hia_core_edit_build_object.S',
    'tools/generate_hia_core_edit_templates.py',
    'examples/hia_bootstrap/core_nominal_build_hash.hepta',
    'examples/hia_bootstrap/core_edit/nominal_build_adapter.hepta',
    'examples/hia_bootstrap/source_core_edit_link.hepta',
    'tests/test_hia_core_build_refusal.py',
)


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
            'git_blob': sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()


def old_source(name):
    path = ORIGINAL / 'source' / name
    if path.is_file():
        return path.read_bytes()
    if name == 'examples/hia_bootstrap/core_nominal_build_hash.hepta':
        return (BASE / 'original-components/core_nominal_build_hash.hepta').read_bytes()
    suffix = '/cold/source/' + name
    with zipfile.ZipFile(BASE / 'original-full-15906426724.zip') as archive:
        matches = [n for n in archive.namelist() if n.endswith(suffix)]
        assert len(matches) == 1, (name, matches)
        return archive.read(matches[0])


def function_texts(raw):
    source = raw.decode()
    return {n.name: ast.get_source_segment(source, n)
            for n in ast.parse(source).body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}


def main():
    parent = json.loads((BASE / 'D3-FULL-TREE.json').read_bytes())
    parent_rows = {r['path']: r for r in parent['files']}
    assert parent['commit'] == 'c86e82fc60fc5d9676541b012d08cf9b8cfc761d'
    old, new, pins, patches = {}, {}, [], []
    for name in PRODUCTS:
        new[name] = (SOURCE / name).read_bytes()
        if name in parent_rows:
            old[name] = old_source(name)
            assert pin(old[name])['git_blob'] == parent_rows[name]['sha'], name
        else:
            old[name] = b''
        pins.append({'path': name, 'mode': '100644', 'before': pin(old[name]) if old[name] else None,
                     'after': pin(new[name])})
        patches.extend(difflib.unified_diff(old[name].decode().splitlines(True),
                                           new[name].decode().splitlines(True),
                                           fromfile='a/' + name, tofile='b/' + name))

    asm = 'tools/hia_core_edit_build_object.S'
    anchor = b' je io_failure\nsource_stat_refused:\n'
    assert old[asm].count(anchor) == 1
    assert old[asm].replace(anchor, b' je io_failure\n jmp invalid\nsource_stat_refused:\n') == new[asm]
    assert new[asm].replace(b' je io_failure\n jmp invalid\nsource_stat_refused:\n', anchor) == old[asm]
    author = 'tools/generate_hia_core_edit_templates.py'
    before_functions, after_functions = function_texts(old[author]), function_texts(new[author])
    assert all(after_functions[n] == body for n, body in before_functions.items())
    assert set(after_functions) - set(before_functions) == {'refresh_nominal_build_pin'}
    policy = 'examples/hia_bootstrap/source_core_edit_link.hepta'
    starts = [raw.index(b'fn pin_0(') for raw in (old[policy], new[policy])]
    ends = [raw.index(b'\nfn ', start + 1) for raw, start in zip((old[policy], new[policy]), starts)]
    blocks = [raw[start:end] for raw, start, end in zip((old[policy], new[policy]), starts, ends)]
    expression = rb'((?:v28|v34|v41|v48|v79|v85|v92|v99):u64 = const\(\) \{"value":)\d+(\})'
    normalized = [re.sub(expression, rb'\g<1>0\2', block) for block in blocks]
    assert normalized[0] == normalized[1]
    assert old[policy][:starts[0]] == new[policy][:starts[1]]
    assert old[policy][ends[0]:] == new[policy][ends[1]:]
    assert all(len(re.findall(expression, block)) == 8 for block in blocks)

    relation = json.loads((BASE / 'D3-AUTHOR-SOURCE-RELATION.json').read_bytes())
    assert relation['mismatches'] == [] and relation['compared_unchanged'] == 2736
    normal = json.loads((BASE / 'NORMAL-AUTHOR-READBACK.json').read_bytes())
    assert normal['normal_author_second_run_changed'] == []
    assert normal['full_template_record_matches_normal_assembler'] is True
    assert normal['policy_changed_only_eight_role0_digest_words'] is True

    members = {}
    for folder in ('controls-v1', 'native-component-v1', 'native-abi-v1'):
        for path in sorted((BASE / folder).iterdir()):
            if path.is_file() and path.name != 'owner.json.request.json':
                members[path.relative_to(BASE).as_posix()] = path.read_bytes()
    for name in ('VM-ORIGINAL-FAILURE-AND-FIX.json', 'NORMAL-AUTHOR-READBACK.json',
                 'D3-AUTHOR-SOURCE-RELATION.json', 'native_component_readback.py',
                 'COMPLETE-ORIGINAL-ARTIFACT-INVENTORY.json', 'ORIGINAL-DIAGNOSTICS-INVENTORY.json'):
        members[name] = (BASE / name).read_bytes()
    members['AUTHOR-SOURCE-CAPTURE.json'] = (ORIGINAL / 'AUTHOR-SOURCE-CAPTURE.json').read_bytes()
    members['original-step11.log'] = (ORIGINAL / 'source/original-step11.log').read_bytes()
    for path in sorted((BASE / 'original-components').iterdir()):
        if path.is_file():
            members[path.relative_to(BASE).as_posix()] = path.read_bytes()
    for name, raw in old.items():
        if raw:
            members['original-source/' + name] = raw
    for name, raw in new.items():
        members['candidate-source/' + name] = raw

    request_raw = (BASE / 'native-abi-v1/owner.json.request.json').read_bytes()
    request = json.loads(request_raw)
    assert 'env' in request
    del request['env']
    projection = {'schema': 'hepta.public-request-projection.v1',
                  'not_original_request_bytes': True, 'omitted_fields': ['env'],
                  'original_request': pin(request_raw),
                  'reason': 'Inherited environment stays in the private original; no public environment values.',
                  'projection': request}
    members['native-abi-v1/owner-request-public-projection.json'] = encoded(projection)
    owner = json.loads(members['native-abi-v1/owner.json'])
    assert owner['request_sha256'] == sha256(request_raw).hexdigest()
    assert owner['returncode'] == 0 and owner['timed_out'] is False
    assert owner['cleanup']['observed_echild'] is True
    assert owner['cleanup']['leader_reaped'] is True and owner['cleanup']['complete'] is True
    assert owner['cleanup']['remaining_direct_children'] == [] and owner['cleanup']['errors'] == []
    assert owner['qualification_seconds'] == 20 and owner['cleanup_seconds'] == 3

    calls = json.loads(members['native-abi-v1/RESULT.json'])
    assert calls['status'] == 'passed' and len(calls['calls']) == 68
    assert calls['all_component_mappings_closed'] is True
    assert calls['target_installed_gate_passed'] is False
    groups = {}
    for row in calls['calls']:
        assert type(row['returned']) is int and row['start_ns'] <= row['end_ns']
        assert row['mapping_before'] == row['mapping_after']
        assert row['mapping_before'].split()[1] in ('r-xp', 'r-xs')
        incoming = tuple(bytes.fromhex(x) for x in row['input_buffers_hex'])
        outgoing = tuple(bytes.fromhex(x) for x in row['output_buffers_hex'])
        assert len(incoming) == len(outgoing) == 3 and incoming[0] == outgoing[0]
        groups.setdefault(row['case'], {})[row['image']] = (row['returned'], incoming, outgoing)
    for label, values in groups.items():
        if label.startswith(('driver-', 'hash-')):
            assert all(v == next(iter(values.values())) for v in values.values()), label
        if label.startswith(('boundary-', 'unregistered-')):
            assert all(v[0] == 0xfffffffd and v[1] == v[2] for v in values.values()), label
    assert groups['original-semantic-refusal']['old'][0] == 0xfffffffd
    assert groups['driver-65715']['fixed'][0] == 203
    for name in ('old', 'public', 'fixed'):
        receipt = json.loads(members['native-component-v1/' + name + '.receipt.json'])
        raw_in = members['native-component-v1/' + name + '.input.bin']
        raw_out = members['native-component-v1/' + name + '.output.bin']
        image = members['native-component-v1/' + name + '.image.bin']
        assert receipt['source_sha256'] == sha256(raw_in).hexdigest()
        assert receipt['output_sha256'] == sha256(raw_out).hexdigest()
        assert receipt['produced_sha256'] == sha256(image).hexdigest()
        assert raw_out[:receipt['produced_bytes']] == image
        assert receipt['limits']['cpu_seconds'] == 10
        assert receipt['limits']['address_bytes'] == 256 << 20
        assert receipt['source_unchanged'] is True and receipt['status'] == 'returned'
    controls = json.loads(members['controls-v1/RESULT.json'])
    assert controls == {'after_exit': 0, 'before_exit': 1,
                        'scope': 'VM and source-extracted status labels; not installed release'}
    assert b'FAILED (failures=18)' in members['controls-v1/before.stderr']
    assert b'Ran 9 tests' in members['controls-v1/after.stderr'] and members['controls-v1/after.stderr'].endswith(b'OK\n')

    report = {
        'schema': 'hepta.core-build-refusal-readback.v1',
        'parent': {k: parent[k] for k in ('commit', 'tree')},
        'original_failure': {'run': 47453318091, 'job': 145460377429,
                             'log': pin(members['original-step11.log']),
                             'expected_exit': 2, 'observed_exit': 4,
                             'stdout_bytes': 0, 'stderr_bytes': 0},
        'source': pins, 'asm_one_branch_forward_inverse': True,
        'original_template_author_function_texts_unchanged': sorted(before_functions),
        'policy_only_eight_role0_digest_literals': True,
        'unchanged_author_source_files_equal_d3': 2736,
        'component_controls': {'old_two_methods_exit': 1, 'old_failure_count': 18,
                               'new_methods': 9, 'new_passed': 9, 'new_skipped': 0,
                               'actual_native_abi_calls': 68, 'original_b3_compilations': 3,
                               'actual_native_owner_echild': True},
        'normal_author': normal,
        'publication_privacy': {'original_owner_request_retained_privately': pin(request_raw),
                                'public_request_is_projection': True},
        'new_cold_or_release_qualified': False,
        'new_installed_cli_gate_passed': False,
        'scope': 'Source fix and actual component evidence; full new derivation, cold, release and installed gates remain required.'}
    members['SOURCE.patch'] = ''.join(patches).encode()
    members['READBACK.json'] = encoded(report)
    members['freeze_evidence.py'] = Path(__file__).read_bytes()
    inventory = [{'path': name, **pin(raw)} for name, raw in sorted(members.items())]
    members['INVENTORY.json'] = encoded({'schema': 'hepta.component-originals-inventory.v1', 'files': inventory})
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name, raw in sorted(members.items()):
            info = zipfile.ZipInfo(name, (2026, 12, 5, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, raw, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    wire = buffer.getvalue()
    with zipfile.ZipFile(io.BytesIO(wire)) as archive:
        assert archive.testzip() is None
        assert set(archive.namelist()) == set(members)
        assert all(archive.read(name) == raw for name, raw in members.items())
    (OUT / 'COMPONENT-ORIGINALS.zip').write_bytes(wire)
    (OUT / 'COMPONENT-ORIGINALS.zip.base64').write_bytes(base64.b64encode(wire) + b'\n')
    for name in ('READBACK.json', 'SOURCE.patch', 'INVENTORY.json'):
        (OUT / name).write_bytes(members[name])
    archive_report = {'archive': pin(wire), 'members': len(members),
                      'total_member_bytes': sum(map(len, members.values())),
                      'complete_crc_and_byte_readback': True,
                      'base64_transport': pin((OUT / 'COMPONENT-ORIGINALS.zip.base64').read_bytes()),
                      'inventory': pin(members['INVENTORY.json'])}
    (OUT / 'ARCHIVE.json').write_bytes(encoded(archive_report))
    print(json.dumps(archive_report, sort_keys=True))


if __name__ == '__main__':
    main()

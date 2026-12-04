"""Independent data-only review of the frozen F25 original-five request."""
import ast
import base64
import hashlib
import json
from pathlib import Path
import struct
import time
import zlib
import yaml

ROOT = Path(__file__).resolve().parent
ACTUAL = ROOT.parent / 'f25-cold-policy-history-v1/complete-artifact/files'


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def ident(kind, raw):
    return hashlib.sha1(kind.encode() + b' ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()


def pairs(items):
    result = {}
    for name, value in items:
        assert name not in result
        result[name] = value
    return result


def parse(raw):
    return json.loads(raw, object_pairs_hook=pairs)


def assigned(tree, name):
    return ast.literal_eval(next(n.value for n in tree.body if isinstance(n, ast.Assign)
        and any(isinstance(t, ast.Name) and t.id == name for t in n.targets)))


def trees(rows):
    nodes = {'': {}}
    for row in rows:
        parts = row['path'].split('/')
        assert all(p not in ('', '.', '..') for p in parts)
        for i in range(1, len(parts)):
            directory = '/'.join(parts[:i])
            nodes.setdefault(directory, {})
            parent = '/'.join(parts[:i - 1])
            nodes[parent][parts[i - 1]] = ('tree', directory)
        parent = '/'.join(parts[:-1])
        assert parts[-1] not in nodes[parent]
        nodes[parent][parts[-1]] = ('blob', row)
    objects, identifiers = {}, {}
    for directory in sorted(nodes, key=lambda x: x.count('/') + bool(x), reverse=True):
        entries = []
        for name, (kind, value) in nodes[directory].items():
            if kind == 'tree':
                mode, oid, key = b'40000', identifiers[value], (name + '/').encode()
            else:
                mode, oid, key = value['mode'].encode(), value['git_blob'], name.encode()
            entries.append((key, mode + b' ' + name.encode() + b'\0' + bytes.fromhex(oid)))
        raw = b''.join(body for _, body in sorted(entries))
        oid = ident('tree', raw)
        objects[oid] = raw
        identifiers[directory] = oid
    return identifiers[''], objects


def main():
    started = time.monotonic_ns()
    request_raw = (ROOT / 'REQUEST.json').read_bytes()
    request = parse(request_raw)
    assert pin(request_raw)['git_blob'] == '413793daded4a7e36ae7000157915d1139e38cf3'
    assert request['head'] == '524da27dc40a5f88911699710be27be7696259ab'
    assert request['tree'] == '298381dd3d654ec436f9527eabde6d0d75fcec6b'
    assert request['parent'] == '19770161b2589ff80457482f96f8006b3da81693'
    prepare = (ROOT / 'prepare_f25.py').read_bytes()
    driver = (ROOT / 'run_original_five.py').read_bytes()
    source = (ROOT / 'reference_run_original_five_v2.py').read_bytes()
    inputs_raw = (ROOT / 'materialization-input.json').read_bytes()
    assert pin(prepare) == request['prepare'] and pin(driver) == request['driver']
    assert pin(inputs_raw) == request['materialization_input'] and len(inputs_raw) < 1024 * 1024
    payload = parse(inputs_raw)
    assert (payload['head'], payload['tree'], payload['parent']) == (request['head'], request['tree'], request['parent'])
    assert payload['driver'].encode() == driver
    assert hashlib.sha256(driver).hexdigest() == payload['driver_sha256']
    old_ast, new_ast = ast.parse(source), ast.parse(driver)
    original_spec, new_spec = assigned(old_ast, 'SPEC'), assigned(new_ast, 'SPEC')
    assert original_spec == new_spec
    workflow_raw = (ROOT / 'reference-hia-core.yml').read_bytes()
    assert pin(workflow_raw)['git_blob'] == 'd8c89453f4f81244c5442abefa0b51c0145e7cd8'
    assert pin(workflow_raw)['sha256'] == original_spec['workflow_sha256']
    workflow = yaml.safe_load(workflow_raw)
    steps = workflow['jobs']['native']['steps']
    scripts = []
    for row in new_spec['rows']:
        item = steps[row['yaml_step_zero_based']]
        assert item['run'] == row['script']
        raw = row['script'].encode()
        assert hashlib.sha256(raw).hexdigest() == row['script_sha256']
        assert item.get('timeout-minutes') == row['step_timeout_minutes']
        scripts.append({'ci_step': row['ci_step'], **pin(raw)})
    assert [x['ci_step'] for x in scripts] == [7, 8, 9, 10, 11]
    # The whole inverse is checked as bytes, independently from the author's list.
    inverse = driver.decode()
    replacements = [
        ('hia-f25-core-package-a0c846c577cc-v1', 'hia-f23-core-package-a0c846c577cc-v2', 1),
        ('524da27dc40a5f88911699710be27be7696259ab', '9bc700ad066756e89f02071f6796804fd7fb21d9', 1),
        ('298381dd3d654ec436f9527eabde6d0d75fcec6b', '3bec677c931562458f2351f4bb98c9ef02bd0c32', 1),
        ('== 8600', '== 8599', 1), ('== 563857282', '== 563683947', 1),
        ('all_8600_source_files_unchanged', 'all_8599_source_files_unchanged', 1),
        ('hia.f25.original-native-package-five-steps', 'hia.f23.original-native-package-five-steps', 3),
    ]
    for current, original, count in replacements:
        assert inverse.count(current) == count
        inverse = inverse.replace(current, original)
    assert inverse.encode() == source
    # Python call sites and env expression are therefore unchanged, including no TMPDIR override.
    env_old = next(n for n in old_ast.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'env' for t in n.targets))
    env_new = next(n for n in new_ast.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'env' for t in n.targets))
    assert ast.dump(env_old, include_attributes=False) == ast.dump(env_new, include_attributes=False)
    assert 'TMPDIR' not in ast.unparse(env_new)
    before = parse((ACTUAL / 'source-before.json').read_bytes())
    after = parse((ACTUAL / 'source-after.json').read_bytes())
    assert len(before) == len(after) == 8600
    parent_tree, parent_objects = trees(before)
    next_tree, next_objects = trees(after)
    assert parent_tree == '2de877afbc69f2f5dd81028499aec3d63f68014c'
    assert next_tree == request['tree']
    assert sum(x['bytes'] for x in before) == 563788399
    assert sum(x['bytes'] for x in after) == 563857282
    by_before, by_after = ({x['path']: x for x in rows} for rows in (before, after))
    changed = {p for p in by_after if by_after[p] != by_before[p]}
    assert len(changed) == 4 and changed == {x['path'] for x in payload['changes']}
    packet = parse((ACTUAL / 'candidate-source-changes.json').read_bytes())
    by_change = {x['path']: x for x in packet['changed']}
    assert set(by_change) == changed
    for row in payload['changes']:
        raw = base64.b64decode(by_change[row['path']]['after_base64'], validate=True)
        assert pin(raw) == {k: by_after[row['path']][k] for k in ('bytes', 'sha256', 'git_blob')}
        assert row['sha'] == pin(raw)['git_blob'] and row['mode'] == by_after[row['path']]['mode']
    commit = (ROOT / 'f25-commit.raw').read_bytes()
    assert ident('commit', commit) == request['head']
    assert commit.startswith(('tree ' + next_tree + '\nparent ' + request['parent'] + '\n').encode())
    assert hashlib.sha256(commit).hexdigest() == payload['commit_raw_sha256']
    expected = {('tree', oid): raw for oid, raw in next_objects.items() if oid not in parent_objects}
    expected['commit', request['head']] = commit
    pack = base64.b64decode(payload['pack_base64'], validate=True)
    assert hashlib.sha256(pack).hexdigest() == payload['pack_sha256']
    assert pack[:4] == b'PACK' and hashlib.sha1(pack[:-20]).digest() == pack[-20:]
    version, count = struct.unpack_from('>II', pack, 4)
    assert version == 2 and count == len(expected) == 8
    cursor, found = 12, {}
    for _ in range(count):
        first = pack[cursor]; cursor += 1
        kind = {1: 'commit', 2: 'tree'}[(first >> 4) & 7]
        size, shift, v = first & 15, 4, first
        while v & 128:
            v = pack[cursor]; cursor += 1
            size |= (v & 127) << shift; shift += 7
        decoder = zlib.decompressobj()
        remaining = pack[cursor:-20]
        raw = decoder.decompress(remaining)
        assert decoder.eof and len(raw) == size
        cursor += len(remaining) - len(decoder.unused_data)
        key = kind, ident(kind, raw)
        assert key not in found
        found[key] = raw
    assert cursor == len(pack) - 20 and found == expected
    assert request['prepare_command'] == ['/usr/bin/python3', '-I', '-B', '-c', prepare.decode()]
    assert request['prepare_timeout_seconds'] == 180 and request['original_five_timeout_seconds'] == 3600
    assert request['original_cold_qualification_seconds'] == 180 and request['original_cold_cleanup_seconds'] == 3
    assert request['original_cold_observer_outer_seconds'] == 756
    assert request['tmpdir_override_added'] is False and request['delete_any_previous_tmp_directory'] is False
    result = {'schema': 'hepta.f25-original-five.independent-data-audit.v1', 'passed': True,
        'request': pin(request_raw), 'prepare': pin(prepare), 'driver': pin(driver), 'materialization': pin(inputs_raw),
        'canonical_commit': request['head'], 'canonical_commit_raw': pin(commit), 'source_tree': next_tree,
        'source_files': 8600, 'source_bytes': 563857282, 'source_changed_paths': sorted(changed),
        'four_actual_source_after_blobs_full_bytes_bound': True, 'pack': pin(pack),
        'packed_objects': [{'kind': kind, 'git_object': oid, **pin(raw)} for (kind, oid), raw in sorted(found.items())],
        'seven_complete_trees_one_complete_commit': True, 'all_five_scripts_full_bytes_equal_to_original_yaml': True,
        'scripts': scripts, 'whole_driver_inverse_returns_original_bytes': True, 'environment_ast_identical': True,
        'original_cold_qualification_cleanup_outer_seconds': [180, 3, 756], 'original_five_outer_seconds': 3600,
        'tmpdir_override_added': False, 'native_started': False, 'prepare_started': False,
        'artifact_code_executed': False, 'elapsed_ns': time.monotonic_ns() - started}
    raw = (json.dumps(result, indent=2, sort_keys=True) + '\n').encode()
    with (ROOT / 'independent-packet-review.json').open('xb') as stream: stream.write(raw)
    print(json.dumps({'passed': True, 'result': pin(raw), 'native_started': False}, sort_keys=True))


if __name__ == '__main__':
    main()

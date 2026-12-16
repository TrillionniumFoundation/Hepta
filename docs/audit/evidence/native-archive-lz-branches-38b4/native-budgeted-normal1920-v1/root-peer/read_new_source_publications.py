from pathlib import Path
import hashlib
import json
import time
from check_public_sources import git_blob, merkle

ROOT = Path(__file__).resolve().parent


def physical(path):
    s = path.stat()
    return (s.st_dev, s.st_ino, s.st_mode, s.st_size, s.st_mtime_ns, s.st_ctime_ns)


def check(input_path, local_root, source, parent, parent_root, expected_added, expected_modified):
    start = time.monotonic_ns()
    before = physical(input_path)
    raw = input_path.read_bytes()
    data = json.loads(raw)
    commit = json.loads(data['commit']['content'])
    current = json.loads(data['tree']['content'])
    old = json.loads(data['parent_tree']['content'])
    assert commit['sha'] == source
    assert [x['sha'] for x in commit['parents']] == [parent]
    current_merkle = merkle(current, commit['tree']['sha'])
    previous_merkle = merkle(old, parent_root)
    a = {x['path']: x for x in old['tree'] if x['type'] != 'tree'}
    b = {x['path']: x for x in current['tree'] if x['type'] != 'tree'}
    assert set(a) <= set(b)
    added = set(b) - set(a)
    def identity(row):
        return row['type'], row['mode'], row['sha'], row.get('size')
    modified = {n for n in a if identity(a[n]) != identity(b[n])}
    assert len(added) == expected_added and len(modified) == expected_modified
    assert added | modified == set(data['files'])
    files = {}
    local_inputs = {}
    for name, item in data['files'].items():
        body = item['content'].encode()
        assert len(body) == b[name]['size']
        assert git_blob(body) == b[name]['sha'] == item['sha']
        local = local_root / name
        local_inputs[name] = physical(local)
        assert local.read_bytes() == body
        files[name] = {'bytes': len(body), 'git_blob': item['sha'],
                       'sha256': hashlib.sha256(body).hexdigest(),
                       'public_body_equals_local': True}
    if 'ref' in data:
        ref = json.loads(data['ref']['content'])
        assert ref['object']['sha'] == source
    for name, pin in local_inputs.items():
        path = local_root / name
        assert physical(path) == pin
        assert path.read_bytes() == data['files'][name]['content'].encode()
    assert physical(input_path) == before and input_path.read_bytes() == raw
    return {
        'schema': 'hepta.root.public-source-publication-readback.v1',
        'passed': True, 'source': source, 'parent': parent,
        'tree': current_merkle, 'parent_tree': previous_merkle,
        'added_count': len(added), 'modified_count': len(modified),
        'other_parent_leaves_unchanged': len(a) - len(modified),
        'all_changed_public_file_bodies': files,
        'input_bytes': len(raw), 'input_sha256': hashlib.sha256(raw).hexdigest(),
        'inputs_unchanged': True, 'elapsed_ns': time.monotonic_ns() - start,
        'scope': ['Complete recursive inventories and every subtree independently recomputed.',
                  'Every changed public source body fully compared with its tree and local bytes.',
                  'No program or compiler executed; this is source publication verification.',
                  'Unchanged repository leaves were compared as Git objects, not reread in full.']}


def main():
    jobs = [
        ('REGISTRATION_ROOT_REVIEW.json', ROOT / 'REGISTRATION_PUBLIC_INPUTS.json',
         Path('/tmp/hia-unified-native-core-pipeline-001/source'),
         '5cb6a81861295e3a7072ead12993a7e5093e3cf5',
         '4baafe0ca4af8f35816bc4b7953c3f4b3a46d023',
         'aa431237e698f5bd20270096bcd0d4677a78af1d', 7, 5),
        ('COLD_HYBRID32_ROOT_READBACK.json',
         Path('/tmp/hia-cold-raw-selector-001/PUBLIC_SOURCE_V2_READBACK.json'),
         Path('/tmp/hia-cold-raw-selector-001/source'),
         '348cd48063ce2b4e7821aec167b6555a6275ebbb',
         '6e7274226fea288fc7fb8c61856fe2c52d8d60fa',
         'b03cb9a31cbec96a78fca33711f4a5fc93abd8c8', 2, 4)]
    for output, *args in jobs:
        result = check(*args)
        (ROOT / output).write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
        print(json.dumps({k: v for k, v in result.items()
                          if k != 'all_changed_public_file_bodies'}))


if __name__ == '__main__':
    main()

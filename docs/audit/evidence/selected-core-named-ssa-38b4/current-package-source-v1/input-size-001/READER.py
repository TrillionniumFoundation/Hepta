"""Read fixed Git/source data and bound the complete current package history."""
import argparse
import base64
from hashlib import sha1, sha256
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parent
BARE = Path('/dev/shm/hia-package-source-relation-38b4.git')
OLD = 'd869ec9e0b24d858e50cf1d133604bcb1210e50b'
OLD_TREE = '5cfd3f02d3c156686bb3c5ccee9283a1eaa1cefc'
MAX_FILE = 64 << 20


def digest(kind, raw):
    return sha1(kind.encode() + b' ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()


def git(*args):
    return subprocess.check_output(['git', '-C', str(BARE), *args])


def merkle(entries):
    root = {}
    for name, row in entries.items():
        node = root
        for part in name.split('/')[:-1]:
            node = node.setdefault(part, {})
        node[name.split('/')[-1]] = (row['mode'], row['blob'])
    def visit(node):
        encoded = []
        for name, value in node.items():
            directory = type(value) is dict
            mode, blob = ('40000', visit(value)) if directory else value
            order = (name + '/' if directory else name).encode()
            encoded.append((order, mode.encode() + b' ' + name.encode() + b'\0' + bytes.fromhex(blob)))
        return digest('tree', b''.join(raw for _, raw in sorted(encoded)))
    return visit(root)


def old_index():
    rows = {}
    for item in git('ls-tree', '-lrz', '--full-tree', OLD).split(b'\0'):
        if not item:
            continue
        fields, name = item.split(b'\t', 1)
        mode, kind, blob, size = fields.decode().split()
        assert kind == 'blob' and mode in ('100644', '100755')
        rows[name.decode()] = {'mode': mode, 'kind': kind, 'blob': blob, 'bytes': int(size)}
    assert len(rows) == 10492 and merkle(rows) == OLD_TREE
    raw = git('cat-file', 'commit', OLD)
    assert digest('commit', raw) == OLD and raw.splitlines()[0] == ('tree ' + OLD_TREE).encode()
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--index', type=Path, required=True)
    parser.add_argument('--input-commit')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    before = args.index.read_bytes()
    value = json.loads(before)
    current = {}
    entries = value['entries']
    if isinstance(entries, dict):
        entries = [dict(row, path=name) for name, row in entries.items()]
    for row in entries:
        name = row['path']
        assert name not in current and row['type'] == 'blob' and row['mode'] in ('100644', '100755')
        assert row['size'] <= MAX_FILE
        current[name] = {'mode': row['mode'], 'kind': row['type'], 'blob': row['sha']}
    assert len(current) == value['files'] and merkle(current) == value['tree']
    assert sum(row['size'] for row in entries) == value['bytes']
    own = ('tools/hia_build_profile_package_relation.py', 'tools/hia_build_profile_current_package.py',
           'tools/generate_hia_build_profile_current_package.py', 'tests/test_hia_build_profile_current_package.py')
    for name in own:
        assert digest('blob', (ROOT / 'merge-source' / name).read_bytes()) == current[name]['blob']
    generated = {'tests/fixtures/hia_build_profile_current_package_v1.json',
                 'tests/fixtures/hia_build_profile_current_package_history_v1.json.gz'}
    assert not generated.intersection(current)
    previous = old_index()
    changed = sorted(name for name in previous.keys() & current.keys()
                     if {key: previous[name][key] for key in ('mode', 'kind', 'blob')} != current[name])
    removed = sorted(previous.keys() - current.keys())
    added = sorted(current.keys() - previous.keys())
    buffers, original_rows = {}, {}
    for name in sorted(set(changed) | set(removed)):
        raw = git('cat-file', 'blob', previous[name]['blob'])
        assert len(raw) == previous[name]['bytes'] <= MAX_FILE
        assert digest('blob', raw) == previous[name]['blob']
        identity = {'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
                    'git_blob': previous[name]['blob']}
        original_rows[name] = identity
        buffers[name] = {'base64': base64.b64encode(raw).decode('ascii'), **identity}
    raw_commit = b''
    if args.input_commit:
        raw_commit = git('cat-file', 'commit', args.input_commit)
        assert digest('commit', raw_commit) == args.input_commit
        assert raw_commit.splitlines()[0] == ('tree ' + value['tree']).encode()
        assert len(raw_commit) <= 1 << 20
    current_git = {'head': args.input_commit or '0' * 40, 'tree': value['tree'],
                   'commit_base64': base64.b64encode(raw_commit).decode('ascii'), 'entries': current}
    encoded = (json.dumps({'schema': 'hepta.hia.build-profile-current-package.v1.history',
                           'current_git': current_git, 'prior_buffers': buffers},
                          sort_keys=True, indent=2) + '\n').encode()
    fixed_bytes = len(encoded) - len(current_git['commit_base64'])
    maximum_commit_base64 = 4 * (((1 << 20) + 2) // 3)
    assert fixed_bytes + maximum_commit_base64 <= MAX_FILE
    assert args.index.read_bytes() == before
    report = {'schema': 'hepta.current-package.complete-input-payload-size.v1',
              'status': 'EXACT_PAYLOAD_SIZE' if args.input_commit else 'COMPLETE_DATA_SIZE_WITH_COMMIT_BOUND',
              'input_index_file': {'bytes': len(before), 'sha256': sha256(before).hexdigest(),
                                   'git_blob': digest('blob', before)},
              'input_tree': value['tree'], 'input_files': value['files'], 'input_bytes': value['bytes'],
              'actual_input_commit': args.input_commit,
              'raw_commit_bytes': len(raw_commit) if args.input_commit else None,
              'old_head': OLD, 'old_tree': OLD_TREE,
              'changed': changed, 'removed': removed, 'added': added,
              'counts': {'changed': len(changed), 'removed': len(removed), 'added': len(added)},
              'original_endpoint_records': original_rows,
              'original_endpoint_bytes': sum(row['bytes'] for row in original_rows.values()),
              'base64_endpoint_characters': sum(len(row['base64']) for row in buffers.values()),
              'complete_canonical_payload_without_commit_base64_bytes': fixed_bytes,
              'actual_complete_payload_bytes': len(encoded) if args.input_commit else None,
              'maximum_allowed_commit_raw_bytes': 1 << 20,
              'payload_max_including_any_allowed_commit': fixed_bytes + maximum_commit_base64,
              'original_payload_cap': MAX_FILE, 'cap_unchanged': True,
              'all_prior_blob_bytes_read_and_hashed': True,
              'current_source_physical_custody_qualified': False,
              'native_vm_or_worker_execution': False}
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
    print(json.dumps({k: report[k] for k in ('status', 'input_tree', 'input_files', 'counts',
        'original_endpoint_bytes', 'complete_canonical_payload_without_commit_base64_bytes',
        'actual_complete_payload_bytes', 'payload_max_including_any_allowed_commit', 'original_payload_cap')}))


if __name__ == '__main__':
    main()

"""Restore exact already-public Git objects after a read-only fetch timeout.

This script transports source data only. It does not run any project module,
test, compiler, native image, VM, installer or target. Missing source bytes must
match the complete previously verified public tree; there is no fallback pin.
"""
from pathlib import Path
import base64
import hashlib
import json
import os
import subprocess
import time

ROOT = Path(__file__).resolve().parent
REPO = ROOT / 'checkout'
EXPECTED_COMMIT = '35a4c65b8c289c7aa2c401bc9ea324f8aabc035e'
EXPECTED_TREE = 'adba3b0e172a6b12c9c5f42dbaa80ca6821a4c40'
SOURCE = Path('/tmp/hia-current-core-native-profile-001/checkout')


def object_hash(kind, raw):
    return hashlib.sha1(kind.encode() + b' ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()


def git(arguments, raw=b''):
    env = dict(os.environ)
    for key in ('GIT_DIR', 'GIT_WORK_TREE', 'GIT_OBJECT_DIRECTORY',
                'GIT_ALTERNATE_OBJECT_DIRECTORIES', 'GIT_INDEX_FILE'):
        env.pop(key, None)
    p = subprocess.run(['git', '-C', str(REPO), *arguments], input=raw,
                       capture_output=True, timeout=30, env=env)
    if p.returncode:
        raise ValueError('Git data operation refused: ' + repr(arguments) + ': '
                         + p.stderr.decode('utf-8', 'replace'))
    return p.stdout


def make_trees(rows):
    root = {}
    for row in rows:
        parts = row['path'].split('/')
        assert parts and all(part not in ('', '.', '..', '.git') for part in parts)
        node = root
        for part in parts[:-1]:
            node = node.setdefault(part, {})
            assert type(node) is dict
        assert parts[-1] not in node and row['mode'] in ('100644', '100755')
        node[parts[-1]] = (row['mode'], row['sha'])
    trees = {}

    def encode(node):
        raw = b''
        for name, value in sorted(node.items(), key=lambda item:
                                 (item[0] + ('/' if type(item[1]) is dict else '')).encode()):
            mode, sha = ('40000', encode(value)) if type(value) is dict else value
            raw += mode.encode() + b' ' + name.encode() + b'\0' + bytes.fromhex(sha)
        sha = object_hash('tree', raw)
        trees[sha] = raw
        return sha

    return encode(root), trees


def main():
    report = {'schema': 'hepta.audit.exact-current-core-package-git-restoration.v1',
              'source_commit': EXPECTED_COMMIT, 'source_tree': EXPECTED_TREE,
              'source_transport_only': True, 'native_or_data_controls_executed': False,
              'status': 'FAIL', 'restored_objects': []}
    started = time.monotonic_ns()
    try:
        index_raw = (ROOT / 'PUBLIC_INPUT_TREE.json').read_bytes()
        index = json.loads(index_raw)
        assert (index['head'], index['tree']) == (EXPECTED_COMMIT, EXPECTED_TREE)
        rows = index['entries']
        assert len(rows) == 11433 and sum(row['size'] for row in rows) == 725845911
        tree, trees = make_trees(rows)
        assert tree == EXPECTED_TREE
        record = json.loads((ROOT / 'SOURCE_COMMIT_RECONSTRUCTION.json').read_bytes())
        commit = record['reconstruction']['raw'].encode('utf-8')
        assert object_hash('commit', commit) == EXPECTED_COMMIT
        assert commit.startswith(('tree ' + EXPECTED_TREE + '\n').encode())
        requests = list(dict.fromkeys([*(row['sha'] for row in rows), *trees, EXPECTED_COMMIT]))
        status = git(['cat-file', '--batch-check'], ('\n'.join(requests) + '\n').encode()).decode().splitlines()
        assert len(status) == len(requests)
        missing = set()
        for sha, line in zip(requests, status, strict=True):
            fields = line.split()
            assert fields[0] == sha
            if fields[1:] == ['missing']:
                missing.add(sha)
            else:
                assert len(fields) == 3 and fields[1] in ('blob', 'tree', 'commit')
        report['objects_already_available'] = len(requests) - len(missing)
        sources = {}
        for row in rows:
            if row['sha'] not in missing:
                continue
            path = ROOT / 'source' / row['path']
            if path.is_file():
                raw = path.read_bytes()
                origin = 'complete-public-candidate-source'
            elif row['path'] in ('docs/HIA_NATIVE_SOURCE_AUTHORITY.json',
                                 'docs/HIA_COLD_NATIVE_SOURCE_FILES.json'):
                path = SOURCE / row['path']
                raw = path.read_bytes()
                origin = 'prior-actual-catalog-output-with-complete-public-byte-readback'
            else:
                path = ROOT / 'public-runtime' / (row['path'] + '.base64')
                raw = base64.b64decode(path.read_bytes().strip(), validate=True)
                origin = 'fixed-common-source-public-base64'
            assert len(raw) == row['size'] and object_hash('blob', raw) == row['sha'], row['path']
            sources[row['sha']] = ('blob', raw)
            report['restored_objects'].append({'type': 'blob', 'path': row['path'],
                'git_object': row['sha'], 'bytes': len(raw),
                'sha256': hashlib.sha256(raw).hexdigest(), 'transport_origin': origin})
        for sha, raw in trees.items():
            if sha in missing:
                sources[sha] = ('tree', raw)
                report['restored_objects'].append({'type': 'tree', 'git_object': sha, 'bytes': len(raw)})
        if EXPECTED_COMMIT in missing:
            sources[EXPECTED_COMMIT] = ('commit', commit)
            report['restored_objects'].append({'type': 'commit', 'git_object': EXPECTED_COMMIT,
                                               'bytes': len(commit), 'complete_hash_verified': True})
        assert set(sources) == missing
        # All missing complete inputs are checked before the first Git write.
        for sha, (kind, raw) in sources.items():
            assert git(['hash-object', '-w', '-t', kind, '--stdin'], raw).decode().strip() == sha
            assert git(['cat-file', kind, sha]) == raw
        assert git(['cat-file', 'commit', EXPECTED_COMMIT]) == commit
        physical_index = git(['ls-tree', '-r', '-l', '-z', EXPECTED_COMMIT])
        observed = []
        for member in physical_index.split(b'\0'):
            if not member:
                continue
            prefix, path = member.split(b'\t', 1)
            mode, kind, sha, size = prefix.decode().split()
            assert kind == 'blob'
            observed.append({'path': path.decode(), 'mode': mode, 'sha': sha, 'size': int(size)})
        observed.sort(key=lambda row: row['path'])
        assert observed == sorted(rows, key=lambda row: row['path'])
        actual_index = {'head': EXPECTED_COMMIT, 'tree': EXPECTED_TREE, 'entries': observed}
        (ROOT / 'INPUT_TREE.json').write_text(json.dumps(actual_index, indent=2, sort_keys=True) + '\n')
        report.update(status='PASS', complete_git_index_equal=True,
                      reconstructed_root_tree_hash=tree, files=len(rows),
                      source_bytes=sum(row['size'] for row in rows))
    except BaseException as error:
        report['first_error'] = {'type': type(error).__name__, 'message': str(error)}
        raise
    finally:
        report['wall_ns'] = time.monotonic_ns() - started
        (ROOT / 'GIT_DATA_RESTORATION.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
        print(json.dumps(report, sort_keys=True))


if __name__ == '__main__':
    main()

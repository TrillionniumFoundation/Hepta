"""Compute the exact additive Git tree for the fixed word-store proof record."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parent
PREFIX = 'docs/audit/evidence/selfhost-emit-word64-formal-38b4/v1/'
PARENT = '574999215deed3d82f443867ae2c92f00e2c7346'
BASE_TREE = '519d04c1fb5a3446b7310031f0e642283a6b86b6'


def git(kind, data):
    return hashlib.sha1(kind.encode() + b' ' + str(len(data)).encode() + b'\0' + data).hexdigest()


def tree_hash(rows):
    root = {}
    for row in rows:
        directory = root
        parts = row['path'].split('/')
        for part in parts[:-1]:
            directory = directory.setdefault(part, {})
        assert parts[-1] not in directory
        directory[parts[-1]] = (row['mode'], row['sha'])

    def visit(directory):
        packed = b''
        for name in sorted(directory, key=lambda key: key.encode() + (b'/' if isinstance(directory[key], dict) else b'')):
            item = directory[name]
            mode, sha = ('40000', visit(item)) if isinstance(item, dict) else item
            packed += mode.encode() + b' ' + name.encode() + b'\0' + bytes.fromhex(sha)
        return git('tree', packed)

    return visit(root)


def main():
    base = json.loads(json.loads((ROOT / 'PUBLIC_BASE_TREE_RAW.json').read_bytes())['raw'])
    assert not base['truncated']
    old = [row for row in base['tree'] if row['type'] != 'tree']
    assert len(old) == 2557 and tree_hash(old) == BASE_TREE
    names = set()
    for pattern in ('*.py', '*.diff', '*.md', 'PUBLIC_SOURCE_ORIGINALS.json',
                    'PUBLIC_RUNTIME_ORIGINALS.json', 'PUBLIC_CANDIDATE_COMMIT.json',
                    'NORMAL_PACKAGE_LOCATOR.json', 'SOURCE_BINDING.json', 'source/formal/*.lean',
                    'inputs/*/tools/*.py', 'inputs/*/examples/hia_bootstrap/*.hepta',
                    'root38-peer/*.json', 'root38-peer/*.py', 'root38-peer/proof38-root-attempt001/*',
                    'checkpoint001/MANIFEST.json', 'checkpoint001/READBACK.json',
                    'checkpoint001/PARTS.json', 'checkpoint001/*.b64'):
        names.update(path.relative_to(ROOT).as_posix() for path in ROOT.glob(pattern) if path.is_file())
    for folder in sorted((ROOT / 'attempts').iterdir()):
        result = json.loads((folder / 'RESULT.json').read_bytes())
        for name in ('RESULT.json', 'OWNER.json', 'stdout.txt', 'stderr.txt', 'CHECKER_BEFORE.json',
                     'CHECKER_AFTER.json', 'WORK_INPUTS_BEFORE.json', 'WORK_INPUTS_AFTER.json',
                     'checked-source/' + result['module'] + '.lean'):
            names.add((folder / name).relative_to(ROOT).as_posix())
    rows = []
    for name in sorted(names):
        body = (ROOT / name).read_bytes()
        body.decode('utf-8')
        rows.append({'path': name, 'public_path': PREFIX + name, 'bytes': len(body),
                     'sha256': hashlib.sha256(body).hexdigest(), 'git_blob': git('blob', body)})
    added = [{'path': row['public_path'], 'type': 'blob', 'mode': '100644',
              'sha': row['git_blob'], 'size': row['bytes']} for row in rows]
    assert not {row['path'] for row in old} & {row['path'] for row in added}
    whole = old + added
    plan = {'repository': 'TrillionniumFoundation/Hepta',
            'branch': 'audit/hia-release-entry-parent-source-evidence-38b4-v1',
            'parent': PARENT, 'base_tree': BASE_TREE, 'prefix': PREFIX, 'files': rows,
            'expected_tree': tree_hash(whole), 'expected_files': len(whole),
            'expected_bytes': sum(row['size'] for row in whole),
            'old_leaves_all_unchanged': True, 'old_files': len(old)}
    (ROOT / 'PUBLICATION_PLAN.json').write_text(json.dumps(plan, indent=2) + '\n')
    (ROOT / 'EXPECTED_PUBLIC_TREE.json').write_text(json.dumps({'tree': whole, 'root': plan['expected_tree']}, indent=2) + '\n')
    print(json.dumps({key: value for key, value in plan.items() if key != 'files'}, indent=2))
    print(json.dumps({'new_paths': len(rows), 'unique_blobs': len({row['git_blob'] for row in rows}),
                      'new_logical_bytes': sum(row['bytes'] for row in rows)}))


if __name__ == '__main__':
    main()

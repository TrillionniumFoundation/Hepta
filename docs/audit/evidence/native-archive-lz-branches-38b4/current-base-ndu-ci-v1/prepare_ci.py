"""Prepare fixed CI root locators without executing the NDU constructor."""
from pathlib import Path
import ast
from copy import deepcopy
import difflib
import hashlib
import json
import stat

HERE = Path(__file__).resolve().parent
LOCAL = HERE.parent / 'current-base-ndu-001'
ROOT_RECEIPT = HERE.parent / 'preseed-current-source-peer-001/root-transport-locators.json'
CI_ROOT = '/home/runner/work/_temp/hia-current-base-ndu-38b4-v1'

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def encoded(value):
    return (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()

def functions(raw):
    lines = raw.decode().splitlines(True)
    return {n.name: ''.join(lines[n.lineno-1:n.end_lineno]).encode()
            for n in ast.parse(raw).body if isinstance(n, ast.FunctionDef)}

def main():
    old_raw = ROOT_RECEIPT.read_bytes()
    assert pin(old_raw)['git_blob'] == '43cebd0d3efb6346f407a67969516b68ac15695d'
    old = json.loads(old_raw)
    assert encoded(old) == old_raw
    changed = deepcopy(old)
    rows = []
    for original, row in zip(old['bootstrap'], changed['bootstrap'], strict=True):
        path = Path(original['path'])
        info = path.lstat()
        assert stat.S_ISREG(info.st_mode) and not path.is_symlink() and info.st_nlink == 1
        raw = path.read_bytes()
        assert stat.S_IMODE(info.st_mode) == 0o500
        assert {k: pin(raw)[k] for k in ('bytes', 'sha256')} == {k: original[k] for k in ('bytes', 'sha256')}
        row['path'] = CI_ROOT + '/roots/' + row['name']
        rows.append({'name': row['name'], 'path': row['path'], 'local_path': str(path),
                     'mode': 0o500, **pin(raw)})
    assert len(rows) == 7
    inverse = deepcopy(changed)
    for original, row in zip(old['bootstrap'], inverse['bootstrap'], strict=True):
        row['path'] = original['path']
    assert inverse == old and encoded(inverse) == old_raw
    ci_raw = encoded(changed)
    original = (LOCAL / 'source/tools/build_hia_current_base_ndu.py').read_bytes()
    assert pin(original)['git_blob'] == 'cb4eac150620f6ba299863cd2fc6dd0a8add62ac'
    old_line = b'ROOT_RECEIPT = {"bytes": 2241, "sha256": "7a114ff03f1538c330a919a9be0287e28e70f882e2891d7d90635d4b7c6c78e0"}\n'
    new_line = ('ROOT_RECEIPT = ' + json.dumps({k: pin(ci_raw)[k] for k in ('bytes', 'sha256')}) + '\n').encode()
    assert original.count(old_line) == 1
    current = original.replace(old_line, new_line, 1)
    assert current.replace(new_line, old_line, 1) == original and functions(current) == functions(original)
    ast.parse(current)
    target = HERE / 'source/tools/build_hia_current_base_ndu.py'
    target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    files = {
        target: current,
        HERE / 'root-transport-locators.json': ci_raw,
        HERE / 'ROOTS.json': encoded(rows),
        HERE / 'CI_SOURCE.diff': ''.join(difflib.unified_diff(original.decode().splitlines(True), current.decode().splitlines(True),
                        fromfile='local-locator-source.py', tofile='fixed-ci-locator-source.py')).encode(),
    }
    for path, raw in files.items():
        with path.open('xb') as f:
            f.write(raw)
        path.chmod(0o600)
        assert path.read_bytes() == raw
    report = {
        'schema': 'hepta.current-base-ndu.ci-root-locators.v1', 'status': 'STATIC_CI_LOCATORS_BOUND_SOURCE_HEAD_UNBOUND',
        'ci_root': CI_ROOT, 'source_base': '1c220c2be4a640d2861fea48610cb55d8998d1d3',
        'source_head': None, 'source_tree': None,
        'local_constructor': pin(original), 'ci_constructor': pin(current),
        'local_receipt': pin(old_raw), 'ci_receipt': pin(ci_raw), 'roots': rows,
        'source_only_change': 'ROOT_RECEIPT literal', 'all_functions_full_bytes_equal': True,
        'receipt_only_changes': 'Seven exact absolute path strings; all other bytes/fields inverse-exact',
        'full_receipt_inverse_exact': True, 'original_seven_roots_bytes_and_modes_equal': True,
        'native_calls': 0, 'activated': False,
    }
    raw = encoded(report)
    (HERE / 'CI_REVIEW.json').write_bytes(raw)
    (HERE / 'CI_REVIEW.json').chmod(0o600)
    print(json.dumps({'ci_constructor': pin(current), 'ci_receipt': pin(ci_raw), 'review': pin(raw),
                      'roots': [{k: r[k] for k in ('name', 'bytes', 'git_blob')} for r in rows]}, sort_keys=True))

if __name__ == '__main__':
    main()

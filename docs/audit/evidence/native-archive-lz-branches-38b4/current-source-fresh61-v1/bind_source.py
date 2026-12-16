"""Bind the unbound fresh61 observer after Root provides the actual source HEAD.

Read-only Git/source inspection. This script never invokes the observer or any
project/native component and never writes inside the selected source checkout.
"""
from pathlib import Path
import argparse
import ast
import gzip
import hashlib
import json
import os
import re
import stat
import subprocess

HERE = Path(__file__).resolve().parent

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def stamp(st):
    return [st.st_dev, st.st_ino, st.st_mode, st.st_nlink, st.st_uid, st.st_gid,
            st.st_size, st.st_mtime_ns, st.st_ctime_ns]

def read(path):
    st = path.lstat()
    assert stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and not path.is_symlink()
    raw = path.read_bytes()
    assert stamp(st) == stamp(path.lstat())
    return raw, stamp(st)

def assignments(raw):
    result = {}
    for n in ast.parse(raw).body:
        if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name):
            try:
                result[n.targets[0].id] = ast.literal_eval(n.value)
            except (TypeError, ValueError):
                pass
    return result

def functions(raw):
    lines = raw.decode().splitlines(True)
    return {n.name: ''.join(lines[n.lineno-1:n.end_lineno]).encode()
            for n in ast.parse(raw).body if isinstance(n, ast.FunctionDef)}

def save(name, raw):
    with (HERE / name).open('xb') as f:
        f.write(raw)
    (HERE / name).chmod(0o600)
    assert (HERE / name).read_bytes() == raw
    return {'path': name, **pin(raw)}

def encoded(value):
    return (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--head', required=True)
    args = parser.parse_args()
    source = args.source.resolve(strict=True)
    assert re.fullmatch('[0-9a-f]{40}', args.head)
    assert not HERE.is_relative_to(source) and not source.is_relative_to(HERE)
    assert not any((HERE / name).exists() for name in ('INPUTS.json', 'observe_fresh61.py',
                  'BOUND_REVIEW.json', 'BOUND_SOURCE.json.gz', 'attempt001', 'attempt001-tmp'))
    env = {'PATH': '/usr/bin:/bin', 'LANG': 'C', 'LC_ALL': 'C',
           'GIT_NO_LAZY_FETCH': '1', 'GIT_OPTIONAL_LOCKS': '0', 'GIT_TERMINAL_PROMPT': '0',
           'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': '/dev/null'}
    def git(*argv):
        child = subprocess.run(['/usr/bin/git', '--no-replace-objects', '-C', str(source), *argv],
                               env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
        assert child.returncode == 0, child.stderr
        return child.stdout
    head = git('rev-parse', 'HEAD').decode().strip()
    assert head == args.head
    tree = git('rev-parse', 'HEAD^{tree}').decode().strip()
    assert not git('status', '--porcelain=v1', '--untracked-files=all')
    assert not git('ls-files', '--others', '-z')
    original, _ = read(HERE / 'observe_normal61.original.py')
    unbound, _ = read(HERE / 'observe_fresh61.unbound.py')
    assert pin(original)['git_blob'] == 'f665e5917a66792980fd34953da0cb08631f77ba'
    assert pin(unbound)['git_blob'] == '24e8777b0d3987afa98a5f5bb71d68974d880e8f'
    constants = assignments(unbound)
    assert constants['CONFIG_PIN'] is None
    template_raw, _ = read(HERE / 'INPUTS.template.json')
    assert pin(template_raw)['git_blob'] == '979a0af76857bc5966564f430c7355ada0a2a75c'
    cfg = json.loads(template_raw)
    assert cfg['original_observer'] == pin(original)
    rows, source_pin_map = [], {}
    for entry in git('ls-tree', '-r', '-z', '--full-tree', head).split(b'\0'):
        if not entry:
            continue
        meta, name = entry.split(b'\t', 1)
        mode, kind, expected = meta.decode().split()
        relative = name.decode()
        assert kind == 'blob' and mode in ('100644', '100755')
        rel = Path(relative)
        assert not rel.is_absolute() and '..' not in rel.parts
        raw, identity = read(source / rel)
        assert pin(raw)['git_blob'] == expected
        assert stat.S_IMODE(identity[2]) == (0o644 if mode == '100644' else 0o755)
        row = {'path': relative, 'git_mode': mode, **pin(raw), 'physical': identity}
        rows.append(row)
        source_pin_map[relative] = pin(raw)
    rows.sort(key=lambda row: row['path'])
    assert len(source_pin_map) == len(rows)
    for name, expected in constants['EXPECTED_SEED_SOURCES'].items():
        assert {k: source_pin_map[name][k] for k in ('bytes', 'sha256')} == expected
    receipt_raw, receipt_stamp = read(Path(cfg['root_receipt']['path']))
    assert pin(receipt_raw) == {k: cfg['root_receipt'][k] for k in pin(b'')}
    receipt = json.loads(receipt_raw)
    assert [{k: row[k] for k in ('name', 'bytes', 'sha256')} for row in receipt['bootstrap']] == constants['ROOT_ROWS']
    roots = []
    for row in receipt['bootstrap']:
        raw, identity = read(Path(row['path']))
        assert {k: pin(raw)[k] for k in ('bytes', 'sha256')} == {k: row[k] for k in ('bytes', 'sha256')}
        assert stat.S_IMODE(identity[2]) == 0o500
        roots.append({'name': row['name'], 'path': row['path'], **pin(raw), 'physical': identity})
    authority_raw, _ = read(source / 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json')
    authority = json.loads(authority_raw)
    assert set(authority) == {'schema', 'paths'} and authority['paths'] == sorted(set(authority['paths']))
    assert set(authority['paths']) <= set(source_pin_map)
    author_names = ['tools/hia_native_cold_preseed.py', 'tools/hia_cold_owner_source_root.py',
                    'tools/generate_hia_cold_replay_owner.py', 'tools/hia_cold_replay_owner_syscalls.S',
                    'tools/generate_hia_cold_qualification_driver.py']
    authors = {name: source_pin_map[name] for name in author_names}
    preseed_source, _ = read(source / author_names[0])
    owner_source, _ = read(source / author_names[1])
    owner_constants = assignments(owner_source)
    assert (len(preseed_source), hashlib.sha256(preseed_source).hexdigest()) == owner_constants['CURRENT_PRESEED_PIN']
    preseed_ast = ast.parse(preseed_source)
    builder = next(node for node in preseed_ast.body if isinstance(node, ast.ClassDef) and node.name == 'Builder')
    invoke = next(node for node in builder.body if isinstance(node, ast.FunctionDef) and node.name == 'invoke')
    assert ast.literal_eval(invoke.args.defaults[-1]) == 30
    cfg.update(source=str(source), head=head, tree=tree, source_count=len(rows),
               source_bytes=sum(row['bytes'] for row in rows),
               authority={**pin(authority_raw), 'paths': len(authority['paths'])}, source_authors=authors)
    assert git('rev-parse', 'HEAD').decode().strip() == head
    assert git('rev-parse', 'HEAD^{tree}').decode().strip() == tree
    assert not git('status', '--porcelain=v1', '--untracked-files=all') and not git('ls-files', '--others', '-z')
    for row in rows:
        assert stamp((source / row['path']).lstat()) == row['physical']
    config_raw = encoded(cfg)
    config_pin = pin(config_raw)
    marker = b'CONFIG_PIN = None\n'
    assert unbound.count(marker) == 1
    bound_marker = ('CONFIG_PIN = ' + repr(config_pin) + '\n').encode()
    bound = unbound.replace(marker, bound_marker, 1)
    assert bound.replace(bound_marker, marker, 1) == unbound
    assert functions(bound) == functions(unbound)
    ast.parse(bound)
    config_result = save('INPUTS.json', config_raw)
    observer_result = save('observe_fresh61.py', bound)
    mapping = save('BOUND_SOURCE.json.gz', gzip.compress(encoded(rows), mtime=0))
    result = save('BOUND_REVIEW.json', encoded({
        'schema': 'hepta.current-fresh61.actual-source-bind.v1', 'status': 'BOUND_NOT_EXECUTED',
        'source_head': head, 'source_tree': tree, 'source_files': len(rows), 'source_bytes': cfg['source_bytes'],
        'complete_source_git_blob_mode_and_physical_readback': True, 'source_mapping': mapping,
        'unbound_observer': pin(unbound), 'bound_observer': observer_result, 'configuration': config_result,
        'only_observer_change': 'CONFIG_PIN literal', 'all_observer_function_bytes_equal': True,
        'original_owner': constants['PREPARATION_OWNER_PIN'], 'original_scope': cfg['normal_scope'],
        'all_16_original_source_roles_exact': True, 'original_7_historical_roots': roots,
        'root_receipt': {**cfg['root_receipt'], 'physical': receipt_stamp},
        'authority': cfg['authority'], 'source_authors': authors,
        'native_calls': 0, 'normal11_executed': False, 'installed_entry_executed': False,
        'prior_qualification_transferred': False}))
    print(json.dumps({'result': result, 'source_head': head, 'source_tree': tree,
                      'configuration': config_result, 'observer': observer_result,
                      'source_files': len(rows), 'source_bytes': cfg['source_bytes']}, sort_keys=True))

if __name__ == '__main__':
    main()

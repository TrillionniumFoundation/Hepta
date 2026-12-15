"""Bind current package source bytes to an unchanged complete Git history.

This author reads Git objects and source data only. It performs no compilation,
VM, native product, installation, historical program or workflow execution.
Its fixed input commit precedes the two generated data files and contains the
selector's single PROFILE_PIN=None template slot.
"""
from __future__ import annotations

import argparse
import ast
import base64
import gzip
import io
from pathlib import Path
import re
import stat
import subprocess

from tools import hia_build_profile_current_package as current

data, retained = current.data, current.retained


def git_bytes(repository, *arguments):
    value = subprocess.run(['git', '-C', str(repository), *arguments],
                           stdin=subprocess.DEVNULL, capture_output=True, timeout=60)
    if value.returncode != 0:
        raise ValueError('fixed source Git data read failed: ' + value.stderr.decode('utf-8', 'replace'))
    return value.stdout


def git_record(repository, head):
    current.require(re.fullmatch('[0-9a-f]{40}', head) is not None,
                    'a complete fixed input commit is required')
    commit = git_bytes(repository, 'cat-file', 'commit', head)
    tree_line = commit.split(b'\n', 1)[0]
    current.require(tree_line.startswith(b'tree '), 'complete source commit tree header differs')
    tree = tree_line[5:].decode('ascii')
    entries = {}
    for item in git_bytes(repository, 'ls-tree', '-rz', '--full-tree', head).split(b'\0'):
        if not item:
            continue
        fields, name = item.split(b'\t', 1)
        mode, kind, blob = fields.decode('ascii').split()
        name = name.decode('utf-8')
        current.require(name not in entries, 'Git source index duplicates a member')
        entries[name] = {'mode': mode, 'kind': kind, 'blob': blob}
    record = {'head': head, 'tree': tree, 'entries': entries,
              'commit_base64': base64.b64encode(commit).decode('ascii')}
    current._index(record)
    return record


def _gzip(raw):
    stream = io.BytesIO()
    with gzip.GzipFile(filename='', mode='wb', compresslevel=9, fileobj=stream, mtime=0) as out:
        out.write(raw)
    return stream.getvalue()


def initial_support(caller_raw, inventory_raw):
    """Parse the same explicit initial declaration from two immutable inputs."""
    nodes = [node for node in ast.parse(caller_raw).body if isinstance(node, ast.Assign)
             and any(isinstance(target, ast.Name) and target.id == 'SDIST_SUPPORT_FILES'
                     for target in node.targets)]
    current.require(len(nodes) >= 2 and isinstance(nodes[0].value, ast.Tuple),
                    'complete initial source support tuple declaration differs')
    names = []
    for item in nodes[0].value.elts:
        if isinstance(item, ast.Starred) and isinstance(item.value, ast.Name):
            names.extend(current.lineage.literal_inventory(inventory_raw, item.value.id))
        else:
            current.require(isinstance(item, ast.Constant) and type(item.value) is str,
                            'initial source support contains an executable member')
            names.append(current.lineage.relative(item.value))
    current.require(ast.dump(nodes[1].value, include_attributes=False)
                    == ast.dump(ast.parse('tuple(dict.fromkeys(SDIST_SUPPORT_FILES))', mode='eval').body,
                                include_attributes=False),
                    'initial source support changed its exact duplicate normalization')
    return tuple(dict.fromkeys(names))


def outputs(root, repository, head, *, check):
    root = Path(root).absolute()
    captured = retained.Capture(root)
    record = git_record(repository, head)
    index = current._index(record)
    current.require(not set(current.GENERATED).intersection(index),
                    'profile input commit already contains its generated output files')
    source = captured.take(current.SELF)
    template = current.reader_template(source)
    current.require(data.pin(template)['git_blob'] == index[current.SELF]['git_blob'],
                    'selector does not have its exact frozen source input template')
    for name, row in index.items():
        raw = captured.take(name)
        comparison = template if name == current.SELF else raw
        current.require(data.pin(comparison)['git_blob'] == row['git_blob']
                        and stat.S_IMODE(captured.files[root / name][1][2])
                            == (0o755 if row['mode'] == '100755' else 0o644),
                        'actual source differs from the complete fixed Git input: ' + name)
    previous, _ = data.retained_history(captured.take(retained.HISTORY))
    old_commit = git_bytes(repository, 'cat-file', 'commit', data.RETAINED_BASE_HEAD)
    data.checked_commit(old_commit, data.RETAINED_BASE_HEAD, data.RETAINED_BASE_TREE)
    domain = data.endpoint_domain(previous, index)
    buffers = {}
    for name in sorted(set(domain['changed']) | set(domain['removed'])):
        raw = git_bytes(repository, 'cat-file', 'blob', previous[name]['git_blob'])
        identity = data.pin(raw)
        current.require(identity['git_blob'] == previous[name]['git_blob'],
                        'complete original Git endpoint differs: ' + name)
        buffers[name] = {'base64': base64.b64encode(raw).decode('ascii'), **identity}
    payload = current.canonical({'schema': current.SCHEMA + '.history',
                                 'current_git': record, 'prior_buffers': buffers})
    current.require(len(payload) <= data.MAX_FILE, 'complete source history exceeds original 64 MiB bound')
    if check:
        packed = captured.take(current.HISTORY)
        current.require(retained._inflate(packed, current.pin(payload)) == payload,
                        'stored source history differs from complete Git inputs')
    else:
        current.require(not (root / current.PROFILE).exists() and not (root / current.HISTORY).exists(),
                        'new profile outputs already exist; use --check for an existing profile')
        packed = _gzip(payload)
    current.require(len(packed) <= data.MAX_FILE, 'compressed source history exceeds original file bound')
    names = retained.manifest_names(captured.take(retained.MANIFEST))
    inventory = current.lineage.literal_inventory(captured.take(retained.INVENTORY), 'SOURCE_FILES')
    current.require(all(names.count(name) == inventory.count(name) == 1 for name in current.SUPPORT),
                    'current package support must be registered exactly once')
    current.require(set(names) <= set(index) | set(current.GENERATED),
                    'current manifest includes another unbound generated member')
    initial = initial_support(captured.take('tests/test_hia_agent_installed_resources.py'),
                              captured.take(retained.INVENTORY))
    value = {'schema': current.SCHEMA, 'status': current.STATUS,
             'qualification': current.QUALIFICATION, 'reader_template': current.pin(template),
             'history': {'compressed': current.pin(packed), 'raw': current.pin(payload)},
             'source_input': {k: record[k] for k in ('head', 'tree')},
             'source_base': {'head': data.RETAINED_BASE_HEAD, 'tree': data.RETAINED_BASE_TREE},
             'support': {name: current.pin(captured.take(name)) for name in current.SUPPORT
                         if name not in (current.SELF, *current.GENERATED)},
             'registration': {name: current.pin(captured.take(name)) for name in retained.REGISTRATION},
             'initial_support': list(initial),
             'native_authority': current.pin(captured.take(current.native.AUTHORITY)),
             'cold_source_files': current.pin(captured.take(current.native.COLD_FILES))}
    profile = current.canonical(value)
    bound = current.bind_reader(template, profile)
    captured.verify()
    return {current.SELF: bound, current.PROFILE: profile, current.HISTORY: packed}, {
        'schema': current.SCHEMA + '.author', 'source_input': value['source_input'],
        'source_base': value['source_base'], 'full_source_counts': {k: len(v) for k, v in domain.items()},
        'input_files': len(index), 'prior_endpoint_bytes': sum(row['bytes'] for row in buffers.values()),
        'qualification': dict(current.QUALIFICATION), 'native_vm_or_worker_execution': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--object-repository', type=Path, required=True)
    parser.add_argument('--input-commit', required=True)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    result, report = outputs(args.root, args.object_repository, args.input_commit, check=args.check)
    for name, raw in result.items():
        path = args.root / name
        if args.check:
            current.require(path.read_bytes() == raw, 'current package generated output differs: ' + name)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(0o644)
    report['outputs'] = {name: current.pin(raw) for name, raw in result.items()}
    report['check_only'] = args.check
    print(current.canonical(report).decode('ascii'), end='')


if __name__ == '__main__':
    main()

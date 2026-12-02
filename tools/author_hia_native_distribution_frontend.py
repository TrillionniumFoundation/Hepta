"""Observe normal source authoring of all five native frontend input roles.

This development observer executes the current author modules and compares
their complete outputs with the committed HIA sources. It does not execute a
native HIA product and does not grant cold or distribution qualification.
"""
from __future__ import annotations

import argparse
from hashlib import sha1, sha256
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import time
import traceback


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--expected-head', required=True)
    parser.add_argument('--expected-tree', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    source, output = args.source, args.output
    if not (sys.flags.isolated == 1 and sys.dont_write_bytecode
            and sys.flags.optimize == 0):
        raise ValueError('run this development observer with isolated Python -I -B and no optimization')
    for path in (source, output):
        if not path.is_absolute() or path.anchor != '/' or '..' in path.parts:
            raise ValueError('observer paths must be absolute without parent traversal')
        for parent in path.parents:
            if not stat.S_ISDIR(parent.lstat().st_mode):
                raise ValueError('observer path has a non-directory or symlink ancestor: ' + str(parent))
    if not stat.S_ISDIR(source.lstat().st_mode):
        raise ValueError('source must be a physical directory')
    if output.exists() or output.is_symlink() or output.is_relative_to(source) or source.is_relative_to(output):
        raise ValueError('author output must be new and separate from source')
    if source != Path(__file__).absolute().parents[1]:
        raise ValueError('run this observer from the requested current source checkout')
    if not all(re.fullmatch('[0-9a-f]{40}', value)
               for value in (args.expected_head, args.expected_tree)):
        raise ValueError('an exact source commit and tree are required')
    # -B prevents writes but still permits reading old .pyc files. A new empty
    # cache namespace, established before the first repository import, forces
    # normal imports to compile the physical source bytes inspected below.
    output.mkdir(mode=0o700, exist_ok=False)
    cache = output / 'empty-python-cache'
    cache.mkdir(mode=0o700, exist_ok=False)
    if cache.lstat().st_uid != os.getuid() or any(cache.iterdir()):
        raise ValueError('the private import cache is not newly empty')
    sys.pycache_prefix = str(cache)
    sys.path.insert(0, str(source))
    from tools.construct_hia_native_distribution_frontend import (
        Capture, DIRECT_ROLES, SOURCE_PREFIX, create, git_identity, json_bytes,
        need, pin, relative,
    )
    identity = git_identity(source)
    need(identity == {'head': args.expected_head, 'tree': args.expected_tree,
                      'tracked_status': ''}, 'current source identity differs')
    capture = Capture()
    tree_raw = subprocess.check_output(
        ['/usr/bin/git', '--no-replace-objects', '-C', str(source),
         'ls-tree', '-r', '-z', '--full-tree', args.expected_head], timeout=30)
    tree = {}
    for row in tree_raw.split(b'\0'):
        if row:
            metadata, name = row.split(b'\t', 1)
            mode, kind, object_id = metadata.decode('ascii').split()
            tree[name.decode('utf-8')] = (mode, kind, object_id)
    inputs = {}

    def read_source(name):
        need(relative(name), 'author input path escapes source')
        raw = capture.read(source / name)
        need(name in tree and tree[name][0] in ('100644', '100755')
             and tree[name][1] == 'blob', 'author input is not a committed regular file: ' + name)
        object_id = sha1(b'blob ' + str(len(raw)).encode('ascii') + b'\0' + raw).hexdigest()
        need(object_id == tree[name][2], 'physical author input differs from the Git object: ' + name)
        inputs[name] = {**pin(raw), 'git_blob': object_id}
        return raw

    expected_names = {SOURCE_PREFIX + role + '.hepta' for role in DIRECT_ROLES}
    expected = {name: read_source(name) for name in sorted(expected_names)}
    read_source(str(Path(__file__).absolute().relative_to(source)))
    report = {'schema': 'hepta.hia.native-distribution-current-authoring.v1',
              'passed': False, 'source': str(source), 'source_before': identity,
              'source_after': None, 'normal_source_imports': False,
              'native_executed': False, 'whole_cold_qualified': False,
              'whole_native_distribution_qualified': False,
              'scope': 'development authoring and complete checked-in source comparison',
              'outputs': {}, 'author_inputs': inputs, 'capture': capture.rows,
              'import_environment': {'isolated': sys.flags.isolated,
                                     'dont_write_bytecode': sys.dont_write_bytecode,
                                     'optimize': sys.flags.optimize,
                                     'new_empty_pycache_prefix': str(cache)},
              'git_tree_listing': pin(tree_raw)}
    started = time.monotonic_ns()
    try:
        from tools import generate_hia_native_distribution_entry as entry
        from tools import generate_hia_subprocess_wheel as wheel
        for module in (entry, wheel):
            need(Path(module.__file__).absolute() == source / 'tools' / (module.__name__.split('.')[-1] + '.py'),
                 'a normal author import resolved outside the current source')
            read_source(str(Path(module.__file__).absolute().relative_to(source)))
        for name in entry.INPUT_PINS:
            read_source(name)
        read_source(wheel.original.ADAPTER_PATH)
        generated, layout = entry.outputs(source)
        wheel_outputs = wheel.outputs()
        need(not set(generated).intersection(wheel_outputs), 'frontend authors duplicate an output role')
        generated.update(wheel_outputs)
        need(set(generated) == expected_names, 'frontend authors omitted or added a role')
        report['entry_layout'] = layout
        mismatches = []
        for name, raw in sorted(generated.items()):
            create(output / name, raw)
            equal = raw == expected[name]
            report['outputs'][name] = {**pin(raw), 'checked_in_bytes_equal': equal}
            if not equal:
                mismatches.append(name)
        # Bind every normally imported repository module to its actual Git blob.
        # This catches physical edits hidden with assume-unchanged as well as an
        # import from another checkout. Standard-library modules are not inputs
        # from this repository and remain ordinary development host assumptions.
        for name, module in sorted(tuple(sys.modules.items())):
            if name == 'tools' or name == 'hepta' or name.startswith(('tools.', 'hepta.')):
                filename = getattr(module, '__file__', None)
                if filename is None:
                    continue
                path = Path(filename).absolute()
                need(path.is_relative_to(source), 'repository import escaped current source: ' + name)
                read_source(str(path.relative_to(source)))
        report['normal_source_imports'] = True
        report['source_after'] = git_identity(source)
        need(report['source_after'] == identity, 'source changed during current authoring')
        capture.verify()
        need(sys.pycache_prefix == str(cache) and not any(cache.iterdir()),
             'private import cache changed during source authoring')
        need(not mismatches, 'current author differs from checked-in HIA: ' + ', '.join(mismatches))
        need(layout['binding_order'] == list(entry.FRONTEND_INPUTS)
             and type(layout['offsets']['entry_pins']) is int,
             'actual entry layout omitted the nine-input pin table')
        report['passed'] = True
    except BaseException:
        report['error'] = traceback.format_exc()
        raise
    finally:
        report['wall_elapsed_ns'] = time.monotonic_ns() - started
        create(output / 'report.json', json_bytes(report), 0o600)
    print('CURRENT_NATIVE_FRONTEND_AUTHORING_PASS', len(report['outputs']),
          sha256((output / 'report.json').read_bytes()).hexdigest(), flush=True)


if __name__ == '__main__':
    main()

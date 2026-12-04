"""Construct the current Worker encoder for an explicit native-vs-Rust CI test.

This development observer reuses the original seven-root constructor. It emits
one component, never a cold report or an installed/release qualification. The
actual Rust owner remains the independent oracle in the consuming CI test.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from hashlib import sha1, sha256
from importlib.machinery import PathFinder
from importlib.util import module_from_spec, spec_from_file_location
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory
import traceback


ROOT = Path(__file__).absolute().parents[1]
SELF = 'tools/build_hia_worker_prepare_component.py'
NATIVE_INPUTS = tuple('examples/hia_bootstrap/' + name + '.hepta' for name in (
    'worker_prepare', 'seed_word_backend', 'seed_backend_filter_packer',
    'native_filter_packer'))
OBSERVER_INPUTS = (
    SELF, 'tools/hia_native_cold_preseed.py',
    'tools/construct_hia_native_distribution_frontend.py',
    'tools/export_hia_native_cold_bootstrap.py',
    'tools/qualify_hia_selfhost_cli.py',
)
SUPPORT_MODULES = (
    'tools.construct_hia_native_distribution_frontend',
    'tools.export_hia_native_cold_bootstrap', 'tools.qualify_hia_selfhost_cli',
)
_PRIVATE_CACHE = None


class GitSourceLoader:
    """Execute the admitted Git buffer, never a later path or cache read."""
    def __init__(self, path, raw):
        self.path, self.raw = Path(path), bytes(raw)
        self.executed = False

    def create_module(self, spec):
        return None

    def exec_module(self, module):
        code = compile(self.raw, str(self.path), 'exec', flags=0,
                       dont_inherit=True, optimize=0)
        exec(code, module.__dict__)
        self.executed = True


def git_support_modules(expected):
    """Bootstrap only Git observation before the checked helpers can execute."""
    environment = {key: value for key, value in os.environ.items()
                   if not key.startswith(('GIT_', 'PYTHON'))}
    environment.update(GIT_NO_LAZY_FETCH='1', GIT_TERMINAL_PROMPT='0',
                       GIT_OPTIONAL_LOCKS='0', LC_ALL='C')

    def git(*words):
        run = subprocess.run(['/usr/bin/git', '--no-replace-objects', '-C', str(ROOT), *words],
                             capture_output=True, env=environment, timeout=30)
        if run.returncode:
            raise ValueError('component Git bootstrap observation failed: ' + run.stderr.decode(errors='replace'))
        return run.stdout

    identity = {'head': git('rev-parse', 'HEAD').decode().strip(),
                'tree': git('rev-parse', 'HEAD^{tree}').decode().strip(),
                'tracked_status': git('status', '--porcelain=v1', '--untracked-files=no').decode()}
    if identity != expected:
        raise ValueError('actual source HEAD/tree/clean state differs')
    admitted = {}
    for name in SUPPORT_MODULES:
        relative = name.replace('.', '/') + '.py'
        row = git('ls-tree', '-r', '-z', '--full-tree', expected['head'], '--', relative)
        parts = row.rstrip(b'\0').split(b'\t')
        if len(parts) != 2 or parts[1] != relative.encode():
            raise ValueError('component support is not one exact committed source: ' + name)
        fields = parts[0].decode().split()
        if (len(fields) != 3 or fields[0] not in ('100644', '100755')
                or fields[1] != 'blob' or re.fullmatch('[0-9a-f]{40}', fields[2]) is None):
            raise ValueError('component support Git mode/object differs: ' + name)
        raw = git('cat-file', 'blob', fields[2])
        if sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest() != fields[2]:
            raise ValueError('component support Git blob bytes differ: ' + name)
        loader = GitSourceLoader(ROOT / relative, raw)
        module = module_from_spec(spec_from_file_location(name, loader.path, loader=loader))
        sys.modules[name] = module
        loader.exec_module(module)
        setattr(sys.modules['tools'], name.rsplit('.', 1)[1], module)
        admitted[name] = {'source': relative, 'git_blob': fields[2], 'loader': loader}
    return admitted


def source_import_guard(*, before_imports=False):
    """-B prevents writes, not reads: admit only a new empty private cache."""
    if (not sys.flags.isolated or not sys.dont_write_bytecode or _PRIVATE_CACHE is None
            or sys.pycache_prefix != str(_PRIVATE_CACHE)):
        raise ValueError('component construction requires the isolated private-cache CLI')
    info = _PRIVATE_CACHE.lstat()
    if (not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid()
            or stat.S_IMODE(info.st_mode) != 0o700 or list(_PRIVATE_CACHE.iterdir())):
        raise ValueError('component source import cache is not private and empty')
    for name in SUPPORT_MODULES:
        module = sys.modules.get(name)
        if before_imports:
            if module is not None:
                raise ValueError('component support was imported before source isolation: ' + name)
        elif (module is None or Path(module.__file__).absolute() != ROOT / (name.replace('.', '/') + '.py')
              or not isinstance(module.__loader__, GitSourceLoader) or not module.__loader__.executed):
            raise ValueError('component support is not the selected source module: ' + name)


@contextmanager
def isolated_source_imports():
    """Use the original namespace scope with only this checkout on its path."""
    global _PRIVATE_CACHE
    if 'tools' in sys.modules:
        raise ValueError('component tools namespace was preloaded')
    spec = PathFinder.find_spec('tools', [str(ROOT)])
    if (spec is None or spec.origin is not None
            or list(spec.submodule_search_locations or ()) != [str(ROOT / 'tools')]):
        raise ValueError('component requires its original tools namespace')
    # An existing adjacent timestamp-valid pyc is never eligible: the prefix
    # starts empty, is private to this process, and bytecode writes stay off.
    prior = sys.pycache_prefix
    with TemporaryDirectory(prefix='hia-worker-component-pycache-') as directory:
        _PRIVATE_CACHE = Path(directory)
        sys.pycache_prefix = directory
        sys.dont_write_bytecode = True
        sys.modules['tools'] = module_from_spec(spec)
        try:
            yield
        finally:
            sys.pycache_prefix = prior
            _PRIVATE_CACHE = None


def admit_roots(receipt, expected_sha256, capture):
    from tools.construct_hia_native_distribution_frontend import ORIGINAL_ROOT_PINS, ROOT_NAMES
    from tools.export_hia_native_cold_bootstrap import need, unique

    need(type(expected_sha256) is str and re.fullmatch('[0-9a-f]{64}', expected_sha256),
         'invalid original-root receipt SHA-256')
    raw = capture.read(receipt)
    need(sha256(raw).hexdigest() == expected_sha256, 'original-root receipt identity differs')
    document = unique(raw)
    need(type(document) is dict and document.get('schema') == 'hepta.hia.native-cold-bootstrap-inputs.v1'
         and document.get('historical_qualification_reused') is False,
         'original-root receipt scope differs')
    rows = document.get('bootstrap')
    need(type(rows) is list and all(type(row) is dict for row in rows)
         and [row.get('name') for row in rows] == list(ROOT_NAMES),
         'complete original seven-root order/domain required')
    for row in rows:
        name = row['name']
        need({key: row.get(key) for key in ('bytes', 'sha256')} == ORIGINAL_ROOT_PINS[name]
             and type(row.get('path')) is str,
             'original native root identity differs: ' + name)
        capture.read(Path(row['path']), ORIGINAL_ROOT_PINS[name])
    return raw, document


def readback_calls(builder, capture):
    from tools.export_hia_native_cold_bootstrap import need

    rows = builder.record['invocations']
    need(len(rows) == 16, 'original sixteen native construction calls differ')
    for number, row in enumerate(rows):
        need(row['returncode'] == 0 and row['stderr']['bytes'] == 0
             and row['stdout']['bytes'] > 0,
             'native construction invocation failed')
        prefix = builder.calls / ('%03d-' % number + row['label'])
        for suffix, field in (('stdin', 'input'), ('stdout', 'stdout'), ('stderr', 'stderr')):
            capture.read(prefix.with_suffix('.' + suffix + '.bin'), row[field])
        capture.read(Path(row['executable']), row['executable_pin'])


def build(output, root_receipt, root_receipt_sha256, expected_head, expected_tree):
    source_import_guard(before_imports=True)
    if sys.flags.optimize != 0 or any(type(value) is not str or re.fullmatch('[0-9a-f]{40}', value) is None
                                     for value in (expected_head, expected_tree)):
        raise ValueError('component requires unoptimized Python and exact Git identities')
    expected = {'head': expected_head, 'tree': expected_tree, 'tracked_status': ''}
    compiled = git_support_modules(expected)
    from tools.construct_hia_native_distribution_frontend import create, json_bytes, load_actual_preseed
    from tools.export_hia_native_cold_bootstrap import Capture, Source, git_identity, need, physical, pin
    from tools.qualify_hia_selfhost_cli import inspect_executable

    source_import_guard()
    need(sys.flags.optimize == 0, 'original native construction assertions must be enabled')
    for value in (expected_head, expected_tree):
        need(type(value) is str and re.fullmatch('[0-9a-f]{40}', value), 'invalid exact Git identity')
    source = physical(ROOT, directory=True)
    output, receipt = Path(output).absolute(), Path(root_receipt).absolute()
    physical(output.parent, directory=True)
    need(not output.exists() and not output.is_symlink(), 'component output already exists')
    need(not output.is_relative_to(source) and not source.is_relative_to(output)
         and not receipt.is_relative_to(output), 'component output overlaps an input')
    need(git_identity(source) == expected, 'actual source HEAD/tree/clean state differs')
    capture = Capture()
    current = Source(source, expected_head, capture)
    for name in (*OBSERVER_INPUTS, *NATIVE_INPUTS):
        current.read(name)
    for row in compiled.values():
        need(current.read(row['source']) == row['loader'].raw,
             'executed observer buffer differs from the physical committed source: ' + row['source'])
    original_raw, original = admit_roots(receipt, root_receipt_sha256, capture)
    module = load_actual_preseed(source, capture)
    output.mkdir(mode=0o700)
    compiled_pins = {}
    for name, row in compiled.items():
        raw = row['loader'].raw
        snapshot = output / 'compiled-observer-sources' / row['source']
        create(snapshot, raw)
        capture.read(snapshot, pin(raw))
        compiled_pins[name] = {'source': row['source'], 'git_blob': row['git_blob'],
                               **pin(raw), 'snapshot': str(snapshot),
                               'compile_flags': 0, 'dont_inherit': True, 'optimize': 0}
    frozen_receipt = output / 'original-roots.json'
    create(frozen_receipt, original_raw)
    capture.read(frozen_receipt, pin(original_raw))

    class ComponentBuilder(module.Builder):
        def source_bytes(self, role):
            name = 'examples/hia_bootstrap/' + role + '.hepta'
            need(name in NATIVE_INPUTS, 'unexpected Worker component source: ' + name)
            raw = current.read(name)
            self.record['sources'][name] = pin(raw)
            return raw

        def invoke(self, label, executable, raw, arguments=(), timeout=30):
            capture.read(Path(executable))
            result = super().invoke(label, executable, raw, arguments, timeout)
            capture.read(Path(executable))
            return result

    builder = ComponentBuilder(source, output / 'construction', frozen_receipt)
    builder.record.update(
        schema='hepta.hia.worker-prepare-component-construction.v1',
        component_only=True, original_root_count=7, source_identity=expected,
        rust_differential_executed=False,
    )
    builder.save()
    try:
        # All machine bytes come from original native seeds or freshly derived
        # word/backend/packer images. No current target compiler is accepted.
        flat = builder.flat('worker_prepare', 'word')
        packer = builder.tool('native_filter_packer', 'v1')
        image = builder.framed(packer, 'worker-prepare-native-pack', b'HIAFLT01', [flat])
        inspection = inspect_executable(image)
        executable = builder.publish('hia-worker-prepare', image)
        capture.read(executable, pin(image))
        need(set(builder.record['sources']) == set(NATIVE_INPUTS), 'component source closure differs')
        for row in builder.record['initial_roots']:
            capture.read(Path(row['path']), {key: row[key] for key in ('bytes', 'sha256')})
        readback_calls(builder, capture)
        capture.verify()
        need(git_identity(source) == expected, 'exact source identity changed during construction')
        builder.record.update(passed=True, source_inputs_preserved=True,
                              original_call_bytes_read_back=True, executable=inspection)
        builder.save()
        construction = capture.read(builder.output / 'report.json')
        source_import_guard()
        result = {
            'schema': 'hepta.hia.worker-prepare-component.v1', 'passed': True,
            'component_only': True, 'whole_cold_qualified': False,
            'source_import_guard': {'isolated_python': True, 'bytecode_writes_disabled': True,
                                   'private_cache_prefix': str(_PRIVATE_CACHE),
                                   'cache_empty_before_and_after': True,
                                   'no_support_module_preloaded': True,
                                   'current_source_module_origins': list(SUPPORT_MODULES)},
            'whole_native_delivery_qualified': False, 'production_activated': False,
            'target_or_successor_compiler_used': False,
            'historical_qualification_reused': False,
            'rust_differential_executed': False,
            'source_identity': expected, 'component_source_inputs': current.inputs,
            'compiled_observer_buffers': compiled_pins,
            'original_root_receipt': {'path': str(receipt), **pin(original_raw)},
            'original_roots': original['bootstrap'],
            'executable': {'path': str(executable), **pin(image), 'inspection': inspection},
            'construction_report': {'path': str(builder.output / 'report.json'), **pin(construction)},
            'native_invocations': len(builder.record['invocations']),
            'captured_inputs': capture.rows,
            'consumer': {'environment': 'HIA_TEST_WORKER_PREPARE_EXE',
                         'test': 'native_admission_errors_match_the_original_rust_owner'},
        }
        capture.verify()
        create(output / 'component.json', json_bytes(result))
        return executable
    except BaseException:
        builder.record.update(passed=False, error=traceback.format_exc())
        builder.save()
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--root-receipt', required=True, type=Path)
    parser.add_argument('--root-receipt-sha256', required=True)
    parser.add_argument('--expected-head', required=True)
    parser.add_argument('--expected-tree', required=True)
    args = parser.parse_args()
    print(build(args.output, args.root_receipt, args.root_receipt_sha256,
                args.expected_head, args.expected_tree))


if __name__ == '__main__':
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(ROOT))
    with isolated_source_imports():
        main()

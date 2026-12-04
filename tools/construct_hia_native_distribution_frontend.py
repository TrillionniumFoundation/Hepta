"""Derive the two native frontend products from the existing seven seed roots.

This is a development construction and export observer.  The delivered runtime
is the HIA coordinator and its HIA subprocess companion; PEP does not execute
this observer.  Each product is rebuilt in a second independent directory using
the seven original seed executables.  The bootstrap's eighth executable remains
an input, never an additional trust root or a redefined bootstrap publication.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import re
import stat
import struct
import subprocess
import sys
import time
import traceback

ROOT_NAMES = (
    'hia-seed-assembly', 'hia-seed-projector', 'hia-seed-backend',
    'hia-seed-filter-pack', 'hia-cold-qualification-driver',
    'hia-independent-subprocess', 'hia-cold-process-owner',
)
ORIGINAL_ROOT_PINS = {
    "hia-cold-process-owner": {
        "bytes": 169691,
        "sha256": "c1afe45376530e8a59b40164b85ee54a129d158fccf33fc45d0f7f91818d49c6"
    },
    "hia-cold-qualification-driver": {
        "bytes": 515477,
        "sha256": "a741e4a0bc27f7f5bd4820080913f80a999957e4fa51b49df1655c26977693de"
    },
    "hia-independent-subprocess": {
        "bytes": 155730,
        "sha256": "85d1e1a6b05351a4bc35ec210b69fa86d32ea7f63dfb629c477d93af606ee99b"
    },
    "hia-seed-assembly": {
        "bytes": 2253647,
        "sha256": "671a968198e651e79e87a17a1ca3cf2fddcfaaf37572666479b9057ff670968c"
    },
    "hia-seed-backend": {
        "bytes": 150975,
        "sha256": "d7d02d3dcd889c18e95645857df2b36871319ed11734df2ab4d9a8f42a1b66fb"
    },
    "hia-seed-filter-pack": {
        "bytes": 14373,
        "sha256": "bd9f7c5d09a044737c549f860a581bb44e9d5e007fd9dd1ce15524cafff918f0"
    },
    "hia-seed-projector": {
        "bytes": 418284,
        "sha256": "bded06c364aa15811da6f3d005b31e06342df6261705db636692d73f41e37369"
    }
}
BOOTSTRAP_NAMES = (*ROOT_NAMES, 'hia-cold-build')
PRODUCT_NAMES = ('hia-native-distribution', 'hia-subprocess-wheel')
PRESEED_PIN = (13455, '542021d6abccaf5cdaaec7bbadaf765ec016dc8f1b0ebadd53dc24f8af84015c')
COLD_SHA_PRESEED_PIN = (13654, '739eee2f8017e2a4e4f22df0a5646648d84fbdc2dbc000b2e62c14e850204fdd')
COLD_SHA_PRESEED_INVERSE = ((b'    "cold-sha": "seed_cold_sha_backend",\n', b''), (b'        # Preserve the complete original independent construction as a control.\n        original_fast = self.flat("cold_sha256_nonalias_rolling", "cold-endian-shift")\n        fast = self.flat("cold_sha256_nonalias_rolling", "cold-sha")\n', b'        fast = self.flat("cold_sha256_nonalias_rolling", "cold-endian-shift")\n'))
COLD_DIRECT_PRESEED_PIN = (13782, '8c00a162c7f91b879e953944a5c0233e3ff1388e842cabbfed59391e9df34a5a')
COLD_DIRECT_PRESEED_INVERSE = ((b'    "cold-sha": "seed_cold_sha_backend",\n    "cold-direct": "seed_cold_direct_backend",\n', b'    "cold-sha": "seed_cold_sha_backend",\n'), (b'        previous_fast = self.flat("cold_sha256_nonalias_rolling", "cold-sha")\n        fast = self.flat("cold_sha256_nonalias_rolling", "cold-direct")\n', b'        fast = self.flat("cold_sha256_nonalias_rolling", "cold-sha")\n'))
SOURCE_PREFIX = 'examples/hia_bootstrap/'
DIRECT_ROLES = (
    'native_distribution_entry', 'native_distribution_entry_packer',
    'native_distribution_entry_bind', 'subprocess_wheel',
    'subprocess_wheel_packer',
)
SOURCE_AUTHORITY = SOURCE_PREFIX + 'cold_build_sources.hiadat'
Q = lambda *values: struct.pack('<' + 'Q' * len(values), *values)


def need(value, message):
    if not value:
        raise ValueError(message)


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def stamp(current):
    return [getattr(current, name) for name in (
        'st_dev', 'st_ino', 'st_mode', 'st_nlink', 'st_uid', 'st_gid',
        'st_size', 'st_mtime_ns', 'st_ctime_ns')]


def unique(raw):
    def pairs(values):
        result = {}
        for name, value in values:
            need(name not in result, 'duplicate JSON key: ' + name)
            result[name] = value
        return result
    return json.loads(raw, object_pairs_hook=pairs,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))


def relative(name):
    return (isinstance(name, str) and name and not name.startswith('/')
            and all(part not in ('', '.', '..') for part in name.split('/')))


class Capture:
    def __init__(self):
        self.rows = {}

    def read(self, path, expected=None):
        path = Path(path)
        need(path.is_absolute(), 'capture path is not absolute: ' + str(path))
        for parent in path.parents:
            before = parent.lstat()
            need(stat.S_ISDIR(before.st_mode), 'capture path has a non-directory ancestor: ' + str(parent))
        before = path.lstat()
        need(stat.S_ISREG(before.st_mode) and before.st_nlink == 1,
             'capture requires a single regular input: ' + str(path))
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
        try:
            opened = os.fstat(fd)
            with os.fdopen(os.dup(fd), 'rb') as stream:
                raw = stream.read()
            after = os.fstat(fd)
        finally:
            os.close(fd)
        named = path.lstat()
        identity = stamp(before)
        need(identity == stamp(opened) == stamp(after) == stamp(named)
             and len(raw) == before.st_size, 'input changed during capture: ' + str(path))
        row = {**pin(raw), 'identity': identity}
        if expected is not None:
            need(pin(raw) == expected, 'input pin differs: ' + str(path))
        if str(path) in self.rows:
            need(self.rows[str(path)] == row, 'captured input changed: ' + str(path))
        self.rows[str(path)] = row
        return raw

    def verify(self):
        for name, expected in tuple(self.rows.items()):
            self.read(Path(name), {key: expected[key] for key in ('bytes', 'sha256')})


def create(path, raw, mode=0o400):
    path = Path(path)
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    for parent in path.parents:
        need(stat.S_ISDIR(parent.lstat().st_mode), 'output has a non-directory ancestor')
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, mode)
    try:
        os.fchmod(fd, mode)
        with os.fdopen(os.dup(fd), 'wb') as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
    finally:
        os.close(fd)
    current = path.lstat()
    need(stat.S_ISREG(current.st_mode) and current.st_nlink == 1
         and stat.S_IMODE(current.st_mode) == mode and path.read_bytes() == raw,
         'published byte/mode readback differs: ' + str(path))
    return {'path': str(path), **pin(raw), 'mode': mode}


def json_bytes(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()


def source_manifest(rows):
    raw = b'HIASXM01' + Q(len(rows), 1, 0)
    for name, row in sorted(rows.items()):
        need(relative(name), 'invalid source path')
        encoded = name.encode('ascii')
        raw += Q(len(encoded), row['bytes']) + bytes.fromhex(row['sha256']) + encoded
    return raw


def git_identity(source):
    env = {name: value for name, value in os.environ.items()
           if not name.startswith(('GIT_', 'PYTHON'))}
    env.update(GIT_NO_LAZY_FETCH='1', GIT_TERMINAL_PROMPT='0', LC_ALL='C')
    def git(*words):
        child = subprocess.run(['/usr/bin/git', '-C', str(source), *words],
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               env=env, timeout=30)
        need(child.returncode == 0, 'Git identity observation failed: ' + child.stderr.decode(errors='replace'))
        return child.stdout
    return {'head': git('rev-parse', 'HEAD').decode().strip(),
            'tree': git('rev-parse', 'HEAD^{tree}').decode().strip(),
            'tracked_status': git('status', '--porcelain=v1', '--untracked-files=no').decode()}


def cold_sha_predecessor(raw):
    """Retain both earlier complete source domains, with an exact new inverse."""
    actual = (len(raw), sha256(raw).hexdigest())
    need(actual in (PRESEED_PIN, COLD_SHA_PRESEED_PIN, COLD_DIRECT_PRESEED_PIN),
         'unreviewed preseed source')
    if actual == COLD_DIRECT_PRESEED_PIN:
        for successor, predecessor in COLD_DIRECT_PRESEED_INVERSE:
            need(raw.count(successor) == 1, 'direct preseed inverse anchor differs')
            raw = raw.replace(successor, predecessor)
        need((len(raw), sha256(raw).hexdigest()) == COLD_SHA_PRESEED_PIN,
             'complete private SHA preseed predecessor differs')
    return raw


def load_actual_preseed(source, capture):
    path = source / 'tools/hia_native_cold_preseed.py'
    raw = capture.read(path)
    original_pin = {'bytes': PRESEED_PIN[0], 'sha256': PRESEED_PIN[1]}
    current_pin = {'bytes': COLD_SHA_PRESEED_PIN[0], 'sha256': COLD_SHA_PRESEED_PIN[1]}
    direct_pin = {'bytes': COLD_DIRECT_PRESEED_PIN[0], 'sha256': COLD_DIRECT_PRESEED_PIN[1]}
    need(pin(raw) in (original_pin, current_pin, direct_pin), 'input pin differs: ' + str(path))
    predecessor = cold_sha_predecessor(raw)
    need(pin(predecessor) in (original_pin, current_pin), 'input pin differs: ' + str(path))
    if pin(predecessor) == current_pin:
        restored = predecessor
        for successor, predecessor in COLD_SHA_PRESEED_INVERSE:
            need(restored.count(successor) == 1, 'preseed successor inverse anchor differs')
            restored = restored.replace(successor, predecessor)
        need(pin(restored) == original_pin, 'complete original preseed source differs')
    module = importlib.util.module_from_spec(importlib.util.spec_from_file_location(
        '_actual_seven_seed_frontend_builder', path))
    exec(compile(raw, str(path), 'exec'), module.__dict__)
    need(tuple(module.ROOT_NAMES) == ROOT_NAMES, 'seven-root constructor domain changed')
    capture.read(path, pin(raw))
    return module


def reviewed_source(source, overlay, name, capture, used):
    need(relative(name), 'unsafe source member')
    path = source / name
    # Only the five newly authored HIA files may come from an explicit overlay.
    # All existing support code and native source remain actual source-root data.
    if overlay is not None and name in {SOURCE_PREFIX + role + '.hepta' for role in DIRECT_ROLES}:
        path = overlay / name
    raw = capture.read(path)
    row = pin(raw)
    need(name not in used or used[name] == row, 'native source changed between independent constructions')
    used[name] = row
    return raw


def native_iteration(module, source, overlay, directory, receipt, capture, used, bootstrap, entry_layout):
    class SevenRootBuilder(module.Builder):
        def source_bytes(self, role):
            name = SOURCE_PREFIX + role + '.hepta'
            raw = reviewed_source(source, overlay, name, capture, used)
            identity = pin(raw)
            need(name not in self.record['sources'] or self.record['sources'][name] == identity,
                 'native source changed in one construction')
            self.record['sources'][name] = identity
            return raw

        def invoke(self, label, executable, raw, arguments=(), timeout=30):
            # Keep the original seven-root call budget.  Capture the actual
            # executable before/after every invocation, including derived tools.
            executable = Path(executable)
            capture.read(executable)
            result = super().invoke(label, executable, raw, arguments, timeout)
            capture.read(executable)
            return result

    builder = SevenRootBuilder(source, directory, receipt)
    builder.record['schema'] = 'hepta.hia.native-distribution-frontend-construction.v1'
    builder.record['frontend_component_only'] = True
    builder.record['bootstrap_root_count'] = 7
    builder.record['native_distribution_execution_claimed'] = False
    builder.record['target_or_successor_compiler_used_for_compilation'] = False
    builder.save()
    fallback = builder.flat('cold_sha256_stream', 'word')
    fast = builder.flat('cold_sha256_nonalias_rolling', 'cold-endian-shift')
    sha = builder.framed(builder.tool('cold_sha256_alias_packer', 'word'),
                        'frontend-sha', b'HIASHA01', [fallback, fast])
    sha_pin = pin(sha)
    policy = builder.flat('native_distribution_entry')
    runner_policy = builder.flat('subprocess_wheel')
    runner = builder.framed(builder.tool('subprocess_wheel_packer'),
                            'frontend-subprocess', b'HIAWUPK1', [runner_policy])
    unbound = builder.framed(builder.tool('native_distribution_entry_packer'),
                             'frontend-unbound-entry', b'HIADFP01', [policy, sha])
    need(runner.startswith(b'\x7fELF\x02\x01\x01') and unbound.startswith(b'\x7fELF\x02\x01\x01'),
         'native packer did not publish an ELF')
    binder = builder.flat('native_distribution_entry_bind')
    # The existing source-build carrier executes this policy in its real build
    # mode.  Its compile and application-packer branches are unreachable under
    # this binder.  Both slots nevertheless contain actual seven-seed-built HIA
    # images, never a hosted compiler, dummy executable, or prebuilt target B3.
    compiler_slot = builder.flat('selfhost')
    source_packer = builder.flat('source_build_packer')
    binder_tool = builder.framed(builder.tool('source_build_packer'),
                                 'frontend-binder-kit', b'HIASBL01',
                                 [binder, compiler_slot, source_packer])
    binder_path = builder.publish('frontend-binder-kit', binder_tool, inventory=False)
    binding_names = (*BOOTSTRAP_NAMES, 'hia-subprocess-wheel')
    binding_rows = [bootstrap[name] for name in BOOTSTRAP_NAMES] + [pin(runner)]
    binding = b''.join(bytes.fromhex(row['sha256']) for row in binding_rows)
    request = b'HIADFBD1' + binding + unbound
    entry = builder.invoke('frontend-bind-nine-inputs', binder_path, request, ('build',))
    offset = entry_layout['offsets']['entry_pins']
    need(len(entry) == len(unbound) and unbound[offset:offset + 288] == bytes(288),
         'entry pin table is not the original unbound table')
    expected = unbound[:offset] + binding + unbound[offset + 288:]
    need(entry == expected, 'native binder differs from the complete independent byte comparison')
    need(entry.endswith(policy + sha), 'native coordinator does not contain the complete HIA policy and SHA images')
    need(runner.endswith(runner_policy), 'native subprocess does not contain its complete policy image')
    products = {
        'hia-native-distribution': builder.publish('hia-native-distribution', entry),
        'hia-subprocess-wheel': builder.publish('hia-subprocess-wheel', runner),
    }
    # Every final image and every input is read back before the iteration is
    # called successful.  The outer observer repeats this after both builds.
    for name, path in products.items():
        capture.read(path, pin(entry if name == 'hia-native-distribution' else runner))
    capture.verify()
    builder.record.update(
        passed=True,
        source_inputs_preserved=True,
        native_packer_and_binder_executed=True,
        native_source_build_bind_mode_executed=True,
        binder_compiler_and_application_packer_branches_selected=False,
        binder_compiler_slot={'source': SOURCE_PREFIX + 'selfhost.hepta', **pin(compiler_slot)},
        native_policy=pin(policy), native_sha=sha_pin, subprocess_policy=pin(runner_policy),
        entry_binding={'order': list(binding_names), 'table_offset': offset,
                       'sha256': [row['sha256'] for row in binding_rows]},
        independent_binder_full_byte_comparison=True,
    )
    builder.save()
    raw_report = capture.read(directory / 'report.json')
    return {name: capture.read(path) for name, path in products.items()}, builder.record, pin(raw_report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--bootstrap', type=Path, required=True,
                        help='Existing bootstrap/bin containing exactly the original eight executables')
    parser.add_argument('--bootstrap-manifest', type=Path, required=True)
    parser.add_argument('--bootstrap-manifest-sha256', required=True)
    parser.add_argument('--initial-root-receipt', type=Path,
                        help='Explicit transport receipt for the unchanged original seven construction roots')
    parser.add_argument('--initial-root-receipt-sha256')
    parser.add_argument('--expected-head', required=True)
    parser.add_argument('--expected-tree', required=True)
    parser.add_argument('--authoring-report', type=Path, required=True)
    parser.add_argument('--authoring-report-sha256', required=True)
    parser.add_argument('--overlay', type=Path,
                        help='Explicit development-only generated HIA overlay; no existing support overrides')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    need((args.initial_root_receipt is None) == (args.initial_root_receipt_sha256 is None),
         'initial-root receipt and its SHA-256 must be supplied together')
    if args.initial_root_receipt is not None:
        need(args.initial_root_receipt.is_absolute() and args.initial_root_receipt.anchor == '/'
             and '..' not in args.initial_root_receipt.parts,
             'initial-root receipt must be an absolute path without parent traversal')
        need(re.fullmatch('[0-9a-f]{64}', args.initial_root_receipt_sha256) is not None,
             'initial-root receipt SHA-256 differs')
    need(sys.flags.optimize == 0, 'construction assertions must be enabled')
    sys.dont_write_bytecode = True
    for value in (args.bootstrap_manifest_sha256, args.expected_head, args.expected_tree,
                  args.authoring_report_sha256):
        need(bool(re.fullmatch('[0-9a-f]{40}|[0-9a-f]{64}', value)), 'invalid expected identity')
    for path in (args.source, args.output, args.bootstrap, args.bootstrap_manifest,
                 args.authoring_report, args.overlay):
        if path is not None:
            need(path.is_absolute() and path.anchor == '/' and '..' not in path.parts, 'noncanonical absolute path')
    source = args.source.absolute()
    output = args.output.absolute()
    bootstrap_dir = args.bootstrap.absolute()
    overlay = None if args.overlay is None else args.overlay.absolute()
    for root in (source, bootstrap_dir, args.bootstrap_manifest.absolute().parent,
                 args.authoring_report.absolute().parent):
        need(root.is_dir() and all(stat.S_ISDIR(parent.lstat().st_mode) for parent in (root, *root.parents)),
             'source or input directory has a symlink')
    need(not output.exists() and not output.is_symlink() and output.parent.is_dir()
         and all(stat.S_ISDIR(parent.lstat().st_mode) for parent in output.parents),
         'frontend output must be a new directory below physical directory ancestors')
    for root in (source, bootstrap_dir, overlay):
        if root is not None:
            need(not output.is_relative_to(root) and not root.is_relative_to(output),
                 'development output overlaps an input directory')
    identity = git_identity(source)
    need(identity == {'head': args.expected_head, 'tree': args.expected_tree, 'tracked_status': ''},
         'actual source HEAD/tree/clean state differs')
    capture = Capture()
    capture.read(Path(__file__).absolute())
    manifest_raw = capture.read(args.bootstrap_manifest.absolute())
    need(sha256(manifest_raw).hexdigest() == args.bootstrap_manifest_sha256, 'bootstrap manifest identity differs')
    bootstrap_document = unique(manifest_raw)
    need(bootstrap_document['schema'] == 'hepta.hia.native-bootstrap-distribution.v1'
         and bootstrap_document['target'] == 'linux-x86_64'
         and set(bootstrap_document['executables']) == set(BOOTSTRAP_NAMES),
         'the original eight-product bootstrap manifest differs')
    need({path.name for path in bootstrap_dir.iterdir()} == set(BOOTSTRAP_NAMES),
         'the original bootstrap executable domain differs')
    bootstrap = {}
    rows = []
    for name in BOOTSTRAP_NAMES:
        expected = bootstrap_document['executables'][name]
        need(expected['path'] == 'bin/' + name, 'bootstrap manifest path differs')
        path = bootstrap_dir / name
        raw = capture.read(path, {key: expected[key] for key in ('bytes', 'sha256')})
        mode = stat.S_IMODE(path.lstat().st_mode)
        need(raw.startswith(b'\x7fELF\x02\x01\x01') and mode & 0o100 and not mode & 0o022,
             'bootstrap input is not an executable with protected permissions')
        bootstrap[name] = pin(raw)
        if name in ROOT_NAMES:
            rows.append({'name': name, 'path': str(path), **pin(raw)})
    initial_root_receipt = None
    if args.initial_root_receipt is not None:
        initial_raw = capture.read(args.initial_root_receipt)
        need(sha256(initial_raw).hexdigest() == args.initial_root_receipt_sha256,
             'initial-root receipt identity differs')
        initial_document = unique(initial_raw)
        need(initial_document['schema'] == 'hepta.hia.native-cold-bootstrap-inputs.v1'
             and initial_document['historical_qualification_reused'] is False
             and [row['name'] for row in initial_document['bootstrap']] == list(ROOT_NAMES),
             'initial-root receipt does not describe the original seven input roots')
        rows = []
        for row in initial_document['bootstrap']:
            name = row['name']
            expected = ORIGINAL_ROOT_PINS[name]
            need({key: row[key] for key in ('bytes', 'sha256')} == expected,
                 'initial-root receipt changed an original trusted input: ' + name)
            path = Path(row['path'])
            need(path.is_absolute() and path.anchor == '/' and '..' not in path.parts
                 and not path.is_relative_to(output),
                 'initial-root input path differs')
            raw = capture.read(path, expected)
            mode = stat.S_IMODE(path.lstat().st_mode)
            need(raw.startswith(b'\x7fELF\x02\x01\x01') and mode & 0o100 and not mode & 0o022,
                 'initial-root input is not a protected native executable')
            rows.append({'name': name, 'path': str(path), **pin(raw)})
        initial_root_receipt = {'path': str(args.initial_root_receipt), **pin(initial_raw)}
    need({row['name']: {key: row[key] for key in ('bytes', 'sha256')} for row in rows}
         == ORIGINAL_ROOT_PINS,
         'runtime bootstrap is derived; supply the explicit unchanged original seven-root receipt')
    authoring_raw = capture.read(args.authoring_report.absolute())
    need(sha256(authoring_raw).hexdigest() == args.authoring_report_sha256,
         'actual authoring report identity differs')
    authoring = unique(authoring_raw)
    need(authoring['schema'] == 'hepta.hia.native-distribution-current-authoring.v1'
         and authoring['passed'] is True and authoring['normal_source_imports'] is True
         and authoring['source_before'] == identity == authoring['source_after']
         and authoring['native_executed'] is False,
         'current-source authoring was not completed')
    used = {}
    for role in DIRECT_ROLES:
        name = SOURCE_PREFIX + role + '.hepta'
        raw = reviewed_source(source, overlay, name, capture, used)
        need(pin(raw) == {key: authoring['outputs'][name][key] for key in ('bytes', 'sha256')},
             'generated source differs from actual normal-import authoring: ' + name)
    module = load_actual_preseed(source, capture)
    output.mkdir(mode=0o700)
    report = {'schema': 'hepta.hia.native-distribution-frontend-export.v1', 'passed': False,
              'source': str(source), 'source_before': identity, 'source_after': None,
              'overlay': None if overlay is None else str(overlay),
              'development_orchestration_outside_production': True,
              'bootstrap_root_count': 7, 'bootstrap_publication_count_unchanged': 8,
              'additional_trust_roots': 0, 'whole_cold_qualified': False,
              'whole_native_distribution_qualified': False,
              'native_distribution_executed': False,
              'bootstrap_manifest': {'path': str(args.bootstrap_manifest), **pin(manifest_raw)},
              'construction_initial_root_receipt': initial_root_receipt,
              'construction_initial_root_pins': ORIGINAL_ROOT_PINS,
              'runtime_bootstrap_separate_from_construction_roots': True,
              'authoring_report': {'path': str(args.authoring_report), **pin(authoring_raw)},
              'iterations': [], 'capture': capture.rows}
    try:
        receipt = output / 'initial-roots.json'
        create(receipt, json_bytes({'schema': 'hepta.hia.native-cold-bootstrap-inputs.v1',
                                   'bootstrap': rows, 'historical_qualification_reused': False}))
        capture.read(receipt)
        results = []
        for index in range(2):
            directory = output / ('construction-' + str(index + 1))
            actual, record, report_pin = native_iteration(module, source, overlay, directory, receipt,
                                                        capture, used, bootstrap, authoring['entry_layout'])
            results.append(actual)
            report['iterations'].append({'path': str(directory / 'report.json'), **report_pin,
                                         'invocations': len(record['invocations']),
                                         'products': {name: pin(raw) for name, raw in actual.items()}})
        need(results[0] == results[1], 'independent seven-root product bytes differ')
        capture.verify()
        report['source_after'] = git_identity(source)
        need(report['source_after'] == identity, 'source HEAD/tree/clean state changed')
        delivery = output / 'frontend'
        delivery.mkdir(mode=0o700)
        (delivery / 'bin').mkdir(mode=0o700)
        products = {}
        for name in PRODUCT_NAMES:
            raw = results[0][name]
            create(delivery / 'bin' / name, raw, 0o500)
            products[name] = {'path': 'bin/' + name, **pin(raw), 'mode': 0o500}
        sources_raw = source_manifest(used)
        create(delivery / 'sources.hiasxm', sources_raw)
        binding = record['entry_binding']
        document = {
            'schema': 'hepta.hia.native-distribution-frontend.v1',
            'target': 'linux-x86_64',
            'entry_protocol': 'hepta.hia.native-distribution-build.v1',
            'cold_only_protocol': 'hepta.hia.native-distribution-cold.v1',
            'executables': products,
            'bootstrap': {'manifest': pin(manifest_raw), 'executables': bootstrap},
            'entry_binding': binding,
            'native_sources': used,
            'source_manifest': {'path': 'sources.hiasxm', **pin(sources_raw)},
            'native_policy': record['native_policy'],
            'native_sha': record['native_sha'],
            'subprocess_policy': record['subprocess_policy'],
            'construction': {
                'method': 'seven-seed-native-assembly-projector-backend-packer',
                'root_names': list(ROOT_NAMES), 'root_count': 7,
                'bootstrap_publication_count_unchanged': 8, 'additional_trust_roots': 0,
                'independent_rebuilds': 2, 'complete_product_bytes_equal': True,
                'native_packer_and_binder_executed': True,
                'target_or_successor_compiler_used_for_compilation': False,
                'source_and_inputs_unchanged': True,
                'receipts': [{key: row[key] for key in ('bytes', 'sha256')} for row in report['iterations']],
            },
            'whole_cold_qualified': False,
            'whole_native_distribution_qualified': False,
        }
        raw = json_bytes(document)
        manifest = create(delivery / 'manifest.json', raw)
        # Deliver exactly two executable products and two metadata artifacts.
        expected = {'manifest.json', 'sources.hiasxm', *(row['path'] for row in products.values())}
        actual = {str(path.relative_to(delivery)) for path in delivery.rglob('*') if path.is_file()}
        need(actual == expected, 'frontend export has unexpected members')
        capture.verify()
        need(git_identity(source) == identity, 'source changed before manifest publication finished')
        report.update(passed=True, independent_rebuilds=2, complete_product_bytes_equal=True,
                      frontend_manifest=manifest, delivery=str(delivery), native_sources=used,
                      source_and_inputs_unchanged=True, native_component_construction_passed=True)
    except BaseException:
        report['error'] = traceback.format_exc()
        raise
    finally:
        create(output / 'qualification.json', json_bytes(report), 0o600)
    print(json.dumps({'passed': True, 'manifest': report['frontend_manifest'],
                      'frontend': report['delivery'], 'whole_native_distribution_qualified': False}), flush=True)


if __name__ == '__main__':
    main()

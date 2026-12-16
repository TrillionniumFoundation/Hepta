"""Compare a canonical cursor candidate under unchanged original process owners.

This is a bounded component experiment, not complete cold qualification. It
uses the exact original native subprocess owner, full private captures, an
unchanged public 180/3-second descendant owner, and actual source snapshots.
Original comparison packets and streams are retained locally, never uploaded.
"""
from __future__ import annotations

import argparse
import fcntl
from hashlib import sha1, sha256
import importlib.util
import json
import os
from pathlib import Path
import resource
import signal
import stat
import statistics
import struct
import subprocess
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))

from tools.hia_native_seed_test_support import NativeSeeds, PINS
from tools import hia_json_cursor_access as candidate

SOURCE_HEAD = '352d4edc034859c31fc18eb33c47b36e7d79ee65'
SOURCE_TREE = '6af70ab8737fd0326fb34ca4b0a5728c84902939'
EXPECTED_ASSEMBLY = {'bytes': 1172649, 'sha256': '0f1533c963f8a71840ab0afc8e3182c6ac682d221d5c5509404d147b861c8ae0'}
NATIVE_OWNER = {'bytes': 155730, 'sha256': '85d1e1a6b05351a4bc35ec210b69fa86d32ea7f63dfb629c477d93af606ee99b'}
HOST_OWNER_BLOB = '6f600ab75894859b9840c0311cc8891a67b6c53a'
HOST_OWNER_PATH = 'tools/hia_selfhost_process_owner.py'
NEW_SOURCE = {'tools/hia_json_cursor_access.py', 'tools/observe_hia_json_cursor_native.py',
              'tests/test_hia_json_cursor_access.py', candidate.OUTPUT}
FRONT = (
    'seed_front_bulk/core_cli/assembly_syntax_diagnostics',
    'seed_front_bulk/core_admission', 'seed_front_bulk/json_canonical',
    'seed_front_bulk/core_cli/assembly_diagnostic_report',
    'seed_front_bulk/core_cli/assembly_pretty', 'core_cli/assembly_driver',
    'seed_front_bulk/core_edit/publication_frontend',
    'seed_front_bulk/core_edit/publication_import', 'core_edit/publication_policy',
)
WORK_SECONDS, CLEANUP_SECONDS, CALL_SECONDS, PAIRS = 180, 3, 20, 5
CAPTURE_LIMIT = 16777216
ENV = {'PATH': '', 'LANG': 'C', 'LC_ALL': 'C', 'TZ': 'UTC'}
# Linux UAPI values, also used by the fixed repository observers. Some CPython
# builds expose fcntl() without the sealing constant names from newer headers.
F_ADD_SEALS, F_GET_SEALS, SEALS = 1033, 1034, 15


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def blob(raw):
    return sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()


def save(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + '\n')


def write(path, raw, *, executable=False):
    with path.open('xb') as stream:
        stream.write(raw)
    path.chmod(0o500 if executable else 0o400)
    assert path.read_bytes() == raw
    return path


def captured_file(path):
    path = Path(path)
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW), 'rb') as stream:
        before = os.fstat(stream.fileno())
        assert stat.S_ISREG(before.st_mode)
        raw = stream.read()
        after = os.fstat(stream.fileno())
    fields = ('st_dev', 'st_ino', 'st_mode', 'st_size', 'st_mtime_ns', 'st_ctime_ns')
    state = {key: getattr(before, key) for key in fields}
    assert state == {key: getattr(after, key) for key in fields}
    assert state == {key: getattr(path.lstat(), key) for key in fields}
    return raw, {'pin': pin(raw), 'git_blob': blob(raw), 'stat': state}


def source_files():
    return sorted(path for path in ROOT.rglob('*')
                  if path.is_file() and '__pycache__' not in path.parts)


def snapshot(paths):
    return {str(path): captured_file(path)[1] for path in sorted(set(paths))}


def sealed(raw, name, *, executable=False):
    fd = os.memfd_create(name, os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING)
    try:
        at = 0
        while at < len(raw):
            n = os.write(fd, raw[at:])
            assert n > 0
            at += n
        os.fchmod(fd, 0o500 if executable else 0o400)
        fcntl.fcntl(fd, F_ADD_SEALS, SEALS)
        assert fcntl.fcntl(fd, F_GET_SEALS) == SEALS
        assert os.pread(fd, len(raw) + 1, 0) == raw
        os.lseek(fd, 0, os.SEEK_SET)
        return fd
    except BaseException:
        os.close(fd)
        raise


class OwnedSeeds(NativeSeeds):
    def __init__(self, source, bootstrap, output, owner, deadline_ns):
        super().__init__(source, bootstrap, output)
        self.owner_raw, self.owner_before = captured_file(owner)
        assert pin(self.owner_raw) == NATIVE_OWNER
        self.owner_path = Path(owner)
        self.deadline_ns = deadline_ns

    def invoke(self, tool, raw, *args):
        number = len(self.calls)
        prefix = self.output / ('call-%04d' % number)
        write(prefix.with_suffix('.input'), raw)
        image, image_before = captured_file(tool)
        row = {'call': number, 'tool': Path(tool).name, 'tool_image': pin(image),
               'args': list(args), 'argv0': 'child', 'input': pin(raw),
               'native_owner': NATIVE_OWNER, 'child_work_seconds': CALL_SECONDS,
               'termination_grace_ns': 3000000000, 'stdout_limit': CAPTURE_LIMIT,
               'stderr_limit': CAPTURE_LIMIT, 'address_space_limit': 0}
        self.calls.append(row)
        self.save()
        fds = []
        process = None
        owner_stdout = owner_stderr = b''
        cpu_before = resource.getrusage(resource.RUSAGE_CHILDREN)
        start = time.monotonic_ns()
        try:
            owner_fd = sealed(self.owner_raw, 'hia-original-independent-owner', executable=True)
            fds.append(owner_fd)
            executable_fd = sealed(image, 'hia-component-executable', executable=True)
            fds.append(executable_fd)
            input_fd = sealed(raw, 'hia-component-input')
            fds.append(input_fd)
            output_fd = os.open(prefix.with_suffix('.stdout'), os.O_RDWR | os.O_CREAT | os.O_EXCL, 0o600)
            fds.append(output_fd)
            error_fd = os.open(prefix.with_suffix('.stderr'), os.O_RDWR | os.O_CREAT | os.O_EXCL, 0o600)
            fds.append(error_fd)
            cwd_fd = os.open(self.output, os.O_RDONLY | os.O_DIRECTORY)
            fds.append(cwd_fd)
            receipt_fd = os.open(prefix.with_suffix('.receipt'), os.O_RDWR | os.O_CREAT | os.O_EXCL, 0o600)
            fds.append(receipt_fd)
            now = time.monotonic_ns()
            deadline = min(self.deadline_ns, now + CALL_SECONDS * 1000000000)
            assert now < deadline, 'component deadline reached before native spawn'
            argv = ['child', *args]
            environment = [key + '=' + value for key, value in ENV.items()]
            request = struct.pack('<8s15Q', b'HIASUB01', os.getpid(), deadline,
                                  executable_fd, input_fd, output_fd, error_fd, cwd_fd,
                                  receipt_fd, len(argv), len(environment), CAPTURE_LIMIT,
                                  CAPTURE_LIMIT, 3000000000, 0, 0)
            for value in (*argv, *environment):
                encoded = value.encode()
                request += struct.pack('<Q', len(encoded)) + encoded + b'\0'
            write(prefix.with_suffix('.request'), request)
            request_fd = sealed(request, 'hia-component-native-request')
            fds.append(request_fd)
            row['request'] = pin(request)
            row['deadline_ns'] = deadline
            row['deadline_clamped_to_component'] = deadline == self.deadline_ns
            self.save()
            process = subprocess.Popen(
                ['hia-independent-subprocess'], executable='/proc/self/fd/' + str(owner_fd),
                stdin=request_fd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                pass_fds=tuple(fd for fd in fds if fd != request_fd), env=ENV,
            )
            # The unchanged native policy owns its 20s deadline, 3s grace and
            # final pipe drain. The separate unchanged outer owner keeps the
            # complete experiment inside its original 180s work/3s cleanup.
            timeout = max(0.001, (min(self.deadline_ns, deadline + 4000000000) - time.monotonic_ns()) / 1e9)
            owner_stdout, owner_stderr = process.communicate(timeout=timeout)
            row['owner_returncode'] = process.returncode
            assert process.returncode == 0 and not owner_stdout and not owner_stderr, row
            receipt = prefix.with_suffix('.receipt').read_bytes()
            assert len(receipt) == 128 and receipt[:8] == b'HIASBR01', 'complete original native receipt missing'
            words = list(struct.unpack('<8sq14Q', receipt))[1:]
            stdout = prefix.with_suffix('.stdout').read_bytes()
            stderr = prefix.with_suffix('.stderr').read_bytes()
            row['receipt_words'] = words
            assert words[0] == 0 and words[1] == 0 and words[3] > 0, row
            assert words[4] == words[5] == len(stdout) and words[6] == words[7] == len(stderr) == 0, row
            assert words[8:11] == [0, 0, 0] and words[11:13] == [1, 1] and words[14] == 1, row
            assert stdout and captured_file(tool)[1] == image_before
            assert captured_file(self.owner_path)[1] == self.owner_before
            row['returncode'] = 0
            row['original_owner_elapsed_ns'] = words[13]
            return stdout
        except BaseException:
            row['error'] = traceback.format_exc()
            if process is not None and process.poll() is None:
                process.send_signal(signal.SIGTERM)
                # The fixed outer descendant owner is the cleanup authority.
                # A missing terminal receipt remains a failed observation.
            raise
        finally:
            row['host_elapsed_ns'] = time.monotonic_ns() - start
            cpu_after = resource.getrusage(resource.RUSAGE_CHILDREN)
            row['waited_owner_and_reaped_child_user_ns'] = round((cpu_after.ru_utime - cpu_before.ru_utime) * 1e9)
            row['waited_owner_and_reaped_child_system_ns'] = round((cpu_after.ru_stime - cpu_before.ru_stime) * 1e9)
            if process is not None:
                row['owner_returncode'] = process.returncode
            write(prefix.with_suffix('.owner-stdout'), owner_stdout)
            write(prefix.with_suffix('.owner-stderr'), owner_stderr)
            for suffix in ('stdout', 'stderr', 'receipt'):
                path = prefix.with_suffix('.' + suffix)
                if path.exists():
                    row[suffix] = pin(path.read_bytes())
            for fd in reversed(fds):
                os.close(fd)
            self.save()


def owned(args):
    output = Path(args.output).resolve() / 'native'
    output.mkdir(mode=0o700, exist_ok=False)
    report = {'schema': 'hepta.hia.json-cursor-native-component.v1', 'passed': False,
              'source_head': SOURCE_HEAD, 'source_tree': SOURCE_TREE, 'retries': 0,
              'host_machine_codegen_used': False, 'whole_cold_qualified': False,
              'installed_entry_qualified': False, 'products': {}, 'comparisons': []}
    seeds = None
    started = time.monotonic_ns()
    try:
        outer = json.loads((Path(args.output) / 'owner.json.request.json').read_text())
        assert outer['qualification_seconds'] == WORK_SECONDS and outer['cleanup_seconds'] == CLEANUP_SECONDS
        assert outer['deadline_ns'] == outer['started_ns'] + WORK_SECONDS * 1000000000
        before = json.loads((Path(args.output) / 'SOURCE-BEFORE.json').read_text())
        assert snapshot([Path(path) for path in before]) == before
        tree = json.loads(Path(args.source_tree).read_text())
        if 'content' in tree:
            tree = json.loads(tree['content'])
        assert tree['sha'] == SOURCE_TREE and tree.get('truncated') is False
        entries = {row['path']: row for row in tree['tree'] if row['type'] == 'blob'}
        captured = {}
        for path in source_files():
            relative = str(path.relative_to(ROOT))
            raw = path.read_bytes()
            if relative not in NEW_SOURCE:
                assert relative in entries and blob(raw) == entries[relative]['sha'], relative
            captured[relative] = raw
        assert set(NEW_SOURCE) <= set(captured)
        assert captured[candidate.OUTPUT] == candidate.rendered()
        manifest_path = Path(args.cases).resolve()
        manifest = json.loads(manifest_path.read_text())
        assert manifest['schema'] == 'hepta.hia.local-original-assembly-comparison-inputs.v1'
        assert len(manifest['cases']) == 2
        cases = []
        for row in manifest['cases']:
            raw = (manifest_path.parent / row['input_file']).read_bytes()
            expected = (manifest_path.parent / row['expected_file']).read_bytes()
            assert pin(raw) == {key: row['input'][key] for key in ('bytes', 'sha256')}
            assert pin(expected) == {key: row['expected'][key] for key in ('bytes', 'sha256')}
            cases.append((row['name'], raw, expected))
        assert cases[0][1] != cases[1][1]
        plan = {'schema': 'hepta.hia.json-cursor-native-component-plan.v1',
                'source_head': SOURCE_HEAD, 'source_tree': SOURCE_TREE,
                'files': {path: dict(pin(raw), git_blob=blob(raw), candidate=path in NEW_SOURCE)
                          for path, raw in captured.items()},
                'root_pins': PINS, 'native_owner': NATIVE_OWNER,
                'host_owner_git_blob': HOST_OWNER_BLOB, 'expected_original_assembly': EXPECTED_ASSEMBLY,
                'cases_manifest': pin(manifest_path.read_bytes()), 'pairs_per_case': PAIRS,
                'outer_work_seconds': WORK_SECONDS, 'outer_cleanup_seconds': CLEANUP_SECONDS,
                'native_child_work_seconds': CALL_SECONDS, 'native_grace_ns': 3000000000,
                'stdout_limit': CAPTURE_LIMIT, 'stderr_limit': CAPTURE_LIMIT,
                'address_space_limit': 0, 'front_order': list(FRONT),
                'all_native_call_deadlines_clamped_to_outer_deadline': True,
                'original_qualification_observations_or_budgets_changed': False}
        save(output / 'FROZEN-PLAN.json', plan)
        seeds = OwnedSeeds(ROOT, Path(args.bootstrap).resolve(), output / 'construction',
                           Path(args.native_owner).resolve(), outer['deadline_ns'])
        products = output / 'products'
        products.mkdir(mode=0o700)
        seeds.backend('cold-bulk-word')
        packer_flat = seeds.compile(captured['examples/hia_bootstrap/seed_backend_assembly_packer.hepta'])
        assembly_packer = write(products / 'assembly-packer.elf',
                                seeds.invoke(seeds.output / 'hia-seed-filter-pack',
                                             b'HIAFLT01' + struct.pack('<Q', len(packer_flat)) + packer_flat),
                                executable=True)
        parts = []
        for i, role in enumerate(FRONT):
            flat = seeds.compile(captured['examples/hia_bootstrap/' + role + '.hepta'], 'cold-bulk-word')
            write(products / ('original-part-%02d.flat' % i), flat)
            parts.append(flat)

        def pack(selected):
            offsets = [48 + sum(map(len, selected[3:3 + i])) for i in range(6)]
            inner = struct.pack('<6Q', *offsets) + b''.join(selected[3:9])
            sections = [*selected[:3], inner]
            return seeds.invoke(assembly_packer,
                                b'HIASBA01' + struct.pack('<4Q', *map(len, sections)) + b''.join(sections))

        original = pack(parts)
        assert pin(original) == EXPECTED_ASSEMBLY, pin(original)
        original_path = write(products / 'original-assembly.elf', original, executable=True)
        changed_parts = list(parts)
        changed_parts[2] = seeds.compile(captured[candidate.OUTPUT], 'cold-bulk-word')
        write(products / 'candidate-part-02.flat', changed_parts[2])
        current = pack(changed_parts)
        current_path = write(products / 'candidate-assembly.elf', current, executable=True)
        report['products'] = {'original': pin(original), 'candidate': pin(current)}
        report['construction_calls'] = len(seeds.calls)
        assert report['construction_calls'] == 44
        save(output / 'RESULT.json', report)
        print('ASSEMBLY_PRODUCTS', json.dumps(report['products'], sort_keys=True), flush=True)
        paths = {'original': original_path, 'candidate': current_path}
        for name, raw, expected in cases:
            for pair in range(PAIRS):
                order = ('original', 'candidate') if pair % 2 == 0 else ('candidate', 'original')
                for variant in order:
                    actual = seeds.invoke(paths[variant], raw, '--agent-compact')
                    row = {'case': name, 'pair': pair, 'variant': variant,
                           'call': len(seeds.calls) - 1, 'complete_original_output_equal': actual == expected,
                           'complete_stdout_bytes': len(actual)}
                    report['comparisons'].append(row)
                    save(output / 'RESULT.json', report)
                    assert actual == expected, row
        report['timing'] = {}
        for name, _, _ in cases:
            groups = {}
            for variant in paths:
                calls = [seeds.calls[row['call']] for row in report['comparisons']
                         if row['case'] == name and row['variant'] == variant]
                groups[variant] = {
                    'original_owner_elapsed_ns': [row['original_owner_elapsed_ns'] for row in calls],
                    'waited_owner_and_reaped_child_cpu_ns': [row['waited_owner_and_reaped_child_user_ns']
                                                           + row['waited_owner_and_reaped_child_system_ns'] for row in calls],
                }
            for metric in groups['original']:
                groups['median_' + metric + '_ratio'] = (statistics.median(groups['candidate'][metric]) /
                                                          statistics.median(groups['original'][metric]))
            report['timing'][name] = groups
        assert len(seeds.calls) == 64 and len(report['comparisons']) == 20
        report['passed'] = True
    except BaseException:
        report['error'] = traceback.format_exc()
        raise
    finally:
        report['elapsed_ns'] = time.monotonic_ns() - started
        report['native_calls'] = 0 if seeds is None else len(seeds.calls)
        save(output / 'RESULT.json', report)


def launch(args):
    output = Path(args.output).resolve()
    output.mkdir(mode=0o700, exist_ok=False)
    manifest_path = Path(args.cases).resolve()
    manifest = json.loads(manifest_path.read_text())
    paths = source_files() + [Path(args.source_tree).resolve(), manifest_path,
                             Path(args.native_owner).resolve()]
    paths += [Path(args.bootstrap).resolve() / name for name in PINS]
    for row in manifest['cases']:
        paths += [manifest_path.parent / row[key] for key in ('input_file', 'expected_file')]
    before = snapshot(paths)
    save(output / 'SOURCE-BEFORE.json', before)
    owner_path = ROOT / HOST_OWNER_PATH
    owner_raw = owner_path.read_bytes()
    assert blob(owner_raw) == HOST_OWNER_BLOB
    spec = importlib.util.spec_from_file_location('fixed_original_hia_owner', owner_path)
    owner = importlib.util.module_from_spec(spec)
    # Execute the exact already captured original owner bytes.
    exec(compile(owner_raw, str(owner_path), 'exec'), owner.__dict__)
    empty_cache = output / 'empty-bytecode-cache'
    empty_cache.mkdir(mode=0o700)
    command = [sys.executable, '-I', '-S', '-B', '-X', 'pycache_prefix=' + str(empty_cache),
               str(Path(__file__).resolve()), '--owned', '--bootstrap', str(Path(args.bootstrap).resolve()),
               '--native-owner', str(Path(args.native_owner).resolve()), '--source-tree', str(Path(args.source_tree).resolve()),
               '--cases', str(manifest_path), '--output', str(output)]
    report = {'schema': 'hepta.hia.json-cursor-component-owner.v1', 'passed': False,
              'source_head': SOURCE_HEAD, 'original_host_owner_git_blob': HOST_OWNER_BLOB,
              'work_seconds': WORK_SECONDS, 'cleanup_seconds': CLEANUP_SECONDS,
              'whole_cold_qualified': False, 'source_before': pin((output / 'SOURCE-BEFORE.json').read_bytes())}
    try:
        report['owner'] = owner.run_owned(command, cwd=ROOT, env=ENV,
                                          stdout_path=output / 'stdout.log', stderr_path=output / 'stderr.log',
                                          receipt_path=output / 'owner.json',
                                          qualification_seconds=WORK_SECONDS, cleanup_seconds=CLEANUP_SECONDS)
        after = snapshot(paths)
        save(output / 'SOURCE-AFTER.json', after)
        report['source_after'] = pin((output / 'SOURCE-AFTER.json').read_bytes())
        report['source_stat_and_hash_before_after_equal'] = after == before
        report['source_file_inventory_before_after_equal'] = source_files() == [p for p in paths if p.is_relative_to(ROOT)]
        assert report['source_stat_and_hash_before_after_equal']
        assert report['source_file_inventory_before_after_equal']
        assert not list(empty_cache.iterdir())
        observed = report['owner']
        assert observed['status'] == 'OWNED_PROCESS_COMPLETED' and observed['returncode'] == 0, observed
        assert observed['cleanup']['complete'] and observed['cleanup']['observed_echild']
        inner = json.loads((output / 'native/RESULT.json').read_text())
        assert inner['passed'] is True
        report['passed'] = True
    except BaseException:
        report['error'] = traceback.format_exc()
        raise
    finally:
        save(output / 'OWNER-RESULT.json', report)
        print(json.dumps({key: report.get(key) for key in ('passed', 'source_stat_and_hash_before_after_equal',
                                                         'source_file_inventory_before_after_equal')}, sort_keys=True), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--owned', action='store_true')
    parser.add_argument('--bootstrap', required=True)
    parser.add_argument('--native-owner', required=True)
    parser.add_argument('--source-tree', required=True)
    parser.add_argument('--cases', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    (owned if args.owned else launch)(args)


if __name__ == '__main__':
    main()

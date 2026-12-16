"""Bounded native component comparison for a separate tick-access candidate.

This observer is not a complete cold qualifier or an installed entry point.
Original packets and expected complete outputs are supplied by a local manifest;
the observer retains them locally and does not upload or publish any raw input.
All construction uses the four unchanged, pinned native roots. No host machine
code generator, resource-budget override, shortened output, or retry is used.
"""
from __future__ import annotations

import argparse
from hashlib import sha1, sha256
import json
from pathlib import Path
import resource
import signal
import statistics
import struct
import subprocess
import time
import traceback

from tools.hia_native_seed_test_support import NativeSeeds, PINS
from tools.hia_reference_tick_access import PROFILES, rendered

ROOT = Path(__file__).resolve().parents[1]
SOURCE_HEAD = '352d4edc034859c31fc18eb33c47b36e7d79ee65'
SOURCE_TREE = '6af70ab8737fd0326fb34ca4b0a5728c84902939'
EXPECTED = {
    'owned': {'bytes': 721640, 'sha256': '28462635b84b92bcb18a20e801c0f867603bb0c26a44841b1aff7358f5841a03'},
    'export-30m': {'bytes': 721640, 'sha256': '2e3e2e2c525ec3a4f01cb357403be46917476d86ee7cb8d327ecd6fee45ac24e'},
}
NEW_FILES = {
    'tools/hia_reference_tick_access.py',
    'tools/observe_hia_reference_tick_native.py',
    'tests/test_hia_reference_tick_access.py',
    *(spec['output'] for spec in PROFILES.values()),
}
SUPPORT_PIN = 'de616fcd3f1a8b2b1fabb0deb0bbae41b5262e9600eb58f590c93e8903a49359'
WORK_SECONDS = 180
PER_CALL_SECONDS = 20
CLEANUP_SECONDS = 3
PAIRS = 5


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


class CapturedSeeds(NativeSeeds):
    def invoke(self, tool, raw, *args):
        number = len(self.calls)
        prefix = self.output / ('call-%04d' % number)
        write(prefix.with_suffix('.input'), raw)
        before = Path(tool).read_bytes()
        row = {'call': number, 'tool': Path(tool).name,
               'tool_pin': pin(before), 'args': list(args),
               'input': pin(raw), 'timeout_seconds': PER_CALL_SECONDS}
        self.calls.append(row)
        self.save()
        process = None
        stdout = stderr = b''
        child_before = resource.getrusage(resource.RUSAGE_CHILDREN)
        start = time.monotonic_ns()
        try:
            process = subprocess.Popen(
                [str(tool), *args], stdin=subprocess.PIPE,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                env={'PATH': '', 'LANG': 'C', 'LC_ALL': 'C', 'TZ': 'UTC'},
                start_new_session=True,
            )
            try:
                stdout, stderr = process.communicate(raw, timeout=PER_CALL_SECONDS)
            except BaseException:
                if process.poll() is None:
                    try:
                        signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGALRM})
                        signal.setitimer(signal.ITIMER_REAL, 0)
                        import os
                        os.killpg(process.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    finally:
                        signal.pthread_sigmask(signal.SIG_UNBLOCK, {signal.SIGALRM})
                stdout, stderr = process.communicate(timeout=CLEANUP_SECONDS)
                raise
            row['returncode'] = process.returncode
            assert process.returncode == 0 and stdout and not stderr, row
            assert Path(tool).read_bytes() == before, 'native executable changed during call'
            return stdout
        except subprocess.TimeoutExpired:
            row['timed_out'] = True
            raise
        finally:
            row['elapsed_ns'] = time.monotonic_ns() - start
            child_after = resource.getrusage(resource.RUSAGE_CHILDREN)
            row['child_user_ns'] = round((child_after.ru_utime - child_before.ru_utime) * 1e9)
            row['child_system_ns'] = round((child_after.ru_stime - child_before.ru_stime) * 1e9)
            if process is not None:
                row['returncode'] = process.returncode
            write(prefix.with_suffix('.stdout'), stdout)
            write(prefix.with_suffix('.stderr'), stderr)
            row.update(stdout=pin(stdout), stderr=pin(stderr))
            self.save()


def run(args):
    output = Path(args.output).resolve()
    output.mkdir(mode=0o700, exist_ok=False)
    report = {'schema': 'hepta.hia.reference-tick-native-component.v1',
              'passed': False, 'source_head': SOURCE_HEAD, 'source_tree': SOURCE_TREE,
              'host_machine_codegen_used': False, 'whole_cold_qualified': False,
              'installed_entry_qualified': False, 'retries': 0,
              'products': {}, 'comparisons': []}
    seeds = None
    started = time.monotonic_ns()
    previous = signal.getsignal(signal.SIGALRM)

    def deadline(signum, frame):
        raise TimeoutError('fixed 180-second component budget expired')

    signal.signal(signal.SIGALRM, deadline)
    signal.setitimer(signal.ITIMER_REAL, WORK_SECONDS)
    try:
        tree = json.loads(Path(args.source_tree).read_text())
        if 'content' in tree:
            tree = json.loads(tree['content'])
        assert tree['sha'] == SOURCE_TREE and tree.get('truncated') is False
        entries = {entry['path']: entry for entry in tree['tree'] if entry['type'] == 'blob'}
        captured = {}
        for path in sorted(ROOT.rglob('*')):
            if not path.is_file() or '__pycache__' in path.parts:
                continue
            relative = str(path.relative_to(ROOT))
            assert not path.is_symlink()
            raw = path.read_bytes()
            if relative not in NEW_FILES:
                assert relative in entries and blob(raw) == entries[relative]['sha'], relative
            captured[relative] = raw
        assert pin(captured['tools/hia_native_seed_test_support.py']) == {'bytes': 3887, 'sha256': SUPPORT_PIN}
        for profile, spec in PROFILES.items():
            assert pin(captured[spec['parent']]) == {'bytes': spec['bytes'], 'sha256': spec['sha256']}
            assert captured[spec['output']] == rendered(profile)
        cases_path = Path(args.cases).resolve()
        manifest_raw = cases_path.read_bytes()
        manifest = json.loads(manifest_raw)
        assert manifest['schema'] == 'hepta.hia.local-original-vm-comparison-inputs.v1'
        assert len(manifest['cases']) == 2
        cases = []
        for case in manifest['cases']:
            raw = (cases_path.parent / case['input_file']).read_bytes()
            expected = (cases_path.parent / case['expected_file']).read_bytes()
            assert pin(raw) == case['input'] and pin(expected) == case['expected']
            assert len(expected) == 160 and struct.unpack_from('<Q', expected, 8)[0] == 0
            assert struct.unpack_from('<Q', expected, 16)[0] == case['recorded_steps']
            assert struct.unpack_from('<Q', raw, 8)[0] == 10000000
            cases.append((case['name'], raw, expected))
        assert cases[0][1] != cases[1][1], 'workloads must be distinct'
        plan = {
            'schema': 'hepta.hia.reference-tick-native-component-plan.v1',
            'source_head': SOURCE_HEAD, 'source_tree': SOURCE_TREE,
            'files': {path: dict(pin(raw), git_blob=blob(raw), candidate=path in NEW_FILES)
                      for path, raw in captured.items()},
            'root_pins': PINS, 'expected_original_elf': EXPECTED,
            'cases_manifest': pin(manifest_raw),
            'work_seconds': WORK_SECONDS, 'per_call_seconds': PER_CALL_SECONDS,
            'cleanup_seconds': CLEANUP_SECONDS, 'owned_alternating_pairs_per_case': PAIRS,
            'export_30m_pairs_per_case': 1, 'qualification_budgets_changed': False,
            'whole_cold_qualified': False,
        }
        save(output / 'FROZEN-PLAN.json', plan)
        write(output / 'cases.local.json', manifest_raw)
        report['plan'] = pin((output / 'FROZEN-PLAN.json').read_bytes())
        seeds = CapturedSeeds(ROOT, Path(args.bootstrap).resolve(), output / 'construction')
        products = output / 'products'
        products.mkdir(mode=0o700)
        generic = seeds.output / 'hia-seed-filter-pack'
        packer_flat = seeds.compile(captured['examples/hia_bootstrap/seed_backend_filter_packer.hepta'])
        seed_packer = write(products / 'seed-packer.elf',
                            seeds.invoke(generic, b'HIAFLT01' + struct.pack('<Q', len(packer_flat)) + packer_flat),
                            executable=True)
        vm_flat = seeds.compile(captured['examples/hia_bootstrap/seed_vm_backend.hepta'])
        vm_backend = write(products / 'seed_vm_backend.elf',
                           seeds.invoke(seed_packer, b'HIAFLT01' + struct.pack('<Q', len(vm_flat)) + vm_flat),
                           executable=True)

        def ordinary_tool(role):
            flat = seeds.compile(captured['examples/hia_bootstrap/' + role + '.hepta'])
            return write(products / (role + '.elf'),
                         seeds.invoke(generic, b'HIAFLT01' + struct.pack('<Q', len(flat)) + flat),
                         executable=True)

        linker = ordinary_tool('cold_reference_kernel_linker')
        packer = ordinary_tool('owned_reference_cli_packer')
        images = {}
        for profile, spec in PROFILES.items():
            for variant in ('original', 'candidate'):
                name = variant + '-' + profile
                raw = captured[spec['parent'] if variant == 'original' else spec['output']]
                canonical = seeds.invoke(seeds.output / 'hia-seed-assembly', raw, '--agent-compact')
                kernels = []
                for entry, mode in (('f0', 3), ('f3', 7)):
                    projected = seeds.invoke(seeds.output / 'hia-seed-projector',
                                             b'[' + canonical + b',' + json.dumps(entry).encode() + b',1]')
                    assert projected[:8] == b'HIAERW02' and struct.unpack_from('<Q', projected, 56)[0] == 0
                    wire = b'HIAVMR01' + projected[8:56] + struct.pack('<Q', mode) + projected[64:]
                    obj = seeds.invoke(vm_backend, wire)
                    flat = seeds.invoke(linker, b'HIAVLK01' + struct.pack('<2Q', mode, len(obj)) + obj)
                    kernels.append(flat)
                joined = b''.join(kernels)
                image = seeds.invoke(packer, b'HIAOPK01' + struct.pack('<2Q', len(joined), len(kernels[0])) + joined)
                if variant == 'original':
                    assert pin(image) == EXPECTED[profile], (name, pin(image), EXPECTED[profile])
                images[name] = write(products / (name + '.elf'), image, executable=True)
                report['products'][name] = pin(image)
                save(output / 'RESULT.json', report)
                print('VM_PRODUCT', name, json.dumps(pin(image)), flush=True)
        for profile, pairs in (('owned', PAIRS), ('export-30m', 1)):
            for case_name, raw, expected in cases:
                for pair in range(pairs):
                    order = ('original', 'candidate') if pair % 2 == 0 else ('candidate', 'original')
                    for variant in order:
                        actual = seeds.invoke(images[variant + '-' + profile], raw)
                        row = {'profile': profile, 'case': case_name, 'pair': pair,
                               'variant': variant, 'call': len(seeds.calls) - 1,
                               'expected_complete_output_equal': actual == expected,
                               'recorded_steps': struct.unpack_from('<Q', actual, 16)[0]}
                        report['comparisons'].append(row)
                        save(output / 'RESULT.json', report)
                        assert actual == expected, row
        report['timing'] = {}
        for case_name, _, _ in cases:
            groups = {}
            for variant in ('original', 'candidate'):
                calls = [seeds.calls[row['call']] for row in report['comparisons']
                         if row['profile'] == 'owned' and row['case'] == case_name and row['variant'] == variant]
                groups[variant] = {
                    'elapsed_ns': [row['elapsed_ns'] for row in calls],
                    'child_cpu_ns': [row['child_user_ns'] + row['child_system_ns'] for row in calls],
                }
            groups['median_elapsed_ratio'] = (statistics.median(groups['candidate']['elapsed_ns']) /
                                              statistics.median(groups['original']['elapsed_ns']))
            groups['median_child_cpu_ratio'] = (statistics.median(groups['candidate']['child_cpu_ns']) /
                                                statistics.median(groups['original']['child_cpu_ns']))
            report['timing'][case_name] = groups
        report['passed'] = True
    except BaseException as error:
        report['error'] = {'type': type(error).__name__, 'message': str(error), 'traceback': traceback.format_exc()}
        raise
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)
        report['elapsed_ns'] = time.monotonic_ns() - started
        report['call_count'] = 0 if seeds is None else len(seeds.calls)
        save(output / 'RESULT.json', report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bootstrap', required=True)
    parser.add_argument('--source-tree', required=True)
    parser.add_argument('--cases', required=True)
    parser.add_argument('--output', required=True)
    run(parser.parse_args())


if __name__ == '__main__':
    main()

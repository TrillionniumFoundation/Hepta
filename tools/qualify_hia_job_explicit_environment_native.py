"""Compile launch/submit policies and run their exact environment controls natively.

The independent cold report binds the supplied compiler and observer. Candidate
HIA leaves must reproduce their normal authors exactly. A small HIA entry calls
the unchanged candidate policy functions; Python only supplies/observes buffers.
This qualifies policy components, not installed images or public job lifecycles.
"""
from __future__ import annotations

import argparse
import ctypes
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import platform
import struct
import sys
import time
import unittest


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--compiler', required=True, type=Path)
    parser.add_argument('--cold-report', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    root = args.source_root.resolve()
    qualifier_path = Path(__file__).resolve()
    qualifier_bytes = qualifier_path.read_bytes()
    require(platform.system() == 'Linux' and platform.machine() == 'x86_64',
            'native environment controls require Linux x86-64; skipping is forbidden')
    sys.path.insert(0, str(root))
    from hepta.hia_agent_assembly import render_assembly
    from hepta.hia_json_preflight_native import NativeHiaJsonImage
    from tools import generate_hia_job_launch as launch
    from tools import generate_hia_job_submit as submit
    from tools.qualify_hia_selfhost import compile_stage

    digest = lambda value: sha256(value).hexdigest()
    cold_bytes = args.cold_report.read_bytes()
    cold = json.loads(cold_bytes)
    require(cold.get('schema') == 'hepta.hia.selfhost-cold-replay.v2',
            'supplied cold report has the wrong schema')
    require(cold.get('status') == 'NATIVE_COLD_SELFHOST_REPLAY_PASS'
            and cold.get('returncode') == 0, 'supplied cold report did not pass')
    checks = cold.get('checks')
    require(type(checks) is dict and checks and all(value is True for value in checks.values()),
            'supplied cold report has incomplete or unsuccessful checks')
    require(cold.get('qualification_wall_limit_seconds') == 180
            and cold.get('cleanup_wall_limit_seconds') == 3,
            'supplied cold report changed the original 180 + 3 second limits')
    compiler_bytes = args.compiler.read_bytes()
    compiler_sha = digest(compiler_bytes)
    require(cold.get('generation_sha256') == [compiler_sha] * 3,
            'compiler differs from all three cold generations')
    compiler_source = root / 'examples/hia_bootstrap/selfhost.hepta'
    require(cold.get('source_manifest', {}).get('examples/hia_bootstrap/selfhost.hepta')
            == digest(compiler_source.read_bytes()), 'current compiler source differs from cold admission')
    observer = bytes.fromhex(cold['native_flat_observer_hex'])
    require(bool(observer), 'cold report has no native flat observer')
    snapshots = {compiler_source: compiler_source.read_bytes()}
    authored = {
        'job_launch': launch.policy_source(),
        'job_submit': submit.reachable(submit.policy_source(), 'advance'),
        'job_submit_launch': submit.reachable(submit.policy_source(), 'launch_advance'),
    }
    for name, policy in authored.items():
        path = root / 'examples/hia_bootstrap' / (name + '.hepta')
        source = path.read_bytes()
        require(render_assembly(launch.document(policy, name)).encode() == source,
                'candidate source differs from its normal author: ' + name)
        snapshots[path] = source
    test_path = root / 'tests/test_hia_job_explicit_environment.py'
    snapshots[test_path] = test_path.read_bytes()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    started = time.monotonic_ns()
    compiles = {}
    for name in authored:
        source = snapshots[root / 'examples/hia_bootstrap' / (name + '.hepta')]
        image, receipt = compile_stage(output, name, args.compiler, source,
            flat_observer=observer, output_extension='.flat')
        compiles[name] = receipt
        print('COMPILED', name, len(image.read_bytes()), digest(image.read_bytes()), flush=True)

    wrapper = '''
def native_environment_control(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if uint(s, 0) == 3616468919386196296:
        if arguments(s, w) == 1:
            return 1
        return 0
    if uint(s, 0) == 0:
        if request_values(w) == 1:
            return 1
        return 0
    return prepare_environment(s, o, w)
'''
    require(int.from_bytes(b'HIAARG02', 'little') == 3616468919386196296,
            'entry selector magic differs')
    source = render_assembly(launch.document(wrapper + authored['job_launch'],
        'job_launch_environment_native_controls')).encode()
    (output / 'environment_controls.hepta').write_bytes(source)
    image, receipt = compile_stage(output, 'environment_controls', args.compiler, source,
        flat_observer=observer, output_extension='.flat')
    compiles['environment_controls'] = receipt
    image_bytes = image.read_bytes()
    native = NativeHiaJsonImage(image_bytes, digest(image_bytes))
    native.admitted_source_sha256 = digest(source)
    spec = importlib.util.spec_from_file_location('hia_environment_original_tests', test_path)
    tests = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tests)
    calls = []

    def invoke(input_bytes, state):
        immutable_before = bytes(input_bytes)
        result_bytes = bytearray(128)
        ib = (ctypes.c_ubyte * len(input_bytes)).from_buffer(input_bytes)
        ob = (ctypes.c_ubyte * len(result_bytes)).from_buffer(result_bytes)
        wb = (ctypes.c_ubyte * len(state)).from_buffer(state)
        value = int(native._entry(ctypes.addressof(ib), len(input_bytes),
            ctypes.addressof(ob), len(result_bytes), ctypes.addressof(wb), len(state)))
        require(input_bytes == immutable_before, 'native control modified read-only input')
        require(value <= 0xffffffff, 'native control returned a noncanonical u32')
        return value

    class NativeFixture(tests.LaunchFixture):
        def call(self, name, *arguments):
            require(not arguments and name in ('request_values', 'prepare_environment'),
                    'unexpected policy control entry')
            input_bytes = bytearray(self.input)
            struct.pack_into('<Q', input_bytes, 0, int(name == 'prepare_environment'))
            input_sha = digest(input_bytes)
            value = invoke(input_bytes, self.state)
            calls.append({'function': name, 'returncode': value,
                          'input_sha256': input_sha, 'input_bytes': len(input_bytes)})
            return value

    class NativeEnvironmentTests(tests.ExplicitJobEnvironmentTests):
        def fixture(self, **kwargs):
            return NativeFixture(self.checked, self.functions, **kwargs)

    suite = unittest.defaultTestLoader.loadTestsFromTestCase(NativeEnvironmentTests)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    counts = {'tests': result.testsRun, 'skipped': len(result.skipped),
              'failures': len(result.failures), 'errors': len(result.errors),
              'expected_failures': len(result.expectedFailures),
              'unexpected_successes': len(result.unexpectedSuccesses)}
    passed = (counts == {'tests': 18, 'skipped': 0, 'failures': 0, 'errors': 0,
                        'expected_failures': 0, 'unexpected_successes': 0}
              and result.wasSuccessful() and len(calls) == 109)
    entry_rows = []
    for count, size, argc, expected in [
        (0, 4, 3, 1), (62, 4, 3, 1), (63, 4, 3, 1), (64, 4, 3, 1),
        (66, 4, 3, 1), (128, 4, 3, 1), (129, 4, 3, 0),
        (1, 8192, 3, 1), (1, 8193, 3, 0), (66, 4, 4, 1), (66, 4, 2, 0),
    ]:
        argv = [b'launcher', b'/tmp/jobs/job', b'{}']
        argv = argv + [b'detached'] if argc == 4 else argv[:argc]
        strings = argv + [b'A=' + b'v' * (size - 2)] * count
        packet = bytearray(struct.pack('<8s3Q', b'HIAARG02', argc, count, 0))
        packet += b''.join(struct.pack('<Q', len(value)) + value + b'\0' for value in strings)
        struct.pack_into('<Q', packet, 24, len(packet))
        value = invoke(packet, bytearray(18 << 20))
        entry_rows.append({'inherited_count': count, 'string_bytes': size,
                           'argc': argc, 'result': value, 'expected': expected})
        passed = passed and value == expected
    for path, before in snapshots.items():
        require(path.read_bytes() == before, 'source changed during qualification: ' + str(path))
    require(args.compiler.read_bytes() == compiler_bytes, 'compiler changed during qualification')
    require(args.cold_report.read_bytes() == cold_bytes, 'cold report changed during qualification')
    require(qualifier_path.read_bytes() == qualifier_bytes, 'qualifier changed during qualification')
    source_hashes = {str(path.relative_to(root)): digest(value) for path, value in snapshots.items()}
    report = {
        'schema': 'hia.job-explicit-environment-native-controls.v1',
        'scope': 'THREE_COMPILED_POLICIES_AND_ORIGINAL_18_NATIVE_POLICY_CONTROLS',
        'passed': passed, **counts, 'native_calls': len(calls), 'calls': calls,
        'entry_argument_controls': entry_rows, 'entry_native_calls': len(entry_rows),
        'elapsed_seconds': (time.monotonic_ns() - started) / 1e9,
        'compiler_sha256': compiler_sha, 'compiler_bytes': len(compiler_bytes),
        'qualifier_sha256': digest(qualifier_bytes),
        'cold_report_sha256': digest(cold_bytes), 'flat_observer_sha256': digest(observer),
        'source_sha256': source_hashes,
        'candidate_policy_sources_in_cold_manifest': all(
            cold['source_manifest'].get(name) == value for name, value in source_hashes.items()
            if name.startswith('examples/')),
        'native_control_source_sha256': digest(source),
        'native_control_image_sha256': digest(image_bytes),
        'compilation_receipts': compiles,
        'limits_unchanged': {'workload_environment_entries': 64, 'inherited_entry_limit': 128,
                             'environment_string_bytes': 8192, 'argument_count': 64},
        'vm_ordering_claimed': False,
        'installed_or_public_lifecycle_qualified': False,
    }
    (output / 'result.json').write_text(json.dumps(report, indent=2) + '\n')
    print('RESULT', passed, 'tests', counts['tests'], 'native_calls', len(calls),
          'entry_native_calls', len(entry_rows), flush=True)
    require(passed, 'complete zero-skip native environment controls failed')


if __name__ == '__main__':
    main()

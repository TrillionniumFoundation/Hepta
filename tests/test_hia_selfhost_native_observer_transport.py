"""Retained native transport comparisons with the fixed v64 observer.

Five complete controls from the integrated historical branches run through
our existing independent VM and actual native compiler fixture. The fixed
original observer and its separately qualified custody controls retain their
original files and test inventories.
"""
import platform
import shutil
import struct
import subprocess
import unittest
from unittest.mock import patch

from tests import test_hia_selfhost_native_observer as _original_controls
from tests import test_hia_selfhost_native_observer_custody as _custody_controls

_reference_observer = _custody_controls._reference_observer


def _without_clocks(value):
    if isinstance(value, dict):
        return {k: _without_clocks(v) for k, v in value.items()
                if k not in ('wall_elapsed_ns', 'native_elapsed_ns')}
    if isinstance(value, list):
        return [_without_clocks(v) for v in value]
    return value


@unittest.skipUnless(platform.system() == 'Linux' and platform.machine().lower() in ('x86_64', 'amd64')
    and shutil.which('ld'), 'Linux x86-64 bootstrap required')
class NativeObserverTransportTests(unittest.TestCase):
    setUpClass = classmethod(_original_controls.NativeObserverTests.setUpClass.__func__)
    tearDownClass = classmethod(_original_controls.NativeObserverTests.tearDownClass.__func__)
    call = _original_controls.NativeObserverTests.call

    def _transport_pair(self, name, source=b'XYZ', *, code=None, capacity=7,
                        workspace_size=1032, output_initial=None,
                        observe_trap_writes=False, fault=None):
        import tools.hia_selfhost_native_observer as current
        old = _reference_observer()
        snapshots = []
        for version, module in (('reference', old), ('candidate', current)):
            directory = self.root/(name+'-'+version)
            directory.mkdir()
            observer = directory/'observer.elf'
            observer.write_bytes(self.executable.read_bytes())
            image = directory/'image.bin'
            image.write_bytes(bytes.fromhex('b8 2a 00 00 00 c3') if code is None else code)
            actual = []
            real_execute = module.execute
            def traced_execute(executable_bytes, request, **kwargs):
                process = real_execute(executable_bytes, request, **kwargs)
                actual.append((process.returncode, len(process.stdout), len(process.stderr)))
                if fault is not None:
                    return fault(process, directory, observer, image, kwargs)
                return process
            try:
                with patch.object(module, 'execute', new=traced_execute):
                    result, output = module.invoke(directory, 'case', observer, image, source,
                        capacity=capacity, workspace_size=workspace_size, workspace_fill=90,
                        output_initial=output_initial, observe_trap_writes=observe_trap_writes)
                outcome = {'kind': 'returned', 'result': _without_clocks(result), 'output': output}
            except BaseException as exc:
                outcome = {'kind': 'raised', 'exception': type(exc).__name__,
                           'message': str(exc).replace(str(directory), '<case>')}
            self.assertEqual(len(actual), 1, (name, version))
            if outcome['kind'] == 'returned' and outcome['result']['status'] == 'protocol_failed':
                failed_raw = (directory/'case.failure-stdout.raw').read_bytes()
                self.assertEqual(outcome['result']['response_sha256'], module.digest(failed_raw))
                # The exact raw hash is checked per execution; the native
                # elapsed field makes that hash differ across actual children.
                outcome['result'].pop('response_sha256')
            retained = {p.name: p.read_bytes() for p in directory.iterdir() if p.name.endswith(
                ('.input.bin', '.output.bin', '.failure-stdout.raw', '.modified-source.bin', '.stderr.log'))}
            for filename, raw in list(retained.items()):
                if filename.endswith('.failure-stdout.raw') and len(raw) >= 24:
                    # These faults alter a known real observer response. Keep
                    # its original file and mask only the recorded clock for
                    # cross-run comparison, as for native_elapsed_ns above.
                    retained[filename] = raw[:16]+bytes(8)+raw[24:]
            snapshots.append((outcome, retained))
        self.assertEqual(snapshots[0], snapshots[1], name)
        return snapshots[1][0]

    def test_transport_native_workspace_edges_and_full_header_values_match_reference(self):
        for size in (0, 7, 8, 15, 16, 223, 224, 231, 232, 1023, 1024, 1031, 1032, 1 << 20):
            result = self._transport_pair('workspace-edge-'+str(size), workspace_size=size)
            self.assertEqual(result['kind'], 'returned')
            observed = result['result']['workspace_header']
            expected = {str(at): int.from_bytes(b'Z'*8, 'little')
                        for at in (0,8,16,24,40,48,56,64,72,80,88,96,104,112,224,248,1024)
                        if size >= at+8}
            self.assertEqual(observed, expected)

    def test_transport_source_image_observer_disk_changes_still_fail_after_real_child(self):
        for target in ('observer', 'image', 'input'):
            for mutation in ('changed', 'missing'):
                def fault(process, directory, observer, image, kwargs, target=target, mutation=mutation):
                    path = {'observer': observer, 'image': image, 'input': directory/'case.input.bin'}[target]
                    if mutation == 'changed':
                        path.write_bytes(path.read_bytes()+b'changed')
                    else:
                        path.unlink()
                    return process
                result = self._transport_pair('disk-'+target+'-'+mutation, fault=fault)
                self.assertEqual(result['kind'], 'raised')
                self.assertEqual(result['exception'], 'AssertionError' if mutation == 'changed' else 'FileNotFoundError')

    def test_transport_corrupted_actual_response_and_timeout_branches_match_reference(self):
        def injection(kind):
            def fault(process, directory, observer, image, kwargs):
                raw, stderr, returncode = process.stdout, process.stderr, process.returncode
                if kind == 'short': raw = raw[:-1]
                elif kind == 'extra': raw += b'X'
                elif kind == 'magic': raw = b'BADMAGIC'+raw[8:]
                elif kind == 'stderr': stderr = b'injected stderr'
                elif kind == 'child-status': returncode = 17
                elif kind == 'source': raw = raw[:24]+b'!'+raw[25:]
                elif kind == 'abi-status': raw = raw[:8]+struct.pack('<Q', 0xdeadbeef0000002a)+raw[16:]
                elif kind == 'timeout':
                    # A real child has already run; this injects the parent's
                    # TimeoutExpired branch without pretending 20s elapsed.
                    raise subprocess.TimeoutExpired('post-exec-timeout-control', 20,
                                                    output=raw, stderr=b'injected timeout')
                return subprocess.CompletedProcess(process.args, returncode, raw, stderr)
            return fault
        for kind in ('short', 'extra', 'magic', 'stderr', 'child-status', 'source', 'abi-status', 'timeout'):
            result = self._transport_pair('response-'+kind, fault=injection(kind))
            self.assertEqual(result['kind'], 'returned')
            if kind in ('short', 'extra', 'magic', 'stderr'):
                self.assertEqual(result['result']['status'], 'protocol_failed')
            elif kind == 'child-status':
                self.assertEqual((result['result']['status'], result['result']['returncode']), ('child_failed', 17))
            elif kind == 'source':
                self.assertFalse(result['result']['source_unchanged'])
            elif kind == 'abi-status':
                self.assertEqual(result['result']['abi_status'], 0xdeadbeef)
            else:
                self.assertEqual((result['result']['status'], result['result']['wall_limit_seconds']), ('timeout', 20))

    def test_transport_trap_capture_and_fresh_native_pids_remain_real(self):
        result = self._transport_pair('write-then-trap', code=bytes.fromhex('c6 02 63 0f 0b'),
            capacity=3, workspace_size=0, output_initial=b'ABC', observe_trap_writes=True)
        self.assertEqual((result['result']['status'], result['result']['returncode'], result['output']),
                         ('child_failed', -4, b'cBC'))
        # Linux getpid, returned directly by each new native process.
        code = bytes.fromhex('b8 27 00 00 00 0f 05 c3')
        pids = []
        for index in range(4):
            result, _ = self.call('fresh-pid-'+str(index), code, workspace_size=0)
            self.assertEqual(result['status'], 'returned')
            self.assertTrue(result['fresh_native_exec'])
            self.assertFalse(result['successor_process_reuse'])
            pids.append(result['core_u32'])
        self.assertEqual(len(set(pids)), 4)

    def test_transport_no_digest_reuse_across_changed_invocation_inputs(self):
        import tools.hia_selfhost_native_observer as current
        image = self.root/'same-path-replaced-image.bin'
        for index, source in enumerate((b'first', b'second', b'third')):
            code = b'\xb8'+struct.pack('<I', index+31)+b'\xc3'
            image.write_bytes(code)
            result, output = current.invoke(self.root, 'same-label-replaced-input', self.executable,
                image, source, capacity=3, workspace_size=8, workspace_fill=90)
            self.assertEqual(result['core_u32'], index+31)
            self.assertEqual(result['input_sha256'], current.digest(source))
            self.assertEqual(result['source_sha256'], current.digest(source))
            self.assertEqual(result['artifact_sha256'], current.digest(code))
            self.assertEqual(result['image_sha256'], current.digest(code))
            self.assertEqual(output, b'\xa5'*3)


if __name__ == "__main__":
    unittest.main()

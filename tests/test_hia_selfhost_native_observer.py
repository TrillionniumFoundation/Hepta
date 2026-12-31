"""Actual kernel execution, foreign byte ABI and legacy observation controls."""
from pathlib import Path
import platform
import shutil
import struct
import tempfile
import unittest

from tools.hia_selfhost_native_observer import frame, execute, invoke as native_invoke, independent_reference, build


@unittest.skipUnless(platform.system()=='Linux' and platform.machine().lower() in ('x86_64','amd64')
    and shutil.which('ld'), 'Linux x86-64 bootstrap required')
class NativeObserverTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools.qualify_hia_selfhost import build_seed, compile_stage, SOURCE
        cls.temp = tempfile.TemporaryDirectory(prefix='hia-native-observer-')
        cls.root = Path(cls.temp.name)
        # The VM's actual packer result is established before the seed exists.
        cls.reference = independent_reference()
        seed, _ = build_seed(cls.root)
        cls.compiler, _ = compile_stage(cls.root,'B1',seed,SOURCE.read_bytes(),image_format='seed-shared')
        cls.executable, cls.build = build(cls.root,cls.compiler,cls.reference)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def call(self,name,image,source=b'',capacity=32,workspace_size=128,workspace_fill=90):
        path = self.root/(name+'.image.bin'); path.write_bytes(image)
        return native_invoke(self.root,name,self.executable,path,source,
            capacity=capacity,workspace_size=workspace_size,workspace_fill=workspace_fill)

    def test_actual_hia_emission_matches_independent_VM_every_ELF_byte(self):
        from tools.generate_hia_native_observer import reference_image
        from tools.qualify_hia_selfhost_cli import inspect_executable
        self.assertTrue(self.reference['before_B0'])
        self.assertEqual(self.executable.read_bytes(),reference_image())
        inspected=inspect_executable(self.executable.read_bytes())
        self.assertIsInstance(inspected,dict)
        self.assertFalse(self.build['whole_stack_rewritten_in_hia'])

    def test_exact_full_foreign_return_source_output_and_workspace_observations(self):
        from tools.qualify_hia_selfhost import invoke
        # Arbitrary full 64-bit return, with the ABI-status half observable.
        code=bytes.fromhex('48 b8 2a 00 00 00 ef be ad de c3')
        for n,source in enumerate((b'',b'A\0\xff'*137)):
            for capacity in (0,1,257):
                for fill in (0,90,255):
                    name='paired-'+str(n)+'-'+str(capacity)+'-'+str(fill)
                    result,output=self.call(name,code,source,capacity,1032,fill)
                    original,raw=invoke(self.root,name+'-legacy',self.root/(name+'.image.bin'),source,
                        capacity=capacity,workspace_size=1032,workspace_fill=fill)
                    for key in ('status','result_u64','abi_status','core_u32','source_unchanged',
                        'output_unchanged','workspace_header','source_sha256','output_sha256','limits'):
                        self.assertEqual(result[key],original[key],(name,key))
                    self.assertEqual(output,raw)
                    self.assertTrue(result['fresh_native_exec'])
                    self.assertFalse(result['successor_process_reuse'])

    def test_source_mutation_is_actually_observed_not_assumed(self):
        # Deliberately hostile image violates the read-only source obligation.
        result,output=self.call('mutates-source',bytes.fromhex('c6 07 61 31 c0 c3'),b'XYZ')
        self.assertFalse(result['source_unchanged'])
        self.assertTrue(result['output_unchanged'])
        self.assertEqual(output,b'\xa5'*32)

    def test_native_trap_remains_real_SIGILL_and_retained_shared_capture_path(self):
        import tools.qualify_hia_selfhost as q
        result,output=self.call('actual-UD2',b'\x0f\x0b')
        self.assertEqual((result['status'],result['returncode'],output),('child_failed',-4,b''))
        # A write before trapping is observed through actual parent-owned
        # shared memory, not inferred from the native stdout protocol.
        image=self.root/'prior-store-UD2.bin';image.write_bytes(bytes.fromhex('c6 02 63 0f 0b'))
        prior=q.NATIVE_OBSERVER
        try:
            q.NATIVE_OBSERVER=self.executable
            trapped,raw=q.invoke(self.root,'retained-shared-capture',image,b'',capacity=1,
                workspace_size=0,observe_trap_writes=True)
        finally:
            q.NATIVE_OBSERVER=prior
        self.assertEqual(trapped['returncode'],-4)
        self.assertTrue(trapped['shared_output_observation']['available'])
        self.assertEqual(raw,b'c')
        self.assertEqual(trapped['transport'],'HIA-emitted-static-ELF-observer-v2')
        legacy,old=q.invoke(self.root,'legacy-shared-capture-control',image,b'',capacity=1,
            workspace_size=0,observe_trap_writes=True)
        self.assertEqual(old,raw)
        self.assertEqual(legacy['returncode'],trapped['returncode'])

    def test_real_HIA_compiler_bytes_output_and_error_counters_equal_legacy(self):
        from tools.qualify_hia_selfhost import invoke, SAMPLE
        for n,source in enumerate((SAMPLE.read_bytes(),b'invalid')):
            name='compiler-control-'+str(n)
            actual,output=native_invoke(self.root,name,self.executable,self.compiler,source,
                capacity=1<<20,workspace_size=1<<20,workspace_fill=90)
            original,raw=invoke(self.root,name+'-legacy',self.compiler,source,workspace_fill=90)
            self.assertEqual(output,raw)
            for key in ('status','result_u64','core_u32','abi_status','source_unchanged',
                        'output_unchanged','workspace_header'):
                self.assertEqual(actual[key],original[key],(n,key))

    def test_kernel_limits_and_non_dumpable_are_real_not_receipt_constants(self):
        # Linux prlimit64(0, RLIMIT_CPU, NULL, workspace) then PR_GET_DUMPABLE.
        # Store actual results into the output before returning the syscall code.
        code=bytes.fromhex('49 89 d4 4d 89 c2 31 ff 31 f6 31 d2 b8 2e 01 00 00 0f 05'
            ' 49 8b 02 49 89 04 24 49 8b 42 08 49 89 44 24 08'
            ' bf 03 00 00 00 b8 9d 00 00 00 0f 05 c3')
        # Preserve SysV r12 across this deliberately hand-authored foreign image.
        code=b'\x41\x54'+code[:-1]+b'\x41\x5c\xc3'
        result,output=self.call('kernel-limits',code,capacity=16,workspace_size=16)
        self.assertEqual(result['core_u32'],0)
        self.assertEqual(struct.unpack('<2Q',output),(10,10))

    def test_custom_preimages_and_real_post_trap_writes_match_independent_legacy_capture(self):
        from tools.qualify_hia_selfhost import invoke
        codes=[bytes.fromhex('31 c0 c3'),bytes.fromhex('c6 02 63 31 c0 c3'),bytes.fromhex('c6 02 63 0f 0b')]
        for index,code in enumerate(codes):
            image=self.root/('custom-'+str(index)+'.bin');image.write_bytes(code)
            for initial in (b'\0',b'Z\0\xff',b'\xff'*31):
                name='custom-'+str(index)+'-'+str(len(initial))
                actual,out=native_invoke(self.root,name,self.executable,image,b'input',capacity=len(initial),
                    workspace_size=128,workspace_fill=255,output_initial=initial,observe_trap_writes=True)
                old,raw=invoke(self.root,name+'-legacy',image,b'input',capacity=len(initial),workspace_size=128,
                    workspace_fill=255,output_initial=initial,observe_trap_writes=True)
                self.assertEqual(actual['status'],old['status'])
                self.assertEqual(out,raw)
                for key in ('available','initial_sha256','observed_sha256','observed_bytes','unchanged'):
                    self.assertEqual(actual['shared_output_observation'][key],old['shared_output_observation'][key])
                if index==2:self.assertEqual(actual['returncode'],-4)
                else:self.assertEqual(actual['core_u32'],old['core_u32'])

    def test_unexpected_native_stdout_is_refused_and_exact_failure_bytes_retained(self):
        # Deliberate foreign image writes caller bytes to stdout before returning.
        code=bytes.fromhex('48 89 f2 48 89 fe bf 01 00 00 00 b8 01 00 00 00 0f 05 b8 2a 00 00 00 c3')
        result,output=self.call('unexpected-stdout',code,b'injected-prefix')
        self.assertEqual(result['status'],'protocol_failed')
        self.assertEqual(output,b'')
        raw=(self.root/'unexpected-stdout.failure-stdout.raw').read_bytes()
        self.assertTrue(raw.startswith(b'injected-prefixHIAOBR02'))
        self.assertEqual(len(raw),result['response_bytes'])

    def test_shared_extent_seals_allow_real_writes_but_not_growth_or_shrink(self):
        import fcntl,os
        from tools.hia_selfhost_native_observer import shared_output,read_capture
        with shared_output(b'ABC',True) as descriptor:
            self.assertEqual(read_capture(descriptor,3),b'ABC')
            self.assertEqual(fcntl.fcntl(descriptor,getattr(fcntl,'F_GET_SEALS',1034)) & 7,7)
            for size in (0,2,4):
                with self.assertRaises(OSError):os.ftruncate(descriptor,size)
            os.pwrite(descriptor,b'Z',1)
            self.assertEqual(read_capture(descriptor,3),b'AZC')
        with self.assertRaises(OSError):fcntl.fcntl(descriptor,fcntl.F_GETFD)

    def test_prelaunch_storage_failure_does_not_leak_shared_output_descriptor(self):
        import errno
        from unittest.mock import patch
        before=len(list(Path('/proc/self/fd').iterdir()))
        image=self.root/'storage-failure-image.bin';image.write_bytes(bytes.fromhex('31 c0 c3'))
        with patch.object(Path,'write_text',side_effect=OSError(errno.ENOSPC,'injected retained storage failure')):
            with self.assertRaises(OSError):
                native_invoke(self.root,'storage-failure',self.executable,image,b'',capacity=1,
                    workspace_size=0,workspace_fill=0,output_initial=b'X',observe_trap_writes=True)
        self.assertEqual(len(list(Path('/proc/self/fd').iterdir())),before)

    def test_bad_frames_lengths_overflow_and_arguments_fail_without_output(self):
        image=self.executable.read_bytes()
        good=frame(b'\xc3',b'',0,0,0)
        bad=[b'',good[:47],b'badMAGIC'+good[8:],good+b'\0',good[:-1]]
        for index in range(5):
            altered=bytearray(good);struct.pack_into('<Q',altered,8+index*8,2**64-1);bad.append(bytes(altered))
        for value in (0,1,2,2147483648,2**64-2):
            altered=bytearray(good);struct.pack_into('<Q',altered,48,value);bad.append(bytes(altered))
        for data in bad:
            result=execute(image,data,cwd=self.root)
            self.assertEqual((result.returncode,result.stdout,result.stderr),(2,b'',b''))
        result=execute(image,good,cwd=self.root,arguments=('unexpected',))
        self.assertEqual((result.returncode,result.stdout),(64,b''))
        for values in ((b'',b'',0,0,0),(b'x',b'',True,0,0),(b'x',b'',0,0,256)):
            with self.assertRaises(ValueError):frame(*values)


    def test_disposable_compiler_observation_keeps_fixed_layout_and_full_capture(self):
        import tools.qualify_hia_selfhost as q
        source = q.SAMPLE.read_bytes()
        path, receipt = q.compile_stage(self.root, "default-child-fixed-observation",
                                       self.compiler, source,
                                       compiler_function_observation=True)
        self.assertTrue(path.is_file())
        self.assertEqual(receipt["status"], "returned")
        self.assertTrue(receipt["source_unchanged"])
        self.assertIn("compiler_function_observation", receipt)
        self.assertEqual(receipt["produced_bytes"], len(path.read_bytes()))
        self.assertEqual(receipt["produced_sha256"], q.digest(path.read_bytes()))


class NativeObserverFrameSourceTests(unittest.TestCase):
    """Wire and prelaunch controls; no native image is executed here."""

    def test_wire_bytes_and_parameter_boundaries_are_unchanged(self):
        from unittest.mock import patch
        from tools import hia_selfhost_native_observer as observer

        class ByteSubclass(bytes):
            pass

        cases = (
            (b"I", b"", 0, 0, 0, None),
            (b"\0I\xff", b"\xffS\0", 17, 1024, 90, 3),
            (ByteSubclass(b"I"), ByteSubclass(b"S"), observer.LIMIT,
             observer.LIMIT, 255, 2147483647),
            (b"I" * (4 * observer.LIMIT), b"S" * observer.LIMIT,
             observer.LIMIT, observer.LIMIT, 255, None),
        )
        for values in cases:
            image, source, capacity, workspace_size, fill, descriptor = values
            with self.subTest(image_bytes=len(image), source_bytes=len(source), descriptor=descriptor):
                with patch.object(observer.struct, "pack", side_effect=AssertionError("validation serialized a wire")):
                    self.assertIsNone(observer._validate_frame_parameters(*values))
                fields = (len(image), len(source), capacity, workspace_size, fill,
                          (1 << 64) - 1 if descriptor is None else descriptor)
                expected = b"HIAOBS02" + b"".join(value.to_bytes(8, "little") for value in fields)
                expected += image + source
                self.assertEqual(observer.frame(*values), expected)

    def test_parameter_rejections_keep_the_original_type_and_range_contract(self):
        from tools import hia_selfhost_native_observer as observer

        good = (b"I", b"S", 1, 1, 90, None)
        invalid = (
            (0, b""), (0, bytearray(b"I")), (0, "I"),
            (0, b"I" * (4 * observer.LIMIT + 1)),
            (1, bytearray(b"S")), (1, "S"), (1, b"S" * (observer.LIMIT + 1)),
            (2, True), (2, -1), (2, observer.LIMIT + 1), (2, 1.0),
            (3, True), (3, -1), (3, observer.LIMIT + 1), (3, 1.0),
            (4, True), (4, -1), (4, 256), (4, 1.0),
            (5, True), (5, 0), (5, 2), (5, 2147483648), (5, 3.0),
        )
        message = "native observer frame exceeds the unchanged byte ABI limits"
        for index, value in invalid:
            values = list(good)
            values[index] = value
            with self.subTest(field=index, value_type=type(value).__name__):
                for function in (observer._validate_frame_parameters, observer.frame):
                    with self.assertRaisesRegex(ValueError, "^" + message + "$"):
                        function(*values)

        class SourceMustNotBeInspected(bytes):
            def __len__(self):
                raise AssertionError("source inspected after the earlier image rejection")
        with self.assertRaisesRegex(ValueError, "^" + message + "$"):
            observer._validate_frame_parameters(b"", SourceMustNotBeInspected(b"S"), 1, 1, 90)

    def test_invalid_request_or_preimage_precedes_capture_and_child(self):
        from unittest.mock import patch
        from tools import hia_selfhost_native_observer as observer

        with tempfile.TemporaryDirectory(prefix="hia-observer-frame-source-") as directory:
            root = Path(directory)
            image, executable = root / "image.bin", root / "observer.bin"
            image.write_bytes(b"I")
            executable.write_bytes(b"O")
            cases = (
                (b"S", True, 1, 90, b"bad-preimage", "native observer frame"),
                (bytearray(b"S"), 1, 1, 90, b"bad-preimage", "native observer frame"),
                (b"S", 1, -1, 90, b"bad-preimage", "native observer frame"),
                (b"S", 1, 1, 90, b"bad-preimage", "output preimage"),
            )
            for source, capacity, workspace_size, fill, initial, message in cases:
                with self.subTest(message=message, source_type=type(source).__name__):
                    with patch.object(observer, "shared_output") as capture, \
                         patch.object(observer, "execute") as child, \
                         patch.object(observer, "frame", wraps=observer.frame) as serializer:
                        with self.assertRaisesRegex(ValueError, message):
                            observer.invoke(root, "refused", executable, image, source,
                                capacity=capacity, workspace_size=workspace_size, workspace_fill=fill,
                                output_initial=initial, observe_trap_writes=True)
                        capture.assert_not_called()
                        child.assert_not_called()
                        serializer.assert_not_called()
            self.assertEqual(sorted(path.name for path in root.iterdir()), ["image.bin", "observer.bin"])

    def test_invoke_serializes_once_with_the_capture_descriptor_and_revalidates(self):
        from contextlib import contextmanager
        from unittest.mock import patch
        from tools import hia_selfhost_native_observer as observer

        class StopAfterWire(Exception):
            pass

        events, retained_wire = [], []
        original_validate, original_frame = observer._validate_frame_parameters, observer.frame

        def validate(image, source, capacity, workspace_size, workspace_fill, output_fd=None):
            events.append(("validate", output_fd))
            return original_validate(image, source, capacity, workspace_size, workspace_fill, output_fd)

        @contextmanager
        def capture(initial, enabled):
            self.assertEqual((initial, enabled), (b"Z", True))
            events.append(("capture", 23))
            try:
                yield 23
            finally:
                events.append(("capture_closed", 23))

        def serialize(*values):
            events.append(("serialize", values[-1]))
            retained_wire.append(original_frame(*values))
            # Stop before request publication or any child call, never fabricate a native result.
            raise StopAfterWire

        with tempfile.TemporaryDirectory(prefix="hia-observer-frame-source-") as directory:
            root = Path(directory)
            image, executable = root / "image.bin", root / "observer.bin"
            image.write_bytes(b"I")
            executable.write_bytes(b"O")
            with patch.object(observer, "_validate_frame_parameters", side_effect=validate), \
                 patch.object(observer, "shared_output", side_effect=capture), \
                 patch.object(observer, "frame", side_effect=serialize) as serializer, \
                 patch.object(observer, "execute") as child, \
                 patch.object(observer, "read_capture") as read_capture:
                with self.assertRaises(StopAfterWire):
                    observer.invoke(root, "not-executed", executable, image, b"S",
                        capacity=1, workspace_size=1, workspace_fill=90, output_initial=b"Z")
                self.assertEqual(serializer.call_count, 1)
                child.assert_not_called()
                read_capture.assert_not_called()
            self.assertEqual(sorted(path.name for path in root.iterdir()), ["image.bin", "observer.bin"])
        self.assertEqual(events, [
            ("validate", None), ("capture", 23), ("serialize", 23),
            ("validate", 23), ("capture_closed", 23)])
        expected = b"HIAOBS02" + b"".join(value.to_bytes(8, "little") for value in (1, 1, 1, 1, 90, 23))
        self.assertEqual(retained_wire, [expected + b"IS"])


    def test_invoke_reuses_immutable_request_digests_for_returned_response(self):
        import hashlib
        import json
        import subprocess
        from unittest.mock import patch
        from tools import hia_selfhost_native_observer as observer

        # Ordinary protocol fixture; no subprocess or machine image is executed.
        image_raw, observer_raw, source = b"fixture-image", b"fixture-observer", b"fixture-source"
        expected_output, workspace = b"\x17\x05\x19\x02", b"\x5a" * 16
        fields = (len(image_raw), len(source), len(expected_output), len(workspace), 90, (1 << 64) - 1)
        expected_wire = b"HIAOBS02" + b"".join(value.to_bytes(8, "little") for value in fields)
        expected_wire += image_raw + source
        response = b"HIAOBR02" + struct.pack("<2Q", 31, 37) + source + expected_output + workspace
        original_digest = observer.digest
        with tempfile.TemporaryDirectory(prefix="hia-observer-digest-source-") as directory:
            root = Path(directory)
            image, executable = root / "image.bin", root / "observer.bin"
            image.write_bytes(image_raw)
            executable.write_bytes(observer_raw)

            def transport(executable_bytes, request, *, cwd, output_fd=None):
                self.assertEqual(executable_bytes, observer_raw)
                self.assertEqual(request, expected_wire)
                self.assertEqual(Path(cwd), root)
                self.assertIsNone(output_fd)
                return subprocess.CompletedProcess(["ordinary-protocol-fixture"], 0, response, b"")

            with patch.object(observer, "execute", side_effect=transport) as child, \
                 patch.object(observer, "digest", wraps=original_digest) as digests:
                result, output = observer.invoke(root, "returned", executable, image, source,
                    capacity=len(expected_output), workspace_size=len(workspace), workspace_fill=90)
            child.assert_called_once()
            request = json.loads((root / "returned.request.json").read_text())
            self.assertEqual(output, expected_output)
            self.assertEqual(result["status"], "returned")
            self.assertEqual((result["abi_status"], result["core_u32"]), (0, 31))
            self.assertTrue(result["source_unchanged"])
            self.assertFalse(result["output_unchanged"])
            for data, request_key, result_keys in (
                (image_raw, "image_sha256", ("image_sha256", "artifact_sha256")),
                (source, "source_sha256", ("source_sha256", "input_sha256")),
                (observer_raw, "observer_sha256", ("runner_sha256",)),
            ):
                expected = hashlib.sha256(data).hexdigest()
                self.assertEqual(request[request_key], expected)
                for key in result_keys:
                    self.assertEqual(result[key], expected)
                self.assertEqual(sum(call.args[0] == data for call in digests.call_args_list), 1)
            self.assertEqual(request["frame_sha256"], hashlib.sha256(expected_wire).hexdigest())
            self.assertEqual(result["output_sha256"], hashlib.sha256(expected_output).hexdigest())
            self.assertEqual((root / "returned.output.bin").read_bytes(), expected_output)
            self.assertEqual(json.loads((root / "returned.stdout.log").read_text()), result)
            self.assertEqual(json.loads((root / "returned.receipt.json").read_text()), result)

    def test_invoke_reuses_request_digests_for_failed_and_retained_output(self):
        from contextlib import contextmanager
        import hashlib
        import json
        import subprocess
        from unittest.mock import patch
        from tools import hia_selfhost_native_observer as observer

        # Portable capture fixture only. NativeObserverTests retain the separate
        # real memfd, trap, foreign-call and cleanup controls.
        image_raw, observer_raw, source = b"failed-image", b"failed-observer", b"failed-source"
        initial, captured = b"ABCD", b"wxyz"
        original_digest = observer.digest
        for label, returncode, response, stderr, expected_status in (
            ("child-failure", 1, b"retained failure prefix", b"fixture stderr", "child_failed"),
            ("protocol-failure", 0, b"wrong protocol", b"", "protocol_failed"),
        ):
            with self.subTest(status=expected_status), \
                 tempfile.TemporaryDirectory(prefix="hia-observer-digest-source-") as directory:
                root = Path(directory)
                image, executable = root / "image.bin", root / "observer.bin"
                image.write_bytes(image_raw)
                executable.write_bytes(observer_raw)
                capture_events = []

                @contextmanager
                def capture(preimage, enabled):
                    self.assertEqual((preimage, enabled), (initial, True))
                    capture_events.append("entered")
                    try:
                        yield 23
                    finally:
                        capture_events.append("closed")

                completed = subprocess.CompletedProcess(["ordinary-protocol-fixture"], returncode, response, stderr)
                with patch.object(observer, "shared_output", side_effect=capture), \
                     patch.object(observer, "read_capture", return_value=captured) as read_capture, \
                     patch.object(observer, "execute", return_value=completed) as child, \
                     patch.object(observer, "digest", wraps=original_digest) as digests:
                    result, output = observer.invoke(root, label, executable, image, source,
                        capacity=len(initial), workspace_size=0, workspace_fill=0,
                        output_initial=initial, observe_trap_writes=True)
                child.assert_called_once()
                self.assertEqual(child.call_args.kwargs["output_fd"], 23)
                self.assertEqual(int.from_bytes(child.call_args.args[1][48:56], "little"), 23)
                read_capture.assert_called_once_with(23, len(initial))
                self.assertEqual(capture_events, ["entered", "closed"])
                self.assertEqual(result["status"], expected_status)
                self.assertEqual(output, captured)
                request = json.loads((root / (label + ".request.json")).read_text())
                for data, request_key, result_key in (
                    (image_raw, "image_sha256", "artifact_sha256"),
                    (source, "source_sha256", "input_sha256"),
                    (observer_raw, "observer_sha256", "runner_sha256"),
                ):
                    expected = hashlib.sha256(data).hexdigest()
                    self.assertEqual(request[request_key], expected)
                    self.assertEqual(result[result_key], expected)
                    self.assertEqual(sum(call.args[0] == data for call in digests.call_args_list), 1)
                self.assertEqual(sum(call.args[0] == initial for call in digests.call_args_list), 1)
                observation = result["shared_output_observation"]
                self.assertEqual(observation["initial_sha256"], hashlib.sha256(initial).hexdigest())
                self.assertEqual(observation["observed_sha256"], hashlib.sha256(captured).hexdigest())
                self.assertEqual(observation["observed_bytes"], len(captured))
                self.assertFalse(observation["unchanged"])
                self.assertEqual((root / (label + ".output.bin")).read_bytes(), captured)
                self.assertEqual((root / (label + ".failure-stdout.raw")).read_bytes(), response)
                self.assertEqual((root / (label + ".stderr.log")).read_bytes(), stderr)
                self.assertEqual(json.loads((root / (label + ".receipt.json")).read_text()), result)

    def test_digest_reuse_is_per_invocation_and_late_custody_still_checked(self):
        import hashlib
        import json
        import subprocess
        from unittest.mock import patch
        from tools import hia_selfhost_native_observer as observer

        current = {}
        with tempfile.TemporaryDirectory(prefix="hia-observer-digest-source-") as directory:
            root = Path(directory)
            image, executable = root / "image.bin", root / "observer.bin"

            def transport(executable_bytes, request, *, cwd, output_fd=None):
                self.assertEqual(executable_bytes, current["observer"])
                fields = (len(current["image"]), len(current["source"]), 3, 0, 0, (1 << 64) - 1)
                expected = b"HIAOBS02" + b"".join(value.to_bytes(8, "little") for value in fields)
                self.assertEqual(request, expected + current["image"] + current["source"])
                self.assertIsNone(output_fd)
                if current.get("tamper"):
                    targets = {
                        "image": image, "observer": executable,
                        "source": root / (current["label"] + ".input.bin"),
                    }
                    targets[current["tamper"]].write_bytes(b"late fixture file change")
                response = b"HIAOBR02" + struct.pack("<2Q", 0, 1) + current["source"] + b"OUT"
                return subprocess.CompletedProcess(["ordinary-protocol-fixture"], 0, response, b"")

            previous_identities = None
            for version in (0, 1):
                current = {name: (name + "-version-" + str(version)).encode()
                           for name in ("image", "observer", "source")}
                label = "version-" + str(version)
                image.write_bytes(current["image"])
                executable.write_bytes(current["observer"])
                with patch.object(observer, "execute", side_effect=transport) as child:
                    result, output = observer.invoke(root, label, executable, image, current["source"],
                        capacity=3, workspace_size=0, workspace_fill=0)
                child.assert_called_once()
                self.assertEqual(output, b"OUT")
                actual = (result["artifact_sha256"], result["runner_sha256"], result["input_sha256"])
                expected = tuple(hashlib.sha256(current[name]).hexdigest()
                                 for name in ("image", "observer", "source"))
                self.assertEqual(actual, expected)
                if previous_identities is not None:
                    self.assertTrue(all(left != right for left, right in zip(previous_identities, actual)))
                previous_identities = actual
                self.assertEqual(json.loads((root / (label + ".receipt.json")).read_text()), result)

            # Fresh late ordinary-file observations; no native execution or
            # configuration-selection change is exercised by these fixtures.
            for target in ("observer", "image", "source"):
                with self.subTest(late_file=target):
                    current = {name: ("fresh-" + name).encode() for name in ("image", "observer", "source")}
                    current.update(tamper=target, label="late-" + target)
                    image.write_bytes(current["image"])
                    executable.write_bytes(current["observer"])
                    with patch.object(observer, "execute", side_effect=transport) as child:
                        with self.assertRaisesRegex(AssertionError, "^native observer or immutable inputs changed$"):
                            observer.invoke(root, current["label"], executable, image, current["source"],
                                capacity=3, workspace_size=0, workspace_fill=0)
                    child.assert_called_once()
                    self.assertFalse((root / (current["label"] + ".receipt.json")).exists())
                    self.assertTrue((root / (current["label"] + ".request.json")).is_file())



class IndependentObserverReferenceAdmissionTests(unittest.TestCase):
    @staticmethod
    def scalar(value=17):
        return (f"hia-asm.v1 hepta.hia.program.v8 observed\n"
                f"fn reference_entry() -> (u32) effects() entry(b0)\n"
                f"block b0()\n  result:u32 = const() {{\"value\":{value}}}\n"
                f"  ret(result)\nend\n").encode()

    def test_every_window_keeps_original_bytes_result_and_one_fresh_vm_admission(self):
        from unittest.mock import patch
        import hepta.hia_agent_assembly as assembly
        import hepta.hia_program_runtime as runtime
        from hepta.hia_program import execute_program
        from tools import hia_selfhost_native_observer as observer
        with patch.object(runtime, "verify_program", wraps=runtime.verify_program) as vm, \
                patch.object(assembly, "verify_program", wraps=assembly.verify_program) as front:
            actual = observer.independent_reference()
        self.assertEqual(vm.call_count, len(actual["vm_windows"]))
        self.assertEqual(front.call_count, 0)
        self.assertEqual(len({id(call.args[0]) for call in vm.call_args_list}),
                         len(actual["vm_windows"]))
        for window in actual["vm_windows"]:
            self.assertEqual(window["vm_core_sha256"], window["result"]["program_sha256"])
        def original(source):
            return execute_program(assembly.assemble_program(source), "reference_entry", [])
        with patch.object(observer, "_execute_reference_window", side_effect=original):
            expected = observer.independent_reference()
        self.assertEqual(actual, expected)

    def test_first_middle_and_last_mismatched_elf_byte_still_refused(self):
        from unittest.mock import patch
        from tools.generate_hia_native_observer import reference_image
        from tools import hia_selfhost_native_observer as observer
        image = reference_image()
        for index in (0, len(image)//2, len(image)-1):
            changed = bytearray(image); changed[index] ^= 1
            with self.subTest(byte=index), \
                    patch("tools.generate_hia_native_observer.reference_image", return_value=bytes(changed)):
                with self.assertRaisesRegex(AssertionError, "exact observer ELF window"):
                    observer.independent_reference()

    def test_syntax_and_core_refusals_keep_public_assembler_diagnostic(self):
        from hepta.hia_agent_assembly import assemble_program, HIAAssemblyRejected
        from tools.hia_selfhost_native_observer import _execute_reference_window
        bad_core = self.scalar().replace(b"ret(result)", b"ret(missing)")
        for source in (b"not assembly\n", bad_core):
            with self.subTest(source=source):
                failures = []
                for call in (assemble_program, _execute_reference_window):
                    with self.assertRaises(HIAAssemblyRejected) as caught:
                        call(source)
                    failures.append(caught.exception)
                for key in ("code", "phase", "location", "source_name", "related_values"):
                    self.assertEqual(getattr(failures[0], key, None),
                                     getattr(failures[1], key, None), key)
                self.assertEqual(str(failures[0]), str(failures[1]))

    def test_explicit_frontend_keeps_original_selection_and_refusal(self):
        from unittest.mock import patch
        from hepta.hia_agent_assembly import assemble_program
        from tools.hia_selfhost_native_observer import _execute_reference_window
        source = self.scalar()
        checked = assemble_program(source)
        with patch("hepta.hia_agent_assembly._native_assembly_selection", return_value=object()), \
                patch("hepta.hia_agent_assembly.assemble_program", return_value=checked) as selected, \
                patch("tools.hia_selfhost_references._execute_reference_assembly",
                      side_effect=AssertionError("selected frontend bypassed")):
            self.assertEqual(_execute_reference_window(source)["values"], [17])
        selected.assert_called_once_with(source)
        with patch("hepta.hia_agent_assembly._native_assembly_selection",
                   side_effect=ValueError("selected frontend refused")), \
                patch("tools.hia_selfhost_references._execute_reference_assembly") as construction:
            with self.assertRaisesRegex(ValueError, "selected frontend refused"):
                _execute_reference_window(source)
        construction.assert_not_called()

    def test_each_call_reconstructs_and_admits_changed_source(self):
        from unittest.mock import patch
        import hepta.hia_program_runtime as runtime
        from tools.hia_selfhost_native_observer import _execute_reference_window
        with patch.object(runtime, "verify_program", wraps=runtime.verify_program) as admission:
            first = _execute_reference_window(self.scalar(17))
            second = _execute_reference_window(self.scalar(29))
        self.assertEqual(first["values"], [17])
        self.assertEqual(second["values"], [29])
        self.assertNotEqual(first["program_sha256"], second["program_sha256"])
        self.assertEqual(admission.call_count, 2)
        self.assertIsNot(admission.call_args_list[0].args[0],
                         admission.call_args_list[1].args[0])



class DisposableLoaderPathTests(unittest.TestCase):
    def test_exact_bytes_text_and_path_normalization_are_preserved(self):
        from tools import hia_selfhost_child as loader
        with tempfile.TemporaryDirectory(prefix="hia-child-path-") as directory:
            root = Path(directory)
            raw = b"all-bytes\0\xff\n"
            path = root / "bytes"
            path.write_bytes(raw)
            for spelling in (str(path), str(root) + "/./bytes",
                             str(root) + "//bytes", str(path) + "/", path):
                self.assertEqual(loader._read_bytes(spelling), Path(spelling).read_bytes())
            text = root / "text"
            text.write_text("Ω\nline\r\n", encoding="utf-8")
            self.assertEqual(loader._read_text(str(text)), text.read_text())
            for spelling in (str(root / "new"), root / "new-path"):
                self.assertEqual(loader._write_bytes(spelling, memoryview(raw)), len(raw))
                self.assertEqual(Path(spelling).read_bytes(), raw)

    def test_nonstrings_never_become_fds_and_bad_write_keeps_old_bytes(self):
        from unittest.mock import patch
        from tools import hia_selfhost_child as loader
        for value in (0, 1, True, None, b"/tmp/not-a-path"):
            for function, tail in ((loader._read_bytes, ()), (loader._read_text, ()),
                                   (loader._write_bytes, (b"x",))):
                with self.subTest(value=repr(value), helper=function.__name__), \
                     patch("builtins.open", side_effect=AssertionError("opened rejected path")), \
                     self.assertRaises(TypeError):
                    function(value, *tail)
        with tempfile.TemporaryDirectory(prefix="hia-child-write-") as directory:
            path = Path(directory) / "retained"
            path.write_bytes(b"retained")
            with self.assertRaises(TypeError):
                loader._write_bytes(str(path), object())
            self.assertEqual(path.read_bytes(), b"retained")


if __name__=='__main__':
    unittest.main()

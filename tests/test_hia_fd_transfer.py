"""Independent state observations and real inherited-fd I/O; no syscall fallback."""
from __future__ import annotations
import ctypes
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import unittest

from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program_runtime import _Machine, _Owner, _View
from tools.generate_hia_fd_transfer import document
from tools.build_hia_fd_transfer import build
from tools.build_hia_json_preflight import current_sources

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'examples/hia_bootstrap/fd_transfer_policy.hepta'
INPUT_MAGIC = int.from_bytes(b'HIAFDI01', 'little')
STATE_MAGIC = int.from_bytes(b'HIAFDS01', 'little')
INVALID = 0xffffffff
INIT, ADVANCE, RESUME, CANCEL, OBSERVE = range(5)
ACTIVE, COMPLETE, EOF, AGAIN, CANCELLED, ERROR, PENDING, ZERO_WRITE = range(1, 9)
READ, WRITE = 0, 1
CANARY = bytes([0xa5]) * 16

def state(mode, total, done=0, status=ACTIVE, error=0, pending=0, fd=7, base=4096):
    return struct.pack('<10Q', STATE_MAGIC, 1, mode, fd, base, total, done, status, error, pending)

def request(action, mode, total, previous=None, observed=0, fd=7, base=4096):
    return struct.pack('<8Q', INPUT_MAGIC, action, mode, fd & 0xffffffff, base, total,
                       observed & ((1 << 64)-1), 0) + (bytes(80) if previous is None else previous)

def vm_policy(payload, capacity=80):
    checked = assemble_program(SOURCE.read_bytes())
    owners = (_Owner(-1, bytearray(payload)), _Owner(-2, bytearray([0xa5])*capacity),
              _Owner(-3, bytearray(16)))
    machine = _Machine(checked, 2000000, 16 << 20, None, 256)
    values = machine.invoke(checked.as_dict()['functions'][0],
                            [_View(owners[0], False), _View(owners[1], True), _View(owners[2], True)])
    return values[0], bytes(owners[1].data)

def observations():
    rows = []
    for mode in (READ, WRITE):
        rows.append((request(INIT, mode, 0), state(mode, 0, status=COMPLETE)))
        rows.append((request(INIT, mode, 10), state(mode, 10)))
        rows.append((request(ADVANCE, mode, 10, state(mode, 10, done=3)),
                     state(mode, 10, done=3, status=PENDING, pending=7)))
        rows.append((request(OBSERVE, mode, 10, state(mode, 10, done=3, status=PENDING, pending=7), 2),
                     state(mode, 10, done=5)))
        rows.append((request(OBSERVE, mode, 10, state(mode, 10, done=3, status=PENDING, pending=7), 7),
                     state(mode, 10, done=10, status=COMPLETE)))
        for error, expected_status, expected_error in ((4, ACTIVE, 0), (11, AGAIN, 11), (9, ERROR, 9), (28, ERROR, 28)):
            rows.append((request(OBSERVE, mode, 10, state(mode, 10, done=3, status=PENDING, pending=7), -error),
                         state(mode, 10, done=3, status=expected_status, error=expected_error)))
        rows.append((request(OBSERVE, mode, 10, state(mode, 10, done=3, status=PENDING, pending=7), 0),
                     state(mode, 10, done=3, status=EOF if mode == READ else ZERO_WRITE)))
        for blocked, error in ((AGAIN, 11), (CANCELLED, 0)):
            previous = state(mode, 10, done=3, status=blocked, error=error)
            rows.append((request(ADVANCE, mode, 10, previous), previous))
            rows.append((request(CANCEL, mode, 10, previous), state(mode, 10, done=3, status=CANCELLED)))
            rows.append((request(RESUME, mode, 10, previous), state(mode, 10, done=3, status=PENDING, pending=7)))
        for action in (ADVANCE, RESUME, CANCEL):
            previous = state(mode, 10, done=10, status=COMPLETE)
            rows.append((request(action, mode, 10, previous), previous))
        for total in (1, 65535, 65536, 65537, (1 << 63)-1):
            rows.append((request(ADVANCE, mode, total, state(mode, total)),
                         state(mode, total, status=PENDING, pending=min(total, 65536))))
        rows.append((request(ADVANCE, mode, (1 << 63)-1,
                             state(mode, (1 << 63)-1, done=(1 << 63)-2)),
                     state(mode, (1 << 63)-1, done=(1 << 63)-2, status=PENDING, pending=1)))
    return rows

def refusals():
    good = request(ADVANCE, READ, 10, state(READ, 10))
    rows = [b'', good[:-1], good+b'\0',
            request(INIT, READ, 10, state(READ, 10)),
            request(ADVANCE, READ, 10, state(READ, 10, status=PENDING, pending=10)),
            request(OBSERVE, READ, 10, state(READ, 10), 1),
            request(OBSERVE, READ, 10, state(READ, 10, status=PENDING, pending=10), 11),
            request(OBSERVE, READ, 10, state(READ, 10, status=PENDING, pending=10), -4096),
            request(INIT, 2, 10), request(INIT, READ, 1 << 63),
            request(INIT, READ, 10, base=(1 << 64)-5),
            request(ADVANCE, READ, 0, state(READ, 0)),
            request(ADVANCE, WRITE, 10, state(WRITE, 10, status=EOF)),
            request(ADVANCE, READ, 10, state(READ, 10, status=ZERO_WRITE)),
            request(ADVANCE, READ, 10, state(READ, 10, status=AGAIN, error=0)),
            request(ADVANCE, READ, 10, state(READ, 10, status=CANCELLED, error=11)),
            request(ADVANCE, READ, 10, state(READ, 10, status=ERROR, error=4)),
            request(ADVANCE, READ, 10, state(READ, 10, status=ERROR, error=11)),
            request(ADVANCE, READ, 10, state(READ, 10, status=ERROR, error=4096)),
            request(ADVANCE, READ, 10, state(READ, 10, done=10, status=COMPLETE, pending=1)),
            request(OBSERVE, READ, 10, state(READ, 10, status=PENDING, pending=9), 1)]
    for offset, value in ((0, 0), (8, 5), (16, 1), (24, 8), (32, 4097), (40, 11),
                          (48, 1), (56, 1), (64, 0), (72, 2), (112, 11),
                          (120, 0), (128, 1), (136, 1)):
        changed = bytearray(good); struct.pack_into('<Q', changed, offset, value); rows.append(bytes(changed))
    return rows

class FdTransferSourceTests(unittest.TestCase):
    def test_generated_source_and_independent_complete_state_observations(self):
        self.assertEqual(SOURCE.read_text(), render_assembly(document()))
        for payload, expected in observations():
            with self.subTest(payload=payload.hex()):
                self.assertEqual(vm_policy(payload), (80, expected))

    def test_invalid_inputs_and_output_capacity_are_atomic(self):
        for payload in refusals():
            with self.subTest(payload=payload.hex()):
                self.assertEqual(vm_policy(payload), (INVALID, bytes([0xa5])*80))
        self.assertEqual(vm_policy(request(INIT, READ, 1), 79),
                         (0xfffffffd, bytes([0xa5])*79))

    def test_unqualified_builder_refuses_before_creating_output(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name); compiler = root/'compiler'; cold = root/'cold.json'
            compiler.write_bytes(b'not a qualified compiler'); cold.write_text('{}')
            with self.assertRaises(ValueError):
                build(root/'output', compiler, cold)
            self.assertFalse((root/'output').exists())

class FdTransferNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Independent exact VM state bytes precede every native seed/build.
        for payload, expected in observations():
            if vm_policy(payload) != (80, expected):
                raise AssertionError('independent state observation failed')
        evidence = os.environ.get('HEPTA_HIA_FD_TRANSFER_EVIDENCE')
        if evidence:
            cls.root = Path(evidence)
            if not cls.root.is_absolute():
                raise AssertionError('native evidence must be a fresh absolute directory')
            cls.root.mkdir(mode=0o700)
            cls.temp = None
        else:
            cls.temp = tempfile.TemporaryDirectory(prefix='hia-fd-transfer-')
            cls.root = Path(cls.temp.name)
        cold_value = os.environ.get('HEPTA_HIA_FD_TRANSFER_COLD_REPORT')
        if not cold_value:
            raise AssertionError('a fresh matching-source cold report is required')
        cold = Path(cold_value)
        outer = json.loads(cold.read_bytes())
        nested = json.loads(Path(outer['nested_report']).read_bytes())
        compiler = Path(nested['generations'][-1]['produced_image'])
        cls.record = build(cls.root/'build', compiler, cold)
        cls.report = json.loads(cls.record.read_bytes())
        cls.library = ctypes.CDLL(str(cls.root/'build/libhia_fd_transfer_v1.so'))
        cls.entry = cls.library.hia_fd_transfer_v1
        cls.entry.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32,
                             ctypes.c_int32, ctypes.c_void_p, ctypes.c_uint64]
        cls.entry.restype = ctypes.c_uint32
        # The independently inspected, exact HIA object is also called directly.
        policy_library = cls.root/'policy.so'
        subprocess.run(['ld', '-shared', '-z', 'defs', '-z', 'noexecstack', '--build-id=none',
                        str(cls.root/'build/fd-transfer-policy.o'), '-o', str(policy_library)], check=True)
        cls.policy_identity = {'sha256': sha256(policy_library.read_bytes()).hexdigest(),
                               'bytes': policy_library.stat().st_size}
        cls.policy_library = ctypes.CDLL(str(policy_library))
        cls.policy = cls.policy_library.f0
        cls.policy.argtypes = [ctypes.c_void_p, ctypes.c_uint64, ctypes.c_void_p, ctypes.c_uint64,
                              ctypes.c_void_p, ctypes.c_uint64]
        cls.policy.restype = ctypes.c_uint32

    @classmethod
    def tearDownClass(cls):
        for name, identity in cls.report['artifacts'].items():
            raw = (cls.root/'build'/name).read_bytes()
            if sha256(raw).hexdigest() != identity['sha256'] or len(raw) != identity['bytes']:
                raise AssertionError('native artifact changed during observation')
        policy = cls.root/'policy.so'
        if (sha256(policy.read_bytes()).hexdigest() != cls.policy_identity['sha256']
                or policy.stat().st_size != cls.policy_identity['bytes']
                or current_sources() != cls.report['source_manifest']):
            raise AssertionError('native policy or source custody changed during observation')
        custody = {'schema': 'hepta.hia.inherited-fd-transfer-observation-custody.v1',
                   'source_and_artifacts_unchanged': True,
                   'build_record_sha256': sha256(cls.record.read_bytes()).hexdigest(),
                   'compiler_sha256': cls.report['compiler_sha256'],
                   'cold_report_sha256': cls.report['cold_report_sha256'],
                   'artifacts': cls.report['artifacts'], 'direct_policy': cls.policy_identity,
                   'complete_unittest_result_still_required': True}
        (cls.root/'observation-custody.json').write_text(json.dumps(custody, indent=2)+'\n')
        if cls.temp is not None:
            cls.temp.cleanup()

    def owned_state(self):
        raw = ctypes.create_string_buffer(CANARY + bytes(80) + CANARY, 112)
        return raw, ctypes.addressof(raw)+16

    def owned_buffer(self, payload):
        raw = ctypes.create_string_buffer(CANARY + payload + CANARY, len(payload)+32)
        return raw, ctypes.addressof(raw)+16

    def words(self, raw):
        self.assertEqual(raw.raw[:16], CANARY); self.assertEqual(raw.raw[-16:], CANARY)
        return struct.unpack('<10Q', raw.raw[16:96])

    def call(self, raw, pointer, action, mode, fd, buffer, size):
        result = self.entry(pointer, action, mode, fd, buffer, size)
        words = self.words(raw)
        if result != INVALID:
            self.assertEqual(result, words[7])
            self.assertNotEqual(result, PENDING)
        return result

    def drive(self, raw, pointer, mode, fd, buffer, size):
        for _ in range(1000):
            result = self.call(raw, pointer, ADVANCE, mode, fd, buffer, size)
            if result != ACTIVE:
                return result
        self.fail('bounded test transfer did not complete')

    def test_native_policy_complete_bytes_match_independent_VM_and_refusal_canaries(self):
        for payload, expected in observations():
            inp = ctypes.create_string_buffer(payload, len(payload))
            out = ctypes.create_string_buffer(CANARY + bytes([0xa5])*80 + CANARY, 112)
            work = ctypes.create_string_buffer(16)
            result = self.policy(ctypes.addressof(inp), len(payload), ctypes.addressof(out)+16,
                                 80, ctypes.addressof(work), 16)
            self.assertEqual(result, 80); self.assertEqual(out.raw, CANARY+expected+CANARY)
        for payload in refusals():
            inp = ctypes.create_string_buffer(payload, max(1, len(payload)))
            out = ctypes.create_string_buffer(bytes([0xa5])*112, 112)
            work = ctypes.create_string_buffer(16)
            result = self.policy(ctypes.addressof(inp), len(payload), ctypes.addressof(out)+16,
                                 80, ctypes.addressof(work), 16)
            self.assertEqual(result, INVALID); self.assertEqual(out.raw, bytes([0xa5])*112)

        payload = request(INIT, READ, 1)
        inp = ctypes.create_string_buffer(payload, len(payload))
        out = ctypes.create_string_buffer(bytes([0xa5])*112, 112)
        work = ctypes.create_string_buffer(16)
        result = self.policy(ctypes.addressof(inp), len(payload), ctypes.addressof(out)+16,
                             79, ctypes.addressof(work), 16)
        self.assertEqual(result, 0xfffffffd); self.assertEqual(out.raw, bytes([0xa5])*112)

    def test_regular_file_exact_read_offset_and_empty_buffer_are_preserved(self):
        payload = bytes(range(256))*700
        with tempfile.TemporaryFile() as file:
            file.write(b'prefix!'+payload+b'suffix'); file.flush(); file.seek(7)
            raw, ptr = self.owned_state(); buf, bp = self.owned_buffer(bytes([0xa5])*len(payload))
            self.assertEqual(self.call(raw, ptr, INIT, READ, file.fileno(), bp, len(payload)), ACTIVE)
            self.assertEqual(self.drive(raw, ptr, READ, file.fileno(), bp, len(payload)), COMPLETE)
            self.assertEqual(buf.raw, CANARY+payload+CANARY)
            self.assertEqual(os.lseek(file.fileno(), 0, os.SEEK_CUR), 7+len(payload))
            for action in (ADVANCE, ADVANCE, RESUME, CANCEL):
                self.assertEqual(self.call(raw, ptr, action, READ, file.fileno(), bp, len(payload)), COMPLETE)
                self.assertEqual(os.lseek(file.fileno(), 0, os.SEEK_CUR), 7+len(payload))
        for mode in (READ, WRITE):
            raw, ptr = self.owned_state()
            self.assertEqual(self.call(raw, ptr, INIT, mode, -1, None, 0), COMPLETE)
            self.assertEqual(self.call(raw, ptr, ADVANCE, mode, -1, None, 0), COMPLETE)
            self.assertEqual(self.words(raw)[6], 0)

    def test_regular_file_cancel_resume_and_repeated_completion_never_repeat_bytes(self):
        payload = bytes(range(251))*900
        raw, ptr = self.owned_state(); buf, bp = self.owned_buffer(payload)
        with tempfile.TemporaryFile() as file:
            file.write(b'head'); file.flush()
            fd = file.fileno()
            self.assertEqual(self.call(raw, ptr, INIT, WRITE, fd, bp, len(payload)), ACTIVE)
            self.assertEqual(self.call(raw, ptr, ADVANCE, WRITE, fd, bp, len(payload)), ACTIVE)
            self.assertEqual(self.words(raw)[6], 65536)
            self.assertEqual(self.call(raw, ptr, CANCEL, WRITE, fd, bp, len(payload)), CANCELLED)
            self.assertEqual(self.call(raw, ptr, ADVANCE, WRITE, fd, bp, len(payload)), CANCELLED)
            self.assertEqual(os.lseek(fd, 0, os.SEEK_CUR), 4+65536)
            self.assertEqual(self.call(raw, ptr, RESUME, WRITE, fd, bp, len(payload)), ACTIVE)
            self.assertEqual(self.drive(raw, ptr, WRITE, fd, bp, len(payload)), COMPLETE)
            offset = os.lseek(fd, 0, os.SEEK_CUR)
            for action in (ADVANCE, RESUME, CANCEL):
                self.assertEqual(self.call(raw, ptr, action, WRITE, fd, bp, len(payload)), COMPLETE)
            self.assertEqual(os.lseek(fd, 0, os.SEEK_CUR), offset)
            file.seek(0); self.assertEqual(file.read(), b'head'+payload)
            previous = raw.raw
            self.assertEqual(self.call(raw, ptr, ADVANCE, WRITE, fd, bp+1, len(payload)), INVALID)
            self.assertEqual(raw.raw, previous)
        self.assertEqual(buf.raw, CANARY+payload+CANARY)

    def test_real_pipe_read_AGAIN_cancel_resume_short_reads_and_EOF(self):
        read_fd, write_fd = os.pipe2(os.O_NONBLOCK)
        payload = b'A'*17+b'B'*37+b'C'*101
        raw, ptr = self.owned_state(); buf, bp = self.owned_buffer(bytes([0xa5])*len(payload))
        try:
            self.assertEqual(self.call(raw, ptr, INIT, READ, read_fd, bp, len(payload)), ACTIVE)
            self.assertEqual(self.call(raw, ptr, ADVANCE, READ, read_fd, bp, len(payload)), AGAIN)
            self.assertEqual(os.write(write_fd, payload[:17]), 17)
            self.assertEqual(self.call(raw, ptr, ADVANCE, READ, read_fd, bp, len(payload)), AGAIN)
            self.assertEqual(self.words(raw)[6], 0)
            self.assertEqual(self.call(raw, ptr, RESUME, READ, read_fd, bp, len(payload)), ACTIVE)
            self.assertEqual(self.words(raw)[6], 17)
            self.assertEqual(self.call(raw, ptr, ADVANCE, READ, read_fd, bp, len(payload)), AGAIN)
            self.assertEqual(self.call(raw, ptr, CANCEL, READ, read_fd, bp, len(payload)), CANCELLED)
            os.write(write_fd, payload[17:54])
            self.assertEqual(self.call(raw, ptr, ADVANCE, READ, read_fd, bp, len(payload)), CANCELLED)
            self.assertEqual(self.call(raw, ptr, RESUME, READ, read_fd, bp, len(payload)), ACTIVE)
            os.write(write_fd, payload[54:]); os.close(write_fd); write_fd = -1
            self.assertEqual(self.drive(raw, ptr, READ, read_fd, bp, len(payload)), COMPLETE)
            self.assertEqual(buf.raw, CANARY+payload+CANARY)
        finally:
            os.close(read_fd)
            if write_fd >= 0: os.close(write_fd)
        read_fd, write_fd = os.pipe()
        try:
            os.write(write_fd, b'short'); os.close(write_fd); write_fd = -1
            raw, ptr = self.owned_state(); buf, bp = self.owned_buffer(bytes([0xa5])*10)
            self.call(raw, ptr, INIT, READ, read_fd, bp, 10)
            self.assertEqual(self.drive(raw, ptr, READ, read_fd, bp, 10), EOF)
            self.assertEqual(self.words(raw)[6], 5)
            self.assertEqual(buf.raw, CANARY+b'short'+bytes([0xa5])*5+CANARY)
            self.assertEqual(self.call(raw, ptr, RESUME, READ, read_fd, bp, 10), EOF)
        finally:
            os.close(read_fd)
            if write_fd >= 0: os.close(write_fd)

    def test_real_pipe_short_writes_and_backpressure_resume_without_loss_or_duplication(self):
        import fcntl
        read_fd, write_fd = os.pipe2(os.O_NONBLOCK)
        try:
            capacity = fcntl.fcntl(write_fd, fcntl.F_GETPIPE_SZ)
            payload = bytes(range(256))*((capacity*3+255)//256)+b'tail'
            raw, ptr = self.owned_state(); buf, bp = self.owned_buffer(payload)
            self.call(raw, ptr, INIT, WRITE, write_fd, bp, len(payload))
            self.assertEqual(self.call(raw, ptr, ADVANCE, WRITE, write_fd, bp, len(payload)), ACTIVE)
            self.assertTrue(0 < self.words(raw)[6] < len(payload))
            self.assertEqual(self.drive(raw, ptr, WRITE, write_fd, bp, len(payload)), AGAIN)
            self.assertEqual(self.call(raw, ptr, CANCEL, WRITE, write_fd, bp, len(payload)), CANCELLED)
            received = bytearray()
            for _ in range(100):
                while True:
                    try: part = os.read(read_fd, 65536)
                    except BlockingIOError: break
                    self.assertTrue(part); received.extend(part)
                if self.words(raw)[7] == COMPLETE: break
                result = self.call(raw, ptr, RESUME, WRITE, write_fd, bp, len(payload))
                if result == ACTIVE: self.drive(raw, ptr, WRITE, write_fd, bp, len(payload))
            self.assertEqual(self.words(raw)[7], COMPLETE)
            self.assertEqual(bytes(received), payload)
            for action in (ADVANCE, RESUME):
                self.assertEqual(self.call(raw, ptr, action, WRITE, write_fd, bp, len(payload)), COMPLETE)
            with self.assertRaises(BlockingIOError): os.read(read_fd, 1)
            self.assertEqual(buf.raw, CANARY+payload+CANARY)
        finally:
            os.close(read_fd); os.close(write_fd)

    def test_actual_descriptor_and_device_errors_keep_prefix_and_errno(self):
        raw, ptr = self.owned_state(); buf, bp = self.owned_buffer(b'data')
        self.call(raw, ptr, INIT, READ, -1, bp, 4)
        self.assertEqual(self.call(raw, ptr, ADVANCE, READ, -1, bp, 4), ERROR)
        self.assertEqual(self.words(raw)[6:9], (0, ERROR, 9))
        fd = os.open('/dev/full', os.O_WRONLY)
        try:
            raw, ptr = self.owned_state(); self.call(raw, ptr, INIT, WRITE, fd, bp, 4)
            self.assertEqual(self.call(raw, ptr, ADVANCE, WRITE, fd, bp, 4), ERROR)
            self.assertEqual(self.words(raw)[6:9], (0, ERROR, 28))
            self.assertEqual(self.call(raw, ptr, RESUME, WRITE, fd, bp, 4), ERROR)
        finally: os.close(fd)
        self.assertEqual(buf.raw, CANARY+b'data'+CANARY)

    def test_pipe_hard_error_after_progress_does_not_replay_the_confirmed_prefix(self):
        import fcntl
        import signal
        read_fd, write_fd = os.pipe2(os.O_NONBLOCK)
        previous_signal = signal.signal(signal.SIGPIPE, signal.SIG_IGN)
        try:
            capacity = fcntl.fcntl(write_fd, fcntl.F_GETPIPE_SZ)
            payload = b'Z'*(capacity*2+1)
            raw, ptr = self.owned_state(); buf, bp = self.owned_buffer(payload)
            self.call(raw, ptr, INIT, WRITE, write_fd, bp, len(payload))
            self.assertEqual(self.call(raw, ptr, ADVANCE, WRITE, write_fd, bp, len(payload)), ACTIVE)
            completed = self.words(raw)[6]
            self.assertTrue(0 < completed < len(payload))
            prefix = os.read(read_fd, completed)
            self.assertEqual(prefix, payload[:completed])
            os.close(read_fd); read_fd = -1
            self.assertEqual(self.call(raw, ptr, ADVANCE, WRITE, write_fd, bp, len(payload)), ERROR)
            self.assertEqual(self.words(raw)[6:9], (completed, ERROR, 32))
            self.assertEqual(self.call(raw, ptr, RESUME, WRITE, write_fd, bp, len(payload)), ERROR)
            self.assertEqual(self.words(raw)[6], completed)
            self.assertEqual(buf.raw, CANARY+payload+CANARY)
        finally:
            signal.signal(signal.SIGPIPE, previous_signal)
            if read_fd >= 0: os.close(read_fd)
            os.close(write_fd)

    def test_independent_concurrent_owned_states(self):
        def one(index):
            payload = bytes([index])* (65536+index+1)
            raw, ptr = self.owned_state(); buf, bp = self.owned_buffer(payload)
            with tempfile.TemporaryFile() as file:
                self.call(raw, ptr, INIT, WRITE, file.fileno(), bp, len(payload))
                self.assertEqual(self.drive(raw, ptr, WRITE, file.fileno(), bp, len(payload)), COMPLETE)
                file.seek(0); self.assertEqual(file.read(), payload)
            self.assertEqual(buf.raw, CANARY+payload+CANARY)
        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(one, range(8)))

    def test_static_archive_and_actual_kernel_injected_EINTR_for_read_and_write(self):
        strace = shutil.which('strace')
        if not strace:
            self.fail('the strict native I/O gate requires strace')
        for mode in (READ, WRITE):
            with tempfile.TemporaryFile() as data, tempfile.TemporaryFile() as report:
                size = 1025
                payload = bytes([0x39 if mode == READ else 0x6b])*size
                if mode == READ: data.write(payload); data.flush(); data.seek(0)
                source = self.root/('eintr-'+str(mode)+'.S')
                source.write_text(native_fixture(mode, data.fileno(), report.fileno(), size))
                obj = source.with_suffix('.o'); binary = source.with_suffix('.bin')
                subprocess.run(['as', '--64', str(source), '-o', str(obj)], check=True)
                subprocess.run(['ld', '-z', 'noexecstack', '--build-id=none', str(obj),
                                str(self.root/'build/libhia_fd_transfer_v1.a'), '-o', str(binary)], check=True)
                trace = source.with_suffix('.strace')
                call = 'read' if mode == READ else 'write'
                result = subprocess.run([strace, '-qq', '-o', str(trace),
                    '-e', 'inject='+call+':error=EINTR:when=1', str(binary)],
                    pass_fds=(data.fileno(), report.fileno()), capture_output=True, timeout=10, env={'PATH':''})
                self.assertEqual((result.returncode, result.stdout, result.stderr), (0, b'', b''))
                report.seek(0); observed = report.read()
                self.assertEqual(len(observed), 80+size)
                self.assertEqual(struct.unpack('<10Q', observed[:80])[6:9], (size, COMPLETE, 0))
                self.assertEqual(observed[80:], payload)
                data.seek(0); self.assertEqual(data.read(), payload)
                trace_text = trace.read_text()
                self.assertEqual(trace_text.count('(INJECTED)'), 1)
                self.assertIn('EINTR', trace_text)
                self.assertNotIn('openat(', trace_text)

def native_fixture(mode, descriptor, report, size):
    return f'''
.text
.globl _start
_start:
    lea state(%rip), %rdi
    xor %esi, %esi
    mov ${mode}, %edx
    mov ${descriptor}, %ecx
    lea buffer(%rip), %r8
    mov ${size}, %r9
    call hia_fd_transfer_v1
.Ladvance:
    cmp $1, %eax
    jne .Lfinished
    lea state(%rip), %rdi
    mov $1, %esi
    mov ${mode}, %edx
    mov ${descriptor}, %ecx
    lea buffer(%rip), %r8
    mov ${size}, %r9
    call hia_fd_transfer_v1
    jmp .Ladvance
.Lfinished:
    cmp $2, %eax
    jne .Lfail
    mov $1, %eax
    mov ${report}, %edi
    lea state(%rip), %rsi
    mov $80, %edx
    syscall
    cmp $80, %rax
    jne .Lfail
    mov $1, %eax
    mov ${report}, %edi
    lea buffer(%rip), %rsi
    mov ${size}, %edx
    syscall
    cmp ${size}, %rax
    jne .Lfail
    xor %edi, %edi
    mov $60, %eax
    syscall
.Lfail:
    mov $1, %edi
    mov $60, %eax
    syscall
.data
.p2align 4
state: .zero 80
buffer: .fill {size},1,0x6b
.section .note.GNU-stack,"",@progbits
'''

if __name__ == '__main__':
    unittest.main()

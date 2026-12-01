"""Observe native ownership of real descriptors across explicit clock returns.

The four descriptor creation operations use the actual kernel. Only the next
clock/close return is injected at the HIA continuation boundary. This does not
claim a kernel fault or a matching-source whole-cold qualification.
"""
from __future__ import annotations

import argparse
import ctypes
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import struct

from hepta.hia_json_preflight_native import NativeHiaJsonImage
from tools.generate_hia_mcp_request_audit_common import C
from tools.generate_hia_mcp_request_audit_index import C as IC

ROOT = Path(__file__).resolve().parents[1]
MASK = (1 << 64)-1
SPECS = (
    ('index-tmpfile', 18, 1), ('index-duplicate', 18, 50),
    ('archive-inotify', 16, 4), ('archive-directory', 16, 9),
)


class Machine:
    def __init__(self, images):
        self.images = images
        self.size = C['STATE_BYTES']
        self.storage = ctypes.create_string_buffer(self.size+64)
        self.base = ctypes.addressof(self.storage)+32
        self.source = ctypes.create_string_buffer(1)
        self.output = ctypes.create_string_buffer(96)
        self.frame = C['FRAMES']+C['FRAME_BYTES']

    def put(self, at, value):
        struct.pack_into('<Q', self.storage, 32+at, value & MASK)

    def get(self, at):
        return struct.unpack_from('<Q', self.storage, 32+at)[0]

    def read(self, at, size):
        return ctypes.string_at(self.base+at, size)

    def reset(self, module, phase, result, root_fd, old_fd, clock):
        ctypes.memset(self.storage, 0, self.size+64)
        ctypes.memset(self.base-32, 0xa5, 32)
        ctypes.memset(self.base+self.size, 0xa5, 32)
        old = bytearray((i*37+11) & 255 for i in range(IC['I_TREE_BYTES']))
        for at, value in [(0, 0), (8, 5), (16, 99), (24, 321),
                          (80, 0), (176, 7), (184, 2)]:
            struct.pack_into('<Q', old, at, value)
        ctypes.memmove(self.base+IC['I_TREE_STATE'], bytes(old), len(old))
        for at, value in [(16, module), (0, phase), (8, result), (32, 1),
                          (self.frame, C['M_RESPONSE']), (self.frame+8, 0),
                          (self.frame+16, 0), (self.frame+160, MASK),
                          (self.frame+168, MASK), (C['LOCKED'], 1),
                          (C['ROOTFD'], root_fd), (C['LEGACYFD'], root_fd),
                          (C['INPUT']+256, 100 if clock == 'expired' else 103),
                          (IC['I_DISK_FD'], old_fd), (IC['I_DISK_READY'], 1),
                          (IC['I_NEW_FD'], MASK), (IC['I_WATCH'], MASK),
                          (IC['I_FORCE_REBUILD'], 1 if module == 18 else 0)]:
            self.put(at, value)
        return bytes(old)

    def run(self, *, clock, new_fd, close_result):
        actions = []
        closed = []
        clocks = 0
        for _ in range(64):
            module = self.get(16)
            if module == C['M_RESPONSE']:
                return {'actions': actions, 'closed': closed, 'clocks': clocks}
            assert module in self.images, ('unexpected module', module)
            ctypes.memset(self.output, 0xa7, 96)
            status = self.images[module]._entry(
                self.source, 0, self.output, 64, self.base, self.size)
            assert self.output.raw[64:] == b'\xa7'*32
            assert self.read(-32, 32) == self.read(self.size, 32) == b'\xa5'*32
            if status == 6:
                continue
            assert status == 1, ('unexpected action', status, self.get(0))
            words = list(struct.unpack_from('<8Q', self.output))
            actions.append(words)
            if words[0] == 228:
                assert words[1] == 1 and words[2]+16 <= self.size
                clocks += 1
                self.put(words[2], 100)
                self.put(words[2]+8, 0)
                self.put(8, MASK-4 if clock == 'failure' else 0)
            else:
                assert words[0] == 3, ('business action after refused clock', words)
                descriptor = words[1]
                assert new_fd is not None and descriptor == new_fd, ('borrowed close', words)
                assert descriptor not in closed, ('repeated close', words)
                os.close(descriptor)
                closed.append(descriptor)
                self.put(8, close_result)
        raise AssertionError('continuation bound exceeded')

    def cleanup_index(self, **kwargs):
        for at, value in [(16, 18), (0, 0), (8, 0), (32, 1),
                          (self.frame, C['M_RESPONSE']), (self.frame+8, 0),
                          (self.frame+16, 3)]:
            self.put(at, value)
        return self.run(**kwargs)


def alive(fd):
    try:
        value = os.fstat(fd)
    except OSError:
        return None
    return [value.st_dev, value.st_ino, value.st_mode, value.st_size]


def create_fd(kind, root_fd, old_fd):
    if kind == 'index-tmpfile':
        return os.open('.', os.O_TMPFILE | os.O_RDWR | os.O_CLOEXEC | os.O_NOFOLLOW,
                       0o600, dir_fd=root_fd)
    if kind == 'index-duplicate':
        return fcntl.fcntl(old_fd, fcntl.F_DUPFD_CLOEXEC, 3)
    if kind == 'archive-inotify':
        libc = ctypes.CDLL(None, use_errno=True)
        libc.inotify_init1.argtypes = [ctypes.c_int]
        libc.inotify_init1.restype = ctypes.c_int
        result = libc.inotify_init1(os.O_NONBLOCK | os.O_CLOEXEC)
        if result < 0:
            raise OSError(ctypes.get_errno(), 'inotify_init1')
        return result
    assert kind == 'archive-directory'
    return os.open('.', os.O_DIRECTORY | os.O_CLOEXEC | os.O_NOFOLLOW,
                   dir_fd=root_fd)


def one_case(machine, spec, root_fd, old_fd, *, clock, close_result=0,
             error=None, alias=False, small_fd=None):
    kind, module, phase = spec
    owned = None
    before_old, before_root = alive(old_fd), alive(root_fd)
    old_bytes = os.pread(old_fd, 64, 0)
    label = '-'.join([kind, clock, 'close-'+str(close_result),
                      'errno-'+str(error), 'alias-'+str(alias), 'small-'+str(small_fd)])
    try:
        if error is not None:
            result = (-error) & MASK
        elif alias:
            result = old_fd
        else:
            if small_fd is not None:
                assert kind == 'index-tmpfile' and small_fd in (0, 1, 2)
                os.close(small_fd)
            owned = create_fd(kind, root_fd, old_fd)
            if small_fd is not None:
                assert owned == small_fd, (owned, small_fd)
            result = owned
        old_state = machine.reset(module, phase, result, root_fd, old_fd, clock)
        first = machine.run(clock=clock, new_fd=owned, close_result=close_result)
        reason = machine.get(96)
        second = {'actions': [], 'closed': [], 'clocks': 0}
        if module == 18:
            assert machine.get(48) == MASK
            second = machine.cleanup_index(clock=clock, new_fd=owned,
                                           close_result=close_result)
        closed = first['closed']+second['closed']
        expected_reason = 37 if clock == 'expired' else 38
        checks = {
            'original_refusal_reason': reason == expected_reason,
            'one_clock_no_extension': first['clocks'] == 1 and second['clocks'] == 0,
            'each_new_descriptor_closed_once': closed == ([] if owned is None else [owned]),
            'new_descriptor_not_live': owned is None or alive(owned) is None,
            'old_descriptor_alive': alive(old_fd) == before_old,
            'old_file_unchanged': os.pread(old_fd, 64, 0) == old_bytes,
            'held_root_alive': alive(root_fd) == before_root,
            'old_committed_context_unchanged': machine.read(IC['I_TREE_STATE'], len(old_state)) == old_state,
            'index_new_ownership_released': machine.get(IC['I_NEW_READY']) == 0 and machine.get(IC['I_NEW_FD']) == MASK,
            'archive_local_ownership_released': module != 16 or (
                machine.get(machine.frame+160) == MASK and machine.get(machine.frame+168) == MASK),
        }
        return {'case': label, 'passed': all(checks.values()), 'checks': checks,
                'kernel_created_descriptor': owned, 'returned_value': result,
                'reason': reason, 'native_actions': first['actions']+second['actions']}
    except Exception as error:
        return {'case': label, 'passed': False, 'error': repr(error),
                'kernel_created_descriptor': owned}
    finally:
        # A failing before-image can leave the real descriptor alive. This is
        # observer cleanup, recorded separately from the native close plans.
        if owned is not None and alive(owned) is not None:
            os.close(owned)


def isolated_small_case(machine, spec, root_fd, old_fd, **kwargs):
    read_fd, write_fd = os.pipe2(os.O_CLOEXEC)
    child = os.fork()
    if child == 0:
        os.close(read_fd)
        try:
            row = one_case(machine, spec, root_fd, old_fd, **kwargs)
        except BaseException as error:
            row = {'case': repr(kwargs), 'passed': False, 'error': repr(error)}
        data = json.dumps(row).encode()
        while data:
            data = data[os.write(write_fd, data):]
        os.close(write_fd)
        os._exit(0)
    os.close(write_fd)
    raw = bytearray()
    while block := os.read(read_fd, 65536):
        raw.extend(block)
    os.close(read_fd)
    _, status = os.waitpid(child, 0)
    assert status == 0 and raw, ('isolated observer child', status)
    return json.loads(raw)


def qualify(build, output):
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    raw_report = (build/'qualification.json').read_bytes()
    construction = json.loads(raw_report)
    images = {}
    selected = {}
    source_before = {}
    for name, expected in construction['sources'].items():
        raw = (ROOT/name).read_bytes()
        assert sha256(raw).hexdigest() == expected, name
        source_before[name] = expected
    for role, module in [('index', 18), ('archive_query', 16)]:
        part = construction['parts'][role]
        raw = (build/(role+'.flat')).read_bytes()
        assert len(raw) == part['flat_bytes'] and sha256(raw).hexdigest() == part['flat_sha256']
        assert sha256((ROOT/part['source']).read_bytes()).hexdigest() == part['source_sha256']
        images[module] = NativeHiaJsonImage(raw, sha256(raw).hexdigest())
        selected[role] = dict(part)
    report = {'schema': 'hepta.hia.metadata-late-fd-native-controls.v1', 'passed': False,
              'construction_sha256': sha256(raw_report).hexdigest(), 'images': selected,
              'observer_sha256': sha256(Path(__file__).read_bytes()).hexdigest(),
              'descriptor_creation_uses_real_kernel': True,
              'clock_and_close_returns_are_explicit_injections': True,
              'kernel_fault_injection_claimed': False, 'query_budget_seconds': 3,
              'checks': []}
    fixture = output/'fixture'
    fixture.mkdir(mode=0o700)
    root_fd = os.open(fixture, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    old_fd = os.open(output/'old-held-index', os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_CLOEXEC, 0o600)
    os.write(old_fd, b'old-committed-index-identity\n')
    machine = Machine(images)
    try:
        for spec in SPECS:
            for clock in ('expired', 'failure'):
                for close_result in (0, MASK-3):
                    report['checks'].append(one_case(machine, spec, root_fd, old_fd,
                                                    clock=clock, close_result=close_result))
                for error in (4, 11, 24):
                    report['checks'].append(one_case(machine, spec, root_fd, old_fd,
                                                    clock=clock, error=error))
        for spec in SPECS[:2]:
            for clock in ('expired', 'failure', 'live'):
                report['checks'].append(one_case(machine, spec, root_fd, old_fd,
                                                clock=clock, alias=True))
        for small_fd in (0, 1, 2):
            for clock in ('expired', 'failure', 'live'):
                report['checks'].append(isolated_small_case(
                    machine, SPECS[0], root_fd, old_fd, clock=clock, small_fd=small_fd))
        source_after = {name: sha256((ROOT/name).read_bytes()).hexdigest()
                        for name in source_before}
        assert source_after == source_before
        report['source_pins_unchanged'] = True
        report['passed_checks'] = sum(row['passed'] for row in report['checks'])
        report['passed'] = report['passed_checks'] == len(report['checks'])
        return report
    finally:
        os.close(old_fd)
        os.close(root_fd)
        (output/'qualification.json').write_text(json.dumps(report, indent=2, sort_keys=True)+'\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    report = qualify(args.build.resolve(), args.output.resolve())
    print(json.dumps({'passed': report['passed'], 'passed_checks': report['passed_checks'],
                      'checks': len(report['checks'])}))
    raise SystemExit(0 if report['passed'] else 1)


if __name__ == '__main__':
    main()

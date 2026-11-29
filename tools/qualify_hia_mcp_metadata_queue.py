"""Native collector controls for queued metadata within the original window.

Only clock and prior validated receive continuations are supplied by this
observer. Production bytes make each collection/defer/freeze decision. This is
not a socket authentication or a complete cold qualification; the unchanged
real-kernel and public transport suites cover those boundaries separately.
"""
from __future__ import annotations

import argparse
import ctypes
from hashlib import sha256
import json
from pathlib import Path
import struct

from hepta.hia_json_preflight_native import NativeHiaJsonImage
from tools.generate_hia_mcp_request_audit_common import C
from tools.generate_hia_mcp_request_audit_batch_common import C as BC

ROOT = Path(__file__).resolve().parents[1]
MASK = (1 << 64)-1
DRAIN = (22 << 20)+192


class Machine:
    def __init__(self, image):
        self.image = image
        self.size = C['STATE_BYTES']
        self.storage = ctypes.create_string_buffer(self.size+64)
        self.base = ctypes.addressof(self.storage)+32
        self.source = ctypes.create_string_buffer(1)
        self.output = ctypes.create_string_buffer(96)
        self.actions = []

    def put(self, at, value):
        struct.pack_into('<Q', self.storage, 32+at, value & MASK)

    def get(self, at):
        return struct.unpack_from('<Q', self.storage, 32+at)[0]

    def read(self, at, size):
        return ctypes.string_at(self.base+at, size)

    def copy(self, at, raw):
        ctypes.memmove(self.base+at, raw, len(raw))

    def reset(self):
        ctypes.memset(self.storage, 0, self.size+64)
        ctypes.memset(self.base-32, 0xa5, 32)
        ctypes.memset(self.base+self.size, 0xa5, 32)
        self.actions = []

    def step(self):
        before = (self.get(16), self.get(0))
        assert before[0] == BC['M_BATCH'], before
        ctypes.memset(self.output, 0xa7, 96)
        status = self.image._entry(self.source, 0, self.output, 64,
                                   self.base, self.size)
        assert self.output.raw[64:] == b'\xa7'*32
        assert self.read(-32, 32) == self.read(self.size, 32) == b'\xa5'*32
        words = list(struct.unpack_from('<8Q', self.output)) if status == 1 else None
        self.actions.append({'before': before, 'status': status,
                             'after': [self.get(16), self.get(0)], 'syscall': words})
        return status, words

    def drive(self, now, *, clock_error=False):
        for _ in range(24):
            if self.get(16) != BC['M_BATCH']:
                return 'frozen' if self.get(16) == C['M_SESSION'] else 'error'
            if self.get(0) == 0:
                assert self.get(BC['B_RECEIVE_FLAGS']) == 64
                assert self.get(BC['B_RECEIVE_NEXT']) == 17
                return 'receive-nonblocking'
            status, words = self.step()
            if status == 6:
                continue
            assert status == 1, (status, words)
            if words[0] == 228:
                # The freeze clock belongs to session, not collector.
                if self.get(16) != BC['M_BATCH']:
                    return 'frozen'
                self.put(words[2], now//1_000_000_000)
                self.put(words[2]+8, now%1_000_000_000)
                self.put(8, MASK-4 if clock_error else 0)
                continue
            if words[0] == 271:
                return 'wait-original-window'
            raise AssertionError(('unexpected collector syscall', words))
        raise AssertionError('collector continuation bound exceeded')

    def begin(self, kind, entered, now, *, hint=1, deadline=None, clock_error=False):
        self.reset()
        packet = frame(kind, entered, entered+3_000_000_000 if deadline is None else deadline, 0)
        self.copy(C['INPUT'], packet)
        for at, value in [(0, 100), (16, BC['M_BATCH']), (C['CURRENT_PHASE'], kind),
                          (BC['B_PEER'], 91), (BC['B_ARCHIVE_LARGE'], hint),
                          (BC['B_USAGE_LARGE'], hint)]:
            self.put(at, value)
        outcome = self.drive(now, clock_error=clock_error)
        assert self.read(BC['B_MEMBERS'], 512) == packet
        assert self.get(BC['B_FDS']) == 91 and self.get(BC['B_PEER']) == MASK
        return outcome, packet

    def candidate(self, packet, now, *, peer=92, clock_error=False):
        self.copy(C['INPUT'], packet)
        self.put(C['CURRENT_PHASE'], struct.unpack_from('<Q', packet, 16)[0])
        self.put(BC['B_PEER'], peer)
        self.put(C['PACKET_SIZE'], len(packet))
        self.put(0, 112)
        self.put(8, 0)
        self.put(16, BC['M_BATCH'])
        return self.drive(now, clock_error=clock_error)


def frame(kind, entered, deadline, slot):
    raw = bytearray(512)
    raw[:8] = b'HIAUSQ02' if kind == 5 else b'HIARQY02'
    struct.pack_into('<8Q', raw, 8, 2, kind, 512, 0, 0, slot, 7000+slot, 100+slot)
    raw[128:192] = bytes([97+slot])*64
    struct.pack_into('<2Q', raw, 256, *divmod(deadline, 1_000_000_000))
    struct.pack_into('<2Q', raw, 272, *divmod(entered, 1_000_000_000))
    return bytes(raw)


def qualify(build, output, source):
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    construction_raw = (build/'qualification.json').read_bytes()
    construction = json.loads(construction_raw)
    source_pins = construction['sources']
    for name, expected in source_pins.items():
        assert sha256((source/name).read_bytes()).hexdigest() == expected, name
    part = construction['parts']['batch']
    image = (build/'batch.flat').read_bytes()
    assert len(image) == part['flat_bytes'] and sha256(image).hexdigest() == part['flat_sha256']
    assert sha256((source/part['source']).read_bytes()).hexdigest() == part['source_sha256']
    machine = Machine(NativeHiaJsonImage(image, sha256(image).hexdigest()))
    report = {'schema': 'hepta.hia.metadata-queued-collector-native.v1', 'passed': False,
              'construction_sha256': sha256(construction_raw).hexdigest(),
              'image': part, 'observer_sha256': sha256(Path(__file__).read_bytes()).hexdigest(),
              'native_collector_decisions': True, 'clock_returns_explicitly_supplied': True,
              'validated_receive_continuations_explicitly_supplied': True,
              'socket_authentication_claimed': False, 'whole_cold_qualified': False,
              'bounds': {'members': 8, 'archive_window_ns': 2_000_000,
                         'usage_window_ns': 1_000_000, 'query_seconds': 3}, 'checks': []}

    def case(label, operation):
        try:
            detail = operation()
            row = {'case': label, 'passed': True, 'detail': detail}
        except AssertionError as error:
            row = {'case': label, 'passed': False, 'failure': repr(error)}
        row['actions'] = list(machine.actions)
        report['checks'].append(row)

    def queued(kind, age):
        entered = 100_999_900_000
        now = entered+age
        outcome, first = machine.begin(kind, entered, now)
        assert outcome == 'receive-nonblocking', outcome
        assert machine.get(DRAIN) == 1
        span = 1_000_000 if kind == 5 else 2_000_000
        assert (machine.get(BC['B_CUT_SEC']), machine.get(BC['B_CUT_NS'])) == divmod(entered+span, 1_000_000_000)
        cutoff = machine.read(BC['B_CUT_SEC'], 16)
        minimum = machine.read(BC['B_MIN_SEC'], 16)
        for slot in range(1, 8):
            arrival = entered+(span-1)*slot//7
            raw = frame(kind, arrival, arrival+3_000_000_000, slot)
            outcome = machine.candidate(raw, now, peer=91+slot)
            assert machine.get(BC['B_COUNT']) == slot+1
            assert machine.read(BC['B_MEMBERS']+slot*512, 512) == raw
            assert machine.get(BC['B_FDS']+slot*8) == 91+slot
            assert machine.get(BC['B_PEER']) == MASK
            assert machine.read(BC['B_CUT_SEC'], 16) == cutoff
            assert machine.read(BC['B_MIN_SEC'], 16) == minimum
            assert outcome == ('frozen' if slot == 7 else 'receive-nonblocking'), outcome
        assert machine.get(BC['B_FROZEN']) == 1
        assert machine.read(BC['B_MEMBERS'], 512) == first
        assert all(a['syscall'] is None or a['syscall'][0] != 271 for a in machine.actions)
        return {'members': 8, 'age_ns': age, 'cutoff': list(divmod(entered+span, 1_000_000_000))}

    def boundary(kind, offset, *, expired=False, clock_error=False, frozen=False, extended=False):
        entered = 100_999_900_000
        now = entered+30_000_000
        span = 1_000_000 if kind == 5 else 2_000_000
        outcome, first = machine.begin(kind, entered, now)
        assert outcome == 'receive-nonblocking', outcome
        arrival = entered+offset
        end = now if expired else arrival+3_000_000_000+(1 if extended else 0)
        raw = frame(kind, arrival, end, 1)
        if frozen:
            machine.put(BC['B_FROZEN'], 1)
        outcome = machine.candidate(raw, now, clock_error=clock_error)
        assert outcome == 'frozen' and machine.get(BC['B_COUNT']) == 1
        assert machine.read(BC['B_MEMBERS'], 512) == first
        assert machine.read(BC['B_DEFERRED'], 512) == raw
        assert machine.get(BC['B_DEFERRED_SIZE']) == 512
        assert machine.get(BC['B_DEFERRED_PEER']) == 92
        assert machine.get(BC['B_PEER']) == MASK and machine.get(BC['B_FDS']) == 91
        assert all(a['syscall'] is None or a['syscall'][0] != 271 for a in machine.actions)
        return {'offset_ns': offset, 'preserved_deferred_bytes': 512, 'preserved_private_peer': 92}

    def empty(kind, late):
        entered = 100_000_000_000
        span = 1_000_000 if kind == 5 else 2_000_000
        now = entered+(10_000_000 if late else 100)
        outcome, _ = machine.begin(kind, entered, now)
        assert outcome == 'receive-nonblocking', outcome
        machine.put(0, 114)
        outcome = machine.drive(now)
        assert outcome == ('frozen' if late else 'wait-original-window'), outcome
        if not late:
            assert machine.get(BC['B_SLEEP']) == 0
            assert machine.get(BC['B_SLEEP']+8) == span-100
        return {'outcome': outcome}

    def original(kind, label):
        entered = 100_000_000_000
        span = 1_000_000 if kind == 5 else 2_000_000
        if label == 'small':
            outcome, _ = machine.begin(kind, entered, entered+10_000_000, hint=0)
            assert outcome == 'frozen' and machine.get(BC['B_COUNT']) == 1
        elif label == 'expired':
            outcome, _ = machine.begin(kind, entered, entered+3_000_000_000)
            assert outcome == 'error' and machine.get(96) == 37
        elif label == 'clock-failure':
            outcome, _ = machine.begin(kind, entered, entered+100, clock_error=True)
            assert outcome == 'error' and machine.get(96) == 38
        elif label == 'early-cutoff':
            outcome, _ = machine.begin(kind, entered, entered+100)
            assert outcome == 'receive-nonblocking'
            machine.put(0, 110)
            outcome = machine.drive(entered+span)
            assert outcome == 'frozen' and machine.get(BC['B_COUNT']) == 1
        elif label == 'early-member':
            outcome, _ = machine.begin(kind, entered, entered+100)
            assert outcome == 'receive-nonblocking'
            raw = frame(kind, entered+200, entered+3_000_000_200, 1)
            outcome = machine.candidate(raw, entered+300)
            assert outcome == 'receive-nonblocking' and machine.get(BC['B_COUNT']) == 2
            assert machine.read(BC['B_MEMBERS']+512, 512) == raw
        else:
            raise AssertionError(label)
        return {'outcome': outcome, 'members': machine.get(BC['B_COUNT'])}

    try:
        for kind in (4, 5):
            span = 1_000_000 if kind == 5 else 2_000_000
            for age in (span, span+1, 30_000_000, 2_999_999_999):
                case(f'kind-{kind}-already-queued-age-{age}', lambda k=kind, a=age: queued(k, a))
            for offset in (-1, span, span+1, 30_000_001):
                case(f'kind-{kind}-defer-outside-original-window-{offset}', lambda k=kind, o=offset: boundary(k, o))
            for label, kw in [('expired', {'expired': True}), ('clock-failure', {'clock_error': True}),
                              ('already-frozen', {'frozen': True}), ('budget-extended', {'extended': True})]:
                case(f'kind-{kind}-defer-{label}', lambda k=kind, x=kw: boundary(k, 0, **x))
            for late in (False, True):
                case(f'kind-{kind}-empty-queue-late-{late}', lambda k=kind, l=late: empty(k, l))
            for label in ('small', 'expired', 'clock-failure', 'early-cutoff', 'early-member'):
                case(f'kind-{kind}-original-{label}', lambda k=kind, l=label: original(k, l))
        for name, expected in source_pins.items():
            assert sha256((source/name).read_bytes()).hexdigest() == expected, name
        report.update(passed=all(r['passed'] for r in report['checks']),
                      passed_checks=sum(r['passed'] for r in report['checks']),
                      failed_checks=sum(not r['passed'] for r in report['checks']),
                      source_pins_preserved=True)
    finally:
        (output/'qualification.json').write_text(json.dumps(report, indent=2, sort_keys=True)+'\n')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--source', type=Path, default=ROOT)
    args = parser.parse_args()
    report = qualify(args.build.resolve(), args.output.resolve(), args.source.resolve())
    print(json.dumps({key: report[key] for key in ('passed', 'passed_checks', 'failed_checks')}))
    raise SystemExit(0 if report['passed'] else 1)


if __name__ == '__main__':
    main()

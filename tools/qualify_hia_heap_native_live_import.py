"""Replay real live-kernel returns into actual native Parent Value custody.

The observation bridge calls only fixed compiled roles. The original 327
kernel inputs and complete saved arenas remain unchanged, and independent old
reader results determine the exact expected wire and scalar adoption order.
Mutant continuations never call Value or acknowledge an owned capability.
"""
from pathlib import Path
import argparse, ctypes as C, importlib.util, json, os, struct, sys, time, traceback
from tools import generate_hia_heap_native_common as common
from tools import generate_hia_heap_native_value_protocol as protocol
from tools import generate_hia_heap_native_graph as graph
from tools import generate_hia_heap_native_live_arena as arena
from tools import generate_hia_heap_native_live_import as materializer
from tools.qualify_hia_heap_native_mechanics import Native, initial, put, word
from tools.qualify_hia_heap_native_index import Native as Image
from tools.qualify_hia_heap_native_objects import ActualValues
from tools.qualify_hia_heap_native_live_arena import (
    Parser, Refused, physical, digest, old_reader, reference, envelope,
    call_kernel, KERNEL, OBSERVATIONS,
)

MASK = (1 << 64) - 1


class Driver:
    def __init__(self, importer, validator, integer, parser, fixture, value):
        self.importer, self.validator, self.integer = map(Image, (importer, validator, integer))
        self.parser = Parser(parser, fixture)
        self.fixture = Native(fixture)
        self.value = value
        self.k = {**common.C, **protocol.C, **graph.C, **arena.C, **materializer.C}
        self.calls, self.foreign, self.resizes, self.issues = [], [], [], []

    def call(self, state, raw, role='import', workspace=b''):
        native = self.importer if role == 'import' else self.validator
        source = C.create_string_buffer(raw)
        buffer = (C.c_ubyte * len(state)).from_buffer(state)
        work = C.create_string_buffer(workspace) if workspace else None
        code = int(native.entry(source, len(raw), buffer, len(state), work, len(workspace)))
        del buffer
        assert source.raw[:len(raw)] == raw
        if work is not None:
            assert work.raw[:len(workspace)] == workspace
        self.calls.append(dict(role=role, input=digest(raw), returncode=code,
                               phase=word(state, self.k['HM_PHASE']),
                               adopted=word(state, self.k['HM_ADOPTED']),
                               detail=word(state, self.k['HMC_DETAIL'])))
        return code

    def resize(self, state, domain):
        need = word(state, self.k['HMC_RESIZE_NEEDED'])
        assert len(state) < need <= 256 * 1024 * 1024
        self.resizes.append(dict(domain=domain, old=len(state), needed=need,
                                 phase=word(state, self.k['HM_PHASE'])))
        state.extend(bytes(need - len(state)))
        put(state, self.k['HMC_RESIZE_NEEDED'], 0)

    def state(self, packet, seed=0, profile=1):
        k = self.k
        # The mechanical fixture copies the actual original packet into the
        # owner's ordinary input view before it issues its real permission.
        end = (k['HMC_DATA'] + len(packet) + 7) & ~7
        state = initial(max(32768, end))
        state[k['HMC_DATA']:k['HMC_DATA'] + len(packet)] = packet
        put(state, k['HMC_INPUT'], k['HMC_DATA'])
        put(state, k['HMC_INPUT_N'], len(packet))
        put(state, k['HMC_DATA_NEXT'], end)
        put(state, k['HMC_PROFILE'], profile)
        put(state, k['HMC_FLAGS'], profile)
        seeded = []
        for index in range(seed):
            cap = self.value.scalar('preexisting-' + str(index))
            seeded.append(cap)
            struct.pack_into('<4Q', state, k['HMC_TEMP'], *cap, 1)
            code = self.fixture.call(state, 5, k['HMC_TEMP'])
            if code == 1:
                self.resize(state, 'initial-pool')
                code = self.fixture.call(state, 5, k['HMC_TEMP'])
            assert code == 0 and word(state, k['HMC_VALUE']) == index
        assert self.fixture.call(state, 0, k['HP_LIVE'], 0) == k['HMC_EFFECT']
        self.issues.append(dict(profile=profile, sequence=word(state, k['HMC_SEQUENCE']),
                                seed=seed, input=digest(packet),
                                issued=bytes(state[k['HMC_ISSUED']:k['HMC_ISSUED'] + 128]).hex()))
        return state, seeded

    def run(self, state, raw, snapshots=None):
        k = self.k
        initial_input = bytes(state[word(state, k['HMC_INPUT']):
                                    word(state, k['HMC_INPUT']) + word(state, k['HMC_INPUT_N'])])
        issued = bytes(state[k['HMC_ISSUED']:k['HMC_ISSUED'] + 128])
        def retain(stage):
            if snapshots is not None:
                key = (stage, word(state, k['HM_PHASE']), word(state, k['HM_ADOPTED']))
                if key not in snapshots and len(snapshots) < 100:
                    snapshots[key] = bytes(state)
        for turn in range(100000):
            code = self.call(state, raw)
            retain('step')
            if code == k['HMC_CONTINUE']:
                continue
            if code == k['HMC_RESIZE']:
                self.resize(state, 'live-import')
                continue
            if code in (k['HV_CALL'], k['HG_INTEGER_CALL'], k['HM_VALIDATE_CALL']):
                command = {k['HV_CALL']: 1, k['HG_INTEGER_CALL']: 2, k['HM_VALIDATE_CALL']: 3}[code]
                assert self.call(state, struct.pack('<Q', command)) == 0
                retain('entered')
                if code == k['HV_CALL']:
                    at, n = word(state, k['HV_REQUEST']), word(state, k['HV_REQUEST_N'])
                    request = bytes(state[at:at + n])
                    actual, reply = self.value.call(request)
                    state[k['HMC_VALUE_REPLY']:k['HMC_VALUE_REPLY'] + len(reply)] = reply
                    put(state, k['HV_RETURN'], actual)
                    put(state, k['HV_RETURNED'], 1)
                    self.foreign.append(dict(role=67, input=digest(request), output=digest(reply), returncode=actual))
                elif code == k['HG_INTEGER_CALL']:
                    at, n = word(state, k['HG_INPUT']), word(state, k['HG_INPUT_N'])
                    output, on = word(state, k['HG_OUTPUT']), word(state, k['HG_OUTPUT_N'])
                    work, wn = word(state, k['HG_WORK']), word(state, k['HG_WORK_N'])
                    request = bytes(state[at:at + n])
                    buffer = (C.c_ubyte * len(state)).from_buffer(state)
                    base = C.addressof(buffer)
                    actual = int(self.integer.entry(base + at, n, base + output, on, base + work, wn))
                    del buffer
                    assert bytes(state[at:at + n]) == request
                    put(state, k['HG_RETURN'], actual)
                    put(state, k['HG_RETURNED'], 1)
                    self.foreign.append(dict(role=70, input=digest(request),
                                              output=digest(bytes(state[output:output + on])),
                                              work=digest(bytes(state[work:work + wn])), returncode=actual))
                else:
                    actual = self.call(state, raw, 'validate')
                    put(state, k['HM_VALIDATE_RETURN'], actual)
                    put(state, k['HM_VALIDATE_RETURNED'], 1)
                    self.foreign.append(dict(role=86, input=digest(raw), returncode=actual,
                                              phase=word(state, k['HM_PHASE'])))
                retain('returned')
                continue
            if code != 0:
                raise Refused((code, word(state, k['HM_PHASE']), word(state, k['HMC_DETAIL'])))
            assert word(state, k['HM_READY']) == word(state, k['HMC_SEQUENCE']) == 1
            assert word(state, k['HM_PHASE']) == 10
            assert word(state, k['HMC_PENDING']) == 1 and word(state, k['HMC_COMPLETED']) == 0
            assert word(state, k['HMC_OBJECT_FINISHED']) == word(state, k['HMC_RESULT_N']) == 0
            assert bytes(state[k['HMC_ISSUED']:k['HMC_ISSUED'] + 128]) == issued
            assert bytes(state[word(state, k['HMC_INPUT']):
                               word(state, k['HMC_INPUT']) + word(state, k['HMC_INPUT_N'])]) == initial_input
            at, n = word(state, k['HM_WIRE']), word(state, k['HM_WIRE_N'])
            return word(state, k['HM_DISPOSITION']), word(state, k['HM_NEEDED']), bytes(state[at:at + n])
        raise AssertionError('live Value import did not terminate')

    def capability(self, state, identifier):
        k = self.k
        assert identifier < word(state, k['HMC_POOL_N'])
        at = word(state, k['HMC_POOL']) + identifier * 32
        assert word(state, at + 24) == 1
        return struct.unpack_from('<3Q', state, at)

    def observe_scalar(self, cap):
        meta = self.value.request(7, magic=b'HIABVQ06', a=cap)
        kind, n = word(meta, 16), word(meta, 72)
        assert kind in (2, 4)
        raw = bytearray()
        for at in range(0, n, 8192):
            size = min(n - at, 8192)
            reply = self.value.request(19, magic=b'HIABVQ06', a=cap, arg0=at, arg1=size)
            raw.extend(reply[8192:8192 + size])
        return int(raw) if kind == 2 else raw.decode('utf-8', 'surrogatepass')

    def consume(self, state):
        k = self.k
        assert word(state, k['HM_READY']) == 1 and word(state, k['HM_DISPOSITION']) == 0
        at, n = word(state, k['HM_WIRE']), word(state, k['HM_WIRE_N'])
        struct.pack_into('<7Q', state, k['HMC_RECEIPT_AT'], k['HMC_RECEIPT'], 1, 0, at, n, 0, 1)
        assert self.fixture.call(state, 4, k['HP_LIVE']) == 0
        assert word(state, k['HMC_COMPLETED']) == 1 and word(state, k['HMC_PENDING']) == 0

    def retire(self):
        for cap in list(self.value.owned):
            self.value.release(cap)
        assert not self.value.owned
        assert word(self.value.request(47, magic=b'HIABVQ04'), 48) == self.value.initial_live

    def close(self):
        self.importer.close(); self.validator.close(); self.integer.close()
        self.parser.close(); self.fixture.close()


def with_identifiers(result, first):
    if result is None or result[0] == 1:
        return result, []
    scalars = []
    if result[2] is None:
        rows = []
        for name, bound in result[1]:
            rows.append([name, bound, first + len(scalars), first + len(scalars) + 1])
            scalars.extend((name, bound))
        return [0, rows, None, 0, 0, 0], scalars
    scalars = result[2:6]
    return [*result, *(first + i for i in range(4))], scalars


def custody_controls(driver, packet, raw, expected, encode, record):
    k = driver.k
    state, seeded = driver.state(packet, 16, 2)
    driver.parser.run(state, raw)
    snapshots = {}
    result = driver.run(state, raw, snapshots)
    wanted, scalars = with_identifiers(expected, 16)
    assert result == (0, 0, encode(wanted))
    assert len(scalars) > 0

    def snapshot(stage, phase, adopted=0):
        return snapshots[(stage, phase, adopted)]

    def refuses(name, original, offsets=(), command=None, change=None, wire=None, role='import'):
        mutant = bytearray(original)
        for at in offsets:
            mutant[at] ^= 1
        if change is not None:
            change(mutant)
        before = len(driver.value.calls)
        facts = tuple(word(mutant, k[n]) for n in ('HMC_PENDING', 'HMC_COMPLETED', 'HMC_OBJECT_FINISHED', 'HMC_POOL_N'))
        source = raw if wire is None else wire
        if command is not None:
            source = struct.pack('<Q', command)
        code = driver.call(mutant, source, role)
        assert code == (1 if command is not None else k['HMC_BAD']), (name, code, word(mutant, k['HMC_DETAIL']))
        assert tuple(word(mutant, k[n]) for n in ('HMC_PENDING', 'HMC_COMPLETED', 'HMC_OBJECT_FINISHED', 'HMC_POOL_N')) == facts
        assert len(driver.value.calls) == before
        record(name, returncode=code, offsets=list(offsets))

    first = snapshot('step', 1)
    for i in range(128):
        refuses('original-outer-byte-' + str(i), first, (k['HMC_ISSUED'] + i, k['HMC_EFFECT_AT'] + i))
    for i in range(64):
        refuses('complete-owner-byte-' + str(i), first, (k['HMC_MAGIC_AT'] + i,))
    for base, size, name in ((k['HM_PHASE'], k['HM_CAPTURE_N'], 'import-state'),
                             (k['HL_PHASE'], 424, 'live-state'),
                             (k['HV_STATE'], 704, 'value-state'),
                             (k['HG_PHASE'], 800, 'graph-state'),
                             (k['HMC_TEMP'], 512, 'temporary-slots')):
        for i in range(0, size, 8):
            refuses(name + '-word-' + str(i), first, (base + i,))
    for name in ('HMC_DATA_NEXT', 'HMC_INPUT', 'HMC_INPUT_N', 'HMC_POOL', 'HMC_POOL_N', 'HMC_POOL_CAP'):
        refuses('original-descriptor-' + name, first, (k[name],))
    pool = word(first, k['HMC_POOL'])
    for i in range(16):
        for offset in (0, 8, 16, 24):
            refuses('whole-old-pool-slot-' + str(i) + '-' + str(offset), first, (pool + i * 32 + offset,))
    for name, size_key in (('HL_SOURCE', 'HL_SOURCE_N'), ('HL_WIRE', 'HL_WIRE_N'),
                           ('HM_SOURCE_COPY', 'HL_SOURCE_N'), ('HM_WIRE_COPY', 'HL_WIRE_N'),
                           ('HM_INPUT', 'HM_INPUT_N'), ('HM_INPUT_COPY', 'HM_INPUT_N')):
        at, n = word(first, k[name]), word(first, k[size_key])
        for delta in sorted({0, n // 2, n - 1}):
            refuses('complete-captured-bytes-' + name + '-' + str(delta), first, (at + delta,))
    refuses('changed-original-envelope', first, wire=raw[:-1] + bytes([raw[-1] ^ 1]))
    refuses('validator-return-without-enter', first,
            change=lambda s: (put(s, k['HM_VALIDATE_RETURN'], 0), put(s, k['HM_VALIDATE_RETURNED'], 1)))
    entered = snapshot('entered', 1)
    refuses('duplicate-validator-enter', entered, command=3)
    refuses('missing-real-validator-return', entered)
    refuses('unknown-real-validator-return', entered,
            change=lambda s: (put(s, k['HM_VALIDATE_RETURN'], MASK), put(s, k['HM_VALIDATE_RETURNED'], 1)))
    for phase, command, family in ((5, 2, 'integer'), (7, 1, 'value')):
        first_adoption = min(adopted for stage, reached, adopted in snapshots
                             if stage == 'step' and reached == phase)
        issued = snapshot('step', phase, first_adoption)
        active = snapshot('entered', phase, first_adoption)
        refuses('duplicate-' + family + '-enter', active, command=command)
        refuses('lost-' + family + '-return', active)
        key = 'HG' if phase == 5 else 'HV'
        ret, returned = k[key + '_RETURN'], k[key + '_RETURNED']
        refuses('unentered-' + family + '-completion', issued,
                change=lambda s, r=ret, t=returned: (put(s, r, 0), put(s, t, 1)))
        refuses('unknown-' + family + '-completion', active,
                change=lambda s, r=ret, t=returned: (put(s, r, MASK), put(s, t, 1)))
        at_key, n_key, copy_key = ('HG_INPUT', 'HG_INPUT_N', 'HG_INPUT_COPY') if phase == 5 else ('HV_REQUEST', 'HV_REQUEST_N', 'HV_SNAPSHOT')
        at, n, held = (word(issued, k[x]) for x in (at_key, n_key, copy_key))
        for delta in (0, n - 1):
            refuses('changed-' + family + '-request-' + str(delta), issued, (at + delta,), command=command)
        refuses('coordinated-' + family + '-tail-and-copy', issued, (at + n - 1, held + n - 1), command=command)
        if phase == 7:
            for delta in (*range(16, 96, 8), 112, 120):
                refuses('coordinated-value-zero-header-' + str(delta), issued,
                        (at + delta, held + delta), command=command)
    taken = snapshot('step', 8)
    for i in range(32):
        refuses('actual-owned-transient-byte-' + str(i), taken, (k['HMC_TEMP'] + i,))
    appended = snapshot('step', 3, 1)
    new_slot = word(appended, k['HMC_POOL']) + 16 * 32
    for i in range(32):
        refuses('actual-appended-capability-byte-' + str(i), appended, (new_slot + i,))
    final = next(v for (stage, phase, adopted), v in snapshots.items() if stage == 'step' and phase == 9)
    target, n = word(final, k['HM_WIRE']), word(final, k['HM_WIRE_N'])
    for delta in sorted({0, 8, 16, 24, n // 2, n - 1}):
        refuses('late-final-wire-' + str(delta), final, (target + delta,))
    # The last native validator derives the result afresh. Changing both
    # the delivered wire and its continuation snapshot cannot forge IDs.
    active_final = next(v for (stage, phase, adopted), v in snapshots.items() if stage == 'entered' and phase == 9)
    held = word(active_final, k['HM_TARGET_COPY'])
    refuses('coordinated-final-wire-and-shadow', active_final,
            (target + n - 1, held + n - 1), role='validate')
    returned_final = next(v for (stage, phase, adopted), v in snapshots.items()
                          if stage == 'returned' and phase == 9)
    # A completed Value request must still describe the original scalar.
    # These are real reached checkpoints after the actual owned return,
    # after adoption, and on both sides of the final independent validator.
    for name, checkpoint, role in (
            ('completed-before-adopt', taken, 'import'),
            ('adopted-before-next-scalar', appended, 'import'),
            ('final-validator-entry', active_final, 'validate'),
            ('final-ready-delivery', returned_final, 'import')):
        at = word(checkpoint, k['HV_REQUEST'])
        held = word(checkpoint, k['HV_SNAPSHOT'])
        size = word(checkpoint, k['HV_REQUEST_N'])
        assert size > 128
        for delta in (*range(16, 96, 8), 112, 120, size - 1):
            refuses('coordinated-late-value-' + name + '-' + str(delta),
                    checkpoint, (at + delta, held + delta), role=role)
    ready = bytes(state)
    refuses('same-sequence-finished-import-replay', ready)
    # The completed validator entry is a read-only proof of the actual whole
    # result, not another import or a fabricated validation transaction.
    before_calls = len(driver.value.calls)
    for repetition in range(3):
        assert driver.call(state, raw, 'validate') == 0
        assert bytes(state) == ready and len(driver.value.calls) == before_calls
        record('terminal-read-only-' + str(repetition))
    for field in ('HM_READY', 'HM_SEQUENCE', 'HM_VALIDATE_PENDING',
                  'HM_VALIDATE_RETURN', 'HM_VALIDATE_RETURNED', 'HM_COUNT',
                  'HM_ADOPTED', 'HM_FIRST_ID', 'HM_WIRE_N', 'HM_DISPOSITION',
                  'HMC_INPUT', 'HMC_INPUT_N', 'HMC_POOL_N', 'HMC_DATA_NEXT'):
        refuses('terminal-descriptor-' + field, ready, (k[field],), role='validate')
    for field, size_field in (('HL_SOURCE', 'HL_SOURCE_N'),
                              ('HM_SOURCE_COPY', 'HL_SOURCE_N'),
                              ('HL_WIRE', 'HL_WIRE_N'),
                              ('HM_WIRE_COPY', 'HL_WIRE_N'),
                              ('HM_WIRE', 'HM_WIRE_N'),
                              ('HM_TARGET_COPY', 'HM_WIRE_N')):
        address, size = word(ready, k[field]), word(ready, k[size_field])
        for delta in sorted({0, size // 2, size - 1}):
            refuses('terminal-complete-bytes-' + field + '-' + str(delta),
                    ready, (address + delta,), role='validate')
    target, size = word(ready, k['HM_WIRE']), word(ready, k['HM_WIRE_N'])
    shadow = word(ready, k['HM_TARGET_COPY'])
    for delta in sorted({0, 8, 16, 24, size // 2, size - 1}):
        refuses('terminal-coordinated-wire-' + str(delta), ready,
                (target + delta, shadow + delta), role='validate')
    request, request_size = word(ready, k['HV_REQUEST']), word(ready, k['HV_REQUEST_N'])
    held_request = word(ready, k['HV_SNAPSHOT'])
    for delta in (*range(16, 96, 8), 112, 120, request_size - 1):
        refuses('terminal-coordinated-value-' + str(delta), ready,
                (request + delta, held_request + delta), role='validate')
    refuses('terminal-changed-envelope', ready, role='validate',
            wire=raw[:-1] + bytes([raw[-1] ^ 1]))
    # Inspect real newly owned values only from the actual successful state.
    assert [driver.observe_scalar(driver.capability(state, 16 + i)) for i in range(len(scalars))] == scalars
    assert [driver.capability(state, i) for i in range(16)] == seeded
    driver.consume(state)
    refuses('terminal-refuses-consumed-outer', bytes(state), role='validate')
    driver.retire()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for name in ('image', 'validate-image', 'integer-image', 'arena-image', 'fixture-image',
                 'kernel', 'original', 'reference', 'generation-root', 'generation-helper', 'output'):
        ap.add_argument('--' + name, type=Path, required=True)
    args = ap.parse_args()
    args.output.mkdir(mode=0o700)
    pins = {}
    def hold(path):
        raw, p = physical(path)
        name = str(path)
        if name in pins:
            assert pins[name] == p
        pins[name] = p
        return raw
    raw_images = {key: hold(getattr(args, key)) for key in
                  ('image', 'validate_image', 'integer_image', 'arena_image', 'fixture_image', 'kernel')}
    original = hold(args.original / 'observations.json')
    assert digest(original) == dict(bytes=764125, sha256=OBSERVATIONS)
    assert digest(raw_images['kernel']) == dict(bytes=546359, sha256=KERNEL)
    records = json.loads(original)['cases']
    assert len(records) == 327 and len({row['test'] for row in records}) == 17
    reader, encode = old_reader(hold(args.reference))
    assert digest(hold(args.generation_helper)) == dict(bytes=9905, sha256='0ef8bf72969c273ec1b8db9d0ccbdfa9a007229424df3eddd9296d6b4666335d')
    spec = importlib.util.spec_from_file_location('live_import_actual_parent', args.generation_helper)
    helper = importlib.util.module_from_spec(spec); spec.loader.exec_module(helper)
    helper.check(args.generation_root, helper.PARENT_PIN)
    for row in json.loads(hold(helper.BUILD / 'current-resource-catalog.json')):
        path = args.generation_root.parent / row['artifact']
        helper.check(path, (row['words'][2], row['sha256'])); hold(path)
    helper.check(args.generation_root.parent / 'hia-result-value-extension.so', helper.EXT_PIN)
    hold(args.generation_root); hold(args.generation_root.parent / 'hia-result-value-extension.so')
    report = dict(schema='hia.heap-native-live-import.actual-parent.v1', passed=False,
                  whole_heap_qualified=False, installed_native_product_qualified=False,
                  complete_owner_dispatch_qualified=False, inputs=pins, cases=[], kernel_calls=[])
    def record(case_id, **facts):
        report['cases'].append(dict(case=case_id, passed=True, **facts))
    def save():
        path = args.output / 'report.pending'
        with path.open('w') as stream:
            json.dump(report, stream, indent=2, sort_keys=True); stream.write('\n')
            stream.flush(); os.fsync(stream.fileno())
        os.replace(path, args.output / 'report.json')
    value = driver = None
    native = Image(raw_images['kernel'])
    start = time.monotonic()
    old_limit = sys.get_int_max_str_digits(); sys.set_int_max_str_digits(0)
    try:
        parent = helper.ParentExtension(args.generation_root).initialize()
        value = ActualValues(parent=parent)
        driver = Driver(raw_images['image'], raw_images['validate_image'], raw_images['integer_image'],
                        raw_images['arena_image'], raw_images['fixture_image'], value)
        candidates = {}
        for index, row in enumerate(records):
            packet = hold(args.original / 'packets' / (row['packet_sha256'] + '.bin'))
            assert digest(packet)['sha256'] == row['packet_sha256']
            status, output, workspace = call_kernel(native, packet, row['workspace_bytes'])
            assert status == row['status']
            if 'full_raw_prefix' in row:
                prefix = row['full_raw_prefix']; assert prefix.startswith('entry-') and prefix[6:].isdigit()
                assert hold(args.original / 'raw-cases' / (prefix + '.workspace.bin')) == workspace
                assert hold(args.original / 'raw-cases' / (prefix + '.output.bin')) == output
            report['kernel_calls'].append(dict(index=index, original_test=row['test'], input=digest(packet),
                                                actual_status=status, output=digest(output), complete_arena=digest(workspace)))
            raw = envelope(packet, status, output, workspace)
            state, seeded = driver.state(packet, (0, 1, 16)[index % 3], index % 4 + 1)
            if status not in (0, 1, 3):
                try:
                    driver.parser.run(state, raw)
                except Refused:
                    record('original-ABI-refusal-' + str(index), original_test=row['test'])
                else:
                    raise AssertionError('original ABI failure accepted')
            else:
                disposition, needed, original_result = reference(reader, workspace, output, status, row)
                assert driver.parser.run(state, raw) == (disposition, needed, b'' if original_result is None else encode(original_result))
                expected, scalars = with_identifiers(original_result, len(seeded))
                before = len(driver.foreign)
                actual = driver.run(state, raw)
                assert actual == (disposition, needed, b'' if expected is None else encode(expected)), (index, digest(actual[2]), digest(encode(expected)) if expected is not None else None)
                calls = driver.foreign[before:]
                assert len([call for call in calls if call['role'] == 86]) == 2
                assert len([call for call in calls if call['role'] == 67]) == len(scalars)
                assert len([call for call in calls if call['role'] == 70]) == sum(type(item) is int for item in scalars)
                assert word(state, driver.k['HMC_POOL_N']) == len(seeded) + len(scalars)
                complete_state = bytes(state)
                before_readback = len(value.calls)
                assert driver.call(state, raw, 'validate') == 0
                assert bytes(state) == complete_state and len(value.calls) == before_readback
                assert [driver.capability(state, i) for i in range(len(seeded))] == seeded
                observed = [driver.observe_scalar(driver.capability(state, len(seeded) + i)) for i in range(len(scalars))]
                assert observed == scalars and [type(v) for v in observed] == [type(v) for v in scalars]
                if disposition == 0:
                    driver.consume(state)
                else:
                    assert not scalars and not [call for call in calls if call['role'] in (67, 70)]
                record('original-frame-' + str(index), original_test=row['test'], status=status,
                       actual_wire=digest(actual[2]), adopted=len(scalars), seed=len(seeded),
                       original_input_preserved=True, exact_old_identifier_order=True)
                group = 'growth' if status == 1 else 'semantic' if status == 3 else 'legacy' if row['mode'] < 2 else 'finite'
                if group not in candidates:
                    candidates[group] = (packet, raw, original_result)
            driver.retire()
            if index % 40 == 0:
                save()
        assert set(candidates) == {'growth', 'semantic', 'legacy', 'finite'}
        for group in ('finite', 'legacy'):
            custody_controls(driver, *candidates[group], encode,
                             lambda name, group=group, **facts: record(group + '/' + name, **facts))
        report.update(passed=True, original_kernel_replay_count=327, original_test_id_count=17,
                      exact_native_value_import=True, actual_parent_binding_events=parent.rows)
    except BaseException as error:
        report.update(error=repr(error), traceback=traceback.format_exc())
    finally:
        if driver is not None:
            report.update(production_calls=driver.calls, fixed_foreign_calls=driver.foreign,
                          resizes=driver.resizes, original_issues=driver.issues,
                          arena_parser_calls=driver.parser.calls, arena_parser_resizes=driver.parser.resizes)
            driver.close()
        if value is not None:
            try:
                value.close()
            except BaseException as error:
                report['cleanup_error'] = repr(error)
            report['actual_value_calls'] = value.calls
        native.close(); sys.set_int_max_str_digits(old_limit)
        report['inputs_unchanged'] = all(physical(Path(name))[1] == p for name, p in pins.items())
        report['elapsed_seconds'] = time.monotonic() - start
        report['passed'] = report['passed'] and report['inputs_unchanged'] and 'cleanup_error' not in report
        save()
    print(json.dumps({key: report.get(key) for key in ('passed', 'elapsed_seconds', 'error', 'cleanup_error', 'original_kernel_replay_count', 'inputs_unchanged')}, sort_keys=True), flush=True)
    raise SystemExit(0 if report['passed'] else 1)


if __name__ == '__main__':
    main()

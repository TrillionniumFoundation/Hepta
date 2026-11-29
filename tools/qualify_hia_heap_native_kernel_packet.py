"""Exercise the HIA packet assembler with actual exported native Values."""
from pathlib import Path
from hashlib import sha256
import argparse
import ctypes as C
import importlib.util
import json
import struct
import sys
import time

from tools import generate_hia_heap_native_common as common
from tools import generate_hia_heap_native_kernel_packet as packet
from tools.qualify_hia_heap_native_index import Native as NativeImage
from tools.qualify_hia_heap_native_mechanics import Native, put, word
from tools.qualify_hia_heap_native_objects import ActualValues
from tools.qualify_hia_heap_native_export import Driver, make, original


class PacketRejected(Exception):
    pass


class Assembler:
    def __init__(self, image):
        self.image = NativeImage(image)
        self.calls = []
        self.resizes = []
        self.k = {**common.C, **packet.C}

    def call(self, state, expected, workspace=b''):
        source = C.create_string_buffer(expected)
        target = (C.c_ubyte * len(state)).from_buffer(state)
        work = C.create_string_buffer(workspace) if workspace else None
        status = int(self.image.entry(source, len(expected), target, len(state),
                                      work, len(workspace)))
        del target
        assert source.raw[:len(expected)] == expected
        self.calls.append(dict(input_bytes=len(expected), input_sha256=sha256(expected).hexdigest(),
                               status=status, phase=word(state, self.k['HK_PHASE']),
                               detail=word(state, self.k['HMC_DETAIL'])))
        return status

    def run(self, driver, expected, hook=None):
        state = driver.state
        for turn in range(16):
            status = self.call(state, expected)
            if hook is not None:
                changed = hook(driver, status)
                if changed is not None:
                    expected = changed
            if status == self.k['HMC_RESIZE']:
                needed = word(state, self.k['HMC_RESIZE_NEEDED'])
                assert len(state) < needed <= 256 * 1024 * 1024
                self.resizes.append(dict(old=len(state), needed=needed,
                                         phase=word(state, self.k['HK_PHASE'])))
                state.extend(bytes(needed - len(state)))
                put(state, self.k['HMC_RESIZE_NEEDED'], 0)
                continue
            if status == self.k['HMC_CONTINUE']:
                continue
            if status != 0:
                assert word(state, self.k['HMC_RESULT_N']) == 0
                assert word(state, self.k['HMC_OBJECT_FINISHED']) == 0
                raise PacketRejected((status, word(state, self.k['HMC_DETAIL'])))
            assert word(state, self.k['HMC_OBJECT_FINISHED']) == word(state, self.k['HMC_SEQUENCE'])
            assert word(state, self.k['HMC_OBJECT_OUTCOME']) == 0
            assert word(state, self.k['HMC_OBJECT_CLASSIFICATION']) == 0
            assert word(state, self.k['HMC_UNKNOWN']) == 0
            at, size = word(state, self.k['HMC_RESULT']), word(state, self.k['HMC_RESULT_N'])
            assert at >= self.k['HMC_DATA'] and at + size <= len(state)
            return bytes(state[at:at + size])
        raise AssertionError('native packet assembler did not terminate')

    def close(self):
        self.image.close()


def controls(assembler, exporter, integer, values, heap, transport):
    rows, drivers, operations = [], [], []
    values.observations = dict(cases=rows, export_operations=operations,
                               native_assembler_calls=assembler.calls,
                               native_assembler_resizes=assembler.resizes)

    def record(name, **facts):
        rows.append(dict(case=name, passed=True, **facts))

    def setup(mode, document, function, arguments, snapshot=None, *, defer_completion=False):
        driver = Driver(exporter, integer, values)
        drivers.append(driver)
        source = [mode, document, function, arguments]
        cache = {}
        identifier = driver.adopt(make(values, source, cache))
        first = word(driver.state, driver.k['HMC_POOL_N'])

        class OriginalPool:
            def __init__(self):
                self.values = []

            def add(self, item):
                self.values.append(item)
                return first + len(self.values) - 1

        old = OriginalPool()
        expected = transport([mode, document if snapshot is None else snapshot, function, arguments])
        oracle, held = heap['_kernel_packet']([mode, document, function, arguments, document],
                                               old, source_bindings=True)
        assert held is document
        if defer_completion:
            captured = {}

            class ExportBoundary(Exception):
                pass

            def before_completion(current, status):
                if status != 0:
                    return
                state, k = current.state, current.k
                assert word(state, k['HMC_PENDING']) == 1
                assert word(state, k['HMC_COMPLETED']) + 1 == word(state, k['HMC_SEQUENCE'])
                at, size = word(state, k['HMC_RESULT']), word(state, k['HMC_RESULT_N'])
                captured['export'] = bytes(state[at:at + size])
                at, count = word(state, k['HE_BIND_OUT']), word(state, k['HE_BIND_N'])
                captured['bindings'] = [list(struct.unpack_from('<2Q', state, at + i * 16))
                                        for i in range(count)]
                captured['packet'] = assembler.run(current, expected)
                assert captured['packet'] == oracle
                assert word(state, k['HMC_PENDING']) == 1
                raise ExportBoundary

            try:
                driver.run(identifier, profile=4, bindings=True, hook=before_completion)
            except ExportBoundary:
                pass
            assert set(captured) == {'export', 'bindings', 'packet'}
            actual, bindings = captured['export'], captured['bindings']
            state, k = driver.state, driver.k
            at, size = word(state, k['HMC_RESULT']), word(state, k['HMC_RESULT_N'])
            struct.pack_into('<7Q', state, k['HMC_RECEIPT_AT'], k['HMC_RECEIPT'],
                             word(state, k['HMC_SEQUENCE']), 0, at, size,
                             word(state, k['HMC_VALUE']), 1)
            assert driver.native.call(state, 4) == 0
            assert word(state, k['HMC_PENDING']) == 0
            assert word(state, k['HMC_COMPLETED']) == word(state, k['HMC_SEQUENCE'])
            driver.packet_before_completion = captured['packet']
            driver.rows.append(dict(profile=4, wire_bytes=len(actual),
                                    wire_sha256=sha256(actual).hexdigest(), bindings=bindings,
                                    actual_outer_completion_after_packet=True))
        else:
            actual, bindings = driver.run(identifier, profile=4, bindings=True)
        assert actual == transport(source)
        assert len(bindings) == len(old.values)
        for (_, index), item in zip(bindings, old.values, strict=True):
            cap = driver.capability(index)
            assert word(values.request(8, a=cap, b=cache[id(item)]), 48) == 1
        operations.append(dict(wire_bytes=len(actual), wire_sha256=sha256(actual).hexdigest(),
                               bindings=bindings, export=driver.rows))
        return driver, expected, oracle, bindings

    deep = 'leaf'
    for _ in range(80):
        deep = [deep]
    alias = ['same', 7]
    samples = [
        ([], [], [], []),
        (0, {'inputs': [], 'outputs': [], 'functions': [], 'entry': []}, None, []),
        (1, {'functions': [{'name': 'entry', 'body': ['字', 1, None, False]}]}, 'entry', [2, 3]),
        (3, {'entry': [2 ** 4096], 'functions': [{'name': 'f'}]}, 'f', [2 ** 64, -3]),
        (0, {'wide': [2 ** 100000, -(2 ** 100000)]}, '', [0, -1, 2 ** 64 - 1]),
        (1, {'text': '中\ud800😀' * 12000, 'empty': ''}, '\udfff', ['α']),
        (2, {'deep': deep}, None, []),
        (3, {'a': alias, 'b': alias, 'tuple': ('x', 2)}, 'f', [alias]),
        (0, {None: True, 7: -0.0, 'float': [1.5, float('inf'), -float('inf'), float('nan')]}, None, []),
    ]
    for index, sample in enumerate(samples):
        driver, expected, oracle, bindings = setup(*sample)
        output = assembler.run(driver, expected)
        assert output == oracle
        assert transport(sample[1]) in output
        record('complete-original-packet-' + str(index), bytes=len(output), atoms=len(bindings),
               sha256=sha256(output).hexdigest())

    baseline = (1, {'functions': [{'name': 'f', 'body': [1, None, False]}]}, 'f', [2, 3])
    for fault in ('wrong-snapshot', 'short-input', 'trailing-input', 'root-count',
                  'root-extent', 'atom-offset', 'duplicate-id', 'unknown-id',
                  'missing-binding', 'empty-bindings', 'binding-cap-overflow',
                  'pool-cap-overflow', 'opaque-atom', 'noncanonical-integer'):
        driver, expected, _, bindings = setup(*baseline)
        state, k = driver.state, {**driver.k, **packet.C}
        if fault == 'wrong-snapshot':
            expected = transport([1, {'functions': []}, 'f', [2, 3]])
        elif fault == 'short-input':
            expected = expected[:-1]
        elif fault == 'trailing-input':
            expected += b'\0'
        elif fault in ('root-count', 'root-extent', 'opaque-atom', 'noncanonical-integer'):
            expected = bytearray(expected)
            at = word(state, k['HE_OUTPUT'])
            if fault == 'root-count':
                struct.pack_into('<Q', expected, 16, 5)
            elif fault == 'root-extent':
                struct.pack_into('<Q', expected, 8, len(expected))
            elif fault == 'opaque-atom':
                struct.pack_into('<Q', expected, bindings[0][0], 7)
            else:
                expected[bindings[0][0] + 16] = ord('+')
            state[at:at + len(expected)] = expected
            expected = bytes(expected)
        elif fault == 'atom-offset':
            put(state, word(state, k['HE_BIND_OUT']), bindings[0][0] + 1)
        elif fault == 'duplicate-id':
            put(state, word(state, k['HE_BIND_OUT']) + 24, bindings[0][1])
        elif fault == 'unknown-id':
            put(state, word(state, k['HE_BIND_OUT']) + 8, word(state, k['HMC_POOL_N']))
        elif fault == 'missing-binding':
            put(state, k['HE_BIND_N'], len(bindings) - 1)
        elif fault == 'empty-bindings':
            put(state, k['HE_BIND_N'], 0)
        elif fault == 'binding-cap-overflow':
            put(state, k['HE_BIND_CAP'], (1 << 64) - 1)
        elif fault == 'pool-cap-overflow':
            put(state, k['HMC_POOL_CAP'], (1 << 64) - 1)
        try:
            assembler.run(driver, expected)
        except PacketRejected:
            assert word(state, k['HMC_UNKNOWN']) == 1
        else:
            raise AssertionError(('native assembler admitted invalid input', fault))
        record('original-domain-and-structure-refusal-' + fault)

    for fault in ('expected', 'export', 'binding-offset', 'binding-id', 'owned-slot',
                  'root-slot', 'outer-frame', 'captured-frame', 'captured-source',
                  'completion', 'output-source', 'output-table', 'output-size'):
        driver, expected, _, bindings = setup(*baseline)
        state, k = driver.state, {**driver.k, **packet.C}
        changed = []

        def drift(current, status):
            if changed or status != k['HMC_CONTINUE']:
                return None
            phase = word(state, k['HK_PHASE'])
            terminal = fault.startswith('output-')
            if phase != (2 if terminal else 1):
                return None
            changed.append(fault)
            if fault == 'expected':
                return expected[:-1] + bytes((expected[-1] ^ 1,))
            if fault == 'export':
                at = word(state, k['HE_OUTPUT']) + len(expected) - 1
            elif fault == 'binding-offset':
                at = word(state, k['HE_BIND_OUT'])
            elif fault == 'binding-id':
                at = word(state, k['HE_BIND_OUT']) + 8
            elif fault == 'owned-slot':
                at = word(state, k['HMC_POOL']) + bindings[0][1] * 32 + 8
            elif fault == 'root-slot':
                at = word(state, k['HMC_POOL']) + word(state, k['HE_IDENTIFIER']) * 32 + 8
            elif fault == 'outer-frame':
                at = k['HMC_EFFECT_AT'] + 8
            elif fault == 'captured-frame':
                at = k['HK_OUTER_COPY'] + 8
            elif fault == 'captured-source':
                at = word(state, k['HK_SHADOW']) + len(expected) - 1
            elif fault == 'completion':
                at = k['HMC_COMPLETED']
            elif fault == 'output-source':
                at = word(state, k['HK_OUTPUT']) + 24
            elif fault == 'output-table':
                at = word(state, k['HK_OUTPUT']) + word(state, k['HK_SIZE']) - 1
            else:
                at = k['HK_SIZE']
            state[at] ^= 1
            return None

        try:
            assembler.run(driver, expected, hook=drift)
        except PacketRejected:
            assert changed == [fault]
            assert word(state, k['HMC_OBJECT_FINISHED']) == 0
        else:
            raise AssertionError(('native assembler admitted changed custody', fault))
        record('initial-to-terminal-custody-refusal-' + fault)

    driver, expected, oracle, _ = setup(*baseline)
    assert assembler.run(driver, expected) == oracle
    assert assembler.call(driver.state, expected) == common.C['HMC_BAD']
    assert word(driver.state, common.C['HMC_OBJECT_FINISHED']) == 0
    record('same-sequence-replay-refused')
    driver, expected, _, _ = setup(*baseline)
    assert assembler.call(driver.state, expected, workspace=b'x') == common.C['HMC_BAD']
    assert word(driver.state, common.C['HMC_RESULT_N']) == 0
    record('undeclared-workspace-refused')
    driver, expected, oracle, _ = setup(*baseline)
    state, k = driver.state, driver.k
    allocated = word(state, k['HMC_DATA_NEXT'])
    assert k['HMC_DATA'] <= allocated < len(state)
    held = bytes(state[:allocated])
    del state[allocated:]
    assert bytes(state) == held
    prior_resizes = len(assembler.resizes)
    assert assembler.run(driver, expected) == oracle
    assert len(assembler.resizes) > prior_resizes
    assert all(row['phase'] == 0 for row in assembler.resizes)
    record('actual-allocation-before-complete-capture', resizes=len(assembler.resizes),
           complete_owned_prefix_bytes=allocated)
    driver, expected, oracle, _ = setup(*baseline, defer_completion=True)
    assert driver.packet_before_completion == oracle
    record('actual-pending-export-assembly-and-native-outer-completion', bytes=len(oracle))
    return dict(cases=rows, export_operations=operations,
                native_assembler_calls=assembler.calls, native_assembler_resizes=assembler.resizes,
                value_calls=values.calls)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('image', 'export-image', 'integer-image', 'reference', 'generation-root',
                 'generation-helper', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir()
    sys.set_int_max_str_digits(0)
    sys.dont_write_bytecode = True

    def pin(path):
        path = Path(path)
        st = path.lstat()
        assert path.is_file() and not path.is_symlink() and st.st_nlink == 1
        raw = path.read_bytes()
        after = path.lstat()
        assert (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns) == (
            after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns)
        return dict(bytes=len(raw), sha256=sha256(raw).hexdigest(), mode=st.st_mode & 0o7777)

    paths = [args.image, args.export_image, args.integer_image, args.generation_root,
             args.generation_helper, Path(__file__), Path(packet.__file__), Path(common.__file__)]
    paths += [args.reference / name for name in ('hia_heap_bound_native.py',
              'hia_static_budget_native.py', 'hia_instruction_policy_native.py')]
    before = {str(path): pin(path) for path in paths}
    assert before[str(args.reference / 'hia_heap_bound_native.py')]['sha256'] == (
        'cf0c1ebdedc96bff20d8d3c7074faec13b953ef980d5bd1bfd990b0cd8179628')
    assert before[str(args.generation_helper)]['bytes'] == 9905
    assert before[str(args.generation_helper)]['sha256'] == (
        '0ef8bf72969c273ec1b8db9d0ccbdfa9a007229424df3eddd9296d6b4666335d')
    spec = importlib.util.spec_from_file_location('actual_parent_extension_transport', args.generation_helper)
    parentmod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(parentmod)
    bound = {str(args.generation_helper): parentmod.pin(args.generation_helper),
             str(args.generation_root): parentmod.check(args.generation_root, parentmod.PARENT_PIN)}
    for row in json.loads((parentmod.BUILD / 'current-resource-catalog.json').read_bytes()):
        path = args.generation_root.parent / row['artifact']
        bound[str(path)] = parentmod.check(path, (row['words'][2], row['sha256']))
    path = args.generation_root.parent / 'hia-result-value-extension.so'
    bound[str(path)] = parentmod.check(path, parentmod.EXT_PIN)
    parent = parentmod.ParentExtension(args.generation_root).initialize()
    values = ActualValues(parent=parent)
    report = dict(schema='hia.heap-kernel-packet.native-controls.v1', passed=False,
                  whole_heap_qualified=False, installed_native_product_qualified=False,
                  before=before, bound_parent_inputs=bound, binding_events=parent.rows)
    started = time.monotonic()
    assembler = exporter = integer = None
    try:
        assembler = Assembler(args.image.read_bytes())
        exporter = Native(args.export_image.read_bytes())
        integer = NativeImage(args.integer_image.read_bytes())
        heap, transport = original(args.reference)
        report.update(controls(assembler, exporter, integer, values, heap, transport))
        assert len(report['cases']) == 40 and all(row['passed'] for row in report['cases'])
        values.close()
        values = None
        report['passed'] = True
    except BaseException as error:
        import traceback
        report.update(error=repr(error), traceback=traceback.format_exc())
        raise
    finally:
        if values is not None:
            report['value_calls'] = values.calls
            report.update(getattr(values, 'observations', {}))
            try:
                values.close()
            except BaseException as error:
                report['cleanup_error'] = repr(error)
        for image in (assembler, exporter, integer):
            if image is not None:
                image.close()
        report['elapsed_seconds'] = time.monotonic() - started
        report['after'] = {str(path): pin(path) for path in paths}
        report['inputs_unchanged'] = report['before'] == report['after']
        report['bound_inputs_unchanged'] = all(parentmod.pin(path) == held for path, held in bound.items())
        report['passed'] = (report['passed'] and report['inputs_unchanged']
                            and report['bound_inputs_unchanged'] and 'cleanup_error' not in report)
        (args.output / 'report.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
    print(json.dumps(dict(passed=report['passed'], cases=len(report['cases']),
                          native_calls=len(report['native_assembler_calls']),
                          elapsed_seconds=report['elapsed_seconds'])), flush=True)
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())

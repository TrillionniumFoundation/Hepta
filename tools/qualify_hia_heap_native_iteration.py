"""Execute the production iteration image with actual native Parent Values.

The auxiliary image only issues outer permissions, adopts already-owned real
Value capabilities and consumes completed receipts.  All copy, iteration,
exception construction, ownership transitions and final custody checks execute
the production role.  Original dictionary mutation cases run against CPython.
"""
from pathlib import Path
from hashlib import sha256
import argparse, importlib.util, json, struct, time, traceback
from tools import generate_hia_heap_native_common as common
from tools import generate_hia_heap_native_pool as pool
from tools import generate_hia_heap_native_value_protocol as protocol
from tools import generate_hia_heap_native_objects as objects
from tools import generate_hia_heap_native_iteration as iteration
from tools.qualify_hia_heap_native_mechanics import Native, initial, put, word
from tools.qualify_hia_heap_native_objects import ActualValues, Driver, original_functions
from tools.qualify_hia_heap_native_value_protocol import frame
from tools import qualify_hia_result_value_dict_iterator as reference

PROBE = r'''
def heap_iteration_fixture(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(w)!=0 or length(s)<8 or length(o)<HMC_DATA:
        return HMC_BAD
    operation=hword(s,0)
    if operation==0 and length(s)==24:
        return heffect(o,hword(s,8),hword(s,16),0,0,0,0,0,20001)
    if operation==4 and length(s)==16:
        if hcompletion(o,hword(s,8),20001):
            return 0
        return 1
    if operation==5 and length(s)==16:
        identifier=hp_adopt(o,hword(s,8))
        hput(o,HMC_VALUE,identifier)
        if identifier==HMC_MAX:
            return 1
        return 0
    return HMC_BAD
'''


def fixture_source():
    return common.bind(PROBE + '\n' + pool.SOURCE)


class Pair:
    def __init__(self, image, fixture):
        self.production = Native(image)
        self.fixture = Native(fixture)
        self.production_calls = 0
        self.fixture_calls = 0

    def call(self, state, *words):
        if words == (1,):
            self.production_calls += 1
            return self.production.call(state)
        if words == (2,):
            self.production_calls += 1
            return self.production.call(state, 1)
        self.fixture_calls += 1
        return self.fixture.call(state, *words)

    def close(self):
        self.production.close()
        self.fixture.close()


class IterationDriver(Driver):
    def __init__(self, native, value, size=1 << 20):
        super().__init__(native, None, value)
        self.k.update(iteration.C)
        self.state = initial(size)


class ReferenceTransport:
    def __init__(self, value):
        self.value = value

    def call(self, request, on=16384):
        assert on == 16384
        return self.value.call(request)


def controls(native, value, originals):
    rows, histories, resizes = [], [], []
    value.observations = dict(cases=rows, objects=histories, resize_events=resizes)
    encoders = {1: originals['hia_heap_bound_native.py']['_wire'],
                2: originals['hia_instruction_policy_native.py']['transport']}

    def record(case, **facts):
        rows.append(dict(case=case, passed=True, **facts))

    def finish(d):
        histories.extend(d.history)
        resizes.extend(d.resize_events)
        assert not d.integer_calls
        for cap in list(value.owned):
            value.release(cap)
        assert not value.owned
        assert word(value.request(47, magic=b'HIABVQ04'), 48) == value.initial_live

    def scalar_py(v, cap):
        return v.python(cap)

    for profile in (1, 2):
        for count in (0, 1, 16, 128):
            d = IterationDriver(native, value, 32768)
            v = reference.Values(ReferenceTransport(value))
            original = v.dictionary([(str(i), i) for i in range(count)])
            source_id = d.adopt(original)
            before = len(value.calls)
            result = d.run('HP_COPY', source_id, profile)
            copied = d.capability(result['identifier'])
            assert result['outcome'] == 0 and result['wire'] == encoders[profile](result['identifier'])
            assert word(value.request(8, a=original, b=copied), 48) == 0
            assert word(value.request(7, a=copied), 48) == count
            for i in range(count):
                key = value.scalar(str(i))
                a, b = value.cap(9, a=original, b=key), value.cap(9, a=copied, b=key)
                assert word(value.request(8, a=a, b=b), 48) == 1
            v.set(original, 'original-only', 91)
            v.set(copied, 'copy-only', 92)
            assert word(value.request(7, a=original), 48) == count + 1
            assert word(value.request(7, a=copied), 48) == count + 1
            for dictionary, absent in ((original, 'copy-only'), (copied, 'original-only')):
                rc, reply = value.call(frame(9, a=dictionary, b=value.scalar(absent)))
                assert rc == 0 and word(reply, 8) == 3
            assert any(call['magic'] == 'HIAHVP01' and call['op'] == 1 for call in value.calls[before:])
            record('copy-independent-container-shared-value-identity', profile=profile, entries=count,
                   state_resizes=len(d.resize_events))
            finish(d)

    # A shallow copy must share the same nested list, including later mutation.
    for profile in (1, 2):
        d = IterationDriver(native, value)
        inner = value.container(5, [value.scalar(1)])
        key = value.scalar('nested')
        original = value.container(6, [(key, inner)])
        source_id = d.adopt(original)
        copied = d.capability(d.run('HP_COPY', source_id, profile)['identifier'])
        nested = value.cap(9, a=copied, b=key)
        assert word(value.request(8, a=inner, b=nested), 48) == 1
        value.request(16, a=inner, b=value.scalar(2))
        assert word(value.request(7, a=nested), 48) == 2
        record('copy-preserves-live-nested-reference', profile=profile)
        finish(d)

    mutation_names = []
    for name, items, actions in reference.mutation_cases():
        mutation_names.append(name)
        for profile in (1, 2):
            for primitive, keys in (('HP_ITER_KEYS', True), ('HP_ITER_VALUES', False)):
                d = IterationDriver(native, value, 32768)
                v = reference.Values(ReferenceTransport(value))
                actual_dict = v.dictionary(items)
                source_id = d.adopt(actual_dict)
                py_dict = dict(items)
                expected_iter = iter(py_dict if keys else py_dict.values())
                result = d.run(primitive, source_id, profile)
                assert result['outcome'] == 0 and result['wire'] == encoders[profile](result['identifier'])
                iterator_id = result['identifier']
                compared = 0

                def next_pair():
                    nonlocal compared
                    expected = reference.oracle_next(expected_iter)
                    actual = d.run('HP_NEXT', iterator_id, profile)
                    if expected[0] == 'error':
                        assert actual['outcome'] == 1 and actual['wire'] == b''
                        assert value.exception(d.capability(actual['identifier'])) == expected[1]
                    elif expected[0] == 'end':
                        assert actual['outcome'] == 0 and actual['wire'] == encoders[profile]([True, 0])
                        assert actual['identifier'] == 0
                    else:
                        assert actual['outcome'] == 0
                        assert actual['wire'] == encoders[profile]([False, actual['identifier']])
                        observed = scalar_py(v, d.capability(actual['identifier']))
                        assert observed == expected[1] and type(observed) is type(expected[1]), (name, observed, expected)
                    compared += 1

                for action in actions:
                    if action == 'next':
                        next_pair()
                    elif action[0] == 'set':
                        _, key, item = action
                        v.set(actual_dict, key, item)
                        py_dict[key] = item
                    elif action[0] == 'del':
                        v.delete(actual_dict, action[1])
                        del py_dict[action[1]]
                    else:
                        raise AssertionError(action)
                for _ in range(len(py_dict) + 3):
                    next_pair()
                record('original-dictionary-mutation-case', name=name, profile=profile,
                       primitive=primitive, compared_next=compared)
                finish(d)

    # Force the append-only pool to relocate on the one new result adoption.
    for primitive in ('HP_COPY', 'HP_ITER_KEYS', 'HP_ITER_VALUES'):
        d = IterationDriver(native, value)
        source_id = d.adopt(value.container(6, [(value.scalar('a'), value.scalar(7))]))
        for i in range(15):
            d.adopt(value.scalar(i))
        old = word(d.state, d.k['HMC_POOL'])
        before = bytes(d.state[old:old + 512])
        result = d.run(primitive, source_id, 2)
        new = word(d.state, d.k['HMC_POOL'])
        assert new != old and result['identifier'] == 16
        assert bytes(d.state[old:old + 512]) == bytes(512)
        assert bytes(d.state[new:new + 512]) == before
        record('pool-relocation-retains-source-and-appends-owned-result', primitive=primitive)
        finish(d)

    # Every fault below starts from one genuinely reached production state.
    # Clones are never submitted to Value and never acknowledge or drop an
    # actual token.  The original state alone continues the real operation.
    d = IterationDriver(native, value)
    source_id = d.adopt(value.container(6, [(value.scalar('k'), value.scalar(1))]))
    unrelated_id = d.adopt(value.scalar(88))
    d.begin('HP_COPY', source_id, 2)
    assert native.call(d.state, 1) == d.k['HMC_CONTINUE']
    held = bytes(d.state)
    k = d.k
    source_slot = word(held, k['HMC_POOL']) + source_id * 32
    shadow = word(held, k['HN_SHADOW'])

    def refused(snapshot, name, edits, command=1):
        mutant = bytearray(snapshot)
        for offset in edits:
            mutant[offset] ^= 1
        before = len(value.calls)
        pending = word(mutant, k['HMC_PENDING'])
        completed = word(mutant, k['HMC_COMPLETED'])
        finished = word(mutant, k['HMC_OBJECT_FINISHED'])
        code = native.call(mutant, command)
        assert code == (k['HMC_BAD'] if command == 1 else 1), (name, code, word(mutant, k['HMC_DETAIL']))
        assert word(mutant, k['HMC_OBJECT_FINISHED']) == finished
        assert word(mutant, k['HMC_PENDING']) == pending and word(mutant, k['HMC_COMPLETED']) == completed
        assert len(value.calls) == before
        if command == 1:
            assert word(mutant, k['HMC_UNKNOWN']) == 1 and word(mutant, k['HMC_CLEANUP_KNOWN']) == 0
        record(name, modified_offsets=edits)

    for i in range(128):
        refused(held, 'coordinated-outer-permission-byte', [k['HMC_EFFECT_AT'] + i, k['HMC_ISSUED'] + i])
    for i in range(64):
        refused(held, 'complete-owner-identity-byte', [k['HMC_MAGIC_AT'] + i])
    for i in range(32):
        refused(held, 'complete-source-capability-byte', [source_slot + i])
    unrelated_slot = word(held, k['HMC_POOL']) + unrelated_id * 32
    for i in range(32):
        refused(held, 'complete-unrelated-held-pool-slot-byte', [unrelated_slot + i])
    for i in range(word(held, k['HN_PREFIX_N'])):
        refused(held, 'complete-held-pool-prefix-snapshot-byte', [word(held, k['HN_PREFIX']) + i])
    for i in range(0, 512, 8):
        refused(held, 'complete-temporary-ledger-word', [k['HMC_TEMP'] + i])
    for i in range(0, 584, 8):
        refused(held, 'complete-object-control-word', [k['HO_PHASE'] + i])
    for i in range(0, k['HN_CAPTURE_N'], 8):
        refused(held, 'complete-iteration-control-word', [k['HN_PHASE'] + i])
    for i in range(0, 704, 8):
        if k['HV_STATE'] + i not in (k['HV_RETURN'], k['HV_RETURNED']):
            refused(held, 'complete-value-control-word', [k['HV_STATE'] + i])
    for field in ('HMC_POOL', 'HMC_POOL_N', 'HMC_POOL_CAP', 'HMC_DATA_NEXT'):
        refused(held, 'source-pool-allocation-boundary-' + field, [k[field]])
    for at in (0, 511, 512, 1095, 1152, 1535, 1816, 2048, 2751):
        refused(held, 'complete-held-shadow-boundary', [shadow + at])

    def stop_at_call(driver, code):
        if code == k['HV_CALL']:
            raise StopIteration

    try:
        d.execute(stop_at_call)
    except StopIteration:
        pass
    else:
        raise AssertionError('copy did not reach actual Value boundary')
    pending = bytes(d.state)
    for field in ('HO_PHASE', 'HN_PHASE', 'HN_OPERATION', 'HN_IDENTIFIER', 'HN_SHADOW', 'HV_RESUME'):
        refused(pending, 'late-before-enter-' + field, [k[field]], 2)
    assert native.call(d.state, 2) == 0
    assert native.call(d.state, 2) == 1
    entered = bytes(d.state)
    # A response not yet delivered cannot be treated as a completion.
    mutant = bytearray(entered)
    assert native.call(mutant, 1) == k['HMC_BAD']
    assert word(mutant, k['HV_PENDING']) == 2 and word(mutant, k['HMC_OBJECT_FINISHED']) == 0
    record('entered-undelivered-value-call-is-quarantined')
    request_at, request_n = word(d.state, k['HV_REQUEST']), word(d.state, k['HV_REQUEST_N'])
    rc, output = value.call(bytes(d.state[request_at:request_at + request_n]))
    d.state[k['HMC_VALUE_REPLY']:k['HMC_VALUE_REPLY'] + len(output)] = output
    put(d.state, k['HV_RETURN'], rc)
    put(d.state, k['HV_RETURNED'], 1)
    delivered = bytes(d.state)
    for field in ('HV_RETURN', 'HV_RETURNED', 'HV_REQUEST', 'HV_REQUEST_N', 'HV_OPERATION', 'HV_SEQUENCE'):
        refused(delivered, 'late-delivered-descriptor-' + field, [k[field]])
    refused(delivered, 'late-delivered-request-byte', [request_at + request_n - 1])
    refused(delivered, 'late-delivered-reply-magic', [k['HMC_VALUE_REPLY']])

    def stop_terminal(driver, code):
        if code == k['HMC_CONTINUE'] and word(driver.state, k['HN_PHASE']) == 2:
            raise StopIteration

    try:
        d.execute(stop_terminal)
    except StopIteration:
        pass
    else:
        raise AssertionError('production did not defer its final publication')
    terminal = bytes(d.state)
    at, n = word(terminal, k['HO_WIRE']), word(terminal, k['HO_WIRE_N'])
    result_slot = word(terminal, k['HMC_POOL']) + word(terminal, k['HN_RESULT']) * 32
    for i in range(n):
        refused(terminal, 'late-terminal-complete-wire-byte', [at + i])
    for i in range(32):
        refused(terminal, 'late-terminal-complete-result-capability-byte', [result_slot + i])
    for field in ('HO_RESULT_ID', 'HO_WIRE', 'HO_WIRE_N', 'HO_OUTCOME', 'HN_RESULT', 'HMC_VALUE', 'HMC_RESULT', 'HMC_RESULT_N'):
        refused(terminal, 'late-terminal-control-' + field, [k[field]])
    result = d.execute()
    assert result['wire'] == encoders[2](result['identifier'])
    completed = bytearray(d.state)
    assert native.call(completed, 1) == k['HMC_BAD']
    record('completed-permission-cannot-reenter-or-republish')
    finish(d)

    # Real size-change RuntimeError, actual construction temps and consumed
    # drop receipts are reached before each adversarial clone is exercised.
    d = IterationDriver(native, value)
    dictionary = value.container(6, [(value.scalar('a'), value.scalar(1))])
    source_id = d.adopt(dictionary)
    iterator_id = d.run('HP_ITER_VALUES', source_id, 2)['identifier']
    value.request(10, a=dictionary, b=value.scalar('b'), c=value.scalar(2))
    d.begin('HP_NEXT', iterator_id, 2)
    observed_message = observed_temp = observed_drop = False

    def faults(driver, code):
        nonlocal observed_message, observed_temp, observed_drop
        state = driver.state
        if not observed_message and word(state, k['HO_ERROR_MESSAGE_N']) == 40:
            observed_message = True
            raw = bytes(state)
            message = word(state, k['HO_ERROR_MESSAGE'])
            for i in range(40):
                refused(raw, 'actual-runtime-error-message-byte', [message + i])
        if not observed_temp and word(state, k['HMC_TEMP'] + 24) == 1 and code == k['HMC_CONTINUE']:
            observed_temp = True
            for i in range(32):
                refused(bytes(state), 'actual-owned-exception-temporary-byte', [k['HMC_TEMP'] + i])
        if code == k['HV_CALL'] and word(state, k['HV_OPERATION']) == 78:
            observed_drop = True
            assert native.call(state, 2) == 0
            a, n = word(state, k['HV_REQUEST']), word(state, k['HV_REQUEST_N'])
            rc, out = value.call(bytes(state[a:a+n]))
            state[k['HMC_VALUE_REPLY']:k['HMC_VALUE_REPLY'] + len(out)] = out
            put(state, k['HV_RETURN'], rc)
            put(state, k['HV_RETURNED'], 1)
            raw = bytes(state)
            refused(raw, 'actual-consumed-drop-unknown-return-retains-token-state', [k['HV_RETURN']])
            refused(raw, 'actual-consumed-drop-known-acknowledgement-mutated', [k['HMC_VALUE_REPLY'] + 88])
            # The Driver normally performs the mechanical call. It has now
            # already happened once, so resume at the next production step.
            raise InterruptedError

    while True:
        try:
            result = d.execute(faults)
            break
        except InterruptedError:
            continue
    assert observed_message and observed_temp and observed_drop
    assert result['outcome'] == 1 and value.exception(d.capability(result['identifier'])) == 'dictionary changed size during iteration'
    record('canonical-runtime-error-and-real-drop-once-only-custody')
    finish(d)
    return rows, histories, resizes, mutation_names


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('image', 'fixture-image', 'generation-root', 'generation-helper', 'reference', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(mode=0o700)
    pins = {}

    def pin(path):
        raw = path.read_bytes()
        return dict(bytes=len(raw), sha256=sha256(raw).hexdigest())

    for path in (args.image, args.fixture_image, args.generation_helper, Path(reference.__file__)):
        pins[str(path)] = pin(path)
    assert pins[str(args.generation_helper)] == dict(bytes=9905, sha256='0ef8bf72969c273ec1b8db9d0ccbdfa9a007229424df3eddd9296d6b4666335d')
    assert pins[str(Path(reference.__file__))] == dict(bytes=20045, sha256='7063f5dd13dde2bc2f1b2dd9e804fb986b21de484f2bd487f071f7e676e865ad')
    spec = importlib.util.spec_from_file_location('iteration_actual_parent', args.generation_helper)
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    helper.check(args.generation_root, helper.PARENT_PIN)
    for row in json.loads((helper.BUILD / 'current-resource-catalog.json').read_bytes()):
        path = args.generation_root.parent / row['artifact']
        helper.check(path, (row['words'][2], row['sha256']))
        pins[str(path)] = pin(path)
    helper.check(args.generation_root.parent / 'hia-result-value-extension.so', helper.EXT_PIN)
    pins[str(args.generation_root)] = pin(args.generation_root)
    pins[str(args.generation_root.parent / 'hia-result-value-extension.so')] = pin(args.generation_root.parent / 'hia-result-value-extension.so')
    report = dict(schema='hia.heap-native-iteration.actual-parent.v1', passed=False,
                  whole_heap_qualified=False, generic_iteration_qualified=False,
                  installed_native_product_qualified=False, inputs=pins)
    native = Pair(args.image.read_bytes(), args.fixture_image.read_bytes())
    value = None
    start = time.monotonic()
    try:
        parent = helper.ParentExtension(args.generation_root).initialize()
        value = ActualValues(parent=parent)
        cases, history, resized, names = controls(native, value, original_functions(args.reference))
        report.update(cases=cases, objects=history, resize_events=resized,
                      original_mutation_cases=names, actual_value_calls=value.calls,
                      actual_parent_binding_events=parent.rows)
        value.close()
        value = None
        report['passed'] = True
    except BaseException as error:
        report.update(error=repr(error), traceback=traceback.format_exc())
    finally:
        if value is not None:
            report.update(getattr(value, 'observations', {}))
            try:
                value.close()
            except BaseException as error:
                report['cleanup_error'] = repr(error)
            report['actual_value_calls'] = value.calls
        report.update(elapsed_seconds=time.monotonic() - start,
                      actual_production_calls=native.production_calls,
                      actual_fixture_calls=native.fixture_calls)
        native.close()
        report['inputs_unchanged'] = all(pin(Path(path)) == held for path, held in pins.items())
        report['passed'] = report['passed'] and report['inputs_unchanged'] and 'cleanup_error' not in report
        (args.output / 'report.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
    print(json.dumps({key: report.get(key) for key in ('passed', 'elapsed_seconds', 'error', 'cleanup_error', 'actual_production_calls', 'inputs_unchanged')}), flush=True)
    raise SystemExit(0 if report['passed'] else 1)


if __name__ == '__main__':
    main()

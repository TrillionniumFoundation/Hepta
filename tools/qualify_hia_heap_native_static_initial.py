"""Qualify role 89 against the original complete BudgetContext initializer.

The old Python class and pool are private reference observations only.  Every
retain, scalar, dictionary, set and drop under test uses the actual native
Parent Value entry.  Mutant continuations never invoke Value or consume/drop
their borrowed capabilities.  This gate does not qualify a whole static owner.
"""
from pathlib import Path
from hashlib import sha256
import argparse, ast, ctypes as C, importlib.util, json, mmap, os, stat, struct, sys, time, traceback

from tools import generate_hia_heap_native_common as common
from tools import generate_hia_heap_native_value_protocol as protocol
from tools import generate_hia_heap_native_static_initial as author
from tools.qualify_hia_heap_native_mechanics import Native, initial, put, word
from tools.qualify_hia_heap_native_index import Native as Image
from tools.qualify_hia_heap_native_objects import ActualValues
from tools.qualify_hia_heap_native_value_protocol import frame

ORIGINAL = {
    'hia_static_budget_native.py': (16396, '6b838220703fdda0f9d5063f16416ee86518cc0be80ef9dd281fc3d9c04bef41'),
    'hia_instruction_policy_native.py': (3257, '73e771f4819199849f2d6148ec9d6e6c1ad9e90c847e6f95c7f32214e5e30e23'),
    'hia_native_value_graph.py': (18977, '03145d98634cf06a00c2fcf53925580201e7b96dabca1eba32057f3d24285d29'),
}
FIXTURE = 'd164be854bfa1d83d0112529e83de9b177616c0a5392792104153e2062f3cedc'
PARENT_HELPER = (9905, '0ef8bf72969c273ec1b8db9d0ccbdfa9a007229424df3eddd9296d6b4666335d')
MASK = (1 << 64) - 1


def digest(raw):
    return dict(bytes=len(raw), sha256=sha256(raw).hexdigest())


def physical(path):
    path = Path(path).absolute()
    before = path.lstat()
    assert stat.S_ISREG(before.st_mode), str(path)
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        opened = os.fstat(fd)
        assert (opened.st_dev, opened.st_ino) == (before.st_dev, before.st_ino)
        with os.fdopen(fd, 'rb', closefd=False) as stream:
            raw = stream.read()
        after = os.fstat(fd)
        assert (opened.st_size, opened.st_mtime_ns, opened.st_ctime_ns, opened.st_mode) == (after.st_size, after.st_mtime_ns, after.st_ctime_ns, after.st_mode)
        assert len(raw) == opened.st_size
    finally:
        os.close(fd)
    final = path.lstat()
    assert (final.st_dev, final.st_ino, final.st_mode, final.st_size, final.st_mtime_ns, final.st_ctime_ns) == (before.st_dev, before.st_ino, before.st_mode, before.st_size, before.st_mtime_ns, before.st_ctime_ns)
    return raw, dict(**digest(raw), mode=stat.S_IMODE(before.st_mode))


def original_initializer(directory, hold):
    """Run the exact original class bodies; do not reimplement __init__."""
    trees = {}
    for name, expected in ORIGINAL.items():
        raw = hold(directory / name)
        assert (len(raw), sha256(raw).hexdigest()) == expected
        trees[name] = ast.parse(raw)
    selected = []
    specifications = (
        ('hia_instruction_policy_native.py', ast.FunctionDef, 'transport'),
        ('hia_native_value_graph.py', ast.ClassDef, 'NativeObjectPool'),
        ('hia_static_budget_native.py', ast.ClassDef, 'BudgetContext'),
    )
    for name, kind, identifier in specifications:
        items = [node for node in trees[name].body if isinstance(node, kind) and node.name == identifier]
        assert len(items) == 1
        selected.extend(items)
    assignments = {node.targets[0].id: ast.literal_eval(node.value)
                   for node in trees['hia_static_budget_native.py'].body
                   if isinstance(node, ast.Assign) and len(node.targets) == 1
                   and isinstance(node.targets[0], ast.Name) and node.targets[0].id in ('BASE', 'POLICY_KEYS')}
    assert assignments['BASE'] == 8192 and len(assignments['POLICY_KEYS']) == 4
    scope = dict(struct=struct, mmap=mmap, _RELEASED_OBJECT=object(), **assignments)
    future = ast.ImportFrom(module='__future__', names=[ast.alias(name='annotations')], level=0)
    tree = ast.fix_missing_locations(ast.Module(body=[future, *selected], type_ignores=[]))
    exec(compile(tree, 'original-cec/complete-BudgetContext-and-NativeObjectPool', 'exec'), scope)
    return scope['BudgetContext'], scope['transport'], scope['POLICY_KEYS']


def envelope(mode, allow_chain, allow_heap, capabilities, schema, document):
    assert len(capabilities) == 6
    out = bytearray(256)
    out[:8] = b'HIASHQ01'
    struct.pack_into('<3Q', out, 8, mode, int(allow_chain), int(allow_heap))
    for i, cap in enumerate(capabilities):
        struct.pack_into('<3Q', out, 32 + i * 24, *cap)
    struct.pack_into('<2Q', out, 240, len(schema), len(document))
    return bytes(out) + schema + document


class Driver:
    def __init__(self, image, fixture, value, parent):
        self.image_raw, self.fixture_raw = image, fixture
        self.image, self.fixture = Image(image), Native(fixture)
        self.value, self.parent = value, parent
        self.k = {**common.C, **protocol.C, **author.C}
        self.calls, self.foreign, self.resizes = [], [], []

    def call(self, state, raw, workspace=b''):
        source = C.create_string_buffer(raw)
        target = (C.c_ubyte * len(state)).from_buffer(state)
        work = C.create_string_buffer(workspace) if workspace else None
        code = int(self.image.entry(source, len(raw), target, len(state), work, len(workspace)))
        del target
        assert source.raw[:len(raw)] == raw
        if work is not None:
            assert work.raw[:len(workspace)] == workspace
        self.calls.append(dict(input=digest(raw), returncode=code,
                               phase=word(state, self.k['SI_PHASE']),
                               action=word(state, self.k['SI_VALUE_ACTION']),
                               index=word(state, self.k['SI_INDEX']),
                               detail=word(state, self.k['HMC_DETAIL'])))
        return code

    def state(self, raw, mode, allow_heap, size=65536):
        k = self.k
        # The fixture issues the original outer permission.  It supplies a
        # real Parent identity, but is not the complete production caller.
        input_wire = b'actual outer request\x00' + raw
        end = (k['HMC_DATA'] + len(input_wire) + 7) & ~7
        state = initial(max(size, end))
        state[k['HMC_DATA']:k['HMC_DATA'] + len(input_wire)] = input_wire
        for name, value in (
            ('HMC_INPUT', k['HMC_DATA']), ('HMC_INPUT_N', len(input_wire)),
            ('HMC_DATA_NEXT', end), ('HMC_MODE', mode),
            ('HMC_PROFILE', k['HMC_STATIC']), ('HMC_FLAGS', k['HMC_STATIC']),
            ('HMC_ALLOW_HEAP_CALLBACK', int(allow_heap)),
            ('HMC_ROOT', C.addressof(self.parent.owner.context)), ('HMC_PID', os.getpid()),
        ):
            put(state, k[name], value)
        assert self.fixture.call(state, 0, k['HP_WIRE_INITIAL'], 0) == k['HMC_EFFECT']
        return state

    def resize(self, state):
        k = self.k
        need = word(state, k['HMC_RESIZE_NEEDED'])
        assert len(state) < need <= 256 * 1024 * 1024
        self.resizes.append(dict(old=len(state), needed=need, phase=word(state, k['SI_PHASE'])))
        state.extend(bytes(need - len(state)))
        put(state, k['HMC_RESIZE_NEEDED'], 0)

    def run(self, state, raw, snapshots=None):
        k = self.k
        held_input = bytes(state[word(state, k['HMC_INPUT']):word(state, k['HMC_INPUT']) + word(state, k['HMC_INPUT_N'])])
        issued = bytes(state[k['HMC_ISSUED']:k['HMC_ISSUED'] + 128])
        def retain(stage):
            if snapshots is not None:
                key = (stage, word(state, k['SI_PHASE']), word(state, k['SI_INDEX']), word(state, k['SI_COUNT']))
                if key not in snapshots:
                    snapshots[key] = bytes(state)
        before = len(self.foreign)
        for turn in range(10000):
            retain('before')
            code = self.call(state, raw)
            retain('step')
            if code == k['HMC_CONTINUE']:
                continue
            if code == k['HMC_RESIZE']:
                self.resize(state)
                continue
            if code == k['HV_CALL']:
                assert self.call(state, struct.pack('<Q', 1)) == 0
                retain('entered')
                at, n = word(state, k['HV_REQUEST']), word(state, k['HV_REQUEST_N'])
                request = bytes(state[at:at + n])
                rc, reply = self.value.call(request)
                assert len(reply) == k['HV_REPLY_BYTES']
                state[k['HMC_VALUE_REPLY']:k['HMC_VALUE_REPLY'] + len(reply)] = reply
                put(state, k['HV_RETURN'], rc)
                put(state, k['HV_RETURNED'], 1)
                self.foreign.append(dict(request=request.hex(), reply=reply[:176].hex(),
                                         request_pin=digest(request), reply_pin=digest(reply),
                                         returncode=rc, action=word(state, k['SI_VALUE_ACTION']),
                                         index=word(state, k['SI_VALUE_INDEX'])))
                retain('returned')
                continue
            assert code == 0, (code, word(state, k['SI_PHASE']), word(state, k['HMC_DETAIL']))
            assert word(state, k['SI_PHASE']) == 32
            assert word(state, k['SI_READY']) == word(state, k['HMC_SEQUENCE']) == 1
            assert word(state, k['HMC_POOL_N']) == word(state, k['SI_COUNT']) == 12
            assert word(state, k['HMC_PENDING']) == 1
            assert word(state, k['HMC_COMPLETED']) == word(state, k['HMC_OBJECT_FINISHED']) == 0
            assert bytes(state[k['HMC_ISSUED']:k['HMC_ISSUED'] + 128]) == issued
            assert bytes(state[word(state, k['HMC_INPUT']):word(state, k['HMC_INPUT']) + word(state, k['HMC_INPUT_N'])]) == held_input
            assert state[k['HMC_TEMP']:k['HMC_TEMP_END']] == bytes(512)
            at, n = word(state, k['HMC_RESULT']), word(state, k['HMC_RESULT_N'])
            wire = bytes(state[at:at + n])
            assert len(self.foreign) - before == 18
            terminal = bytes(state)
            assert self.call(state, struct.pack('<Q', 2) + raw) == 0
            assert bytes(state) == terminal, 'READY reread mutated the completed frame'
            retain('ready')
            return wire, self.foreign[before:]
        raise AssertionError('native static initialization did not terminate')

    def capability(self, state, identifier):
        at = word(state, self.k['HMC_POOL']) + identifier * 32
        assert identifier < word(state, self.k['HMC_POOL_N']) and word(state, at + 24) == 1
        return struct.unpack_from('<3Q', state, at)

    def close(self):
        assert self.image.image[:] == self.image_raw
        assert self.fixture.image[:] == self.fixture_raw
        self.image.close(); self.fixture.close()


def actual_inputs(value):
    program = {'label': 'retained-program', 'number': 71}
    limits = (None, False, 2 ** 130 + 17, '限额\ud800')
    policy = {'max_vm_ticks': 43}
    def make(v):
        if type(v) is dict:
            return value.container(6, [(make(k), make(item)) for k, item in v.items()])
        return value.scalar(v)
    caps = [make(program), *(make(v) for v in limits), make(policy)]
    assert len(set(caps)) == 6
    return program, limits, policy, caps


def observe_pool(driver, state, caps, policy_keys):
    value, k = driver.value, driver.k
    held = [driver.capability(state, i) for i in range(12)]
    assert all(cap in value.owned for cap in held) and len(set(held)) == 12
    assert word(value.request(7, magic=b'HIABVQ06', a=held[0]), 16) == 0
    for i, borrowed in enumerate(caps, 1):
        assert held[i] != borrowed
        assert word(value.request(8, a=held[i], b=borrowed), 48) == 1
        assert value.request(7, magic=b'HIABVQ06', a=borrowed)[:24] == value.request(7, magic=b'HIABVQ06', a=held[i])[:24]
    metadata = value.request(7, magic=b'HIABVQ06', a=held[7])
    assert word(metadata, 16) == 13 and word(metadata, 48) == 4
    snapshot = value.cap(128, magic=b'HIABVQ05', a=held[7])
    observed = []
    for i in range(4):
        item = value.cap(12, magic=b'HIABVQ07', a=snapshot, b=value.scalar(i))
        observed.append(value.text(item))
    assert set(observed) == set(policy_keys)
    assert [value.text(held[i]) for i in range(8, 12)] == list(policy_keys)
    # The pool owns six independent retains, not the six incoming handles.
    for cap in held:
        value.release(cap)
    for borrowed in caps:
        assert borrowed in value.owned
        value.request(7, magic=b'HIABVQ06', a=borrowed)
    return held


def request_order(rows, caps, keys):
    wanted = [(b'HIABVQ06', 2), *[(b'HIABVQ01', 5)] * 6, (b'HIABVQ06', 4)]
    wanted += [(magic, op) for _ in range(4) for magic, op in ((b'HIABVQ06', 2), (b'HIABVQ01', 10))]
    wanted += [(b'HIABVQ21', 125), (b'HIABVQ05', 78)]
    requests = [bytes.fromhex(row['request']) for row in rows]
    assert [(raw[:8], word(raw, 8)) for raw in requests] == wanted
    assert all(row['returncode'] == 0 and word(bytes.fromhex(row['reply']), 8) == 0 for row in rows)
    for i, cap in enumerate(caps):
        assert struct.unpack_from('<3Q', requests[1 + i], 24) == cap
    for i, key in enumerate(keys):
        assert requests[8 + 2 * i][128:] == key.encode('ascii')
    assert requests[-2][24:48] == requests[-1][24:48]
    assert word(bytes.fromhex(rows[-1]['reply']), 88) == word(bytes.fromhex(rows[-1]['reply']), 96) == 1


def custody_controls(driver, raw, initial_state, snapshots, record):
    k = driver.k
    before_value = len(driver.value.calls)
    def refuses(name, baseline, offsets=(), *, source=raw, values=(), workspace=b''):
        state = bytearray(baseline)
        for offset in offsets:
            assert 0 <= offset < len(state)
            state[offset] ^= 1
        for offset, replacement in values:
            put(state, offset, replacement)
        facts = tuple(word(state, k[n]) for n in ('HMC_PENDING', 'HMC_COMPLETED', 'HMC_OBJECT_FINISHED', 'HMC_POOL_N'))
        count = len(driver.value.calls)
        code = driver.call(state, source, workspace)
        assert code == k['HMC_BAD'], (name, code, word(state, k['HMC_DETAIL']))
        assert len(driver.value.calls) == count
        assert tuple(word(state, k[n]) for n in ('HMC_PENDING', 'HMC_COMPLETED', 'HMC_OBJECT_FINISHED', 'HMC_POOL_N')) == facts
        record(name, returncode=code, no_value_call=True, no_ack_or_drop=True)
    # Every invalid entry is exercised before any Value operation.
    for at, values in ((8, (0, 5, MASK)), (16, (2, MASK)), (24, (2, MASK)),
                       (240, (0, 15, MASK)), (248, (0, 15, MASK))):
        for value in values:
            edited = bytearray(raw); put(edited, at, value)
            refuses('entry-field-%d-%d' % (at, value), initial_state, source=bytes(edited))
    for i in (*range(8), *range(176, 240)):
        edited = bytearray(raw); edited[i] ^= 1
        refuses('entry-magic-reserved-byte-' + str(i), initial_state, source=bytes(edited))
    for i in range(6):
        edited = bytearray(raw); put(edited, 32 + i * 24, 0)
        refuses('missing-borrowed-cap-' + str(i), initial_state, source=bytes(edited))
    for n in (0, 7, 8, 15, 255, 256, len(raw) - 1):
        refuses('truncated-entry-' + str(n), initial_state, source=raw[:n])
    refuses('trailing-entry-byte', initial_state, source=raw + b'\0')
    refuses('nonempty-workspace', initial_state, workspace=b'\0')
    for name, replacement in (('HMC_ROOT', 0), ('HMC_PID', 0), ('HMC_MODE', 0),
                              ('HMC_ALLOW_HEAP_CALLBACK', 0), ('HMC_FLAGS', 1), ('HMC_PROFILE', 1),
                              ('HMC_POOL', k['HMC_DATA']), ('HMC_POOL_N', 1), ('HMC_POOL_CAP', 1),
                              ('HMC_POOL_PENDING_ACTIVE', 1), ('HMC_OBJECT_FINISHED', 1),
                              ('HMC_RESULT_N', 1), ('HMC_UNKNOWN', 1)):
        refuses('entry-state-' + name, initial_state, values=((k[name], replacement),))
    first = next(v for key, v in snapshots.items() if key[:2] == ('step', 1))
    for label, at, n in (('owner', k['HMC_MAGIC_AT'], 320), ('temporary', k['HMC_TEMP'], 512),
                         ('value-state', k['HV_STATE'], 704), ('captured-state', k['SI_PHASE'], 1024)):
        for offset in range(n):
            refuses('captured-%s-byte-%d' % (label, offset), first, (at + offset,))
    for offset in range(128):
        refuses('outer-issued-double-byte-' + str(offset), first,
                (k['HMC_ISSUED'] + offset, k['HMC_EFFECT_AT'] + offset))
    for offset in range(len(raw)):
        source_at, copy_at = word(first, k['SI_SOURCE']), word(first, k['SI_SOURCE_COPY'])
        refuses('original-source-double-byte-' + str(offset), first, (source_at + offset, copy_at + offset))
    original_at = word(first, k['HMC_INPUT'])
    for offset in (0, 7, word(first, k['HMC_INPUT_N']) - 1):
        refuses('outer-input-byte-' + str(offset), first, (original_at + offset,))
    # Each actual issued request supplies its own before/after-call boundary.
    issued = [(key, state) for key, state in snapshots.items() if key[0] == 'step' and word(state, k['HV_PENDING']) == 1]
    assert len(issued) == 18
    for ordinal, (key, state) in enumerate(issued):
        at, copy = word(state, k['HV_REQUEST']), word(state, k['HV_SNAPSHOT'])
        for offset in range(0, 128, 8):
            refuses('request-%d-double-word-%d' % (ordinal, offset), state, (at + offset, copy + offset), source=struct.pack('<Q', 1))
        if word(state, k['HV_REQUEST_N']) > 128:
            refuses('request-%d-double-tail' % ordinal, state, (at + 128, copy + 128), source=struct.pack('<Q', 1))
        refuses('request-%d-no-return-yet' % ordinal, state)
    returned = [(key, state) for key, state in snapshots.items() if key[0] == 'returned']
    assert len(returned) == 18
    for ordinal, (key, state) in enumerate(returned):
        for offset, replacement in ((k['HV_RETURN'], 2), (k['HV_RETURNED'], 0), (k['HMC_VALUE_REPLY'] + 8, 2)):
            refuses('actual-return-%d-field-%d' % (ordinal, offset), state, values=((offset, replacement),))
    adopted = [state for key, state in snapshots.items() if key[0] == 'step' and key[1] in (3, 6, 16, 17) and word(state, k['HV_PENDING']) == 0]
    assert adopted
    for ordinal, state in enumerate(adopted):
        for offset in (0, 24, 88, 128, 8192, 16383):
            refuses('actual-saved-reply-%d-byte-%d' % (ordinal, offset), state, (k['HMC_VALUE_REPLY'] + offset,))
        for offset in (0, 8, 16, 24):
            refuses('adoption-temp-%d-word-%d' % (ordinal, offset), state, (k['HMC_TEMP'] + offset,))
    ready = next(state for key, state in snapshots.items() if key[0] == 'ready')
    terminal = struct.pack('<Q', 2) + raw
    for offset in range(word(ready, k['SI_WIRE_N'])):
        refuses('terminal-wire-double-byte-' + str(offset), ready,
                (word(ready, k['SI_WIRE']) + offset, word(ready, k['SI_WIRE_COPY']) + offset), source=terminal)
    for index in range(12):
        for offset in (0, 8, 16, 24):
            refuses('terminal-pool-%d-word-%d' % (index, offset), ready,
                    (word(ready, k['HMC_POOL']) + index * 32 + offset,), source=terminal)
    for offset in (0, 8, 16, 24, 32, 176, 240, 248, 256, len(raw) - 1):
        changed = bytearray(terminal); changed[8 + offset] ^= 1
        refuses('terminal-original-source-byte-' + str(offset), ready, source=bytes(changed))
    for cmd in (b'', struct.pack('<Q', 1), struct.pack('<Q', 2), struct.pack('<Q', 3), raw):
        refuses('terminal-no-replay-' + sha256(cmd).hexdigest(), ready, source=cmd)
    assert len(driver.value.calls) == before_value


def verify_construction(args, hold):
    root = Path(author.__file__).absolute().parents[1]
    result = json.loads(hold(args.construction))
    assert result['passed'] and result['compiler_unchanged'] and result['head_unchanged'] and result['index_and_tracked_unchanged'] and result['source_unchanged']
    source_before = hold(args.construction.parent / 'source-before.json')
    source_after = hold(args.construction.parent / 'source-after.json')
    assert source_before == source_after
    for key, raw in (('source_before', source_before), ('source_after', source_after)):
        assert digest(raw) == {name: result[key][name] for name in ('bytes', 'sha256')}
        assert physical(args.construction.parent / ('source-before.json' if key == 'source_before' else 'source-after.json'))[1] == result[key]
    captured_sources = json.loads(source_before)
    for name in ('tools/generate_hia_heap_native_static_initial.py',
                 'tools/generate_hia_heap_native_common.py',
                 'tools/generate_hia_heap_native_value_protocol.py',
                 'tools/generate_hia_heap_native_pool.py',
                 'tools/generate_hia_program_llvm_common.py',
                 'examples/hia_bootstrap/heap_native_static_initial.hepta'):
        raw = hold(root / name)
        expected = captured_sources[name]
        assert digest(raw) == {key: expected[key] for key in ('bytes', 'sha256')}
        assert physical(root / name)[1]['mode'] == expected['mode']
    capture = json.loads(hold(args.construction.parent / 'compile-result.json'))
    assert result['construction'] == capture and capture['two_builds_identical']
    module = capture['modules']['static-initial']
    assert set(capture['modules']) == {'static-initial'} and module['two_builds_identical']
    source = hold(root / 'examples/hia_bootstrap/heap_native_static_initial.hepta')
    assert source == author.render().encode()
    assert digest(source) == dict(bytes=module['source_bytes'], sha256=module['source_sha256'])
    image = hold(args.image)
    assert Path(module['image']) == args.image
    assert digest(image) == dict(bytes=module['image_bytes'], sha256=module['image_sha256'])
    for key in ('receipt', 'second_receipt'):
        receipt = module[key]
        name = 'static-initial' if key == 'receipt' else 'static-initial-repeat'
        assert json.loads(hold(args.construction.parent / (name + '.receipt.json'))) == receipt
        actual_input = hold(args.construction.parent / (name + '.input.bin'))
        assert actual_input == source
        actual_output = hold(args.construction.parent / (name + '.output.bin'))
        assert sha256(actual_output).hexdigest() == receipt['output_sha256']
        assert actual_output[:len(image)] == image
        hold(args.construction.parent / (name + '.request.json'))
        assert receipt['status'] == 'returned' and receipt['abi_status'] == 0 and receipt['source_unchanged']
        assert receipt['forbidden_compiler_modules_loaded'] == []
        assert receipt['input_bytes'] == len(source) and receipt['input_sha256'] == sha256(source).hexdigest()
        assert receipt['artifact_sha256'] == result['compiler']['sha256']
        assert receipt['produced_bytes'] == len(image) and receipt['produced_sha256'] == sha256(image).hexdigest()
        assert hold(Path(receipt['produced_image'])) == image
    return image, dict(construction=digest(hold(args.construction)), module=module,
                       physical_generated_source=digest(source), compiler=result['compiler'])


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for name in ('image', 'construction', 'fixture-image', 'generation-root', 'generation-helper', 'original', 'output'):
        ap.add_argument('--' + name, type=Path, required=True)
    args = ap.parse_args()
    args.output.mkdir(mode=0o700)
    held, pins = {}, {}
    def hold(path):
        path = Path(path).absolute(); raw, pin = physical(path)
        if str(path) in held:
            assert held[str(path)] == raw and pins[str(path)] == pin
        held[str(path)], pins[str(path)] = raw, pin
        return raw
    def capture_modules():
        modules = {}
        for name, module in tuple(sys.modules.items()):
            if name == 'tools' or name == 'hepta' or name.startswith(('tools.', 'hepta.')):
                location = getattr(module, '__file__', None)
                if location:
                    modules[name] = str(Path(location).absolute())
                    hold(Path(location))
        return modules
    report = dict(schema='hia.native-static-initial.actual-parent.v1', passed=False,
                  whole_static_qualified=False, whole_heap_qualified=False,
                  complete_owner_dispatch_qualified=False, installed_native_product_qualified=False,
                  reference_scope='exact retained BudgetContext class, NativeObjectPool class and transport function',
                  role=89, inputs=pins, cases=[])
    def record(name, **facts):
        assert not any(row['case'] == name for row in report['cases']), name
        report['cases'].append(dict(case=name, passed=True, **facts))
    def save():
        pending = args.output / 'report.pending'
        with pending.open('w') as stream:
            json.dump(report, stream, indent=2, sort_keys=True); stream.write('\n')
            stream.flush(); os.fsync(stream.fileno())
        os.replace(pending, args.output / 'report.json')
    value = driver = parent = None
    started = time.monotonic()
    old_digits = sys.get_int_max_str_digits(); sys.set_int_max_str_digits(0)
    try:
        hold(Path(__file__)); capture_modules()
        image, construction = verify_construction(args, hold)
        report['actual_construction'] = construction
        fixture = hold(args.fixture_image)
        assert sha256(fixture).hexdigest() == FIXTURE
        BudgetContext, encode, keys = original_initializer(args.original, hold)
        helper_raw = hold(args.generation_helper)
        assert (len(helper_raw), sha256(helper_raw).hexdigest()) == PARENT_HELPER
        spec = importlib.util.spec_from_file_location('static_initial_actual_parent', args.generation_helper)
        helper = importlib.util.module_from_spec(spec); spec.loader.exec_module(helper)
        for row in json.loads(hold(helper.BUILD / 'current-resource-catalog.json')):
            artifact = args.generation_root.parent / row['artifact']
            helper.check(artifact, (row['words'][2], row['sha256'])); hold(artifact)
        helper.check(args.generation_root, helper.PARENT_PIN); hold(args.generation_root)
        extension = args.generation_root.parent / 'hia-result-value-extension.so'
        helper.check(extension, helper.EXT_PIN); hold(extension)
        parent = helper.ParentExtension(args.generation_root)
        capture_modules()
        parent.initialize()
        value = ActualValues(parent=parent)
        driver = Driver(image, fixture, value, parent)
        loaded = capture_modules()
        variants = [(f'mode-{mode}-chain-{chain}-heap-{heap}', mode, chain, heap, None, None)
                    for mode in range(1, 5) for chain in (False, True) for heap in (False, True)]
        variants += [
            ('unicode-and-surrogate', 4, True, True, '预算/\ud800', {'ключ': '字\udfff', 'emoji': '🧪'}),
            ('large-positive-and-negative-integers', 3, True, False, 'integer', [2 ** 20000, -(2 ** 65536), 0]),
            ('nested-typed-values', 2, False, True, {'schema': 7}, [None, False, True, -9, 1.25, ['', {}, []]]),
            ('large-schema-and-document', 1, True, True, 's' * 20001, {'blob': 'Ж' * 131137}),
            ('empty-string-and-dictionary', 4, False, False, '', {}),
        ]
        for case, mode, chain, heap, schema, document in variants:
            program, limits, policy, caps = actual_inputs(value)
            raw = envelope(mode, chain, heap, caps, encode(schema), encode(document))
            state = driver.state(raw, mode, heap)
            oracle = BudgetContext(mode, program, limits, policy=policy, schema=schema, document=document, allow_chain=chain)
            try:
                assert len(oracle.pool._values) == 12
                assert all(oracle.pool.get(i) is v for i, v in enumerate([None, program, *limits, policy]))
                expected = oracle.source_wire
                actual, rows = driver.run(state, raw)
                assert actual == expected, (case, digest(actual), digest(expected))
                request_order(rows, caps, keys)
                if case == 'unicode-and-surrogate':
                    # Retain a second complete execution's real suspended
                    # states while its actual capabilities are still alive.
                    observe_pool(driver, state, caps, keys)
                    state = driver.state(raw, mode, heap)
                    untouched = bytes(state); snapshots = {}
                    actual, rows = driver.run(state, raw, snapshots)
                    assert actual == expected
                    custody_controls(driver, raw, untouched, snapshots, record)
                observe_pool(driver, state, caps, keys)
                record(case, exact_original_wire=digest(actual), pool_size=12,
                       actual_value_calls=len(rows), six_borrowed_handles_alive_after_pool_release=True)
            finally:
                oracle.close()
                assert oracle.closed and not oracle.pool._values and oracle.workspace is oracle.output is None
            for cap in list(value.owned):
                value.release(cap)
            assert not value.owned
            live = word(value.request(47, magic=b'HIABVQ04'), 48)
            assert live == value.initial_live
            record(case + '/actual-release-baseline', live=live)
            save()
        assert capture_modules() == loaded
        report.update(passed=True, mode_flag_combinations=16, positive_variants=len(variants),
                      original_class_initializer_executed=True, exact_twelve_object_order=True,
                      actual_parent_binding_events=parent.rows, loaded_project_modules=loaded)
    except BaseException as error:
        report.update(error=repr(error), traceback=traceback.format_exc())
    finally:
        if driver is not None:
            report.update(production_calls=driver.calls, actual_foreign_calls=driver.foreign, resizes=driver.resizes)
            try:
                driver.close()
            except BaseException as error:
                report['image_cleanup_error'] = repr(error)
        if value is not None:
            try:
                value.close()
            except BaseException as error:
                report['cleanup_error'] = repr(error)
            report['actual_value_calls'] = value.calls
        elif parent is not None:
            try:
                parent.close()
            except BaseException as error:
                report['cleanup_error'] = repr(error)
        sys.set_int_max_str_digits(old_digits)
        try:
            # No callback follows this final physical read of the immutable
            # captured inputs, including original oracle and actual receipts.
            for name, raw in held.items():
                current, pin = physical(Path(name))
                assert current == raw and pin == pins[name], name
            report['inputs_unchanged'] = True
        except BaseException as error:
            report['inputs_unchanged'] = False; report['custody_error'] = repr(error)
        report['elapsed_seconds'] = time.monotonic() - started
        report['passed'] = report['passed'] and report['inputs_unchanged'] and not any(key.endswith('_error') for key in report)
        save()
    print(json.dumps({name: report.get(name) for name in ('passed', 'elapsed_seconds', 'positive_variants', 'error', 'cleanup_error', 'inputs_unchanged')}, sort_keys=True), flush=True)
    raise SystemExit(0 if report['passed'] else 1)


if __name__ == '__main__':
    main()

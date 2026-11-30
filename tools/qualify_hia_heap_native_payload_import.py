"""Qualify payload roles 108/109 with the actual Parent and original kernel.

The complete retained NativePayloadHeap.run, transport, decoder and wire
functions are private reference observations. The two roles under test perform
all graph materialization, actual Value operations, root adoption and both
exports. Mutant continuations never service a foreign call, acknowledge the
outer permission or drop a capability. This is not whole-heap qualification.
"""
from pathlib import Path
from hashlib import sha256
import argparse, ast, ctypes as C, importlib.util, json, mmap, os, stat, struct, sys, time, traceback

from tools import generate_hia_heap_native_common as common
from tools import generate_hia_heap_native_pool as pool
from tools import generate_hia_heap_native_value_protocol as protocol
from tools import generate_hia_heap_native_graph as graph
from tools import generate_hia_heap_native_export as exporter
from tools import generate_hia_heap_native_payload_import as author
from tools.generate_hia_program_llvm_common import document, render_assembly
from tools.qualify_hia_heap_native_mechanics import Native, initial, put, word
from tools.qualify_hia_heap_native_index import Native as Image
from tools.qualify_hia_heap_native_objects import ActualValues

ORIGINAL = {
    'hia_heap_bound_native.py': (31209, 'cf0c1ebdedc96bff20d8d3c7074faec13b953ef980d5bd1bfd990b0cd8179628'),
    'hia_native_value_graph.py': (18977, '03145d98634cf06a00c2fcf53925580201e7b96dabca1eba32057f3d24285d29'),
    'hia_instruction_policy_native.py': (3257, '73e771f4819199849f2d6148ec9d6e6c1ad9e90c847e6f95c7f32214e5e30e23'),
}
OBSERVATION = (7735, 'ae14dda56d039ded2246cffeff30975e2ccf74f493d55289a51b59070a6983d2')
PARENT_HELPER = (9905, '0ef8bf72969c273ec1b8db9d0ccbdfa9a007229424df3eddd9296d6b4666335d')
DEPENDENCIES = {
    'index': (31615, '5c91855d17e34d2ba961b13c9c2cec07b1e588a9de9872f71d5f092c4be83d5d'),
    'integer': (56757, '63897983f0db970246c4e78bbe3d52b4eae4eb7f6287e8942af2632cac357eb0'),
    'payload-kernel': (374663, '66ccdee42dada2ae2ac065eb87340c4526f5ab8a7007068b43e91471933c9732'),
}
B3 = 'acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9'
MASK = (1 << 64) - 1
PROBE = '''
def payload_fixture(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(o)<HMC_DATA or length(w)!=0 or length(s)<8:
        return HMC_BAD
    command=hword(s,0)
    if command==0 and length(s)==24:
        return heffect(o,HP_PAYLOAD,0,0,0,0,hword(s,8),hword(s,16),20001)
    if command==5 and length(s)==16:
        identifier=hp_adopt(o,hword(s,8))
        if identifier==HMC_MAX:
            return HMC_RESIZE
        hput(o,HMC_VALUE,identifier)
        return 0
    if command==4 and length(s)==8:
        if hcompletion(o,HP_PAYLOAD,20001):
            return 0
        return HMC_BAD
    return HMC_BAD
'''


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


def selected(tree, kind, name):
    nodes = [n for n in tree.body if isinstance(n, kind) and n.name == name]
    assert len(nodes) == 1, name
    return nodes[0]


def reference(directory, observation_path, kernel_raw, hold):
    """Execute the complete original run body against the actual original kernel."""
    sources = {name: hold(directory / name) for name in ORIGINAL}
    for name, wanted in ORIGINAL.items():
        assert (len(sources[name]), sha256(sources[name]).hexdigest()) == wanted
    observation_raw = hold(observation_path)
    assert (len(observation_raw), sha256(observation_raw).hexdigest()) == OBSERVATION
    observation = json.loads(observation_raw)
    assert observation['passed'] and observation['inputs_unchanged']
    assert len(observation['calls']) == 1 and observation['calls'][0]['returncode'] == 0
    for name, pin in observation['inputs'].items():
        raw = hold(Path(name))
        assert digest(raw) == {key: pin[key] for key in ('bytes', 'sha256')}
    recorded = observation['calls'][0]
    actual = {}
    for name in ('packet', 'output', 'arena', 'envelope'):
        row = recorded[name]; raw = hold(Path(row['path']))
        assert digest(raw) == {key: row[key] for key in ('bytes', 'sha256')}
        actual[name] = raw
    spec = importlib.util.spec_from_file_location('payload_import_original_value_graph', directory / 'hia_native_value_graph.py')
    old = importlib.util.module_from_spec(spec); spec.loader.exec_module(old)
    transport_tree = ast.parse(sources['hia_instruction_policy_native.py'])
    heap_tree = ast.parse(sources['hia_heap_bound_native.py'])
    nodes = [selected(transport_tree, ast.FunctionDef, 'transport')]
    nodes += [selected(heap_tree, ast.FunctionDef, name) for name in ('_pointer', '_wire', '_kernel_packet')]
    nodes.append(selected(heap_tree, ast.ClassDef, 'NativePayloadHeap'))
    def rejected(message):
        raise ValueError('retained payload reference refused: ' + message)
    scope = dict(ctypes=C, mmap=mmap, struct=struct, NativeHiaJsonImage=object,
                 decode_native_graph=old.decode_native_graph, rejected=rejected,
                 PAYLOAD_MAGIC=int.from_bytes(b'HIAPAL01', 'little'))
    future = ast.ImportFrom(module='__future__', names=[ast.alias(name='annotations')], level=0)
    tree = ast.fix_missing_locations(ast.Module(body=[future, *nodes], type_ignores=[]))
    exec(compile(tree, 'original-cec/complete-NativePayloadHeap.run-and-transport', 'exec'), scope)
    image = Image(kernel_raw)
    calls = []
    def entry(source, n, output, on, workspace, wn):
        packet = C.string_at(source, n)
        code = int(image.entry(source, n, output, on, workspace, wn))
        assert C.string_at(source, n) == packet
        row = dict(packet=packet, output=C.string_at(output, on), arena=C.string_at(workspace, wn), returncode=code)
        calls.append(row)
        return code
    query = observation['query']
    # The retained source appends the real source atoms while making its own
    # packet. Its five existing opaque handles are not pre-filled with the
    # already computed bindings.
    objects = old.NativeObjectPool()
    for item in observation['opaque_values'][:5]:
        objects.add(item)
    query[1] = query[4] = objects.get(1)
    query[2] = objects.get(2)
    instance = scope['NativePayloadHeap'](); instance._entry = entry
    try:
        result = instance.run(query, objects)
        assert len(calls) == 1
        for name in ('packet', 'output', 'arena'):
            assert calls[0][name] == actual[name], name
        assert calls[0]['returncode'] == 0
        assert objects._values == observation['opaque_values'] and len(objects._values) == 44
        assert result == observation['result']
        wire = scope['_wire']
        result_wire = wire(result)
        assert result_wire == hold(Path(observation['result_wire']['path']))
        assert digest(result_wire) == {key: observation['result_wire'][key] for key in ('bytes', 'sha256')}
        expected = wire([len(objects._values), result])
        return dict(envelope=actual['envelope'], query=wire(query), values=tuple(objects._values),
                    expected=expected, result=result, wire=wire,
                    evidence=dict(original_class_body_executed=True, actual_kernel_calls=len(calls),
                        original_input_and_full_allocations_identical=True,
                        packet=digest(actual['packet']), output=digest(actual['output']),
                        arena=digest(actual['arena']), envelope=digest(actual['envelope']),
                        result_wire=digest(result_wire), expected=digest(expected), opaque_count=44))
    finally:
        assert image.image[:] == kernel_raw
        image.close()


def verify_receipt(directory, name, receipt, source, image, hold, compiler_hash=B3):
    assert json.loads(hold(directory / (name + '.receipt.json'))) == receipt
    assert hold(directory / (name + '.input.bin')) == source
    output = hold(directory / (name + '.output.bin'))
    assert sha256(output).hexdigest() == receipt['output_sha256'] and output[:len(image)] == image
    hold(directory / (name + '.request.json'))
    assert receipt['status'] == 'returned' and receipt['abi_status'] == 0 and receipt['source_unchanged']
    assert receipt['forbidden_compiler_modules_loaded'] == []
    assert receipt['input_bytes'] == len(source) and receipt['input_sha256'] == sha256(source).hexdigest()
    assert receipt['artifact_sha256'] == compiler_hash
    assert receipt['produced_bytes'] == len(image) and receipt['produced_sha256'] == sha256(image).hexdigest()
    assert hold(Path(receipt['produced_image'])) == image


def construction(args, hold):
    root = Path(author.__file__).absolute().parents[1]
    result = json.loads(hold(args.construction))
    assert result['passed'] and result['compiler_unchanged'] and result['head_unchanged']
    assert result['index_and_tracked_unchanged'] and result['source_unchanged']
    compiler = hold(args.compiler)
    assert (len(compiler), sha256(compiler).hexdigest()) == (641344, B3)
    assert digest(compiler) == {name: result['compiler'][name] for name in ('bytes', 'sha256')}
    before = hold(args.construction.parent / 'source-before.json')
    after = hold(args.construction.parent / 'source-after.json')
    assert before == after
    for key, raw in (('source_before', before), ('source_after', after)):
        assert digest(raw) == {name: result[key][name] for name in ('bytes', 'sha256')}
    captured = json.loads(before)
    names = ('tools/generate_hia_heap_native_payload_import.py',
             'tools/generate_hia_heap_native_common.py', 'tools/generate_hia_heap_native_pool.py',
             'tools/generate_hia_heap_native_value_protocol.py', 'tools/generate_hia_heap_native_graph.py',
             'tools/generate_hia_heap_native_export.py', 'tools/generate_hia_heap_native_objects.py',
             'tools/generate_hia_heap_native_wire.py', 'tools/generate_hia_program_llvm_common.py')
    for name in names:
        raw = hold(root / name)
        assert digest(raw) == {key: captured[name][key] for key in ('bytes', 'sha256')}
        assert physical(root / name)[1]['mode'] == captured[name]['mode']
    complete = json.loads(hold(args.construction.parent / 'compile-result.json'))
    assert result['construction'] == complete and complete['two_builds_identical']
    assert set(complete['modules']) == {'import', 'export'}
    images = {}
    for mode in ('import', 'export'):
        row = complete['modules'][mode]
        assert row['two_builds_identical']
        source = hold(root / ('examples/hia_bootstrap/heap_native_payload_' + mode + '.hepta'))
        assert source == author.render(mode).encode()
        assert digest(source) == dict(bytes=row['source_bytes'], sha256=row['source_sha256'])
        image = hold(Path(row['image']))
        assert digest(image) == dict(bytes=row['image_bytes'], sha256=row['image_sha256'])
        for which in ('receipt', 'second_receipt'):
            name = 'payload-' + mode + ('-repeat' if which == 'second_receipt' else '')
            verify_receipt(args.construction.parent, name, row[which], source, image, hold)
        images[108 if mode == 'import' else 109] = image
    fixture_source = render_assembly(document(common.bind(PROBE + '\n' + pool.SOURCE), 'private_payload_fixture')).encode()
    assert hold(args.fixture_directory / 'fixture.hepta') == fixture_source
    fixture_raw = hold(args.fixture_directory / 'fixture.image.bin')
    fixture_receipt = json.loads(hold(args.fixture_directory / 'fixture.receipt.json'))
    verify_receipt(args.fixture_directory, 'fixture', fixture_receipt, fixture_source, fixture_raw, hold)
    assert (len(fixture_raw), sha256(fixture_raw).hexdigest()) == (74515, '7e0b29399836ffb34128a5cc7df1a078706500090023e20251ee3a504e226bf5')
    return images, fixture_raw, complete, captured


class Driver:
    def __init__(self, images, fixture_raw, dependency_raw, value, parent, record):
        self.raw = images; self.images = {role: Image(raw) for role, raw in images.items()}
        self.fixture_raw = fixture_raw; self.fixture = Native(fixture_raw)
        self.dependency_raw = dependency_raw
        self.dependencies = {name: Image(raw) for name, raw in dependency_raw.items() if name != 'payload-kernel'}
        self.value, self.parent, self.record = value, parent, record
        self.k = {**common.C, **protocol.C, **graph.C, **exporter.C, **author.C}
        self.calls, self.foreign, self.resizes = [], [], []
        self.controls = 0

    def call(self, role, state, source, workspace=b'', *, record=True):
        inp = C.create_string_buffer(source); target = (C.c_ubyte * len(state)).from_buffer(state)
        work = C.create_string_buffer(workspace) if workspace else None
        code = int(self.images[role].entry(inp, len(source), target, len(state), work, len(workspace)))
        del target
        assert inp.raw[:len(source)] == source
        assert work is None or work.raw[:len(workspace)] == workspace
        if record:
            self.calls.append(dict(role=role, code=code, phase=word(state, self.k['PI_PHASE']),
                graph_phase=word(state, self.k['HG_PHASE']), export_phase=word(state, self.k['HE_PHASE']),
                detail=word(state, self.k['HMC_DETAIL']), input=digest(source)))
        return code

    def refuses(self, label, role, baseline, raw, offsets=(), values=(), source=None, workspace=b''):
        state = bytearray(baseline)
        for at in offsets:
            assert 0 <= at < len(state), (label, at, len(state))
            state[at] ^= 1
        for at, value in values:
            put(state, at, value)
        k = self.k
        facts = tuple(word(state, k[name]) for name in ('HMC_PENDING', 'HMC_COMPLETED', 'HMC_OBJECT_FINISHED', 'HMC_POOL_N'))
        before = len(self.value.calls)
        rc = self.call(role, state, raw if source is None else source, workspace, record=False)
        assert rc == k['HMC_BAD'], (label, rc, word(state, k['PI_PHASE']), word(state, k['HMC_DETAIL']))
        assert len(self.value.calls) == before
        assert tuple(word(state, k[name]) for name in ('HMC_PENDING', 'HMC_COMPLETED', 'HMC_OBJECT_FINISHED', 'HMC_POOL_N')) == facts
        self.controls += 1
        self.record(label, returncode=rc, no_foreign_call=True, no_outer_acknowledgement=True, no_capability_drop=True)

    def resize(self, state):
        k = self.k; needed = word(state, k['HMC_RESIZE_NEEDED'])
        assert len(state) < needed < 256 * 1024 * 1024
        self.resizes.append(dict(old=len(state), needed=needed, phase=word(state, k['PI_PHASE'])))
        state.extend(bytes(needed - len(state))); put(state, k['HMC_RESIZE_NEEDED'], 0)

    def state(self, reference):
        k = self.k; state = initial(1 << 20)
        put(state, k['HMC_ROOT'], C.addressof(self.parent.owner.context)); put(state, k['HMC_PID'], os.getpid())
        memo = {}
        def make(value):
            key = id(value)
            if key in memo:
                return memo[key]
            if type(value) is dict:
                cap = self.value.container(6, [(make(a), make(b)) for a, b in value.items()])
            elif type(value) is list:
                cap = self.value.container(5, [make(child) for child in value])
            else:
                cap = self.value.scalar(value)
            memo[key] = cap
            return cap
        borrowed, caps = [], []
        for ident, value in enumerate(reference['values']):
            original = make(value); borrowed.append(original)
            cap = self.value.cap(5, a=original); caps.append(cap)
            struct.pack_into('<4Q', state, k['HMC_TEMP'], *cap, 1)
            code = self.fixture.call(state, 5, k['HMC_TEMP'])
            if code == k['HMC_RESIZE']:
                self.resize(state); code = self.fixture.call(state, 5, k['HMC_TEMP'])
            assert code == 0 and word(state, k['HMC_VALUE']) == ident
        def append(raw):
            at = word(state, k['HMC_DATA_NEXT']) or k['HMC_DATA']; end = (at + len(raw) + 7) & ~7
            if end > len(state):
                state.extend(bytes(end - len(state)))
            state[at:at + len(raw)] = raw; put(state, k['HMC_DATA_NEXT'], end)
            return at
        query = reference['query']; query_at = append(query)
        input_raw = b'private payload fixture original owner input\0' + query; input_at = append(input_raw)
        put(state, k['HMC_INPUT'], input_at); put(state, k['HMC_INPUT_N'], len(input_raw))
        raw = reference['envelope']; seq = word(raw, 48)
        assert seq > 0
        put(state, k['HMC_SEQUENCE'], seq - 1); put(state, k['HMC_COMPLETED'], seq - 1)
        assert self.fixture.call(state, 0, query_at, len(query)) == k['HMC_EFFECT']
        pn = word(raw, 24)
        at = append(raw); copy = append(raw)
        packet = append(raw[128:128 + pn]); packet_copy = append(raw[128:128 + pn])
        count = word(state, k['HMC_POOL_N']); pool_copy = append(bytes(state[word(state, k['HMC_POOL']):word(state, k['HMC_POOL']) + count * 32]))
        for name, value in (('PK_PHASE', 30), ('PK_SEQUENCE', seq), ('PK_MODE', k['HP_PAYLOAD']),
                ('PK_ENVELOPE', at), ('PK_ENVELOPE_N', len(raw)), ('PK_ENVELOPE_COPY', copy),
                ('PK_PACKET', packet), ('PK_PACKET_N', pn), ('PK_PACKET_COPY', packet_copy),
                ('PK_POOL_N', count), ('PK_POOL_COPY', pool_copy)):
            put(state, k[name], value)
        assert count == 44
        return state, tuple(caps), tuple(borrowed)

    def entry_controls(self, state, raw):
        k = self.k
        # Capacity is a real native precondition, not a malformed-source
        # refusal. Obtain it from the unchanged valid entry on an unserviced
        # clone, then test every malformed entry with that capacity available.
        preview = bytearray(state)
        calls = len(self.value.calls)
        while True:
            code = self.call(108, preview, raw)
            if code != k['HMC_RESIZE']:
                assert code == k['HMC_CONTINUE'] and word(preview, k['PI_PHASE']) == 1
                break
            self.resize(preview)
        assert len(self.value.calls) == calls
        state = bytearray(state) + bytes(len(preview) - len(state))
        self.record('entry/actual-native-capacity-precondition', bytes=len(state), no_foreign_call=True)
        for at in (*range(0, 24, 8), *range(56, 128, 8)):
            changed = bytearray(raw); changed[at] ^= 1
            self.refuses('entry/envelope-header-' + str(at), 108, state, raw, source=bytes(changed))
        for at in (24, 32, 40, 48):
            for value in (0, MASK):
                changed = bytearray(raw); put(changed, at, value)
                self.refuses('entry/envelope-field-%d-%d' % (at, value), 108, state, raw, source=bytes(changed))
        for n in (0, 7, 8, 127, 128, len(raw) - 1):
            self.refuses('entry/truncated-' + str(n), 108, state, raw, source=raw[:n])
        self.refuses('entry/trailing', 108, state, raw, source=raw + b'\0')
        self.refuses('entry/workspace', 108, state, raw, workspace=b'\0')
        for name, value in (('HMC_ROOT', 0), ('HMC_PID', 0), ('HMC_PROFILE', MASK),
                ('HMC_OBJECT_FINISHED', 1), ('HMC_OBJECT_OUTCOME', 0), ('HMC_OBJECT_CLASSIFICATION', 0),
                ('HMC_RESULT', k['HMC_DATA']), ('HMC_RESULT_N', 1), ('HV_PENDING', 1),
                ('HV_OWNED_REMAINING', 1), ('HG_FOREIGN', 1), ('HG_DEPTH', 1),
                ('PK_PHASE', 29), ('PK_SEQUENCE', 0), ('PK_MODE', 0), ('PK_POOL_N', 43)):
            self.refuses('entry/state-' + name, 108, state, raw, values=((k[name], value),))
        self.refuses('entry/temporary', 108, state, raw, offsets=(k['HMC_TEMP'],))
        for at in range(8, 40, 8):
            self.refuses('entry/issued-word-' + str(at), 108, state, raw,
                         offsets=(k['HMC_ISSUED'] + at, k['HMC_EFFECT_AT'] + at))

    def capture_controls(self, state, raw):
        k = self.k
        for label, at, n in (('owner', k['HMC_MAGIC_AT'], 320), ('issued', k['HMC_ISSUED'], 128),
                            ('temporary', k['HMC_TEMP'], 568), ('value-state', k['HV_STATE'], 704)):
            for offset in range(0, n, 8):
                self.refuses('captured/%s-word-%d' % (label, offset), 108, state, raw, offsets=(at + offset,))
        for offset in range(0, 128, 8):
            self.refuses('captured/issued-and-effect-word-' + str(offset), 108, state, raw,
                         offsets=(k['HMC_ISSUED'] + offset, k['HMC_EFFECT_AT'] + offset))
        for name in ('PI_SOURCE', 'PI_SOURCE_COPY', 'PI_INPUT_COPY', 'PI_GRAPH_COPY', 'PI_POOL_COPY'):
            at = word(state, k[name]); self.refuses('captured/pointer-' + name, 108, state, raw, values=((k[name], at + 8),))
        pn, on, wn = struct.unpack_from('<3Q', raw, 24)
        points = {0, 7, 48, 55, 127, 128, 128 + pn - 1, 128 + pn,
                  128 + pn + on - 1, 128 + pn + on, len(raw) // 2, len(raw) - 1}
        for offset in sorted(points):
            self.refuses('captured/source-and-copy-byte-' + str(offset), 108, state, raw,
                offsets=(word(state, k['PI_SOURCE']) + offset, word(state, k['PI_SOURCE_COPY']) + offset))
            changed = bytearray(raw); changed[offset] ^= 1
            self.refuses('captured/external-source-byte-' + str(offset), 108, state, raw, source=bytes(changed))
        for name, n in (('PI_INPUT', word(state, k['PI_INPUT_N'])), ('PI_GRAPH', word(state, k['PI_GRAPH_N']))):
            for offset in sorted({0, n // 2, n - 1}):
                self.refuses('captured/%s-byte-%d' % (name, offset), 108, state, raw, offsets=(word(state, k[name]) + offset,))
        for index in range(word(state, k['PI_POOL_N'])):
            for offset in (0, 8, 16, 24):
                self.refuses('captured/pool-%d-word-%d' % (index, offset), 108, state, raw,
                    offsets=(word(state, k['HMC_POOL']) + index * 32 + offset,
                             word(state, k['PI_POOL_COPY']) + index * 32 + offset))

    def run(self, state, raw, expected):
        k = self.k; role = 108
        source_at, source_n = word(state, k['HMC_INPUT']), word(state, k['HMC_INPUT_N'])
        held_input = bytes(state[source_at:source_at + source_n])
        issued = bytes(state[k['HMC_ISSUED']:k['HMC_ISSUED'] + 128])
        count = word(state, k['HMC_POOL_N']); initial_pool = bytes(state[word(state, k['HMC_POOL']):word(state, k['HMC_POOL']) + count * 32])
        start_foreign = len(self.foreign); captured = final_checked = False
        for turn in range(50000):
            if role == 109 and word(state, k['PI_PHASE']) == 22 and not final_checked:
                final_checked = True
                n = word(state, k['PI_WIRE_N']); at = word(state, k['PI_WIRE']); copy = word(state, k['PI_WIRE_COPY'])
                for offset in range(n):
                    self.refuses('final/wire-and-copy-byte-' + str(offset), role, state, raw, offsets=(at + offset, copy + offset))
                pool_at = word(state, k['HMC_POOL']) + count * 32
                for offset in (0, 8, 16, 24):
                    self.refuses('final/adopted-cap-and-copy-' + str(offset), role, state, raw,
                                 offsets=(pool_at + offset, k['PI_ADOPT_COPY'] + offset))
                for name in ('PI_FIRST_EXPORT', 'HE_OUTPUT'):
                    for offset in sorted({0, word(state, k['HE_USED']) // 2, word(state, k['HE_USED']) - 1}):
                        self.refuses('final/%s-byte-%d' % (name, offset), role, state, raw,
                                     offsets=(word(state, k[name]) + offset,))
                self.refuses('final/outer-completion', role, state, raw, values=((k['HMC_COMPLETED'], word(state, k['HMC_SEQUENCE'])),))
            code = self.call(role, state, raw)
            if not captured and word(state, k['PI_MAGIC_AT']) == k['PI_MAGIC']:
                captured = True; self.capture_controls(state, raw)
            if code == k['HMC_CONTINUE']:
                continue
            if code == k['HMC_RESIZE']:
                self.resize(state); continue
            if code == 109:
                assert role == 108 and word(state, k['PI_ADOPTED']) == 1 and word(state, k['HMC_POOL_N']) == count + 1
                role = 109; continue
            if code in (67, 69, 70):
                ordinal = len(self.foreign) - start_foreign
                if code == 67:
                    request_at, request_n = word(state, k['HV_REQUEST']), word(state, k['HV_REQUEST_N'])
                    snapshot_at = word(state, k['HV_SNAPSHOT'])
                elif role == 108:
                    request_at, request_n = word(state, k['HG_INPUT']), word(state, k['HG_INPUT_N'])
                    snapshot_at = word(state, k['HG_INPUT_COPY'])
                else:
                    assert code == 70
                    request_at, request_n = word(state, k['PI_HI_INPUT']), word(state, k['PI_HI_INPUT_N'])
                    snapshot_at = word(state, k['PI_HI_SNAPSHOT'])
                command = struct.pack('<Q', code)
                for offset in sorted({0, min(24, request_n - 1), request_n - 1}):
                    self.refuses('request-%d/double-byte-%d' % (ordinal, offset), role, state, raw,
                                 offsets=(request_at + offset, snapshot_at + offset), source=command)
                self.refuses('request-%d/no-enter' % ordinal, role, state, raw)
                assert self.call(role, state, command) == 0
                self.refuses('request-%d/repeated-enter' % ordinal, role, state, raw, source=command)
                request = bytes(state[request_at:request_at + request_n])
                if code == 67:
                    rc, reply = self.value.call(request)
                    assert len(reply) == k['HV_REPLY_BYTES']
                    state[k['HMC_VALUE_REPLY']:k['HMC_VALUE_REPLY'] + len(reply)] = reply
                    ret, returned = k['HV_RETURN'], k['HV_RETURNED']
                    record = dict(role=code, request=digest(request), reply=digest(reply), returncode=rc)
                else:
                    if role == 108:
                        at, n = word(state, k['HG_OUTPUT']), word(state, k['HG_OUTPUT_N'])
                        work, wn = word(state, k['HG_WORK']), word(state, k['HG_WORK_N'])
                        ret, returned = k['HG_RETURN'], k['HG_RETURNED']
                    else:
                        at, n = word(state, k['PI_HI_OUTPUT']), word(state, k['PI_HI_OUTPUT_N'])
                        work, wn = word(state, k['PI_HI_WORK']), word(state, k['PI_HI_WORK_N'])
                        ret, returned = k['PI_HI_RETURN'], k['PI_HI_RETURNED']
                    target = (C.c_ubyte * len(state)).from_buffer(state); address = C.addressof(target)
                    entry = self.dependencies['index' if code == 69 else 'integer'].entry
                    rc = int(entry(address + request_at, request_n, address + at, n, address + work, wn)); del target
                    assert bytes(state[request_at:request_at + request_n]) == request
                    record = dict(role=code, request=digest(request), output=digest(bytes(state[at:at + n])),
                                  workspace=digest(bytes(state[work:work + wn])), returncode=rc)
                put(state, ret, rc); put(state, returned, 1)
                self.foreign.append(record)
                for field, replacement in ((ret, MASK), (returned, 0)):
                    self.refuses('return-%d/field-%d' % (ordinal, field), role, state, raw, values=((field, replacement),))
                if code == 67:
                    self.refuses('return-%d/value-receipt' % ordinal, role, state, raw, offsets=(k['HMC_VALUE_REPLY'],))
                continue
            assert code == 0, (role, code, word(state, k['PI_PHASE']), word(state, k['HMC_DETAIL']))
            assert final_checked and word(state, k['PI_PHASE']) == 90
            seq = word(state, k['HMC_SEQUENCE'])
            assert word(state, k['PI_READY']) == word(state, k['HMC_OBJECT_FINISHED']) == seq
            assert word(state, k['HMC_POOL_N']) == count + 1 and word(state, k['HMC_VALUE']) == count
            assert word(state, k['HMC_PENDING']) == 1 and word(state, k['HMC_COMPLETED']) == seq - 1
            assert bytes(state[k['HMC_ISSUED']:k['HMC_ISSUED'] + 128]) == issued
            assert bytes(state[source_at:source_at + source_n]) == held_input
            assert bytes(state[word(state, k['HMC_POOL']):word(state, k['HMC_POOL']) + count * 32]) == initial_pool
            at, n = word(state, k['HMC_RESULT']), word(state, k['HMC_RESULT_N'])
            actual = bytes(state[at:at + n]); assert actual == expected, (digest(actual), digest(expected))
            for source in (raw, struct.pack('<Q', 67), struct.pack('<Q', 69), struct.pack('<Q', 70)):
                self.refuses('ready/no-replay-' + sha256(source).hexdigest(), role, state, raw, source=source)
            assert state[k['HMC_TEMP']:k['HMC_TEMP'] + 568] == bytes(568)
            assert word(state, k['HV_PENDING']) == word(state, k['HV_OWNED_REMAINING']) == 0
            self.record('actual-payload-import-export', wire=digest(actual), old_pool_count=count,
                        new_pool_count=count + 1, actual_foreign_calls=len(self.foreign) - start_foreign,
                        original_input_and_issued_unchanged=True, complete_old_pool_prefix_unchanged=True)
            return actual
        raise AssertionError('payload continuation did not terminate')

    def complete(self, state):
        k = self.k; seq = word(state, k['HMC_SEQUENCE'])
        at, n = word(state, k['HMC_RESULT']), word(state, k['HMC_RESULT_N']); identifier = word(state, k['HMC_VALUE'])
        struct.pack_into('<7Q', state, k['HMC_RECEIPT_AT'], k['HMC_RECEIPT'], seq, 0, at, n, identifier, 1)
        assert self.fixture.call(state, 4) == 0
        assert word(state, k['HMC_PENDING']) == 0 and word(state, k['HMC_COMPLETED']) == seq
        self.record('actual-original-outer-completion', completed=seq)

    def close(self):
        for role, image in self.images.items():
            assert image.image[:] == self.raw[role]
            image.close()
        for name, image in self.dependencies.items():
            assert image.image[:] == self.dependency_raw[name]
            image.close()
        assert self.fixture.image[:] == self.fixture_raw
        self.fixture.close()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for name in ('construction', 'compiler', 'fixture-directory', 'dependencies', 'observation', 'original',
                 'generation-root', 'generation-helper', 'output'):
        ap.add_argument('--' + name, type=Path, required=True)
    args = ap.parse_args(); args.output.mkdir(mode=0o700)
    held, pins = {}, {}
    transport_root = None
    def hold(path):
        path = Path(path).absolute(); raw, pin = physical(path)
        if str(path) in held:
            assert held[str(path)] == raw and pins[str(path)] == pin, str(path)
        held[str(path)], pins[str(path)] = raw, pin
        return raw
    def capture_modules():
        modules = {}
        for name, module in tuple(sys.modules.items()):
            if name in ('tools', 'hepta') or name.startswith(('tools.', 'hepta.')):
                location = getattr(module, '__file__', None)
                if location:
                    path = Path(location).absolute()
                    root = Path(author.__file__).absolute().parents[1]
                    roots = (root,) if transport_root is None else (root, transport_root)
                    expected = tuple(candidate for selected_root in roots
                                     for stem in (selected_root / name.replace('.', '/'),)
                                     for candidate in (stem.with_suffix('.py'), stem / '__init__.py'))
                    assert path in expected, (name, path)
                    modules[name] = str(path); hold(path)
        return modules
    report = dict(schema='hia.native-payload-import.actual-parent.v1', passed=False,
                  whole_heap_qualified=False, complete_owner_dispatch_qualified=False,
                  installed_native_product_qualified=False, historical_whole49_replayed=False,
                  reference_scope='complete retained NativePayloadHeap.run and decoder with actual original kernel',
                  roles=[108, 109], inputs=pins, cases=[])
    labels = set()
    def record(name, **facts):
        assert name not in labels, name
        labels.add(name); report['cases'].append(dict(case=name, passed=True, **facts))
    def save():
        pending = args.output / 'report.pending'
        with pending.open('w') as stream:
            json.dump(report, stream, indent=2, sort_keys=True); stream.write('\n')
            stream.flush(); os.fsync(stream.fileno())
        os.replace(pending, args.output / 'report.json')
    value = driver = parent = None
    loaded = None
    started = time.monotonic(); old_digits = sys.get_int_max_str_digits(); sys.set_int_max_str_digits(0)
    try:
        hold(Path(__file__)); capture_modules()
        images, fixture, built, source_captures = construction(args, hold)
        report['actual_construction'] = built
        dependency_raw = {}
        dependency_build = json.loads(hold(args.dependencies / 'compile-result.json'))
        for name, expected in DEPENDENCIES.items():
            raw = hold(args.dependencies / (name + '.image.bin'))
            assert (len(raw), sha256(raw).hexdigest()) == expected
            dependency_raw[name] = raw
            row = dependency_build[name]
            assert row['two_builds_identical'] and Path(row['image']) == args.dependencies / (name + '.image.bin')
            assert digest(raw) == dict(bytes=row['image_bytes'], sha256=row['image_sha256'])
            source = hold(args.dependencies / (name + '.input.bin'))
            assert digest(source) == dict(bytes=row['source_bytes'], sha256=row['source_sha256'])
            for field in ('receipt', 'second_receipt'):
                label = name + ('-repeat' if field == 'second_receipt' else '')
                verify_receipt(args.dependencies, label, row[field], source, raw, hold)
        ref = reference(args.original, args.observation, dependency_raw['payload-kernel'], hold)
        report['original_reference'] = ref['evidence']; record('complete-original-run-and-kernel', **ref['evidence'])
        helper_raw = hold(args.generation_helper)
        assert (len(helper_raw), sha256(helper_raw).hexdigest()) == PARENT_HELPER
        spec = importlib.util.spec_from_file_location('payload_import_actual_parent', args.generation_helper)
        helper = importlib.util.module_from_spec(spec); spec.loader.exec_module(helper)
        # This fixed Parent QA helper intentionally imports its own real
        # transport package. It is captured as a separate reference domain.
        transport_root = Path('/home/qian-qi/hia-static-owner-d88f/source')
        assert helper.SOURCE == transport_root
        report['actual_parent_private_transport_root'] = str(transport_root)
        for row in json.loads(hold(helper.BUILD / 'current-resource-catalog.json')):
            path = args.generation_root.parent / row['artifact']
            helper.check(path, (row['words'][2], row['sha256'])); hold(path)
        helper.check(args.generation_root, helper.PARENT_PIN); hold(args.generation_root)
        extension = args.generation_root.parent / 'hia-result-value-extension.so'
        helper.check(extension, helper.EXT_PIN); hold(extension)
        parent = helper.ParentExtension(args.generation_root).initialize()
        value = ActualValues(parent=parent)
        driver = Driver(images, fixture, dependency_raw, value, parent, record)
        loaded = capture_modules()
        state, caps, borrowed = driver.state(ref)
        driver.entry_controls(state, ref['envelope'])
        actual = driver.run(state, ref['envelope'], ref['expected'])
        (args.output / 'actual.wire.bin').write_bytes(actual)
        (args.output / 'expected.wire.bin').write_bytes(ref['expected'])
        k = driver.k
        for identifier, (cap, original) in enumerate(zip(caps, borrowed)):
            at = word(state, k['HMC_POOL']) + identifier * 32
            assert struct.unpack_from('<3Q', state, at) == cap and word(state, at + 24) == 1
            assert cap in value.owned and original in value.owned
            assert word(value.request(8, a=cap, b=original), 48) == 1
        identifier = word(state, k['HMC_VALUE']); at = word(state, k['HMC_POOL']) + identifier * 32
        root_cap = struct.unpack_from('<3Q', state, at)
        assert identifier == 44 and root_cap in value.owned and root_cap not in caps
        metadata = value.request(7, magic=b'HIABVQ06', a=root_cap)
        assert word(metadata, 16) == 5 and word(metadata, 48) == 4
        record('actual-pool-handles-and-result-object', retained_handles=44, newly_adopted_roots=1,
               borrowed_capabilities_still_alive=True, actual_result_type='list', actual_result_length=4)
        driver.complete(state)
        for cap in list(value.owned):
            value.release(cap)
        assert not value.owned
        live = word(value.request(47, magic=b'HIABVQ04'), 48)
        assert live == value.initial_live
        record('actual-release-baseline', live=live)
        assert capture_modules() == loaded
        for name, path in loaded.items():
            p = Path(path); root = Path(author.__file__).absolute().parents[1]
            if p.is_relative_to(root) and p.relative_to(root).as_posix() in source_captures:
                expected = source_captures[p.relative_to(root).as_posix()]
                assert digest(hold(p)) == {key: expected[key] for key in ('bytes', 'sha256')}
                assert physical(p)[1]['mode'] == expected['mode']
        report.update(passed=True, actual_parent_binding_events=parent.rows,
                      loaded_project_modules=loaded, negative_controls=driver.controls)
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
            if loaded is not None:
                assert capture_modules() == loaded
            for name, raw in tuple(held.items()):
                current, pin = physical(Path(name))
                assert current == raw and pin == pins[name], name
            report['inputs_unchanged'] = True
        except BaseException as error:
            report['inputs_unchanged'] = False; report['custody_error'] = repr(error)
        report['elapsed_seconds'] = time.monotonic() - started
        report['passed'] = report['passed'] and report['inputs_unchanged'] and not any(key.endswith('_error') for key in report)
        save()
    print(json.dumps({name: report.get(name) for name in ('passed', 'negative_controls', 'elapsed_seconds', 'error', 'cleanup_error', 'inputs_unchanged')}, sort_keys=True), flush=True)
    raise SystemExit(0 if report['passed'] else 1)


if __name__ == '__main__':
    main()

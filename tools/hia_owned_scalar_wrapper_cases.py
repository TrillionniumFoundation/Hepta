"""Predeclared raw wrapper-unit inputs and retained independent observations."""
from __future__ import annotations
from hashlib import sha256
import copy
import gzip
import json
from pathlib import Path
from types import SimpleNamespace

FIXTURE_SHA256 = '200a374a6148da025755d5b1fedd0598af775b111b95f5436eda49ae68699cfc'


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'),
                      ensure_ascii=False).encode('utf-8')


def function(name='entry', params=(), returns=()):
    return {'name': name, 'params': [{'name': 'p' + str(i), 'type': value}
                                    for i, value in enumerate(params)],
            'returns': list(returns), 'effects': [], 'entry': 'b0', 'blocks': []}


def document(functions, exports=None):
    value = {'schema': 'hepta.hia.program.v8', 'module': 'owned_wrapper_unit',
             'functions': functions}
    if exports is not None:
        value['exports'] = list(exports)
    return value


def inputs():
    from hepta.hia_program_native import IMPORTS, _LOADER_HOOKS
    from hepta.hia_owned_scalar_wrappers import MAX_CODE_BYTES
    rows = []
    def add(label, doc, *, group='ordinary', base=0, vm=True):
        raw = wire(doc) if type(doc) is dict else doc
        rows.append({'label': label, 'group': group, 'raw': raw,
                     'base_offset': base, 'vm': vm})
    types = ('bool', 'i8', 'u8', 'i16', 'u16', 'i32', 'u32',
             'i64', 'u64', 'isize', 'usize')
    for typ in types:
        add('identity-' + typ, document([function('entry', [typ], [typ])]), base=19)
    for typ in (*types, 'unit'):
        add('return-' + typ, document([function('entry', [], [typ])]), base=37)
    for count in (0, 1, 5, 6, 7, 9):
        params = [types[i % len(types)] for i in range(count)]
        add('argument-count-' + str(count), document([function('entry', params)]), base=11)
    for typ in ('unit', 'buffer', 'readbuf', 'mutbuf', 'buffer_chain'):
        add('skipped-param-' + typ, document([function('entry', [typ])]))
    for typ in ('buffer', 'readbuf', 'mutbuf', 'buffer_chain'):
        add('skipped-return-' + typ, document([function('entry', [], [typ])]))
    add('multiple-returns', document([function('entry', [], ['u64', 'bool'])]))
    add('explicit-no-exports', document([function('entry')], []))
    add('explicit-subset', document([function('left'), function('right')], ['right']))
    add('reserved-unexported', document([function('__hia_hidden'), function('ok')], ['ok']))
    add('reserved-bad-param-skipped', document([function('__hia_hidden', ['readbuf'])],
                                              ['__hia_hidden']))
    add('reserved-bad-return-skipped', document([function('__hia_hidden', [], ['readbuf'])],
                                               ['__hia_hidden']))
    for name in (*sorted(IMPORTS | _LOADER_HOOKS), '__hia_private'):
        add('reserved-' + name, document([function(name)], [name]), group='refusal')
    add('later-reserved-retains-earlier-effects',
        document([function('first'), function('__hia_after')], ['first', '__hia_after']),
        group='refusal', base=29)
    # Every append cut point is fixed. Reference keeps the real 64-MiB Code cap.
    for allowance in range(41):
        add('code-budget-' + str(allowance), document([function('entry')]),
            group='code-budget', base=MAX_CODE_BYTES - allowance)
    add('later-code-budget-retains-earlier-effects',
        document([function('first'), function('second')]),
        group='code-budget', base=MAX_CODE_BYTES - 74)
    for index in (9, 10, 99, 100, 999, 1000, 1023):
        functions = [function('f' + str(i)) for i in range(index + 1)]
        add('internal-index-' + str(index), document(functions, ['f' + str(index)]),
            group='indices' if index <= 10 else 'large-indices', vm=index <= 10)
    for count in (511, 512, 513, 8190, 8191, 8192):
        add('frame-params-' + str(count),
            document([function('entry', ['u64'] * count)]), group='large-frame', vm=False)
    for count in (128, 129):
        add('all-exports-' + str(count),
            document([function('f' + str(i)) for i in range(count)]),
            group='large-exports', vm=False)
    for spelling in (b'1.0', b'-0.0', b'1e12', b'1e-12', b'-2.5E+2'):
        raw = wire(document([function('entry')]))[:-1] + b',"ignored":' + spelling + b'}'
        add('ignored-number-' + spelling.decode(), raw, group='number-lexemes')
    labels = [row['label'] for row in rows]
    if len(labels) != len(set(labels)):
        raise ValueError('fixed wrapper case labels collide')
    return tuple(rows)


def reference(raw, base_offset):
    """Observe the original wrapper on parsed objects, not the new result policy.

    The original scalar_entrypoints property sees exactly this host document.
    It is not whole-Core verification. This also permits ignored float metadata
    in the raw unit domain without invoking the older integer-only Core parser.
    """
    from hepta import hia_program_native as native
    from hepta.hia_machine_x64 import Code
    from hepta.hia_program import VerifiedProgram
    doc = json.loads(raw)
    allowed = VerifiedProgram.scalar_entrypoints.fget(SimpleNamespace(as_dict=lambda: doc))
    emitter = native._Emitter(copy.deepcopy(doc), allowed)
    if type(emitter) is not native._Emitter or type(emitter.c) is not Code:
        raise ValueError('the independent wrapper oracle selected a foreign owner')
    emitter.c.data.extend(bytes(base_offset))
    calls, failure = [], None
    for fn in emitter.document['functions']:
        before = len(emitter.c.data)
        try:
            native._Emitter.wrapper(emitter, fn)
        except Exception as error:
            failure = {'type': type(error).__module__ + '.' + type(error).__qualname__,
                       'args': list(error.args)}
        calls.append({'name': fn['name'], 'begin': before,
                      'end': len(emitter.c.data), 'exception': failure})
        if failure is not None:
            break
    if emitter.c.data[:base_offset] != bytes(base_offset):
        raise AssertionError('the retained wrapper changed the existing Code prefix')
    text = bytes(emitter.c.data[base_offset:])
    return {'text_hex': text.hex(), 'symbols': emitter.symbols,
            'relocations': emitter.c.relocations, 'exports': emitter.exports,
            'exception': failure, 'wrapper_calls': calls}


def whole_programs():
    """Verifier-admissible complete callers, separate from the raw unit shapes."""
    def complete(name, params, returns, *, value=None):
        fn = function(name, params, returns)
        ops, result = [], []
        if returns:
            if params and params[0] == returns[0]:
                result = ['p0']
            else:
                ops = [{'op': 'const', 'args': [], 'out': [{'name': 'v', 'type': returns[0]}],
                        'attrs': {'value': value}}]
                result = ['v']
        fn['blocks'] = [{'id': 'b0', 'params': copy.deepcopy(fn['params']),
                         'ops': ops, 'term': {'op': 'ret', 'values': result}}]
        return fn
    return (
        ('empty', document([complete('entry', [], [])])),
        ('scalar', document([complete('entry', ['i8'], ['i8'])])),
        ('unit-result', document([complete('entry', [], ['unit'], value=None)])),
        ('register-stack', document([complete('entry',
            ['bool', 'i8', 'u16', 'i32', 'u64', 'isize', 'usize'], ['bool'])])),
        ('multiple-entrypoints', document([
            complete('first', ['u64'], ['u64']), complete('second', [], ['u32'], value=9)])),
        ('subset-entrypoints', document([
            complete('first', ['u64'], ['u64']), complete('second', [], ['u32'], value=9)], ['second'])),
        ('too-many-entrypoints', document([
            complete('f' + str(i), [], []) for i in range(129)])),
    )


def fixture_path():
    return Path(__file__).resolve().parents[1] / (
        'experiments/hia_owned_scalar_wrappers/fixed-wrapper-cases.v1.json.gz')


def load_frozen():
    raw = fixture_path().read_bytes()
    if sha256(raw).hexdigest() != FIXTURE_SHA256:
        raise ValueError('the original frozen wrapper fixture bytes differ')
    value = json.loads(gzip.decompress(raw))
    if (type(value) is not dict or value.get('schema') != 'hepta.hia.owned-wrapper-cases.v1'
            or type(value.get('cases')) is not list):
        raise ValueError('the frozen wrapper case schema differs')
    authored = inputs()
    if len(value['cases']) != len(authored):
        raise ValueError('the frozen wrapper case count differs')
    for actual, expected in zip(value['cases'], authored):
        if ({key: actual[key] for key in ('label', 'group', 'base_offset', 'vm')}
                != {key: expected[key] for key in ('label', 'group', 'base_offset', 'vm')}
                or bytes.fromhex(actual['input_hex']) != expected['raw']
                or actual['input_sha256'] != sha256(expected['raw']).hexdigest()):
            raise ValueError('a frozen wrapper input differs from its predeclared catalog')
    return value


def freeze(path):
    path = Path(path)
    rows = []
    for item in inputs():
        raw = item['raw']
        expected = reference(raw, item['base_offset'])
        row = {key: value for key, value in item.items() if key != 'raw'}
        row.update(input_hex=raw.hex(), input_bytes=len(raw),
                   input_sha256=sha256(raw).hexdigest(), reference=expected,
                   reference_sha256=sha256(wire(expected)).hexdigest())
        rows.append(row)
    doc = {'schema': 'hepta.hia.owned-wrapper-cases.v1',
           'scope': 'retained scalar wrapper unit, not whole-program admission',
           'cases': rows}
    raw = gzip.compress(wire(doc) + b'\n', mtime=0)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as handle:
        handle.write(raw)
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
            'cases': len(rows), 'vm_cases': sum(row['vm'] for row in rows),
            'groups': sorted({row['group'] for row in rows})}

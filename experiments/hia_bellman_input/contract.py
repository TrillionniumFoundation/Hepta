"""Fixed Bellman byte contracts. No caller-supplied identity or host clock."""
from hashlib import sha256
from itertools import permutations
from pathlib import Path
from struct import unpack_from
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
DAGS_HASH = '533165cefc7b0dde471aaf0789ebc9a63f0def36a9c3fe4f83cf5f0b178d482d'
IMPLEMENTATION = bytes.fromhex('254de61b7a169ab0a01583feb9562051fa9d477d89d98683263c52ea5545a4a7')
ROUTES = {'baseline': (544, 657, 272, 271, 659, 658), 'current': (545, 663, 666, 665, 669, 668)}
IDS = sorted(set().union(*ROUTES.values()))
PRIMARY = [271, 659, 665, 669]
ABI = {'f0': ['readbuf', 'mutbuf', 'mutbuf', 'u32']}
WORK = {n: (262144 if n in (544, 545, 657, 663) else 24576 if n in (659, 669)
            else 32768 if n in (271, 665) else 65536) for n in IDS}
OUT = 4096
BAD, MORE = 0xffffffff, 0xffffffe0
START, LIMIT = 1000, 30000001000
# Values from experiments/weight/native_bellman_20261105/SCHEMA.md.
SPEC = [[2.0], [0.0, None, None, None, None, 4.0],
        [0.0, [(.25, 0, 0.0, .5), (.75, 1, 0.0, .5)]]]
SPEC_RAW = b'''{
  "states": [
    {"actions": [{"kind":"terminal","value":2.0}, null, null, null, null, null]},
    {"actions": [{"kind":"terminal","value":0.0}, null, null, null, null, {"kind":"terminal","value":4.0}]},
    {"actions": [
      {"kind":"terminal","value":0.0},
      {"kind":"continue","branches":[
        {"probability":0.25,"successor":0,"reward":0.0,"fee":0.5},
        {"probability":0.75,"successor":1,"reward":0.0,"fee":0.5}
      ]},
      null, null, null, null
    ]}
  ]
}'''


def need(condition, detail):
    if not condition:
        raise ValueError(detail)


def digest(data):
    return sha256(data).hexdigest()


def load_reference(folder):
    need(digest((folder/'dags.py').read_bytes()) == DAGS_HASH, 'finite DAG reference')
    sys.path.insert(0, str(folder.resolve()))
    import dags
    need(Path(dags.__file__).resolve() == (folder/'dags.py').resolve(), 'reference path')
    return dags


def typed(states):
    # Field declaration order of the public Rust types. Deliberately distinct
    # from the lexicographic object order used on the private input side.
    def entry(action):
        if action is None:
            return None
        if isinstance(action, list):
            branches = [dict(probability=float(p), successor=k, reward=float(r), fee=float(f))
                        for p, k, r, f in action]
            return dict(kind='continue', branches=branches)
        return dict(kind='terminal', value=float(action))
    obj = dict(states=[dict(actions=[entry(x) for x in row+[None]*(6-len(row))]) for row in states])
    return json.dumps(obj, separators=(',', ':'), allow_nan=False).encode()


def reference(dags, states):
    raw = typed(states)
    request = sha256(raw).digest()
    # Check only the published Bellman data-format contract, using hashlib.
    labels = [b'hepta.weight.bellman-plan.v1', b'finite_dag_ordered_f64_v1',
              IMPLEMENTATION.hex().encode(), request.hex().encode()]
    plan = sha256(b'\0'.join(labels)).digest()
    return (dags.frame(b'HBCMTRES', len(raw))+request+IMPLEMENTATION+plan+bytes(16)+raw)


def expected_result(dags, summary, record):
    # The existing numerical oracle deliberately uses blank formatting fields.
    # Replace only those fields with our independent typed-format reference.
    base = json.loads(dags.render(summary, .5)[64:])
    base.update(request_sha256=record[16:48].hex(), request_bytes=len(record)-128,
                implementation_source_sha256=IMPLEMENTATION.hex(), plan_id='wb1_'+record[80:112].hex())
    raw = json.dumps(base, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()
    return dags.frame(b'HBLMRS01', 0, len(raw), 0, 0, 0, 0, 0)+raw


def examples(dags):
    yield 'schema', SPEC, SPEC_RAW
    for name in ('one', 'dyadic', 'weighted', 'diamond', 'zero-branch'):
        states = dags.GRAPHS[name]
        yield name, states, dags.encode(dags.document(states), canonical=False)[64:]


def key_orders(dags):
    states = [[2], [[(1, 0, 2, 0)], 1]]
    target = dags.document(states)
    branch = target['states'][1]['actions'][0]['branches'][0]
    for j, order in enumerate(permutations(branch)):
        obj = dags.document(states)
        actions = obj['states'][1]['actions']
        actions[0]['branches'][0] = {k: branch[k] for k in order}
        if j % 2:
            actions[0] = dict(reversed(list(actions[0].items())))
        raw = dags.encode(obj, canonical=False)[64:]
        need(json.loads(raw) == target, 'permutation')
        yield f'permutation-{j:02}', states, raw


def serializer(io, dags, i, tag, packet, expected):
    init = dags.frame(b'HBTCIN01', 11, START, 1, 0, 0, 0, 0)
    response = dags.frame(b'HBTCIR01', 64, 11, START, LIMIT, 0, 0, 0)
    _, state = io(i, tag+'-init', init, response, 'control', before=bytes(WORK[i]))
    # Each invocation announces one prepared Serde write, then yields. Use
    # only a deterministic sequence of integer ticks. No system clock read.
    body = expected[128:]
    cursor = 0
    for seq in range(1, len(body)+2):
        if cursor == len(body):
            actual, final = io(i, tag+'-final', packet, expected, 'positive', before=state)
            need(final[16384:16384+cursor] == body, 'completed span')
            return actual
        _, state = io(i, tag+f'-turn-{seq}', packet, b'', 'handoff', MORE, state)
        need(state[-256:-248] == b'HBTCEF01', 'write frame')
        fields = unpack_from('<15Q', state, len(state)-248)
        need(fields[:3] == (seq, 1, 11) and fields[5:8] == (START, LIMIT, cursor)
             and fields[12:] == (0, 0, 0), ('clock', tag, seq))
        size = fields[8]
        need(1 <= size <= 32 and cursor+size <= len(body), 'write size')
        need(state[16384:16384+cursor] == body[:cursor] and
             state[-288:-256] == body[cursor:cursor+size].ljust(32, b'\0'), ('span', tag, seq))
        io.turn(i, seq, cursor, size)
        ack = dags.frame(b'HBTCAK01', seq, 1, 11, START+seq, 0, 0, 0)
        state = state[:-128]+ack+state[-64:]
        cursor += size
    raise ValueError('missing final write')


def exercise(io, dags, resume=serializer):
    for key, (normal, params, core, writer, timer, output) in ROUTES.items():
        for name, states, source in [*examples(dags), *key_orders(dags)]:
            label = key+'-'+name
            doc = dags.document(states)
            need(json.loads(source) == doc, label)
            reference_packet = dags.encode(doc)
            actual, _ = io(normal, label, dags.frame(b'HSJVAL01', 1, len(source))+source,
                           reference_packet[64:], 'dependency')
            if name == 'schema':
                unsorted = dags.frame(b'HBLPAR01', 1, len(source), 0, 0, 0, 0, 0)+source
                io(params, label+'-unordered', unsorted, b'', 'reject', 0xfffffffd)
            request = dags.frame(b'HBLPAR01', 1, len(actual), 0, 0, 0, 0, 0)+actual
            need(request == reference_packet, 'normalized request')
            packed = dags.binary(states)
            expected = dags.frame(b'HBLPAT01', 0, len(packed), 0, len(states), *([0]*11))+packed
            converted, _ = io(params, label, request, expected, 'dependency')
            if name.startswith('permutation-'):
                continue
            plan, summary = dags.solve(states)
            dags.enumerate_choices(states, summary)
            if name == 'schema':
                need([(s['action'], s['value']) for s in summary['states']] ==
                     [(0, 2), (5, 4), (1, 3)], 'published example')
            direct, _ = io(core, label, converted[128:], plan, 'dependency')
            packet = b'HBCMT001'+IMPLEMENTATION+converted[128:]
            record = reference(dags, states)
            ordinary, _ = io(writer, label, packet, record, 'positive')
            if name in ('schema', 'one'):
                resumed = resume(io, dags, timer, label, packet, record)
                need(resumed == ordinary, 'identical typed output')
                ordinary = resumed
            if name == 'one':
                io(writer, label+'-short', packet[:-1], b'', 'reject', BAD)
            raw = dags.frame(b'HBLMRQ01', 1, len(direct), len(ordinary), dags.bits(.5),
                             0, 0, 0)+direct+ordinary
            io(output, label, raw, expected_result(dags, summary, record), 'dependency')

"""In-memory plan comparison, nested byte-array transition and terminal response."""
from hashlib import sha256
import importlib.util
import base64
import json
import struct

IDS = (422, 766)
BODY = {422: 719, 766: 760}
SUPPORT = (719, 736, 746, 751, 752, 754, 756, 760, 763, 765)
ALL = tuple(sorted(IDS+SUPPORT))
STREAM = (422, 719, 746, 754, 760, 763, 766)
ABI = {'f0': ['readbuf', 'mutbuf', 'mutbuf', 'u32']}
OUT, BAD = 4096, 0xffffffff
WORK = {422: 4300000, 766: 4300000, 751: 262144, 752: 262144, 754: 65536,
        719: 2200000, 760: 2200000, 746: 1100000, 763: 1100000,
        736: 65536, 756: 65536, 765: 65536}
CASES = (('tile', b'hello', 0), ('青', bytes(range(31))+b'\xff', 7))
MODEL = '635ff13df7333f02f1be7481a3f951ed51953471f286e64ed49c1cd1c7dcd6a9'
child = None


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def load_model(path):
    global child
    need(sha256(path.read_bytes()).hexdigest() == MODEL, 'prior model')
    spec = importlib.util.spec_from_file_location('array_fields', path)
    child = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(child)
    need(all(child.WORK[i] == WORK[i] for i in child.ALL if i in SUPPORT) and child.OUT == OUT, 'child capacity')


def q(*values):
    return struct.pack('<'+'Q'*len(values), *values)


def wire(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':')).encode()


def control(mode, item=b'', status=0, start=0):
    return b'HBWAQ001'+q(mode, int(mode != 1), status, len(item), start)+item


def response(mode, item=b'', error=0):
    return b'HBWAR001'+q(mode, 1, len(item), error)+bytes(24)+item


def plan(check, name, leaf, data, mismatch=False):
    root = '/canvas'
    path = root+'/'+leaf
    version = child.OLD.decode()
    coded = base64.b64encode(data)
    obj = dict(host='sample', path=path, data_base64=coded.decode(), expected_version=version)
    raw = wire(obj)
    parts = [x.encode() for x in obj.values()]
    expected = b'HBPRR001'+q(0, 3)+bytes(64)+q(*map(len, parts))+bytes(136)+b''.join(parts)
    env = check(752, name, b'HBPRQ001'+q(len(raw), 3)+raw, 256, expected, 'dependency')
    cfg = b'HRCFGM01'+q(0, 0, len(root))+root.encode()
    req = b'HBPLQ001'+q(2, 0, len(env), len(cfg), 0)+env+cfg

    def expected_plan(encoded):
        obj = dict(data_base64=encoded, expected_version=version, op='write', path=path, root=root)
        body = wire(obj)
        return b'HBPLR001'+q(3, 3, 0, 3, 1, 0, len(body))+body

    golden = expected_plan(coded.decode())
    reference = expected_plan('d29ybGQ=') if mismatch else golden
    need((reference != golden) == mismatch and len(reference) == len(golden), 'comparison')
    first = control(1, req+reference, start=len(req))
    call = check(754, name+'-start', first, 64+len(req), response(1, req), 'handoff', name, True)
    observed = check(751, name, call[64:], len(golden), golden, 'dependency')
    answer = control(2, observed, len(observed))
    body = root.encode()+path.encode()+child.OLD+coded
    expected = b'HBPWQ001'+q(1, 0, 1, len(root), len(path.encode()), len(child.OLD), len(coded),
                              1, 0, 0, len(body))+body
    if mismatch:
        check(754, name+'-mismatch', answer, 64+len(golden), response(3, golden, 2), 'reject', name)
        return
    issued = check(754, name+'-issue', answer, 64+len(expected), response(2, expected), 'handoff', name)
    return issued[64:]


def resume(sequence, code, item=b''):
    return b'HBPWQ001'+q(2, sequence, code)+bytes(56)+q(len(item))+item


def child_call(check, index, name, label, data, split, issued):
    # The parent carries the operand in a separate header field.
    need(issued[64:72] == b'HBWTQ001' and issued[96:104] == q(0), 'operand slot')
    raw = issued[64:96]+issued[32:40]+issued[104:]
    answer = None

    def nested(i, case, packet, number, payload, role='positive', stream=None, start=False):
        nonlocal answer
        if i == index and start:
            need(raw == packet, 'array body input')
            packet = raw
        observed = check(i, case, packet, number, payload, 'dependency', stream, start)
        if i == index and role == 'positive':
            need(number == 64 and answer is None, 'single child completion')
            answer = observed
        return observed

    child.run(nested, index, name, label, data, split)
    need(answer and len(answer) > 64 and json.loads(answer[64:])['written'] == len(data), 'child result')
    return answer


def run(check, index, name, leaf, data, split):
    initial = plan(check, name, leaf, data)
    label = leaf.encode()

    def ask(seq, packet, mode, kind=0, a=0, b=0, payload=b''):
        expected = b'HBPWR001'+q(mode, seq, kind, a, b, 0, len(payload))+payload
        tail = '-done' if mode == 0 else ''
        return check(index, f'{name}-{seq}'+tail, packet, 64, expected,
                     'positive' if not mode else 'handoff', name, seq == 1)

    ask(1, initial, 1, 1, 0, 720896, b'/\0')
    ask(2, resume(1, 8), 1, 2, 8, 720896, b'canvas\0')
    ask(3, resume(2, 11), 1, 3, 8)
    expected = child.request(b'HBWTQ001', label, child.OLD, base64.b64encode(data), 0)
    issued = ask(4, resume(3, 0), 2, 1, 11, payload=expected)
    answer = child_call(check, BODY[index], name, label, data, split, issued)
    ask(5, resume(4, 64, answer), 1, 3, 11)
    terminal = ask(5, resume(5, 0), 0, payload=answer[64:])
    result = json.loads(terminal[64:])
    need(result['size'] == result['written'] == len(data)
         and result['sha256'] == sha256(data).hexdigest(), 'result')
    check(754, name+'-reset', control(3), 64, response(0), 'control', name)
    return initial


def exercise(check):
    for i in IDS:
        for k, (label, data, split) in enumerate(CASES):
            raw = run(check, i, f'item{i}-{k}', label, data, split)
        check(i, 'short', raw[:-1], BAD, b'', 'reject', 'short', True)
    plan(check, 'other', 'tile', b'hello', True)

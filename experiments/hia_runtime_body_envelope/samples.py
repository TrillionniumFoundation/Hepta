"""Parent envelope through a bounded, in-memory child call and back."""
from hashlib import sha256
import importlib.util
import json
import struct

IDS = (744,)
SUPPORT = (734, 736, 742, 748)
ALL = tuple(sorted(IDS+SUPPORT))
STREAM = (734, 742, 744)
ABI = {'f0': ['readbuf', 'mutbuf', 'mutbuf', 'u32']}
OUT, BAD = 4096, 0xffffffff
WORK = {734: 4300000, 736: 65536, 742: 1093814, 744: 4300000, 748: 65536}
CASES = (('canvas', 'tile', 'sample01'), ('色板', '青四', 'note_321-B'))
MODEL = '9a84f4e9543d396812ca76f45f4d3c8430e303009d6b2a8cfb0232b6b118d531'
child = None


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def load_model(path):
    global child
    need(sha256(path.read_bytes()).hexdigest() == MODEL, 'prior model')
    spec = importlib.util.spec_from_file_location('bundle_fields', path)
    child = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(child)
    need(all(child.WORK[i] == WORK[i] for i in SUPPORT) and child.OUT == OUT, 'child capacity')


def q(*values):
    return struct.pack('<'+'Q'*len(values), *values)


def envelope(base, label, mark):
    top = b'/'+base
    target = top+b'/'+label
    data = top+target+mark
    return b'HBUPQ001'+q(1, 0, 3, len(top), len(target), 0, 0, 0, len(mark), 0, len(data))+bytes(80)+data


def resume(sequence, code, item=b''):
    return b'HBUPQ001'+q(2, sequence, code)+bytes(56)+q(len(item))+item


def body(check, name, label, mark, issued):
    # The parent's operand is carried in its header. The child's slot is zero.
    need(issued[64:72] == b'HBUBQ001' and issued[96:104] == q(0), 'operand slot')
    raw = issued[64:96]+issued[32:40]+issued[104:]
    answer = None

    def nested(i, case, packet, number, payload, role='positive', stream=None, start=False):
        nonlocal answer
        if i == 734 and start:
            need(raw == packet, 'child input')
            packet = raw
        observed = check(i, case, packet, number, payload, 'dependency', stream, start)
        if role == 'positive':
            need(i == 734 and number == 64 and answer is None, 'single child completion')
            answer = observed
        return observed

    child.run(nested, 734, name, label, mark)
    need(answer and len(answer) == 80 and answer[64:] == b'{"aborted":true}', 'child output')
    return answer


def run(check, name, base, label, mark):
    initial = envelope(base, label, mark)
    tag = b'HBUPR001'

    def ask(seq, packet, mode, kind=0, a=0, b=0, data=b''):
        expected = tag+q(mode, seq, kind, a, b, 0, len(data))+data
        tail = '-done' if mode == 0 else ''
        return check(744, f'{name}-{seq}'+tail, packet, 64, expected,
                     'positive' if not mode else 'handoff', name, seq == 1)

    ask(1, initial, 1, 1, 0, 720896, b'/\0')
    ask(2, resume(1, 8), 1, 2, 8, 720896, base+b'\0')
    ask(3, resume(2, 11), 1, 3, 8)
    expected = child.key_request(label, mark)
    issued = ask(4, resume(3, 0), 2, 1, 11, data=expected[:32]+q(0)+expected[40:])
    answer = body(check, name, label, mark, issued)
    # Child's return value is 64. The transmitted byte count is 80.
    ask(5, resume(4, 64, answer), 1, 3, 11)
    terminal = ask(5, resume(5, 0), 0, data=answer[64:])
    need(json.loads(terminal[64:]) == {'aborted': True}, name)
    return initial


def exercise(check):
    for index, labels in enumerate(CASES):
        raw = run(check, f'item{index}', *(v.encode() for v in labels))
    check(744, 'short', raw[:-1], BAD, b'', 'reject', 'short', True)

"""Source line slicing, insertion and typed reply in one bounded memory flow."""
from hashlib import sha256
import importlib.util
import struct

IDS = (342,)
SUPPORT = (329, 343, 345, 347, 348, 368, 394, 603)
ALL = tuple(sorted(IDS+SUPPORT))
STREAM = (342, 343, 368, 603)
ABI = {'f0': ['readbuf', 'mutbuf', 'mutbuf', 'u32']}
OUT, BAD, MORE = 65536, 0xffffffff, 0xffffffe0
WORK = {i: 65536 for i in ALL}
MODEL = '83a4ca2597561891c5b6e1ac732905022eb63b680e8412a78c66c8a2456d7324'
child = None


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def load_model(path):
    global child
    need(sha256(path.read_bytes()).hexdigest() == MODEL, 'prior model')
    spec = importlib.util.spec_from_file_location('text_fields', path)
    child = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(child)
    need(all(child.WORK[i] == WORK[i] for i in child.ALL if i in SUPPORT) and child.OUT == OUT, 'child capacity')


def q(*values):
    return struct.pack('<'+'Q'*len(values), *values)


def respond(kind, seq, item):
    return b'HLTBCQ01'+q(2, 1, seq, kind, len(item), len(item), 0)+item


def run(check, name, source_key, value, start):
    end, line = start+1, 1
    key, original = b'lines', child.TEXT
    source = (b'red\n' if start == 2 else b'')+value+b'\nblue\ngreen\n'
    rows = source.splitlines(keepends=True)
    chosen = b''.join(rows[start-1:end])
    listed = b'\n'.join(child.listing(source)[start-1:end])
    after = b'one\n'+chosen+b'two\n'
    values = {source_key: source, key: original}
    seq = 0

    def adapter(index, label, raw, number, payload, before, role):
        if index == 343:
            opening = label.endswith('-begin')
            return check(index, label, raw, number, payload, 'dependency', name, opening, before)
        need(index == 348 and not any(before), 'parser')
        return check(index, label, raw, number, payload, 'dependency'), None

    outer = child.Run(adapter, name)
    data = child.wire(dict(from_path=source_key.decode(), from_start=str(start), from_end=str(end),
                           append_path=key.decode(), append_line='1'))
    ends = [b'HIAEP002'+q(2, 1, 0)+str(v).encode() for v in (start, end, line)]
    params = source_key+key+b''.join(ends)
    lengths = q(len(source_key), 0, len(key), 33, 33, 33)
    spec = b'HEXPRR01'+q(0, 1)+lengths+bytes(56)+params
    parsed = child.typed(outer, 348, b'HEXPRQ01', data, spec)
    left, right = child.label(source_key), child.label(key)
    packet = b'HEXBDQ01'+q(1, 1, len(left), len(right), len(parsed), 1, 1, 0, 0)+left+right+parsed
    opening = b'HEXTRQ01'+q(1, 1, 1, len(source_key), len(key), len(source_key), len(key),
                           33, 33, 33, 0, 0, 0, 0, 0)+source_key+key+params
    first = outer.begin(343, packet, opening)
    raw = first

    def ask(kind, item):
        nonlocal seq
        seq += 1
        payload = b'HLTBCAL1'+q(64+len(item), kind, seq, 1, 1, len(item), 0)+item
        return check(342, f'{name}-{seq}', raw, MORE, payload, 'handoff', name, seq == 1)[64:]

    def send(kind, item):
        nonlocal raw
        raw = respond(kind, seq, item)

    def dep(i, case, req, want, start=False):
        return check(i, name+'-'+case, req, len(want), want, 'dependency',
                     name if i in STREAM else None, start)

    def lookup(op, target=key):
        item = ask(1, b'HFLRIO01'+q(op, len(target))+bytes(40)+target)
        data = q(int(item[64:] in values)) if op == 1 else values[item[64:]]
        send(1, b'HFLRO001'+q(op, 0, len(data))+data)

    def identity():
        item = ask(2, b'HRLKKEY1'+q(1, len(key))+bytes(40)+key)
        send(2, b'HRLKY001'+q(1, len(key), 0)+item[64:])

    def marker(op):
        item = key if op == 1 else b''
        ask(3, b'HRFLOCK1'+q(op, 0 if item else 9, len(item))+bytes(32)+item)
        send(3, b'HRFLKR01'+q(op, 0, 9, int(bool(item)), 0, 0, 0))

    def return_from(i, op, request, expected):
        item = ask(op, request)
        result = dep(i, f'step-{seq}', item, expected)
        send(op, result)
        return result

    for part, value in zip(ends, (start, end, line), strict=True):
        return_from(394, 13, part, b'HIAEPR02'+q(1, value, 0))
    lookup(1, source_key)
    lookup(2, source_key)
    for number in (start, end):
        request = b'HEXDATA1'+q(1, 1, number, 0, 0, len(source))+bytes(40)+source
        response = b'HLINE002'+q(2, number, len(rows))+bytes(32)
        item = return_from(345, 5, request, response)
        return_from(347, 14, item, b'HLINER01'+q(0, number, 0, 0))
    request = b'HEXDATA1'+q(2, start, end, 0, 0, len(source))+bytes(40)+source
    response = b'HEXSEL01'+q(2, len(rows), 0, len(chosen), len(listed), 0, 0)+chosen+listed
    page = return_from(345, 5, request, response)
    ask(9, b'HSHCPQ01'+q(2, 0, 0, 0, len(key), 0, 0)+key)
    send(9, b'HSHCPR01'+q(2, 80)+bytes(56))
    identity()
    marker(1)
    marker(3)
    lookup(1)
    lookup(2)
    request = b'HEXDATA1'+q(5, 0, 0, 0, 0, len(original))+bytes(40)+original
    return_from(345, 5, request, q(2, 1))
    chunk = page[64:64+len(chosen)]
    request = b'HEXDATA1'+q(3, line, 1, 0, 0, len(original), len(chunk))+bytes(32)+original+chunk
    edit = b'HEDIT001'+q(0, len(original), 1, 0, 0)+original+q(1, line, 1, len(chunk))+chunk
    item = return_from(345, 5, request, edit)
    result = b'HEDRES01'+q(0, 1, 1, 1, 4, *([len(after)]*3), 0)+after
    return_from(329, 4, item, result)
    lookup(1)
    lookup(2)
    identity()
    dep(368, 'begin', b'HHISTQ01'+bytes(56), b'HHISTR01'+bytes(56), True)
    item = ask(6, b'HHISTQ01'+q(1, 1 << 26, len(key), len(original), 0, 0, 0)+key+original)
    send(6, dep(368, 'push', item, b'HHISTR01'+q(0, 0, len(original), 1, 1, 0, 0)))
    item = ask(7, b'HRAWI001'+q(1, len(key), len(after))+bytes(32)+key+after)
    values[item[64:64+len(key)]] = item[64+len(key):]
    need(values == {key: after, source_key: source}, 'array update')
    send(7, b'HRAWR001'+bytes(24))
    identity()
    empty = b'HVCAR001'+bytes(24)
    dep(603, 'begin', b'HVCACH01'+bytes(40), empty, True)
    dep(603, 'seed', b'HVCACH01'+q(2, 0, len(key), len(original), 0)+key+original, empty)
    item = ask(8, b'HVCACH01'+q(7, 1, len(key), len(original), len(after))+key+original+after)
    send(8, dep(603, 'update', item, empty))
    body = source_key+key+page[64+len(chosen):]+original
    render = b'HEXDATA1'+q(4, start, end, line, 0, len(source_key), len(key),
                           len(listed), len(original), 0, 0)+body
    detail = (f"Appended 2 lines ({start}-{end}) from '".encode()+source_key+
              b"' to 'lines' at after line 1:\n"+listed+b'\nshift: lines after '+child.mark(1, b'one')+b' +2')
    return_from(345, 5, render, detail)
    marker(5)
    marker(6)
    answer = b'HEXTRP01'+q(1, 0, len(detail))+detail
    actual = check(342, name+'-done', raw, len(answer), answer, 'positive', name)
    result = outer.reply('done', first, actual, len(actual), expected=b'HRCFGM01'+q(0, 0, len(detail))+detail)
    need(result[32:] == actual[32:], 'outer response')
    previous = dep(368, 'pop', b'HHISTQ01'+q(2, 0, len(key), 0, 0, 0, 0)+key,
                   b'HHISTR01'+q(1, len(original), 0, 0, 1, 0, 0)+original)
    current = dep(603, 'hit', b'HVCACH01'+q(1, 0, len(key), 0, 0)+key,
                  b'HVCAR001'+q(1, len(after), 0)+after)
    need(previous[64:] == original and current[32:] == values[key], 'old and new arrays')
    return first


def exercise(check):
    for j, word in enumerate(child.WORDS):
        key = ('页'+str(j)).encode() if j % 2 else f'data-{j}'.encode()
        opening = run(check, 'item'+str(j), key, word.encode(), 1+j%2)
    check(342, 'short', opening[:-1], BAD, b'', 'reject', 'short', True)

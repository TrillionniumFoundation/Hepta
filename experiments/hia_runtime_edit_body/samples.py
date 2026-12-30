"""Typed edit through the original 404, in-memory history, cache and result."""
from hashlib import sha256
import importlib.util
import struct

IDS = (404,)
SUPPORT = (329, 368, 593, 594, 599, 600, 603)
ALL = tuple(sorted(IDS+SUPPORT))
STREAM = (368, 404, 593, 603)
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


def run(check, name, key, value):
    old, original = b'two', child.TEXT
    after = original.replace(old, value)
    values = {key: original}
    seq = 0

    def adapter(index, label, raw, number, payload, before, role):
        if index == 593:
            return check(index, label, raw, number, payload, 'dependency', name, label.endswith('-begin'), before)
        need(index == 594 and not any(before), 'parser')
        return check(index, label, raw, number, payload, 'dependency'), None

    outer = child.Run(adapter, name)
    source = child.wire(dict(command='str_replace', path=key.decode(), old_text=old.decode(),
                             new_text=value.decode()))
    spec = b'HTEPRR02'+q(0, 2, len(key), 6, 0, len(old), len(value))+bytes(64)+key+old+value
    parsed = child.typed(outer, 594, b'HTEPRQ02', source, spec)
    label = child.label(key)
    packet = b'HTEBDQ02'+q(2, 1, len(label), len(parsed), 1, 1, 0)+label+parsed
    opening = b'HLTBRQ01'+q(2, 1, len(key), len(old), len(value), 0, 1, 0, 0)+key+old+value
    first = outer.begin(593, packet, opening)
    raw = first

    def ask(kind, item):
        nonlocal seq
        seq += 1
        payload = b'HLTBCAL1'+q(64+len(item), kind, seq, 1, 1, len(item), 0)+item
        return check(404, f'{name}-{seq}', raw, MORE, payload, 'handoff', name, seq == 1)[64:]

    def send(kind, item):
        nonlocal raw
        raw = respond(kind, seq, item)

    def dep(i, case, req, want, start=False):
        return check(i, name+'-'+case, req, len(want), want, 'dependency',
                     name if i in STREAM else None, start)

    def lookup(op):
        item = ask(1, b'HFLRIO01'+q(op, len(key))+bytes(40)+key)
        data = q(int(item[64:] in values)) if op == 1 else values[item[64:]]
        send(1, b'HFLRO001'+q(op, 0, len(data))+data)

    def identity():
        item = ask(2, b'HRLKKEY1'+q(1, len(key))+bytes(40)+key)
        send(2, b'HRLKY001'+q(1, len(key), 0)+item[64:])

    def marker(op):
        item = key if op == 1 else b''
        ask(3, b'HRFLOCK1'+q(op, 0 if item else 9, len(item))+bytes(32)+item)
        send(3, b'HRFLKR01'+q(op, 0, 9, int(bool(item)), 0, 0, 0))

    def edit(mode, records=b''):
        count, expected = (2, after) if records else (0, original)
        request = b'HEDIT001'+q(mode, len(original), count, 0, 0)+original+records
        item = ask(4, request)
        reply = b'HEDRES01'+q(0, count, 1, 1, 2, *([len(expected)]*3), 0)+expected
        send(4, dep(329, f'edit-{seq}', item, reply))

    lookup(1)
    identity()
    marker(1)
    marker(3)
    lookup(2)
    edit(1)
    request = b'HLSTMQ01'+q(1, len(original), len(old), len(value), 0, 0, 0)+original+old+value
    item = ask(5, request)
    expected = b'HLSTMR01'+q(0, 1, 0, len(old), len(value), 1, 1, 1, 1)+bytes(48)+old+value+q(4)
    matched = dep(599, 'match', item, expected)
    send(5, matched)
    lookup(1)
    lookup(2)
    identity()
    dep(368, 'begin', b'HHISTQ01'+bytes(56), b'HHISTR01'+bytes(56), True)
    item = ask(6, b'HHISTQ01'+q(1, 1 << 26, len(key), len(original), 0, 0, 0)+key+original)
    send(6, dep(368, 'push', item, b'HHISTR01'+q(0, 0, len(original), 1, 1, 0, 0)))
    pos = original.index(old)
    records = q(2, pos, pos+len(old), len(value))+value+q(3, 0, 0, 0)
    edit(0, records)
    edit(1, records)
    item = ask(7, b'HRAWI001'+q(1, len(key), len(after))+bytes(32)+key+after)
    values[item[64:64+len(key)]] = item[64+len(key):]
    need(values == {key: after}, 'array update')
    send(7, b'HRAWR001'+bytes(24))
    identity()
    empty = b'HVCAR001'+bytes(24)
    dep(603, 'begin', b'HVCACH01'+bytes(40), empty, True)
    dep(603, 'seed', b'HVCACH01'+q(2, 0, len(key), len(original), 0)+key+original, empty)
    item = ask(8, b'HVCACH01'+q(7, 1, len(key), len(original), len(after))+key+original+after)
    send(8, dep(603, 'update', item, empty))
    item = ask(9, b'HLSRDQ01'+q(len(original), len(after), len(matched), 0, 0, 0, 0)+original+after+matched)
    head, tail = child.listing(after)
    detail = head+b'\n-'+child.mark(2, old)+b' (1 line)\n+'+tail
    send(9, dep(600, 'diff', item, b'HLSRDR01'+q(len(detail), 0, 0)+detail))
    marker(5)
    marker(6)
    answer = b'HLTBRP01'+q(2, 0, len(detail))+detail
    actual = check(404, name+'-done', raw, len(answer), answer, 'positive', name)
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
        opening = run(check, 'item'+str(j), key, word.encode())
    check(404, 'short', opening[:-1], BAD, b'', 'reject', 'short', True)

"""Deterministic in-memory child calls for three text adapters. No I/O callbacks."""
from struct import pack, unpack_from
import json

IDS = (260, 343, 593)
SUPPORT = (262, 263, 267, 268, 329, 345, 348, 594, 599, 600)
ALL = tuple(sorted(IDS+SUPPORT))
ABI = {'f0': ['readbuf', 'mutbuf', 'mutbuf', 'u32']}
OUT = 65536
WORK = {i: 65536 for i in ALL}
MORE, GROW, BAD = 0xfffffff0, 0xffffffcd, 0xffffffff
CALL = {260: b'HBBACA01', 343: b'HEXACA01', 593: b'HTLBCA01'}
TEXT = b'one\ntwo\n'
WORDS = ('violet', '表格', 'one "tag" 🙂', 'line-'+('a'*72))


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def q(*values):
    return pack('<'+'Q'*len(values), *values)


def frame(tag, *values):
    need(len(tag) == 8, tag)
    return tag+q(*values)


def words(buf, offset, count):
    return unpack_from('<'+'Q'*count, buf, offset)


def wire(obj, sort=False):
    return json.dumps(obj, ensure_ascii=False, sort_keys=sort, separators=(',', ':')).encode()


def mark(index, raw):
    # Runtime's public one-byte line label, same convention as hia_runtime_batch_text.
    x = 2166136261
    for b in raw:
        x = ((x ^ b)*16777619) & 0xffffffff
    x ^= x >> 16
    return f'{index}:{(x ^ (x >> 8)) & 255:02x}'.encode()


def listing(data):
    return [mark(k, line)+b'|'+line for k, line in enumerate(data.splitlines(), 1)]


def label(data):
    # A synthetic, already supplied byte label for the pure adapter.
    return frame(b'HRSOLR02', 0, 0, 0, 0, 0, 0, len(data), 0, 0, 0, 0)+data


def typed(call, i, tag, data, expected, header=128):
    return call(i, 'parse', frame(tag, len(data), 0)+data, expected, header)


def edited(call, child, after, flag):
    want = frame(b'HEDRES01', 0, 1, 1, flag, after.count(b'\n'),
                 len(after), len(after), len(after), 0)+after
    return call(329, 'change', child, want)[80:]


def handoff(i, state, expected, seq=1, resized=False):
    need(state[256:264] == CALL[i], ('callback', i))
    counter, step, retry, ptr, length, at, capacity = words(state, 264, 7)
    need((counter, step, retry) == (seq, seq-1, int(resized)), ('sequence', i))
    need(words(state, 320, 6) == (0,)*6, ('fresh slot', i))
    need(4096 <= ptr < ptr+length <= at < at+capacity <= len(state), ('bounds', i))
    data = state[ptr:ptr+length]
    need(data == expected, ('handoff', i, data[:210], expected[:210]))
    return data


class Run:
    def __init__(self, check, name):
        self.check, self.name = check, name

    def __call__(self, i, step, raw, payload, number=None):
        code = len(payload) if number is None else number
        result, _ = self.check(i, self.name+'-'+step, raw, code, payload, bytes(WORK[i]), 'dependency')
        return result

    def begin(self, i, raw, ask):
        self.i, self.raw = i, raw
        _, self.state = self.check(i, self.name+'-begin', raw, MORE, b'', bytes(WORK[i]), 'handoff')
        return handoff(i, self.state, ask)

    def reply(self, step, ask, payload, result, expected=None, follow=None, seq=1):
        i = self.i
        at, capacity = words(self.state, 304, 2)
        if len(payload) > capacity:
            # The child answer is larger than the initial reply slot.
            before = bytearray(self.state)
            before[320:360] = q(seq, GROW, 0, 0, len(payload))
            _, self.state = self.check(i, self.name+'-'+step+'-grow', self.raw, MORE,
                                       b'', bytes(before), 'control')
            handoff(i, self.state, ask, seq, True)
            at, capacity = words(self.state, 304, 2)
        need(len(payload) <= capacity, 'reply slot')
        before = bytearray(self.state)
        before[at:at+len(payload)] = payload
        before[320:360] = q(seq, result, 0, 0, len(payload))
        more = follow is not None
        n = MORE if more else len(expected) if i == 260 else 32
        output, self.state = self.check(i, self.name+'-'+step, self.raw, n, expected or b'',
                                        bytes(before), 'handoff' if more else 'positive')
        if more:
            return handoff(i, self.state, follow, seq+1)
        need(words(self.state, 8, 1) == (0,) and output[32:] == payload[32:] != b'', 'terminal')
        return output

    def finish(self, ask, detail, seq=1):
        i = self.i
        if i == 260:
            payload = frame(b'HFBWR001', 0, len(detail), 0)+detail
            expected = frame(b'HBBSPR01', 1, 0, len(detail))+detail
        else:
            tag, code = (b'HEXTRP01', 1) if i == 343 else (b'HLTBRP01', 2)
            payload = frame(tag, code, 0, len(detail))+detail
            expected = frame(b'HRCFGM01', 0, 0, len(detail))+detail
        return self.reply('done', ask, payload, len(payload), expected=expected, seq=seq)


def replace(call, key, value):
    old = b'two'
    raw = wire(dict(command='str_replace', path=key.decode(),
                    old_text=old.decode(), new_text=value.decode()))
    expected = frame(b'HTEPRR02', 0, 2, len(key), 6, 0, len(old), len(value), *([0]*8))+key+old+value
    body = typed(call, 594, b'HTEPRQ02', raw, expected)
    name = label(key)
    data = frame(b'HTEBDQ02', 2, 1, len(name), len(body), 1, 1, 0)+name+body
    child = frame(b'HLTBRQ01', 2, 1, len(key), len(old), len(value), 0, 1, 0, 0)+key+old+value
    ask = call.begin(593, data, child)
    old_new = ask[80+len(key):]
    selector = frame(b'HLSTMQ01', 1, len(TEXT), len(old), len(value), 0, 0, 0)+TEXT+old_new
    answer = frame(b'HLSTMR01', 0, 1, 0, len(old), len(value), 1, 1, 1, 1, 0, 0, 0, 0, 0, 0)
    match = call(599, 'match', selector, answer+old+value+q(4))
    start, = words(match, len(match)-8, 1)
    entry = q(2, start, start+len(old), len(value))+match[128+len(old):-8]
    edit = frame(b'HEDIT001', 0, len(TEXT), 1, 0, 0)+TEXT+entry
    after = edited(call, edit, TEXT.replace(old, value), 1)
    report = frame(b'HLSRDQ01', len(TEXT), len(after), len(match), 0, 0, 0, 0)+TEXT+after+match
    first, changed = listing(after)
    message = first+b'\n-'+mark(2, old)+b' (1 line)\n+'+changed
    actual = call(600, 'render', report, frame(b'HLSRDR01', len(message), 0, 0)+message)
    call.finish(ask, actual[32:])


def extract(call, key, value):
    dest = b'lines'
    raw = wire(dict(from_path=key.decode(), from_start='1', from_end='2',
                    append_path=dest.decode(), append_line='1'))
    ends = b''.join(frame(b'HIAEP002', 2, 1, 0)+bytes([v]) for v in b'121')
    expected = frame(b'HEXPRR01', 0, 1, len(key), 0, len(dest), 33, 33, 33, *([0]*7))+key+dest+ends
    typed_body = typed(call, 348, b'HEXPRQ01', raw, expected)
    left, right = label(key), label(dest)
    data = frame(b'HEXBDQ01', 1, 1, len(left), len(right), len(typed_body), 1, 1, 0, 0)
    child = frame(b'HEXTRQ01', 1, 1, 1, len(key), len(dest), len(key), len(dest),
                  33, 33, 33, 0, 0, 0, 0, 0)+key+dest+key+dest+ends
    ask = call.begin(343, data+left+right+typed_body, child)
    start, end, line = [ask[-67+33*k]-48 for k in range(3)]
    source = value+b'\nblue\ngreen\n'
    chosen = b''.join(source.splitlines(keepends=True)[start-1:end])
    listed = b'\n'.join(listing(chosen))
    select = frame(b'HEXDATA1', 2, start, end, 0, 0, len(source), 0, 0, 0, 0, 0)+source
    wanted = frame(b'HEXSEL01', 2, 3, 0, len(chosen), len(listed), 0, 0)+chosen+listed
    page = call(345, 'select', select, wanted)
    part = page[64:64+len(chosen)]
    append = frame(b'HEXDATA1', 3, line, 0, 0, 0, len(TEXT), len(part), 0, 0, 0, 0)+TEXT+part
    edit = frame(b'HEDIT001', 0, len(TEXT), 1, 0, 0)+TEXT+q(1, line, 0, len(chosen))+chosen
    actual = call(345, 'append', append, edit)
    after = edited(call, actual, b'one\n'+chosen+b'two\n', 0)
    need(after.splitlines()[1:3] == chosen.splitlines(), 'inserted rows')
    body = ask[128:128+len(key)+len(dest)]+page[64+len(chosen):]+TEXT
    report = frame(b'HEXDATA1', 4, start, end, line, 0, len(key), len(dest),
                   len(listed), len(TEXT), 0, 0)+body
    message = (b"Appended 2 lines (1-2) from '"+key+b"' to 'lines' at after line 1:\n"+
               listed+b'\nshift: lines after '+mark(1, b'one')+b' +2')
    call.finish(ask, call(345, 'render', report, message))


def batch(call, key, value):
    anchor = mark(1, b'one')
    action = dict(start=anchor.decode(), end=None, content=value.decode(), operation='insert')
    raw = wire(dict(operations=[action], path=key.decode()), sort=True)
    expected = frame(b'HBPRR002', 0, len(key), len(raw), 1, 0, 0, 0)+key+raw
    params = typed(call, 263, b'HBPRQ002', raw, expected, 64)
    root = b'notes'
    outer = frame(b'HBBSPQ01', 1, 1, len(root), len(params), 1, 0, 0)+root+params
    ask = frame(b'HBPIQ002', 0, len(params), 0, 0, 0, 0, 0)+params
    actual = call.begin(260, outer, ask)
    point = frame(b'HIAEP001', 2, len(anchor), 0)+anchor
    record = q(1, 1, 1, 0, 1, 6, len(point), 0, len(value))+b'insert'+point+value
    inner = frame(b'HBPLAN01', 0, 1, 0, 1, len(key), 0, len(record), 0, 0)+key+record
    wanted = frame(b'HBPIR002', 0, len(inner), 0, 1, 0, 0, 0)+inner
    plan = call(267, 'plan', actual, wanted, 64)
    request = frame(b'HFBWT001', 1, len(root), len(key), 1, len(record), 1, 0)+root+key+record
    worker = call.reply('forward', ask, plan, 64, follow=request)
    need(worker[-len(value)-len(anchor):] == anchor+value, 'anchor')
    entry = q(1, 1, 1, len(value))+worker[-len(value):]
    edit = frame(b'HEDIT001', 0, len(TEXT), 1, 0, 0)+TEXT+entry
    after = edited(call, edit, b'one\n'+value+b'\ntwo\n', 1)
    resolved = q(0, 1, 1, 1, 0, len(value))+value
    diff = frame(b'HBPLR001', 0, 1, len(resolved), 0, 0)+resolved
    lengths, body = (len(TEXT), len(after), len(diff)), TEXT+after+diff
    first, inserted, last = listing(after)
    msg = first+b'\n+'+inserted+b'\n'+last+b'\nshift: lines after '+anchor+b' +1'
    expected = frame(b'HBDIFR02', 0, len(msg), 1, 2, 3, len(msg)+64, 0)+msg
    direct = call(262, 'diff', frame(b'HBDFQ002', 0, *lengths, 0, 0, 0)+body, expected, 64)
    other = call(268, 'render', frame(b'HBDIFF01', *lengths, 0, 0, 0, 0)+body,
                 frame(b'HBDIFR01', len(msg), 0, 0)+msg)
    need(direct[64:] == other[32:], 'same listing')
    call.finish(worker, direct[64:], 2)


def exercise(check):
    for j, value in enumerate(WORDS):
        key = ('页'+str(j)).encode() if j % 2 else f'data-{j}'.encode()
        for task in (replace, extract, batch):
            run = Run(check, task.__name__+str(j))
            task(run, key, value.encode())
            check(run.i, run.name+'-short', run.raw[:-1], BAD, b'', bytes(WORK[run.i]), 'reject')

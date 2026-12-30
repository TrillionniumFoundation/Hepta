"""Check in-memory bytes and complete state. Input names are inert labels."""
from struct import pack
import codecs
import json

IDS = (610, 621)
ABI = {'f0': ['readbuf', 'mutbuf', 'mutbuf', 'u32']}
OUT, BAD, MORE = 1024, 0xffffffff, 0xfffffff0
WORK = {610: 155648, 621: 64}


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def q(*words):
    return pack('<'+'Q'*len(words), *words)


def render(mode, a='', b=''):
    left, right = a.encode(), b.encode()
    packet = b'HWDJRQ02'+q(mode, len(left), len(right), 0, 0, 0, 0)+left+right
    if mode == 1:
        value = dict(action='get', message='Current working directory: '+a,
                     success=True, working_directory=a)
    elif mode == 2:
        value = dict(action='set', message=f'Working directory changed from {a} to {b}',
                     previous_directory=a, success=True, working_directory=b)
    elif mode == 3:
        value = dict(action='reset', success=True)
    elif mode == 4:
        value = "Parameter 'path' must be a non-empty string"
    elif mode == 5:
        value = f'Path does not exist or is not accessible: {a} (error: {b})'
    else:
        need(mode == 6, mode)
        value = 'Path is not a directory: '+a
    text = value if mode > 3 else json.dumps(value, ensure_ascii=False, sort_keys=True,
                                             separators=(',', ':'))
    body = text.encode()
    answer = b'HWDJRR02'+q(int(mode > 3), len(body), 0)+body
    return packet, answer


def view(mode, label):
    need(mode in (2, 5), mode)
    return (b'HVRDB001' if mode == 5 else b'HVRDQ001')+q(mode, 0, len(label), 0, 0, 0, 0)+label


def utf_state(mode, data):
    if mode == 5:
        return 0
    decoder = codecs.getincrementaldecoder('utf-8')('strict')
    try:
        decoder.decode(data, final=False)
    except UnicodeDecodeError:
        return 2**64-1
    pending = decoder.getstate()[0]
    if not pending:
        return 0
    lead = pending[0]
    more = (2 if lead < 0xe0 else 3 if lead < 0xf0 else 4) - len(pending)
    low, high = 0x80, 0xbf
    if len(pending) == 1:
        low = {0xe0: 0xa0, 0xf0: 0x90}.get(lead, low)
        high = {0xed: 0x9f, 0xf4: 0x8f}.get(lead, high)
    return more | (low << 8) | (high << 16)


def snapshot(mode, name, seq, code, data, reads):
    """Independently predict every byte of a fresh workspace after one step."""
    w = bytearray(WORK[610])
    size = len(data)
    phase = {2: 21, 3: 31, 4: 41, 0: 90}[code]
    end = 8192+size
    utf = utf_state(mode, data)
    error = 3 if code in (0, 4) and utf else 0
    w[:160] = b'HVRDS001'+q(1, 1 if code else 2, mode, seq, len(name), 8192, size,
                             utf, error, 0, 0, 0, int(code in (3, 4)), 0, phase, end,
                             0, seq-int(bool(code)), reads)
    if code:
        fields = {2: (4096, len(name), 524288, 0), 3: (0, end, 65536, 0), 4: (0, 0, 0, 0)}
        w[512:576] = b'HVRDFX01'+q(seq, 1, code, *fields[code])
    w[4096:4096+len(name)] = name
    w[8192:end] = data
    return bytes(w)


def drive(check, case, mode, chunks):
    name = ('样本-'+case).encode()
    packet = view(mode, name)
    need(all(0 < len(x) <= 65536 for x in chunks) and
         sum(map(len, chunks)) <= 65537, 'fixture')
    seen, reads, seq = b'', 0, 0
    before = bytes(WORK[610])
    for code, chunk in ((2, b''), *((3, x) for x in chunks), (3, b''), (4, b'')):
        seq += 1
        after = snapshot(mode, name, seq, code, seen, reads)
        _, state = check(610, f'{case}-frame-{seq}', packet, MORE, b'',
                         before, after, 'handoff')
        # Overlay only this fixture reply and the preselected bytes. Never dispatch a request.
        patched = bytearray(state)
        patched[576:624] = q(seq, 1, len(chunk), 0, 0, 0)
        if code == 3:
            pos = 8192+len(seen)
            patched[pos:pos+len(chunk)] = chunk
            seen += chunk
            reads += 1
        before = bytes(patched)
    error = 3 if utf_state(mode, seen) else 0
    pos, count = (0, 0) if error else (8192, len(seen))
    result = b'HVRDR001'+q(1, mode, error, 0, 0, 0, pos, count, reads)
    expected = snapshot(mode, name, seq, 0, seen, reads)
    _, state = check(610, case+'-result', packet, 80, result, before, expected,
                     'reject' if error else 'positive')
    need(state[8192:8192+len(seen)] == b''.join(chunks), case)
    return state[8192:8192+len(seen)]


def exercise(check):
    values = ((1, 'alpha', ''), (1, '青\t一"\\\n', ''), (1, '🙂', ''),
              (2, 'one', 'two'), (2, '数值', '图形'), (2, '\b\f\r', 'B\x1fZZ'),
              (3, '', ''), (4, '', ''), (5, '样本', 'invalid'), (6, '数字', ''))
    texts = []
    for j, (mode, left, right) in enumerate(values):
        packet, expected = render(mode, left, right)
        last = max((k+1 for k, c in enumerate(packet[64:], 64)
                    if c < 32 or c >= 128 or c in (34, 92)), default=0)
        after = q(last, 1, len(expected), 0, 0, 0, 0, 0)
        out, _ = check(621, f'text-{j}', packet, 32, expected, bytes(64), after,
                       'positive' if mode <= 3 else 'reject')
        if mode <= 3:
            texts.append(out[32:])
    for mode in (2, 5):
        for j, text in enumerate(texts):
            cut = next((k+1 for k, b in enumerate(text) if b >= 128), 1)
            got = drive(check, f'{mode}-json-{j}', mode, (text[:cut], text[cut:]))
            need(got == text and json.loads(got)['success'] is True, j)
        drive(check, f'{mode}-bytes', mode, (b'A\0', b'\xff\n', b'xyz'))
        drive(check, f'{mode}-edge', mode, (bytes(range(256))*256, b'+'))
        drive(check, f'{mode}-empty', mode, ())
        drive(check, f'{mode}-partial', mode, (b'X\xe9',))
        drive(check, f'{mode}-ascii', mode, (b'Q'*65536, b'+'))
        for j, char in enumerate(('\u0080', '\u0800', '\ud7ff', '\U00010000', '\U0010ffff')):
            drive(check, f'{mode}-scalar-{j}', mode, tuple(bytes([c]) for c in char.encode()))
    for i, raw in ((610, view(2, b'alpha')), (621, render(1, 'alpha')[0])):
        zero = bytes(WORK[i])
        check(i, 'short', raw[:-1], BAD, b'', zero, zero, 'reject')

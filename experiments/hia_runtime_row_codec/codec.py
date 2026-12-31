"""Byte oracle for synthetic row JSON, JSON adapter requests and terminal projections."""
from catalog import digest, need
from key_table import q
import json

BAD, SMALL, GROW = 0xffffffff, 0xfffffffe, 0xffffffd0


def encode(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()


def table(rows, target=None):
    selector = b'' if target is None else target.encode()
    records = bytearray()
    for stamp, mode, key, title, state in rows:
        parts = [s.encode() for s in (stamp, key, title, state)]
        record = b''.join(parts)
        records += q(64+len(record), len(parts[0]), mode, *map(len, parts[1:]), 0, 0)
        records += record
    return b'PJLSQ001'+q(1, len(rows), int(target is not None), len(selector),
                          len(records), 0, 0)+selector+records


def forecast(rows, target=None):
    ordered = sorted(rows, key=lambda r: int(r[0]))
    jobs = [dict(id=key, host=title, launch_state=state, created_unix_ms=int(stamp),
                 execution_mode=('isolated', 'operator')[mode])
            for stamp, mode, key, title, state in ordered if target is None or title == target]
    return encode(dict(jobs=jobs, total=len(jobs), status_authoritative=False, inventory_complete=True))


def framed(body, code=0):
    return b'HRCFGM01'+q(code, 0, len(body))+body


def request(stage, body, reply=b''):
    capture = b'HRSCAP01'+q(0, 0, 0, 0, len(body), 0, 0)+bytes(64)+body
    label = b'colors'
    return b'HRTRQ001'+q(stage, len(label), len(capture), len(reply), 0, 0, 0)+label+capture+reply


def answer(stage, body):
    return b'HRTRR001'+q(stage, 0, 0, 0, 0, 0, len(body))+body


def project(frame, header, offset, full=False):
    size = int.from_bytes(frame[offset:offset+8], 'little')
    need(offset+8 <= header and header+size <= len(frame), 'extent')
    return bytes(frame[0 if full else header:header+size])


def exercise(check, fixture, links):
    actual = []

    def chain(label, body, valid=True):
        query = b'HJSVS002'+q(1, len(body))+body
        msg = check(475, label+'-query', 'handoff', request(0, body), 1024, 4096, 64, answer(2, query))
        raw = project(msg, 64, 56)
        try:
            coded = encode(json.loads(body))
        except json.JSONDecodeError:
            need(not valid, 'unexpected input')
            coded = b''
        need(bool(coded) is valid, 'fixture class')
        ref = b'HJSVR002'+q(int(not valid), len(coded), 0)+coded
        result = check(545, label, 'dependency' if valid else 'control', raw, 1024, 65536, 32, ref)
        reply = project(result, 32, 16, full=True)
        packet = request(1, body, reply)
        if not valid:
            check(475, label+'-end', 'reject', packet, 1024, 4096, BAD)
            return
        out = check(475, label+'-end', 'positive', packet, 1024, 4096, 64, answer(0, coded))
        payload = project(out, 64, 56)
        need(coded == payload, ('canonical', label))
        actual.append(dict(label=label, input=digest(body), request=digest(raw),
                           reply=digest(reply), output=digest(payload)))

    for batch in fixture['tables']:
        rows = batch['rows']
        for i, target in enumerate(batch['filters']):
            label = batch['name']+'-'+str(i)
            ref = framed(forecast(rows, target))
            need(json.loads(ref[32:])['total'] > 0, 'non-empty')
            out = check(462, label, 'positive', table(rows, target), 1024, 4096, 32, ref)
            chain(label, project(out, 32, 24))
    for i, text in enumerate(fixture['raw']):
        chain(f'json-{i}', text.encode())
    chain('truncated', b'{"a":', valid=False)
    need(actual == links and sum(r['input'] != r['output'] for r in actual) == 4, 'content links')

    rows = fixture['tables'][0]['rows']
    packet, value = table(rows), framed(forecast(rows))
    work = 128+16*len(rows)
    check(462, 'exact', 'control', packet, len(value), work, 32, value)
    check(462, 'workspace', 'reject', packet, 1024, work-1, GROW, b'HGRWM001'+q(1, work, 0))
    check(462, 'width', 'reject', packet, len(value)-1, 4096, GROW, b'HGRWM001'+q(2, len(value), 0))
    check(462, 'header', 'reject', packet, 31, 4096, SMALL)
    check(462, 'no-match', 'control', table(rows, 'peach'), 1024, 4096, 32,
          framed(forecast(rows, 'peach')))
    for name, t, m in [('zero-prefix', '01', 0), ('mode', '1', 2)]:
        check(462, name, 'reject', table([(t, m, 'a', 'b', 'c')]), 1024, 4096, BAD)
    check(462, 'out-of-range', 'control', table([(str(1 << 64), 0, 'a', 'b', 'c')]),
          1024, 4096, 32, framed(b'Durable job inventory worker unavailable', 1))

    small = b'{}'
    check(475, 'bad-mode', 'reject', request(2, small), 1024, 4096, BAD)
    check(475, 'missing-reply', 'reject', request(1, small), 1024, 4096, BAD)
    check(475, 'short', 'reject', request(0, small), 63, 4096, SMALL)
    check(475, 'length', 'reject', request(0, small), 89, 4096, GROW, b'HGRWS002'+q(2, 90, 0))
    req = b'HJSVS002'+q(1, len(small))+small
    check(545, 'workspace', 'control', req, 1024, 16511, 32, b'HJSVR002'+q(2, 0, 16512))
    check(545, 'short', 'reject', req, 31, 65536, SMALL)

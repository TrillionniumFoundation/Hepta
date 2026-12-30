"""Pinned JSON projection, status classification, and field-free parameter checks."""
import json
import struct

IDS, SUPPORT, STREAM = (98, 284), (545, 615), (284,)
ALL = tuple(sorted(IDS + SUPPORT))
ABI = {'f0': ['readbuf', 'mutbuf', 'mutbuf', 'u32']}
OUT, BAD, ASK = 8192, 0xffffffff, 0xfffffff0
WORK = {i: 131072 for i in ALL}
CASES = ('x', '青', 'pair', '🙂')
HEAD = 4352


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def q(*values):
    return struct.pack('<'+'Q'*len(values), *values)


def wire(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':')).encode()


def resume(state, seq, answer):
    need(len(state) == WORK[284] and 32 <= len(answer) <= 64, 'state extent')
    need(state[256:288] == b'HRCMCA02'+q(seq, 1, 0), 'request identity')
    need(answer[:32] == b'HJSVR002'+q(0, len(answer)-32, 0), 'reply identity')
    need(state[304:320] == q(4160, 64), 'reply destination')
    w = bytearray(state)
    w[320:360] = q(seq, 32, 0, 0, len(answer))
    w[4160:4160+len(answer)] = answer
    return bytes(w)


def context(check, name, text, prop='experimental'):
    # Test only short compact JSON documents, each parsed by a pinned HIA reader.
    inner = {text: {}}
    one, two = wire(dict(label=text)), wire({prop: inner})
    raw = b'HRCMCQ02'+q(0, 1, len(one), len(two))+one+two
    previous = bytes(WORK[284])
    for seq, part in enumerate((two, one), 1):
        _, work = check(284, f'{name}-{seq}', raw, ASK, b'', 'handoff', previous)
        packet = b'HJSVS002'+q(1, len(part))+part
        need(work[288:320] == q(4096, len(packet), 4160, 64), 'layout')
        source = work[4096:4096+len(packet)]
        need(source == packet, 'parser input')
        answer = b'HJSVR002'+q(0, len(part), 0)+part
        decoded, _ = check(545, f'{name}-json-{seq}', source, 32, answer, 'dependency')
        previous = resume(work, seq, decoded)
    has_value = prop == 'experimental'
    payload = wire(inner) if has_value else b''
    result = b'HRCMPR02'+q(1, int(has_value), len(payload))+payload
    role = 'positive' if has_value else 'control'
    packet, _ = check(284, name+'-done', raw, 32, result, role, previous)
    if has_value:
        need(json.loads(packet[32:]) == inner, 'projected value')
    return raw


def classify(row):
    if row['effect_outcome'] == 'unknown':
        return 1
    if row['timed_out']:
        return 2
    if row['cancelled']:
        return 3
    if row['exit_code'] is None:
        return 0
    if row['exit_code'] or not (row['output_complete'] and row['output_durable']):
        return 4
    return 5


def statuses(check):
    # Plain numeric/string fields only. No real jobs are observed or acted on.
    plain = dict(effect_outcome='done', timed_out=False, cancelled=False, exit_code=0,
                 output_complete=True, output_durable=True)
    for j, edit in enumerate(({}, dict(label='tile'), dict(label='青'),
                              dict(effect_outcome='unknown', timed_out=True),
                              dict(timed_out=True, cancelled=True), dict(cancelled=True),
                              dict(exit_code=None), dict(exit_code=7), dict(output_durable=False))):
        obj = {**plain, **edit}
        if j % 2:
            obj = dict(reversed(obj.items()))
        k = classify(obj)
        check(98, str(j), wire(obj), 16, b'HIAJTV01'+q(k), 'positive' if k == 5 else 'control')
    check(98, 'list', b'[1]', ASK, b'', 'reject')


def parameters(check):
    # No arguments are defined. Never count this empty object toward positive coverage.
    empty = b'HWPPQ001'+q(2, 1)+b'{}'
    check(615, 'empty-only', empty, 256, b'HWPPR001'+q(0, 1), 'control')
    for index, field in enumerate(('label', '青')):
        data = wire({field: index})
        message = ('unknown field '+chr(96)+field+chr(96)+', there are no fields').encode()
        packet = b'HWPPQ001'+q(len(data), 1)+data
        result = (b'HWPPR001'+q(1, 1)).ljust(72, b'\0')+q(len(message))
        check(615, str(index), packet, 256, result.ljust(256, b'\0')+message, 'reject')


def exercise(check):
    statuses(check)
    parameters(check)
    for index, text in enumerate(CASES):
        context(check, f'item{index}', text)
    raw = context(check, 'alt', 'x', 'extensions')
    check(284, 'short', raw[:-1], BAD, b'', 'reject', bytes(WORK[284]))

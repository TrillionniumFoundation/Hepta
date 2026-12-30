"""Use only data encoders/decoders. All fields remain in caller-provided buffers."""
import json
import struct

ABI = {'f0': ['readbuf', 'mutbuf', 'mutbuf', 'u32']}
IDS = (196, 277, 280, 370, 379, 466, 480, 520, 536, 537)
SINGLE = ((196, b'PJOPQ001', b'PJOPR001'), (466, b'PJPRQ001', b'PJPRR001'))
LABEL = ((370, b'HHPRQ001', b'HHPRR001'), (379, b'HPPRQ001', b'HPPRR001'))
SDK = (536, 537)
OUT, BAD = 8192, 0xffffffff
WORK = dict.fromkeys(IDS, 262144)
TILES = ('tile', '青', 'αβ', '🙂', 'tab\trow', 'a"\nend')


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def q(*words):
    return struct.pack('<'+'Q'*len(words), *words)


def header(tag, size, fields):
    need(len(tag) == 8 and size % 8 == 0, tag)
    h = bytearray(size)
    h[:8] = tag
    for offset, value in fields.items():
        need(8 <= offset < size and offset % 8 == 0, (size, offset))
        struct.pack_into('<Q', h, offset, value)
    return bytes(h)


def wire(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':')).encode()


def hints(title, labels):
    body = b''.join(q(len(data))+data for data in map(str.encode, labels))
    pieces = b'HRCXR001'+q(1, len(labels), len(body))+body
    text = title.encode()
    raw = b'HRHAQ001'+q(len(text), len(pieces), 0)+text+pieces
    result = title
    if labels:
        result += '\n\n'+''.join('⚠️ '+item+'\n' for item in labels)
    return raw, result.encode()


def ping(value, extra):
    # This is a byte fixture. No RPC is sent.
    params = dict(name='一', rows=[3, 4]) if extra else {}
    text = wire(dict(jsonrpc='2.0', id=value, method='ping', params=params))
    raw = b'HRCJQ001'+q(1, len(text))+text
    token = wire(value)
    numeric = type(value) is int
    fields = {8: 1, 16: 1, 24: 3, 40: 1 if numeric else 2, 48: value if numeric else 0,
              64: 256, 72: 4, 80: 260, 88: len(token), 96: 260+len(token), 104: 2}
    return raw, header(b'HRCJR001', 256, fields)+b'ping'+token+b'{}'


def exercise(check):
    sent = {}

    def emit(i, label, raw, expected, status=None):
        sent[i] = raw
        answer = len(expected) if status is None else status
        return check(i, label, raw, answer, expected, 'positive')

    def typed(i, a, b, mode, obj, fields, body):
        data = wire(obj)
        raw = a+q(len(data), mode)+data
        return emit(i, label, raw, header(b, 256, fields)+body, 256)[256:]

    for j, title in enumerate(TILES):
        label = 'labels-'+str(j)
        # The executable only parses strings. The test never consumes a field as a resource.
        name = f'cell-{j*5+3}'
        h = name.encode()
        token = (title+'-'+str(j)).encode()
        path = '/text/'+title
        p = path.encode()
        parts = list(TILES[:j+1])
        for i, a, b in SINGLE:
            r = typed(i, a, b, 1, dict(host=name, job_id=token.decode()),
                      {16: 1, 24: 1, 48: 16384, 56: len(h), 64: len(token)}, h+token)
            need(r[len(h):] == token, label)
        for i, a, b in LABEL:
            f = {16: 1, 56: len(h)}
            if i == 379:
                f[32] = 64
            need(typed(i, a, b, 1, dict(host=name), f, h) == h, label)

        # These two cases only exercise their parameter grammar.
        obj = dict(host=name, path=path, action='status', transaction_id=token.decode(),
                   acknowledge_non_atomic=True)
        typed(277, b'HBPRQ001', b'HBPRR001', 5, obj,
              {16: 5, 24: 2, 40: 1, 88: len(h), 96: len(p), 136: len(token)}, h+p+token)
        obj = dict(host=name, path=path, action='abort', upload_id=token.decode())
        typed(280, b'HBPRQ001', b'HBPRR001', 4, obj,
              {16: 4, 24: 3, 88: len(h), 96: len(p), 120: len(token)}, h+p+token)

        vector = b''.join(q(len(x))+x for x in map(str.encode, parts))
        body = typed(480, b'SVCPQ001', b'SVCPR001', 1, dict(host=name, services=parts),
                     {16: 1, 48: len(parts), 56: len(h), 64: len(vector)}, h+vector)
        raw, expected = hints(title, parts)
        # Preserve the HIA-produced lengths and bytes, reframe as a pure list of hints.
        rebuilt = raw[:-len(vector)]+body[len(h):]
        need(raw == rebuilt, label)
        emit(520, label, rebuilt, expected)
    for j, pair in enumerate((('本行', []), ('', ['tile']), ('row', ['']))):
        emit(520, 'boundary-'+str(j), *hints(*pair))

    for j, value in enumerate((0, 27, 108, 1234567, 'one-4', '蓝🙂')):
        results = []
        for extra in (False, True):
            case = f'json-{j}-{int(extra)}'
            for i in SDK:
                results.append(emit(i, case, *ping(value, extra)))
        need(len(set(results)) == 1, ('ping', j))
    for i in IDS:
        check(i, 'short', sent[i][:-1], BAD, b'', 'reject')

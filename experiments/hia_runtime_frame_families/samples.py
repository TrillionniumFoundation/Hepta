"""Pure in-memory round trips through the JSON and value adapters."""
import json
import struct

ABI = {'f0': ['readbuf', 'mutbuf', 'mutbuf', 'u32']}
JSON = (685, 713, 740)
ACTOR = (712, 715, 748)
CURRENT = (711, 724, 745)
PREVIOUS = 716
STREAM = JSON + ACTOR
IDS = tuple(sorted(STREAM + CURRENT + (PREVIOUS,)))
SUPPORT = (717, 718)
ALL = tuple(sorted(IDS + SUPPORT))
ALIASES = ((713, 740), ACTOR, CURRENT)
OUT, BAD = 4096, 0xffffffff
WORK = dict.fromkeys(ALL, 65536)
VERSIONS = (None, 'v1', '青-42', 'quote"\tand\nline', 'bé🙂')
OPTIONS = dict(action=2, name='', prior=None, sha256='', size=0, fingerprint=None, update=None)


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def q(*values):
    return struct.pack('<'+'Q'*len(values), *values)


def field(data):
    return data.encode('utf-32le')


def request(op, seq, rest, data):
    return b'HBUJQ001' + q(op, seq, *rest) + bytes(8*(8-len(rest))) + q(len(data)) + data


def resume(seq, data):
    return request(2, seq, [len(data)], data)


def response(seq, code, data):
    return b'HBUJR001' + q(2 if code else 0, seq, code, 0, 0, 0, len(data)) + data


def actor(op, name=b'', data=b''):
    return b'HBURQ001' + q(1, 0, op, 2 if op == 4 else 3, bool(data), len(name), 0, 0,
                          len(data), 0, 0, 0, 16, 16, 16, 0, 0, 0, len(name)+len(data)) + name+data


def as_value(text, kind):
    body = field(text)
    return b'HPYJSR01' + q(0, kind, bool(text), 0, len(text), bool(kind), len(body)) + body


def selection(obj):
    # Only the missing, null and nonempty string cases used by our data.
    if 'expected_version' not in obj:
        msg = b"KeyError: 'expected_version'"
        return b'HBURR001' + q(1, 0, 1, 0, 0, 0, len(msg)) + msg
    version = obj['expected_version']
    need(version is None or (type(version) is str and version), 'value')
    data = as_value(version or '', 0 if version is None else 5)
    return b'HBURR001' + q(0, 8, 3, 0, 0, 0, len(data)) + data


def exercise(check):
    def decode(name, raw):
        text = raw.decode('utf8')
        wide = field(text)
        expected = b'HPYDER01' + q(0, 1, len(text), 0, 0, 0, len(wide)) + wide
        return check(717, name, raw, expected, 'dependency')

    def parsed(i, name, raw, obj):
        text = raw.decode()
        need(json.loads(text) == obj and type(obj) is dict and obj, name)
        begin = request(1, 0, [1, len(raw), 0, 64, 64], raw)
        actual = check(i, name+'-begin', begin, response(1, 1, raw), 'handoff', name, True)
        d = decode(f'{i}-{name}-decode', actual[64:])
        body = field(text)
        req = b'HPYJSQ01' + q(1, len(text), 0, 64, 64, 0, len(body)) + body
        packet = check(i, name+'-decoded', resume(1, d), response(2, 2, req), 'handoff', name)
        v = check(718, f'{i}-{name}-value', packet[64:], as_value(text, 7), 'dependency')
        done = check(i, name+'-parsed', resume(2, v), response(2, 0, v), 'positive', name)
        need(json.loads(done[128:].decode('utf-32le')) == obj, name)
        return done[128:].decode('utf-32le').encode()

    def selected(i, k, name, doc, obj):
        # Use the selector packet produced by HIA. Construct the expected bytes separately.
        opts = json.dumps(OPTIONS, separators=(',', ':')).encode()
        a = check(i, name+'-open', actor(4, data=doc), response(1, 1, doc), 'handoff', name, True)
        one = decode(f'{i}-{name}-old', a[64:])
        b = check(i, name+'-first', resume(1, one), response(2, 1, opts), 'handoff', name)
        two = decode(f'{i}-{name}-opts', b[64:])
        strings = field(doc.decode()) + field(opts.decode())
        want = b'HBURV001' + q(4, len(doc.decode()), len(opts), 16, 16, 16, len(strings)) + strings
        c = check(i, name+'-second', resume(2, two), response(3, 3, want), 'handoff', name)
        role = 'positive' if 'expected_version' in obj else 'reject'
        chosen = check(k, name, c[64:], selection(obj), role)
        if k == CURRENT[0]:
            other = check(PREVIOUS, name, c[64:], selection(obj), role)
            need(chosen == other, name)
        done = check(i, name+'-chosen', resume(3, chosen), response(3, 0, chosen), role, name)
        need(done[64:] == selection(obj), name)

    for j, version in enumerate(VERSIONS):
        name = 'field-'+str(j)
        title = ('块-'+str(17*j+5)) if j % 2 else ('tile-'+str(13*j+7))
        obj = dict(name=title, state='staging', expected_version=version)
        raw = json.dumps(obj, ensure_ascii=j % 2 == 0).encode()
        for i, k, p in zip(ACTOR, CURRENT, JSON, strict=True):
            actual = parsed(p, name, raw, obj)
            selected(i, k, name, actual, obj)

    for j, title in enumerate(('part-03', '数据-02', 'a"\tΩ🙂')):
        name = 'missing-'+str(j)
        obj = dict(name=title, state='aborted')
        raw = json.dumps(obj).encode()
        value = b'HBURR001' + q(0, 9, 2, 0, 0, 0, len(raw)) + raw
        for i, k, p in zip(ACTOR, CURRENT, JSON, strict=True):
            packet = actor(9, title.encode())
            output = check(i, name+'-encode', packet, response(0, 0, value),
                           'positive', name+'-encode', True)
            actual = parsed(p, name, output[128:], obj)
            selected(i, k, name, actual, obj)
    for i in IDS:
        if i in STREAM:
            raw = actor(4, data=b'{"a":0}') if i in ACTOR else request(1, 0, [1, 7, 0, 64, 64], b'{"a":0}')
            check(i, 'short', raw[:-1], BAD, 'reject', 'short', True)
        else:
            opts = field(json.dumps(OPTIONS, separators=(',', ':')))
            body = field('{}')+opts
            raw = b'HBURV001'+q(4, 2, len(opts)//4, 16, 16, 16, len(body))+body
            check(i, 'short', raw[:-1], BAD, 'reject')

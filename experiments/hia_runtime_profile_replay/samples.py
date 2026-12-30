"""Generate related pure conversion fixtures and exact independent byte oracles."""
import base64
import binascii
from hashlib import sha256
import json
import struct

ABI = {'f0': ['readbuf', 'mutbuf', 'mutbuf', 'u32']}
PAIRS = ((281, 752), (322, 465), (590, 779), (733, 756))
TYPED = (263, 265, 279, 281, 348, 350, 361, 408, 594, 596, 609, 620, 752)
IDS = tuple(sorted(set(TYPED) | {i for pair in PAIRS for i in pair}))
OUT, BAD = 8192, 0xffffffff
WORK = {i: 262144 if i in TYPED else 32768 for i in IDS}
CODES = {5: 'Input/output error', 11: 'Resource temporarily unavailable',
         12: 'Cannot allocate memory', 22: 'Invalid argument', 32: 'Broken pipe',
         33: 'Numerical argument out of domain', 34: 'Numerical result out of range',
         36: 'File name too long', 77: 'File descriptor in bad state',
         4095: 'Unknown error 4095'}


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


def codec(encoded):
    try:
        raw = base64.b64decode(encoded, validate=True)
    except binascii.Error as e:
        why = str(e).encode()
        return b'HBRDS001'+q(3, 0, 15, 0, len(why), 0, len(why))+why
    return b'HBRDS001'+q(0, 0, 0, 0, 0, 0, len(raw))+raw


def variants():
    for j, word in enumerate(('tile', '矩阵', 'αβ', '🙂', 'tab\trow')):
        title = '/fixture/'+word+str(11*j+7)
        text = word+'\n'+str(13**(j+1))+'"\t'
        data = bytes((j*19+k*23) % 256 for k in range((1, 2, 9, 31, 65)[j]))
        yield j, title, text, data


def exercise(check):
    sent = {}

    def send(i, label, raw, expected, result=None, role='positive'):
        sent[i] = raw
        return check(i, label, raw, len(expected) if result is None else result, expected, role)

    def typed(i, tag, response, mode, obj, size, fields, body, status=None):
        data = wire(obj)
        prefix = q(mode, len(data), 0) if i == 361 else q(len(data), mode)
        return send(i, label, tag+prefix+data, header(response, size, fields)+body,
                    size if status is None else status)

    def decode(i, name, data, role='positive'):
        return send(i, name, b'HRCODEC1'+q(4, 0)+data, codec(data), role=role)[64:]

    for j, title, text, data in variants():
        label = 'generated-'+str(j)
        secondary = f'/fixture/other-{j}'
        # These are field values for a data parser only. No external use.
        local = 'sample-'+str(j)
        h, p, z = local.encode(), title.encode(), text.encode()
        encoded = base64.b64encode(data)
        version = ('v-'+str(7*j+1)).encode()

        typed(361, b'HFPPRQ02', b'HFPPRR02', 1, dict(path=title),
              64, {16: 1, 24: len(p)}, p)
        typed(609, b'HVPRQ002', b'HVPRR002', 0, dict(path=title),
              96, {24: len(p)}, p)
        typed(620, b'HWDPRQ02', b'HWDPRR02', 0, dict(path=title),
              64, {16: 32+len(p), 32: 1, 48: len(p)}, p, 32)
        typed(594, b'HTEPRQ02', b'HTEPRR02', 0, dict(command='create', path=title),
              128, {16: 1, 24: len(p)}, p)
        fingerprint = sha256(z).hexdigest()
        typed(596, b'HTPPRQ01', b'HTPPRR01', 0,
              dict(path=title, mode='create', content=text, expected_sha256=fingerprint),
              128, {16: 1, 24: len(p), 32: len(z), 40: 64}, p+z+fingerprint.encode())

        actions = [dict(start='1:ab', end=None, content=text, operation='insert')]
        obj = dict(operations=actions, path=title)
        original = json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()
        unit = typed(263, b'HBPRQ002', b'HBPRR002', 0, obj, 64,
                     {16: len(p), 24: len(original), 32: len(actions)}, p+original)
        grouped = typed(265, b'HBPRQ002', b'HBAPRR01', 0, obj, 128,
                        {16: 1, 24: len(p), 32: 1, 40: len(unit)}, p+unit)
        need(grouped[128+len(p):] == unit, label)

        first, second = str(17*j+9), str(3*j+1)
        endpoints = [b'HIAEP002'+q(2, len(x), 0)+x.encode() for x in (first, second)]
        obj = dict(from_path=title, from_start=first, append_path=secondary, append_line=second)
        typed(348, b'HEXPRQ01', b'HEXPRR01', 0, obj, 128,
              {16: 1, 24: len(p), 40: len(secondary), 48: len(endpoints[0]), 64: len(endpoints[1])},
              p+secondary.encode()+b''.join(endpoints))

        paths = [title]+[f'/fixture/p{x}' for x in range(j+1)]
        packed = b''.join(q(len(b))+b for b in map(str.encode, paths))
        typed(408, b'HMRPQ001', b'HMRPR001', 1, dict(host=local, paths=paths),
              256, {16: 1, 48: len(paths), 56: len(h), 64: len(packed)}, h+packed)
        for i, mode in ((350, 1), (279, 2)):
            typed(i, b'HBPRQ001', b'HBPRR001', mode, dict(host=local, path=title),
                  256, {16: mode, 88: len(h), 96: len(p)}, h+p)
        for i, decoder in ((281, 733), (752, 756)):
            frame = typed(i, b'HBPRQ001', b'HBPRR001', 3,
                          dict(host=local, path=title, data_base64=encoded.decode(),
                               expected_version=version.decode()), 256,
                          {16: 3, 88: len(h), 96: len(p), 104: len(encoded), 112: len(version)},
                          h+p+encoded+version)
            actual = frame[256+len(h)+len(p):-len(version)]
            need(decode(decoder, label, actual) == data, ('round trip', decoder, j))

    for i in (733, 756):
        for n in (3, 4, 5, 63, 64, 127, 256):
            data = bytes(range(n))
            need(decode(i, 'tail-'+str(n), base64.b64encode(data)) == data, n)
        for j, data in enumerate((b'YQ=', b'A', b'***?')):
            decode(i, 'bad-'+str(j), data, 'reject')
    for i in (590, 779):
        for n in (*range(2, 17), 31, 32, 65, 65535, 65536, 8388607, 8388608, 8388609):
            send(i, 'bytes-'+str(n), b'HRTEXT01'+q(1, n, 0, 0, 0, 0, 0), q((2*n+6)//7))
    for i in (322, 465):
        for n, desc in CODES.items():
            msg = f'{desc} (os error {n})'.encode()
            send(i, 'number-'+str(n), b'HMDERQ01'+q(n), b'HMDERR01'+q(n, len(msg))+msg)

    for i in IDS:
        # Mode 4 base64 has no body length; cut inside the header.
        short = sent[i][:23] if i in (733, 756) else sent[i][:-1]
        send(i, 'short', short, b'', BAD, 'reject')

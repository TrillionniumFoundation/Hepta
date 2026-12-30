"""Pinned in-memory conversions and independent byte oracles. No actual I/O."""
import base64
import binascii
import json
import operator
from struct import pack, unpack

IDS = (690, 691, 694, 695, 700, 704, 709)
SUPPORT = (686, 687)
ABI = {'f0': ['readbuf', 'mutbuf', 'mutbuf', 'u32']}
OUT, BAD = 2048, 0xffffffff
WORK = {686: 2048, 687: 65536, 690: 24576, 691: 65536, 694: 32,
        695: 32768, 700: 32768, 704: 24576, 709: 32}
DATA = (b'a', b'ab', b'abc', b'\0\xff\x01\x80', '青🙂\n'.encode(),
        b'{"x":-2}', *(bytes((j * 29 + 17) % 256 for j in range(n))
                        for n in (7, 15, 16, 17, 63, 64, 65, 127)))
VALUES = (0, 1, -6, 2**53+1, -(2**63)-6, -(2**63)-5, -(2**63),
          2**63-6, 2**63-1, 2**63, 2**80, True, False, None,
          1.25, -0.0, '', '青\n🙂', 'a"\\\x00/\t', [], [1, '青', True, None],
          {}, {'z': 1, '开': 2})
B64_INVALID = ('YQ=', 'A', '!?AA', '数值', True, None, 12)
U64 = 2**64


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def frame(tag, *words):
    need(len(tag) == 8, tag)
    return tag + pack('<'+'Q'*len(words), *words)


def wide(s):
    return s.encode('utf-32le')


def kind(x):
    return {type(None): 0, bool: 2 if x else 1, int: 3, float: 4,
            str: 5, list: 6, dict: 7}[type(x)]


def typed(x, text):
    k = kind(x)
    bits = unpack('<Q', pack('<d', x))[0] if k == 4 else 0
    s = str(x) if k == 3 else x if k == 5 else text if k >= 6 else ''
    encoding = 2 if k == 3 else int(k >= 5)
    blob = s.encode('ascii') if k == 3 else wide(s)
    return frame(b'HPYJSR01', 0, k, int(bool(x)), bits, len(s), encoding, len(blob)) + blob


def parse(check, label, data, x):
    # Read already checked bytes rather than manufacturing downstream input.
    text = data.decode()
    need(json.loads(text) == x and type(json.loads(text)) == type(x), label)
    expected = frame(b'HPYDER01', 0, 1, len(text), 0, 0, 0, 4*len(text)) + wide(text)
    decoded = check(686, label, data, expected, 'dependency')
    packet = frame(b'HPYJSQ01', 1, len(text), 0, 1024, 1024, 0, len(decoded)-64)
    return check(687, label, packet+decoded[64:], typed(x, text), 'dependency')


def intermediate(x, original):
    if isinstance(x, str):
        # This IR spells every C0 control using six characters.
        s = ''.join(f'\\u{ord(ch):04x}' if ord(ch) < 32 else
                    '\\'+ch if ch in '"\\' else ch for ch in x)
        return '"'+s+'"'
    if isinstance(x, (dict, list)):
        return original
    return json.dumps(x)


def finalize(check, label, raw, x, original):
    text = intermediate(x, original)
    answer = frame(b'HINIR001', 0, len(text), 0, 0, 0, 0, 4*len(text)) + wide(text)
    ir = check(704, label, raw, answer)
    packet = frame(b'HINFJQ01', 1, len(text), 0, len(text), 0, 0, len(ir)-64)
    result = json.dumps(x).encode('ascii')
    expected = frame(b'HPYJSR01', 1, kind(x), int(bool(x)), 0, len(result), 2, len(result))
    return check(691, label, packet+ir[64:], expected+result)[64:]


def diagnostic(err):
    return f'{type(err).__name__}: {err}'.encode()


def decode_oracle(value):
    try:
        data = base64.b64decode(value, validate=True)
        failed = 0
    except (ValueError, TypeError, binascii.Error) as err:
        data, failed = diagnostic(err), 1
    return frame(b'HIB64R01', failed, 1, len(data), 0, 0, 0, len(data)) + data


def offset(i, x, raw, delta=0):
    # Integer conversion only. Never use the computed offset to access anything.
    add = i == 709
    need(add or i == 694 and not delta, i)
    packet = frame(b'HINWOQ01' if add else b'HINPOQ01', 1, delta, len(raw),
                   0, 0, 0, len(raw)) + raw
    try:
        value = operator.index(x + delta if add else x)
        if not -(2**63) <= value < 2**63:
            raise OverflowError('Python int too large to convert to C long')
        data = b''
    except (TypeError, OverflowError) as err:
        value, data = 0, diagnostic(err)
    answer = frame(b'HINWOR01' if add else b'HINPOR01', int(bool(data)), value % U64,
                   0, 0, 0, 0, len(data)) + data
    return packet, answer, 'reject' if data else 'positive'


def prepare(data):
    return frame(b'HINPVQ01', 1, 0, 0, 0, 0, 0, len(data)) + data


def describe(title, pos, data):
    # Only a JSON serialization fixture. The label is inert UTF-8 data.
    fields = (title.encode(), b'', b'', data or b'')
    body = b''.join(fields)
    packet = frame(b'HINDSQ01', 1, pos, 0, 4 if data else 0,
                   *map(len, fields), 0, 0, len(body)) + body
    obj = dict(data_base64=None if data is None else data.decode('ascii'),
               expected_sha256=None, expected_version=None, offset=pos,
               path=title, preserve_special_bits=False)
    text = json.dumps(obj, sort_keys=True).encode('ascii')
    expected = frame(b'HINDSR01', 0, 0, 2, 0, 0, 0, len(text)) + text
    return packet, expected, obj


def exercise(check):
    for j, data in enumerate(DATA):
        label = f'bytes-{j}'
        encoded = base64.b64encode(data)
        body = json.dumps(encoded.decode()).encode()
        expected = frame(b'HINPVR01', 0, 1, len(body), 0, 0, 0, len(body)) + body
        actual = check(695, label, prepare(data), expected)[64:]
        raw = parse(check, label, actual, encoded.decode())
        answer = decode_oracle(encoded.decode())
        restored = check(690, label, raw, answer)[64:]
        need(restored == data, ('base64 round trip', label))

        title = ('sample', '数值', 'line\n"一"', '🙂')[j % 4]
        packet, expected, obj = describe(title, j*31, raw[64:].decode('utf-32le').encode('ascii'))
        name = f'object-{j}'
        text = check(700, name, packet, expected)[64:]
        raw = parse(check, name, text, obj)
        result = finalize(check, name, raw, obj, text.decode('ascii'))
        need(result == text, ('JSON round trip', name))
        need(base64.b64decode(json.loads(result)['data_base64'], validate=True) == data, name)
    packet, expected, _ = describe('sample', 0, None)
    check(700, 'absent', packet, expected)

    for j, x in enumerate(VALUES):
        label = f'value-{j}'
        data = json.dumps(x, ensure_ascii=False).encode()
        raw = parse(check, label, data, x)
        finalize(check, label, raw, x, data.decode())
        for i, delta in ((694, 0), (709, 5)):
            check(i, label, *offset(i, x, raw, delta))
    for j, x in enumerate(B64_INVALID):
        name = f'base64-{j}'
        raw = parse(check, name, json.dumps(x).encode(), x)
        check(690, name, raw, decode_oracle(x), 'reject')

    # Distinguish truncated packets (u32 sentinel) from diagnostics with payloads.
    atom = typed('YQ==', '"YQ=="')
    examples = {690: atom, 691: frame(b'HINFJQ01', 1, 4, 0, 4, 0, 0, 16)+wide('true'),
                694: offset(694, 23, typed(23, '23'))[0], 695: prepare(b'abc'),
                700: describe('sample', 13, b'YQ==')[0], 704: atom,
                709: offset(709, 23, typed(23, '23'), 1)[0]}
    for i in IDS:
        check(i, 'truncated', examples[i][:-1], BAD, 'reject')
    check(691, 'trailing-comma', frame(b'HINFJQ01', 1, 4, 0, 4, 0, 0, 16)+wide('[1,]'),
          BAD, 'reject')

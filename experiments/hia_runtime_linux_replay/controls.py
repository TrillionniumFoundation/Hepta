"""Controls for an empty-object grammar and two empty-input literal writers."""
import json
from catalog import digest, need
from key_table import q


def profile_packet(label, raw):
    body = raw.encode()
    data = bytearray(b'HWPPQ001' + q(len(body), 1) + body)
    for key, offset in (('wrong-tag', 0), ('wrong-length', 8), ('wrong-version', 16)):
        if label == key:
            data[offset] += 1
    return bytes(data)


def diagnostics(check):
    def sample(label, raw, status=None, cap=512, width=66048, required=0):
        packet = profile_packet(label, raw)
        result = 256 if status is not None else (0xfffffffe if cap < 256 else 0xffffffff)
        n, output, _ = check(615, label, 'empty-object' if status is not None else 'reject',
                             packet, cap, bytes(width), 90)
        want = bytearray([90]) * cap
        if status is not None:
            error = b''
            if status == 1:
                key = next(iter(json.loads(raw)))
                error = ('unknown field '+chr(96)+key+chr(96)+', there are no fields').encode()
            want[:256] = bytes(256)
            want[:24] = b'HWPPR001'+q(status, 1)
            want[72:88] = q(len(error), required)
            want[256:256+len(error)] = error
        need(n == result and output == want, ('parameter diagnostic', label))

    sample('canonical', '{}', 0)
    sample('exact-header', '{}', 0, 256)
    sample('extra-work', '{}', 0, width=73728)
    for label, raw in (
            ('one', '{"color":0}'), ('same-key', '{"color":[false,true,null]}'),
            ('order-a', '{"b":42,"a":-1}'), ('order-b', '{"a":-1,"b":42}'),
            ('empty-key', '{"":0}'), ('number-key', '{"123":true}'),
            ('escaped-key', r'{"\u0061":0}'), ('control-key', r'{"\n\t":0}'),
            ('zero-key', r'{"\u0000":0}'), ('literal-key', '{"颜色":null}'),
            ('escaped-unicode', r'{"\u989c\u8272":null}'), ('surrogates', r'{"\ud83d\ude03":0}'),
            ('quote', r'{"\"":{}}')):
        sample(label, raw, 1)
    data = '{"x":1}'
    sample('exact-diagnostic', data, 1, 294)
    sample('short-diagnostic', data, 3, 293, required=294)
    sample('short-work', data, 2, width=66047, required=66048)
    long = '{"color":"' + 'x'*512 + '"}'
    extent = 65536 + len(profile_packet('', long))
    sample('long-short-work', long, 2, width=extent-1, required=extent)
    sample('long-exact-work', long, 1, width=extent)
    sample('short-header', '{}', cap=255)
    for part in ('tag', 'length', 'version'):
        sample('wrong-'+part, '{}')
    for label, raw in (('between', '{ }'), ('prefix', ' {}'), ('suffix', '{} '),
                       ('separator', '{"x": 0}'), ('missing', '{"x":}'), ('array', '[]')):
        sample(label, raw)


def prefixes(check, refs):
    for ref in refs:
        i, size = ref['index'], ref['size']
        fixed = None
        for label, data, cap, status in (
                ('exact', b'', size, size), ('spare', b'', size+17, size),
                ('short', b'', size-1, 0xfffffffe), ('byte', b'X', size, 0xffffffff),
                ('braces', b'{}', size+17, 0xffffffff), ('both', b'X', 1, 0xffffffff)):
            before = bytes([60])*4096
            n, out, work = check(i, label, 'literal' if status == size else 'reject',
                                 data, cap, before, 90)
            need(n == status and work == before, ('prefix', i, label))
            if status == size:
                data = bytes(out[:size])
                need(digest(data) == ref['digest'] and (fixed is None or fixed == data), 'body')
                fixed = data
                out = out[size:]
            need(out == bytes([90])*len(out), ('unchanged', i, label))

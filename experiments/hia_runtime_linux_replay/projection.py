"""Two projections of the same text, using only synthetic strings."""
import json
from catalog import digest, need
from key_table import q

EXTENT = 96 << 20


def encode(obj, sort=False):
    return json.dumps(obj, sort_keys=sort, separators=(',', ':'), ensure_ascii=False).encode()


def segments(magic, size, fields, pieces):
    frame = bytearray(size)
    frame[:8+len(fields)] = magic + fields
    for offset, value in pieces:
        if value is not None:
            frame[offset:offset+16] = q(len(frame), len(value))
            frame.extend(value)
    return frame


def frames(document):
    ident, p = document['id'], document['params']
    text = type(ident) is str
    meta = int('_meta' in p)
    name = p['name'].encode()
    metadata = encode(p.get('_meta', {}), True)
    args = encode(p['arguments'], True) if 'arguments' in p else None
    params = encode(p, True)
    message = segments(b'HRCJR001', 256, q(1, 14, 3, meta, 2 if text else 1, 0 if text else ident),
                       [(64, b'tools/call'), (80, encode(ident)), (96, metadata),
                        (176, params), (192, name), (208, args)])
    # Outer request fields are ordered by the wire contract. Inside the
    # arguments object, canonical order is lexical in the fixed fixtures.
    value = b'{"name":' + encode(p['name']) + (b',"arguments":'+args if args else b'') + b'}'
    request = segments(b'HRQPO001', 160, q(1, meta + 2*int(args is not None), 1),
                       [(64, value), (80, name), (96, args), (112, metadata)])
    request[32:40] = q(len(request))
    return message, request, params


def response(raw, obj, mode):
    def span(member):
        if member not in obj['params']:
            return 0, 0
        key = json.dumps(member)
        need(raw.count(key) == 1, 'unique object member')
        start = raw.index('{', raw.index(':', raw.index(key)+len(key))+1)
        value, end = json.JSONDecoder().raw_decode(raw, start)
        need(value == obj['params'][member], 'source span')
        return 32 + len(raw[:start].encode()), len(raw[start:end].encode())

    args, meta = span('arguments'), span('_meta')
    ident = str(obj['id']).encode()
    name = obj['params']['name'].encode()
    record = b'HRJPRR02' + q(0, 4, 0, mode, 3 if type(obj['id']) is int else 4,
                             len(ident), len(name), 0, 5, 7 if args[1] else 0,
                             *args, *meta, 0, 0, 1, len(raw.encode()), 0, 0, 0, 0, 0)
    need(len(record) == 192, 'record header')
    return record + ident + name


def direct(mode, body):
    return b'HRJPRQ02' + q(mode, len(body), 0) + body


def exercise(check, fixtures, agreements):
    def call(i, label, kind, packet, size=1024, space=EXTENT):
        return check(i, label, kind, packet, size, bytes(space))

    need(len(fixtures) == len(agreements) == 12, 'examples')
    for seq, item in enumerate(fixtures):
        label, raw, mode = item['label'], item['raw'], item['mode']
        document = json.loads(raw)
        body = raw.encode()
        src = 536 + seq % 2
        record = response(raw, document, mode)
        need(agreements[seq] == dict(label=label, source=src, mode=mode, raw=digest(body),
                                    bytes=len(record), record=digest(record)), 'reference')
        first, second, params = frames(document)
        packet = direct(mode, body)
        n, parsed, _ = call(529, label, 'direct', packet, 8192, 16384)
        need(n == 192 and parsed[:len(record)] == record, ('direct', label))
        wire = b'HRCJQ001' + q(1, len(body)) + body
        n, out, _ = call(src, label, 'message', wire, 1024, 65536)
        need(n == len(first) and out == first.ljust(1024, b'\0'), ('message', label))
        message = bytes(out[:n])
        n, out, state = call(539, label, 'request', message)
        need(n == len(second) and out == second.ljust(1024, b'\0')
             and state[65536:65536+len(params)] == params, ('request', label))
        del state
        request = bytes(out[:n])
        mixed = b'HRQFB001' + q(mode, len(body), len(message), len(request)) + body + message + request
        n, out, state = call(535, label, 'project', mixed)
        need(n == 192 and out == record.ljust(1024, b'\0')
             and state[33554432:33554432+len(mixed)] == mixed
             and out[:len(record)] == parsed[:len(record)], ('project', label))
        del state
        if not seq:
            for cap, width, kind, target in ((8192, 16383, 1, 16384), (6319, 16384, 2, 6320)):
                n, out, _ = call(529, 'grow-'+str(kind), 'resize', packet, cap, width)
                need(n == 0xffffffd0 and out == b'HGRWS002'+q(kind, target, 0)+bytes(cap-32), kind)
            for key, data, cap, status in (
                    ('exact', mixed, len(record), 192),
                    ('short', mixed, len(record)-1, 0xfffffffe),
                    ('truncated', mixed[:-1], 1024, 0xffffffff)):
                n, out, state = call(535, key, 'capacity' if key == 'exact' else 'reject', data, cap)
                need(n == status and out == (record if key == 'exact' else bytes(cap)), key)
                del state
    for data, code, flag in (('{', 1, 1), ('{}', 0, 2), ('[]', 0, 2)):
        n, out, _ = call(529, 'error-'+data, 'diagnostic', direct(0, data.encode()), 8192, 16384)
        header = bytearray(b'HRJPRR02'+q(code, 0, flag)+bytes(160))
        if not code:
            header[144:152] = q(len(data))
        need(n == 192 and out[:192] == header, 'diagnostic')
    for key, mode, cap, expected in (('mode', 3, 8192, 0xffffffff), ('header', 0, 31, 0xfffffffe)):
        n, out, _ = call(529, key, 'reject', direct(mode, b'{}'), cap, 16384)
        need(n == expected and not any(out), key)

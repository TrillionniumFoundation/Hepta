"""Offline, synthetic records. No peer, transports, resource lookups or tool execution."""
from struct import pack
import json

M = 1 << 20
IDS = (513, 538)
SUPPORT = (533, 537, 545)
ALL = tuple(sorted(IDS+SUPPORT))
STATE = {513: 192*M, 538: 208*M, 533: 262144, 537: 262144, 545: 2*M}
OUTPUT = {513: 4096, 538: 16384, 533: 65536, 537: 65536, 545: 4096}
BAD = 0xffffffff
NEXT = 0xfffffff0


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def q(*fields):
    return pack('<'+'Q'*len(fields), *fields)


def js(value, sort=True):
    return json.dumps(value, sort_keys=sort, ensure_ascii=False, separators=(',', ':')).encode()


def at(work, pos, data):
    need(bytes(work[pos:pos+len(data)]) == data, ('frame content', pos))


def take(work, desc, start, data, target, capacity):
    need(0 < len(data) <= capacity and target+capacity <= len(work), 'span')
    at(work, 256, desc)
    at(work, start, data)
    return bytes(work[start:start+len(data)])


def projection(check, mode, kind, key, text, canonical=True):
    label = f'project-{mode}-{kind}' + ('' if canonical else '-order')
    obj = {'content': [{'type': 'text', 'text': text}]} if kind == 1 else {'code': 3, 'message': text}
    data = js(obj, sort=canonical)
    values = b'X', key.encode(), b'tile', data
    frame = b'HRPRQ001'+q(mode, kind, *map(len, values), 0, 0, 0, 0, 0)+b''.join(values)
    _, work = check(513, label+'-start', frame, None, NEXT, b'', 'handoff')
    at(work, 0, b'HRPRW001'+q(1, 1, len(frame), OUTPUT[513], STATE[513], len(frame)-len(data), len(data)))
    at(work, 4096, frame)
    parser = b'HSJVAL01'+q(1, len(data))+data
    src, dst, cap = 16785408, 33570816, 64*M
    header = b'HRPRA001'+q(1, 1, 0, src, len(parser), dst, cap, 0, 0, 0, 0)
    packet = take(work, header, src, parser, dst, cap)
    normalized, _ = check(545, label, packet, None, len(js(obj)), js(obj), 'dependency')
    work[dst:dst+len(normalized)] = normalized
    work[320:336] = q(1, len(normalized))
    if not canonical:
        need(data != normalized, 'key order')
        check(513, label+'-end', frame, work, BAD, b'', 'reject')
        return
    result = dict(obj)
    if mode == 1:
        attrs = dict(automatic_retry=False, delivery_proven=False, request_id=key)
        result['_meta' if kind == 1 else 'data'] = {'io.hepta.runtime/request-v8': attrs}
    rendered = js(result)
    body = b'HRPRS001'+q(kind, len(rendered), 0, 0, kind, 0, 0)+rendered
    out, end = check(513, label+'-end', frame, work, len(body), body, 'positive')
    need(json.loads(out[64:]) == result, 'projected text')
    at(end, 8, q(0))


def dialogue(check, base, version, label, number, answer_id):
    # One in-memory record stream through the same three frozen modules.
    client = base.wire(dict(name=label, version='1'))
    messages = [('initialize', number), ('notifications/initialized', None), ('ping', answer_id)]
    context = None
    for index, (name, key) in enumerate(messages):
        case = f'{version}-{index}'
        first, parsed = base.message(name, key, version, label)
        wire = first[24:]
        frame = b'HRJPRQ02'+q(1, len(wire), 0)+wire
        _, work = check(538, case+'-first', frame, None, NEXT, b'', 'handoff')
        at(work, 0, b'HRQPCS01'+q(1, 1, len(frame), 1, len(wire)))
        at(work, 4096, frame)
        desc = b'HRQPCA01'+q(1, 0, 0, 20*M, len(first), 40*M, 64*M, 0, 0, 0, 0, 0, 0)
        packet = take(work, desc, 20*M, first, 40*M, 64*M)
        actual, _ = check(537, case, packet, None, len(parsed), parsed, 'dependency')
        work[40*M:40*M+len(actual)] = actual
        work[320:368] = q(1, len(actual), 0, 0, len(actual), 0)

        _, work = check(538, case+'-second', frame, work, NEXT, b'', 'handoff')
        second = b'HRCNQ001'+q(1, len(parsed))+parsed
        desc = b'HRQPCA01'+q(2, 4, 0, 104*M, len(second), 168*M, 32*M, 0, 0, 0, 0, 0, 0)
        packet = take(work, desc, 104*M, second, 168*M, 32*M)
        if index == 0:
            answer = base.reply(key, base.descriptor(version, '3.9.0'))
            response = base.indexed(b'HRCNS001', {8: 1, 56: 3}, [(64, answer)])
        else:
            fields = {8: 3 if key is None else 2, 40: int(key is not None), 48: 1, 56: 3}
            items = [(80, parsed), (96, b'{}'), (112, version.encode()),
                     (128, client), (144, version.encode())]
            response = base.indexed(b'HRCNS001', fields, items)
        reply, context = check(533, case, packet, context, len(response), response, 'dependency')
        work[168*M:168*M+len(reply)] = reply
        work[320:368] = q(2, len(reply), 0, 0, len(reply), 0)

        if index == 0:
            unit = js(key)
            head = b'HRJPRR02'+q(1, 1, 0, 1, 3, len(unit), 2, 10, 0, 0, 0, 0, 0, 0, 192+len(unit), 2, 0)
            expected = (head+b'HRCNIN01').ljust(192, b'\0')+unit+b'{}'+version.encode()
        else:
            body = b'' if key is None else base.reply(key, {})
            head = b'HRJPRR02'+q(0, 6, 0, 1, 0, len(body))
            expected = (head.ljust(144, b'\0')+b'HRCNDI01').ljust(192, b'\0')+body
        role = 'positive' if index == 2 else 'control'
        data, state = check(538, case+'-end', frame, work, 192, expected, role)
        at(state, 8, q(0))
        if index == 2:
            need(json.loads(data[192:]) == {'jsonrpc': '2.0', 'id': key, 'result': {}}, 'reply')


def exercise(check, base):
    for mode, key in [(1, '色'), (2, 'label-4')]:
        for kind, text in [(1, '雪'), (2, 'blue')]:
            projection(check, mode, kind, key, text)
    projection(check, 1, 1, 'tile', 'green', canonical=False)
    check(513, 'short', b'HRPRQ001', None, BAD, b'', 'reject')
    dialogue(check, base, '2025-03-26', '雪', 7, 9)
    dialogue(check, base, '2025-11-25', 'ocean', 19, 'label-2')
    check(538, 'short', b'HRJPRQ02', None, BAD, b'', 'reject')

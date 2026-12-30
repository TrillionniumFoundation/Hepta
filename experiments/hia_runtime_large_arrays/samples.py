"""Independent byte layouts for three fixed plain Runtime encoders."""
from struct import pack
import json

IDS = (539, 602, 770)
M = 1 << 20
OUT, STATE = 1024, 96*M
BAD, SMALL = 0xffffffff, 0xfffffffe


def q(*values):
    return pack('<'+'Q'*len(values), *values)


def js(data):
    return json.dumps(data, ensure_ascii=False, separators=(',', ':')).encode('utf-8')


def target(mode, target, arguments=None):
    key = 'name' if mode == 1 else 'uri'
    record = {key: target}
    if arguments is not None:
        record['arguments'] = arguments
    data = js(dict(reversed(record.items())))
    packet = b'HRQPR001'+q(mode, len(data))+data
    fields = [js(record), target.encode()]
    if arguments is not None:
        fields.append(js(arguments))
    body, locations = b'', []
    for field in fields:
        locations += [160+len(body), len(field)]
        body += field
    flags = 2 if arguments is not None else 0
    head = b'HRQPO001'+q(mode, flags, 0, 160+len(body), 0, 0, 0, *locations)
    return packet, head.ljust(160, b'\0')+body


def typed(mode, record):
    data = js(dict(reversed(record.items())))
    return b'HRTYP001'+q(mode, len(data))+data, js(record)


def catalog(mode, key, descriptor):
    data = js({key: [dict(reversed(descriptor.items()))]})
    body = js({key: [descriptor]})
    return b'HRRSP001'+q(mode, len(data))+data, b'HRRPO001'+q(mode, 0, 64, len(body), 0, 0, 0)+body


def corpus():
    yield 539, 'ascii', target(1, 'blue')
    yield 539, 'escaped', target(1, 'a\nb')
    yield 539, 'integer', target(1, '图', {'n': 17})
    yield 539, 'paired', target(1, '蓝', {'z': 2, 'a': '雪'})
    yield 539, 'label', target(2, 'blue')
    yield 539, 'unicode', target(2, '青色')

    yield 602, 'text', typed(1, {'content': [{'type': 'text', 'text': 'blue'}]})
    yield 602, 'flags', typed(1, {'content': [{'type': 'text', 'text': '雪'}], 'isError': False})
    yield 602, 'nested', typed(1, {'content': [{'type': 'text', 'text': 'te\\st'}],
                                  'structuredContent': {'n': 1}})
    yield 602, 'error', typed(2, {'code': -32602, 'message': '雪'})
    yield 602, 'details', typed(2, {'code': 3, 'message': 'bad', 'data': {'x': [2, 4]}})

    yield 770, 'list', catalog(4, 'tools', {'name': 'tile', 'inputSchema': {'type': 'object'}})
    yield 770, 'prompt', catalog(5, 'prompts', {'name': 'ice'})
    yield 770, 'descriptor', catalog(6, 'resources', {'uri': 'sample', 'name': 'text'})
    yield 770, 'template', catalog(7, 'resourceTemplates', {'uriTemplate': 'color-{x}', 'name': 'blue'})


def exercise(check):
    first = {}
    for i, label, (raw, expected) in corpus():
        first.setdefault(i, raw)
        check(i, label, raw, STATE, len(expected), expected, 'positive')
    for i, data in first.items():
        check(i, 'truncated', data[:-1], STATE, BAD, b'', 'reject')
        check(i, 'short-work', data, STATE-1, SMALL, b'', 'reject')

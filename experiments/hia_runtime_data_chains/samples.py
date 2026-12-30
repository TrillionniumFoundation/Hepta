"""Pinned JSON and binary-plan in-memory oracles. No service or resource operations."""
import base64
import json
from struct import pack, pack_into

ABI = {'f0': ['readbuf', 'mutbuf', 'mutbuf', 'u32']}
IDS = (274, 526, 527, 531, 533, 534, 751)
SUPPORT = (279, 281, 350, 536, 537)
ALL = tuple(sorted(IDS + SUPPORT))
STREAM = (531, 533)
OUT, BAD = 65536, 0xffffffff
WORK = {i: (65536 if i in (526, 527) else 262144) for i in ALL}
VERSIONS = ('2024-11-05', '2025-03-26', '2025-06-18', '2025-11-25')
CONNECTIONS = ((536, 531, '3.4.1'), (537, 533, '3.9.0'))
# Fixed server description copied as test data from this revision's own initialize reply.
DESCRIPTION = "Filesystem tools. File lines render as `N:hh|content`; `N:hh` is the line id edit tools target, and edit results are diffs with fresh ids, so edits chain without re-viewing files. Reuse returned content and ids; read complete relevant blocks, then act on them. Each response costs a round trip: first decide what you need next, then request every call that doesn't depend on another's result in that one response."


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def q(*values):
    return pack('<'+'Q'*len(values), *values)


def wire(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':')).encode()


def layout(tag, fields, size=256):
    buf = bytearray(size)
    buf[:8] = tag
    for offset, value in fields.items():
        need(offset % 8 == 0 and 8 <= offset < size, (tag, offset))
        pack_into('<Q', buf, offset, value)
    return bytes(buf)


def indexed(tag, fields, slices):
    body = bytearray()
    for offset, data in slices:
        if data:
            fields[offset], fields[offset+8] = 256+len(body), len(data)
            body.extend(data)
    return layout(tag, fields)+bytes(body)


def descriptor(version, revision, catalog=False):
    fields = dict(experimental={'claude/channel': {}}, resources=dict(subscribe=True), tools={})
    obj = dict(protocolVersion=version, capabilities=fields)
    if catalog:
        obj['instructions'] = DESCRIPTION
    obj['serverInfo'] = dict(name='rmcp', version=revision)
    if not catalog:
        obj['instructions'] = DESCRIPTION
    return obj


def reply(key, data):
    return wire(dict(jsonrpc='2.0', id=key, result=data))


def catalogs(check):
    expected = {}
    for i in (526, 527):
        for j, v in enumerate(VERSIONS):
            body = b',"result":'+wire(descriptor(v, '3.4.1', True))+b'}'
            want = b'HRCATR02'+q(0, len(body), 0)+body
            raw = b'HRMCD002'+q(2, 1+j)
            msg = check(i, 'version-'+str(j), raw, 32, want)[32:]
            parsed = json.loads(b'{"jsonrpc":"2.0","id":7'+msg)['result']
            need(parsed == expected.setdefault(v, parsed), (i, v))
        for j, message in enumerate(('Parse error', 'Invalid Request', 'Method not found', 'Invalid params')):
            body = b',"error":'+wire(dict(code=(-32700, -32600, -32601, -32602)[j],
                                           message=message))+b'}'
            raw = b'HRMCD002'+q(6, 1+j)
            check(i, 'diagnostic-'+str(j), raw, 32,
                  b'HRCATR02'+q(0, len(body), 0)+body, 'reject')
        check(i, 'short', raw[:23], BAD, b'', 'reject')
    return expected


def message(method, key, version, label):
    codes = {'ping': 1, 'initialize': 2, 'notifications/initialized': 103, 'tools/list': 15}
    fields = {8: 1 if key is not None else 2, 16: codes[method], 24: 3}
    doc = dict(jsonrpc='2.0')
    if key is not None:
        doc['id'] = key
        fields[40] = 1 if type(key) is int else 2
        fields[48] = key if type(key) is int else 0
    doc.update(method=method, params={})
    slices = [(64, method.encode()), (80, wire(key) if key is not None else b''), (96, b'{}')]
    if method == 'initialize':
        client = dict(name=label, version='1')
        doc['params'] = dict(protocolVersion=version, capabilities={}, clientInfo=client)
        canonical = dict(capabilities={}, clientInfo=client, protocolVersion=version)
        slices += [(128, version.encode()), (144, b'{}'), (160, wire(client)), (176, wire(canonical))]
    if method == 'tools/list':
        slices.append((176, b'{}'))
    raw = wire(doc)
    return b'HRCJQ001'+q(1, len(raw))+raw, indexed(b'HRCJR001', fields, slices)


def frames(check, catalog):
    last = None
    for parser, receiver, revision in CONNECTIONS:
        for j, version in enumerate(VERSIONS):
            stream = f'{receiver}-v{j}'
            label = ('unit', '数据', 'αβ', '🙂')[j]+str(receiver)
            number = 1000*receiver+j
            client = wire(dict(name=label, version='1'))
            sequence = [('initialize', number), ('notifications/initialized', None),
                        ('tools/list', number+27), ('ping', label)]
            for k, (method, key) in enumerate(sequence):
                case = stream+'-'+str(k)
                raw, want = message(method, key, version, label)
                packet = check(parser, case, raw, len(want), want, 'dependency')
                ask = b'HRCNQ001'+q(1, len(packet))+packet
                if not k:
                    obj = descriptor(version, revision)
                    answer = indexed(b'HRCNS001', {8: 1, 56: 3}, [(64, reply(key, obj))])
                    out = check(receiver, case, ask, len(answer), answer, 'positive', stream, True)
                    actual = json.loads(out[256:])['result']
                    reference = {**catalog[version], 'serverInfo': dict(name='rmcp', version=revision)}
                    need(actual == reference, ('initialize', case))
                    continue
                event = {8: 3 if key is None else 2, 40: int(key is not None), 48: 1, 56: 3}
                answer = indexed(b'HRCNS001', event, [(80, packet), (96, b'{}'), (112, version.encode()),
                                                     (128, client), (144, version.encode())])
                out = check(receiver, case, ask, len(answer), answer, 'handoff', stream)
                if key is not None:
                    expected = reply(key, {'tools': []} if method == 'tools/list' else {})
                    done = check(534, case, out, len(expected), expected)
                    need(json.loads(done)['id'] == key, case)
                    last = out
        check(receiver, 'short', ask[:-1], BAD, b'', 'reject', 'short', True)
    check(534, 'short', last[:255], BAD, b'', 'reject')


def plans(check):
    for j, leaf in enumerate(('item', '蓝-16', 'tile-🙂', 'end')):
        host = 'tile-'+str(j)
        root = '/group-'+str(j+7)
        path = root+'/'+leaf
        token = dict(data_base64=base64.b64encode(leaf.encode()).decode(),
                     expected_version='v-'+str(j))
        for i, mode in ((350, 1), (279, 2), (281, 3)):
            case = f'plan-{j}-{mode}'
            obj = dict(host=host, path=path)
            if mode == 3:
                obj.update(token)
            raw = wire(obj)
            data = b'HBPRQ001'+q(len(raw), mode)+raw
            parts = [x.encode() for x in obj.values()]
            fields = {16: mode, **{88+8*j: len(x) for j, x in enumerate(parts)}}
            expected = layout(b'HBPRR001', fields)+b''.join(parts)
            frame = check(i, case, data, 256, expected, 'dependency')
            # The last stage of the planner takes an already supplied root label.
            fixed = b'HRCFGM01'+q(0, 0, len(root.encode()))+root.encode()
            final = b'HBPLQ001'+q(2, 0, len(frame), len(fixed), 0)+frame+fixed
            detail = ({}, dict(expected_version=None, limit=32768, offset=None), token)[mode-1]
            projected = dict(**detail, op=('info', 'read', 'write')[mode-1], path=path, root=root)
            body = wire(projected)
            want = b'HBPLR001'+q(3, mode, 0, mode, int(mode == 3), 0, len(body))+body
            for target in (274, 751):
                output = check(target, case, final, len(want), want)
                need(json.loads(output[64:]) == projected, (target, case))
    for i in (274, 751):
        check(i, 'short', final[:-1], BAD, b'', 'reject')


def exercise(check):
    descriptors = catalogs(check)
    frames(check, descriptors)
    plans(check)

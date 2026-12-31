"""Two in-memory JSON-RPC catalog queries. No method or service is invoked."""
from catalog import need, digest, pin
from key_table import q
from projection import segments
import json

NAMES = ['effective_config', 'execution_shadow_admit', 'host_list']
INFO = '909f043f45f32824424a611d88c868f4ab8763e97f16a8719772cd65adb4a2a9'
DECL = '86bf8f0fd1761edf830bb04cfe0a6be58384dcd6e349ad14683044e92a3a358c'
WIDTH = 256 << 20
BAD, SMALL = 0xffffffff, 0xfffffffe


def encode(obj, ordered=False):
    return json.dumps(obj, ensure_ascii=False, sort_keys=ordered, separators=(',', ':')).encode()


def references(runtime):
    meta = json.loads(pin(runtime/'hia/native/runtime_server_info.json', INFO))
    path = runtime/'hia/authoring/public_extract/catalog_assets/actual/ordinary.typed.json'
    declared = json.loads(pin(path, DECL))['tools']
    by_name = {item['name']: item for item in declared}
    need(len(by_name) == len(declared) == 113, 'declaration count')
    tools = [by_name[name] for name in NAMES]
    for item in tools:
        need(item['inputSchema']['type'] == 'object' and item['title']
             and item['annotations']['readOnlyHint'] is True, 'tool metadata')
    return meta['initialize'], tools


def message(obj, kind):
    ident = obj.get('id')
    category = 2 if kind == 103 else 1
    tag = 0 if ident is None else 1 if type(ident) is int else 2
    head = q(category, kind, 3, 0, tag, ident if tag == 1 else 0)
    body = [(64, obj['method'].encode()), (80, encode(ident) if tag else None), (96, b'{}')]
    if kind == 2:
        p = obj['params']
        body.extend([(128, p['protocolVersion'].encode()), (144, encode(p['capabilities'])),
                     (160, encode(p['clientInfo'], True)), (176, encode(p, True))])
    elif kind in (8, 15):
        body.append((176, b'{}'))
    return bytes(segments(b'HRCJR001', 256, head, body))


def connection(obj, kind, version, client, info, parsed):
    if kind == 2:
        result = dict(protocolVersion=version, capabilities=info['capabilities'],
                      serverInfo=info['serverInfo'], instructions=info['instructions'])
        raw = encode(dict(jsonrpc='2.0', id=obj['id'], result=result))
        head = q(1, 0, 0, 0, 0, 0, 3)
        body = [(64, raw)]
    else:
        notice = kind == 103
        head = q(3 if notice else 2, 0, 0, 0, int(not notice), 1, 3)
        body = [(80, parsed), (96, b'{}'), (112, version.encode()),
                (128, encode(client, True)), (144, version.encode())]
    return bytes(segments(b'HRCNS001', 256, head, body))


def exercise(check, runtime, fixture, links):
    info, tools = references(runtime)
    observed = []
    for case in fixture:
        version = case['version']
        control = case['control']
        client = dict(name='ink', version='1')
        params = dict(protocolVersion=version, capabilities={}, clientInfo=client)
        events = [(2, dict(jsonrpc='2.0', id=3, method='initialize', params=params)),
                  (103, dict(jsonrpc='2.0', method='notifications/initialized')),
                  (15, dict(jsonrpc='2.0', id=case['key'], method='tools/list')),
                  (1 if control == 'ping' else 8, dict(jsonrpc='2.0', id=0, method=control))]
        state = bytes(65536)
        for seq, (kind, obj) in enumerate(events):
            label = f'{version}-{seq}'
            raw = encode(obj)
            packet = b'HRCJQ001'+q(1, len(raw))+raw
            ref = message(obj, kind)
            out, _ = check(case['index'], label, 'dependency', packet, 1024, bytes(65536), len(ref), ref)
            parsed = bytes(out[:len(ref)])
            expected = connection(obj, kind, version, client, info, parsed)
            inp = b'HRCNQ001'+q(1, len(parsed))+parsed
            out, state = check(531, label, 'dependency', inp, 1024, state, len(expected), expected)
            if seq < 2:
                continue
            envelope = bytes(out[:len(expected)])
            value = {15: {'tools': tools}, 1: {}, 8: {'resources': []}}[kind]
            reply = encode(dict(jsonrpc='2.0', id=obj['id'], result=value))
            role = 'positive' if kind == 15 else 'control'
            actual, _ = check(483, label, role, envelope, 4096, WIDTH, len(reply), reply)
            wire = bytes(actual[:len(reply)])
            doc = json.loads(wire)
            need(doc['id'] == obj['id'] and doc['result'] == value, 'typed result')
            observed.append(dict(label=label, method=obj['method'], input=digest(raw),
                                 message=digest(parsed), envelope=digest(envelope), response=digest(wire)))
            if kind == 15 and case['index'] == 536:
                check(483, 'workspace', 'reject', envelope, 4096, WIDTH-1, SMALL)
                check(483, 'width', 'reject', envelope, len(reply)-1, WIDTH, SMALL)
                check(483, 'truncated', 'reject', envelope[:511], 4096, WIDTH, BAD)
    need(observed == links, 'catalog links')

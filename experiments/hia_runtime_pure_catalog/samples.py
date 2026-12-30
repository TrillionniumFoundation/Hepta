"""Deterministic catalog rendering and two downstream memory readers."""
from base64 import b64decode, b64encode
from hashlib import sha256
from struct import pack
import json
import re

IDS = (100, 437, 441, 447, 769)
SUPPORT = (529,)
ALL = tuple(sorted(IDS + SUPPORT))
ABI = {'f0': ['readbuf', 'mutbuf', 'mutbuf', 'u32']}
OUT, BAD = 65536, 0xffffffff
WORK = {i: 65536 if i == 441 else 262144 for i in ALL}
CATALOG = '96718468897a64b9518bb886ce846f23319c9f446d4f87f97e67d57607abe771'
COMMON = 'describe artifact read context inspect candidate verify emit evaluate adopt rollback'.split()


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def q(*values):
    return pack('<'+'Q'*len(values), *values)


def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()


def envelope(data, coding, cursor):
    content = data.decode() if coding == 'utf8' else b64encode(data).decode('ascii')
    ref = dict(id='sample', sha256=sha256(data).hexdigest(), uri='hia://artifacts/sample')
    return dict(contract_version='hepta.hia.agent-native.v1', request_id='sample.1',
                status='completed', result=dict(artifact=ref, encoding=coding,
                                                content=content, next_cursor=cursor))


def valid(doc):
    # Only the completed branch of the frozen hia_read output schema.
    if not isinstance(doc, dict) or set(doc) != {'contract_version', 'request_id', 'status', 'result'}:
        return False
    if doc['contract_version'] != 'hepta.hia.agent-native.v1' or doc['status'] != 'completed':
        return False
    r = doc['result']
    if not isinstance(r, dict) or set(r) != {'artifact', 'encoding', 'content', 'next_cursor'}:
        return False
    if r['encoding'] not in ('utf8', 'base64') or not isinstance(r['content'], str) or len(r['content']) > 87384:
        return False
    a = r['artifact']
    if not isinstance(a, dict) or set(a) != {'id', 'sha256', 'uri'}:
        return False
    key = r'[A-Za-z0-9][A-Za-z0-9_.:/-]{0,191}'
    for value, pattern in ((doc['request_id'], key), (a['id'], key),
                           (a['sha256'], '[0-9a-f]{64}'),
                           (a['uri'], r'hia://artifacts/[A-Za-z0-9][A-Za-z0-9._~-]{0,191}')):
        if not isinstance(value, str) or not re.fullmatch(pattern, value):
            return False
    cur = r['next_cursor']
    return cur is None or isinstance(cur, str) and 1 <= len(cur) <= 512


def wire(obj):
    # The wire ABI observes field order.
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':')).encode()


def catalog(i, variant):
    names = COMMON + (['slot_status'] if i == 437 else [])
    tools = [dict(name='hia_'+x, description='label-'+x, inputSchema={},
                  outputSchema={}, annotations={}) for x in names]
    if variant == 1:
        tools[-1].update(description='图形 "x"\t🙂', inputSchema=dict(type='object'),
                         annotations=dict(readOnlyHint=True))
    elif variant == 2:
        tools[0].update(description='first\nline\\next', outputSchema=dict(type='object'))
        tools[len(tools)//2]['inputSchema'] = dict(type='object', properties={
            'tag': {'anyOf': [{'type': 'string'}, {'type': 'null'}]}})
    return dict(schema='hepta.hia.agent-native-tool-catalog.v1', tools=tools)


def render(doc):
    entries = [dict(title=tool['name'].replace('_', ' ').upper(), **tool) for tool in doc['tools']]
    return wire(dict(tools=entries))+b'\n'


def projection(rendered, mode):
    doc = json.loads(rendered)
    if mode == 2:
        for tool in doc['tools']:
            for key, val in tool['inputSchema'].get('properties', {}).items():
                # Only the known nullable string pattern of variant 2.
                if val == {'anyOf': [{'type': 'string'}, {'type': 'null'}]}:
                    tool['inputSchema']['properties'][key] = {'type': 'string'}
    return wire(doc)


def result(key, data, error=False):
    head = b'{"jsonrpc":"2.0","id":'+str(key).encode()
    tail = (b',"error":' if error else b',"result":')+data+b'}'
    expect = b'HHIRR001'+q(key, len(tail), int(error))+tail
    return head, tail, expect


def exercise(check):
    def run(i, label, raw, number, expected, role='positive'):
        before = bytes(WORK[i])
        if i == 441:
            before = (q(3)+CATALOG.encode()).ljust(WORK[i], b'\0')
        return check(i, label, raw, number, expected, before, role)

    # Reader 529 is a dependency. An input descriptor is not a completed result.
    ids = {}
    for key in (1, 2):
        query = wire(dict(jsonrpc='2.0', id=key, method='tools/list'))
        raw = b'HRJPRQ02'+q(key, len(query), 0)+query
        expected = (b'HRJPRR02'+q(0, 3, 0, key, 3, 1)).ljust(144, b'\0')+q(len(query))
        expected = expected.ljust(192, b'\0')+str(key).encode()
        out = run(529, str(key), raw, 192, expected, 'dependency')
        ids[key] = int(out[192:])

    for i in (100, 437):
        for variant in range(3):
            label = f'{i}-{variant}'
            source = catalog(i, variant)
            expected = render(source)
            body = run(i, label, wire(source), len(expected), expected)
            need(body[-1:] == b'\n' and json.loads(body) == json.loads(expected), label)
            bare = body[:-1]
            for mode in (2, 3):
                case = f'{label}-{mode}'
                raw = b'HCATCQ01'+q(mode, 0, 0, len(bare), 0, 0, 0)+bare
                transformed = projection(expected, mode)
                frame = b'HCATCR01'+q(0, 64, len(transformed), 1, 0, 0, 0)+transformed
                actual = run(769, case, raw, len(frame), frame)
                key = ids[mode-1]
                head, tail, want = result(key, transformed)
                response = head+b',"result":'+actual[64:]+b'}'
                parsed = run(447, case, response, 32, want)
                need(parsed[32:] == tail and head+parsed[32:] == response, case)
                obj = json.loads(head+parsed[32:])
                need(obj['id'] == key and obj['result'] == json.loads(transformed), case)

                encoding = 'utf8' if mode == 2 else 'base64'
                item = envelope(head+parsed[32:], encoding, None)
                need(valid(item), case)
                content = item['result']['content']
                recovered = content.encode() if mode == 2 else b64decode(content, validate=True)
                need(recovered == response, ('roundtrip', case))
                run(441, case, canonical(item), 0, b'')
        short = catalog(i, 0)
        short['tools'].pop()
        run(i, 'short', wire(short), 0xfffffff0, b'', 'reject')
    run(769, 'short', raw[:-1], BAD, b'', 'reject')
    for key in (1, 2):
        head, tail, want = result(key, wire(dict(code=-1, message='label')), True)
        run(447, f'error-{key}', head+tail, 32, want, 'reject')
    run(447, 'missing', wire(dict(jsonrpc='2.0', id=2)), BAD, b'', 'reject')
    for label, edit in (('format', dict(encoding='text')), ('cursor', dict(next_cursor=5)),
                        ('type', dict(content=12))):
        item = envelope(response, 'utf8', None)
        item['result'].update(edit)
        need(not valid(item), label)
        run(441, label, canonical(item), 1, b'', 'reject')

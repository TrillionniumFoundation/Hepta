"""Offline rendering and completed-result validation. All example names are synthetic."""
from base64 import b64encode
from hashlib import sha256
from struct import pack
import json
import re

IDS = (33, 97, 364)
ABI = {'f0': ['readbuf', 'mutbuf', 'mutbuf', 'u32']}
OUT, BAD = 65536, 0xffffffff
WORK = {33: 65536, 97: 65536, 364: 64}
CATALOG = {33: '96718468897a64b9518bb886ce846f23319c9f446d4f87f97e67d57607abe771',
           97: 'faa057a2318d88a0b4cd296f3eaf315c3a1dbbfd98909dc63c8bfa78a8398e74'}
NAMES = ((1, 'sample', '', False), (1, '数值', '', True), (1, 'a\t"\\b', '', False),
         (2, 'one', 'two', False), (2, '青', 'tree', False),
         (3, 'a\nb', 'text', False), (3, 'item', '新🙂', False))


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def q(*values):
    return pack('<'+'Q'*len(values), *values)


def wire(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()


def render(mode, a, b, flag):
    left, right = a.encode(), b.encode()
    raw = b'HFPJRQ02'+q(mode, len(left), len(right), int(flag), 0, 0, 0)+left+right
    if mode == 1:
        obj = dict(created=flag, exists_as_directory=True, path=a)
    else:
        need(mode in (2, 3), mode)
        obj = dict(destination=b, destination_was_absent=True, moved=True,
                   same_filesystem_atomic_noreplace=True, source=a)
        if mode == 3:
            obj.update(directory_tree_was_not_traversed=True,
                       external_writers_transactionally_excluded=False)
    body = wire(obj)
    return raw, b'HFPJRR02'+q(0, len(body), 0)+body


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


def exercise(check):
    inputs = []
    for j, args in enumerate(NAMES):
        raw, expected = render(*args)
        output = check(364, f'render-{j}', raw, 32, expected, bytes(WORK[364]))
        need(json.loads(output[32:]) == json.loads(expected[32:]), 'render')
        inputs.append(output[32:])
    short, _ = render(*NAMES[0])
    check(364, 'short', short[:-1], BAD, b'', bytes(WORK[364]), 'reject')
    for i in (33, 97):
        # The parser consumes the role and its own catalog digest in the workspace.
        seed = (q(3)+CATALOG[i].encode()).ljust(WORK[i], b'\0')

        def test(label, value, permitted):
            need(valid(value) == permitted, label)
            check(i, label, wire(value), 0 if permitted else 1, b'', seed,
                  'positive' if permitted else 'reject')

        for j, data in enumerate(inputs):
            for encoding in ('utf8', 'base64'):
                test(f'{encoding}-{j}', envelope(data, encoding, None if j % 2 == 0 else 'next'), True)
        test('binary', envelope(bytes(range(256)), 'base64', None), True)
        for label, update in (('content-number', dict(content=12)),
                              ('unsupported-format', dict(encoding='text')),
                              ('cursor-number', dict(next_cursor=5)),
                              ('empty-cursor', dict(next_cursor='')),
                              ('extra-field', dict(extra='x'))):
            item = envelope(inputs[0], 'utf8', None)
            item['result'].update(update)
            test(label, item, False)
        item = envelope(inputs[-1], 'utf8', None)
        del item['result']['artifact']
        test('missing-field', item, False)

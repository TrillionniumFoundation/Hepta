"""Local label scopes, typed storage metadata and a fixed information record."""
from hashlib import sha256
import json
import struct

IDS = (318, 509, 517)
SUPPORT = (447, 529)
ALL = tuple(sorted(IDS+SUPPORT))
STREAM = (509,)
ABI = {'f0': ['readbuf', 'mutbuf', 'mutbuf', 'u32']}
OUT, BAD = 16384, 0xffffffff
WORK = {318: 4096, 447: 262144, 509: 4096, 517: 1048576, 529: 262144}
SCOPES = (('tile', 'sea', 'tile'), ('青', 'sky', '🙂', '青'), ('A', 'a', 'A', 'a'))
# Frozen documentation field, treated as an opaque string.
INFO_TEXT = "Filesystem tools. File lines render as `N:hh|content`; `N:hh` is the line id edit tools target, and edit results are diffs with fresh ids, so edits chain without re-viewing files. Reuse returned content and ids; read complete relevant blocks, then act on them. Each response costs a round trip: first decide what you need next, then request every call that doesn't depend on another's result in that one response."


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def q(*values):
    return struct.pack('<'+'Q'*len(values), *values)


def wire(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':')).encode()


def info():
    caps = dict(experimental={'claude/channel': {}}, resources=dict(subscribe=True), tools={})
    return dict(protocolVersion='2026-07-28', capabilities=caps,
                serverInfo=dict(name='rmcp', version='3.9.0'), instructions=INFO_TEXT)


def describe(check):
    raw = b'HRTGIQ01'+q(1, 0, 0)
    body = wire(info())
    expected = b'HRTGIS01'+q(0, 1, 0, 64, len(body), 0, 0)+body
    actual = check(318, 'fixed', raw, 64, expected)
    need(json.loads(actual[64:]) == info(), 'information')
    check(318, 'short', raw[:-1], BAD, b'', 'reject')
    # In-memory descriptors only. No service, client or RPC transport participates.
    for key in (1, 2):
        query = wire(dict(jsonrpc='2.0', id=key, method='initialize'))
        frame = b'HRJPRQ02'+q(key, len(query), 0)+query
        desc = (b'HRJPRR02'+q(0, 0, 7, key, 3, 1)).ljust(144, b'\0')+q(len(query))
        desc = desc.ljust(192, b'\0')+str(key).encode()
        parsed = check(529, str(key), frame, 192, desc, 'dependency')
        head = b'{"jsonrpc":"2.0","id":'+parsed[192:]
        tail = b',"result":'+body+b'}'
        encoded = head+b',"result":'+actual[64:]+b'}'
        want = b'HHIRR001'+q(key, len(tail), 0)+tail
        decoded = check(447, str(key), encoded, 32, want, 'dependency')
        need(json.loads(head+decoded[32:]) == dict(jsonrpc='2.0', id=key, result=info()), key)


def labels(items):
    unique = tuple(dict.fromkeys(x.encode() for x in items))
    return (len(unique), b''.join(q(len(x))+x for x in unique))


def scope(check, name, key, items):
    """One purely local stack. No external callback or service."""
    seq = 0

    def op(code, data=b'', tag=0, count=0, result=b'', role='control'):
        nonlocal seq
        raw = b'HRCXQ001'+q(code, len(data), 0)+data
        expected = b'HRCXR001'+q(tag, count, len(result))+result
        seq += 1
        return check(509, f'{name}-{seq}', raw, len(expected), expected, role, name, seq == 1)

    op(1)
    op(2, q(key))
    for label in items:
        op(4, label.encode())
    size, values = labels(items)
    before = op(6, b'', 1, size, values, 'positive')
    op(2, q(key+101))
    op(4, b'leaf')
    op(6, b'', 1, 1, q(4)+b'leaf', 'positive')
    op(3)
    op(7, b'', 3, 1, q(key), 'positive')
    taken = op(5, b'', 1, size, values, 'positive')
    need(before == taken, 'restore previous scope')
    op(6, tag=1)
    op(3)
    op(8)


def pair(x, y):
    return dict(device=x, inode=y)


def schema(version, coords):
    need(len(coords) >= 4, 'four fixed pairs')
    pairs = [pair(x, y) for x, y in coords]
    obj = dict(schema=version, root=pairs[0], legacy=pairs[1], store=pairs[2],
               archive=pairs[3], shards=pairs[4:])
    table = b'HRSTJ001'+q(2, 0, version, 0, 0, 0, len(pairs)-4)
    head = table+b''.join(q(x, y) for x, y in coords[:4])
    return obj, head.ljust(256, b'\0')+b''.join(q(x, y) for x, y in coords[4:])


def metadata(check):
    for step, count in enumerate((0, 1, 3), 1):
        coords = [(step*11+j, step*1000+j) for j in range(4+count)]
        doc, typed = schema(step, coords)
        label = sha256(wire(doc)).hexdigest()
        ref = dict(schema=step, anchor_sha256=label)
        text = b'HRSTJ001'+q(3, 0, step, 0, 0, 0, 0, 256, len(label))
        for mode, obj, expected in ((2, doc, typed), (3, ref, text.ljust(256, b'\0')+label.encode())):
            for order in (0, 1):
                raw = wire(obj) if order == 0 else json.dumps(dict(reversed(obj.items())), indent=1).encode()
                frame = b'HRSTQ001'+q(mode, len(raw))+raw
                actual = check(517, f'{step}-{mode}-{order}', frame, len(expected), expected)
                if mode == 2:
                    rows = list(struct.iter_unpack('<QQ', actual[64:128]+actual[256:]))
                    need(rows == coords, 'decoded coordinates')
                else:
                    need(actual[256:].decode() == label, 'decoded label')
    check(517, 'short', frame[:-1], BAD, b'', 'reject')


def exercise(check):
    describe(check)
    for k, items in enumerate(SCOPES, 1):
        scope(check, f'scope{k}', 10*k, items)
    check(509, 'short', b'HRCXQ001'+q(2, 8, 0), BAD, b'', 'reject', 'short', True)
    metadata(check)

"""UTF-8 labels, packed rows and numeric projections in memory."""
import json
from struct import pack

ABI = {'f0': ['readbuf', 'mutbuf', 'mutbuf', 'u32']}
IDS = (3, 407, 616)
ALL = (3, 407, 408, 616)
OUT, BAD = 65536, 0xffffffff
WORK = {3: 4096, 407: 8192, 408: 262144, 616: 8192}
LABELS = ('tile', '湖', 'αβ', '🙂', 'line"\né')
BATCHES = (1, 2, 3, 6, 16)


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def q(*values):
    return pack('<'+'Q'*len(values), *values)


def wire(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':')).encode()


def prior(i):
    return q(4).ljust(4096, b'\0') if i == 3 else bytes(WORK[i])


def slot(j, title):
    # Mode 4 prefixes the first three byte fields and copies the last field verbatim.
    fields = (title.encode(), ('A'+str(11*j)).encode(), b'item', bytes(range(j+1)))
    raw = q(17+j, *map(len, fields))+b''.join(fields)
    pieces = tuple(b'S'+v for v in fields[:3])+fields[3:]
    expected = b'HIASLRQ1'+q(2, 4, 1, 17+j)+bytes(88)+q(*map(len, pieces))+b''.join(pieces)
    return raw, expected


def vector(items):
    return b''.join(q(len(data))+data for data in map(str.encode, items))


def numeric(j):
    title = LABELS[j % len(LABELS)]+'-'+str(j)
    group = 'row-'+str(3*j+1)
    providers = list(LABELS[:j % 5])
    numbers = 4096*(j+1), 1+j, 37+5*j, 23+j, j, 8+j
    fields = (title.encode(), group.encode(), b'', b'', b'')
    body = b''.join(fields)+vector(providers)
    row = q(112+len(body), *map(len, fields), len(providers), *numbers, 0)+body
    size, threads, seconds, ms, old, count = numbers
    result = dict(client_transport='native_rust', host=group, legacy_max_active_sessions=old,
                  max_active_sessions=None, max_cpu_threads=threads, max_lifetime_seconds=seconds,
                  max_memory_bytes=size, max_request_ms=ms, max_requests_per_session=count,
                  native_client_sha256='', profile=title, providers=providers,
                  worker_package_sha256='', worker_sha256='')
    return row, result


def profile(count):
    rows, values = zip(*(numeric(j) for j in range(count)))
    raw = b'HWPFL001'+q(count, 0, 0)+b''.join(rows)
    text = wire(dict(authority='isolated_experiment_only', profiles=values))
    return raw, b'HRCFGM01'+q(0, 0, len(text))+text


def arrays(check, count):
    name = 'paths-'+str(count)
    group = f'row-{count}'
    host = group.encode()
    roots = ['/'+('青' if j % 2 else 'a')+str(j) for j in range(count)]
    labels = [s+'/item-'+str(17*j+1) for j, s in enumerate(roots)]
    data = wire(dict(host=group, paths=labels))
    payload = vector(labels)
    want = b'HMRPR001'+q(0, 1, 0, 0, 0, count, len(host), len(payload))+bytes(184)+host+payload
    params = check(408, name, b'HMRPQ001'+q(len(data), 1)+data, 256, want, 'dependency')

    # Stage 2 consumes an already supplied label list and a sequence of fixed text replies.
    # No lookup or external transaction occurs. The HIA carry bytes feed the next row.
    carry = b''
    for j, root in enumerate(roots):
        word = root.encode()
        reply = b'HRCFGM01'+q(0, 0, len(word))+word
        raw = b'HMRLQ001'+q(2, j, len(params), len(carry), len(reply))+params+carry+reply
        if j+1 < count:
            part = labels[j+1].encode()
            fragment = b'HRCFGQ01'+q(12, 40+len(host)+len(part), 0, 0, 0, len(host), len(part))+host+part
            next_carry = vector(roots[:j+1])
            data = b'HMRLR001'+q(2, 2, j+1, 16384, 65536, len(fragment), len(next_carry))
            data += fragment+next_carry
            ans = check(407, f'{name}-{j}', raw, len(data), data, 'handoff')
            carry = ans[64+len(fragment):]
            need(carry == next_carry, name)
        else:
            values = [dict(path=p, root=r) for p, r in zip(labels, roots, strict=True)]
            text = wire(dict(files=values, max_file_bytes=16384, max_response_bytes=65536))
            data = b'HMRLR001'+q(3, 0, 0, 16384, 65536, len(text), 0)+text
            ans = check(407, name+'-done', raw, len(data), data, 'positive')
            need(json.loads(ans[64:])['files'] == values, name)
            return raw


def exercise(check):
    for j, title in enumerate(LABELS):
        raw, data = slot(j, title)
        check(3, 'field-'+str(j), raw, len(data), data, 'positive')
    # The short record reports zero after initializing its output magic and type.
    check(3, 'short', raw[:39], 0, b'HIASLRQ1'+q(2), 'reject')
    for count in BATCHES:
        raw, data = profile(count)
        check(616, 'rows-'+str(count), raw, len(data), data, 'positive')
        message = arrays(check, count)
    check(407, 'short', message[:-1], BAD, b'', 'reject')
    check(616, 'short', raw[:-1], BAD, b'', 'reject')

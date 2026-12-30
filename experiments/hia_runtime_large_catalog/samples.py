"""Fixed catalogue envelope and in-memory list callbacks. No tool is invoked."""
from struct import pack
import json

IDS = (367,)
SUPPORT = (447, 545, 770)
ALL = tuple(sorted(IDS+SUPPORT))
M = 1 << 20
STATE = 100*M+4096
OUT = 65536
ASK, BAD = 0xffffffb1, 0xffffffff
CATALOG = 776697
FROM = 4096
TO = 2101248
CAP = 2*M


def q(*fields):
    return pack('<'+'Q'*len(fields), *fields)


def need(ok, case):
    if not ok:
        raise ValueError(case)


def js(data, sort=False):
    return json.dumps(data, ensure_ascii=False, sort_keys=sort, separators=(',', ':')).encode()


def fixture(variant):
    # Artificial documentation data only. This is not an installed catalogue.
    prefix = 'tile' if variant == 0 else '色'
    entries = [dict(inputSchema={'type': 'object'}, name=prefix+'-'+str(j)) for j in range(11)]
    return dict(resultType='complete', tools=entries) if variant else dict(tools=entries)


def catalog_reply(raw, variant):
    # Fixed callback model. No filtering or external policy is evaluated here.
    header = b'HCATCQ01'+q(1, variant, variant, CATALOG, 0, 0, 0)
    need(raw[:64] == header and len(raw) == CATALOG+64, 'list request')
    obj = json.loads(raw[64:])
    need(obj == fixture(variant) and len(obj['tools']) == 11, 'catalogue data')
    body = js(obj)
    return b'HCATCR01'+q(0, 64, len(body), 11, variant, variant, 0)+body


def packet(variant, stage, size=0):
    return b'HFCAPQ01'+q(stage, 40, size)+b'HRMCD002'+q(7, variant, variant, 11)


def chain(check, variant):
    tag = str(variant)
    data = fixture(variant)
    initial = packet(variant, 0)
    n, out, state = check(367, tag+'-start', initial, bytes(OUT), bytes(STATE), 'handoff')
    need(n == ASK and out == bytes(OUT) and state[:16] == q(1, 1), 'load')
    # The fixed test supplies the expected raw slot, padded by legal JSON spaces.
    catalogue = js(data).ljust(CATALOG, b' ')
    state[FROM+64:FROM+64+CATALOG] = catalogue
    size = 0
    expected = b'HCATCQ01'+q(1, variant, variant, CATALOG, 0, 0, 0)+catalogue
    for index, workspace in enumerate((32*M, 32*M, 96*M)):
        n, out, state = check(367, tag+'-'+str(index), packet(variant, 1, size), out, state, 'handoff')
        desc = q(2+index, 2, index, FROM, len(expected), TO, CAP, 4198400, workspace, variant, variant)
        need(n == ASK and out == bytes(OUT) and state[:len(desc)] == desc, ('handoff', index))
        request = bytes(state[FROM:FROM+len(expected)])
        need(request == expected, ('request', index))
        if index == 0:
            answer = catalog_reply(request, variant)
            body = answer[64:]
            expected = b'HSJVAL01'+q(1, len(body))+body
        elif index == 1:
            length, value, _ = check(545, tag, request, bytes(8192), bytes(2*M), 'dependency')
            sorted_data = js(data, True)
            need(length == len(sorted_data) and value[:length] == sorted_data, 'key ordering')
            answer = bytes(value[:length])
            expected = b'HRRSP001'+q(4, length)+answer
        else:
            length, value, _ = check(770, tag, request, bytes(8192), bytes(96*M), 'dependency')
            ordered = dict(data)
            ordered['tools'] = [dict(name=v['name'], inputSchema=v['inputSchema']) for v in data['tools']]
            rendered = js(ordered)
            record = b'HRRPO001'+q(4, 0, 64, len(rendered), 0, 0, 0)+rendered
            need(length == len(record) and value[:length] == record, 'ordered response')
            answer = bytes(value[:length])
        size = len(answer)
        need(0 < size <= CAP, 'callback lengths')
        state[TO:TO+size] = answer

    n, out, state = check(367, tag+'-end', packet(variant, 1, size), out, state, 'positive')
    fragment = b',"result":'+rendered+b'}'
    result = b'HRCATR02'+q(0, len(fragment), 0)+fragment
    need(n == 32 and out == result.ljust(OUT, b'\0'), 'list tail')
    key = 1+variant
    head = b'{"jsonrpc":"2.0","id":'+str(key).encode()
    payload = bytes(out[32:32+len(fragment)])
    m, reply, _ = check(447, tag, head+payload, bytes(16384), bytes(262144), 'dependency')
    envelope = b'HHIRR001'+q(key, len(fragment), 0)+fragment
    need(m == 32 and reply[:len(envelope)] == envelope, 'result readback')
    decoded = json.loads(head+reply[32:len(envelope)])
    need(decoded == dict(jsonrpc='2.0', id=key, result=data), 'full projection')
    alternate = b'{"jsonrpc":"2.0","id":'+str(key+6).encode()+payload
    rejected, _, _ = check(447, tag+'-id', alternate, bytes(16384), bytes(262144), 'reject')
    need(rejected == BAD, 'different numeric id')


def exercise(check):
    for variant in (0, 1):
        chain(check, variant)
    first = packet(0, 0)
    for label, value in [('short', first[:-1]), ('count', first[:-8]+q(2))]:
        n, out, work = check(367, label, value, bytes(OUT), bytes(STATE), 'reject')
        need(n == BAD and out == bytes(OUT) and work == bytes(STATE), label)

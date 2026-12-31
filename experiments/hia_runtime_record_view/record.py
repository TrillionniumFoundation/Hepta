"""Synthetic JSON and time-format oracles. No resource access or command construction."""
import json
from struct import unpack_from
from catalog import digest, need
from key_table import q

BAD, SMALL, ASK = 0xffffffff, 0xfffffffe, 0xfffffff0
FIELDS = ('execution_mode system_jobctl id host ssh_target unit remote_job_dir executable '
          'args cwd env_keys created_unix_ms idempotency_key request_fingerprint '
          'request_digest launch_state launch_error').split()


def envelope(data, code=0):
    return b'HRCFGM01'+q(code, 0, len(data))+data


def packet(key, data):
    return b'PJRCQ001'+q(1, len(key), len(data), 0, 0, 0, 0)+key+data


def outer(raw):
    return b'HPRRQ001'+q(0, 0, 0, 0, len(raw), 0, 0)+raw


def entry(obj):
    present = strings = 0
    table, body = bytearray(), bytearray()
    defaults = {'execution_mode': 'isolated', 'launch_state': 'launched'}
    for i, field in enumerate(FIELDS, 1):
        if field in obj:
            present |= 1 << i
            if isinstance(obj[field], str):
                strings |= 1 << i
        value = obj.get(field, defaults.get(field))
        text = str(value).encode() if type(value) in (int, str) else b''
        table.extend(q(512+len(body), len(text)))
        body.extend(text)
    flags = q(0, 1, strings, present, obj.get('execution_mode') == 'operator',
              obj.get('system_jobctl', False), len(body))
    return (b'PJRCR001'+flags+bytes(32)+table).ljust(512, b'\0')+body


def status(code, width=0, detail=0):
    return b'PJRCR001'+q(code, 1, 0, 0, 0, 0, 0, width, detail)+bytes(432)


def select(frame):
    def span(field):
        at = 96+16*FIELDS.index(field)
        lo, n = unpack_from('<QQ', frame, at)
        need(512 <= lo <= lo+n <= len(frame), field)
        return bytes(frame[lo:lo+n])
    stamp, ident, host, state = map(span, ('created_unix_ms', 'id', 'host', 'launch_state'))
    mode, = unpack_from('<Q', frame, 40)
    payload = stamp+ident+host+state
    row = q(64+len(payload), len(stamp), mode, len(ident), len(host), len(state), 0, 0)+payload
    return b'PJLSQ001'+q(1, 1, 0, 0, len(row), 0, 0)+row


def forecast(obj):
    job = dict(id=obj['id'], host=obj['host'], created_unix_ms=obj['created_unix_ms'],
               execution_mode=obj.get('execution_mode', 'isolated'),
               launch_state=obj.get('launch_state', 'launched'))
    row = dict(jobs=[job], total=1, inventory_complete=True, status_authoritative=False)
    small = json.dumps(row, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()
    pretty = json.dumps(row, sort_keys=True, ensure_ascii=False, indent=2).encode()
    return small, pretty


def render(check, label, body, canonical, final, invalid=False):
    packet = outer(body)
    state = bytes(65536)
    error = (b'HSJERR01'+q(1, 2, 1, 1, len(final), 0, 0)+final if invalid
             else b'HSJERR01'+bytes(56))
    trace = []
    calls = [(542, b'HSJERQ01', body, error, 1052672),
             (544, b'HSJVAL01', body, canonical, 65536),
             (382, b'HPRPQ001', canonical, final, 4096)]
    for stage, (index, marker, source, expected, memory) in enumerate(calls[:1] if invalid else calls):
        _, state = check(380, f'{label}-ask-{stage}', 'handoff', packet, 1024, state, ASK)
        header, seq, target, attempt, pos, size, off, width = unpack_from('<8s7Q', state, 256)
        need((header, seq, target, attempt) == (b'HPRGA001', stage+1, stage, 0), 'descriptor')
        need((off, width) == (4096, 256) and off+width <= pos <= pos+size <= len(state), 'range')
        request = bytes(state[pos:pos+size])
        need(request == marker+q(1, len(source))+source, ('dependent request', index))
        length = len(expected)
        response, _ = check(index, label, 'dependency', request, width, memory, length, expected)
        returned = bytes(response[:length])
        state[320:336] = q(seq, length)
        state[352:360] = q(length)
        state[off:off+length] = returned
        trace.append([seq, target, digest(request), digest(returned)])
    ref = envelope(final, int(invalid))
    end, _ = check(380, label+'-end', 'control' if invalid else 'positive',
                   packet, 1024, state, len(ref), ref)
    return dict(label=label, body=digest(body), trace=trace, pretty=digest(end[32:len(ref)]))


def timer(status, seconds, nanos, platform, title):
    name = title.encode()
    return b'HHVQ0001'+q(status, seconds, nanos, len(name), platform, 0, 0)+name


def formatting(status, seconds, nanos, platform, title):
    ok = status == 0
    statuses = ['healthy', 'timeout', 'ssh_failed', 'transport_error', 'invalid_response']
    desc = ('SSH invocation roundtrip including connection setup or reuse, authentication, '
            'remote shell startup and fixed response; not ICMP RTT.')
    value = dict(host=title, schema='hepta-host-health-v1', measurement=desc,
                 platform=('linux', 'macos')[platform], diagnostics_redacted=True,
                 reachable=ok, authenticated=ok, status=statuses[status],
                 ssh_roundtrip_ms=(seconds+nanos/1e9)*1000.0, transport='ssh', timeout_ms=10000)
    text = json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2)
    # The only tiny fixture uses a single exponent digit in this ABI.
    return envelope(text.replace('e-06,', 'e-6,').encode())


def exercise(check, fixture, links):
    observed = []
    for i, text in enumerate(fixture['rows']):
        obj = json.loads(text)
        raw, ref = text.encode(), entry(obj)
        label = f'record-{i}'
        source = packet(obj['id'].encode(), raw)
        out, _ = check(468, label, 'positive', source, 1024, 73728, 512, ref)
        canonical, final = forecast(obj)
        reply, _ = check(462, label, 'dependency', select(out), 1024, 4096, 32, envelope(canonical))
        size, = unpack_from('<Q', reply, 24)
        observed.append(render(check, label, bytes(reply[32:32+size]), canonical, final))
        if i == 0:
            limit = 67584+len(raw)
            check(468, 'header', 'reject', source, 511, 73728, SMALL)
            check(468, 'width', 'control', source, 512, 73728, 512, status(3, width=len(ref)))
            check(468, 'scratch', 'control', source, 1024, limit-1, 512, status(2, width=limit))
            check(468, 'exact', 'control', source, len(ref), limit, 512, ref)
    need(observed == links, 'link evidence')
    for label, data, code in [('truncated', b'{"id":', 1), ('duplicate', b'{"id":"x","id":"y"}', 3),
                              ('missing', b'{"id":"x"}', 4)]:
        check(468, label, 'control', packet(b'x', data), 1024, 73728, 512, status(1, detail=code))
    render(check, 'truncated', b'{', None, b'EOF while parsing an object at line 1 column 1', invalid=True)
    check(380, 'length', 'reject', outer(b'{}')[:-1], 1024, 65536, BAD)
    for i, case in enumerate(fixture['timing']):
        pkt, ref = timer(*case), formatting(*case)
        role = 'positive' if case[0] == 0 else 'control'
        check(374, f'time-{i}', role, pkt, 1024, 8192, len(ref), ref)
        if i == 0:
            check(374, 'short', 'reject', pkt, len(ref)-1, 8192, SMALL)
            check(374, 'scratch', 'reject', pkt, 1024, 8191, SMALL)
    check(374, 'nanos', 'reject', timer(0, 1, 10**9, 0, 'ink'), 1024, 8192, BAD)
    check(374, 'platform', 'reject', timer(0, 0, 0, 2, 'ink'), 1024, 8192, BAD)

"""Independent data oracle for 349 -> 419 -> 418 -> 419 -> 349. All inputs are synthetic."""
import json
from catalog import digest, need
from key_table import q

BAD, SMALL = 0xffffffff, 0xfffffffe


def encode(obj, ordered=False):
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':'), sort_keys=ordered).encode()


def word(raw, pos):
    need(pos+8 <= len(raw), 'truncated field')
    return int.from_bytes(raw[pos:pos+8], 'little')


def extract(raw, source, pos):
    lo, size = word(source, pos), word(source, pos+8)
    need(lo+size <= len(raw), 'text extent')
    return bytes(raw[lo:lo+size])


def page(batch, rows, after):
    count = len(rows)
    header = [0]*34
    header[:4] = batch['limit'], batch['version'], batch['distinct'], int(after is not None)
    header[6] = count
    header[11:30] = (count, 900, 41, 1, 60, 800, 825, 25, 830, 848, 18,
                     850, 887, 37, 740, 782, 42, 1, 2)
    header[30] = int('lease' in batch)
    msg = bytearray(b'PJPRQ001'+q(*header)+bytes(64*count))

    def place(pos, data):
        if data is not None:
            msg[pos:pos+16] = q(len(msg), len(data))
            msg.extend(data)

    place(40, after)
    for offset in (64, 80):
        place(offset, batch['token'].encode())
    if 'lease' in batch:
        place(256, encode(batch['lease']))
    for i, (ident, title) in enumerate(rows):
        at = 280+64*i
        msg[at:at+16] = q(100+10*i, i % 2)
        place(at+16, ident.encode())
        place(at+32, title.encode())
        place(at+48, ('tone-'+str(i)).encode())
    return bytes(msg)


def observation(begin, elapsed):
    return dict(started_unix_ms=begin, completed_unix_ms=begin+elapsed, elapsed_ms=elapsed)


def expected(batch, rows, start):
    v, limit = batch['version'], batch['limit']
    stop = min(start+limit, len(rows))
    more = stop < len(rows)
    prefix = 'capture-v1:' if v else ''
    cursor = prefix+batch['token']+':'+rows[stop-1][0] if more else None
    jobs = [dict(id=ident, host=title, created_unix_ms=100+10*i,
                 execution_mode=('isolated', 'operator')[i % 2], launch_state='tone-'+str(i))
            for i, (ident, title) in enumerate(rows[start:stop], start)]
    snap = observation(800, 25)
    capture = dict(observation(740, 42), publication_gate_held_ms=2, publication_gate_wait_ms=1)
    lease = dict(anchor_unix_ms=900, remaining_ms=41, renewals=1, ttl_seconds=60,
                 policy='idle_after_consumed_original_validation' if v else 'absolute_from_observation')
    obj = dict(total=len(rows), inventory_complete=not more, jobs=jobs, has_more=more, next_cursor=cursor,
               cursor_protocol='captured-membership-v1' if v else 'strict-namespace-v1',
               membership_mode='captured_membership' if v else 'strict_namespace',
               membership_capture=capture if v else None, additions_after_capture_excluded=bool(v),
               lease=batch.get('lease', lease), observation_atomic=False, status_authoritative=False,
               validation_pending=False, snapshot_observation=snap, content_observation=observation(830, 18),
               snapshot_semantics='registry_metadata_at_observation', snapshot_sha256=batch['token'],
               source_records=len(rows), source_validation=observation(850, 37) if batch['distinct'] else snap)
    body = encode(obj, ordered=True)
    wire_size = 79+len(encode(body.decode()))-2
    return b'PJPRR001'+q(0, start, len(jobs), int(more), len(body), wire_size, 1)+body


def cursor_request(limit, token):
    return b'PJPCQ001'+q(1, limit, 1, len(token), 0)+token


def exercise(check, batches, links):
    actual_links = []

    def fields(label, raw, ident, title):
        left, right = ident.encode(), title.encode()
        packet = b'HFEJSON1'+q(2, len(raw))+raw
        ref = b'HFEJRS01'+q(2, 0, 0, 128, len(left), 128+len(left), len(right))+bytes(64)+left+right
        pair = check(349, label, 'positive', packet, 512, 4096, len(ref), ref)
        return [extract(pair, pair, p).decode() for p in (32, 48)]

    for batch in batches:
        name, limit = batch['name'], batch['limit']
        rows = []
        for i, (ident, title) in enumerate(batch['rows']):
            body = [ident, title, None, None] if i % 2 else dict(host=title, id=ident)
            rows.append(fields(f'{name}-input-{i}', encode(body), ident, title))
        seen, after = [], None
        for start in range(0, len(rows), limit):
            label = f'{name}-{start}'
            packet = page(batch, rows, after)
            reply = expected(batch, rows, start)
            out = check(419, label, 'positive', packet, 2048, 65608, len(reply), reply)
            body = bytes(out[64:64+word(out, 40)])
            obj = json.loads(body)
            for job in obj['jobs']:
                row = encode(job, ordered=True)
                pos = body.index(row)
                seen.append(fields(label+'-row-'+job['id'], body[pos:pos+len(row)], job['id'], job['host']))
            if obj['next_cursor'] is not None:
                req = cursor_request(limit, obj['next_cursor'].encode())
                offset = 59 if batch['version'] else 48
                last = seen[-1][0].encode()
                ref = b'PJPCR001'+q(0, batch['version']+1, offset, 64, offset+65, len(last), 0, limit, 0)
                parsed = check(418, label, 'positive', req, 80, 4096, 80, ref)
                after = extract(req, parsed, 40)
                need(extract(req, parsed, 24) == batch['token'].encode() and after == last, 'cursor')
                actual_links.append(dict(label=label, record=digest(body), cursor=digest(req),
                                         resume=digest(after)))
            if start == 0 and not batch['version']:
                check(419, 'exact', 'control', packet, len(reply), 65608, len(reply), reply)
                check(419, 'short', 'reject', packet, len(reply)-1, 65608, SMALL)
                check(419, 'workspace', 'reject', packet, 2048, 65607, 0xfffffffc)
                check(419, 'order', 'reject', page(batch, rows[::-1], None), 2048, 65608, BAD)
                check(419, 'unknown', 'control', page(batch, rows, b'absent'), 2048, 65608, 64,
                      b'PJPRR001'+q(1)+bytes(48))
        need(seen == batch['rows'], ('row order', name))
    need(actual_links == links, 'dependent observations')
    base = 'pending:'+batches[0]['token']+':'
    for label, seq in (('leading', '00073'), ('limit', '18446744073709551615')):
        packet = cursor_request(4, (base+seq).encode())
        check(418, label, 'positive', packet, 80, 4096, 80,
              b'PJPCR001'+q(0, 3, 56, 64, 0, 0, int(seq), 4, 0))
    for label, raw, code in (('overflow', base+'18446744073709551616', 3), ('missing', 'abc', 2)):
        check(418, label, 'control', cursor_request(4, raw.encode()), 80, 4096, 80,
              b'PJPCR001'+q(1, 0, 0, 0, 0, 0, 0, 4, code))
    check(418, 'short', 'reject', cursor_request(4, b'abc'), 79, 4096, SMALL)
    for label, raw in (('duplicate', b'{"id":"A","id":"B","host":"c"}'), ('missing', b'{"id":"A"}')):
        check(349, label, 'reject', b'HFEJSON1'+q(2, len(raw))+raw, 512, 4096, BAD)
    short = encode(['a', 'b', None, None])
    pkt = b'HFEJSON1'+q(2, len(short))+short
    check(349, 'short', 'reject', pkt, 129, 4096, SMALL)
    check(349, 'workspace', 'reject', pkt, 512, 4095, SMALL)

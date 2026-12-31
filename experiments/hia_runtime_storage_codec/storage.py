"""Independent binary record oracle. Names are bytes, never opened or invoked."""
from base64 import b64encode
from catalog import digest, need
from key_table import q
import json

M = 1 << 20
BAD, SMALL, ASK = 0xffffffff, 0xfffffffe, 0xfffffff0


def metadata(obj):
    head = bytearray(256)
    full = obj['state'] == 'stored'
    head[:64] = b'HRSTJ001'+q(1, 7 if full else 0, obj['accepted_unix_ms'], 0,
                             int(full), obj.get('payload_bytes', 0), 0)
    fields = ['request_id', 'owner', 'tool_name', 'policy_binding']
    if full:
        fields += ['payload_base64', 'payload_sha256']
    for i, key in enumerate(fields):
        part = obj[key].encode()
        off = 64+16*i
        head[off:off+16] = q(len(head), len(part))
        head.extend(part)
    return bytes(head)


def frame(callback, stage, expected):
    if callback is None:
        # Only the static layout preflight uses the independent byte oracle.
        return expected
    header = b'HRVLA001'+q(stage+1, 1 if stage == 0 else 2, 0,
                          1114112, len(expected), 2162688, M, 0, 0, 0, 0)
    need(callback[256:352] == header, 'callback descriptor')
    data = bytes(callback[1114112:1114112+len(expected)])
    need(data == expected, 'request bytes')
    return data


def exercise(check, fixture, links):
    observed = []
    for i, item in enumerate(fixture):
        tag, text = item['tag'], item['text']
        full, payload = text is not None, (text or '').encode()
        obj = dict(request_id=digest(('sample/'+tag).encode()), owner=digest(('paper/'+tag).encode()),
                   tool_name='host_list', accepted_unix_ms=9001+i,
                   policy_binding=digest(('color/'+tag).encode()), state='stored' if full else 'unknown')
        if full:
            encoded = b64encode(payload)
            req = b'HRCODEC1'+q(7, 0)+payload
            out, _ = check(275, tag+'-encode', 'dependency', req, 512, 4096, len(encoded), encoded)
            obj.update(payload_base64=bytes(out[:len(encoded)]).decode(),
                       payload_bytes=len(payload), payload_sha256=digest(payload))
        label = (obj['request_id']+'.json').encode()
        doc = json.dumps(obj, separators=(',', ':')).encode()
        value = metadata(obj)
        packet = b'HRRCQ001'+q(len(label), len(doc))+label+doc
        stages = [(517, b'HRSTQ001'+q(1, len(doc))+doc, M, value)]
        if full:
            stages += [(275, b'HRCODEC1'+q(10, 0)+encoded, 4096, payload),
                       (275, b'HRCODEC1'+q(2, 0)+payload, 4096, digest(payload).encode())]
        trace = []
        work = 4*M
        for stage, (dep, expected, width, reply) in enumerate(stages):
            _, state = check(512, f'{tag}-ask-{stage}', 'handoff', packet, 1024, work, ASK)
            raw = frame(state, stage, expected)
            result, _ = check(dep, f'{tag}-reply-{stage}', 'dependency', raw, M, width, len(reply), reply)
            returned = bytes(result[:len(reply)])
            if state is not None:
                state[320:336] = q(stage+1, len(returned))
                state[2162688:2162688+len(returned)] = returned
            work = state
            trace.append([dep, digest(raw), digest(returned)])
        ref = b'HRRCV001'+q(0, len(value), len(payload))+value+payload
        output, _ = check(512, tag+'-end', 'positive' if full else 'control',
                          packet, 1024, work, len(ref), ref)
        if full:
            tail = bytes(output[32+len(value):len(ref)])
            need(tail == payload and json.loads(tail) == json.loads(text), 'data')
            observed.append(dict(tag=tag, trace=trace, packet=digest(packet), payload=digest(tail)))
        if not i:
            check(512, 'short', 'reject', packet, 31, 4*M, SMALL)
            check(512, 'workspace', 'reject', packet, 1024, 4*M-1, SMALL)
            check(512, 'length', 'reject', packet[:-1], 1024, 4*M, BAD)
    need(observed == links, 'verified transitions')

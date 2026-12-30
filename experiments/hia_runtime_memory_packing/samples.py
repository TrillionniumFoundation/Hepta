"""Seven fixed buffer-only cases. Packer outputs remain inert byte arrays."""
from hashlib import sha256
from struct import pack
import json

IDS = (270, 285, 540, 605, 664, 671, 774)
FIXED = {
    270: [(176, 16832, '655d5cca6facd7becd0f7b47638ea740d3be11dd149948adbbfde00c5add5140'),
          (16944, 16960, '651eca8476a203be623d7adc6a4a827f94a6659b12148d0f478a3d05dd477959')],
    285: [(176, 8912, '31b8f60591de729971dfe64906c063e8e5409bc41173acc4512d538c634d2458')],
    605: [(176, 864, '8162d62a094121555249430cf93ca1f8e7bc1fd1e3296180a2c3bee967aae26b'),
          (1016, 14245, '1d0801cdf9bdb7b9988483d9097f87993828c895b4bb2b37f7da34a265ba91b0')],
    664: [(176, 5216, '7a1f22c5fcfbfb8c6415a5e90f79de70c7d20bbd41028468971d191729ec2e56')],
    671: [(176, 8656, '4220a2e72e2268fe85e6206a21589e983dfed9f3c433a1e04f0e96d521bc3d92')],
    774: [(176, 8752, '6ca32763d3fe40b9982cfb18a2c5ba29ac23cd90ef3e7f0ddcb41291f99e614f')],
}
BAD, SMALL, STATE = 0xffffffff, 0xfffffffe, 4096


def need(ok, note):
    if not ok:
        raise ValueError(note)


def q(*fields):
    return pack('<' + 'Q'*len(fields), *fields)


def sample(n, block, case):
    # Nonempty synthetic alphabet, no external payloads.
    period = bytes(65+((block*5+case*11+i*7) % 26) for i in range(26))
    return (period * ((n+25)//26))[:n]


def align(n, k):
    return (n+k-1)//k*k


def header(n):
    eh = pack('<16sHHIQQQIHHHHHH', b'\x7fELF\x02\x01\x01', 2, 62, 1, 0x4000b0,
              64, 0, 0, 64, 56, 2, 0, 0, 0)
    rx = pack('<IIQQQQQQ', 1, 5, 0, 0x400000, 0x400000, n, n, 4096)
    stack = pack('<IIQQQQQQ', 0x6474e551, 6, 0, 0, 0, 0, 0, 16)
    return eh+rx+stack


def descriptor(i, k, nested=None):
    parts, segments, state = [], [], bytearray(STATE)
    if i == 270:
        widths = [1, 2, 7, 8, 9, 15, 16, 17, 31, 32, 33, 63, 64, 65]
        widths = widths[k*3:] + widths[:k*3]
        widths[0] += k*3
        widths[-1] += k*23
        prefix = b'HFBTPK01'+q(*widths)
        parts = [sample(w, j, k) for j, w in enumerate(widths)]
        segments = [(16832, q(*widths)), (16960, b''.join(parts))]
        length = 16960+sum(widths)
    elif i == 605:
        widths = [1+((j*7+19*k) % 35) for j in range(17)]
        prefix = b'HVCLELF2'+q(17, *widths)
        parts = [sample(w, j, k) for j, w in enumerate(widths)]
        source, length, offsets = 152, 14245, []
        for j, part in enumerate(parts):
            pos = align(length, 16)
            state[16*j:16*j+16] = q(source, pos)
            segments.extend([(length, bytes(pos-length)), (pos, part)])
            offsets.append(pos+0x400000)
            source += len(part)
            length = pos+len(part)
        segments.append((864, q(offsets[0], offsets[1], offsets[1], *offsets[1:])))
    elif i in (285, 774):
        base = 8912 if i == 285 else 8752
        widths = list(map(len, nested)) if k == 3 else [[1], [15, 16, 17], [31, 32, 33, 8]][k]
        prefix = b'HIABND01'+q(len(widths), 0, 0)
        source, length, memory = 32, base+64+128*len(widths), 16859136
        for j, n in enumerate(widths):
            body = nested[j] if k == 3 else sample(n, j, k)
            label = sample(64, j+20, k)
            left, right, flags = (32+j, 65+j, 0) if j else (8388608, 8388608, 1)
            capacity = 4096+j
            parts.append(q(n, left, right, capacity, flags, 0, 0, 0)+label+body)
            row = q(length, n, left, right, memory, capacity, flags, 0)+label
            segments.extend([(base+64+128*j, row), (length, body),
                             (length+n, bytes(align(length+n, 16)-length-n))])
            state[2048+64*j:2072+64*j] = q(source, length, memory)
            source += 128+n
            length = align(length+n, 16)
            memory += align(capacity, 4096)+4096
        segments.append((base, b'HIAMOD01'+q(len(widths), 0, memory, 128, 16859136, 0, 0)))
    elif i in (664, 671):
        if i == 671:
            widths = [106747, 193819, 317502, 35336, 194298]
            prefix, length = b'HBPWPK01'+q(*widths), 8656
            parts = [sample(w, j, k) for j, w in enumerate(widths)]
        else:
            widths = [226033, 262876, 297702, 856378]
            prefix, length = b'HBLPPK01'+q(*widths, 0), 5216
            need(nested is not None and len(nested) == widths[-1], 'worker extent')
            parts = [sample(w, j, k) for j, w in enumerate(widths[:-1])] + [nested]
        for part in parts:
            pos = align(length, 16)
            segments.extend([(length, bytes(pos-length)), (pos, part)])
            length = pos+len(part)
    else:
        raise ValueError(i)
    return prefix + b''.join(parts), length, segments, bytes(state)


def verify(i, out, n, segments):
    # Fixed code spans are regression pins from a separate interpretation of
    # literal data in these sources. No behavioral claim is made about them.
    spans = []
    for a, b, stamp in FIXED[i]:
        need(sha256(out[a:b]).hexdigest() == stamp, ('opaque region', i, a, b))
        spans.append((a, b))
    for a, expected in [(0, header(n))]+segments:
        b = a+len(expected)
        need(out[a:b] == expected, ('format', i, a, b))
        if a != b:
            spans.append((a, b))
    pos = 0
    for a, b in sorted(spans):
        need(a == pos < b, ('coverage', i, pos, a, b))
        pos = b
    need(pos == n and out[n:] == b'Z'*19, 'exact extent')


def pack_case(check, i, k, nested=None):
    packet, size, segments, state = descriptor(i, k, nested)
    budget = 40_000_000 if i in (664, 671) else 3_000_000
    pattern = {270: 'table', 285: 'bundle', 774: 'bundle', 605: 'view', 671: 'worker', 664: 'port'}
    label = 'registry' if k == 3 else f'{pattern[i]}-{k}'
    n, out, work = check(i, label, packet, bytes(size)+b'Z'*19, bytes(STATE), 'positive', budget)
    need(n == size and work == state, ('layout', label))
    verify(i, out, n, segments)
    for suffix, raw, count, code in [('short', packet[:-1], size, BAD),
                                     ('size', packet, size-1, SMALL)]:
        ret, output, after = check(i, label+'-'+suffix, raw, bytes(count), bytes(STATE), 'reject', budget)
        need(ret == code and not any(output), ('rejection', i, suffix))
        expected = bytearray(state)
        if suffix == 'short':
            if i == 605:
                expected[256:] = bytes(STATE-256)
            elif i in (285, 774):
                start = 2048 + (int.from_bytes(packet[8:16], 'little')-1)*64
                expected[start:] = bytes(STATE-start)
        need(after == expected, ('rejection state', i, suffix))
    return bytes(out[:size])


def registry(check):
    # No tasks exist. Operate only on a table of synthetic typed keys.
    model, state = bytearray(STATE), bytes(STATE)
    model[:24] = b'HRTKST02'+q(15, 1)
    model[72:80], model[120:128] = q(256), q(1)
    total, active, pos = 0, 0, 256
    keys, replies = {}, []
    cases = [(1, 7), (1, '7'), (1, -61), (1, 7), (2, '7'), (2, '7'), (2, -61), (2, 7)]
    for seq, (op, key) in enumerate(cases, 1):
        tag = 2 if isinstance(key, str) else 1
        raw = json.dumps(key).encode()
        body = raw if op == 1 else b'{"requestId":'+raw+b'}'
        packet = bytearray(b'HRTKRQ02'+q(op, 15, 0, 0, 0, 256+len(body), 0)
                           + b'HRCJR001'+q(op)+bytes(240)+body)
        code, num, flags = 0, 0, 0
        if op == 1:
            packet[104:112], packet[144:160] = q(tag), q(256, len(body))
            total += 1
            width = align(112+len(body), 8)
            if key in keys:
                old, _ = keys[key]
                model[old+16:old+24] = q(0)
                active -= 1
            model[pos:pos+24] = q(width, total, 1)
            model[pos+64:pos+80] = q(tag, len(body))
            model[pos+112:pos+112+len(body)] = body
            keys[key] = (pos, total)
            active += 1
            pos += width
            code, num, flags = 1, total, 1
        else:
            packet[80:88], packet[240:256] = q(101), q(256, len(body))
            model[128:152] = q(320+body.index(b':')+1, len(raw), tag)
            if key not in keys:
                code = 3
            else:
                old, num = keys.pop(key)
                active -= 1
                model[old+16:old+32], model[old+56:old+64] = q(0, 1), q(1)
                code, flags = 2, 34
        model[16:24], model[40:80], model[88:96] = q(1+total), q(active, total, 0, total, pos), q(seq)
        expected = b'HRTKRS02'+q(code, 15, num, 0, 0, flags, 0, active, total, 0, total,
                                  pos, 0, 0, 0, 0, seq, 0, 0, 0, 1, 0, 0)
        role = 'control' if seq in (4, 6) else 'positive'
        n, out, state = check(540, f'key-{seq}', bytes(packet), bytes(192), state, role)
        need(n == 192 and out == expected and state == model, ('registry', seq))
        replies.append(bytes(out))
    need(not keys and not active, 'live keys')
    n, out, work = check(540, 'truncated', bytes(packet[:-1]), bytes(192), state, 'reject')
    need(n == BAD and not any(out) and work == state, 'short frame')
    return replies


def exercise(check):
    for k in range(3):
        pack_case(check, 270, k)
        pack_case(check, 605, k)
    replies = registry(check)
    for k, count in enumerate((1, 3, 4, len(replies))):
        current = pack_case(check, 285, k, replies)
        historical = pack_case(check, 774, k, replies)
        prefix = 64 + 128*count
        need(len(current) == len(historical)+160, 'layout delta')
        need(current[8912+prefix:] == historical[8752+prefix:], 'composed body')
    for k in range(2):
        worker = pack_case(check, 671, k)
        pack_case(check, 664, k, worker)

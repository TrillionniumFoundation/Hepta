"""Construct all inputs, byte expectations and roles without the HIA interpreter."""
from struct import pack, pack_into
from catalog import need
from chain_math import q, compact

IDS = (178, 183, 187, 192, 205, 546, 547, 548, 549)
GATES = IDS
SUPPORT = ()
BAD = 0xffffffff
WAIT = 0xfffffffd
MORE = 0xfffffff0

# Byte constants transcribed from the original f8 tables. Never decoded as commands.
LITERALS = tuple(bytes.fromhex(x) for x in (
    '73797374656d63746c',
    '2d2d75736572',
    '73686f77',
    '2d2d6e6f2d7061676572',
    '2d2d70726f70657274793d4c6f616453746174652c41637469766553746174652c53756253746174652c556e697446696c6553746174652c526573756c742c4d61696e5049442c457865634d61696e5374617475732c4465736372697074696f6e2c496e766f636174696f6e4944',
    '2d2d',
))


def metadata(k):
    """Explicit byte offsets in the 256-byte input and 224-byte result."""
    record, final = bytearray(256), bytearray(224)
    ino, size, links, mode = 2**32+k, 1024*k+1, 3*k, 0o100600
    pack_into('<II', record, 0, 4095, 4096)
    pack_into('<IIIH', record, 16, links, 22, 33, mode)
    pack_into('<QQQ', record, 32, ino, size, k*8)
    dev = [n+k for n in (0x1234, 0x5678, 0x89ab, 0xbcde)]
    pack_into('<IIII', record, 128, *dev)

    def number(major, minor):
        return ((major & 0xfffff000) << 32 | (major & 4095) << 8 |
                (minor & 0xffffff00) << 12 | (minor & 255))

    pack_into('<8sQQQQQQIII', final, 0, b'PJRSMR01', 0, 0, 1, number(*dev[2:]),
              ino, links, mode, 22, 33)
    pack_into('<QQQQ', final, 72, number(*dev[:2]), size, 4096, k*8)
    pack_into('<Q', final, 176, 4095)
    for j, dest in enumerate((104, 184, 136, 120)):
        seconds, nanos = 4_000_000_001+j, 900-100*j+k
        pack_into('<QI', record, 64+16*j, seconds, nanos)
        pack_into('<QQ', final, dest, seconds, nanos)
    return bytes(record), bytes(final)


def case(i, name, src, result, out=b'', *, role='positive', write=None, watch=()):
    if result == BAD:
        role = 'reject'
    elif result in (WAIT, MORE):
        role = 'handoff'
    return i, name, src, result, out, role, write, watch


def records(k, left, right, label):
    key = b'/'+left+b'/jobs'
    outer = b'PJODQ001'+q(1, len(key))+bytes(40)+key
    row = b'PJAUMQ01'+q(1, 0, len(key))+bytes(32)+key
    yield case(187, 'outer-row', outer, MORE, watch=[
        (264, q(1, 0, 0, 4160, len(outer), 4096, 64)), (4160, row)])
    effect = b'PJAUMFX1'+q(1, 1, 513+len(key), len(key), 511)
    yield case(178, 'inner-row', row, WAIT, watch=[(96, effect), (512, key)])
    ack = b'PJAUMR01'+bytes(24)
    yield case(178, 'inner-done', row[:8]+q(2)+row[16:], 32, ack, write=[(144, q(1))])
    yield case(187, 'outer-done', outer, 32, b'HRCFGM01'+bytes(24),
               write=[(320, q(1, 32, 0, 0, 32, 0)), (4096, ack)])
    message = compact({'host': left.decode(), 'job_id': right})
    frame = b'PJLOQ001'+q(0, 0, len(left), len(message), 0, 0)+left+message
    out = b'PJLOR001'+q(0, len(message), 0)+message
    yield case(192, 'pass', frame, len(out), out)
    start = b'PJRSMQ01'+q(1, k, 0, len(label))+bytes(24)+label
    again = start[:8]+q(2)+start[16:]
    record, final = metadata(k)
    yield case(205, 'map-start', start, WAIT, watch=[
        (128, b'PJRSMFX1'+q(1, 5)), (1024, label)])
    yield case(205, 'map-prepare', again, WAIT, write=[(192, q(1, 0, 0))],
               watch=[(128, b'PJRSMFX1'+q(2, 1, 0, 1024, len(label), (k-1)*256, 4095))])
    yield case(205, 'map-record', again, WAIT,
               write=[(192, q(1, 0, 0, 256)), (256, record)],
               watch=[(128, b'PJRSMFX1'+q(3, 6))])
    yield case(205, 'map-done', again, 224, final, write=[(192, q(1, 0, 0, 0))])


def windows(names):
    for batch in (names, [b'q@1', b's.2', b'X_3']):
        src = b'SVCRQ001'+q(len(batch))
        out = b'SVCRP001'+q(len(batch))
        for label in batch:
            out += q(len(src)+8, len(label))
            src += q(len(label))+label
        yield case(548, 'ranges', src, len(out), out)
    limit = 15*10**9
    for dt, allowed in [(0, 3*10**9), (12*10**9, 3*10**9), (12*10**9+1, 3*10**9-1),
                        (limit-1, 1), (limit, 0), (limit+1, 0)]:
        out = b'SVCBR001'+q(int(not allowed), allowed, max(0, limit-dt))
        role = 'positive' if allowed else 'control'
        yield case(548, 'window', b'SVCBG001'+q(81, 81+dt), 32, out, role=role)
    yield case(548, 'backward', b'SVCBG001'+q(12, 11), BAD)


def opaque(names):
    a, _, b, c, d, e = LITERALS
    for label in names:
        n = 263+len(label)
        frame = b'HSDCMD01'+q(9, 6, 0, 6, n, 0, 0)+a+b'\0'
        for word in (a, b, c, d, e, label):
            frame += pack('<Q', len(word))+word+b'\0'
        need(len(frame) == n, 'literal layout')
        offsets = b'HSCMLY01'+q(112, 64, 6, 0, 6, n, 0, 82, 100, 113, 132, 251, 262)
        yield case(546, 'offsets', frame, 112, offsets)
        packet = b'SVCMD001'+q(len(label), 0, 3)+bytes(48)+label
        yield case(547, 'fields', packet, 64, b'HRWRR001'+q(0, n)+bytes(40)+frame)
    packet = b'HSDCMD01'+q(4, 2, 1, 6, 99, 0, 0)+b'tile\0'
    for letter in b'pqr':
        packet += q(1)+bytes([letter, 0])
    yield case(546, 'synthetic', packet, 88, b'HSCMLY01'+q(88, 64, 2, 1, 6, 99, 0, 77, 87, 97))


def render(names):
    scopes = ['system', 'user']
    for position, label in enumerate(names):
        details = ['a\nbα', 'line "2"'][position]
        lines = b'MainPID=42\nLoadState=loaded\nActiveState=active\nSubState=running\n'
        header, text, observations = b'SVCOBS01'+q(len(label)), label, []
        for idx, scope in enumerate(scopes):
            active = idx == position
            status = lines if active else b'LoadState=not-found\n'
            stderr = details if active else ''
            header += q(0, 0, len(status), len(stderr.encode()))
            text += status+stderr.encode()
            fields = dict(sorted(line.split('=', 1) for line in status.decode().splitlines()))
            observations.append(dict(exit_code=0, observation_complete=True, properties=fields,
                                     properties_truncated=[], scope=scope, stderr=stderr,
                                     stderr_truncated=False))
        answer = compact(dict(exit_code=0, name=label.decode(), observations=observations,
                              properties=observations[position]['properties'],
                              properties_truncated=[], resolution='unique', resolution_complete=True,
                              scope=scopes[position], stderr=details, stderr_truncated=False))
        yield case(549, 'render', header+text, len(answer), answer)


def checks():
    yield from records(1, b'A', 'B', b'tile')
    yield from records(2, b'Oh', 'Bee', b'cell-09')
    for n in (13, 26):
        raw = b'PJSCQ001'+q(1, 0, n, 128, 0)+bytes(128)
        yield case(183, 'threshold', raw, 48, b'PJNRR001'+q(0, 1, 0, 8, n//26))
    field = b'0123456789abcdef'*4
    raw = b'PJSCQ001'+q(2, 1, 26, 128, 1)+field+bytes(64)
    yield case(183, 'field', raw, 104, b'PJNRR001'+q(0, 2, 1, 64)+field)
    names = [b'tile', b'tile-2']
    yield from windows(names)
    yield from opaque(names)
    yield from render(names)
    for i in IDS:
        yield case(i, 'short', b'bad', BAD)

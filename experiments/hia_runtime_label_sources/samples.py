"""Read-only byte labels. No system lookups or name resolution by the host."""
from struct import pack, unpack_from

IDS = ALL = (283, 396, 416)
STREAM = (283, 396)
SUPPORT = ()
ABI = {'f0': ['readbuf', 'mutbuf', 'mutbuf', 'u32']}
OUT, BAD, MORE = 4096, 0xffffffff, 0xfffffff0
WORK = {283: 65536, 396: 1053696, 416: 65536}
CASES = (('blue', '/pages'), ('group/note', '/pages/'), ('例//橙', '/样本'),
         ('violet🙂.txt', '/text/'), ('/other/title', '/unused'))


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def q(*args):
    return pack('<'+'Q'*len(args), *args)


def run(check, i, tag, value, names):
    wide = i == 283
    request = (b'HRCANQ02'+q(2, len(value)) if wide else
               b'HRCNLQ01'+q(1, len(value), 0, 0, 0, 0, 0))+value
    seq = 0
    before = bytes(WORK[i])

    def reply(op, part):
        nonlocal before, seq
        seq += 1
        _, state = check(i, tag+'-'+str(seq), request, MORE, b'', 'handoff', tag, seq == 1, before)
        update = bytearray(state)
        if wide:
            need(state[256:264] == b'HRCANA02', 'tag')
            n, kind, idle, offset, size = unpack_from('<QQQQQ', state, 264)
            need(n == seq and kind == op and not idle and state[304:352] == bytes(48), 'sequence')
            need(4096 <= offset < offset+size <= len(state) and state[offset:offset+size] == part,
                 ('name', i, tag, seq))
            if op == 5:
                # Only the branch type is present in this synthetic tree.
                update[536:544] = q(0x4000)
            update[320:344] = q(seq, 22 if op == 4 else 0, 0)
        else:
            fields = b'HFLKEYFX'+q(seq, 2, 2048, len(part), 3072, 1023)+bytes(72)
            need(state[512:640] == fields and state[2048:2049+len(part)] == part+b'\0',
                 ('name', i, tag, seq))
            update[568:624] = q(0, 22, 0, 0, 0, 1, 0)
        before = bytes(update)

    for prefix in names:
        reply(4 if wide else 2, prefix)
        if wide and prefix != names[-1]:
            reply(5, prefix)
    data = names[-1]
    header = b'HRCANR02'+q(0, 0, 0, len(data)) if wide else b'HRCNLR01'+q(0, len(data), 0)
    expected = header+data
    status = 40 if wide else len(expected)
    result, _ = check(i, tag+'-done', request, status, expected, 'positive', tag, False, before)
    return result[len(header):]


def exercise(check):
    for j, (leaf, base) in enumerate(CASES):
        label, parent = leaf.encode(), base.encode()
        source = b'HRSOLQ02'+q(2, len(label), len(parent), 0, 0, 0)+label+parent
        want = label if label.startswith(b'/') else parent.rstrip(b'/')+b'/'+label
        result = b'HRSOLR02'+q(0, 0, 0, 0, 0, 0, len(want), 0, 0, 0, 0)+want
        tag = 'item'+str(j)
        path = check(416, tag, source, 96, result)[96:]
        tokens = [x for x in want.split(b'/') if x]
        prefixes = [b'/'+b'/'.join(tokens[:k+1]) for k in range(len(tokens))]
        left = run(check, 283, tag, path, prefixes)
        right = run(check, 396, tag, path, prefixes)
        need(left == right == prefixes[-1], tag)
    check(416, 'short', source[:-1], BAD, b'', 'reject')
    for i in STREAM:
        bad = b'HRCANQ02'+q(2, 5)+b'/red' if i == 283 else b'HRCNLQ01'+q(1, 5)+bytes(40)+b'/red'
        check(i, 'short', bad, BAD, b'', 'reject', 'short', True, bytes(WORK[i]))

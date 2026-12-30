"""Independent input and expected byte calculations for fixed in-memory line edits."""
from dataclasses import dataclass
import json
from struct import pack, unpack_from

BAD = (1 << 32)-1
MORE = 0xffffffe0
OUT, WORK = 4096, 65536
TITLE = b'notes'
LINE = b'one\ntwo\nthree\n'
ABI = {'f0': ['readbuf', 'mutbuf', 'mutbuf', 'u32']}


def q(*values):
    return pack('<'+'Q'*len(values), *values)


def words(data, start, count):
    return unpack_from('<'+'Q'*count, data, start)


def frame(tag, *values):
    if len(tag) != 8:
        raise ValueError(tag)
    return tag + q(*values)


def mark(index, line):
    h = 2166136261
    for b in line:
        h = ((h ^ b)*16777619) & 0xffffffff
    h ^= h >> 16
    return f'{index}:{(h ^ (h >> 8)) & 255:02x}'.encode()


@dataclass(frozen=True)
class Example:
    name: str
    edits: tuple
    before: bytes = LINE
    conflict: bool = False
    stale: bool = False


# Tuple (start, end, text). A zero end means insertion after the given anchor.
EXAMPLES = (
    Example('insert', ((1, 0, 'entry'),)),
    Example('shrink', ((1, 2, 'eins'),)),
    Example('delete', ((2, 2, ''),)),
    Example('unicode', ((2, 2, '中'),), '红\n绿\n蓝\n'.encode()),
    Example('crlf', ((1, 0, 'line'),), LINE.replace(b'\n', b'\r\n')),
    Example('multi', ((2, 0, 'X\nY'),)),
    Example('stale', ((2, 0, 'X'),), stale=True),
    Example('double', ((1, 1, 'bye'), (2, 0, 'new'))),
    Example('duplicate', ((2, 0, 'x'), (2, 0, 'y')), conflict=True),
    Example('overlap', ((1, 1, 'x'), (1, 2, 'y')), conflict=True),
)


def lines(raw):
    return raw.replace(b'\r\n', b'\n').splitlines()


def formatted(key, raw, count, normalize=False):
    canonical = raw.replace(b'\r\n', b'\n')
    output = canonical if normalize else raw
    return frame(key, 0, count, 2 if b'\r\n' in raw else 1, 1, len(lines(raw)),
                 len(canonical), len(raw), len(output), 0)+output


def packets(ex):
    old = lines(ex.before)
    actions, records, resolved = [], [], []
    for number, (i, j, value) in enumerate(ex.edits):
        label = b'2:00' if ex.stale else mark(i, old[i-1])
        end = mark(j, old[j-1]) if j else None
        op = b'replace' if j else b'insert'
        actions.append(dict(start=label.decode(), end=end.decode() if end else None,
                            content=value, operation=op.decode()))
        a = frame(b'HIAEP001', 2, len(label), 0)+label
        b = frame(b'HIAEP001', 2, len(end), 0)+end if end else b''
        payload = value.encode()
        fields = q(1, 1, 1, bool(j), 1, len(op), len(a), len(b), len(payload))
        records.append(fields+op+a+b+payload)
        tag = 2 if j else 1
        resolved.append(q(number, tag, tag, i, j, len(payload))+payload)
    text = json.dumps(dict(path=TITLE.decode(), operations=actions),
                      sort_keys=True, separators=(',', ':')).encode()
    request = frame(b'HBPRQ002', len(text), 0)+text
    params = frame(b'HBPRR002', 0, len(TITLE), len(text), len(actions), 0, 0, 0)+TITLE+text
    wrapped = frame(b'HBAPRR01', 0, 1, len(TITLE), 1, len(params), *([0]*10))+TITLE+params
    table = b''.join(bytes([len(row)])+row for row in old)
    desc, body = b''.join(records), b''.join(resolved)
    source = frame(b'HBPLAN01', 1, 1, len(old), len(actions), len(TITLE), len(table),
                   len(desc), 0, 0)+TITLE+table+desc
    packed = frame(b'HBPIR002', 0, len(source), len(old), len(actions), 0, 0, 0)+source
    plan = frame(b'HBPLR001', 0, len(actions), len(body), 0, 0)+body
    if ex.stale:
        details = (b'No operations were applied to notes: 1 of 1 have stale or invalid targets:\n'
                   b'op 0: '+mismatch(old))
        plan = frame(b'HBPLR001', 1, 0, len(details), 0, 0)+details
    return request, params, wrapped, packed, plan


def listing(rows):
    return [mark(i, text)+b'|'+text for i, text in enumerate(rows, 1)]


def result(ex):
    old = lines(ex.before)
    if ex.conflict:
        if ex.name == 'duplicate':
            reason = b'operation 0 and 1 both insert after '+mark(2, old[1])
        else:
            def description(k):
                i, j, _ = ex.edits[k]
                return b'(replace "'+mark(i, old[i-1])+b'-'+mark(j, old[j-1])+b'")'
            reason = (b'operation 0 '+description(0)+b' and 1 '+description(1)+
                      b' have overlapping ranges')
        message = b'Conflicting operations: '+reason
        n = len(ex.before)
        return frame(b'HBAPLR01', 1, 0, 1, 1, len(old), n, n, 0, len(message))+message
    # Apply disjoint edits from the end so all anchors refer to the same original.
    after = old.copy()
    for i, j, text in sorted(ex.edits, reverse=True):
        after[i-1 if j else i:j or i] = text.encode().splitlines()
    sep = b'\r\n' if b'\r\n' in ex.before else b'\n'
    return formatted(b'HBAPLR01', sep.join(after)+sep, len(ex.edits))


def difference(ex, after):
    old, new = lines(ex.before), lines(after)
    rows = listing(new)
    hunks = []
    for i, j, text in ex.edits:
        left, right = (i-1, j) if j else (i, i)
        added = len(text.splitlines())
        begin, end = max(0, left-2), min(len(new), left+added+2)
        block = ([b'...'] if begin else []) + rows[begin:left]
        if j:
            minus = b'-'+mark(i, old[i-1])
            if i == j:
                minus += b' (1 line)'
            else:
                minus += b'..'+mark(j, old[j-1])+f' ({j-i+1} lines)'.encode()
            block.append(minus)
        block.extend(b'+'+row for row in rows[left:left+added])
        block.extend(rows[left+added:end])
        if end < len(new):
            block.append(b'...')
        delta = added-(right-left)
        if delta:
            block.append(b'shift: lines after '+mark(right, old[right-1])+f' {delta:+d}'.encode())
        hunks.append(b'\n'.join(block))
    text = b'\n---\n'.join(hunks)
    current = frame(b'HBDIFR02', 0, len(text), len(hunks), len(old), len(new), len(text)+64, 0)+text
    legacy = frame(b'HBDIFR01', len(text), 0, 0)+text
    return current, legacy


def mismatch(old):
    return (b'Line id "2:00" does not match: line 2 is now "'+mark(2, old[1])+
            b'". Current content:\n'+b'\n'.join(listing(old))+
            b'\n\nRetry with these ids, or view start=1 end=3 for more.')


def dependencies(ex, number):
    """Expected child-call order and wire images for the fixed examples only."""
    old, raw = lines(ex.before), ex.before
    if number == 1:
        endpoints = [n for i, j, _ in ex.edits for n in (i, j) if n]
        unique = {}
        for n in endpoints:
            label = b'2:00' if ex.stale else mark(n, old[n-1])
            tag = label.split(b':')[1]
            unique[n] = tag
            request = frame(b'HIAEP001', 2, len(label), 0)+label
            yield 2, request, frame(b'HIAEPR01', 2, n, int.from_bytes(tag, 'little'))
        for n, tag in unique.items():
            rows = tag+b''.join(bytes([len(s)])+s for s in old)
            request = frame(b'HLINE001', 1, n, len(old), len(tag), len(rows), 0, 0)+rows
            if ex.stale:
                message = mismatch(old)
                yield 3, request, frame(b'HLINER01', 1, 0, 0, len(message))+message
            else:
                yield 3, request, frame(b'HLINER01', 0, n, 0, 0)
        return
    if number != 4 or ex.stale:
        raise ValueError('unexpected edit')
    yield 5, frame(b'HEDIT001', 1, len(raw), 0, 0, 0)+raw, formatted(b'HEDRES01', raw, 0, True)
    if not ex.conflict:
        records = []
        # These fixtures end with a newline. Offsets use the normalized line table.
        ends = [0]
        for line in old:
            ends.append(ends[-1]+1+len(line))
        for i, j, text in ex.edits:
            data = text.encode()
            if j:
                if data:
                    data += b'\n'
                records.append(q(2, ends[i-1], ends[j], len(data))+data)
            else:
                records.append(q(1, i, 1, len(data))+data)
        records.append(q(3, 0, 0, 0))
        request = frame(b'HEDIT001', 0, len(raw), len(records), 0, 0)+raw+b''.join(records)
        yield 5, request, formatted(b'HEDRES01', result(ex)[80:], len(records))

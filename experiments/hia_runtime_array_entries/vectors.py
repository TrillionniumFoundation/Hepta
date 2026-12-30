"""Pure in-memory workloads. Generate all expected status words and outputs."""
from struct import pack, unpack_from
from difflib import SequenceMatcher

BAD = (1 << 32) - 1
SIZE = BAD - 1
MISSING = (1 << 64) - 1
ABI = {'f0': ['readbuf', 'mutbuf', 'mutbuf', 'u32']}


def q(*values):
    return pack('<'+'Q'*len(values), *values)


def words(data, offset, count):
    return unpack_from('<'+'Q'*count, data, offset)


def frame(tag, *values):
    if len(tag) != 8:
        raise ValueError(tag)
    return tag+q(*values)


def vector(items):
    return b''.join(q(len(s))+s for s in items)


def mark(n, line):
    code = 2166136261
    for b in line:
        code = ((code ^ b) * 16777619) & 0xffffffff
    code ^= code >> 16
    return f'{n}:{(code ^ (code >> 8)) & 255:02x}'.encode()


def line_delta(before, after):
    # Fixed unambiguous inputs with unique lines, differing at most in a single hunk.
    changes, listing = [], []
    for kind, a, b, x, y in SequenceMatcher(None, before, after, autojunk=False).get_opcodes():
        if kind == 'equal':
            changes.extend(q(0, p, j) for p, j in zip(range(a, b), range(x, y), strict=True))
            listing.extend(mark(j+1, after[j])+b'|'+after[j] for j in range(x, y))
            continue
        if kind in ('replace', 'delete'):
            if b-a != 1:
                raise ValueError('one removed line')
            changes.append(q(1, a, MISSING))
            listing.append(b'-'+mark(a+1, before[a])+b' (1 line)')
        if kind in ('replace', 'insert'):
            changes.extend(q(2, MISSING, j) for j in range(x, y))
            listing.extend(b'+'+mark(j+1, after[j])+b'|'+after[j] for j in range(x, y))
    header = f'[changed since your last view: {int(before != after)} hunk(s), {len(after)} lines now]'
    rendered = header.encode()+(b'\n'+b'\n'.join(listing) if before != after else b'')
    return q(1, len(changes))+b''.join(changes), q(1)+rendered


def deltas():
    before = [b'a', b'b', b'c']
    for key, after in [('same', before), ('remove', before[1:]),
                       ('add', [b'a', b'b', b'y', b'c']), ('change', [b'a', '桥'.encode(), b'c'])]:
        for op, expected in enumerate(line_delta(before, after), 1):
            raw = frame(b'HRTDLT01', op, 500 if op == 1 else 0, 0, len(before), len(after), 0, 0)
            yield key+'-'+str(op), raw+vector(before+after), expected
    for label, data in [('partial', b'a\r\nb\nc'), ('complete', '红\r\n绿\n'.encode()),
                        ('blank', b'\nword\n\n'), ('single', b'single')]:
        normalized = data.replace(b'\r\n', b'\n')
        lines = normalized.split(b'\n')
        if not lines[-1]:
            lines.pop()
        for op, expected in [(4, normalized), (5, q(len(lines))+vector(lines))]:
            raw = frame(b'HRTDLT01', op, 0, 0, 1, 0, 0, 0)+vector([data])
            yield label+'-'+str(op), raw, expected
    yield 'short', raw[:-1], BAD


def cache():
    """Drive the in-memory HVCSTA01 state using an independent ordered map."""
    history = {}
    for key, op, name, value in [
        ('new', 0, '', ''), ('add', 2, 'a', 'α'), ('hit', 1, 'a', ''),
        ('missing', 1, 'b', ''), ('append', 2, 'b', '乙'), ('unicode', 1, 'b', ''),
        ('replace', 2, 'a', 'changed'), ('remove', 4, 'b', ''), ('after', 1, 'b', ''),
        ('retained', 1, 'a', ''), ('clear', 5, '', ''), ('empty', 1, 'a', ''),
    ]:
        k, v = name.encode(), value.encode()
        req = frame(b'HVCACH01', op, 0, len(k), len(v), 0)+k+v
        if op == 2:
            history.pop(k, None)
            history[k] = v
        elif op == 4:
            history.pop(k)
        elif op == 5:
            history.clear()
        hit = op == 1 and k in history
        response = history[k] if hit else b''
        body = b''.join(q(len(a), len(b))+a+b for a, b in history.items())
        state = frame(b'HVCSTA01', 1, 64+len(body), len(history), 0, 0, 0, 0)+body
        yield key, req, frame(b'HVCAR001', hit, len(response), 0)+response, state
    yield 'short', req[:-1], BAD, state


def unicode_values():
    # For this subset of scalars, Unicode simple folding has the same peers
    # as one-scalar casefold equivalence. No normalization step is assumed.
    import unicodedata as ud
    chars = 'Kk中 -2σя_ü😊'
    wanted = {ch.casefold(): [] for ch in chars}
    for value in range(0x110000):
        if 0xd800 <= value <= 0xdfff:
            continue
        key = chr(value).casefold()
        if key in wanted:
            wanted[key].append(value)
    for op in (5, 4):
        for ch in chars:
            data = frame(b'HRGUNI01', op, 8, 0, ord(ch))
            if op == 5:
                expected = q(ud.category(ch).startswith('L'), ch.isalnum())
            else:
                others = [n for n in wanted[ch.casefold()] if n != ord(ch)]
                expected = q(len(others), *others)
            yield f'kind-{op}-u{ord(ch)}', data, expected
    yield 'short', data[:-1], BAD

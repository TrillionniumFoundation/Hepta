"""Deterministic byte-level oracles for a fixed set of pure text transformations."""
from dataclasses import dataclass
from struct import pack
import re
import json

BAD = (1 << 32) - 1
MASK = (1 << 64) - 1


def q(*values):
    return pack('<' + 'Q'*len(values), *values)


def frame(tag, *numbers):
    if len(tag) != 8:
        raise ValueError(tag)
    return tag + q(*numbers)


@dataclass(frozen=True)
class Case:
    index: int
    label: str
    data: bytes
    expected: bytes | int
    denied: bool = False
    returned: int | None = None


def lines():
    for i in (394, 777):
        for version in (b'1', b'2'):
            for name, txt in [('wide-space', '\u300014\t'), ('signed', '-5'),
                              ('suffix', ' 13:Cf '), ('large', '456789:01')]:
                raw = txt.encode()
                head, sep, tail = txt.strip().partition(':')
                expected = frame(b'HIAEPR0'+version, 1+bool(sep), int(head) & MASK,
                                 int.from_bytes(tail.lower().encode(), 'little'))
                request = frame(b'HIAEP00'+version, 2, len(raw), 0)+raw
                yield Case(i, name+'-v'+version.decode(), request, expected)
            yield Case(i, 'length-v'+version.decode(), request[:-1], BAD, True)

    for i in (395, 778):
        for index, count, clamp in [(-3, 5, False), (-1, 20, False), (7, 30, True),
                                    (-6, 5, True), (601, 600, True), (0, 6, False)]:
            raw = frame(b'HLINE001', 3 if clamp else 2, index & MASK, count, 0, 0, 0, 0)
            if index == 0:
                msg = b'Line numbers are 1-indexed, use 1 for first line'
                yield Case(i, 'zero', raw, frame(b'HLINER01', 1, 0, 0, len(msg))+msg, True)
                continue
            pos = count+index+1 if index < 0 else index
            resolved = max(1, min(pos, count))
            yield Case(i, 'line'+str(index), raw, frame(b'HLINER01', 0, resolved,
                                                        int(resolved != pos), 0))
        yield Case(i, 'extra-data', raw+b'?', BAD, True)


def edited(raw, requests, normalize=False):
    return frame(b'HEDIT001', int(normalize), len(raw), len(requests), 0, 0)+raw+b''.join(
        q(kind, begin, end, len(payload))+payload for kind, begin, end, payload in requests)


def edit():
    original = 'abc\r\n你好\naaa\n'.encode()
    plain = original.replace(b'\r\n', b'\n')
    for i in (329, 775):
        tests = [
            ('preserve', [], False, original, 1),
            ('unix', [], True, plain, 1),
            ('insert', [(1, 1, 1, b'car')], False, original.replace(b'\r\n', b'\r\ncar\n'), 1),
            ('prepend', [(1, 0, 0, b'start')], False, b'start\n'+original, 0),
            ('replace', [(2, 4, 10, b'new')], False, original.replace('你好'.encode(), b'new'), 1),
            ('two-edits', [(2, 1, 2, b'xy'), (1, 2, 1, b'line')], False,
             plain.replace(b'abc', b'axyc').replace(b'aaa', b'line\naaa'), 1),
        ]
        for label, ops, norm, output, flag in tests:
            expected = frame(b'HEDRES01', 0, len(ops), 1, flag, output.count(b'\n'),
                             len(output.replace(b'\r\n', b'\n')), len(original) if norm else len(output),
                             len(output), 0)+output
            yield Case(i, label, edited(original, ops, norm), expected)
        req = edited(b'a\nb\nc\n', [(1, 2, 0, b'r\n')])
        inserted = b'a\nb\nr\nc\n'
        yield Case(i, 'from-extract', req, frame(b'HEDRES01', 0, 1, 1, 0, 4, 8, 8, 8, 0)+inserted)
        yield Case(i, 'short', edited(original, [(1, 1, 0, b'hi')])[:-1], BAD, True)


def diagnostic():
    reason = {'invalid start byte': 1, 'invalid continuation byte': 2, 'unexpected end of data': 3}
    for i in (647, 654):
        for name, raw in [('ascii', b'plain'), ('multibyte', '图符🍎'.encode()),
                          ('start', b'X\x81A'), ('continuation', b'\xe2\x82C'),
                          ('truncated', b'ABC\xef\xbd')]:
            try:
                raw.decode('utf-8')
                expected = frame(b'HUTFD001', 0, 0, 0, 0, 0, len(raw), 0)
            except UnicodeDecodeError as err:
                msg = f'UnicodeDecodeError: {err}'.encode()
                expected = frame(b'HUTFD001', 3, err.start, err.end, reason[err.reason],
                                 len(msg), len(raw), len(msg))+msg
            yield Case(i, name, frame(b'HUTFQ001', len(raw))+raw, expected, len(expected) > 64)
        yield Case(i, 'length', frame(b'HUTFQ001', 1)+b'xy', BAD, True)


def mark(n, raw):
    """Public text display convention, 8-bit folded FNV-1a line label."""
    x = 2166136261
    for b in raw:
        x = (x ^ b)*16777619 & 0xffffffff
    x ^= x >> 16
    return f'{n}:{(x ^ (x >> 8)) & 255:02x}'.encode()


def labeled(n, line):
    return mark(n, line)+b'|'+line


def matches():
    for name, text, needle, new, all_hits in [
        ('single', b'ace\nbdf\nccc\n', b'bdf', b'BA', False),
        ('many', b'ace\nbdf\nccc\n', b'c', b'X', True),
        ('byte-offset', '雪\n花\n月\n'.encode(), '月'.encode(), '月亮'.encode(), False),
        ('shifting', b'a+b\nb=a\na=b\n', b'b', b'bd', True)
    ]:
        raw = frame(b'HLSTMQ01', 1, len(text), len(needle), len(new), all_hits, 0, 0)+text+needle+new
        offsets = [m.start() for m in re.finditer(re.escape(needle), text)]
        first = text[:offsets[0]].count(b'\n')
        result = frame(b'HLSTMR01', 0, 2 if all_hits else 1, 0, len(needle), len(new),
                       len(offsets), first, 1, 1, 0, 0, 0, 0, 0, 0)+needle+new+q(*offsets)
        yield Case(599, name, raw, result)

        after = text.replace(needle, new)
        old_lines, new_lines = text.splitlines(), after.splitlines()
        if all_hits:
            positions = [text[:o].count(b'\n') for o in offsets]
            listed = b', '.join(mark(k+1, new_lines[k]) for k in positions)
            msg = f'Replaced {len(offsets)} occurrences. Replacements start at: '.encode()+listed
        else:
            chunks = [labeled(k+1, line) for k, line in enumerate(new_lines)]
            chunks[first] = b'-'+mark(first+1, old_lines[first])+b' (1 line)\n+'+chunks[first]
            msg = b'\n'.join(chunks)
        request = frame(b'HLSRDQ01', len(text), len(after), len(result), 0, 0, 0, 0)+text+after+result
        yield Case(600, name, request, frame(b'HLSRDR01', len(msg), 0, 0)+msg)
    yield Case(599, 'short', raw[:-1], BAD, True)
    yield Case(600, 'short', request[:-1], BAD, True)


def extract():
    for key, data in [('terminated', b'A\nB\nC\n'), ('partial', b'a\nb\nc'),
                      ('utf8', '中文\n🙂\n'.encode())]:
        chunks = data.splitlines()
        count = len(chunks)
        ended = data.endswith(b'\n')

        def source(mode, a=0, b=0, c=0, extra=b''):
            return frame(b'HEXDATA1', mode, a, b, c, 0, len(data), len(extra), 0, 0, 0, 0)+data+extra

        yield Case(345, key+'-count', source(5), q(count, ended))
        selected = b''.join(line+b'\n' for line in chunks[:2])
        listing = b'\n'.join(labeled(k+1, row) for k, row in enumerate(chunks[:2]))
        expected = frame(b'HEXSEL01', 2, count, int(ended and count == 2), len(selected),
                         len(listing), 0, 0)+selected+listing
        yield Case(345, key+'-first-two', source(2, 1, 2), expected)
        label = mark(2, chunks[1])[2:]
        packed = label+b''.join(bytes([len(row)])+row for row in chunks)
        address = frame(b'HLINE002', 1, 2, count, 2, len(packed), 0, 0)+packed
        request = source(1, 2, 2, int.from_bytes(label, 'little'))
        yield Case(345, key+'-line', request, address)
        yield Case(347, key+'-line', address, frame(b'HLINER01', 0, 2, 0, 0))

    data = b'a\nb\nc\n'
    append = frame(b'HEXDATA1', 3, 2, 0, 0, 0, len(data), 2, 0, 0, 0, 0)+data+b'r\n'
    yield Case(345, 'to-editor', append, edited(data, [(1, 2, 0, b'r\n')]))
    bad = frame(b'HEXDATA1', 2, 3, 2, 0, 0, len(data), 0, 0, 0, 0, 0)+data
    yield Case(345, 'descending', bad, BAD, True)
    yield Case(347, 'trailing', address+b'x', BAD, True)


def diffs():
    before = b'a\nb\nc\n'
    old = before.splitlines()
    for name, start, end, new in [('insert', 1, 0, b'd\n'), ('shrink', 1, 2, b'z\n'),
                                  ('replace', 2, 2, '松\n'.encode()), ('remove', 1, 1, b'')]:
        kind = 2 if end else 1
        edit = q(0, kind, kind, start, end, len(new))+new
        plan = frame(b'HBPLR001', 0, 1, len(edit), 0, 0)+edit
        # Insertion follows start. A replacement consumes the inclusive range.
        left = start - int(kind == 2)
        right = end or start
        fresh = new.splitlines()
        rows = old[:left]+fresh+old[right:]
        after = b''.join(line+b'\n' for line in rows)
        change = [labeled(k+1, line) for k, line in enumerate(rows[:left])]
        if end:
            removed = mark(start, old[left])
            if start == end:
                removed += b' (1 line)'
            else:
                removed += b'..'+mark(end, old[end-1])+f' ({end-start+1} lines)'.encode()
            change.append(b'-'+removed)
        for k, line in enumerate(rows[left:], left):
            change.append((b'+' if k < left+len(fresh) else b'')+labeled(k+1, line))
        delta = len(rows)-len(old)
        if delta:
            change.append(b'shift: lines after '+mark(right, old[right-1])+f' {delta:+d}'.encode())
        text = b'\n'.join(change)
        lengths = len(before), len(after), len(plan)
        body = before+after+plan
        legacy = frame(b'HBDIFF01', *lengths, 0, 0, 0, 0)+body
        current = frame(b'HBDFQ002', 0, *lengths, 0, 0, 0)+body
        yield Case(268, name, legacy, frame(b'HBDIFR01', len(text), 0, 0)+text)
        prefix = frame(b'HBDIFR02', 0, len(text), 1, len(old), len(rows), 64+len(text), 0)
        # v2 returns the header length, writes the payload past that header.
        yield Case(262, name, current, prefix+text, returned=64)
    yield Case(268, 'short', legacy[:-1], BAD, True)
    yield Case(262, 'short', current[:-1], BAD, True)


def render():
    for code, pattern, lo, hi, message in [
        (5, 'a[abc', 1, 2, 'unclosed character class'),
        (12, 'a\\j', 1, 3, 'unrecognized escape sequence'),
        (22, '(', 0, 1, 'unclosed group'),
        (23, ')', 0, 1, 'unopened group'),
    ]:
        try:
            re.compile(pattern)
        except re.error as err:
            if err.pos != lo:
                raise ValueError(pattern)
        else:
            raise ValueError(pattern)
        req = frame(b'HVRGE001', code, len(pattern), lo, hi, 0, 0, 0, 0, 0)+pattern.encode()
        underline = ' '*lo+'^'*(hi-lo)
        msg = f'Invalid regex pattern: regex parse error:\n    {pattern}\n    {underline}\nerror: {message}'
        yield Case(613, 'format-'+str(code), req, msg.encode())
    yield Case(613, 'short', req[:-1], BAD, True)

    data = 'one\n桥\nthird\n'.encode()
    chunks = data.splitlines()
    for start, end in ((1, 2), (2, 3), (1, 3)):
        req = frame(b'HVIEW001', 2, 27, start, end, len(data), len(data), 0, 0, 0, 0, 0)+data+data
        selected = [labeled(k+1, chunks[k]) for k in range(start-1, end)]
        if end < len(chunks):
            selected.append(b'[... 1 more lines, 3 total]')
        elif start > 1:
            selected.append(b'[end of file, 3 lines total]')
        msg = b'\n'.join(selected)
        expected = frame(b'HVIEWR01', 0, len(msg), 0, 0, 1, start, end, len(chunks), len(chunks),
                         0, 4, len(data), len(msg), 0, 0)+msg
        yield Case(614, f'lines-{start}-{end}', req, expected)
    yield Case(614, 'short', req[:-1], BAD, True)


def endpoint(value):
    if value is None:
        return b''
    if isinstance(value, int):
        return frame(b'HIAEP001', 0, 0, value)
    return frame(b'HIAEP001', 2, len(value), 0)+value.encode()


def batch_json():
    title = b'notes'
    for i in (267, 767):
        for op, start, end, content in [('insert', 2, None, 'x'), ('replace', 1, 2, 'new'),
                                         ('replace', '1:ed', 3, '你')]:
            action = dict(operation=op, content=content, start=start, end=end)
            text = json.dumps(dict(operations=[action], path=title.decode()),
                              sort_keys=True, separators=(',', ':')).encode()
            body = frame(b'HBPRR002', 0, len(title), len(text), 1, 0, 0, 0)+title+text
            a, b, payload = endpoint(start), endpoint(end), content.encode()
            for enabled in (0, 1):
                original = b'a\nb\nc\n' if enabled else b''
                chunks = original.splitlines()
                editor = b''
                if enabled:
                    editor = frame(b'HEDRES01', 0, 0, 1, 1, len(chunks), len(original),
                                   len(original), len(original), 0)+original
                req = frame(b'HBPIQ002', enabled, len(body), len(editor), 0, 0, 0, 0)+body+editor
                data = b''.join(bytes([len(line)])+line for line in chunks)
                desc = q(1, 1, bool(a), bool(b), 1, len(op), len(a), len(b), len(payload))+op.encode()+a+b+payload
                plan = frame(b'HBPLAN01', enabled, 1, len(chunks), 1, len(title), len(data),
                             len(desc), 0, 0)+title+data+desc
                expected = frame(b'HBPIR002', 0, len(plan), len(chunks), 1, 0, 0, 0)+plan
                yield Case(i, f'{op}-{start}-{enabled}', req, expected, returned=64)
        yield Case(i, 'short', req[:-1], BAD, True)

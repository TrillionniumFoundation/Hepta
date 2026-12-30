"""Fixed, local data formats. Each vector supplies an independently calculated answer."""
from dataclasses import dataclass, field
from struct import pack
import json

IDS = (368, 542, 606, 644, 653)
TAGS = {644: b'HBRDS001', 653: b'HMDSR001'}
WORK = {368: 8192, 542: (1 << 20)+512, 606: 16384, 644: 16384, 653: 16384}
ABI = {'f0': ['readbuf', 'mutbuf', 'mutbuf', 'u32']}
OUT, BAD = 1024, 0xffffffff
GOOD_JSON = (
    ('scalar', '123.125e-2'),
    ('line-breaks', ' [ true, \n false , null, -9 ] '),
    ('unicode', '{"文本":"你好","数组":[1,2]}'),
    ('escapes', r'{"quote":"a\"b","emoji":"\ud83c\udf31","newline":"\n"}'),
    ('nested', '{"points":[{"x":1,"y":0},{"x":-2,"y":4}]}'),
)
BAD_JSON = (
    ('comma', '[1,]', 'trailing comma'),
    ('value', '{"x":}', 'expected value'),
    ('multiline', '{\n  "a":[1,\n    ]\n}', 'trailing comma'),
    ('wide', '{"样本":}', 'expected value'),
    ('space', '  x', 'expected value'),
    ('tail', '[]  3', 'trailing characters'),
    ('quote', '"ab', 'EOF while parsing a string'),
    ('empty-array', '[', 'EOF while parsing a list'),
    ('empty-value', '{"k":', 'EOF while parsing a value'),
    ('missing-colon', '{"k" 42}', 'expected '+chr(96)+':'+chr(96)),
)
CODES = {22:'Invalid argument', 33:'Numerical argument out of domain',
         34:'Numerical result out of range', 75:'Value too large for defined data type',
         84:'Invalid or incomplete multibyte or wide character'}


def need(condition, detail):
    if not condition:
        raise ValueError(detail)


def q(*values):
    return pack('<'+'Q'*len(values), *values)


def frame(tag, *values):
    need(len(tag) == 8, tag)
    return tag+q(*values)


def json_vector(text, reason=None):
    data = text.encode()
    raw = frame(b'HSJERQ01', 1, len(data))+data
    try:
        json.loads(text)
    except json.JSONDecodeError as error:
        need(reason is not None, text)
        # These three EOF cases end in the unfinished item. The HIA contract
        # reports the last consumed byte, even for an unterminated string.
        eof = reason.startswith('EOF ')
        before = text if eof else text[:error.pos]
        row = before.count('\n')+1
        column = len(before.rsplit('\n', 1)[-1].encode())+int(not eof)
        msg = f'{reason} at line {row} column {column}'.encode()
        return raw, frame(b'HSJERR01', 1, 2 if eof else 1, row, column, len(msg), 0, 0)+msg
    need(reason is None, text)
    return raw, frame(b'HSJERR01', *([0]*7))


def value(tag, data):
    return frame(tag, 3, 0, 1, 0, len(data), 0, len(data))+data


@dataclass
class History:
    """Reference model for a stack per key and an independent arrival queue."""
    active: bool = False
    entries: list = field(default_factory=list)
    arrivals: list = field(default_factory=list)
    frozen: bool = False

    def length(self):
        return sum(len(data) for key, data in self.entries)

    def state(self):
        if not self.active:
            return bytes(WORK[368])
        items = b''.join(q(len(k), len(v))+k+v for k, v in self.entries)
        queue = b''.join(q(len(k))+k for k in self.arrivals)
        header = frame(b'HHISTA01', 1, 64+len(items)+len(queue), len(self.entries),
                       len(self.arrivals), self.length(), self.frozen, 64+len(items))
        raw = header+items+queue
        need(len(raw) <= WORK[368], 'history size')
        return raw.ljust(WORK[368], b'\0')

    def remove_first(self, key):
        for i, (label, _) in enumerate(self.entries):
            if label == key:
                self.entries.pop(i)
                break

    def step(self, op, key=b'', data=b'', limit=0):
        status, payload = 0, b''
        if op == 0:
            need(not self.active, 'start')
            self.active = True
        elif op == 4:
            self.active = self.frozen = False
            self.entries.clear()
            self.arrivals.clear()
        elif op == 3:
            self.frozen = True
        elif self.frozen:
            status = 3
        elif op == 1:
            if sum(label == key for label, _ in self.entries) == 10:
                self.remove_first(key)
            self.entries.append((key, data))
            self.arrivals.append(key)
            while self.length() > limit and len(self.arrivals) > 1:
                self.remove_first(self.arrivals.pop(0))
        elif op == 2:
            status = 2
            for i in reversed(range(len(self.entries))):
                if self.entries[i][0] == key:
                    _, payload = self.entries.pop(i)
                    status = 1
                    break
        else:
            raise ValueError('unhandled history operation')
        raw = frame(b'HHISTQ01', op, limit, len(key), len(data), 0, 0, 0)+key+data
        expected = frame(b'HHISTR01', status, len(payload), self.length(), len(self.entries),
                         len(self.arrivals), self.frozen, 0)+payload
        role = 'control' if op in (0, 3, 4) else 'reject' if status > 1 else 'positive'
        return raw, expected, role


def histories(check, messages):
    state = History()

    def act(name, *params):
        previous = state.state()
        raw, reply, role = state.step(*params)
        return check(368, name, raw, reply, role, previous, state.state())[64:]

    act('begin', 0)
    # Feed the real formatter outputs into a single-key stack, cross the
    # ten-item limit and pop all ten in reverse order. Arrival records remain.
    key = '文本'.encode()
    need(len(messages) == 12, 'message count')
    for k, msg in enumerate(messages):
        act(f'push-{k}', 1, key, msg, 4096)
    for k in reversed(range(2, len(messages))):
        need(act(f'pop-{k}', 2, key) == messages[k], 'stack payload')
    act('empty', 2, key)
    act('clear-stack', 4)
    act('begin-mixed', 0)
    mixed = [(b'a', b'1', 100), (b'b', b'22', 100), (b'c', b'333', 100),
             (b'a', b'4444', 9), (b'b', b'55555', 8)]
    for k, (label, data, limit) in enumerate(mixed):
        act(f'budget-{k}', 1, label, data, limit)
    act('evicted', 2, b'a')
    need(act('kept', 2, b'b') == b'55555', 'budget')
    act('zero-budget', 1, key, '数'.encode(), 0)
    act('freeze', 3)
    act('frozen-pop', 2, key)
    act('frozen-push', 1, key, b'later', 80)
    act('reset', 4)


def exercise(check):
    # check returns the measured bytes on live replay. No direct reads from
    # local files, external error strings or preloaded history are used here.
    for label, text in GOOD_JSON:
        check(542, label, *json_vector(text))
    messages = []
    for label, text, reason in BAD_JSON:
        packet, expected = json_vector(text, reason)
        msg = check(542, label, packet, expected, 'reject')[64:]
        wrapped = []
        for index, tag in TAGS.items():
            wrapped.append(check(index, label, value(tag, msg), b'ValueError: '+expected[64:]))
        need(wrapped[0] == wrapped[1], 'value format')
        messages.append(wrapped[len(messages) % 2])
    for i, tag in TAGS.items():
        data = '数值\n超限'.encode()
        check(i, 'utf8-lines', value(tag, data), b'ValueError: '+data)
        check(i, 'short', value(tag, data)[:-1], BAD, 'reject')
    for code in (*CODES, 700, 4095):
        label = f'number-{code}'
        meaning = CODES.get(code, f'Unknown error {code}').encode()
        tail = f' (os error {code})'.encode()
        plain = check(606, label, frame(b'HVERQ001', code), meaning+tail)
        for i, tag in TAGS.items():
            header = f'OSError: [Errno {code}] '.encode()
            full = check(i, label, frame(tag, 3, 0, 3, code, 0, 0, 0), header+meaning)
            need(full[len(header):] == plain[:-len(tail)], 'number format')
        if code in (33, 4095):
            messages.append(plain)
    check(542, 'short', json_vector('[1]')[0][:-1], BAD, 'reject')
    check(606, 'short', frame(b'HVERQ001', 22)[:-1], BAD, 'reject')
    histories(check, messages)

"""End-to-end batch edits against synthetic arrays only."""
from hashlib import sha256
import importlib.util
import struct
import sys

IDS = (269,)
SUPPORT = (259, 260, 262, 263, 266, 267, 268, 329, 368, 394, 395, 402, 603)
ALL = tuple(sorted(IDS+SUPPORT))
STREAM = (259, 260, 266, 269, 368, 402, 603)
ABI = {'f0': ['readbuf', 'mutbuf', 'mutbuf', 'u32']}
OUT, BAD, MORE = 4096, 0xffffffff, 0xffffffe0
WORK = {i: 65536 for i in ALL}
CONFIG = '83a4ca2597561891c5b6e1ac732905022eb63b680e8412a78c66c8a2456d7324'
TEXT = 'bfc07800a0de53494f73207f244eff3fac26b051baa3e51c7a79e0e882eaabec'
ARRAYS = '0dd7ba4d8bdd8b87177589804aefff6d4ac1ee30112429b5a585762f5c994f96'
child = refs = arrays = None


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def load_model(folder, text, prior):
    global child, refs, arrays

    def load(path, name, stamp):
        need(sha256(path.read_bytes()).hexdigest() == stamp, (name, 'model'))
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        return module

    child = load(folder/'samples.py', 'typed', CONFIG)
    refs = load(text/'oracle.py', 'fixed_text', TEXT)
    arrays = load(prior.with_name('samples.py'), 'fixed_reads', ARRAYS)
    need(child.WORK[260] == WORK[260] and arrays.WORK[402] == WORK[402], 'workspace')


def q(*args):
    return struct.pack('<'+'Q'*len(args), *args)


def words(raw, at, count):
    return struct.unpack_from('<'+'Q'*count, raw, at)


def nested(check, i, label, raw, expected, calls):
    number = {266: 1, 259: 4}[i]
    state = bytearray(WORK[i])
    state[-136:-120] = q(3, number)
    for seq, (wanted, packet, output) in enumerate(calls, 1):
        prefix = label+'-'+str(seq)
        _, work = check(i, prefix, raw, MORE, b'', 'dependency', label, seq == 1, bytes(state))
        need(work[-256:-248] == b'HIACAL01' and work[-136:-120] == q(3, number), prefix)
        n, slot, src, at, size, dst, target, cap = words(work, WORK[i]-248, 8)
        need(n == seq and src == dst == 2 and slot == wanted and work[-184:-144] == bytes(40),
             ('sequence', prefix))
        need(24576 <= at < at+size <= target < target+cap <= WORK[i]-256 and cap <= OUT,
             ('bounds', prefix))
        request = work[at:at+size]
        need(request == packet and len(output) <= cap, ('child', prefix, request[:96], packet[:96]))
        answer = check({2: 394, 3: 395, 5: 329}[slot], prefix, request, len(output), output, 'dependency')
        state = bytearray(work)
        state[target:target+len(answer)] = answer
        state[-184:-144] = q(0, len(answer), seq, 1, 0)
    out, _ = check(i, label+'-done', raw, len(expected), expected,
                   'dependency', label, not calls, bytes(state))
    return out


def run(check, ex):
    key, source, count, name = refs.TITLE, ex.before, len(ex.edits), ex.name
    table = {key: source}
    request, params, _, packed, plan = refs.packets(ex)
    record = packed[-words(packed, 120, 1)[0]:]

    def parent(i, label, packet, number, body, before, role):
        if i == 260:
            return check(i, label, packet, number, body, 'dependency', name,
                         label.endswith('-begin'), before)
        return check(i, label, packet, number, body, 'dependency'), None

    outer = child.Run(parent, name)
    typed = outer(263, 'parse', request, params, 64)
    envelope = b'HBBSPQ01'+q(1, 1, len(key), len(typed), 1, 0, 0)+key+typed
    first = b'HBPIQ002'+q(0, len(params), 0, 0, 0, 0, 0)+params
    ask = outer.begin(260, envelope, first)
    blank = b'HBPLAN01'+q(0, 1, 0, count, len(key), 0, len(record), 0, 0)+key+record
    pre = b'HBPIR002'+q(0, len(blank), 0, count, 0, 0, 0)+blank
    parsed = outer(267, 'plan', ask, pre, 64)
    expected = b'HFBWT001'+q(1, len(key), len(key), count, len(record), 1, 0)+key+key+record
    raw = outer.reply('forward', ask, parsed, 64, follow=expected)
    seq = target = limit = 0
    state = bytes(WORK[269])

    def acquire(kind, expected):
        nonlocal seq, target, limit, state
        seq += 1
        _, state = check(269, name+'-'+str(seq), raw, MORE, b'', 'handoff', name, seq == 1, state)
        n, op, at, size, target, limit = words(state, 264, 6)
        need(state[256:264] == b'HFBTCALL' and (n, op) == (seq, kind)
             and state[312:336] == bytes(24), ('frame', seq, n, op, state[256:264], state[312:336]))
        need(1024 <= at < at+size <= target < len(state), ('bounds', seq))
        item = state[at:at+size]
        need(item == expected, ('request', seq, item[:96], expected[:96]))
        return item

    def send(data):
        nonlocal state
        need(0 < len(data) <= min(limit, OUT) and target+len(data) <= len(state), ('reply', seq))
        before = bytearray(state)
        before[target:target+len(data)] = data
        before[312:336] = q(len(data), len(data), 1)
        state = bytes(before)

    def array(i, label, packet, number, payload, role, stream, start, prior):
        return check(i, label, packet, number, payload, 'dependency', stream, start, prior)

    def receive(op):
        data = acquire(6, b'HFLRIO01'+q(op, len(key))+bytes(40)+key)
        send(arrays.read_array(array, name+'-read'+str(seq), data, key, table[key], op))

    def marker(op):
        fields = q(1, 0, 1, len(key))+bytes(24)+key if op == 1 else q(op, 9)+bytes(40)
        acquire(1, b'HRLKSRV1'+fields)
        send(b'HRFLKR01'+q(op, 0, 9, int(op == 1), 0, 0, 0))

    def identity():
        acquire(2, b'HRLKKEY1'+q(1, len(key))+bytes(40)+key)
        send(b'HRLKY001'+q(1, len(key), 0)+key)

    def dep(i, step, packet, output, start=False):
        return check(i, name+'-'+step, packet, len(output), output, 'dependency',
                     name if i in STREAM else None, start)

    probe = acquire(9, blank)
    send(nested(check, 266, name+'-probe', probe, b'HBPLR001'+q(2, 0, 0, 0, 0), []))
    receive(1)
    marker(1)
    marker(3)
    receive(2)
    norm = acquire(8, b'HEDIT001'+q(1, len(source), 0, 0, 0)+source)
    send(dep(329, 'normalize', norm, refs.formatted(b'HEDRES01', source, 0, True)))
    item = acquire(9, packed[64:])
    send(nested(check, 266, name+'-resolve', item, plan, list(refs.dependencies(ex, 1))))
    if ex.stale:
        detail = plan[48:]
    else:
        item = acquire(12, b'HBACT001'+q(2, len(source), len(plan), 0, 0, 0, 0)+source+plan)
        calls = list(refs.dependencies(ex, 4))
        result = refs.result(ex)
        if not ex.conflict:
            after = result[80:]
            canon = after.replace(b'\r\n', b'\n')
            normal = calls[-1][1]
            calls.insert(1, (5, normal[:8]+q(1)+normal[16:],
                             refs.formatted(b'HEDRES01', after, count+1, True)))
            result = result[:64]+q(len(canon+after), 0)+canon+after
        send(nested(check, 259, name+'-apply', item, result, calls))
        detail = result[80:]
    failed = ex.stale or ex.conflict
    if not failed:
        receive(1)
        receive(2)
        identity()
        dep(368, 'begin', b'HHISTQ01'+bytes(56), b'HHISTR01'+bytes(56), True)
        item = acquire(3, b'HHISTQ01'+q(1, 1 << 26, len(key), len(source), 0, 0, 0)+key+source)
        send(dep(368, 'push', item, b'HHISTR01'+q(0, 0, len(source), 1, 1, 0, 0)))
        item = acquire(4, b'HRAWI001'+q(1, len(key), len(after))+bytes(32)+key+after)
        table[item[64:64+len(key)]] = item[64+len(key):]
        need(table == {key: after} and source != after, 'array update')
        send(b'HRAWR001'+bytes(24))
        identity()
        empty = b'HVCAR001'+bytes(24)
        dep(603, 'begin', b'HVCACH01'+bytes(40), empty, True)
        for step in (1, 3):
            item = acquire(5, b'HVCACH01'+q(step, 1, len(key), 0, 0)+key)
            send(dep(603, 'view'+str(step), item, empty))
        old = source.replace(b'\r\n', b'\n')
        lens, body = (len(old), len(canon), len(plan)), old+canon+plan
        current, legacy = refs.difference(ex, after)
        item = acquire(13, b'HBDIFF01'+q(*lens, 0, 0, 0, 0)+body)
        actual = dep(268, 'render', item, legacy)
        other = outer(262, 'diff', b'HBDFQ002'+q(0, *lens, 0, 0, 0)+body, current, 64)
        need(other[64:] == actual[32:], 'same listing')
        detail = actual[32:]
        send(actual)
    marker(5)
    marker(6)
    answer = b'HFBWR001'+q(int(failed), len(detail), 0)+detail
    done, last = check(269, name+'-done', raw, len(answer), answer,
                       'reject' if failed else 'positive', name, False, state)
    need(last[:8] == q(201) and last[256:264] == bytes(8), 'terminal')
    expected = b'HBBSPR01'+q(1, int(failed), len(detail))+detail
    reply = outer.reply('done', raw, done, len(done), expected=expected, seq=2)
    need(reply[32:] == done[32:] == detail != b'', name)
    if failed:
        need(table == {key: source}, 'unchanged')
    else:
        previous = dep(368, 'pop', b'HHISTQ01'+q(2, 0, len(key), 0, 0, 0, 0)+key,
                       b'HHISTR01'+q(1, len(source), 0, 0, 1, 0, 0)+source)
        need(previous[64:] == source and table[key] == after, 'old and new arrays')
    return raw


def exercise(check):
    for ex in refs.EXAMPLES[:7]:
        opening = run(check, ex)
    check(269, 'short', opening[:-1], BAD, b'', 'reject', 'short', True, bytes(WORK[269]))

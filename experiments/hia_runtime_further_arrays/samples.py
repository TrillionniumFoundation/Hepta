"""Two forward HIA replacements and two HIA restores over synthetic arrays."""
from hashlib import sha256
import importlib.util
from struct import pack, unpack_from

IDS = (625,)
SUPPORT = (329, 368, 397, 399, 402, 603)
ALL = tuple(sorted(IDS+SUPPORT))
STREAM = (368, 397, 399, 402, 603, 625)
ABI = {i: {'f16' if i == 397 else 'f0': ['readbuf', 'mutbuf', 'mutbuf', 'u32']} for i in ALL}
OUT, BAD, MORE = 4096, 0xffffffff, 0xffffffe0
WORK = {i: 65536 for i in ALL}
CREATE = '2eadb41425f5592685dc3f77bf3a626372b2b9b5bb334b0ad32a17aa13d4bb0b'
READ = '0dd7ba4d8bdd8b87177589804aefff6d4ac1ee30112429b5a585762f5c994f96'
create = arrays = None


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def load_model(prior, model):
    global create, arrays

    def load(path, name, expected):
        need(sha256(path.read_bytes()).hexdigest() == expected, name)
        spec = importlib.util.spec_from_file_location(name, path)
        ref = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(ref)
        return ref

    create = load(prior.with_name('samples.py'), 'composed', CREATE)
    arrays = load(model/'samples.py', 'byte_views', READ)


def q(*values):
    return pack('<'+'Q'*len(values), *values)


def run(check, case, key, initial, split):
    current = None
    history = []
    pushed = 0

    def dep(i, label, raw, n, want, role, stream, start=False, prior=None):
        nonlocal current
        result = check(i, label, raw, n, want, 'dependency', stream, start, prior)
        if i == 397 and role == 'positive':
            at = 513+len(key)
            current = result[1][at:at+len(initial)]
        return result

    create.run(dep, case, key, initial, split)
    need(current == initial, 'created')

    def read(name, kind, packet=None):
        expected = b'HFLRIO01'+q(kind, len(key))+bytes(40)+key
        value = arrays.read_array(dep, case+'-'+name, packet or expected, key, current, kind)
        return value

    def helper(i, name, packet, want, start=False):
        return check(i, case+'-'+name, packet, len(want), want, 'dependency',
                     case if i in STREAM else None, start)

    empty = b'HVCAR001'+bytes(24)
    get = b'HVCACH01'+q(1, 0, len(key), 0, 0)+key

    def cache(name, value):
        text = value  # Operation 2 takes an already prepared view. Here we keep its raw bytes.
        header = b'HVCAR001'+q(int(bool(text)), len(text), 0)
        helper(603, name, get, header+text)

    def edit(number, data):
        nonlocal current
        before = current
        suffix = b'\r\n' if before.endswith(b'\r\n') else b''
        end = len(before)-len(suffix)
        packet = b'HEDIT001'+q(0, len(before), 1, 0, 0)+before+q(2, 0, end, len(data))+data
        after = data+suffix
        expected = b'HEDRES01'+q(0, 1, 2 if suffix else 1, int(bool(suffix)), 1,
                                  len(after)-int(bool(suffix)), len(after), len(after), 0)+after
        label = 'edit'+str(number)
        current = helper(329, label, packet, expected)[80:]
        helper(603, label+'-view', b'HVCACH01'+q(2, 0, len(key), len(current), 0)+key+current, empty)
        cache(label+'-hit', current)

    def turn(name, save):
        nonlocal current, pushed
        label = case+'-'+name
        mode = 1 if save else 2
        raw = b'HFWRT001'+q(mode, 1, len(key))+bytes(32)+key
        seq = target = cap = 0
        state = bytes(WORK[625])

        def ask(kind, expected):
            nonlocal seq, target, cap, state
            seq += 1
            _, state = check(625, label+'-'+str(seq), raw, MORE, b'', 'handoff', label, seq == 1, state)
            count, op, pos, size, target, cap = unpack_from('<QQQQQQ', state, 264)
            need(state[256:264] == b'HFWRCALL' and (count, op) == (seq, kind)
                 and state[312:384] == bytes(72), ('descriptor', label, seq))
            need(4096 <= pos < pos+size <= target < target+cap == len(state), 'bounds')
            packet = state[pos:pos+size]
            need(packet == expected, ('handoff', label, seq))
            return packet

        def send(reply):
            nonlocal state
            need(0 < len(reply) <= cap, 'length')
            work = bytearray(state)
            work[target:target+len(reply)] = reply
            work[312:336] = q(len(reply), len(reply), 1)
            state = bytes(work)

        def marker(op):
            fields = q(1, 0, 1, len(key))+bytes(24)+key if op == 1 else q(op, 9)+bytes(40)
            ask(1, b'HRLKSRV1'+fields)
            send(b'HRFLKR01'+q(op, 0, 9, int(op == 1), 0, 0, 0))

        def identity():
            ask(2, b'HRLKKEY1'+q(1, len(key))+bytes(40)+key)
            send(b'HRLKY001'+q(1, len(key), 0)+key)

        failed = not save and not history
        if save:
            for kind in (1, 2):
                packet = ask(6, b'HFLRIO01'+q(kind, len(key))+bytes(40)+key)
                send(read(name+'-read'+str(kind), kind, packet))
            identity()
            request = ask(3, b'HHISTQ01'+q(1, 1 << 26, len(key), len(current), 0, 0, 0)+key+current)
            history.append(current)
            pushed += 1
            answer = b'HHISTR01'+q(0, 0, sum(map(len, history)), len(history), pushed, 0, 0)
            send(helper(368, name+'-push', request, answer))
            detail = b''
        else:
            marker(1)
            marker(3)
            identity()
            request = ask(3, b'HHISTQ01'+q(2, 0, len(key), 0, 0, 0, 0)+key)
            old = history.pop() if history else b''
            answer = b'HHISTR01'+q(2 if failed else 1, len(old), sum(map(len, history)),
                                    len(history), pushed, 0, 0)+old
            send(helper(368, name+'-pop', request, answer))
            if failed:
                detail = b'No more undo history for this file (up to 10 levels are stored per file).'
            else:
                request = ask(4, b'HRAWI001'+q(1, len(key), len(old))+bytes(32)+key+old)
                current = request[64+len(key):]
                send(b'HRAWR001'+bytes(24))
                identity()
                request = ask(5, b'HVCACH01'+q(3, 1, len(key), 0, 0)+key)
                send(helper(603, name+'-clear', request, empty))
                detail = b'Successfully undid the last edit to '+key
            marker(5)
            marker(6)

        answer = b'HFWTR001'+q(mode, int(failed), len(detail))+detail
        result, last = check(625, label+'-done', raw, len(answer), answer,
                             'reject' if failed else 'dependency' if save else 'positive', label, False, state)
        need(last[:8] == q(200) and result[32:] == detail, label)

    helper(368, 'begin', b'HHISTQ01'+bytes(56), b'HHISTR01'+bytes(56), True)
    turn('push1', True)
    edit(1, 'green 绿'.encode())
    first = current
    turn('push2', True)
    edit(2, 'violet 紫'.encode())
    need(len({initial, first, current}) == 3, 'distinct')
    for j, want in enumerate((first, initial), 1):
        tag = 'undo'+str(j)
        turn(tag, False)
        cache(tag+'-miss', b'')
        need(read(tag+'-verify', 2)[32:] == current == want, 'restore')
    turn('empty', False)
    need(current == initial and not history, 'preserved')


def exercise(check):
    for j, (key, data, split) in enumerate(create.DATA):
        run(check, 'record'+str(j), key.encode(), data.encode(), split)
    check(625, 'short', b'HFWRT001'+q(2, 1, 2)+bytes(32)+b'x', BAD,
          b'', 'reject', 'short', True, bytes(WORK[625]))

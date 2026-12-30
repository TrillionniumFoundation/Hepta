"""Deterministic in-memory source arrays for complete edit and extract replays."""
from hashlib import sha256
import importlib.util
import struct

IDS = (402,)
PARENTS = (342, 404)
SUPPORT = (329, 342, 343, 345, 347, 348, 368, 394, 404, 593, 594, 599, 600, 603)
ALL = tuple(sorted(IDS+SUPPORT))
STREAM = (342, 343, 368, 402, 404, 593, 603)
ABI = {'f0': ['readbuf', 'mutbuf', 'mutbuf', 'u32']}
OUT, BAD = 65536, 0xffffffff
WORK = {i: 65536 for i in ALL}
EDIT = '716012def2f5fd579b614ff5b454a31559a9e5836d71f2885acd16e94bbd1741'
EXTRACT = '2c1fa62c64ed18b20d665cf78060b057ea787f25c0f82ce478c66cea2256648e'
edit = extract = None


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def load_model(folder, text, prior):
    global edit, extract

    def load(path, name, stamp):
        need(sha256(path.read_bytes()).hexdigest() == stamp, (name, 'model'))
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        module.load_model(folder/'samples.py')
        need(all(module.WORK[i] == WORK[i] for i in module.ALL) and module.OUT == OUT, name)
        return module

    edit = load(text/'samples.py', 'fixed_text', EDIT)
    extract = load(prior.with_name('samples.py'), 'fixed_lines', EXTRACT)


def q(*args):
    return struct.pack('<'+'Q'*len(args), *args)


def read_array(check, name, raw, key, data, kind):
    need(raw == b'HFLRIO01'+q(kind, len(key))+bytes(40)+key, 'read frame')
    need(data and data.decode().encode() == data, 'UTF-8')
    before = bytes(WORK[402])
    count = 0

    def turn(meta, op, a=0, b=0, width=0, actual=b'', value=0):
        nonlocal count, before
        count += 1
        status, base, tag = ((0xffffffe8, 640, b'HMTAC001') if meta else
                             (0xfffffff0, 256, b'HFLRIOFX'))
        descriptor = tag+q(count, op, a, b, width)+bytes(48)
        _, work = check(402, f'{name}-{count}', raw, status, b'', 'handoff',
                        name, count == 1, before)
        need(work[base:base+96] == descriptor, ('descriptor', name, count))
        need(work[1024:1025+len(key)] == key+b'\0', 'label')
        state = bytearray(work)
        if actual:
            need(not meta and op == 8 and 0 < len(actual) <= width, 'content')
            state[b:b+len(actual)] = actual
        state[base+56:base+88] = q(len(actual), 0, value, 1)
        before = bytes(state)

    if kind == 2:
        turn(False, 4, 1024, len(key), value=1)
    turn(True, 0)
    if kind == 1:
        turn(False, 1, 1024, len(key), value=len(data))
    else:
        turn(False, 5, 1, value=len(data))
    turn(True, 1, 1)
    if kind == 2:
        start = (1032+len(key)) & ~7
        turn(False, 8, 1, start, len(data), data[:2])
        turn(False, 8, 1, start+2, len(data)-2, data[2:])
        turn(False, 8, 1, 768, 32)
        turn(False, 9, 1)
        need(before[start:start+len(data)] == data, 'full array')
    body = q(1) if kind == 1 else data
    want = b'HFLRO001'+q(kind, 0, len(body))+body
    role = 'positive' if kind == 2 else 'dependency'
    out, work = check(402, name+'-done', raw, len(want), want, role, name, False, before)
    need(work[:8] == q(100) and out[32:] == body, 'final')
    return out


def integrate(check, body, name, source, call):
    # The reviewed parent emits actual HFLRIO01 packets. Replace the scripted
    # response with the complete answer after checking the independent oracle.
    pending, counter = None, 0

    def nested(i, label, packet, number, payload, role='positive', stream=None, start=False, prior=None):
        nonlocal pending, counter
        if i in PARENTS and pending is not None:
            need(packet.startswith(b'HLTBCQ01') and packet[64:] == pending, 'in-memory reply')
            packet = packet[:64]+pending
            pending = None
        outcome = check(i, label, packet, number, payload, 'dependency', stream, start, prior)
        if i in PARENTS and role == 'handoff' and outcome[64:72] == b'HFLRIO01':
            actual = outcome[64:]
            kind = struct.unpack_from('<Q', actual, 8)[0]
            field = actual[64:]
            need(kind in (1, 2) and field in source, 'known array')
            counter += 1
            pending = read_array(check, name+'-read'+str(counter), actual, field, source[field], kind)
        return outcome

    call(nested)
    need(pending is None and counter == (4 if body == 404 else 6), 'all reads used')


def exercise(check):
    for index, value in enumerate(edit.child.WORDS):
        key = ('页'+str(index)).encode() if index % 2 else f'data-{index}'.encode()
        script, lines = 'change'+str(index), 'insert'+str(index)
        integrate(check, 404, script, {key: edit.child.TEXT},
                  lambda action: edit.run(action, script, key, value.encode()))
        source = (b'red\n' if index >= 2 else b'')+value.encode()+b'\nblue\ngreen\n'
        integrate(check, 342, lines, {key: source, b'lines': edit.child.TEXT},
                  lambda action: extract.run(action, lines, key, value.encode(), 1+index//2))

    short = b'HFLRIO01'+q(2, 4)+bytes(40)+b'til'
    check(402, 'short', short, BAD, b'', 'reject', 'short', True, bytes(WORK[402]))

"""Synthetic field-level examples. Data-shaped literals are never installed or used as settings."""
import json
from struct import pack, pack_into

ABI = {'f0': ['readbuf', 'mutbuf', 'mutbuf', 'u32']}
READERS = (222, 296, 297, 298, 299)
WRITERS = (221, 293, 294, 295)
RENDER = (167, 223, 310, 311, 312, 313, 314, 315, 458)
LISTS = (489, 490)
IDS = tuple(sorted(READERS + WRITERS + RENDER + LISTS))
PAIRS = ((221, 293), (222, 297), (223, 310))
OUT, BAD = 8192, 0xffffffff
WORK = {i: 524288 for i in IDS}
SCALARS = ((1, '雪🙂'), (1, 'ab"\n\t'), (2, True), (2, False), (3, 0), (3, 1048576))
FIELDS = (('blue', ('/tiles',)),
          ('/sample-13', ('/青', '/lake')),
          ('/fixture/α-🙂', ('/一', '/two', '/line-three')))


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def q(*values):
    return pack('<'+'Q'*len(values), *values)


def wire(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':')).encode()


def request(kind, data, mode=2):
    return b'HRCFGJ01' + q(mode, kind, 0, len(data)) + data


def object_for(name, labels):
    return dict(state_dir=name, controller_workspace_roots=list(labels), hosts={})


def image(value, kind):
    """Encode the known scalar and type-100 subset using independent offsets."""
    memory = bytearray(192 if kind != 100 else 576)

    def words(offset, *values):
        pack_into('<'+'Q'*len(values), memory, offset, *values)

    def text(node, string):
        payload = string.encode()
        words(node+32, len(memory), len(payload))
        memory.extend(payload)
        memory.extend(bytes(-len(memory) % 8))

    words(128, kind)
    if kind == 100:
        need(not value['hosts'] and value['controller_workspace_roots'], 'fixture scope')
        # Six linked typed records. Three optional values and the last record are empty.
        words(144, 192, 6)
        for j, code in enumerate((6, 206, 300, 302, 303)):
            words(192+64*j, code, 256+64*j)
        text(192, value['state_dir'])
        items = value['controller_workspace_roots']
        words(272, len(memory), len(items))
        for j, item in enumerate(items):
            head = len(memory)
            memory.extend(bytes(64))
            text(head, item)
            words(head, 6, len(memory) if j+1 < len(items) else 0)
    elif kind == 1:
        text(128, value)
    else:
        need(kind in (2, 3), kind)
        words(152, value)
    memory[:32] = b'HRCFGA01' + q(len(memory), 128, kind)
    return bytes(memory)


def message(tag, status, code, body):
    return tag + q(status, code, len(body)) + body


def exercise(check):
    sent = {}

    def emit(i, label, raw, answer, role='positive'):
        sent[i] = raw
        count = BAD if answer is None else len(answer)
        return check(i, label, raw, count, answer or b'', role)

    for i in READERS:
        for j, (kind, value) in enumerate(SCALARS):
            body = wire(value)
            emit(i, 'text-'+str(j), request(kind, body, 1), body)
            emit(i, 'image-'+str(j), request(kind, body), image(value, kind))
        emit(i, 'unsigned', request(3, b'-1'), None, 'reject')
        emit(i, 'wrong-type', request(3, b'true', 1), None, 'reject')

    for j, (name, labels) in enumerate(FIELDS):
        label = 'fields-'+str(j)
        obj = object_for(name, labels)
        data = wire(obj)
        images = [emit(i, label, request(100, data), image(obj, 100)) for i in READERS]
        need(all(a == images[0] for a in images), ('typed images', label))
        # All downstream requests use an actual reader's returned image.
        head = q(len(images[0])) + images[0]
        for i in WRITERS:
            value = emit(i, label, b'HRCFGI01'+q(2)+head, data)
            need(json.loads(value) == obj, ('round trip', label))
        for i in RENDER:
            doc = json.dumps(dict(hosts=list(obj['hosts'])), indent=2).encode()
            answer = message(b'HRCFGR01', 0, 0, doc)
            emit(i, label+'-summary', b'HRCFGV01'+q(2)+head, answer)
            if name.startswith('/'):
                code, text = 2, b'runtime config must declare at least one host'
            else:
                code, text = 1, b'controller state directory must be absolute'
            answer = message(b'HRCFGR01', 1, code, text)
            emit(i, label+'-diagnostic', b'HRCFGV01'+q(1)+head, answer, 'reject')
        for i in LISTS:
            doc = wire(dict(profiles=[], rea_full_parity=False))
            emit(i, label, b'HRCFGI01'+q(3)+head, message(b'HRCFGM01', 0, 0, doc))
    for i in IDS:
        emit(i, 'short', sent[i][:-1], None, 'reject')

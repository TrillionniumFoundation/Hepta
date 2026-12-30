"""Cross-check two closed HIA protocols over the same in-memory prefix tree."""
from struct import pack

IDS = STREAM = (321, 362)
SUPPORT = (416,)
ALL = tuple(sorted(IDS+SUPPORT))
ABI = {'f0': ['readbuf', 'mutbuf', 'mutbuf', 'u32']}
OUT, BAD, MORE = 4096, 0xffffffff, 0xfffffff0
WORK = {i: 65536 for i in ALL}
SAMPLES = (('pages', 'green'), ('pages', 'green/blue'), ('pages', 'leaf'),
           ('示例', '词/标题'), ('示例', '词/🙂'), ('texts', 'key/key/item'))


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def q(*words):
    return pack('<'+'Q'*len(words), *words)


def trace(check, i, tag, key, initial):
    # All edges in the model are ordinary byte strings. Slot IDs 1 and 2
    # denote the current and spare in-memory prefixes, respectively.
    alt = i == 362
    raw = (b'HFSPQ002'+q(1, len(key))+bytes(40) if alt else b'HMDIRQ01'+q(1, len(key)))+key
    tree = set(initial)
    steps, added = [], []
    before = bytes(WORK[i])
    seq = 0

    def event(kind, node=0, pos=0, part=b'', new=0, code=0):
        nonlocal seq, before
        seq += 1
        _, work = check(i, f'{tag}-{seq}', raw, MORE, b'', 'handoff', tag, seq == 1, before)
        update = bytearray(work)
        fields = (node, pos, len(part), 448 if kind == 3 else 0)
        if alt:
            if kind == 1:
                fields = (new, 2818048, 0, 0, 0, 0)
            elif kind == 2:
                fields = (node, pos, len(part), new, 2818048, 0)
            else:
                fields += (0, 0)
            op = 6 if kind == 4 else kind
            descriptor = b'HFSPFX02'+q(seq, 1, op, *fields)+bytes(48)
            need(work[512:640] == descriptor, ('declaration', tag, seq, work[512:640]))
            update[592:624] = q(int(kind in (1, 2) and not code), code, 0, 1)
        else:
            descriptor = b'HMDIRA01'+q(seq, kind, *fields)+bytes(40)
            need(work[256:352] == descriptor, ('declaration', tag, seq))
            update[320:344] = q(seq, code, 0 if code else new)
        observed = work[pos:pos+len(part)]
        need(observed == part and (not part or work[pos+len(part)] == 0), ('token', tag, seq))
        before = bytes(update)
        steps.append((kind, node, observed, new, code))

    event(1, new=1)
    at, slot, path = 4096, 1, ()
    for part in key[1:].split(b'/'):
        path += (part,)
        other = 3-slot
        if path not in tree:
            event(2, slot, at, part, other, 2)
            event(3, slot, at, part)
            tree.add(path)
            added.append(path)
        event(2, slot, at, part, other)
        event(4, slot)
        slot = other
        if alt:
            at += len(part)+1
    event(4, slot)
    if alt:
        expected = b'HFSPO002'+q(0, 1, int(bool(added)), 0, 0, 0, 0, 1, seq)
    else:
        expected = b'HMDIRR01'+q(0, 0, int(bool(added)), 0)
    output, _ = check(i, tag+'-done', raw, len(expected), expected,
                      'positive' if added else 'control', tag, False, before)
    need(output[24:32] == q(int(bool(added))), ('change flag', tag))
    return tree, tuple(added), steps


def exercise(check):
    existing = set()
    for j, (base, tail) in enumerate(SAMPLES):
        label, parent = tail.encode(), b'/'+base.encode()
        name = 'array'+str(j)
        src = b'HRSOLQ02'+q(2, len(label), len(parent), 0, 0, 0)+label+parent
        path = parent+b'/'+label
        want = b'HRSOLR02'+q(0, 0, 0, 0, 0, 0, len(path), 0, 0, 0, 0)+path
        key = check(416, name, src, 96, want, 'dependency')[96:]
        parts = tuple(path.lstrip(b'/').split(b'/'))
        prefixes = tuple(parts[:n+1] for n in range(len(parts)))
        for replay in (False, True):
            target = tuple(prefix for prefix in prefixes if prefix not in existing)
            need(bool(target) != replay, ('fixture', name))
            tag = name+('-again' if replay else '-first')
            first, second = (trace(check, i, tag, key, existing) for i in IDS)
            need(first == second, ('two implementations', tag))
            result, changes, _ = first
            need(changes == target and result == existing.union(prefixes), ('tree', tag))
            existing = result
    for i in IDS:
        head = b'HFSPQ002'+q(1, 5)+bytes(40) if i == 362 else b'HMDIRQ01'+q(1, 5)
        check(i, 'short', head+b'/red', BAD, b'', 'reject', 'short', True, bytes(WORK[i]))

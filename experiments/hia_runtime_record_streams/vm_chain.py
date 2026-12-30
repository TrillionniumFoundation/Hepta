"""Supplementary VM-only chain at index 640. Never appended to the native ledger."""
from argparse import ArgumentParser
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from compare import BASE, digest, fixed
from samples import (ABI, M, OUT, SAMPLES, WORK, collect, components, data_record,
                     json_bytes, metadata, need, packet, q, render, result, snapshot)

INFO = b'HINFQ001'
SIZE = {**WORK, 640: 9500000, 643: 8192}
TESTED = (635, 638, 640, 643, 650)


class Reference:
    def __init__(self, adapter, ledger):
        self.objects = {i: adapter.prepare(i, {'abi': ABI}) for i in TESTED}
        self.steps, self.calls, self.carry = 0, 0, {}
        for i, obj in self.objects.items():
            need(obj.image == ledger[i]['output'], i)

    def __call__(self, i, label, raw, answer, role='positive', stream=None, start=False):
        key = i, stream
        before = self.carry[key] if stream is not None and not start else bytes(SIZE[i])
        n, (_, out, w), steps = self.objects[i].reference('f0', [raw, bytes(OUT), before], 3000000)
        self.calls += 1
        self.steps += steps
        need(n == (64 if stream is not None else len(answer)), (i, label, n))
        need(out == answer.ljust(OUT, b'\0'), (i, label, bytes(out[:130])))
        if role == 'handoff':
            self.carry[key] = bytes(w)
        else:
            self.carry.pop(key, None)
        return bytes(out[:len(answer)])


def chain(check, index, title, word, size):
    name = 'item-'+str(index)
    leaf = components(check, name, title)
    path = ('/'+title).encode()
    number = 51+index
    info = packet(INFO, [1, 0, 1, 41, len(leaf), len(path)], leaf+path)
    record = data_record(word, size)
    version = f'1:2:{size}:3000000004:5000000006'.encode()
    body = bytes((17*k+index) % 256 for k in range(size))
    stats = dict(mode=word, sha256=digest(body), size=size, version=version.decode())

    def step(j, request, mode, op, value=0, cap=0, data=b''):
        expected = result(b'HINFR001', mode, min(j+1, 8), op, value, cap, data)
        return check(640, name+'-'+str(j), request, expected,
                     'positive' if j == 8 else 'handoff', name, j == 0)[64:]

    def answer(seq, body, number=None):
        return packet(INFO, [2, seq, len(body) if number is None else number], body)

    step(0, info, 2, 1, 41, data=packet(b'HBRDFD01', [1, 0, 2, 0, len(leaf)], leaf))
    # This one reply is synthetic. There is no backing file.
    first = result(b'HBRDS001', 0, 0, 0, body=json_bytes(stats))
    step(1, answer(1, first), 1, 1, 41, data=leaf+b'\0')
    step(2, answer(2, b'', number), 1, 2, number)
    step(3, answer(3, record, 0), 1, 2, number)
    vr = step(4, answer(4, record, 0), 2, 2, data=b'HSTVER01'+q(1, 1, 2, size, 3, 4, 5, 6))
    actual = check(643, name+'-version', vr, version)
    # The nested exchange carries the synthetic number separately in the outer frame.
    step(5, answer(5, actual), 2, 3, number, 1, packet(M, [1, 0, 1]))
    one = collect(check, 635, name, number, word, size)
    snap = snapshot(word)
    req = step(6, answer(6, one), 2, 3, 0, 2, packet(M, [1, 0, 2, 0, 0, len(snap)], snap))
    rendered = render(check, 635, name, req, word)
    step(7, answer(7, rendered), 1, 3, number)
    obj = dict(path=path.decode(), **stats, metadata=metadata(word))
    data = step(8, answer(8, b''), 0, 0, data=json_bytes(obj))
    need(json.loads(data) == obj and not check.carry, name)
    return dict(bytes=len(data), result_sha256=digest(data), case=index)


def main():
    cli = ArgumentParser(description=__doc__)
    for key in ('root', 'runtime', 'ledger', 'compiler', 'dispatch', 'scratch',
                'first', 'second', 'base', 'prior'):
        cli.add_argument('--'+key, type=lambda p: Path(p).resolve(strict=True), required=True)
    args = cli.parse_args()
    args.part, args.of = 0, 1
    sources = fixed(args.ledger, args.prior)
    need(digest((args.base/'business.py').read_bytes()) == BASE, 'adapter')
    sys.path.insert(0, str(args.base))
    import business as biz

    with biz.setup(args):
        oracle = Reference(biz.base, sources)
        first = packet(INFO, [1, 0, 1, 41, 5, 6], b'title/title')
        n, (_, reply, _), _steps = oracle.objects[640].reference(
            'f0', [first, bytes(1024), bytes(65536)], 3000000)
        required = 9442160
        need(n == 64 and reply == result(b'HINFR001', 4, 0, 0, required).ljust(1024, b'\0'),
             'workspace request')
        cases = [chain(oracle, j, *sample) for j, sample in enumerate(SAMPLES)]
        print(json.dumps(dict(vm_only=True, adds_to_ledger=0, cases=cases,
                              steps=oracle.steps+_steps, calls=oracle.calls+1,
                              requested_workspace=required, workspace=SIZE[640],
                              modules={i: sources[i]['source'] for i in TESTED}),
                         sort_keys=True, indent=2))


if __name__ == '__main__':
    main()

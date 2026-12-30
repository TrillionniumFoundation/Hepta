"""Compare pinned offline HIA modules, VM first, then direct x86-64."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from struct import pack
from samples import (ABI, IDS, OUTPUT, STATE, BUDGET, MIB, WINDOWS, ORIGINALS,
                     exercise, need)

BASE = 'd31d8aa9190d809d09428e853840f47fd023a02eba30b3b5bf63c784ae6fad34'
LEDGER = 'ee45475ba5236fea7641c7daa1f5730abb009d1708a1927a2c2556afaebc201a'
PRIOR = '11e1130f4ed67edb7dcdfff9071df444ba84b2165247b9eb73ad3d2612c018da'


def digest(data):
    return sha256(data).hexdigest()


def read(path, stamp):
    data = path.read_bytes()
    need(digest(data) == stamp, path.name)
    return [json.loads(line) for line in data.splitlines()]


def fixed(ledger, prior):
    sources = read(ledger, LEDGER)
    gap = read(prior, PRIOR)
    paths = {r['index']: r['path'] for r in gap}
    need(len(sources) == 791 and len(paths) == len(gap) == 382, 'inventory')
    for i in IDS:
        r = sources[i]
        need((r["source"], r["output"]) == ORIGINALS[i], 'identity')
        need(paths[i] == r['path'] and not r['elf'] and r['route'] == 'plain', i)
        need(all(other in paths for other, src in enumerate(sources)
                 if src['source'] == r['source']), ('source previously credited', i))
    return sources


MAX = 8*MIB
BUILDER = "01d157d7fc53532ace1f272ff20c1e39165b040154fcdfea5804eabe0ff73ad1"


def split(raw, state):
    need(len(state) == STATE, "state")
    ranges = []
    for pos in range(0, STATE, 4096):
        page = state[pos:pos+4096]
        if not page.strip(b"\0"):
            continue
        if ranges and sum(ranges[-1]) == pos:
            ranges[-1][1] += len(page)
        else:
            ranges.append([pos,len(page)])
    payload = bytearray(raw)
    restored = bytearray(STATE)
    for pos, width in ranges:
        payload.extend(state[pos:pos+width])
        restored[pos:pos+width] = payload[-width:]
    need(len(payload) <= MAX and restored == state, "prior extent or restore")
    return bytes(payload), ranges


def describe(size, index, ranges):
    need(index in range(len(WINDOWS)) and type(index) is int and 0 <= size <= MAX, "parameters")
    need(len(ranges) <= 2320, "span count")
    last = 0
    sent = size
    desc = bytearray(pack("<QQ",size,index))
    for start, width in ranges:
        sent += width
        need(width >= 1 and start >= last and start+width <= STATE and sent <= MAX, "range")
        last = start+width
        desc.extend(pack("<QQ",start,width))
    return bytes(desc)


def independent(size, index, ranges):
    """Independent layout from the flat borrowed-buffer calling convention."""
    describe(size,index,ranges)
    offset,width = WINDOWS[index]
    hx = bytes.fromhex

    def word(n):
        return pack("<I",n)

    # Keep the packet address. Advance the copy source past the packet.
    pre = hx("57 48 89 fe 48 81 c6")+word(size)
    for pos,length in ranges:
        pre += hx("4c 89 c7 48 81 c7")+word(pos)+hx("b9")+word(length)+hx("f3 a4")
    pre += hx("5f be")+word(size)+hx("b9")+word(OUTPUT)+hx("41 b9")+word(STATE)
    # Save the two destination addresses and keep the nested call aligned.
    pre += hx("52 41 50 48 83 ec 08 e8")
    # Return the entire ordinary output, the requested slice, then u32 status.
    end = hx("48 83 c4 08 5e 5f 48 81 c6")+word(offset)+hx("48 81 c7")+word(OUTPUT)
    end += hx("b9")+word(width)+hx("f3 a4 ab b8")+word(OUTPUT+width+4)+hx("c3")
    return pre+word(len(end))+end


def reference(t, packet, old):
    # This test needs a high but finite budget for the byte-wise clearing loop.
    # Keep the original VM and native container unchanged.
    from hepta.hia_program_runtime import _Machine, _Owner, _View
    need(t.idx in IDS and (t.row['source'],t.image) == ORIGINALS[t.idx], 'unreviewed source')
    need(len(packet) <= 64 and len(old) == STATE, 'extent')
    before = [bytearray(packet), bytearray(OUTPUT), bytearray(old)]
    machine = _Machine(t.program, BUDGET, MIB, None, 128)
    args = [_View(_Owner(-1-k, data), k != 0) for k, data in enumerate(before)]
    n, = machine.invoke(machine.functions['f0'], args)
    facts = machine.resources()
    need(before[0] == packet and facts.pop('loans_started') == facts.pop('loans_ended')
         and not any(facts.values()), 'VM memory')
    return n, bytes(before[1]), bytes(before[2]), machine.steps


class Windows:
    def __init__(self, adapter, compiler, ledger):
        self.entry = adapter.e.entry
        hia = (HERE/'slices.hepta.inc').read_bytes()
        image = self.entry.build(compiler, hia)
        need(digest(image) == BUILDER and self.entry.build(compiler, hia) == image, 'HIA adapter')
        self.builder = self.entry.private(self.entry.SCRATCH/'slices', image)
        self.ledger = ledger
        self.adapter = adapter

    def run(self, i):
        need(i in IDS, 'unreviewed index')
        a, b = (self.adapter.prepare(i, {'abi': ABI}) for _ in range(2))
        need(a.body == b.body and a.image == self.ledger[i]['output']
             and a.program.canonical_bytes == b.program.canonical_bytes, ('build', i))

        def check(label, raw, old, number, message, after, role):
            status, out, state, steps = reference(a, raw, old)
            need(status == number and out == message.ljust(OUTPUT, b'\0') and
                 state == after, ('computed result', i, label))
            wire, ranges = split(raw, old)
            expected = []
            statusword = pack('<I',status)
            for obj in (a, b):
                parts = []
                for j, (start, width) in enumerate(WINDOWS):
                    desc = describe(len(raw), j, ranges)
                    code = self.entry.build(self.builder, desc)
                    need(code == independent(len(raw), j, ranges), ('adapter', j))
                    result = out + state[start:start+width] + statusword
                    need(len(result) <= MAX, 'readback')
                    receipt = obj.compare(code, wire, result, label+'-'+str(j), 'f0',
                                          steps, BUDGET, role == 'reject')
                    leaf = self.entry.SCRATCH/('case-'+str(i)+'-'+str(len(obj.checks)-1))
                    leaf.unlink()
                    need(obj.checks.pop() is receipt, 'stale')
                    parts.append(dict(offset=start, width=width, descriptor=digest(desc),
                                      adapter=receipt['adapter'], code=digest(code),
                                      compared=receipt['bytes_compared'], readback=receipt['readback']))
                expected.append(parts)
            need(expected[0] == expected[1], 'rerun')
            row = dict(case=label, role=role, symbol='f0', denied=role == 'reject',
                       packet=digest(raw), initial=digest(wire), prior_state=digest(old),
                       result=status, output=digest(out), state=digest(state), ranges=ranges,
                       capacity=[OUTPUT,STATE], steps=steps, budget=BUDGET, observer=BUILDER,
                       readback=digest(out+state+statusword), parts=expected[0],
                       bytes_compared=sum(p['compared'] for p in expected[0]),
                       bytes_sent=len(wire)*len(WINDOWS), native_passes=2)
            a.checks.append(row)
            return state

        exercise(i, check)
        return dict(a.report(), assemblies=2)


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
        driver = Windows(biz.base, args.compiler, sources)
        for i in IDS:
            print(json.dumps(driver.run(i), sort_keys=True, separators=(',', ':')), flush=True)


if __name__ == '__main__':
    main()

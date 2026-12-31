"""Fixed state transitions only. Treat all descriptors and payloads as inert bytes."""
from pathlib import Path
from struct import pack
from types import SimpleNamespace
import json
import runpy
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from contracts import EXP, ROOT, build, check, digest, encode, inventory, need, pin
from controls import prefixes

PINS = {
    'driver_entries/drive.py': '653439c9fcada891b5339dd2f277bcfcc8f5567ddcb68f8436255c4b14d1a30d',
    'driver_entries/bridges.py': 'd4d162cfead5d0dee316e6a83bee8651910d3b06b9237fc913a52753fc6159c5',
    'protocol_entries/audit.py': 'b5fabc93db138e805f28c9fe7d5f1d4dbde47c87dc54a365b076273db89927d3',
    'protocol_entries/sql_cases.py': '106a2cebe4084686ca17414cdb6e9b60fe03cf65d6204bd0240758f179b42fef',
    'protocol_entries/tree.py': '6f295fafdb7ec9d3ca68ef991fc05fcc32778b2a6519dbcbc59f204d02cdd819',
    'coverage_entries/terminals.py': '253db2b04a8570d1d3bd94398eebdfea6098b0fe42d320eba4740a5f424f8e12',
    'runtime_large_arrays/large.py': 'e57a757fa4c204e41d62e0c86484398e7c03be5d697e1be70ef0676bfea84bfc'}
for filename, stamp in PINS.items():
    pin(EXP/('hia_'+filename), stamp)
sys.path[:0] = [str(EXP/('hia_'+family+'_entries')) for family in ('driver', 'protocol', 'coverage')]
import audit
import bridges
import drive
import terminals
from drive import q, word, MIB

stream = SimpleNamespace(**runpy.run_path(str(EXP/'hia_runtime_large_arrays/large.py')))


def wire(packet, out, state, status=0):
    # Reuse the pinned caller.S layout. State and prefix ABIs permit length 0;
    # the original streaming Driver intentionally accepts only nonempty packets.
    need(packet in (b'', b'X', b'{}') and 0 < len(out) <= 65536 and 0 < len(state) <= 48*MIB, 'extent')
    header = pack('<IIQQQ', status, 0x5aa5544a, len(packet), len(out), len(state))
    g = stream.GUARD
    return list(map(memoryview, (header, g, packet, g, out, g, state, g)))


class Fixture:
    policy = drive.Driver.policy
    facts = drive.Driver.facts

    def __init__(self, i, adapter, head, plan):
        self.i = i
        self.t = adapter.prepare(i, {'abi': stream.ABI})
        # Branch names in bridges.py use substring checks. Keep only the basename,
        # since even the job programs live under a parent called public_hia_service_*.
        self.path = Path(self.t.path).name
        elf = stream.image(head, self.t)
        self.stamp = digest(elf)
        e = adapter.e.entry
        self.binary = e.private(e.SCRATCH/('state-'+str(i)), elf)
        self.refs = plan.expected[i]
        self.checks = []  # Fixture annotations used by the upstream assertions.
        self.prior = None

    def invoke(self, label, data, out, work, denied):
        # Bind the entire initial state to the fixed transcript before proceeding.
        ref = self.refs[len(self.t.checks)]
        record = dict(case=label, denied=denied, packet=digest(data), packet_bytes=len(data),
                      initial=digest(work), initial_output=digest(out), capacity=[len(out), len(work)])
        need(all(ref[k] == v for k, v in record.items()), ('fixture input', self.i, label))
        n, (_, a, b), steps = self.t.reference('f0', [data, out, work], 3_000_000)
        record.update(status=n, steps=steps, output=digest(a), state=digest(b))
        need(record == ref, ('VM transcript', self.i, label, record))
        proof = stream.exchange(self.binary, self.stamp, wire(data, out, work), wire(data, a, b, n))
        need(proof['bytes_sent'] == proof['bytes_compared'] == 96+len(data)+len(out)+len(work), 'capture')
        self.t.checks.append(dict(record, symbol='f0'))
        return n, bytes(a), bytes(b)

    def __call__(self, label, payload, *, out=128, work=4096, initial=b'', saved=b'',
                 resume=False, patch=(), denied=False):
        need(payload == b'' and out == 128 and 0 < work <= 48*MIB, 'state caller')
        if resume:
            need(not initial and not saved and self.prior is not None, 'previous frame')
            saved, initial = self.prior
            need(len(saved) == out and len(initial) == work, 'continuation sizes')
        need(len(initial) <= work and len(saved) <= out, 'bounds')
        ram = bytearray(work)
        ram[:len(initial)] = initial
        for at, data in patch:
            need(0 <= at and at+len(data) <= work, 'overlay')
            ram[at:at+len(data)] = data
        n, a, b = self.invoke(label, payload, saved.ljust(out, b'\0'), ram, denied)
        self.checks.append({})
        self.prior = (a, b)
        return n, a, b

    def report(self):
        row = self.t.report()
        for c in row['checks']:
            need(c.pop('symbol') == 'f0', 'formal entry')
        need(row['checks'] == self.refs, ('fixture coverage', self.i))
        self.binary.unlink()
        return dict(row, adapter=self.stamp)


def compat(d):
    # Same two fixed frames as hia_scaled_entries/jobs.py, compat().
    for mode in (1, 2):
        ident = b'demo-3'
        frame = ((0, q(10)), (832, q(1)), (1904, q(mode)), (1936, q(3, 7)),
                 (32768+37*16, q(65536, len(ident))), (65536, ident))
        n, _, w = d('mode-'+str(mode), b'', work=48*MIB, patch=frame)
        need(n == 6 and w[:24] == q(0, 0, 4) and w[512:536] == q(3, 203, 11), 'child descriptor')
        body = w[32*MIB:32*MIB+word(w, 536)]
        expect = dict(op='status' if mode == 1 else 'read', job_id=ident.decode())
        if mode == 2:
            expect.update(stdout_offset=3, stderr_offset=7, limit=16384)
        need(body.endswith(b'\n') and json.loads(body) == expect, 'serialized request')


def namespace(d):
    # HJAUW001 is a shared workspace. Consume callbacks as synthetic numbers.
    seed = ((0, b'HJAUW001'+q(100, 4)), (960, q(27)))
    n, _, _ = d('serial', b'', work=32768, patch=seed+((320, q(3)),), denied=True)
    need(n == 0xfffffff9, 'serial mismatch')
    for serial, (name, reply, next_phase, action) in enumerate((
            ('begin', (4,), 101, (12, 526336)),
            ('handle', (5, 87, 0), 103, (14, 87, 8192, 16384)),
            ('retry', (6, 0, 4), 103, (14, 87, 8192, 16384)),
            ('next', (7, 0, 11), 104, (5, 27, 384))), 5):
        patch = (seed if serial == 5 else ()) + ((320, q(*reply)),)
        n, out, w = d(name, b'', work=32768, patch=patch, resume=serial > 5)
        need(n == 0xfffffff0 and out == bytes(128) and w[8:24] == q(next_phase, serial)
             and w[256:384] == (b'HJAUA001'+q(serial, *action)).ljust(128, b'\0'), name)
        if serial > 5:
            need(word(w, 168) == 87 and word(w, 920) == min(serial-5, 2), 'continuation')


def replay(plan, adapter):
    head = stream.caller(adapter.e.entry.SCRATCH)
    results = {i: adapter.rt.run(i, i) for i in (1, 11)}

    def case(i):
        need(i in plan.expected and i not in results, ('case', i))
        return Fixture(i, adapter, head, plan)

    for i in (328, 623):
        d = case(i)

        def prefix(j, label, kind, data, cap, work, fill):
            need(j == i, 'literal writer')
            return d.invoke(label, data, bytes([fill])*cap, work, kind == 'reject')

        prefixes(prefix, [ref for ref in plan.refs.prefixes if ref['index'] == i])
        results[i] = d.report()

    # Run both authoring trees independently. Reuse the old scenario order:
    # fence -> files, result -> status, response -> stream and all 17 audit stages.
    for origin in ('current', 'upstream'):
        names = {Path(s['path']).name: i for i, s in plan.selected.items() if s['origin'] == origin}

        def one(filename, fn):
            i = names.pop(Path(filename).name)
            d = case(i)
            fn(d)
            results[i] = d.report()

        for path, fn in bridges.tests().items():
            one(path, fn)
        for path, fn in terminals.tests().items():
            if Path(path).name in names:
                one(path, fn)
        one('mcp_job_bridge_compat.hepta', compat)
        one('mcp_service_sealed_config_bootstrap_v1.hepta', terminals.bootstrap)
        audit.DRIVERS.clear()
        for m, key in enumerate(audit.NAMES):
            audit.DRIVERS[m] = case(names.pop('mcp_request_audit_'+key+'.hepta'))
        for scenario in (audit.history, audit.publish, audit.bootstrap, audit.archive):
            scenario()
        for item in audit.DRIVERS.values():
            results[item.i] = item.report()
        audit.DRIVERS.clear()
        need(not names, (origin, names))
    for i, fn in [(391, namespace), (405, bridges.root_state), (406, bridges.root_state),
                  (435, terminals.provider), (436, bridges.task_poll),
                  (438, bridges.dispatcher), (442, bridges.response)]:
        d = case(i)
        fn(d)
        results[i] = d.report()
    return [results[i] for i in sorted(results)]


def main():
    runtime, work, scratch = (Path(x).resolve(strict=True) for x in sys.argv[1:])
    plan = build(runtime)
    args = SimpleNamespace(first=EXP/'hia_runtime_entries', root=ROOT, runtime=work/'originals',
                           ledger=work/'ledger.jsonl', compiler=work/'build/cold/nominal/g3/hia-complete',
                           dispatch=work/'build/hia-linux-x86_64/hia', scratch=scratch, part=0, of=1)
    directory = EXP/'hia_runtime_entry_batch'
    pin(directory/'batch.py', '546f100e63946d35bf17d80606dd5736b78817298e5b6692dabf9145f554e69d')
    sys.path.insert(0, str(directory))
    import batch

    with batch.setup(args):
        rows = replay(plan, batch)
    check(plan, rows, inventory(args.ledger))
    sys.stdout.buffer.write(encode(rows))


if __name__ == '__main__':
    main()

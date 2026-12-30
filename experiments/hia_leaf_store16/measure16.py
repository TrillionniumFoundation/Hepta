"""Locked scalar store experiment, using the same resident native batch harness."""
import ctypes as ct
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT)]
from experiments.hia_leaf_context_warm import warm
from cases16 import A, B, NEW, ARMS, CASES, generate, schedule
import store16

first, require, digest = warm.first, warm.require, warm.digest
SECOND = '25dc42d55afe462fa53631d523d7f19fd310fa304413e0d4bce21a5bd41b9036'


def pins():
    s = {name: digest((HERE/name).read_bytes()) for name in ('measure16.py', 'store16.py', 'cases16.py')}
    require(s['store16.py'] == '2495976e0dd43c2eb34175e89365937bff53127edf7cc00e1c8d8c133f0bb264'
            and s['cases16.py'] == '540d285642d9154c32fa721d4e5f904fac1bbdaaff5931d66b4b4d2ee1749da8',
            'frozen profile')
    return s


def inputs():
    prior, _ = warm.training()
    raw = (warm.HERE/'results.json').read_bytes()
    require(digest(raw) == SECOND, 'resident receipt')
    previous = json.loads(raw)
    require(previous['sources'] == warm.sources(), 'harness changed')
    return prior, previous


def describe(c, raw, ref, prior, previous):
    details = first.describe(c, raw, ref)
    if c in A+B:
        old = (prior if c in A else previous)['contexts'][c.name]
        require(all(details[k] == old[k] for k in details), 'changed shared input or oracle')
    return details


class Batch(warm.Batch):
    def __init__(self, c, prior, previous):
        self.data = generate(c)
        self.ref = first.oracle(c, self.data)
        self.info = describe(c, self.data, self.ref, prior, previous)
        self.storage = ct.create_string_buffer(len(self.ref)+128)
        self.ptr = ct.addressof(self.storage)+64
        self.args = (0, ct.c_char_p(self.data), len(self.data), self.ptr, len(self.ref), c.chunk)
        self.expected = bytes([165])*64+self.ref+bytes([165])*64


def disassembly(path):
    text = subprocess.check_output(['objdump', '--disassemble=__hia_native_fn_1',
                                    '--no-show-raw-insn', '-Mintel', path], text=True)
    insns = [x.split(':', 1)[1].strip() for x in text.splitlines() if re.match(r'^\s*[0-9a-f]+:', x)]
    return dict(instructions=len(insns), words=sum('WORD PTR [r13+r15' in x for x in insns),
                bytes=sum('BYTE PTR [r13+r15' in x for x in insns))


def run(out):
    initial, (prior, previous) = pins(), inputs()
    host = first.machine()
    affinity = sorted(os.sched_getaffinity(0))
    require(host == prior['host'] and len(affinity) == 1 and not out.is_relative_to(ROOT), 'single CPU')
    out.mkdir(mode=0o700)
    report = dict(schema='hepta.hia.store16.v1', host=host, affinity=affinity, pins=initial,
                  earlier=[warm.ROUND1, SECOND], samples=[], verified=False,
                  fields=['round', 'input', 'arm', 'image', 'elapsed_ns', 'choice_ns',
                          'minor_faults', 'major_faults', 'involuntary'])

    def save():
        (out/'results.json').write_text(json.dumps(report, sort_keys=True, separators=(',', ':'))+'\n')

    with tempfile.TemporaryDirectory(dir=out) as tmp:
        work = Path(tmp)
        require(first.build(work) == prior['registry'], 'registered controls')
        root = work/'paired'
        start = perf_counter_ns()
        image = store16.build(first.ml.program(), root, first.mp.original.old.EXPORTS)
        report['build_ns'] = perf_counter_ns()-start
        old = first.receipt('hia_leaf_pairs')['images']['paired']
        for key in ('core_sha256', 'ordinary_object_sha256'):
            require(image[key] == old[key], 'different verified input')
        require([t['sha256'] for t in image['tables']['json_marks']] ==
                [t['sha256'] for t in old['tables']['json_marks']], 'different tables')
        report['image'] = image
        report['artifacts'] = {a: digest((root/(a+'.so')).read_bytes()) for a in ARMS}
        report['static'] = {a: disassembly(root/(a+'.so')) for a in ARMS[:2]}
        batch, registry = warm.preload(work)
        require(digest((work/'batch.so').read_bytes()) == previous['batch_image'], 'harness binary')
        lib = ct.CDLL(str(root/'store16.so'))
        registry['json_marks']['store16'] = ct.cast(lib.json_marks, ct.c_void_p)
        batches = {c.name: Batch(c, prior, previous) for c in CASES}
        report['contexts'] = {name: b.info for name, b in batches.items()}
        require(len({b.info['sha256'] for b in batches.values()}) == len(CASES), 'input reuse')
        save()
        for r, case, arm in schedule():
            sample = warm.observe(batch, batches[case.name], registry, case, arm, prior, {})
            require(sample[0] == arm and sample[2] == 0, 'fixed direct arm')
            report['samples'].append([r, case.name, arm, *sample])
            if len(report['samples']) % (len(ARMS)*len(CASES)) == 0:
                save()
                print('completed', len(report['samples']), flush=True)
        require(initial == pins() and all(digest(b.data) == b.info['sha256'] for b in batches.values()),
                'batch or source changed')
        require(report['artifacts'] == {a: digest((root/(a+'.so')).read_bytes()) for a in ARMS}, 'image changed')
        report['verified'] = True
        save()


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('usage: measure16.py NEW_DIRECTORY')
    run(Path(sys.argv[1]).resolve())

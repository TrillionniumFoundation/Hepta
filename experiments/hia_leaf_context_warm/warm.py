"""One process and one outer clock over fixed resident arms and live dispatch."""
from dataclasses import asdict
import ctypes as ct
import json
import os
from pathlib import Path
import platform
import resource
import subprocess
import sys
import tempfile
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT)]
from frozen import ARMS, CASES, H, generate, propose, schedule
from experiments.hia_leaf_context import measure as first

digest, require = first.digest, first.require
FROZEN = 'a7db16c5e806f3b75c53886c08716b4643f98d53b4f627b85858f4a853cbb262'
ROUND1 = 'bfc240656bdb977ff6e035483cd5a1eb0ff5eb9a4f3485aa1498354056ec4148'
COMMAND = ['cc', '-std=c11', '-O2', '-Wall', '-Wextra', '-Werror',
           '-fPIC', '-shared', 'batch.c', '-o', 'batch.so']


def sources():
    pins = {name: digest((HERE/name).read_bytes()) for name in ('frozen.py', 'warm.py', 'batch.c')}
    require(pins['frozen.py'] == FROZEN, 'second proposal or holdouts changed')
    pins['first'] = first.sources()
    return pins


def training():
    raw = (first.HERE/'results.json').read_bytes()
    require(digest(raw) == ROUND1, 'first observation')
    prior = json.loads(raw)
    require(prior['sources'] == first.sources() and prior['model'] == first.fit(), 'first registry')
    return prior, {k: max(v) for k, v in prior['cold_ns'].items()}


def library(case, arm, decision):
    candidate = first.TASKS[case.task]
    if arm == 'candidate':
        return candidate
    if arm == 'dispatch':
        return decision
    return arm.replace('wide', candidate)


def metadata(case, data, ref, prior, costs):
    name, reason = propose(first.context(case, prior['host']), data, prior['model'], costs)
    require(name in ('tables', 'paired'), 'image outside policy')
    return dict(**first.describe(case, data, ref), decision=name, reason=reason)


def preload(work):
    (work/'batch.c').write_bytes((HERE/'batch.c').read_bytes())
    subprocess.run(COMMAND, cwd=work, check=True, timeout=120)
    batch = ct.CDLL(str(work/'batch.so')).batch
    batch.argtypes = (ct.c_void_p, ct.c_int, ct.c_char_p, ct.c_size_t, ct.c_void_p, ct.c_size_t, ct.c_size_t)
    batch.restype = ct.c_int
    registry = {}
    for case in CASES:
        if case.task in registry:
            continue
        directory = work/first.TASKS[case.task]
        slots = registry[case.task] = {}
        for arm in ARMS[:-1]:
            name = library(case, arm, 'tables')
            lib = ct.CDLL(str(directory/(name+'.so')))
            slots[name] = ct.cast(getattr(lib, case.task), ct.c_void_p)
    return batch, registry


class Batch:
    def __init__(self, case, prior, costs):
        self.data = generate(case)
        self.ref = first.oracle(case, self.data)
        self.info = metadata(case, self.data, self.ref, prior, costs)
        self.storage = ct.create_string_buffer(len(self.ref)+128)
        self.ptr = ct.addressof(self.storage)+64
        self.args = (int(case.task == H), ct.c_char_p(self.data), len(self.data), self.ptr, len(self.ref), case.chunk)
        self.expected = bytes([165])*64+self.ref+bytes([165])*64

    def reset(self):
        ct.memset(self.storage, 165, len(self.storage))
        if self.args[0]:
            ct.memset(self.ptr, 0, self.info['chunks']*2048)


def observe(batch, inputs, registry, case, arm, prior, costs):
    inputs.reset()
    slots = registry[case.task]
    args = inputs.args
    elapsed_choice = 0
    selected = library(case, arm, 'tables')
    usage = resource.getrusage(resource.RUSAGE_SELF)
    start = perf_counter_ns()
    if arm == 'dispatch':
        selected, reason = propose(first.context(case, prior['host']), inputs.data, prior['model'], costs)
        elapsed_choice = perf_counter_ns()-start
    status = batch(slots[selected], *args)
    elapsed = perf_counter_ns()-start
    after = resource.getrusage(resource.RUSAGE_SELF)
    if arm == 'dispatch':
        require((selected, reason) == (inputs.info['decision'], inputs.info['reason']), 'changed selection')
    require(status == 0 and inputs.storage.raw == inputs.expected, 'output mismatch')
    return [selected, elapsed, elapsed_choice, after.ru_minflt-usage.ru_minflt,
            after.ru_majflt-usage.ru_majflt, after.ru_nivcsw-usage.ru_nivcsw]


def run(out):
    pins, (prior, costs) = sources(), training()
    affinity = sorted(os.sched_getaffinity(0))
    require(len(affinity) == 1 and not out.is_relative_to(ROOT) and first.machine() == prior['host'],
            'matching CPU and single affinity required')
    out.mkdir(mode=0o700)
    report = dict(schema='hepta.hia.resident-dispatch.v1', prior=ROUND1, sources=pins, host=prior['host'],
                  tools={c: subprocess.check_output([c, '--version'], text=True).splitlines()[0]
                         for c in ('g++', 'cc', 'rustc', 'objdump')}, python=platform.python_version(),
                  affinity=affinity, fields=['round', 'input', 'arm', 'image', 'elapsed_ns', 'choice_ns',
                                            'minor_faults', 'major_faults', 'involuntary'],
                  command=COMMAND, samples=[], verified=False)

    def save():
        (out/'results.json').write_text(json.dumps(report, sort_keys=True, separators=(',', ':'))+'\n')

    with tempfile.TemporaryDirectory(dir=out) as tmp:
        work = Path(tmp)
        require(first.build(work) == prior['registry'], 'resident registry')
        batch, registry = preload(work)
        report['batch_image'] = digest((work/'batch.so').read_bytes())
        inputs = {c.name: Batch(c, prior, costs) for c in CASES}
        report['contexts'] = {name: b.info for name, b in inputs.items()}
        previous = {v['sha256'] for v in prior['contexts'].values()}
        require(not previous.intersection(b.info['sha256'] for b in inputs.values()), 'reused input')
        save()
        print('preloaded registered libraries and fixed routes before measurements', flush=True)
        for r, case, arm in schedule():
            sample = observe(batch, inputs[case.name], registry, case, arm, prior, costs)
            report['samples'].append([r, case.name, arm, *sample])
            if len(report['samples']) % (len(ARMS)*len(CASES)) == 0:
                save()
                print('finished', len(report['samples']), 'calls', flush=True)
        for b in inputs.values():
            require(digest(b.data) == b.info['sha256'] and digest(b.ref) == b.info['reference'], 'input changed')
        for name, driver in [('paired', first.mp), ('lanes', first.ml)]:
            require(driver.artifacts(work/name) == first.receipt(first.TRAINING[name])['artifacts'], 'images')
        require(pins == sources() and report['batch_image'] == digest((work/'batch.so').read_bytes()), 'driver')
        report['verified'] = True
        save()


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('usage: warm.py NEW_DIRECTORY')
    run(Path(sys.argv[1]).resolve())

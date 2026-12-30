"""Cold builds plus a single frozen held-out evaluation of a batch proposal."""
from collections import Counter
from dataclasses import asdict
import json
import os
from pathlib import Path
import platform
import re
import struct
import subprocess
import sys
import tempfile
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT)]
from policy import (PAGES, FRAMES, TASKS, Context, decide, fit, receipt, require)
from holdout import CASES, ARMS, generate, schedule
from experiments.hia_leaf_pairs import measure_pairs as mp
from experiments.hia_leaf_lanes import measure_lanes as ml

FROZEN = {'policy.py': '56fb6e4a351233445371a39b92e50b7a71189ffcd53f56acc701563c76cb600d',
          'holdout.py': 'f63770a894eb0ad1911058b69c087a0d473f50b194572de949e392acd18cbed2'}
digest = mp.digest
TRAINING = {'paired': 'hia_leaf_pairs', 'lanes': 'hia_leaf_lanes'}


def sources():
    pins = {name: digest((HERE/name).read_bytes()) for name in FROZEN}
    require(pins == FROZEN, 'policy or holdout changed')
    return {**pins, 'measure.py': digest(Path(__file__).read_bytes())}


def machine():
    cpu = next(line.split(':', 1)[1].strip() for line in Path('/proc/cpuinfo').read_text().splitlines()
               if line.startswith('model name'))
    return dict(cpu=cpu, target=platform.system()+'/'+platform.machine(),
                page_size=os.sysconf('SC_PAGE_SIZE'), core=ml.program().sha256)


def context(case, host):
    return Context(case.task, case.chunk, case.pages, case.frame, case.resident, **host, allow_experiment=True)


def oracle(case, raw):
    count = (len(raw)+case.chunk-1)//case.chunk
    if case.task == 'histogram':
        bins = bytearray()
        for i in range(0, len(raw), case.chunk):
            h = Counter(raw[i:i+case.chunk])
            bins.extend(struct.pack('<256Q', *(h[k] for k in range(256))))
        return bytes(bins)+bytes(8*count)
    marks, states = mp.original.stream.markers(raw, case.chunk)
    return bytes(marks)+struct.pack('<'+'Q'*count, *states)


def describe(case, data, reference):
    return dict(case=asdict(case), sha256=digest(data), reference=digest(reference),
                checked_bytes=len(reference), chunks=(len(data)+case.chunk-1)//case.chunk)


def compile_one(name, folder):
    sources()
    require(name in TRAINING, 'candidate')
    folder.mkdir(mode=0o700)
    builder = mp.paired if name == 'paired' else ml.lanes
    builder.build(ml.program(), folder, mp.original.old.EXPORTS)
    require(digest((folder/(name+'.so')).read_bytes()) == fit()[name]['image'], 'cold image')


def cold_builds(work):
    samples = {name: [] for name in TRAINING}
    for i in range(3):
        for name in list(TRAINING)[::1 if i % 2 == 0 else -1]:
            path = work/(name+str(i))
            begin = perf_counter_ns()
            subprocess.run([sys.executable, '-IB', str(Path(__file__).resolve()), '--build', name, str(path)],
                           check=True, timeout=120)
            samples[name].append(perf_counter_ns()-begin)
    return samples


def profile(path, name):
    raw = path.read_bytes()
    start = struct.unpack_from('<Q', raw, 32)[0]
    width, count = struct.unpack_from('<HH', raw, 54)
    pages = set()
    for i in range(count):
        kind, _, _, pos, _, _, size, _ = struct.unpack_from('<IIQQQQQQ', raw, start+width*i)
        if kind == 1:
            pages.update(range(pos//4096, (pos+size+4095)//4096))
    symbol = '__hia_native_fn_'+('1' if name == 'paired' else '0')
    asm = subprocess.check_output(['objdump', '--disassemble='+symbol, '--no-show-raw-insn', '-Mintel', path],
                                  text=True)
    frame = sum(int(n, 16) for n in re.findall(r'\bsub\s+rsp,0x([a-f0-9]+)', asm))
    require((len(pages), frame) == (PAGES[name], FRAMES[name]), 'profile resource caps')
    return dict(pages=len(pages), private_frame=frame)


def build(work):
    result = {}
    for candidate, driver in [('paired', mp), ('lanes', ml)]:
        root = work/candidate
        root.mkdir()
        data = receipt(TRAINING[candidate])
        require(data['sources'] == driver.sources() and data['commands'] == driver.commands(),
                'registered control or emitter changed')
        images = driver.build(root)
        require(driver.artifacts(root) == data['artifacts'] and
                images[candidate]['object_sha256'] == data['images'][candidate]['object_sha256'],
                'registered binary changed')
        result[candidate] = profile(root/(candidate+'.so'), candidate)
    src = (mp.original.old.PREVIOUS/'observe.c').read_text()
    require(src.count('argc == 5') == src.count('hist ? 1048576 : 8191') == 1, 'observer layout')
    src = src.replace('argc == 5', 'argc == 6').replace(
        'hist ? 1048576 : 8191;', 'strtoul(argv[5], NULL, 10);\n    CHECK(step >= 1 && step <= 1048576);')
    (work/'observe.c').write_text(src)
    subprocess.run(mp.commands()['observe'], check=True, cwd=work, timeout=60)
    result['source'] = digest(src.encode())
    result['observer'] = digest((work/'observe').read_bytes())
    return result


def invocation(work, case, selected):
    candidate = TASKS[case.task]
    return ['./observe', case.task, candidate+'/'+selected+'.so',
            case.name+'.in', case.name+'.ref', str(case.chunk)]


def sample(work, case, selected):
    result = subprocess.run(invocation(work, case, selected), cwd=work, capture_output=True, timeout=30)
    require(result.returncode == 0 and not result.stderr, 'observer failed '+str(result.stderr[:80]))
    stats = [int(v) for v in result.stdout.split()]
    require(len(stats) == len(mp.base.FIELDS), 'timing coverage')
    return stats


def selected_arm(arm, case, decision):
    return {'tables': 'tables', 'candidate': TASKS[case.task], 'dispatch': decision,
            'cpp': 'cpp_'+TASKS[case.task], 'rust': 'rust_'+TASKS[case.task]}[arm]


def choose(case, host, raw, model, costs):
    start = perf_counter_ns()
    name, reason = decide(context(case, host), raw, model, costs)
    elapsed = perf_counter_ns()-start
    require(name in ('tables', TASKS[case.task]), 'host or program outside experiment')
    return name, reason, elapsed


def run(out):
    pins = sources()
    affinity = sorted(os.sched_getaffinity(0))
    require(len(affinity) == 1 and not out.is_relative_to(ROOT), 'single CPU and external output')
    out.mkdir(mode=0o700)
    host, model = machine(), fit()
    report = dict(schema='hepta.hia.held-out-dispatch.v1', host=host, affinity=affinity,
                  tools={c: subprocess.check_output([c, '--version'], text=True).splitlines()[0]
                         for c in ('g++', 'cc', 'rustc', 'objdump')}, python=platform.python_version(),
                  sources=pins, model=model, fields=mp.base.FIELDS, samples=[], contexts={}, verified=False)

    def save():
        (out/'results.json').write_text(json.dumps(report, sort_keys=True, separators=(',', ':'))+'\n')

    with tempfile.TemporaryDirectory(dir=out) as tmp:
        work = Path(tmp)
        report['cold_ns'] = cold_builds(work)
        costs = {k: max(v) for k, v in report['cold_ns'].items()}
        report['registry'] = build(work)
        print('verified measured registry and build samples', flush=True)
        data = {}
        for case in CASES:
            raw = data[case.name] = generate(case)
            reference = oracle(case, raw)
            info = describe(case, raw, reference)
            (work/(case.name+'.in')).write_bytes(raw)
            (work/(case.name+'.ref')).write_bytes(reference)
            name, reason, _ = choose(case, host, raw, model, costs)
            report['contexts'][case.name] = dict(**info, decision=name, reason=reason)
        save()
        print('all held-out routes fixed before observing any kernel', flush=True)
        for r, case, arm in schedule():
            info = report['contexts'][case.name]
            decision, ns = info['decision'], 0
            if arm == 'dispatch':
                decision, reason, ns = choose(case, host, data[case.name], model, costs)
                require((decision, reason) == (info['decision'], info['reason']), 'route changed')
            selected = selected_arm(arm, case, decision)
            values = sample(work, case, selected)
            require(values[-2:] == [info['chunks'], info['checked_bytes']], 'incomplete oracle')
            report['samples'].append([r, case.name, arm, selected, ns, values])
            if len(report['samples']) % (len(CASES)*len(ARMS)) == 0:
                print('finished', len(report['samples']), 'processes', flush=True)
                save()
        for case in CASES:
            info = report['contexts'][case.name]
            require(digest((work/(case.name+'.in')).read_bytes()) == info['sha256'] and
                    digest((work/(case.name+'.ref')).read_bytes()) == info['reference'], 'data changed')
        for name, driver in [('paired', mp), ('lanes', ml)]:
            require(driver.artifacts(work/name) == receipt(TRAINING[name])['artifacts'], 'image changed')
        require(pins == sources() and digest((work/'observe').read_bytes()) == report['registry']['observer'],
                'observer changed')
        report['verified'] = True
        save()


if __name__ == '__main__':
    if len(sys.argv) == 4 and sys.argv[1] == '--build':
        compile_one(sys.argv[2], Path(sys.argv[3]))
    elif len(sys.argv) == 2:
        run(Path(sys.argv[1]).resolve())
    else:
        raise SystemExit('usage: measure.py NEW_DIRECTORY')

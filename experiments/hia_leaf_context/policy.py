"""Frozen, experiment-only one-batch dispatch proposal over registered HIA images."""
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
CORE = 'fb52d2d9763e7ae54d515912e7eba3ab2260d469c14b2f400e087998443999b3'
CPU = 'AMD EPYC 9V74 80-Core Processor'
TARGET = 'Linux/x86_64'
PINS = {
    'hia_leaf_pairs': '63a7c09c49cc2d44c281f916494ec8384b98340130cba979ea5fa6d5503adb00',
    'hia_leaf_lanes': '631b1cad48d895dd0388324701b6fce0244834b2356363c869edbf4e19605113',
    'hia_leaf_portable': '73b41c36ad83d719909b24962271063ebdcd5e2936af992c98a4d4717fafcf3d',
}
# Whole new PT_LOAD mappings on top of the resident baseline, in 4 KiB pages.
PAGES = {'paired': 22, 'lanes': 6}
FRAMES = {'paired': 48, 'lanes': 6192}
TASKS = {'json_marks': 'paired', 'histogram': 'lanes'}
RESERVE_NS = 250000


@dataclass(frozen=True)
class Context:
    task: str
    chunk: int
    extra_pages: int
    private_frame: int
    resident: bool
    core: str
    cpu: str
    target: str
    page_size: int
    allow_experiment: bool


def require(condition, error):
    if not condition:
        raise ValueError(error)


def receipt(name):
    raw = (HERE.parent/name/'results.json').read_bytes()
    require(sha256(raw).hexdigest() == PINS[name], 'unrecognized training data')
    return json.loads(raw)


def fit():
    datasets = receipt('hia_leaf_portable')['datasets']
    model = {}
    for task, candidate in TASKS.items():
        pair = candidate == 'paired'
        data = receipt('hia_leaf_pairs' if pair else 'hia_leaf_lanes')
        require(data['cpu'] == CPU and data['post_run_verified'] is True and
                data['images'][candidate]['core_sha256'] == CORE, 'training host or program')
        # Native C++ and Rust are comparison arms only. Keep their respective
        # paired differences even when they supply no basis for a ranking.
        records = {}
        for label in (('json_marks', 'ci_record') if pair else ('histogram',)):
            rows = [r for r in data['samples'] if r[0] >= 0 and (not pair or r[1] == label)]
            times = {a: {r[0]: r[-1][0] for r in rows if r[-2] == a} for a in data['arms']}
            require(len(rows) == 144 and all(set(t) == set(range(24)) for t in times.values()), 'training rounds')
            observations = {}
            for arm in ('tables', 'cpp_'+candidate, 'rust_'+candidate):
                savings = sorted(times[arm][r]-times[candidate][r] for r in range(24))
                observations[arm] = dict(wins=sum(v > 0 for v in savings),
                                         p25_ps_per_byte=savings[5]*1000//datasets[label]['bytes'])
            records[label] = observations
        model[candidate] = dict(training=records, image=data['artifacts'][candidate+'.so'],
                                baseline=data['artifacts']['tables.so'])
    return model


def decide(ctx, data, model, build_ns):
    """Select only a named, registered, resident image. Cold builds stay offline."""
    if (ctx.core != CORE or ctx.target != TARGET or ctx.cpu != CPU or ctx.page_size != 4096
            or ctx.task not in TASKS or type(ctx.chunk) is not int or not 1 <= ctx.chunk <= 1048576
            or type(data) is not bytes or not 0 < len(data) <= 1 << 30
            or type(ctx.private_frame) is not int or ctx.private_frame < 48
            or type(ctx.extra_pages) is not int or ctx.extra_pages < 0):
        return 'blocked', 'incompatible'
    if ctx.allow_experiment is not True:
        return 'tables', 'disabled'
    candidate = TASKS[ctx.task]
    if ctx.extra_pages < PAGES[candidate]:
        return 'tables', 'mapping'
    if ctx.private_frame < FRAMES[candidate]:
        return 'tables', 'stack'
    threshold = 16384 if candidate == 'lanes' else 256
    chunks, tail = divmod(len(data), ctx.chunk)
    if ctx.chunk < threshold or chunks == 0:
        return 'tables', 'small'
    if candidate == 'lanes':
        # Sample four windows, 1,024 bytes total. A popular byte is a proxy
        # for serial updates. These windows can miss a distribution change.
        sample = b''.join(data[p:p+256] for p in (0, len(data)//3, 2*len(data)//3, len(data)-256))
        if max(Counter(sample).values()) < 64:
            return 'tables', 'diffuse'
    evidence = [v['tables'] for v in model[candidate]['training'].values()]
    if not evidence or min(r['wins'] for r in evidence) < 18:
        return 'tables', 'support'
    rate = min(r['p25_ps_per_byte'] for r in evidence)
    # Ignore the final partial chunk when estimating potential savings.
    forecast = (len(data)-tail)*rate//1000
    if forecast <= 2*RESERVE_NS:
        return 'tables', 'overhead'
    if ctx.resident is not True:
        cost = build_ns.get(candidate)
        if type(cost) is not int or cost <= 0:
            return 'tables', 'cold-unknown'
        if forecast <= 2*(cost+RESERVE_NS):
            return 'tables', 'cold-cost'
        return 'tables', 'offline-review'
    return candidate, 'resident'

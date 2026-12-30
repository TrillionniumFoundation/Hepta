"""Predeclared synthetic holdouts, deterministic input generators and balanced order."""
from dataclasses import dataclass
import json
import random


@dataclass(frozen=True)
class Case:
    name: str
    task: str
    shape: str
    chunk: int
    size: int
    pages: int = 32
    frame: int = 8192
    resident: bool = True


H, J = 'histogram', 'json_marks'
M = 1 << 20
CASES = (
    Case('hot', H, 'skew', 262147, 8*M+7),
    Case('diffuse', H, 'uniform', 65539, 8*M+1),
    Case('shift', H, 'shift', 131073, 8*M+3),
    Case('short', H, 'skew', 4093, 3*M+5),
    Case('stack', H, 'skew', 32771, 8*M+9, frame=4096),
    Case('cold-hist', H, 'skew', 524281, 8*M+2, resident=False),
    Case('plain', J, 'ascii', 1031, 4*M+1),
    Case('escaped', J, 'escapes', 32767, 4*M+3),
    Case('tiny', J, 'escapes', 7, M+5),
    Case('mapping', J, 'ascii', 4093, 4*M+6, pages=12),
    Case('cold-json', J, 'escapes', 8197, 4*M+4, resident=False),
)
ARMS = ('tables', 'candidate', 'cpp', 'rust', 'dispatch')


def generate(case):
    rng = random.Random('holdout-20261229-'+case.name)
    n = case.size
    if case.shape == 'uniform':
        return rng.randbytes(n)
    if case.shape in ('skew', 'shift'):
        # A record with one narrow central hot region avoids all four
        # sampling windows. This checks the failure mode of a sparse probe.
        start = n*37//100 if case.shape == 'shift' else 0
        stop = n*63//100 if case.shape == 'shift' else n
        return rng.randbytes(start)+bytes(stop-start)+rng.randbytes(n-stop)
    values = []
    for idx in range(149):
        text = rng.randbytes(18+idx%29).hex()
        if case.shape == 'escapes':
            text = ('"\\' + text[:6] + '\n\\:{}[]') * 3
        values.append([idx, text, idx % 2 == 0, None])
    record = json.dumps(values, separators=(',', ':')).encode()
    run = (record+b',')*((n-2)//(len(record)+1))
    raw = (b'['+run[:-1]+b']').ljust(n, b' ')
    if len(raw) != n or not json.loads(raw):
        raise ValueError('incomplete held-out JSON')
    return raw


def schedule():
    rng = random.Random(907311)
    rows = []
    for shift in range(5):
        row = tuple(ARMS[(shift+j) % 5] for j in (0, 1, 4, 2, 3))
        rows.extend((row, row[::-1]))
    rng.shuffle(rows)
    for r, arms in enumerate([ARMS, *rows], -1):
        order = list(CASES)
        rng.shuffle(order)
        for case in order:
            for arm in arms:
                yield r, case, arm

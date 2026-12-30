"""Use every prior synthetic JSON case plus three new deterministic documents."""
from experiments.hia_leaf_context import holdout as a
from experiments.hia_leaf_context_warm import frozen as b
import json
import random

A = tuple(c for c in a.CASES if c.task == a.J)
B = tuple(c for c in b.CASES if c.task == a.J)
NEW = tuple(a.Case('new-'+shape, a.J, shape, stride, length) for shape, stride, length in (
    ('events', 4099, 3*a.M+71), ('mixed', 2051, 3*a.M+79), ('tiny', 11, a.M+83)))
CASES = A+B+NEW
ARMS = ('paired', 'store16', 'cpp_paired', 'rust_paired')


def generate(c):
    if c in A:
        return a.generate(c)
    if c in B:
        return b.generate(c)
    rng = random.Random('holdout-3-'+c.name)
    objects = []
    for i in range(573):
        text = 'à☕' + rng.randbytes(7+i%41).hex()
        if c.shape == 'mixed':
            text = text+'\\\n"'+text+'[{},]'
        objects.append([i, text] if c.shape == 'tiny' else dict(t=i, message=text, flag=i%3 == 0))
    unit = json.dumps(objects, ensure_ascii=False).encode()+b','
    repeat = unit*((c.size-2)//len(unit))
    raw = (b'['+repeat[:-1]+b']').ljust(c.size, b' ')
    if len(raw) != c.size or not json.loads(raw):
        raise ValueError('bad new input')
    return raw


def schedule():
    rng = random.Random(591372)
    rows = [tuple(ARMS[(j+k) % 4] for j in (0, 1, 3, 2)) for k in range(4)]*3
    rng.shuffle(rows)
    for r, arms in enumerate([ARMS, *rows], -1):
        cases = list(CASES)
        rng.shuffle(cases)
        for c in cases:
            for arm in arms:
                yield r, c, arm

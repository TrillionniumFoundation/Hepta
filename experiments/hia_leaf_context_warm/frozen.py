"""Second proposal and untouched workload definitions, frozen together."""
from dataclasses import replace
import json
import random
from experiments.hia_leaf_context import policy as old
from experiments.hia_leaf_context.holdout import Case, J, H, M

CASES = (
    Case('nested', J, 'records', 4097, 3*M+11),
    Case('unicode', J, 'unicode', 16381, 3*M+17),
    Case('numbers', J, 'numbers', 2053, 3*M+21),
    Case('one-string', J, 'literal', 8195, 3*M+23),
    Case('small', J, 'unicode', 13, M+13),
    Case('tight', J, 'records', 12289, 2*M+33, pages=21),
    Case('unbuilt', J, 'numbers', 2047, 2*M+37, resident=False),
    Case('one-bin', H, 'same', 65533, 5*M+41),
    Case('mixture', H, 'switch', 98303, 5*M+43),
)
ARMS = ('tables', 'candidate', 'cpp_matched', 'cpp_wide', 'rust_matched', 'rust_wide', 'dispatch')


def propose(ctx, raw, model, cold):
    if ctx.task == H:
        baseline, why = old.decide(replace(ctx, allow_experiment=False), raw, model, cold)
        return (baseline, 'hist-review') if why == 'disabled' else (baseline, why)
    name, why = old.decide(ctx, raw, model, cold)
    if name != 'paired':
        return name, why
    if ctx.chunk < 1024 or len(raw) < M:
        return 'tables', 'small-batch'
    # Only consider long object or array batches with delimiters in a
    # moderate fraction of a 1,024-byte probe. This is a routing hint.
    if raw[:1] not in (b'[', b'{'):
        return 'tables', 'shape'
    sample = b''.join(raw[p:p+256] for p in (0, len(raw)//4, len(raw)//2, 3*len(raw)//4))
    punctuation = sum(sample.count(b) for b in b'":,{}[]')
    if not 16 <= punctuation <= 512:
        return 'tables', 'density'
    return 'paired', 'sampled'


def generate(case):
    rand = random.Random('independent-frozen-2.1-'+case.name)
    n = case.size
    if case.shape == 'same':
        return bytes([127])*n
    if case.shape == 'switch':
        return bytes([83])*(n//2)+rand.randbytes(n-n//2)
    if case.shape == 'literal':
        raw = b'["'+b'a'*(n-4)+b'"]'
    else:
        items = []
        for i in range(97):
            if case.shape == 'records':
                items.append({'key': rand.randrange(100000), 'fields': [True, {'a': i, 'b': None}]})
            elif case.shape == 'unicode':
                items.append({'地': '雲、海、風 "波" '+str(i), 'value': '🔍 / \\ 東京'})
            elif case.shape == 'numbers':
                items.append([rand.randrange(-100000, 1000000) for _ in range(13)])
            else:
                raise ValueError('unknown shape')
        unit = json.dumps(items, ensure_ascii=False, separators=(',', ':')).encode()+b','
        repeat = unit*((n-2)//len(unit))
        raw = (b'['+repeat[:-1]+b']').ljust(n, b' ')
    if len(raw) != n or not json.loads(raw):
        raise ValueError('invalid JSON holdout')
    return raw


def schedule():
    rand = random.Random(882041)
    rows = []
    for shift in range(7):
        row = tuple(ARMS[(shift+j) % 7] for j in (0, 1, 6, 2, 5, 3, 4))
        rows.extend((row, row[::-1]))
    rand.shuffle(rows)
    for r, arms in enumerate([ARMS, *rows], -1):
        order = list(CASES)
        rand.shuffle(order)
        for case in order:
            for arm in arms:
                yield r, case, arm

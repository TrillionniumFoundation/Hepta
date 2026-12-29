"""Context-dependent timing recommendation. No activation or projected profit claim."""
from statistics import median_low
from fractions import Fraction

ROUTES = ('base', 'reg', 'imm')
DESIGN = ((0,1,2),(1,2,0),(2,0,1),(2,1,0),(1,0,2),(0,2,1))
BATCH = 1 << 20
HELD = 1 << 27
ROUNDS = 32


def require(test, message):
    if not test:
        raise ValueError(message)


def checksum(held):
    state = 0x6a09e667f3bcc909
    total = 0
    for i in range(4096):
        state = (state * 6364136223846793005 + 1442695040888963407) % (1 << 64)
        x = (state >> 56 if i % 8 == 0 else 0) if held else (i * 197 + 119) % 256
        total += ((x ^ 90) + 46) % 256
    return total * (HELD if held else BATCH) // 4096


def parse(rows, winner=None):
    held = winner is not None
    if held:
        require(winner in ROUTES[1:], 'invalid selected path')
        k = ROUTES.index(winner)
        design = [(r,j) for r in range(ROUNDS) for j in ((0,k) if r%2==0 else (k,0))]
    else:
        design = [(r,j) for r in range(12) for j in DESIGN[r%6]]
    total = checksum(held)
    require(type(rows) is list and len(rows)==len(design), 'incomplete paired design')
    times = {j:[] for _,j in design}
    for row, key in zip(rows,design,strict=True):
        require(type(row) is list and len(row)==4 and all(type(x) is int for x in row)
                and tuple(row[:2])==key and row[2]==total and row[3]>0, 'sample mismatch')
        times[key[1]].append(row[3])
    return times


def select(rows):
    times = parse(rows)
    # Fix the plan on the training cohort, without any held-out measurements.
    # Lower median gain breaks even ties conservatively. Require 10 of 12 wins.
    scores = {}
    for k in (1,2):
        delta = [a-b for a,b in zip(times[0],times[k],strict=True)]
        scores[ROUTES[k]] = dict(wins=sum(d>0 for d in delta),lower_median_ns=median_low(delta))
    eligible = [name for name,s in scores.items() if s['wins']>=10 and s['lower_median_ns']>0]
    return dict(scores=scores, winner=max(eligible,key=lambda k:scores[k]['lower_median_ns'],default=None))


def advise(choice, cost_ns, calls, extra_ns=None):
    require(all(type(v) is int and v>=0 for v in (calls,cost_ns)), 'invalid known cost or horizon')
    if extra_ns is not None:
        require(type(extra_ns) is int and extra_ns>=0, 'external cost must be a nonnegative integer')
    key=choice['winner']
    if not key:
        return 'retain'
    if extra_ns is None:
        return 'unknown'
    margin=choice['scores'][key]['lower_median_ns']
    return key if margin*calls>(cost_ns+extra_ns)*BATCH else 'retain'


def audit(search, held, cost_ns):
    choice=select(search)
    key=choice['winner']
    horizons=[3,BATCH,ROUNDS*HELD]
    report=dict(selection=choice,observed_budget_ns=cost_ns,
        local_only={str(n):advise(choice,cost_ns,n,0) for n in horizons},
        complete_cost={str(n):advise(choice,cost_ns,n) for n in horizons},
        adoption_authorized=False)
    if key is None:
        require(held==[], 'unexpected evaluation')
        return report
    times=parse(held,key)
    delta=[a-b for a,b in zip(times[0],times[ROUTES.index(key)],strict=True)]
    report.update(calls_per_route=ROUNDS*HELD, paired_wins=sum(d>0 for d in delta),
        baseline_elapsed_ns=sum(times[0]), selected_elapsed_ns=sum(times[ROUTES.index(key)]),
        observed_saved_ns=sum(delta), observed_after_search_ns=sum(delta)-cost_ns,
        observed_ratio=round(float(Fraction(sum(times[ROUTES.index(key)]),sum(times[0]))),6))
    return report

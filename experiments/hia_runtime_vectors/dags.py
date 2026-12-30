"""Frozen finite DAGs. Model branch tuples hold probability, successor, reward and fee."""
from fractions import Fraction
from itertools import product
from struct import pack, unpack
import json

GRAPHS = {
    'one': [[1]],
    'sparse': [[None, -4, None, -1, -1]],
    'dyadic': [[1, 2, 3], [None, [(1, 0, 2, 1)], 4]],
    'weighted': [[-2], [4, -1], [[(.25, 0, 4, 1), (.75, 1, -2, .5)], -1]],
    'zero-branch': [[3], [[(0, 0, -12, 8), (1, 0, 3, 1)], -2, None, None, 1]],
    'diamond': [[2], [[(1, 0, 1, 1)], 0], [[(1, 0, 2, 1)], -8],
                [[(.5, 1, 2, 0), (.5, 2, 1, 0)], [(1, 1, 1, 0)], None, 4]],
    'three': [[1, 2], [[(.5, 0, -1, 1), (.25, 0, 2, 0), (.25, 0, -3, 0)], None, 0]],
    'near': [[1, 1+2**-40]],
}
INVALID = {
    'no-states': ([], 4294966785),
    'no-actions': ([[None]], 4294966796),
    'bad-successor': ([[[(1, 0, 0, 0)]]], 4294966793),
    'mass': ([[1], [[(.5, 0, 0, 0)]]], 4294966795),
}


def q(*values):
    return pack('<'+'Q'*len(values), *values)


def frame(tag, *args):
    if len(tag) != 8:
        raise ValueError(tag)
    return tag+q(*args)


def bits(number):
    return unpack('<Q', pack('<d', number))[0]


def pad(row):
    return row+[None]*(6-len(row))


def encode(obj, canonical=True):
    payload = json.dumps(obj, separators=(',', ':'), sort_keys=canonical, allow_nan=False).encode()
    return frame(b'HBLPAR01', 1, len(payload), 0, 0, 0, 0, 0)+payload


def document(states):
    def entry(action):
        if action is None:
            return None
        if isinstance(action, list):
            branches = [dict(probability=p, successor=i, reward=r, fee=f) for p, i, r, f in action]
            return dict(kind='continue', branches=branches)
        return dict(kind='terminal', value=action)
    return dict(states=[dict(actions=[entry(x) for x in pad(row)]) for row in states])


def binary(states):
    def encode_action(action):
        if action is None:
            return bytes(120)
        if isinstance(action, list):
            items = b''.join(q(bits(p), i, bits(r), bits(f)) for p, i, r, f in action)
            return (q(2, 0, len(action))+items).ljust(120, b'\0')
        return q(1, bits(action))+bytes(104)
    return frame(b'HIABELL1', len(states))+b''.join(
        encode_action(a) for row in states for a in pad(row))


def need(ok, detail):
    if not ok:
        raise ValueError(detail)


def schema_errors():
    for field, idx, obj in [('states', 1, {}), ('actions', 2, {'states': [{}]})]:
        yield 'missing-'+field, obj, (4, 0, idx, 0), 'missing field '+chr(96)+field+chr(96)
    for actions in [[], [None], [None, None, None]]:
        n = len(actions)
        yield f'array-{n}', dict(states=[dict(actions=actions)]), (3, 0, 4, n), (
            f'invalid length {n}, expected an array of length 6')


def solve(states):
    # For these bounded, dyadic examples, all intermediate values of the
    # recurrence are exactly representable in binary64. Compute them as rationals.
    sols, rows, gaps = [], [], []
    legal = branches = continuing = zeros = ties = near = 0
    for i, row in enumerate(states):
        scores = {}
        for action, item in enumerate(pad(row)):
            if item is None:
                continue
            legal += 1
            if isinstance(item, list):
                continuing += 1
                branches += len(item)
                zeros += sum(p == 0 for p, _, _, _ in item)
                need(sum(Fraction(x[0]) for x in item) == 1, 'mass')
                score = Fraction(0)
                for p, child, reward, fee in item:
                    need(0 <= child < i and 0 <= p <= 1 and fee >= 0, 'branch')
                    if p == 0:
                        continue
                    subtotal = sols[child][0]+Fraction(reward)
                    net = subtotal-Fraction(fee)
                    partial = Fraction(p)*net
                    score += partial
                    for v in (subtotal, net, partial, score):
                        need(Fraction(float(v)) == v, 'non-dyadic intermediate')
            else:
                score = Fraction(item)
            scores[action] = score
        # Stable choice on a tie, in the supplied action order.
        best = max(scores, key=scores.get)
        value = scores[best]
        if len(scores) > 1:
            runner = sorted(scores.values(), reverse=True)[1]
            norm = float(max(1, abs(value), abs(runner)))
            gap = float(value)/norm-float(runner)/norm
            gaps.append(gap)
            ties += value == runner
            near += gap <= 2e-12
        vector = [float(scores[k]) if k in scores else None for k in range(6)]
        mask = sum(1 << k for k in scores)
        sols.append((value, dict(action=best, q=vector, value=float(value))))
        rows.append(q(mask, best, bits(value), *(bits(v or 0) for v in vector)))
    cost = 256*len(states)+64*legal+128*branches
    plan = frame(b'HIABPLN1', len(states), legal, continuing, branches, zeros, 0, cost, ties,
                 near, bool(gaps), bits(min(gaps, default=0)), 0, 0, 0, 0)+b''.join(rows)
    result = dict(branch_count=branches, continuing_action_count=continuing,
                  exact_tie_state_count=ties, legal_action_count=legal,
                  maximum_probability_sum_error_f64=0.0, maximum_self_consistency_residual_f64=0.0,
                  minimum_relative_action_gap_f64=min(gaps, default=None), near_tie_state_count=near,
                  operation_charged_units=cost, state_count=len(states),
                  states=[item for value, item in sols], zero_probability_branch_count=zeros)
    return plan, result


def render(summary, seconds):
    # Non-operational fixture for the formatter. Opaque provenance fields are
    # all zero, and no request, checkpoint or deployment is thereby certified.
    zero = '0'*64
    obj = dict(summary, action_names=['STOP', 'WAIT', 'READ', 'REPAIR', 'SUBMIT_0', 'SUBMIT_1'],
               canonical_request_byte_budget=8388608, checkpoint_verified=False,
               environment_law_verified=False, gradient_steps=0,
               implementation_source_sha256=zero, independent_holdout_verified=False,
               method='finite_dag_ordered_dynamic_programming_f64',
               native_operation_wall_seconds=seconds, near_tie_relative_threshold=2e-12,
               operation_budget_units=8000000, plan_id='wb1_'+zero, probability_sum_tolerance=1e-12,
               production_eligible=False, real_arithmetic_optimality_certified=False,
               recurrence=('in supplied branch order: total += probability * ((child_value + reward) - fee); '
                           'zero probabilities skipped; first legal strict maximum'),
               request_bytes=0, request_commitment_encoding='typed canonical serde_json; not raw JSON-RPC transport bytes',
               request_sha256=zero, schema='hepta.weight.bellman-plan.v1',
               scope=('bounded planning over the caller-declared finite DAG; no file access, checkpoint mutation, '
                      'circuit identification, authentication of true dynamics, or end-to-end efficacy claim'),
               self_consistency_is_numerical_error_bound=False,
               semantics_version='finite_dag_ordered_f64_v1', training_targets_used=False)
    raw = json.dumps(obj, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()
    return frame(b'HBLMRS01', 0, len(raw), 0, 0, 0, 0, 0)+raw


def sweep():
    """Twenty-four deterministic sparse finite DAGs, two to five states."""
    for j in range(24):
        states = []
        for s in range(2+j % 4):
            row = [None]*6
            slot = (s*5+j) % 6
            row[slot] = ((j-10)*3-2*s)/4
            row[(slot+1) % 6] = (s*s-j+2)/2
            if s:
                p = ((j+2*s) % 5)/4
                row[(slot+2) % 6] = [(p, s-1, s-j, .25), (1-p, j % s, j/2, .5)]
                if j % 3 == 1:
                    row[(slot+4) % 6] = [(1, 0, s, 1)]
            states.append(row)
        yield f'grid-{j:02}', states


def enumerate_choices(states, summary):
    """Enumerate full action assignments without optimizing the recurrence."""
    choices = [[i for i, a in enumerate(row) if a is not None] for row in states]
    maxima = [{} for _ in states]
    count = 0
    for assignment in product(*choices):
        values = []
        count += 1
        for i, k in enumerate(assignment):
            selected = states[i][k]
            if isinstance(selected, list):
                v = sum(Fraction(p)*(values[child]+Fraction(reward)-Fraction(fee))
                        for p, child, reward, fee in selected)
            else:
                v = Fraction(selected)
            if k not in maxima[i] or v > maxima[i][k]:
                maxima[i][k] = v
            values.append(v)
    for row, record in zip(maxima, summary['states'], strict=True):
        best = max(row.values())
        need(best == record['value'], 'enumerated value')
        need(min(k for k in row if row[k] == best) == record['action'], 'enumerated tie')
        need(all(row.get(j) == value for j, value in enumerate(record['q'])), 'enumerated scores')
    return count

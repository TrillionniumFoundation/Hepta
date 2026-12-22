"""Prospective finite macro planning, before a provider search is dispatched.

This is a new experimental controller, not a replacement for any historical
campaign. Native NDU and the strong ordinary controller receive the identical
complete finite plan table. Forecasts and a registered failure penalty are
decision inputs; neither is an observed cost or an economic result.
"""
from __future__ import annotations

from copy import deepcopy
from fractions import Fraction
import itertools
import statistics

from hepta.hia_agent_macro_policy import digest, ledger_totals
from hepta.hia_ndu_optimizer import _native_rank, ns_to_ms_q32
from hepta.hia_ndu_scalar_selection import resolve_scalar_selection

SCHEMA = 'hepta.hia.agent.prospective-advice.v1'
STATE_SCHEMA = 'hepta.hia.agent.prospective-state.v1'
ARMS = ('fixed', 'greedy', 'ordinary', 'ndu')
TRANSFORMS = ('algebraic_cancellation', 'specification_reconstruction')
INSTRUCTIONS = {
    'algebraic_cancellation': (
        'Search by removing redundant arithmetic and cancelling reversible '
        'operations in the public baseline. Preserve all wrapping u8 behavior '
        'and the ABI. Return the complete program, not a patch.'),
    'specification_reconstruction': (
        'Search by constructing a smaller implementation from the public '
        'mathematical specification. Preserve its exact operation order, '
        'wrapping u8 behavior and ABI. Return the complete program.'),
}
DEFAULT_FORECAST = {'search_wall_ns': 20_000_000_000,
    'search_uncertainty_ns': 5_000_000_000, 'search_model_tokens': 8192,
    'transition_ns': 2_000_000, 'transition_uncertainty_ns': 10_000_000,
    'undelivered_penalty_ns': 180_000_000_000}
MAX_NS = 10**15
MAX_TOKENS = 100_000_000


def require(ok, message):
    if not ok:
        raise ValueError('E_HIA_PROSPECTIVE: ' + message)


def integer(value, label, maximum=MAX_NS, minimum=0):
    require(type(value) is int and minimum <= value <= maximum, label)
    return value


def ceiling(value):
    return (value.numerator + value.denominator - 1) // value.denominator


def _attempt(row):
    require(type(row) is dict and set(row) == {'action', 'wall_ns', 'model_tokens',
        'quality_complete', 'settled', 'receipt_sha256'}, 'closed attempt observation')
    require(row['action'] in TRANSFORMS and type(row['quality_complete']) is bool
        and type(row['settled']) is bool, 'attempt action/settlement/quality')
    integer(row['wall_ns'], 'attempt elapsed wall')
    if row['model_tokens'] is not None:
        integer(row['model_tokens'], 'attempt tokens', MAX_TOKENS)
    require(type(row['receipt_sha256']) is str and len(row['receipt_sha256']) == 64
        and all(c in '0123456789abcdef' for c in row['receipt_sha256']), 'attempt receipt identity')


def fit_forecast(calibration, attempts, defaults=DEFAULT_FORECAST):
    """Use only earlier calibration and this cell's past observations.

    Every known failed attempt enters both the cost estimator and the smoothed
    success count. Unknown costs remain an admission failure, never zero. This
    small empirical model is not a learned-world-model or probability guarantee.
    """
    require(type(calibration) is list and len(calibration) <= 2, 'two prior calibration cells maximum')
    require(type(attempts) is list and len(attempts) <= 3, 'three original attempts maximum')
    require(defaults == DEFAULT_FORECAST, 'new priors require a separately versioned protocol')
    rows = []
    transitions = []
    for cell in calibration:
        require(type(cell) is dict and set(cell) == {'task_id', 'quality_complete',
            'attempts', 'adoption_and_rollback_wall_ns', 'result_receipt_sha256'}, 'calibration observation shape')
        require(type(cell['quality_complete']) is bool and type(cell['attempts']) is list
            and len(cell['attempts']) <= 3, 'calibration attempt bound')
        integer(cell['adoption_and_rollback_wall_ns'], 'calibration transition')
        if cell['quality_complete']:
            transitions.append(cell['adoption_and_rollback_wall_ns'])
        rows.extend(cell['attempts'])
    rows.extend(attempts)
    for row in rows:
        _attempt(row)
    require(len({r['receipt_sha256'] for r in rows}) == len(rows), 'duplicate attempt observations')
    known = all(row['settled'] and row['model_tokens'] is not None for row in rows)
    models = {}
    for action in TRANSFORMS:
        observed = [r for r in rows if r['action'] == action and r['settled'] and r['model_tokens'] is not None]
        times = [r['wall_ns'] for r in observed]
        tokens = [r['model_tokens'] for r in observed]
        successes = sum(r['quality_complete'] for r in observed)
        # Cost reservations retain failures and use an observed maximum; an
        # additional registered uncertainty is not a hard future bound.
        models[action] = {'attempts': len(observed), 'successes': successes,
            'wall_ns': max(times) if times else defaults['search_wall_ns'],
            'uncertainty_ns': max(defaults['search_uncertainty_ns'], max(times)-min(times)) if times
                else defaults['search_uncertainty_ns'],
            'model_tokens': max(tokens) if tokens else defaults['search_model_tokens'],
            'success_numerator': successes + 1, 'success_denominator': len(observed) + 2,
            'evidence': [r['receipt_sha256'] for r in observed]}
    return {'schema': 'hepta.hia.agent.prospective-forecast.v1', 'complete': known,
        'actions': models, 'transition_ns': int(statistics.median(transitions)) if transitions
            else defaults['transition_ns'],
        'transition_uncertainty_ns': max(defaults['transition_uncertainty_ns'], max(transitions)-min(transitions))
            if transitions else defaults['transition_uncertainty_ns'],
        'undelivered_penalty_ns': defaults['undelivered_penalty_ns'],
        'probability_is_calibrated_guarantee': False, 'forecast_is_observed_cost': False}


def make_state(*, budget, ledger, remaining_wall_ns, calibration, attempts,
               qualified_candidate, use_wall_ns, objective_sha256):
    require(type(budget) is dict and set(budget) == {'wall_ns', 'model_tokens'}, 'original budget shape')
    integer(budget['wall_ns'], 'original wall', minimum=1)
    integer(budget['model_tokens'], 'original tokens', MAX_TOKENS, 1)
    integer(remaining_wall_ns, 'remaining wall')
    integer(use_wall_ns, 'observed use wall')
    require(type(qualified_candidate) is bool, 'quality flag')
    totals = ledger_totals(ledger)
    require(remaining_wall_ns <= max(0, budget['wall_ns']-totals['observed_wall_ns']),
            'remaining allowance cannot refund unjournaled time')
    forecast = fit_forecast(calibration, attempts)
    return {'schema': STATE_SCHEMA, 'budget': deepcopy(budget), 'ledger': deepcopy(ledger),
        'observed_costs': totals, 'remaining_wall_ns': remaining_wall_ns,
        'remaining_model_tokens': budget['model_tokens']-totals['observed_model_tokens'],
        'remaining_proposals': 3-len(attempts), 'calibration': deepcopy(calibration),
        'attempts': deepcopy(attempts), 'qualified_candidate': qualified_candidate,
        'observed_use_wall_ns': use_wall_ns, 'forecast': forecast,
        'objective_sha256': objective_sha256,
        'information_scope': 'earlier own calibration and current-cell observations only'}


def _state(value):
    expected = make_state(budget=value['budget'], ledger=value['ledger'],
        remaining_wall_ns=value['remaining_wall_ns'], calibration=value['calibration'],
        attempts=value['attempts'], qualified_candidate=value['qualified_candidate'],
        use_wall_ns=value['observed_use_wall_ns'], objective_sha256=value['objective_sha256'])
    require(value == expected, 'derived state/forecast drift')
    return value


def plan_table(state):
    """Enumerate every length-1..3 plan, stopping after its first success.

    Expected completion loss and worst disclosed resource reservation are
    separate fields. A failure penalty can never be booked as elapsed wall time.
    """
    state = _state(state)
    forecast = state['forecast']
    finish = (state['observed_use_wall_ns'] + forecast['transition_ns']
        + forecast['transition_uncertainty_ns'])
    penalty = forecast['undelivered_penalty_ns']
    complete = state['observed_costs']['complete'] and forecast['complete']
    remaining, tokens = state['remaining_wall_ns'], state['remaining_model_tokens']

    def row(identity, actions):
        reach, expected, reserve, model_tokens = Fraction(1), Fraction(0), 0, 0
        for action in actions:
            model = forecast['actions'][action]
            cost = model['wall_ns'] + model['uncertainty_ns']
            expected += reach * cost
            reserve += cost
            model_tokens += model['model_tokens']
            reach *= 1-Fraction(model['success_numerator'], model['success_denominator'])
        # A checked incumbent already meets this strict maintenance request.
        # More searching adds cost without an invented quality reward.
        if state['qualified_candidate']:
            expected += finish
        else:
            expected += (1-reach)*finish + reach*penalty
        reserve += finish if actions or state['qualified_candidate'] else 0
        objective = ceiling(expected)
        feasible = (complete and remaining > 0 and tokens >= 0
            and reserve <= remaining and model_tokens <= tokens)
        return {'id': identity, 'actions': list(actions), 'first_action': actions[0] if actions else 'stop',
            'objective_forecast_ns': objective, 'objective_q32': ns_to_ms_q32(objective),
            'wall_reservation_ns': reserve, 'model_token_reservation': model_tokens,
            'first_action_reservation_ns': (forecast['actions'][actions[0]]['wall_ns']
                + forecast['actions'][actions[0]]['uncertainty_ns']) if actions else reserve,
            'feasible': feasible, 'failure_probability': {'numerator': reach.numerator, 'denominator': reach.denominator},
            'support_sha256': digest({'state': digest(state), 'actions': list(actions)}),
            'forecast_is_observed_cost': False}

    rows = [row('abstain', ())]
    for length in range(1, state['remaining_proposals']+1):
        for actions in itertools.product(TRANSFORMS, repeat=length):
            identity = 'plan.' + '.'.join('a' if action == TRANSFORMS[0] else 's' for action in actions)
            rows.append(row(identity, actions))
    require(len(rows) <= 15, 'complete finite plan table bound')
    return rows


def ordinary_selection(rows):
    feasible = [row for row in rows if row['feasible']]
    return min(feasible, key=lambda r: (r['objective_q32'], r['id'] != 'abstain', r['id']))['id'] if feasible else 'abstain'


def native_request(state, rows):
    return {'schema': 'hepta.hia.ndu-request.v1',
        'objective_sha256': digest({'objective': state['objective_sha256'], 'state': digest(state)}),
        'generation': len(state['attempts'])+1,
        'resource_cap_q32': ns_to_ms_q32(state['remaining_wall_ns']),
        'candidates': [{'id': r['id'], 'cost_q32': r['objective_q32'], 'uncertainty_q32': 0,
            'resource_q32': ns_to_ms_q32(r['wall_reservation_ns']),
            'hard_violation': not r['feasible'], 'support_sha256': r['support_sha256']} for r in rows]}


def select(state, arm, *, bridge=None, observer=None):
    require(arm in ARMS, 'registered arm')
    rows = plan_table(state)
    known = state['observed_costs']['complete'] and state['forecast']['complete']
    # The unchanged native scalar ABI requires a feasible incumbent. If even
    # finishing the checked incumbent no longer fits, retain the failure and
    # do not invent a zero-cost native incumbent.
    active = known and state['remaining_wall_ns'] > 0 and state['remaining_model_tokens'] >= 0 and rows[0]['feasible']
    selected, request, response, identity, resolution = 'abstain', None, None, None, None
    if active:
        if arm == 'ordinary':
            selected = ordinary_selection(rows)
        elif arm == 'fixed':
            scheduled = TRANSFORMS[len(state['attempts']) % len(TRANSFORMS)]
            selected = next((r['id'] for r in rows if r['actions'] == [scheduled] and r['feasible']), 'abstain')
        elif arm == 'greedy':
            choices = [r for r in rows if len(r['actions']) == 1 and r['feasible']]
            if choices and not state['qualified_candidate']:
                selected = min(choices, key=lambda r: (r['first_action_reservation_ns'], r['id']))['id']
        else:
            require(bridge is not None, 'native bridge required; no Python replacement')
            request = native_request(state, rows)
            response, identity = _native_rank(bridge, request,
                timeout_s=min(1_000_000_000, state['remaining_wall_ns']) / 1e9, observer=observer)
            resolution = resolve_scalar_selection(request, response)
            selected = resolution['selected_id']
    chosen = next(r for r in rows if r['id'] == selected)
    require(selected == 'abstain' or chosen['feasible'], 'controller selected infeasible continuation')
    return {'schema': SCHEMA, 'arm': arm, 'state_sha256': digest(state), 'plan_table': rows,
        'selected_id': selected, 'first_action': chosen['first_action'],
        'status': 'ADVISORY' if active else 'BLOCKED',
        'native_request': request, 'native_response': response, 'native_identity': identity,
        'selection_resolution': resolution, 'native_ndu_evaluated': response is not None,
        'ordinary_counterfactual_selected_id': ordinary_selection(rows),
        'counterfactual_is_a_measured_ordinary_arm': False,
        'decision_precedes_search': True, 'forecast_is_observed_benefit': False,
        'economic_benefit_established': False, 'authority': 'DENY_ALL'}


def dispatch_admission(state, advice, *, remaining_wall_ns, observed_costs):
    """Recheck actual controller spend before an irreversible provider dispatch."""
    integer(remaining_wall_ns, 'dispatch remaining wall')
    require(advice['state_sha256'] == digest(state) and advice['plan_table'] == plan_table(state),
            'dispatch is not bound to original plan state')
    require(observed_costs['observed_wall_ns'] >= state['observed_costs']['observed_wall_ns']
        and observed_costs['observed_model_tokens'] >= state['observed_costs']['observed_model_tokens'],
        'dispatch cannot refund observed costs')
    require(remaining_wall_ns <= state['remaining_wall_ns']
        and remaining_wall_ns <= max(0, state['budget']['wall_ns']-observed_costs['observed_wall_ns']),
        'dispatch cannot renew allowance')
    row = next(r for r in advice['plan_table'] if r['id'] == advice['selected_id'])
    remaining_tokens = state['budget']['model_tokens']-observed_costs['observed_model_tokens']
    allowed = (advice['status'] == 'ADVISORY' and observed_costs['complete']
        and remaining_wall_ns > 0 and row['feasible']
        and row['wall_reservation_ns'] <= remaining_wall_ns
        and row['model_token_reservation'] <= remaining_tokens)
    return {'schema': 'hepta.hia.agent.prospective-dispatch.v1', 'advice_sha256': digest(advice),
        'selected_id': advice['selected_id'], 'first_action': advice['first_action'],
        'remaining_wall_ns': remaining_wall_ns, 'remaining_model_tokens': remaining_tokens,
        'observed_costs': deepcopy(observed_costs), 'allowed': allowed,
        'reason': 'fits_original_remaining_allowance' if allowed else 'original_allowance_or_settlement_blocks_dispatch',
        'forecast_is_hard_bound': False, 'budget_increased': False}

"""One explicit, finite context model. No execution or selection authority."""
import json
from pathlib import Path
from struct import pack, iter_unpack
from tempfile import TemporaryDirectory

from backend import TARGET, ROOT, check, read, digest
from experiments.hia_multi_leaf.build import PLANS, invoke

FOLDER = ROOT/'experiments/hia_agent_costs'
PAIRS = ROOT/'experiments/hia_multi_leaf'
COST_SOURCE = '1ac677ebf7eb6905fbaef814df6ed19a2b58d10dd10984705b71b1c889b0fbb7'
COST_TOOL = '34486cbb02fc687c64f768febefa0095abd1bc8d8fe1439d791f3d0fa8910dba'
LINKS = '2a3041aed4440beca6ba8e26febfd737043f50bbb9d150840de2ee63e42913d5'
CALIBRATION = '0d4d5fe431e44714d5efd69c29653de5613a2456d3266fa7899c19734d922a9d'
MAX_COST = 1 << 40
MAX_TOTAL = 1 << 43
MAX_BATCH = 1 << 16


def bounded(maximum, missing=False):
    return dict(type=['integer','null'] if missing else 'integer',minimum=0,maximum=maximum)


def vector(maximum, missing=False):
    return dict(type='array',items=bounded(maximum,missing),minItems=5,maxItems=5)


FIELDS={
    'target':{'type':'string','const':TARGET},
    'profile_sha256':{'type':'string','pattern':'^[0-9a-f]{64}$'},
    'chain_batches':vector(MAX_BATCH),
    'free_batches':vector(MAX_BATCH),
    'max_changes':bounded(5),
    'budget_ns':bounded(MAX_TOTAL),
    'fixed_ns':bounded(MAX_COST,True),
    'incremental_ns':vector(MAX_COST,True),
    'proposal_mask':bounded(31),
}


def encoded(x):
    return json.dumps(x,sort_keys=True,separators=(',',':')).encode('ascii')


def calibration():
    raw, linked=read(PAIRS/'run1.json'),read(PAIRS/'native/links.json')
    check(digest(raw)==CALIBRATION and digest(linked)==LINKS, 'changed_calibration')
    obs=json.loads(raw)
    images={r['plan']:r for r in json.loads(linked)['rows']}
    check(obs['calls_per_sample']==1048576 and obs['routes'][:2]==['ordinary','fold'], 'cost_units')
    matrix=[]
    for n,plan in enumerate(PLANS,start=2):
        image=images[plan]
        orig,fold=obs['binaries'][str(n)][:2]
        check(orig==image['ordinary']['image'] and fold==image['fold']['image'], 'changed_cost_images')
        rates={}
        for mode in ('chain','free'):
            pairs=obs['times_ns'][f'{n}-{mode}']
            check(len(pairs)==24 and all(type(v) is int and v>0 for p in pairs for v in p), 'cost_pairs')
            rates[mode]=min(p[0]-p[1] for p in pairs)
            check(0<rates[mode]<(1<<32),'cost_range')
        matrix.append(dict(plan=plan,mask_bit=1<<(n-2),core_sha256=image['core'],
                           ordinary_sha256=orig,fold_sha256=fold,observed_min_saving_ns=rates))
    return dict(schema='hia.experimental.five-fold-context.v1',target=TARGET,cpu=obs['cpu_info'],
                calls_per_batch=obs['calls_per_sample'],timing_sha256=CALIBRATION,
                images_sha256=LINKS,scores_source=COST_SOURCE,scores_image=COST_TOOL,programs=matrix)


def guide():
    profile=calibration()
    example=dict(target=TARGET,profile_sha256=digest(encoded(profile)),
                 chain_batches=[0]*5,free_batches=[0]*5,max_changes=5,budget_ns=0,
                 fixed_ns=None,incremental_ns=[None]*5,proposal_mask=0)
    return dict(profile=profile,example=example,rule=(
        'Use only these five exact measured pairs and this CPU. Each index selects arity 2 through 6. '
        'One batch is 1048576 calls. Bits 0 through 4 identify proposed folds. '
        'Supply projected per-change nanoseconds plus a common one-time cost for any nonempty set. '
        'Include planning, build, verification, switching and rollback. Null means unknown, never free. '
        'The minimum of 24 measured paired savings is a sample statistic, not a lower bound. '
        'The table assumes additive, noninteracting times and never changes a live slot.'))


def frames(args, profile):
    check(set(args)==set(FIELDS) and args['target']==TARGET,'cost_fields')
    check(args['profile_sha256']==digest(encoded(profile)),'stale_profile')
    def valid(x,bound):
        return type(x) is int and 0<=x<=bound
    for name in ('chain_batches','free_batches','incremental_ns'):
        v=args[name]
        check(type(v) is list and len(v)==5 and all(
              valid(x,MAX_COST if name=='incremental_ns' else MAX_BATCH)
              or (name=='incremental_ns' and x is None) for x in v),'cost_vector')
    for field,limit in [('max_changes',5),('budget_ns',MAX_TOTAL),('proposal_mask',31)]:
        check(valid(args[field],limit),'cost_range')
    check(args['fixed_ns'] is None or valid(args['fixed_ns'],MAX_COST),'cost_range')
    if args['fixed_ns'] is None or None in args['incremental_ns']:
        return None
    packet=pack('<8sQQQ',b'HIACOST1',args['max_changes'],args['budget_ns'],args['fixed_ns'])
    for i,r in enumerate(profile['programs']):
        rates=r['observed_min_saving_ns']
        packet+=pack('<5Q',args['chain_batches'][i],args['free_batches'][i],
                     rates['chain'],rates['free'],args['incremental_ns'][i])
    return packet


def oracle(args, profile):
    result=[]
    for mask in range(32):
        chosen=[i for i in range(5) if mask & (1<<i)]
        costs=args['fixed_ns'] if mask else 0
        costs+=sum(args['incremental_ns'][i] for i in chosen)
        gain=sum(args[mode+'_batches'][i]*profile['programs'][i]['observed_min_saving_ns'][mode]
                 for i in chosen for mode in ('chain','free'))
        ok=costs<=args['budget_ns'] and len(chosen)<=args['max_changes']
        result.append((len(chosen),costs,gain,int(ok)))
    return result


def assess(backend,args):
    profile=calibration()
    frame=frames(args,profile)
    common=dict(profile_sha256=args['profile_sha256'],request_sha256=digest(encoded(args)),
                prices='client forecast',timing='recorded calibration',applicable_to_other_devices=False)
    if frame is None:
        return dict(**common,status='unknown',decision='retain',reason='incomplete_costs')
    source=read(FOLDER/'score.hepta')
    check(digest(source)==COST_SOURCE,'score_source')
    with TemporaryDirectory() as tmp:
        tool=invoke(backend.code,source,Path(tmp))
        check(digest(tool)==COST_TOOL,'score_tool')
        scores=invoke(tool,frame,Path(tmp))
    check(len(scores)==1024, 'score_length')
    rows=list(iter_unpack('<4Q',scores))
    check(rows==oracle(args,profile), 'score_disagreement')
    table=[dict(mask=i,changes=n,paid_ns=c,projected_saving_ns=g,net_ns=g-c,feasible=bool(ok))
           for i,(n,c,g,ok) in enumerate(rows)]
    # Exact enumeration for this stated model. Break ties toward fewer changes, then lower cost.
    best=max((r for r in table if r['feasible']),
             key=lambda r:(r['net_ns'],-r['changes'],-r['paid_ns'],-r['mask']))
    proposal=table[args['proposal_mask']]
    result='retain' if best['mask']==0 else 'matches' if best==proposal else 'revise'
    return dict(**common,status='modeled',decision=result,proposal=proposal,best=best,table=table,
                packet_sha256=digest(frame),score_sha256=digest(scores),scorer_sha256=digest(tool))

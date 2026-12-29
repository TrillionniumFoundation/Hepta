"""Verify real observation losses, original jobs, slot effects, cancellation and timeout."""
from argparse import ArgumentParser
from contextlib import redirect_stdout
from copy import deepcopy
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import runpy
import tempfile

HERE = Path(__file__).resolve().parent
ROUTES = ('local','cross')
STOPS = ('cancel','timeout')
SOURCES = {
    'interrupted_controller.py':'c8cf4ad746d877e0f5f864621958ab2e82771792e8abb22cef32eefeaac7f36f',
    'interrupted_loopback.py':'9c40f01d564ce98c02df59e1c9335a62d92ec7ffd55b341a4ee74ac594c44ca8',
    'disconnect.py':'9f176b1c3be04011411829ea45631d8b1f87013314d3bac7284da9f4b0c3cf4c',
}


def require(ok,reason):
    if not ok:
        raise ValueError(reason)


def pin(p):
    return sha256(p.read_bytes()).hexdigest()


def load(p):
    return json.loads(p.read_bytes())


def verify(x,source,bridge,pins,previous,audit):
    match = previous['match']
    valid = previous['valid']
    def hashes(d,names):
        require(all(valid(d[k]) for k in names),'missing receipt commitment')
    records = []
    for route in ROUTES:
        c = x[route+'_recovery']
        w = x[route+'_ledger']
        base = source[route+'_controller']
        match(c,schema='hepta.audit.interrupted-controller.v1',controller_sha256=pins[route+'_controller'],
              initial_and_restarted_controllers=5,production=False,
              runtime_validator_sha256=audit['VALIDATOR'],journal_sha256=base['journal_sha256'])
        match(w,schema='hepta.audit.interrupted-worker.v1',worker_sha256=pins[route+'_worker'],
              database_sha256=bridge['lanes'][route]['database_sha256'],
              production=False,remaining_leases=0,retained_versions=2)
        require(valid(c['recovery_sha256']) and len(c['reports'])==len(w['reports'])==2,'both transitions')
        for i,(tool,index) in enumerate((('hia_adopt',23),('hia_rollback',26))):
            first,second = c['reports'][i],w['reports'][i]
            state = source[route+'_worker']['states']
            match(first,tool=tool,previous=state[i],current=state[i+1],direct_ssh=True,disconnect_exit=-9,
                  first_state='running',same_inventory=True,restarts=2,
                  conflict_code='HIA_OWNER_UNAVAILABLE',conflict_error=-32603,
                  owners_before=22+2*i,owners_after=23+2*i,undelivered_sha256=first['response_sha256'],
                  report_sha256=base['sequence'][index-1]['report_sha256'])
            match(second,cancelled=False,timed_out=False,terminal_jobs=1,request_rows=1,cost_rows=1,
                  **{k:first[k] for k in ('tool','previous','current','job_sha256','report_sha256',
                     'request_sha256','owner_key','arguments_sha256','response_sha256')})
            hashes(first,('accepted_sha256','conflict_sha256','owner_file_sha256','report_sha256',
                          'job_sha256','owner_key','request_sha256','arguments_sha256','response_sha256'))
            hashes(second,('receipt_sha256','raw_exit_sha256'))
            pending = first['pending_counts']
            require(set(pending)=={'accepted','unknown'} and type(pending['accepted']) is int
                    and pending['accepted']>=1 and type(pending['unknown']) is int and pending['unknown']==0,
                    'original operation confirmed in progress')
            records.append(first)
    for case in STOPS:
        c,w = [x[case+'_'+name] for name in ('controller','worker')]
        control = x['status'][case]
        cancel = case=='cancel'
        match(c,schema='hepta.audit.observation-stop-controller.v1',case=case,production=False,
              tool='hia_slot_status',binary_sha256=previous['BINS']['cross'],owner_count=1,
              first_state='running',timeout_seconds=120 if cancel else 4,
              state='cancelled' if cancel else 'timed_out',exit_code=-15 if cancel else 124,
              cancelled=cancel,timed_out=not cancel,complete=True,durable=True,
              terminal_publication_confirmed=True,restart=True,observation_count=3,outcome='unknown',
              error='HIA_WORKER_TERMINATED',action='observe_original',conflict='HIA_OWNER_UNAVAILABLE',
              same_owner=True)
        match(w,schema='hepta.audit.observation-stop-worker.v1',stdout_bytes=0,stderr_bytes=0,
              counts=dict(slots=0,leases=0,versions=0,requests=0,costs=0),
              **{k:c[k] for k in ('case','production','tool','config_sha256','profile_sha256','job_sha256',
                  'request_sha256','operation_sha256','owner_key','owner_count','timeout_seconds','exit_code',
                  'cancelled','timed_out','complete','durable','terminal_publication_confirmed')})
        match(control,case=case,controller_sha256=pins[case+'_controller'],retry=False,
              streams_empty=True,acknowledgement=(dict(result='stop_requested',termination_confirmed=False,
                       atomic_identity=True,reconcile_via='process_status') if cancel else None))
        require(type(control['status_count']) is int and control['status_count']>=1,'status beyond acknowledgement')
        hashes(control,('terminal_sha256','conflict_sha256'))
        hashes(c,('config_sha256','profile_sha256','job_sha256','operation_sha256','owner_file_sha256',
                  'response_sha256','journal_sha256','request_sha256','owner_key'))
        hashes(w,('database_sha256','exit_sha256','witness_sha256','lock_sha256'))
        if cancel:
            require(valid(c['ack_sha256']) and valid(w['cancel_request_sha256']),'original cancellation request')
        else:
            require(c['ack_sha256'] is w['cancel_request_sha256'] is None,'timeout gained cancellation')
        records.append(c)
    for k in ('job_sha256','owner_key','response_sha256','request_sha256','owner_file_sha256'):
        require(len(set(r[k] for r in records))==6,'different original jobs '+k)


def mutate(x,fn):
    def invalid(data):
        try:
            fn(data)
        except (KeyError,ValueError,IndexError,TypeError):
            return True
        return False
    def visit(node):
        n = 0
        for k in (node if type(node) is dict else range(len(node))):
            value = node[k]
            if type(value) in (dict,list) and value:
                n += visit(value)
            else:
                node[k] = None if value is not None else 'a'*64
                try:
                    require(invalid(x),'unverified '+str(k))
                finally:
                    node[k] = value
                n += 1
        return n
    count = visit(x)
    defects = 0
    for route in ROUTES:
        for index in range(2):
            for kind in ('stale','owner_count','relaunch','same_epoch','effect_count','fake_disconnect',
                         'bad_conflict','lost_receipt','other_key','terminal_only'):
                bad = deepcopy(x)
                c,w = [bad[route+'_'+part]['reports'][index] for part in ('recovery','ledger')]
                if kind=='stale':
                    c['response_sha256'] = w['response_sha256'] = 'e'*64
                elif kind=='owner_count':
                    c['owners_after'] += 1
                elif kind=='relaunch':
                    c['job_sha256'] = w['job_sha256'] = bad[route+'_ledger']['reports'][1-index]['job_sha256']
                elif kind=='same_epoch':
                    c['current'] = w['current'] = c['previous']
                elif kind=='effect_count':
                    w['cost_rows'] = 2
                elif kind=='fake_disconnect':
                    c['direct_ssh'] = False
                elif kind=='bad_conflict':
                    c['conflict_code'] = 'HIA_WORKER_TERMINATED'
                elif kind=='lost_receipt':
                    c['report_sha256'] = w['report_sha256'] = 'd'*64
                elif kind=='other_key':
                    w['owner_key'] = 'c'*64
                elif kind=='terminal_only':
                    c['first_state'] = 'succeeded'
                require(invalid(bad),kind)
                defects += 1
    for case in STOPS:
        for kind in ('success','duplicate','bad_state','agent_effect','bad_terminal','invented_report'):
            bad = deepcopy(x)
            c,w = [bad[case+'_'+part] for part in ('controller','worker')]
            if kind=='success':
                c['outcome']='completed'
            elif kind=='duplicate':
                c['owner_count']=w['owner_count']=2
            elif kind=='bad_state':
                c['timed_out']=w['timed_out']=case=='cancel'
            elif kind=='agent_effect':
                w['counts']['requests']=1
            elif kind=='bad_terminal':
                c['terminal_publication_confirmed']=w['terminal_publication_confirmed']=False
            else:
                w['stdout_bytes']=1
            require(invalid(bad),kind)
            defects += 1
    return count,defects


def check(checkout,previous,adapter,folder):
    entries = [line.split('  ') for line in (HERE/'SHA256SUMS').read_text().splitlines()]
    files = {p.name for p in HERE.iterdir() if p.suffix in ('.py','.md','.json')}
    require(len(entries)==len(files) and {name for _,name in entries}==files
            and all(pin(HERE/n)==s for s,n in entries),'published files')
    support = adapter/'qualification/check.py'
    require(pin(support)=='45b311039cb3875fad63c1bbf8f9c4d031ce4eb1cc8c2bd6f34eee7b38a59fd5','adapter checker')
    local = runpy.run_path(str(support))
    require(all(pin(previous/k)==v for k,v in local['HELPERS'].items()),'driver source')
    prior = runpy.run_path(str(previous/'check.py'))
    audit = runpy.run_path(str(previous/'audit_owned.py'))
    base = runpy.run_path(str(previous/'stage.py'))
    bridge = load(folder/'bridge.json')
    library = bridge['drivers'][local['SO']]
    require(folder!=HERE or library==local['LIVE_PIN'],'original library')
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)/'staged'
        with redirect_stdout(StringIO()):
            runpy.run_path(str(HERE/'stage.py'))['stage'](checkout,previous,adapter,d,None,library)
        require(folder!=HERE or all(pin(d/f)==v for f,v in SOURCES.items()),'new controller pins')
        drivers = {k:pin(d/k) for k in ('owned.py','owned_controller.py','ordinary_audit.py',
                       'owned_loopback.py','owned_coordinator.py','local_f0.py')}
        drivers[local['SO']] = library
        ordinary = runpy.run_path(str(d/'interrupted_check.py'))
        stream = StringIO()
        with redirect_stdout(stream):
            ordinary['run'](folder)
        f0 = json.loads(stream.getvalue())
        prior['match'](f0,terminal_jobs=56,cold_consumers=12,restart_replays=18,field_mutations_rejected=118,
                       contradictions_rejected=20,production=False)
    original = {route+'_'+label for route in ROUTES for label in ('controller','worker')}
    extra = {route+'_'+label for route in ROUTES for label in ('ledger','recovery')}
    extra.update(case+'_'+label for case in STOPS for label in ('controller','worker'))
    extra.add('status')
    pins = {name:pin(folder/(name+'.json')) for name in original|extra}
    source = {name:load(folder/(name+'.json')) for name in original}
    x = {name:load(folder/(name+'.json')) for name in extra}
    def verify_bridge(b):
        local['check_bridge'](b,(prior,audit,base,ordinary),pins,source,drivers)
    verify_bridge(bridge)
    bridge_cases = local['substitutions'](bridge,verify_bridge)
    def paired(data):
        verify(data,source,bridge,pins,prior,audit)
    paired(x)
    fields,defects = mutate(x,paired)
    pending = sum(r['pending_counts']['accepted'] for route in ROUTES for r in x[route+'_recovery']['reports'])
    print(json.dumps(dict(lifecycle_jobs=56,stop_jobs=2,ssh_observers_lost=4,withheld_deliveries=4,
        crash_restarts=8,original_job_pending_observations=pending,changed_key_conflicts=6,
        ordinary_replays=18,terminal_unknown_observations=6,active_leases=0,
        field_variants=fields,semantic_variants=defects,bridge_variants=bridge_cases,
        f0_variants=138,production=False),sort_keys=True))


if __name__=='__main__':
    p=ArgumentParser()
    p.add_argument('--checkout',type=Path)
    p.add_argument('--previous',type=Path,default=HERE.parent)
    p.add_argument('--adapter',type=Path)
    p.add_argument('--rerun',type=Path,default=HERE)
    a=p.parse_args()
    root=a.checkout or next(d for d in HERE.parents if (d/'docs/evidence/hia-mcp-e61e613').is_dir())
    check(root,a.previous,a.adapter or root/'rust/hia-local-f0',a.rerun)

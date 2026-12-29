"""Join the paired readback reports to the fresh cross-host lifecycle and managed calls."""
import argparse
import contextlib
from copy import deepcopy
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import runpy
import tempfile

HERE = Path(__file__).resolve().parent
PREVIOUS = {
    'audit_owned.py':'c4b19d5eded9561df8261a51b18edb89e200bcaf10b9b92f02f4566fb2feb5c7',
    'stage.py':'c22266abeb6768e275e88268881a0138d57f424cfdc4dbc53a5b0b0eb060d5dd',
    'check.py':'47f72801278278dbff965527fb712857433544c42fb680beb92b579812f3ae5d'}
PAGES = {'compiler':'6d320c03692db09ba98c80d9c7873a86c90e65eff2cd9e92c973442be76c0653',
         'scratch':'b06b92806438ba76e74c6c5a114bfa8943d375972ae9bc9765a95cb219f777e8'}
FILES = ('cross_controller','cross_worker','cross_managed','reader-controller','reader-worker','readback')


def require(ok,why):
    if not ok:
        raise ValueError(why)


def pin(path):
    return sha256(path.read_bytes()).hexdigest()


def digest(s):
    return type(s) is str and re.fullmatch('[0-9a-f]{64}',s) is not None


def distinct(values,n):
    return len(values)==len(set(values))==n and all(digest(x) for x in values)


def verify(data,pins,tools):
    prior,audit,stage,ordinary = tools
    match = prior['match']
    c,w,m,a,b,q = (data[name] for name in FILES)
    original = sorted(ordinary['proof']('cross',c,w))
    match(c,binary_sha256=prior['BINS']['cross'])
    match(m,config_sha256=c['config_sha256'],worker_report_sha256=pins['cross_worker'],
          consumer_sha256=stage['LIVE']['owned.py'],cold_managed_processes=14,launch_barriers=2,
          active=0,owner='closed',lease='released',call='complete',pending=0,acquisitions=1,
          completed_calls=1,release_results=1,matching_replay=True,denials=audit['REFUSALS'])
    prior['verify_events'](m['events'])
    require(prior['pin'](m['buffers'])=='6663671a24446e62114ab43a8a5fa9221fd12a869053093e43bd7ac9c70ab83b'
            and digest(m['records_sha256']) and len(m['snapshots'])==4,'managed invocation')
    for s,i,status in zip(m['snapshots'],(22,25,27,29),w['slot_snapshots']):
        match(s,sequence=i,**{k:status[k] for k in ('label','generation','epoch','leases')})
    for report,name in ((a,'controller'),(b,'worker')):
        match(report,schema='hepta.audit.managed-reader-'+name+'.v1',production=False,original_jobs=28,
              original_unchanged=True,new_jobs=40,original_reports=original,profile_sha256=c['profile_sha256'],
              binding_sha256=m['binding_sha256'],result_sha256=m['result_sha256'])
    match(a,config_sha256=c['config_sha256'],binary_sha256=c['binary_sha256'],cursor_count=25,
          paged_program_sha256=w['compiled_image_sha256'],proof_claims=w['claims'],
          **{k:b[k] for k in ('records','sizes','retained_sha256','transaction_sha256','plan_sha256')})
    match(b,database_before=m['database_sha256'])
    match(q,schema='hepta.audit.managed-readback.v1',production=False,cursors=25,
          worker_summary_sha256=pins['reader-worker'],request_order=a['replay_order'])
    require(distinct([a['plan_sha256'],a['transaction_sha256'],a['journal_sha256'],a['binding_sha256'],
                      a['result_sha256'],b['database_before'],b['database_after'],b['raw_terminal_set_sha256']],8),
            'transaction and custody digests')
    require(len(q['snapshots'])==2,'fresh slot observations')
    for item in q['snapshots']:
        match(item,authority=False,current=dict(generation='0',epoch='2'),leases=0,
              ledger_receipt_sha256=m['snapshots'][-1]['ledger_receipt_sha256'])
    for field in ('request_sha256','journal_state_sha256','ledger_receipt_sha256'):
        group = m['snapshots'] + ([] if field=='ledger_receipt_sha256' else q['snapshots'])
        require(distinct([x[field] for x in group],len(group)),'native observation '+field)
    order = a['replay_order']
    reports = a['records']
    require(distinct(order,40) and set(order)==set(reports) and
            not (set(original)&{row['report_sha256'] for row in reports.values()}),'new jobs and all replays')
    for field in ('arguments_sha256','response_sha256','report_sha256','job_sha256'):
        require(distinct([row[field] for row in reports.values()],40),'independent '+field)
    names = ['core','encoding','lowering','build','evaluation','adoption','rollback',
             'input','output','compiler','scratch']
    sizes = a['sizes']
    refs = a['retained_sha256']
    require(set(sizes)==set(a['pages'])==set(q['pages'])==set(refs)==set(names)
            and distinct(list(refs.values()),11),'eleven artifacts')
    match(sizes,compiler=719784,input=436,output=8192,scratch=1048576)
    match(refs,compiler=w['compiler_native_sha256'],
          **{k:m['buffers'][i]['sha256'] for i,k in enumerate(('input','output','scratch'))})
    labels = ['before']
    sequence = [order[0]]
    require(set(q['refusals'])=={'E_HIA_CURSOR','E_HIA_ARTIFACT_IDENTITY'},'specific denials')
    for label in names:
        n = sizes[label]
        pages = q['pages'][label]
        require(type(n) is int and n>0 and type(a['pages'][label]) is int and
                (n+65535)//65536==len(pages)==a['pages'][label],'page count')
        for i,page in enumerate(pages):
            match(page,bytes=min(65536,n-i*65536))
            require(digest(page['sha256']),'page bytes')
            labels.append(label)
            sequence.append(page['request_sha256'])
            if label=='compiler' and i==0:
                labels.append('different-buffer-cursor')
                sequence.append(q['refusals']['E_HIA_CURSOR'])
        if label in PAGES:
            require(prior['pin']([p['sha256'] for p in pages])==PAGES[label],'ordered multi-page contents')
        else:
            require(len(pages)==1 and pages[0]['sha256']==refs[label],'exact single page '+label)
    labels.extend(['different-buffer-digest','after'])
    sequence.extend([q['refusals']['E_HIA_ARTIFACT_IDENTITY'],order[-1]])
    require(labels==a['labels'] and sequence==order,'replay order and negative controls')
    for key,label in zip(sequence,labels):
        match(reports[key],tool='hia_slot_status' if label in ('before','after') else 'hia_read',
              status='rejected' if label.startswith('different-buffer-') else 'completed')


def mutations(data,pins,tools):
    def denied(bad):
        try:
            verify(bad,pins,tools)
        except (TypeError,KeyError,ValueError,IndexError):
            return True
        return False
    def tests(o):
        if type(o) in (dict,list):
            count = 0
            for k in (o if type(o) is dict else range(len(o))):
                v = o[k]
                if type(v) in (dict,list):
                    count += tests(v)
                else:
                    o[k] = 'invalid' if v is None else None
                    try:
                        require(denied(data),'unverified '+str(k))
                    finally:
                        o[k] = v
                    count += 1
            return count
        return 0
    count = sum(tests(data[name]) for name in FILES)
    cases = ('body_reentered','active_lease','binding','proof','program','cursor_loss',
             'new_report_as_old','repeat_job','split_response','wrong_denial','reorder',
             'truncated','stale_snapshot','mutated_ledger','wrong_buffer','end_authority',
             'swapped_page','missing_rollback','same_replay','withdrawal')
    for case in cases:
        x = deepcopy(data)
        c,w,m,a,b,q = (x[name] for name in FILES)
        one,two = a['replay_order'][:2]
        if case=='body_reentered':
            m['events']['replay'] = [['invoke',1]]
        elif case=='active_lease':
            m['active'] = 1
        elif case=='binding':
            a['binding_sha256'] = b['binding_sha256'] = 'a'*64
        elif case=='proof':
            a['proof_claims']['lowering_refinement'] = w['claims']['lowering_refinement'] = 'proved'
        elif case=='program':
            a['paged_program_sha256'] = 'b'*64
        elif case=='cursor_loss':
            a['cursor_count'] = q['cursors'] = 24
        elif case=='new_report_as_old':
            for r in (a,b):
                r['records'][one]['report_sha256'] = r['original_reports'][0]
        elif case=='repeat_job':
            for r in (a,b):
                r['records'][one]['job_sha256'] = r['records'][two]['job_sha256']
        elif case=='split_response':
            a['records'][one]['response_sha256'] = 'c'*64
        elif case=='wrong_denial':
            for r in (a,b):
                r['records'][q['refusals']['E_HIA_CURSOR']]['status'] = 'completed'
        elif case=='reorder':
            a['replay_order'].reverse()
        elif case=='truncated':
            q['pages']['scratch'][-1]['bytes'] -= 1
        elif case=='stale_snapshot':
            q['snapshots'][1]['request_sha256'] = q['snapshots'][0]['request_sha256']
        elif case=='mutated_ledger':
            q['snapshots'][1]['ledger_receipt_sha256'] = 'd'*64
        elif case=='wrong_buffer':
            for r in (a,b):
                r['retained_sha256']['scratch'] = r['retained_sha256']['output']
        elif case=='end_authority':
            q['snapshots'][1]['authority'] = True
        elif case=='swapped_page':
            x,y = q['pages']['compiler'][:2]
            x['sha256'],y['sha256'] = y['sha256'],x['sha256']
        elif case=='missing_rollback':
            del q['pages']['rollback']
        elif case=='same_replay':
            q['request_order'][-1] = a['replay_order'][-1] = one
        elif case=='withdrawal':
            b['original_unchanged'] = False
        require(denied(x),'inconsistent '+case)
    return count,len(cases)


def check(previous,checkout,folder):
    checks = [s.split('  ') for s in (HERE/'SHA256SUMS').read_text().splitlines()]
    entries = {p.name for p in HERE.iterdir() if p.suffix in ('.json','.md','.py')}
    require(len(checks)==len(entries) and entries=={k for _,k in checks}
            and all(pin(HERE/k)==v for v,k in checks),'published checksums')
    require(all(pin(previous/name)==expected for name,expected in PREVIOUS.items()),'previous evidence drivers')
    prior = runpy.run_path(str(previous/'check.py'))
    audit = runpy.run_path(str(previous/'audit_owned.py'))
    stage = runpy.run_path(str(previous/'stage.py'))
    if checkout is None:
        checkout = next(d for d in HERE.parents if (d/stage['BASE']/'compiler/check.py').is_file())
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)/'reviewed'
        with contextlib.redirect_stdout(io.StringIO()):
            stage['stage'](checkout,d)
        ordinary = runpy.run_path(str(d/'ordinary_check.py'))
    tools = (prior,audit,stage,ordinary)
    data = {label:json.loads((folder/(label+'.json')).read_bytes()) for label in FILES}
    pins = {label:pin(folder/(label+'.json')) for label in FILES}
    verify(data,pins,tools)
    fields,contradictions = mutations(data,pins,tools)
    print(json.dumps(dict(lifecycle_jobs=28,lifecycle_replays=9,new_jobs=40,readback_replays=40,
          pages=36,bytes=sum(data['reader-controller']['sizes'].values()),artifacts=11,typed_refusals=2,
          fresh_slot_status=2,fields_rejected=fields,contradictions_rejected=contradictions,
          remote_consumer_invocation=False,production=False),sort_keys=True))


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--previous',type=Path,default=HERE.parent)
    p.add_argument('--checkout',type=Path)
    p.add_argument('--rerun',type=Path,default=HERE)
    args = p.parse_args()
    check(args.previous,args.checkout,args.rerun)

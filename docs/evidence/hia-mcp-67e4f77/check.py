"""Check the paired ordinary and managed trial and the exclusion of the separate paged profile."""
import argparse
import contextlib
from copy import deepcopy
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import runpy
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
BINS = {'local':'d261922517ce9639795906e47fa20fcd8ed71ab8e30f25a89a08c449cb9147f7',
        'cross':'6cec0b7b23f08c774ece5c25dd6c9a270dfc699ddf4ba61ccc0e2e767eb7a423'}
FILES = ('selection','discovery','managed','mixed','local_controller','cross_controller',
         'local_worker','cross_worker')
DIGEST = re.compile('[a-f0-9]{64}')


def require(ok,why):
    if not ok:
        raise ValueError(why)


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def canonical(value):
    return json.dumps(value,separators=(',',':'),sort_keys=True,allow_nan=False)


def pin(value):
    return sha256(canonical(value).encode()).hexdigest()


def match(row,**fields):
    require(all(canonical(row[k])==canonical(v) for k,v in fields.items()),'changed '+','.join(fields))


def valid(value):
    return type(value) is str and DIGEST.fullmatch(value) is not None


def verify_events(events):
    owner = lambda n:['owner',n]
    ledger = lambda n:['ledger',n]
    expected = {'close':[owner(8),owner(9)],
                'invoke':[ledger(1)]*2+[owner(5),['invoke',1]]+[ledger(1)]*4+[owner(6)]}
    acq = [events[n][:] for n in ('acquire-a','acquire-b')]
    initialized = [row for row in acq if row and canonical(row[0])==canonical(owner(1))]
    require(len(initialized)==1,'single owner initialization')
    initialized[0].pop(0)
    release = sorted(events.get(n,[]) for n in ('release-a','release-b'))
    require(set(events)<=set(expected)|{'acquire-a','acquire-b','release-a','release-b'}
            and all(events.values()) and canonical(sorted(acq))==canonical(sorted([
                [ledger(1),ledger(1)],[ledger(1),ledger(0),ledger(3),owner(4)]]))
            and canonical(release)==canonical([[],[ledger(1),ledger(2),owner(7)]]),'unique acquire and release')
    match(events,**expected)


def verify(r,pins,stage,audit):
    sel = r['selection']
    m = r['managed']
    d = r['discovery']
    mixed = r['mixed']
    paged,trace = r['cross-discovery'],r['traced']
    match(sel,schema='hepta.audit.owned-helper-bundle.v1',source_files=2202,cold_checks=11,production=False,
          compiler_sha256='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96')
    require(pin(sel['members'])=='e9bbf7644f77f04f99b7b0766a388831ed8e3704becb98ad2f80aa991e7c91da'
            and valid(sel['cold_report_sha256']),'all three built images and manifests')
    match(sel['installation'],native_helpers_sha256=stage['BUNDLE'])
    match(trace,compiler_sha256=sel['compiler_sha256'],cold_report_sha256=sel['cold_report_sha256'],
          cold_checks=11,generated_object_executed=False,whole_worker_self_hosted=False,
          machine_refinement_proved=False,identities=paged['installation'])
    match(paged,hepta=d['hepta'],runtime=d['runtime'],binary_sha256=BINS['cross'],
          manifest_pages=4,manifest_bytes=259797,total_pages=61,resource_count=39,
          preflight_schema='hepta.hia.candidate-preflight.v5',production=False,build_attested=False)
    require(paged['installation']['backend_sha256']!=sel['installation']['backend_sha256']
            and set(paged['installation'])=={'backend_sha256','worker_sha256','catalog_sha256'}
            and all(paged['installation'][k]==sel['installation'][k] for k in ('worker_sha256','catalog_sha256')),
            'separate profiles and common Worker')
    match(d,schema='hepta.hia.candidate-preflight.v2',binary_sha256=BINS['local'],captures_equal=True,
          entrypoint_observed=True,production_deployed=False,status='passed',reference_count=42,resource_count=42,
          total_pages=55,total_bytes=1261827,full_contract_file_sha256=paged['contract_sha256'],
          checks=paged['checks'],hepta=r['local_worker']['commit'],runtime=r['local_controller']['sources']['runtime'])
    match(d['checks'],hia_catalog_sha256=sel['installation']['catalog_sha256'],hia_tool_count=12,tool_count=126,
          whole_server_catalog_sha256='3e97237b1cecfcee2d9cb512fcbb34cc2b386909772f8dbf90dbfcb40af1932a')
    require(all(valid(d[k+'_sha256']) for k in ('source_pair','candidate','configuration','cleanup','probe',
                                               'verify','resources','full_contract_file')),'discovery pins')
    match(mixed,schema='hepta.audit.incompatible-profiles.v1',production=False,hepta_rejected=True,
          runtime_rejected=True,exit_code=1,worker_jobs=0,complete_sha256=paged['config_sha256'],
          selected_sha256=r['cross_controller']['config_sha256'])
    require(valid(mixed['stderr_sha256']) and valid(mixed['mixed_sha256']) and
            len({mixed[k+'_sha256'] for k in ('mixed','selected','complete')})==3,'mixed refusal')
    match(m,schema='hepta.audit.private-managed-f0.v1',production=False,runtime_validator_sha256=audit['VALIDATOR'])
    match(m['discovery'],summary_sha256=pins['discovery'],terminal_jobs=57)
    require(m['discovery']['ordered_stdio_calls']>=57 and all(valid(m['discovery'][k+'_sha256'])
            for k in ('transcript','receipt_set')),'discovery jobs')
    observed = []
    require(set(m['lanes'])==set(BINS),'two routes')
    for lane,binary in BINS.items():
        c = r[lane+'_controller']
        w = r[lane+'_worker']
        q = m['lanes'][lane]
        match(c,binary_sha256=binary)
        match(w,installation=sel['installation'])
        match(q,config_sha256=c['config_sha256'],worker_report_sha256=pins[lane+'_worker'],
              consumer_sha256=stage['LIVE']['owned.py'],cold_managed_processes=14,launch_barriers=2,
              active=0,owner='closed',lease='released',call='complete',pending=0,acquisitions=1,
              completed_calls=1,release_results=1,matching_replay=True,denials=audit['REFUSALS'])
        require(pin(q['buffers'])=='6663671a24446e62114ab43a8a5fa9221fd12a869053093e43bd7ac9c70ab83b',
                'three compiler buffers')
        verify_events(q['events'])
        require(len(q['snapshots'])==4,'snapshot count')
        for i,(s,seq) in enumerate(zip(q['snapshots'],(22,25,27,29))):
            worker_snapshot = w['slot_snapshots'][i]
            match(s,sequence=seq,**{k:worker_snapshot[k] for k in ('label','generation','epoch','leases')})
            require(all(valid(s[k+'_sha256']) for k in ('request','journal_state','ledger_receipt')),'receipts')
            observed.append(s)
    for k in ('binding','database','records','result'):
        values = {x[k+'_sha256'] for x in m['lanes'].values()}
        require(len(values)==2 and all(map(valid,values)),'independent '+k)
    for k in ('journal_state_sha256','request_sha256','ledger_receipt_sha256'):
        values = [x[k] for x in observed]
        if k=='ledger_receipt_sha256':
            require(values[0]==values[4],'common empty slot')
            del values[4]
        require(len(set(values))==len(values),'duplicate observation '+k)


def mutations(r,pins,stage,audit):
    paths = []
    def walk(parts,value):
        if isinstance(value,dict):
            for key,v in value.items():
                walk(parts+[key],v)
        elif isinstance(value,list):
            for key,v in enumerate(value):
                walk(parts+[key],v)
        else:
            paths.append(parts)
    for key in ('selection','discovery','mixed','managed'):
        walk([key],r[key])
    for path in paths:
        bad = deepcopy(r)
        current = bad
        for key in path[:-1]:
            current = current[key]
        current[path[-1]] = None
        try:
            verify(bad,pins,stage,audit)
        except (TypeError,KeyError,ValueError):
            continue
        raise ValueError('unchecked field '+str(path))
    tested = 0
    for lane in BINS:
        for defect in ('duplicate_body','lost_native_call','misplaced_release','pending_replay',
                       'owner_open','mixed_accepted','buffer_diverged','slot_abandoned','snapshot_reused'):
            bad = deepcopy(r)
            x = bad['managed']['lanes'][lane]
            events = x['events']
            if defect=='duplicate_body':
                events['replay'] = [['invoke',1]]
            elif defect=='lost_native_call':
                events['invoke'].pop()
            elif defect=='misplaced_release':
                events['pending-release'] = events.pop(next(k for k in events if k.startswith('release-')))
            elif defect=='pending_replay':
                x['denials']['pending-replay'] = 'E_HIA_OWNED_LEASE_CLOSED'
            elif defect=='owner_open':
                x['owner'] = 'open'
            elif defect=='mixed_accepted':
                bad['mixed']['runtime_rejected' if lane=='local' else 'hepta_rejected'] = False
            elif defect=='buffer_diverged':
                x['buffers'][1]['sha256'] = 'a'*64
            elif defect=='slot_abandoned':
                x['snapshots'][2]['leases'] = 1
            else:
                x['snapshots'][1]['request_sha256'] = x['snapshots'][2]['request_sha256']
            try:
                verify(bad,pins,stage,audit)
            except ValueError:
                tested += 1
            else:
                raise ValueError('undetected '+defect)
    return len(paths),tested


def run(checkout,folder,pipeline):
    rows = [line.split('  ') for line in (HERE/'SHA256SUMS').read_text().splitlines()]
    files = {x.name for x in HERE.iterdir() if x.suffix in ('.py','.json','.md')}
    require(len(rows)==len(files) and {name for _,name in rows}==files
            and all(sha(HERE/name)==v for v,name in rows),'published inventory')
    stage = runpy.run_path(str(HERE/'stage.py'))
    audit = runpy.run_path(str(HERE/'audit_owned.py'))
    if not checkout:
        checkout = next(d for d in HERE.parents if (d/stage['BASE']/'compiler/check.py').is_file())
    with TemporaryDirectory() as tmp:
        d = Path(tmp)/'drivers'
        with contextlib.redirect_stdout(io.StringIO()):
            stage['stage'](checkout,d)
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            runpy.run_path(str(d/'ordinary_check.py'))['run'](folder)
        ordinary = json.loads(stdout.getvalue())
    match(ordinary,terminal_jobs=56,cold_consumers=12,restart_replays=18,field_mutations_rejected=118,
          contradictions_rejected=20,production=False,universal_compiler_refinement=False)
    files = {k:folder/(k+'.json') for k in FILES}
    files.update({k:pipeline/(k+'.json') for k in ('traced','cross-discovery')})
    r = {k:json.loads(p.read_bytes()) for k,p in files.items()}
    pins = {k:sha(p) for k,p in files.items()}
    verify(r,pins,stage,audit)
    fields,defects = mutations(r,pins,stage,audit)
    print(json.dumps(dict(original=folder==HERE,ordinary_jobs=56,replays=18,ordinary_consumers=12,
          discovery_jobs=57,managed_consumers=28,managed_body_entries=2,native_slot_status=8,
          ordinary_variants_rejected=138,managed_fields_rejected=fields,semantic_variants_rejected=defects,
          mixed_profile_accepted=False,active_leases=0,production=False),sort_keys=True))


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--checkout',type=Path)
    p.add_argument('--rerun',type=Path,default=HERE)
    p.add_argument('--pipeline',type=Path)
    a = p.parse_args()
    run(a.checkout,a.rerun,a.pipeline or a.rerun/'pipeline-v5')

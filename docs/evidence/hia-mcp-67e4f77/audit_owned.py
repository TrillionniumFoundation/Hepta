"""Read original completed private trials and emit only aggregate observations and hashes."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sqlite3
import sys

VALIDATOR = 'b147a9876430608bd6e847c9b456396819dbb2dbf2f844c13468b90432e15216'
REFUSALS = {'ordinary-release': 'E_HIA_OWNED_LEASE_REQUIRED',
            'pending-release': 'E_HIA_OWNED_INVOCATION_UNKNOWN',
            'pending-replay': 'E_HIA_OWNED_INVOCATION_UNKNOWN',
            'closed-invoke': 'E_HIA_OWNED_LEASE_CLOSED'}
ACTIONS = ('acquire-a', 'acquire-b', 'ordinary-release', 'lookup', 'invoke', 'pending-lookup',
           'pending-release', 'pending-replay', 'replay', 'release-a', 'release-b',
           'closed-invoke', 'close', 'final-lookup')
EXPECTED = [('absent',0,0,0), ('held',1,1,2), ('restored',0,2,2), ('released',0,2,0)]


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def attest(files):
    return sha256(b''.join(p.name.encode() + b'\0' + bytes.fromhex(digest(p)) for p in sorted(files))).hexdigest()


def raw(runtime, stage, lane):
    d = stage/lane
    state = d/'state'
    trial = d/'trial'
    p = trial/'managed'
    helpers = stage.parent/'helpers'
    validator = runtime/'tests/hia_native_helper_mcp_integration.py'
    require(digest(validator)==VALIDATOR,'Runtime validator')
    validate = runpy.run_path(str(validator))['validate_native_slot_status_observation']
    selection = load(helpers/'selection.json')
    config = d/'prepared/runtime-config.json'
    profile = load(config)['hia_worker']
    worker_file = stage/(lane+'_worker.json')
    w = load(worker_file)
    q = load(trial/'qualification.json')
    b = load(p/'binding.json')
    require(profile['state_root']==str(state) and profile['native_helpers_manifest']==str(helpers/'bundle.json')
            and profile['native_helpers_sha256']==digest(helpers/'bundle.json')==b['installation']['native_helpers_sha256']
            and q['installation']==selection['installation']==b['installation']==w['installation']
            and b['artifact']==q['candidate_build']['native_artifact']
            and b['config_sha256']==digest(config)==w['config_sha256']
            and b['evaluation']==q['evaluation']['evaluation_receipt']
            and digest(trial/'qualification.json')==w['qualification_sha256'],'session and config binding')
    identities = {}
    for alias,role in [('journal','agent_journal'),('slot_ledger','slot_ledger'),
                       ('owner','owned_lease_transition')]:
        member = selection['members'][role]
        mf = helpers/role/'manifest.json'
        require(digest(mf)==member['manifest_sha256'],'selected role '+role)
        identities[alias] = dict(member,schema=load(mf)['schema'])
    db = state/'state.sqlite3'
    require(db.is_file() and list(state.glob('state.sqlite3*'))==[db],'require offline closed store')
    db_hash = digest(db)
    connection = sqlite3.connect(db.as_uri()+'?mode=ro&immutable=1', uri=True)
    connection.row_factory = sqlite3.Row
    try:
        require(tuple(connection.execute('pragma quick_check').fetchone())==('ok',),'store consistency')
        [owner], [lease], [call], [slot], leases = (
            [dict(row) for row in connection.execute('SELECT * FROM '+table)]
            for table in ('hia_owned_lease_owners_v1','hia_owned_leases_v1',
                          'hia_owned_lease_calls_v1','slots','leases'))
    finally:
        connection.close()
    binding = json.loads(owner['binding'])
    role = {k:v for k,v in identities['owner'].items() if k.endswith('_sha256')}
    require(owner['owner']==lease['owner']==call['owner']==binding['owner']=='f0-session'
            and binding['session']==b and binding['implementation']==b['installation']
            and binding['native_transition']==role
            and owner['state']=='closed' and lease['state']=='released' and call['state']=='complete'
            and lease['request_id']==call['acquire_request_id']=='hold'
            and call['request_id']=='call1'
            and int(lease['acquired_ns'])<int(call['started_ns'])<int(call['completed_ns'])<int(lease['released_ns']),
            'terminal ownership records')
    require(slot['name']==b['slot'] and (str(slot['generation']),str(slot['epoch']))==('0','2')
            and sorted(str(row['generation']) for row in leases)==['0','1','1']
            and len({row['id'] for row in leases})==3
            and all(row['slot']==b['slot'] and row['active']==0 and
                    json.loads(row['artifact'])==q[('candidate' if int(row['generation']) else 'baseline')
                                                    +'_build']['native_artifact'] for row in leases)
            and any(row['id']==lease['lease_id'] and str(row['generation'])=='1' for row in leases),
            'final active slot, two retained leases and one new lease')
    snapshots = []
    transcript = [json.loads(line) for line in (trial/'tool-transcript.jsonl').read_bytes().splitlines()]
    rows = [r for r in transcript if r['phase']=='response' and r['tool']=='hia_slot_status']
    require([r['sequence'] for r in rows]==[22,25,27,29],'all original snapshots')
    for row, (label,generation,epoch,count) in zip(rows,EXPECTED):
        artifact = None if label=='absent' else q[('candidate' if generation else 'baseline')+'_build']['native_artifact']
        expected = dict(target_slot=b['slot'],current=dict(generation=str(generation),epoch=str(epoch)),
                        active_artifact=artifact,context=slot['context_id'] if artifact else None,
                        in_flight_leases=count,snapshot_is_adoption_authority=False)
        observed = validate(row['response'],arguments=row['arguments'],identities=identities,expected_snapshot=expected)
        require(observed==q['snapshots'][label],'original validated snapshot '+label)
        native = observed['native_observation']
        snapshots.append(dict(label=label,sequence=row['sequence'],leases=count,**expected['current'],
                         journal_state_sha256=native['journal']['state_sha256'],
                         ledger_receipt_sha256=native['slot_ledger']['receipt_sha256'],
                         request_sha256=native['journal']['request_digest']))
    records = {name:load(p/(name+'.json')) for name in ACTIONS}
    consumer_pin = digest(stage/'owned.py')
    binding_pin = digest(p/'binding.json')
    files = {'binding.json','pending','continue','acquire.go','release.go'} | {
        action+suffix for action in ACTIONS for suffix in ('.json','.stderr')} | {
        action+'.ready' for action in ('acquire-a','acquire-b','release-a','release-b')}
    require(files=={item.name for item in p.iterdir()} and len({r['pid'] for r in records.values()})==len(ACTIONS),
            'one fresh managed process per action')
    events = {}
    for name,row in records.items():
        require(row['name']==name and row['consumer_sha256']==consumer_pin and row['binding_sha256']==binding_pin
                and not (p/(name+'.stderr')).read_bytes(),'cold observation '+name)
        if name in REFUSALS:
            require(row['status']=='rejected' and row['result']==dict(code=REFUSALS[name]),'refusal '+name)
        else:
            require(row['status']=='completed','expected success '+name)
        if row['events']:
            events[name]=row['events']
    def stamp(name):
        return (p/name).stat().st_mtime_ns
    for action in ('acquire','release'):
        names = [action+'-'+suffix for suffix in 'ab']
        require(max(stamp(n+'.ready') for n in names)<=stamp(action+'.go')<=min(stamp(n+'.json') for n in names),
                'two live consumers at barrier')
    sequences = [['acquire.go', 'acquire-'+a+'.json', 'ordinary-release.json', 'lookup.json',
                  'pending', 'pending-lookup.json', 'pending-release.json', 'pending-replay.json',
                  'continue', 'invoke.json', 'replay.json', 'release.go', 'release-'+a+'.json',
                  'closed-invoke.json', 'close.json', 'final-lookup.json'] for a in 'ab']
    for sequence in sequences:
        require(list(map(stamp,sequence))==sorted(map(stamp,sequence)),'pending window and finalization')
    r = {k:v['result'] for k,v in records.items()}
    held = dict(slot=b['slot'],generation='1',artifact=b['artifact'],id=lease['lease_id'])
    request = dict(target_slot=b['slot'],expected_generation='1',expected_artifact=b['artifact'])
    released = dict(released=True,artifact_retained=True,generation='1')
    invoke = r['invoke']
    require(r['acquire-a']==r['acquire-b']==json.loads(lease['lease'])==held
            and json.loads(lease['request'])==request and r['release-a']==r['release-b']==released
            and json.loads(lease['release_result'])==released and invoke==r['replay']==json.loads(call['result'])
            and json.loads(call['request'])==dict(acquire_request_id='hold',arguments=b['arguments'],
                                                  function='f0',lease=held),'persisted requests and unique results')
    for name in ('lookup','pending-lookup','final-lookup'):
        final = name=='final-lookup'
        require(r[name]==dict(lease=held,owner='f0-session',owner_state='closed' if final else 'open',
                pending_invocations=['call1'] if name=='pending-lookup' else [],release_result=released if final else None,
                request=request,request_id='hold',state='released' if final else 'active'),'lookup '+name)
    require(r['close']==dict(active=[],blocked=[],closed=True,owner='f0-session',released=[],state='closed'),
            'owner closed with no force-release')
    ordinary = q['consumer_invocation']
    require(invoke['artifact']==ordinary['artifact']==b['artifact'] and invoke['values']==ordinary['values']==[361]
            and invoke['generation']==ordinary['generation']=='1' and invoke['status']==ordinary['status']=='returned'
            and invoke['termination_confirmed'] is ordinary['termination_confirmed'] is True,'compiler output')
    def buffers(value):
        result = []
        for item in value['buffers']:
            data = state/'artifacts'/item['sha256']
            require(item['artifact']['sha256']==item['sha256']==digest(data)
                    and item['byte_length']==data.stat().st_size,'retained buffer')
            result.append({key:item[key] for key in ('argument','kind','byte_length','sha256')})
        return result
    physical = buffers(invoke)
    require(physical==buffers(ordinary) and len(physical)==3 and digest(db)==db_hash,'independent buffer equality')
    return dict(config_sha256=digest(config),worker_report_sha256=digest(worker_file),binding_sha256=binding_pin,
                consumer_sha256=consumer_pin,database_sha256=db_hash,records_sha256=attest(p.iterdir()),
                cold_managed_processes=len(records),denials={n:r[n]['code'] for n in REFUSALS},
                snapshots=snapshots,events=events,buffers=physical,active=sum(row['active'] for row in leases),
                owner=owner['state'],lease=lease['state'],call=call['state'],pending=len(r['final-lookup']['pending_invocations']),
                acquisitions=1,completed_calls=1,release_results=1,launch_barriers=2,matching_replay=True,
                result_sha256=sha256(call['result'].encode()).hexdigest())


def discovery(stage):
    d = stage/'discovery'
    selection = load(stage.parent/'helpers/selection.json')
    identity = selection['installation']
    summary = load(d/'summary.json')
    resources = d/'probe/discovery-resources.json'
    transcript = d/'probe/stdio-transcript.json'
    require(load(resources)['installation']==identity and digest(resources)==summary['resources_sha256']
            and digest(d/'probe/preflight.json')==summary['probe_sha256']
            and digest(d/'verify/preflight.json')==summary['verify_sha256']
            and digest(d/'prepare/runtime-config.json')==summary['configuration_sha256'],
            'discovery installation and reports')
    calls = [row for row in load(transcript) if row['request']['method']=='tools/call']
    complete = {}
    for row in calls:
        params = row['request']['params']
        answer = row['response']['result']
        require(row['response']['id']==row['request']['id'] and answer['isError'] is False,'stdio discovery')
        response = answer['structuredContent']
        if response['status']=='completed':
            key = (params['name'],json.dumps(params['arguments'],sort_keys=True))
            require(key not in complete,'duplicate terminal result')
            complete[key] = response
    owners = list((d/'owner/jobs').iterdir())
    require(len(owners)==len(complete)==57 and sorted(f.stem for f in (d/'controller/jobs').glob('*.json'))
            ==sorted(f.name for f in owners),'source and controller inventory')
    receipts = []
    for folder in owners:
        source = load(folder/'stdin.bin')
        output = load(folder/'stdout.log')
        status = load(folder/'exit.json')
        key = (source['tool'],json.dumps(source['arguments'],sort_keys=True))
        require(status['job_id']==folder.name and status['exit_code']==0
                and status['output_complete'] is status['output_durable'] is True
                and not status['cancelled'] and not status['timed_out'] and not (folder/'stderr.log').read_bytes()
                and output['complete'] is True and output['response']==complete.pop(key)
                and all(output[k]==v for k,v in identity.items())
                and all(source[k]==output[k] for k in ('tool','request_sha256','profile_sha256','catalog_sha256')),
                'matching selection and completion')
        receipts.append(digest(folder/'stdout.log'))
    require(len(set(receipts))==57,'discovery receipts')
    return dict(terminal_jobs=len(owners),ordered_stdio_calls=len(calls),
                transcript_sha256=digest(transcript),summary_sha256=digest(d/'summary.json'),
                receipt_set_sha256=sha256(''.join(sorted(receipts)).encode()).hexdigest())


if __name__=='__main__':
    runtime,stage = [Path(p).resolve() for p in sys.argv[1:]]
    print(json.dumps(dict(schema='hepta.audit.private-managed-f0.v1',production=False,
          discovery=discovery(stage),runtime_validator_sha256=VALIDATOR,lanes={lane:raw(runtime,stage,lane) for lane in ('local','cross')}),
          sort_keys=True,indent=2))

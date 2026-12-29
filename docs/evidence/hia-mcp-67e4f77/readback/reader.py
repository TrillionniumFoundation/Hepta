"""Read back a closed managed transaction using only existing typed HIA observations."""
from hashlib import sha256
import base64
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
BINARY = '6cec0b7b23f08c774ece5c25dd6c9a270dfc699ddf4ba61ccc0e2e767eb7a423'
TRANSPORT = '86c100d949c1740f040e2aa3759b2709a0e5fb153a6c9860931fc67720e06dc4'
REPLAY = '0ede289627e0fb5cc0489cab591d3018babf23993448c464bcd2b19dcc3ec92c'
BUNDLE = '87e46f15eb3696a3a8826baa21d8a487ac0c74ca9e2afb71594f7bb4c53fad62'
COMPILER = '453d7169e99cad0d26fa8d888f8607ba756e0c0b054fc171bdff779823509ea7'
IMAGE = 'f8d84b4da959e70490bd246d66bbbec650201407e42e6316d88c4377ef7fe048'
NAMES = ('core','encoding','lowering','build','evaluation','adoption','rollback',
         'input','output','compiler','scratch')
EXPECTED = {'core_admission':'proved','behavior_equivalence':'proved',
            'encoding_check':'proved','lowering_refinement':'unsupported'}


def require(ok,why):
    if not ok:
        raise ValueError(why)


def wire(o):
    return json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()


def sha(b):
    return sha256(b).hexdigest()


def load(p):
    return json.loads(p.read_bytes())


def chain(plan,retained,data):
    refs = plan['refs']
    receipts = {label:json.loads(data[label]) for label in NAMES[:7]}
    c,e,l,b,v,a,r = [receipts[label] for label in NAMES[:7]]
    compare = {'core':(14,'verification_receipt'),'build':(16,'build_receipt'),
               'encoding':(17,'verification_receipt'),'lowering':(18,'verification_receipt'),
               'evaluation':(19,'evaluation_receipt'),'adoption':(23,'adoption_receipt'),
               'rollback':(26,'rollback_receipt'),'compiler':(16,'native_artifact')}
    for k,(index,field) in compare.items():
        require(retained[index][field]==refs[k],'original report binding '+k)
    require(all(o['schema']=='hepta.hia.agent.'+label+'.v1' for label,o in zip(
                    ('verification','verification','verification','build','evaluation','adoption','rollback'),
                    (c,e,l,b,v,a,r))) and all(item['context']==v['context'] for item in receipts.values())
            and all(o['installation']==plan['installation'] for o in (c,e,l,b,v)),
            'profile and receipt scope')
    checks = [test for o in (c,e,l) for test in o['checks']]
    require(len(checks)==4 and {row['claim']:row['status'] for row in checks}==EXPECTED
            and all(row['execution_authority_granted'] is False for row in checks)
            and all(doc['checks']==retained[i]['checks'] for doc,i in [(c,14),(e,17),(l,18)]),
            'proof scopes')
    require(all(o['candidate']==b['candidate']==retained[16]['candidate'] for o in (c,e,l))
            and b['verification_receipts']==[refs['core']] and b['output_kind']=='shared'
            and b['core_sha256']==v['candidate_core_sha256']==v['baseline_core_sha256']==b['candidate']['sha256']
            and v['verification_receipts']==a['verification_receipts']==[refs['core'],refs['encoding']]
            and v['build_receipt']==refs['build'] and v['adopted'] is v['net_optimization_benefit_proved'] is False
            and v['termination_confirmed'] is v['planned_workload_complete'] is v['report_complete'] is True
            and v['outcome']=='unchanged' and a['evaluation_receipt']==refs['evaluation'],
            'evaluation and activation preconditions')
    require(refs['compiler']==b['native_artifact']==v['candidate_artifact']==a['active_artifact']
            and v['baseline_artifact']==a['retained_baseline']==r['active_artifact']==retained[15]['native_artifact']
            and a['target_slot']==r['target_slot']==plan['slot']
            and a['current']==r['previous']==dict(generation='1',epoch='1')
            and a['previous']==dict(generation='0',epoch='0') and r['current']==dict(generation='0',epoch='2')
            and a['future_calls_only'] is r['future_calls_only'] is True
            and r['past_effects_reversed'] is False,'retained generation over rollback')
    require([retained[i]['in_flight_leases'] for i in (22,25,27,29)]==[0,2,2,0]
            and retained[25]['active_artifact']==refs['compiler']
            and retained[27]['active_artifact']==retained[29]['active_artifact']==r['active_artifact'],
            'original lease snapshots')
    require(data['compiler'].startswith(b'\x7fELF') and sha(data['compiler'])==COMPILER
            and len(data['compiler'])==719784 and sha(data['output'][:361])==IMAGE
            and len(data['output'][361:])==7831 and len(data['input'])==436 and len(data['scratch'])==1048576,
            'retained compiler and managed program')


def campaign(binary,plan_pin):
    home = HERE/'cross'
    config = home/'runtime-config.json'
    require(sys.flags.isolated and sys.flags.dont_write_bytecode and not sys.flags.optimize,'Python -IB')
    require(sha(binary.read_bytes())==BINARY and sha((HERE/'hia_agent_native_transport.py').read_bytes())==TRANSPORT
            and sha((HERE/'replay_private.py').read_bytes())==REPLAY,'controller binaries and helpers')
    sys.path.insert(0,str(HERE))
    from hia_agent_native_transport import MCPStdio
    from replay_private import report_for
    private = HERE/'read-plan.json'
    require(sha(private.read_bytes())==plan_pin,'operator plan pin')
    plan = load(private)
    prev = load(home/'controller-summary.json')
    profile = load(config)['hia_worker']
    catalog = profile['catalog_sha256']
    state = home/'controller'
    require(plan['schema']=='hepta.audit.private-managed-read-plan.v1'
            and set(plan['refs'])==set(NAMES)==set(plan['sizes'])
            and plan['config_sha256']==prev['config_sha256']==sha(config.read_bytes())
            and plan['profile_sha256']==prev['profile_sha256']==sha(wire(profile))
            and prev['qualification_sha256']==plan['qualification_sha256']
            and prev['terminal_jobs']==28 and prev['binary_sha256']==BINARY and prev['production'] is False
            and profile['native_helpers_sha256']==BUNDLE and
            all(profile[k]==v for k,v in plan['installation'].items()),'original installation and state')
    records = {}
    content = {}
    receipt_files = {}
    for p in (home/'retained').glob('*.json'):
        receipt_files[sha(p.read_bytes())] = load(p)['response']['result']
    require(len(receipt_files)==28,'prior retained reports')
    retained = {i+1:receipt_files[row['report_sha256']] for i,row in enumerate(prev['sequence'])}
    def client():
        return MCPStdio([str(binary),'mcp','--runtime-config',str(config)],cwd=home)
    def inventory():
        return {p.name:sha(p.read_bytes()) for p in (state/'jobs').glob('*.json')}
    before = inventory()
    require(len(before)==28 and load(config)['state_dir']==str(state),'controller inventory before observation')
    output = HERE/'observed'
    output.mkdir(mode=0o700)
    transcript = output/'journal.jsonl'
    with transcript.open('xb') as log:
        def record(row):
            log.write(wire(row)+b'\n')
            log.flush()
            os.fsync(log.fileno())
        def observe(server,tool,args,label,expected=None):
            require(tool in ('hia_read','hia_slot_status'),'observation only')
            req = dict(schema='hia-agent-worker-request-v1',tool=tool,arguments=args,
                       profile_sha256=plan['profile_sha256'],catalog_sha256=catalog)
            key = sha(wire(req))
            require(key not in records,'unique request')
            record(dict(phase='intent',label=label,request=req))
            reply = server.call(tool,args)
            record(dict(phase='response',label=label,request_sha256=key,response=reply))
            require(reply['status']==('rejected' if expected else 'completed') and 'operation' not in reply,
                    'terminal '+label)
            if expected:
                require(reply['error']['code']==expected,'specific refusal '+label)
            records[key] = dict(tool=tool,arguments=args,response=reply,label=label)
            return reply.get('result')
        def status(server,label):
            args = dict(catalog_sha256=catalog,request_key='managed/post-release/'+label,target_slot=plan['slot'])
            result = observe(server,'hia_slot_status',args,label)
            require(all(retained[29][field]==result[field] for field in ('current','active_artifact','context',
                         'present','in_flight_leases','snapshot_is_adoption_authority','target_slot'))
                    and result['in_flight_leases']==0 and result['snapshot_is_adoption_authority'] is False
                    and result['native_observation']['execution_authority_granted'] is False,'unchanged slot')
        cursors = set()
        counts = {}
        with client() as server:
            listing = server.list_tools()
            require(len(listing)==126 and sum(t['name'].startswith('hia_') for t in listing)==12,'catalog')
            status(server,'before')
            for name in NAMES:
                ref = plan['refs'][name]
                args = dict(catalog_sha256=catalog,artifact=ref,max_bytes=65536)
                value = bytearray()
                pages = 0
                while True:
                    pages += 1
                    require(pages<=24,'page limit')
                    page = observe(server,'hia_read',args,name)
                    require(page['artifact']==ref and page['encoding'] in ('utf8','base64'),'original reference')
                    chunk = (page['content'].encode() if page['encoding']=='utf8' else
                             base64.b64decode(page['content'],validate=True))
                    require(0<len(chunk)<=65536,'nonempty bounded page')
                    value.extend(chunk)
                    cursor = page['next_cursor']
                    if cursor is None:
                        break
                    require(cursor and cursor not in cursors and len(value)<plan['sizes'][name],'cursor progress')
                    cursors.add(cursor)
                    args = dict(args,cursor=cursor)
                    if name=='compiler' and pages==1:
                        other = dict(args,artifact=plan['refs']['output'])
                        observe(server,'hia_read',other,'different-buffer-cursor','E_HIA_CURSOR')
                require(len(value)==plan['sizes'][name] and sha(value)==ref['sha256'],'exact bytes '+name)
                counts[name]=pages
                content[name]=bytes(value)
                print(name,pages,len(value),flush=True)
            wrong = dict(plan['refs']['output'],sha256=plan['refs']['input']['sha256'])
            observe(server,'hia_read',dict(catalog_sha256=catalog,artifact=wrong,max_bytes=65536),
                    'different-buffer-digest','E_HIA_ARTIFACT_IDENTITY')
            status(server,'after')
        require(server.process.returncode==0,'reader exit')
        chain(plan,retained,content)
        stable = inventory()
        new = sorted(set(stable)-set(before))
        require(len(new)==len(records) and all(stable[k]==v for k,v in before.items()),'distinct jobs')
        replayed = []
        with client() as restart:
            require(restart.list_tools()==listing,'stable catalog')
            for key,row in records.items():
                reply = restart.call(row['tool'],row['arguments'])
                require(reply==row['response'] and inventory()==stable,'restart read replay')
                replayed.append(key)
                record(dict(phase='restart',request_sha256=key,response_sha256=sha(wire(reply))))
        require(restart.process.returncode==0,'restart exit')
        public = {}
        with client() as reader:
            for name in new:
                job = load(state/'jobs'/name)
                require(job['host']==profile['host'],'selected owner')
                raw = report_for(reader,dict(host=job['host'],job_id=job['id']))
                receipt = json.loads(raw)
                key = receipt['request_sha256']
                row = records[key]
                require(key not in public and receipt['schema']=='hia-agent-worker-report-v1'
                        and receipt['complete'] is True and receipt['tool']==row['tool']
                        and receipt['profile_sha256']==plan['profile_sha256']
                        and all(receipt[k]==v for k,v in plan['installation'].items())
                        and receipt['response']==row['response'],'actual terminal receipt')
                public[key] = dict(report_sha256=sha(raw),job_sha256=sha(job['id'].encode()),
                           arguments_sha256=sha(wire(row['arguments'])),response_sha256=sha(wire(row['response'])),
                           tool=row['tool'],status=row['response']['status'])
                (output/(key+'.json')).write_bytes(raw)
        require(reader.process.returncode==0 and inventory()==stable and set(public)==set(records),'terminal reader')
    require(sha(private.read_bytes())==plan_pin and sha(config.read_bytes())==plan['config_sha256'],'input stability')
    result = dict(schema='hepta.audit.managed-reader-controller.v1',binary_sha256=BINARY,plan_sha256=plan_pin,
                  production=False,original_jobs=len(before),original_unchanged=True,new_jobs=len(new),
                  original_reports=sorted(receipt_files),config_sha256=plan['config_sha256'],
                  journal_sha256=sha(transcript.read_bytes()),replay_order=replayed,
                  labels=[row['label'] for row in records.values()],records=public,pages=counts,
                  paged_program_sha256=sha(content['output'][:361]),proof_claims=EXPECTED,
                  retained_sha256={k:sha(v) for k,v in content.items()},sizes={k:len(v) for k,v in content.items()},
                  cursor_count=len(cursors),profile_sha256=plan['profile_sha256'],
                  **{k:plan[k] for k in ('transaction_sha256','binding_sha256','result_sha256')})
    path = HERE/'reader-controller.json'
    with path.open('xb') as f:
        f.write(wire(result)+b'\n')
    print(len(new),sha(path.read_bytes()))


if __name__=='__main__':
    os.umask(0o077)
    campaign(Path(sys.argv[1]).resolve(),sys.argv[2])

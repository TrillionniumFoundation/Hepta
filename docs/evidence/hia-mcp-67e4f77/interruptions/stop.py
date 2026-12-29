"""Cancel only a freshly created private observation or let its configured deadline expire."""
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import sys
import time

HERE = Path(__file__).resolve().parent
BINARY = '6cec0b7b23f08c774ece5c25dd6c9a270dfc699ddf4ba61ccc0e2e767eb7a423'


def require(ok,why):
    if not ok:
        raise ValueError(why)


def pin(path):
    return sha256(path.read_bytes()).hexdigest()


def observe(case,binary,runtime,expected):
    require(case in ('cancel','timeout'),'dedicated case')
    home = HERE/case
    config = home/'runtime-config.json'
    require(pin(config)==expected and pin(binary)==BINARY and
            pin(HERE/'hia_agent_native_transport.py')=='86c100d949c1740f040e2aa3759b2709a0e5fb153a6c9860931fc67720e06dc4'
            and pin(HERE/'replay_private.py')=='0ede289627e0fb5cc0489cab591d3018babf23993448c464bcd2b19dcc3ec92c',
            'controller pins')
    checker = runtime/'tests/hia_native_helper_mcp_integration.py'
    require(pin(checker)=='b147a9876430608bd6e847c9b456396819dbb2dbf2f844c13468b90432e15216','source')
    validate = runpy.run_path(str(checker))['validate_owner_conflict']
    sys.path.insert(0,str(HERE))
    from hia_agent_native_transport import MCPStdio,QualificationFailure
    from replay_private import rpc,encode,digest
    cfg = json.loads(config.read_bytes())
    profile = cfg['hia_worker']
    state = home/'controller'
    require(cfg['state_dir']==str(state) and not any(state.iterdir()) and profile['host']=='development'
            and profile['timeout_seconds']==(120 if case=='cancel' else 4)
            and profile['native_helpers_sha256']=='87e46f15eb3696a3a8826baa21d8a487ac0c74ca9e2afb71594f7bb4c53fad62',
            'fresh isolated state')
    args = dict(catalog_sha256=profile['catalog_sha256'],target_slot='private/fault-control',
                request_key='local-lifecycle/fault/'+case)
    tool = 'hia_slot_status'
    params = dict(name=tool,arguments=args)
    request = dict(schema='hia-agent-worker-request-v1',tool=tool,arguments=args,
                   catalog_sha256=profile['catalog_sha256'],profile_sha256=digest(encode(profile)))
    sig = digest(encode(request))
    def client():
        return MCPStdio([str(binary),'mcp','--runtime-config',str(config)],cwd=home)
    def inventory():
        return {f.name:pin(f) for f in (state/'jobs').glob('*.json')}
    journal = home/'cancel-timeout.jsonl'
    with journal.open('xb') as out:
        def save(label,value):
            out.write(encode(dict(phase=label,value=value))+b'\n')
            out.flush()
            os.fsync(out.fileno())
        with client() as server:
            original = server.list_tools()
            require(len(original)==126,'unchanged tool catalog')
            accepted = server._domain_result(server.rpc('tools/call',params))
            save('accepted',accepted)
            op = accepted['operation']
            stable = inventory()
            require(accepted['status']=='accepted' and op['request_sha256']==sig and op['host']=='development'
                    and set(stable)=={op['job_id']+'.json'},'new original observation only')
            job = json.loads((state/'jobs'/(op['job_id']+'.json')).read_bytes())
            bound = digest(encode(dict(tool=tool,key=args['request_key'])))
            require(job['host']==op['host'] and job['id']==op['job_id'] and job['idempotency_key']=='hia-agent-'+bound
                    and job['remote_job_dir'].endswith('/'+job['id']),'private worker identity')
            identity = dict(host=op['host'],job_id=op['job_id'])
            status = rpc(server,'process_status',identity)
            save('running',status)
            require(status['job_id']==op['job_id'] and status['state']=='running','live original job')
            cancel = None
            if case=='cancel':
                cancel = rpc(server,'process_cancel',identity)
                save('cancel_ack',cancel)
            until = time.monotonic()+35
            while True:
                status = rpc(server,'process_status',identity)
                save('status',status)
                require(status['job_id']==op['job_id'] and time.monotonic()<until,'terminal status bound')
                if status.get('terminal_publication_confirmed'):
                    break
                time.sleep(.1)
            read = rpc(server,'process_read',dict(identity,limit=16384))
            save('terminal-read',read)
            require(read['job_id']==op['job_id'] and status['output_complete'] and status['output_durable']
                    and status['cancelled'] is (case=='cancel') and status['timed_out'] is (case=='timeout')
                    and not read['stdout']['bytes_hex'],'confirmed terminal failure')
            first = server.call(tool,args)
            save('first',first)
            require(inventory()==stable,'same initial inventory')
        require(server.process.returncode==0,'first process')
        with client() as new:
            require(new.list_tools()==original and new.process.pid!=server.process.pid,'restart')
            second = new.call(tool,args)
            save('second',second)
            require(second==first and first['operation']==op and first['status']=='unknown'
                    and first['error']['code']=='HIA_WORKER_TERMINATED'
                    and first['error']['retry_action']=='observe_original','no replacement effect')
            changed = dict(args,target_slot='private/fault-other')
            try:
                new.rpc('tools/call',dict(name=tool,arguments=changed))
            except QualificationFailure:
                conflict = new.protocol_records[-1]
                save('conflict',conflict)
                failure = validate(conflict,tool,changed)
            else:
                raise ValueError('conflicting replay')
            last = new.call(tool,args)
            save('third',last)
            require(first==last and inventory()==stable,'same operation after conflict')
        require(new.process.returncode==0,'new process')
    result = dict(schema='hepta.audit.observation-stop-controller.v1',case=case,production=False,
         tool=tool,config_sha256=expected,binary_sha256=BINARY,profile_sha256=request['profile_sha256'],
         job_sha256=digest(op['job_id'].encode()),request_sha256=sig,operation_sha256=digest(encode(op)),
         owner_key=bound,owner_file_sha256=next(iter(stable.values())),owner_count=1,
         first_state='running',timeout_seconds=profile['timeout_seconds'],ack_sha256=digest(encode(cancel)) if cancel else None,
         state=status['state'],exit_code=status['exit_code'],cancelled=status['cancelled'],timed_out=status['timed_out'],
         complete=True,durable=True,terminal_publication_confirmed=True,restart=True,
         observation_count=3,outcome=first['status'],error=first['error']['code'],
         action=first['error']['retry_action'],conflict=failure['data']['code'],same_owner=True,
         journal_sha256=pin(journal),response_sha256=digest(encode(first)))
    dest = HERE/(case+'_controller.json')
    with dest.open('xb') as f:
        f.write(encode(result)+b'\n')
    print(case,pin(dest))


if __name__=='__main__':
    os.umask(0o077)
    observe(sys.argv[1],Path(sys.argv[2]),Path(sys.argv[3]),sys.argv[4])

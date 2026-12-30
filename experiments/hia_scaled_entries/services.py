"""Synthetic JSON and job-policy fixtures only. No transport, installation or dispatch."""
import json
import drive
from drive import need,digest,BOOT,Driver,MIB,q,word
from scaled import probe

CAT='e2f7a2377812edd8fe500e27da70aa702ca5be16fe9510f7feb405b6e5ec84a9'
OLD='96718468897a64b9518bb886ce846f23319c9f446d4f87f97e67d57607abe771'
RETAINED='docs/qualification/slot-result-current-catalog-a205/retained-originals/'
OUT=16*MIB+512


def wire(value):
    return json.dumps(value,separators=(',',':'),sort_keys=True).encode()


def config():
    host=dict(platform='linux',execution_mode='isolated',ssh_target='synthetic.invalid',
              allow_execute=True,allow_write=True,allow_job_network=False,
              remote_state_dir='/demo/remote',allowed_read_path_prefixes=['/demo'],
              allowed_write_path_prefixes=['/demo/state'],allowed_cwd_prefixes=['/demo/work'])
    profile=dict(host='sim',catalog_sha256=CAT,python_executable='/demo/py',working_directory='/demo/work',
                 state_root='/demo/state',worker_sha256='b'*64,backend_sha256='c'*64)
    obj=dict(configuration=dict(hosts={'sim':host},hia_worker=profile),catalog_sha256=CAT,
             default_state_dir='/demo/local')
    n,out,_,trace=probe('mcp_service_config','project',wire(obj),4*MIB,28311616)
    need(0<n<MIB,('configuration',n))
    value=json.loads(out[:n])
    need(value['state_dir']=='/demo/local' and value['profile']['host']=='sim' and
         value['profile']['catalog_sha256']==CAT and value['aliases']==[['sim','synthetic.invalid']] and
         value['host']['ssh_target']=='synthetic.invalid',('projection',list(value),value['aliases']))
    trace['facts']=dict(result=digest(out[:n]),alias=value['aliases'][0])
    config.context=value


def admission():
    ctx=config.context
    for denied in (False,True):
        args=dict(uri='hia://artifacts/test-entry',max_bytes=12 if denied else 2048)
        payload=wire(dict(tool=12,context=ctx,arguments=args))
        n,out,_,trace=probe('mcp_service_admission','reject' if denied else 'resource',payload,
                            524288,27263040,denied=denied)
        need(n==4294967267 if denied else n==len(wire(args)) and out[:n]==wire(args),('resource',n))
        trace['facts']=dict(context=digest(wire(ctx)),argument=digest(wire(args)))


def reply():
    result=dict(samples=[1,2],complete=True)
    raw=wire(dict(id=17,kind=1,modern=False,payload=result,uri=None))
    n,out,_,trace=probe('mcp_service_reply','render',raw,8*MIB+512,28311616)
    need(0<n<MIB and json.loads(out[:n])==dict(id=17,jsonrpc='2.0',result=result)
         and out[n-1]==10,('reply',n,out[:112]))
    trace['facts']=dict(result=digest(out[:n]))


def ping():
    helper=Driver(BOOT+'mcp_sdk_request.hepta')
    body=wire(dict(jsonrpc='2.0',id='echo-3',method='ping'))
    n,out,_=helper('sdk',body,out=160,work=32768)
    sdk=out[:n]
    need(n==160 and sdk[:32].startswith(b'HIASDK01'+q(1,3)),('SDK',n,sdk[:32]))
    helper.facts(span=word(sdk,24),sdk=digest(sdk))
    trailer=27263040
    seeds=((1,trailer,q(0,n)+sdk),)
    for name in ('mcp_service_session','mcp_service_http_session'):
        n,out,_,trace=probe(name,'sdk-ping',body,OUT,trailer+256,seeds=seeds)
        need(0<n<MIB and json.loads(out[:n])==dict(jsonrpc='2.0',id='echo-3',result={}),('ping',n,out[:120]))
        trace['facts']=dict(result=digest(out[:n]),sdk=digest(sdk),helper=helper.report())


def diagnostic():
    drive.rs.pin(drive.rs.root/'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json',CAT)
    for denied in (False,True):
        raw=wire(dict(section='unknown' if denied else 'manifest'))
        n,out,_,trace=probe('mcp_input_diagnostic','invalid' if denied else 'manifest',raw,
                            8*MIB+512,32*MIB,seeds=((1,0,q(1)+CAT.encode()),),denied=denied)
        need((0<n<MIB and b'section' in out[:n]) if denied else n==0,('diagnostic',n,out[:176]))
        trace['facts']=dict(catalog=CAT,diagnostic=digest(out[:n]))


def journal():
    from hepta.hia_agent_journal_native import buffer_sizes
    args=dict(section='manifest',observation_key='example-1')
    raw=wire(dict(tool='hia_describe',arguments=args))
    o,w=buffer_sizes(len(raw))
    n,out,state,trace=probe('agent_journal','prepare',raw,o,w)
    p=w-32768
    need(n==2 and state[p:p+24]==b'HIAJRN02'+q(1,1) and out[-512:]==state[p:p+512] and
         state[p+64:p+128]==digest(raw).encode(),('prepare',n,state[p:p+80]))
    trace['facts']=dict(action=n,request=digest(raw),phase=1,next=digest(out[-512:]))
    for stage,raw,action,phase in [(1,b'null',3,2),(2,b'',1,3)]:
        prior=bytes(out[-512:])
        o,w=buffer_sizes(len(raw))
        p=w-32768
        seeds=((1,0,q(stage,4300)),(1,p,prior))
        n,out,state,trace=probe('agent_journal','stage-'+str(stage),raw,o,w,seeds=seeds)
        need(n==action and word(state,p+8)==phase and word(state,p+40)==stage-1 and
             out[-512:]==state[p:p+512],('row',stage,n))
        trace['facts']=dict(action=n,phase=phase,incoming=digest(prior),next=digest(out[-512:]))


def slots():
    from hepta.hia_agent_journal_native import buffer_sizes
    helper=Driver(BOOT+'slot_ledger.hepta')
    request=b'HIASLRQ1'+q(2)+bytes(112)
    receipt=b'HIASLRS1'+q(0,0,0,0,0,0,2)
    helper.expect('absent',request,receipt,out=128,work=128)
    receipt=helper.prior[0][:64]
    helper.facts(receipt=digest(receipt))
    identity=dict(manifest_sha256='1'*64,source_sha256=helper.pair['v1_sha256'],image_sha256=helper.pair['sha256'])
    for prefix,cat in [('',CAT),(RETAINED,OLD)]:
        path=prefix+BOOT+'slot_status_result.hepta'
        args=dict(catalog_sha256=cat,request_key='demo',target_slot='tests')
        snapshot=dict(target_slot=args['target_slot'],current=dict(generation='0',epoch='0'),
                      active_artifact=None,context=None,in_flight_leases=0,snapshot_is_adoption_authority=False)
        ledger=dict(identity,schema='hepta.hia.slot-ledger-native.v1',opcode=2,receipt_sha256=digest(receipt))
        observation=dict(execution_authority_granted=False,is_formal_proof=False,journal=None,
                         observation_scope='original_request',slot_ledger=ledger)
        expected=wire(dict(snapshot,**{k:v for k,v in args.items() if k!='target_slot'},
                           present=False,native_observation=observation))
        for mode in ('matched','changed'):
            c=cat if mode=='matched' else (CAT if cat==OLD else OLD)
            obj=dict(arguments=dict(args,catalog_sha256=c),snapshot=snapshot,present=False,
                     ledger_receipt=receipt.hex(),ledger_identity=identity,catalog_sha256=c)
            raw=wire(obj)
            n,out,_,trace=probe(path,mode,raw,*buffer_sizes(len(raw)),denied=mode=='changed')
            need((n==len(expected) and out[:n]==expected) if mode=='matched' else n==4294967249,
                 ('slot',mode,n,len(expected),out[:64]))
            trace['facts']=dict(helper=helper.report(),receipt=digest(receipt),catalog=c,expected=digest(expected))

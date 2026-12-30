"""Fixed successful workloads and independent checks. No CLI accepts a packet."""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import json
import struct
import packing
import units

CATALOG='e2f7a2377812edd8fe500e27da70aa702ca5be16fe9510f7feb405b6e5ec84a9'
M=1<<20
B='examples/hia_bootstrap/'
V9=b'hia-asm.v1 hepta.hia.program.v9 test\nfn f0() -> (u32) effects() entry(b0)\nblock b0()\n  v0:u32 = const() {"value":1234}\n  ret(v0)\nend\n'
TINY=b'hia-asm.v1 hepta.hia.program.v8 fixture\nfn size(src:readbuf,out:mutbuf,tmp:mutbuf) -> (u32) effects(read,write,trap) entry(start)\nblock start(src:readbuf,out:mutbuf,tmp:mutbuf)\n  n:usize = buffer.len(src)\n  r:u32 = int.cast(n) {"mode":"wrap"}\n  ret(r)\nend\n'
DUO=V9+V9[V9.index(b'fn '):].replace(b'f0(',b'f1(')
ARM=b'hia-asm.v1 hepta.hia.program.v9 simple\nfn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)\nblock b0(v0:readbuf,v1:mutbuf,v2:mutbuf)\n  v3:u32 = const() {"value":6}\n  ret(v3)\nend\n'
X86=['experiments/hia_wide_direct/'+k+'.hepta' for k in ('bounded','shim','wide')]
LEGACY=[B+'agent_store_compiler_v95.hepta','tests/fixtures/hia_selfhost_original_afe63724.hepta']
A64=['experiments/hia_a64_'+name+'.hepta' for name in ('native/native','cold/cold','self/reader','self/compiler')]
TEXT=['experiments/hia_records_'+k+'/' for k in ('fast','index','lists','pairs','scan','thread')]
PACK=['experiments/hia_'+k+'/' for k in ('record_words','record_bulk','workspace_frontend','records_tight','records_pack')]
GRAPH=['experiments/hia_'+k+'/' for k in ('partition_fast','partition_next','native_partition')]
DECODE=['mcp_service_json','mcp_job_bridge_json','mcp_request_audit_json','job_launch_json','job_submit_json',
        'job_observation_json']
LOCAL=DECODE+['mcp_request_route','mcp_negotiation','mcp_reply_wire','mcp_catalog_wire','mcp_resource_uri',
       'agent_stdio_dispatch','sha256_stream','selfhost_keyword_core','selfhost_keyword_table','native_observer_packer',
       'assembly_renderer','arm64_encoding','runtime_digest','agent_binary64','agent_binary64_format',
       'agent_identity','agent_data_json','nominal_json','cli_control','cli_format',
       'agent_schema','agent_payload_schema','agent_plan_schema','agent_response_schema',
       'agent_verify_response_schema']


def select(path,root):
    return (units.select(path,root) or packing.key(path) in packing.FORMATS or path in X86+LEGACY+A64
            or path in [B+k+'.hepta' for k in LOCAL] or
            path==B+'assembly_core_frontend.hepta' or path.startswith(tuple(TEXT+PACK+GRAPH)))


def need(condition,why):
    if not condition:
        raise ValueError(why)


def q(*words):
    return struct.pack('<'+'Q'*len(words),*words)


def wire(doc):
    return json.dumps(doc,separators=(',',':'),sort_keys=True).encode()


def typed(doc):
    if doc is None:
        return q(0,0)
    if type(doc) is bool:
        return q(1,1)+bytes([doc])
    if type(doc) is int:
        payload,kind=str(doc).encode(),2
    elif type(doc) is str:
        payload,kind=doc.encode(),4
    elif type(doc) is list:
        payload,kind=q(len(doc))+b''.join(map(typed,doc)),5
    else:
        payload,kind=q(len(doc))+b''.join(typed(k)+typed(v) for k,v in doc.items()),6
    return q(kind,len(payload))+payload


@dataclass
class Case:
    label:str
    group:str
    data:bytes
    out:int=M
    work:int=3*M
    initial:bytes=b''
    a:int=2048
    b:int=0
    expected:bytes|None=None
    code:int|None=None
    expected_state:bytes|None=None
    next_state:list|None=None


def scalar_arm(value):
    # Header, one function, one block, constant instruction and return.
    return b'HIA64SSA'+q(232,4,1,1,1,0,3,32,0,2,0,0,0,3,0,1,2,6,3,value,32,0,3,0,0,0,1,3)


def a64_words(value,wide):
    # stp/mov/sub, optional MOVZ for the depth counter, six argument stores,
    # MOVZ/MOV for the u32 value, save it, reload x0, restore SP, ldp and ret.
    insns=[0xa9bf7bfd,0x910003fd,0xd14023ff]+([0xd2800ff0] if wide else [])
    insns += [0xf90203e0 | i*0x401 for i in range(6)]
    insns += [0xd2800009 | (value<<5),0x2a0903e9,0xf9021be9,0xf9021fff,
              0xf9421be0,0x910003bf,0xa8c17bfd,0xd65f03c0]
    return struct.pack('<'+'I'*len(insns),*insns)


def cli(args):
    parts=['fixture 1']+['']*5+args
    pos=192+len(args)*16
    head=b'HCLIARG4'+q(4,len(args),312,80,0,0,4300,0,1,0,0)
    for part in parts:
        head+=q(pos,len(part))
        pos+=len(part)*4
    return head+''.join(parts).encode('utf-32-le')


def schema_cases(name,root,core):
    from hepta.hia_agent_contract import WORKLOAD_SCHEMA,OBJECTIVE_SCHEMA,COST_POLICY_SCHEMA,PLAN_SCHEMA
    from jsonschema import Draft202012Validator
    catalog=json.loads((root/'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json').read_bytes())['tools']
    requests=[]
    mark=sha256(V9).hexdigest()
    if name=='agent_schema':
        desc={'section':'language','max_bytes':1024}
        art={'catalog_sha256':CATALOG,'request_key':'trial-1','artifact_profile':{'id':'fixture','sha256':mark},
             'source':{'kind':'utf8','text':V9.decode()}}
        cand={'catalog_sha256':CATALOG,'request_key':'trial-2','context':{'id':'fixture','sha256':mark},
              'change':{'kind':'import','format':'hia-asm.v1',
                        'source':{'id':'example','sha256':mark,'uri':'hia://artifacts/example'}}}
        for idx,obj in [(1,desc),(2,art),(6,cand)]:
            requests.append((catalog[idx-1]['name'],idx,obj,catalog[idx-1]['inputSchema']))
    elif name=='agent_payload_schema':
        requests=[
            ('workload',1,dict(schema='hepta.hia.agent.workload.v1',warmup_iterations=0,repetitions=1,cases=[
                dict(function='f0',arguments=[],expected=dict(status='returned',values=[1234]))]),WORKLOAD_SCHEMA),
            ('objective',2,dict(schema='hepta.hia.agent.objective.v1',metric='artifact_bytes',
                required_claims=['core_admission'],allow_unchanged=True,min_improvement_ratio=0),OBJECTIVE_SCHEMA),
            ('cost',3,dict(schema='hepta.hia.agent.cost-policy.v1',
                external_costs=dict(model_tokens=40,model_wall_ns='1000000',discovery_wall_ns='4000'),
                external_costs_complete=True,expected_invocations='100'),COST_POLICY_SCHEMA)]
    elif name=='agent_plan_schema':
        requests=[('layout',1,dict(schema='hepta.hia.agent.block-layout.v1',
                     core_sha256=sha256(core.canonical_bytes).hexdigest(),block_order={'f0':['b0']}),PLAN_SCHEMA)]
    else:
        idx=6 if name=='agent_response_schema' else 7
        response=dict(contract_version='hepta.hia.agent-native.v1',request_id='fixture-1',status='accepted',
                      operation=dict(host='fixture',job_id='job-1',request_sha256=mark,report_artifact=None))
        requests=[('candidate-reply' if idx==6 else 'verify-reply',idx,response,catalog[idx-1]['outputSchema'])]
    for label,role,doc,schema in requests:
        fixture=Draft202012Validator(schema)
        for extra in (False,True):
            f=dict(doc,extra=0) if extra else doc
            need(fixture.is_valid(f) != extra,(label,'JSON schema',list(fixture.iter_errors(f))[:1]))
            yield Case(label+('-extra' if extra else ''),'negative' if extra else 'agent-shape',
                       wire(f),M,3*M,q(role)+CATALOG.encode(),128,0,code=int(extra))


def cases(path,root):
    from hepta.hia_agent_assembly import assemble_program,render_assembly
    module=Path(path).stem
    core=assemble_program(V9)
    if units.select(path,root):
        yield from units.cases(path,root)
    elif module=='native_observer_packer':
        yield Case('observer','nullary',b'',M,M,code=1107)
    elif module in DECODE:
        yield Case('raw-spans','decode-spans',b'{"b":[1,2,3],"a":true}',initial=bytes(48)+q(8192,64))
    elif module=='mcp_resource_uri':
        uri=b'hia://artifacts/example-1'
        yield Case('uri','mcp-wire',uri,expected=b'HIAMURI1'+q(len(uri),9))
    elif module=='mcp_reply_wire':
        yield Case('result','mcp-wire',b'{"id":3,"result":{"ok":true}}',
                   expected=b'{"jsonrpc":"2.0","id":3,"result":{"ok":true}}\n')
    elif module=='mcp_catalog_wire':
        source=json.loads((root/'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json').read_bytes())
        tools=[dict(name=x['name'],description='test',inputSchema={},outputSchema={},annotations={})
               for x in source['tools']]
        encode=lambda doc:json.dumps(doc,separators=(',',':')).encode()
        request=encode(dict(schema=source['schema'],tools=tools))
        expected=encode(dict(tools=[dict(title=x['name'].replace('_',' ').upper(),**x) for x in tools]))+b'\n'
        yield Case('titles','mcp-wire',request,expected=expected)
    elif module=='mcp_negotiation':
        data=(b'{"jsonrpc":"2.0","id":3,"method":"initialize","params":{"protocolVersion":"2025-06-18",'
              b'"capabilities":{},"clientInfo":{"name":"test","version":"1"}}}')
        pos=data.index(b'{"protocolVersion"')
        yield Case('initialize','mcp-wire',data,expected=b'HIAMCP01'+q(1,3,data.index(b'3'),1,pos,len(data)-pos-1,
                   0,0,0,0,1,3,3))
    elif module=='mcp_request_route':
        args=b'{"section":"manifest"}'
        params=b'{"name":"hia_describe","arguments":'+args+b'}'
        data=b'{"jsonrpc":"2.0","id":3,"method":"tools/call","params":'+params+b'}'
        yield Case('describe-route','mcp-wire',data,expected=b'HIAMCP01'+q(5,3,data.index(b'3'),1,data.index(params),
                   len(params),1,data.index(args),len(args),0))
    elif module=='agent_stdio_dispatch':
        yield Case('capabilities','discovery',b'capabilities')
        for n,cmd in enumerate((b'verify',b'compile',b'render-assembly',b'assemble',b'check-assembly'),1):
            yield Case('select-'+cmd.decode(),'dispatch',cmd,code=n)
        yield Case('unknown','negative',b'compil',code=0xffffffff)
    elif module=='sha256_stream':
        state=[]
        for command,data in [(0,b''),(1,b'abc'),(2,b'')]:
            yield Case('digest-'+str(command),'stream',bytes([command])+data,32,1184,
                       state[-1] if state else b'',32,1184,sha256(b'abc').digest() if command==2 else None,
                       32 if command==2 else 0,next_state=state)
    elif module in ('selfhost_keyword_table','selfhost_keyword_core'):
        from tools.generate_hia_selfhost_keyword_modules import table_bytes
        table=table_bytes()
        need(sha256(table).hexdigest()=='c49153eae25e4397b3f3e8bab1a89b99f36b0d79274e1193aec19261faac49ff',
             'keyword initializer')
        work=bytes(1016592)+table
        if module=='selfhost_keyword_table':
            yield Case('keyword-table','initializer',TINY,M,M,b'',0,len(work),code=5536,expected_state=work)
        else:
            yield Case('compile-size','compiler',TINY,M,M,work)
    elif packing.key(path) in packing.FORMATS:
        yield packing.trial(path)
    elif path in X86+LEGACY:
        yield Case('compile-size','compiler',TINY)
    elif path in A64:
        for n in (6,73):
            text=ARM.replace(b'"value":6',b'"value":'+str(n).encode())
            assemble_program(text)
            if module in ('cold','native'):
                cap=64 if module=='native' else 0
                buf=(b'HIA64BN1' if cap else b'HIA64CF1')+q(2,cap,cap,len(text))+bytes(cap*2)+text
                expected=a64_words(n,True)
            elif module=='reader':
                buf,expected=text,scalar_arm(n)
            else:
                buf,expected=scalar_arm(n),a64_words(n,False)
            yield Case('constant-'+str(n),'aarch64',buf,M,M,expected=expected)
    elif path.startswith(tuple(TEXT)) or module=='assembly_core_frontend':
        yield Case('reader','reader',V9)
    elif path.startswith(tuple(PACK)):
        funcs=assemble_program(DUO).as_dict()['functions']
        data=b'{"schema":"hepta.hia.program.v9","module":"test","functions":'+wire(funcs)+b'}'
        expected=b''.join(q(len(wire(fn)))+wire(fn) for fn in funcs)
        yield Case('records','function-records',data,expected=expected)
    elif path.startswith(tuple(GRAPH)):
        assemble_program(DUO)
        yield Case('partition','graph',b'\2'+DUO)
    elif module=='assembly_renderer':
        yield Case('render','render',core.canonical_bytes,initial=bytes(48)+q(8192,64),
                   expected=render_assembly(core.as_dict()).encode())
    elif module=='agent_identity':
        yield Case('max-u64','identity',b'HIAIDP01'+q(0)+str(2**64-1).encode(),
                   24,0,a=24,expected=b'HIAIDR01'+q(1,2**64-1))
        yield Case('overflow','negative',b'HIAIDP01'+q(0)+str(2**64).encode(),24,0,a=24,expected=b'HIAIDR01'+q(0,0))
    elif module=='runtime_digest':
        yield Case('abc','digest',b'abc',expected=sha256(b'abc').digest())
    elif module=='agent_binary64':
        yield Case('parse','decimal',b'1.25',8,4096,a=8,expected=struct.pack('<d',1.25))
    elif module=='agent_binary64_format':
        yield Case('format','decimal',struct.pack('<d',1.25),32,8192,a=32,expected=b'1.25')
    elif module=='arm64_encoding':
        yield Case('mov-x1-x2','aarch64',b'HIAA6401'+q(2,1,2,0,0,0,0),40,8,a=40,
                   expected=q(4)+struct.pack('<I',0xaa0203e1),code=0)
    elif module=='agent_data_json':
        yield Case('decimal-array','data-json',b'{"samples":[1.25,42,true,null]}',initial=bytes(48)+q(8192,64))
    elif module=='nominal_json':
        raw=b'{"a":[7,true,null],"b":"abc"}'
        yield Case('tree','nominal-json',raw,initial=b'HIANJQ01'+q(4300,0,0),b=64,expected=typed(json.loads(raw)))
    elif module=='cli_control':
        for name,args in [('version',['--version']),('help',['--help']),('build',['build','sample.hepta','-o','out.o'])]:
            data=cli(args)
            yield Case(name,'cli',data,128,65536+len(args)*80+len(data),a=128,b=160,code=0)
    elif module=='cli_format':
        data=cli(['--version'])
        work=b'HCLIRES4'+q(2,0,0,0,0,0,0,0,0,0,1,0,len(data),0,1,312,0,0,65616)
        yield Case('version-text','cli',data,M,M,work,256,1040,expected='fixture 1\n'.encode('utf-32-le'),code=0)
    elif module.endswith('_schema'):
        yield from schema_cases(module,root,core)


def check(t,status,out,work):
    if t.expected_state is not None:
        need(t.expected_state==work,(t.label,'unexpected final workspace'))
    if t.label=='observer':
        need(status==1107 and out[:7]==b'\x7fELF\2\1\1' and out[96:112]==q(status,status),'observer header')
        return 'ELF and program size'
    if t.label=='capabilities':
        need(0<status<=len(out),'capability extent')
        doc=json.loads(out[:status])
        need(doc['schema']=='hepta.hia.agent-stdio.v1' and doc['operations']==['capabilities','verify','compile',
              'render-assembly','assemble','check-assembly'] and doc['assembly_inputs']==['hia-asm.v1','hia-asm.v2'],
             'unexpected capability list')
        return 'JSON operations and syntax profiles'
    if t.group=='pack':
        return packing.check(t,status,out)
    if t.code is not None:
        need(status==t.code,(t.label,status,'expected',t.code))
    if t.expected is not None:
        want=t.expected
        need(out.startswith(want) and (t.code is not None or status==len(want)),
             (t.label,'bytes differ',status,len(want),out[:32],want[:32]))
    if t.label=='compile-size':
        need(status in (191,223,237) and out.startswith(bytes.fromhex('554889e5')) and
             b'\xc3' in out[:status],'failed x86-64 emission')
        if status==223:
            need(sha256(out[:status]).hexdigest()=='f6a2b1635aa22b21671f81dd8d0774d91a421f432be0482a51d48b4faccea2b8',
                 'different emitted bytes')
            return 'previous direct compiler result'
        return 'VM and x86-64 output shape'
    if t.label=='reader':
        from hepta.hia_agent_assembly import assemble_program
        need(0<status<=len(out) and json.loads(out[:status])==assemble_program(t.data).as_dict(),
             (status,'wrong Core'))
        return 'host Core structure'
    if t.label=='partition':
        need(status==108 and struct.unpack_from('<3Q',out)==(2,2,2) and out[104:108]==bytes(4),'graph')
        for idx in range(2):
            weight,start,end,component,owner=struct.unpack_from('<5Q',out,24+idx*40)
            need((weight,component,owner)==(1,1-idx,1-idx) and DUO[start:end].startswith(b'fn f%d(' % idx)
                  and DUO[start:end].endswith(b'end\n'),(weight,start,end,component,owner))
        return 'function coordinates, weights, graph and owners'
    if t.label=='raw-spans':
        wire=t.data
        need(status==498 and out[:64]==q(5208772604367785521,6,496,498,498,len(wire),1,0)
             and out[496:498]==b'ba','JSON node header')
        parts=[wire,b'[1,2,3]',b'1',b'2',b'3',b'true']
        for index,value in enumerate(parts):
            row=struct.unpack_from('<9Q',out,64+index*72)
            start,size = row[7:9] if row[0] in (4,5,6) else row[3:5]
            need(row[0]==(6,5,3,3,3,2)[index] and wire[start:start+size]==value,
                 (index,row,'raw span does not match'))
        return 'six JSON node types and raw spans'
    if t.label=='decimal-array':
        from hepta.hia_agent_data_json_native import materialize_data
        need(0<status<=len(out) and materialize_data(out[:status],t.data)==json.loads(t.data),'decoded JSON')
        return 'host materialization and stdlib json'
    if t.label=='tree':
        need(work[:48]==b'HIANJP01'+q(status,4300,0,0,len(t.data)),'nominal header')
    if t.group=='cli':
        if t.label=='version-text':
            need(work[1024:1040]==q(10,0),'wrong split')
        else:
            kind,action={'build':(0,9),'version':(2,0),'help':(1,0)}[t.label]
            need(out==work[:128] and out[:24]==b'HCLIRES4'+q(kind,action) and out[112:120]==q(0),
                 'CLI action or exit')
            return 'action and exit'
    if t.expected is None:
        need(t.code is not None,'no independent check')
        if t.group in ('dispatch','stream','initializer') or t.label=='unknown':
            return 'command and status'
        return 'JSON schema'
    return 'fixed bytes'

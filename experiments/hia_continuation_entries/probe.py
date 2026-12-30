"""Independent shape, editing, borrow and helper fixtures. In-memory only."""
import argparse
from importlib import import_module
import json
from pathlib import Path
import struct
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import replay_states as rs
import transitions
from replay_states import digest,pin,need

MODULES={
    'hia_agent_slice_native':'0668422e78cff3a58963ac1fd1836abc8c720c90b7661f03e133a640e2c69460',
    'hia_agent_snapshot_native':'1d3b0df887c064c281af3bb690a68a97a4d2c1c7c63e94bc6939a2b304dcfb73',
    'hia_core_patch_native':'624b97556b80df11a12de85edd513625ecccdde9dad4925617437a12da165100',
    'hia_capability_renaming_native':'ada73917685e0076a65e0015d21508677f529bdbac1a0e2375ef110ef70a51cb',
    'hia_function_shape_native':'c13520b9aa18f0fb52167e0d35f4cf67e5c57cf5b3156c881847141eb32b3bed',
    'hia_program_shape_native':'e69825796cea37b008f585d589f597cd40efa74e42ba4d8ea6dfecb8a1cffb0a',
    'hia_core_admission_native':'0a815c2c82bcef64d7e26656cb4499df97e7f3d1edc142d9b8f522d4eb1e8624',
    'hia_instruction_policy_native':'73e771f4819199849f2d6148ec9d6e6c1ad9e90c847e6f95c7f32214e5e30e23',
    'hia_task_helpers_native':'9dc0223190e45f08f93eb01c914eed3e73d2c4d2fb2a79f4efde1b19b72f9da7',
}


def helpers(m):
    from hepta import hia_program_composite as composite
    from samples import Case
    state=composite._Type('State','record',('u32',))
    result=composite._Type('Result','record',('u64',))
    variants=(('pending',(('state',state),)),('ready',(('result',result),)))
    step=composite._Type('Step','enum',('u32','u32','u64'),variants=variants)
    typ=composite._Type('Task','task',('u8','buffer','u32','u64'),state=state,result=result,
                        poll='poll',cancel='cancel',linear=True)
    owner=object.__new__(composite._Elaborator)
    owner.native_types=None
    owner.serial,owner.helper_names,owner.helpers=0,{},[]
    owner.functions={'poll':{'effects':['read']},'cancel':{'effects':['alloc']}}
    owner.signatures={'poll':((('state',state),),(step,)),'cancel':((('state',state),),())}
    for op in ('start','poll','cancel','join','close'):
        serial=owner.serial
        request=m.packet(typ,step,op,serial,['read'],['alloc'])
        key=owner._reference_helper(typ,op)
        need(key=='h2internal_'+str(serial+1),'name')
        def check(status,out,work,serial=serial):
            magic,error,end,name,size,a,b,c=struct.unpack_from('<8Q',out)
            need(64<status<=len(out) and (magic,error,end,name,size,a,b,c)==
                 (m.MAGIC,0,owner.serial,serial+1,status-64,0,0,0),'helper identity')
            doc=json.loads(out[64:status])
            need(doc=={'helper':owner.helpers[-1]},'generated helper differs')
            return dict(name=key,serial=serial,after=end,helper=digest(out[64:status]))
        yield Case(op,'task',request,m.OUTPUT_BYTES,m.WORKSPACE_BYTES,a=65536),check


def follow(name,m):
    from samples import wire,q,Case,V9
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import verify_program
    from hepta.hia_program_runtime import execute_program
    if name in transitions.NAMES:
        yield from transitions.cases(name)
        return
    program=assemble_program(V9)
    if name in ('core_admission','function_shape','program_shape'):
        for label,source in [('fixed',V9),('borrow',rs.BYTES),('owned',rs.CHAIN)]:
            verified=assemble_program(source)
            fn=name=='function_shape'
            payload=wire(verified.as_dict()['functions'][0]) if fn else verified.canonical_bytes
            out,work=m.scratch_sizes(len(payload))
            yield Case(label,'shape',payload,out,work,bytes(40)+q(3) if fn else b'',out,work,code=0),None
    elif name=='agent_snapshot':
        for label,doc,payload in [('fill',dict(byte_length=8,fill_byte=217),b'\xd9'*8),
                                  ('bytes',dict(bytes_hex='41ff00'),b'A\xff\0')]:
            yield Case(label,'snapshot',m.transport(doc,True),8+m.MAX_EXTENT,64,a=32,
                       expected=q(len(payload))+payload,code=0),None
        yield Case('upper','negative',m.transport(dict(bytes_hex='FA'),True),8+m.MAX_EXTENT,64,a=32,code=1),None
    elif name=='instruction_policy':
        for op,schema,ins,outs,attrs,status in [
            ('int.add.checked',1,['u64','u64'],['u64'],{},8),
            ('buffer.load.u64.le',9,['readbuf','usize'],['u64'],{},10),
            ('const',8,[],['u8'],{'value':256},0xfffffff9),
            ('borrow.mut',8,['readbuf'],['mutbuf'],{},0xfffffff8)]:
            packet=m.packet(op,'hepta.hia.program.v'+str(schema),ins,outs,attrs)
            yield Case(op,'negative' if status>15 else 'opcode',packet,128,m.SCRATCH_BYTES,a=128,code=status),None
    elif name=='core_patch':
        before=program.as_dict()
        target=before['functions'][0]['blocks'][0]['ops'][0]
        target['attrs']['value']=42
        after=verify_program(before)
        edit=dict(action='replace_operation',function='f0',block='b0',index=0,operation=target)
        for label,sha in [('replace',program.sha256),('stale',after.sha256)]:
            req=dict(schema='hepta.hia.patch.v1',expected_sha256=sha,edits=[edit])
            packet=m.envelope(program.canonical_bytes,wire(req))
            out,work=m.scratch_sizes(len(packet))
            def check(status,data,work):
                need(34<=status<=len(data) and data[:32]==b'HIAPAT01'+q(1,0,1),'patch header')
                updated=verify_program(json.loads(data[32:status]))
                need(updated.canonical_bytes==after.canonical_bytes,'patch mismatch')
                values=[execute_program(x,'f0',[])['result'] for x in (program,updated)]
                need(values==[1234,42],'unexpected result '+str(values))
                return dict(before=program.sha256,after=updated.sha256,vm=values)
            if label=='stale':
                yield Case(label,'negative',packet,out,work,q(1),out,code=0xfffffff9),None
            else:
                yield Case(label,'edit',packet,out,work,q(1),out),check
    elif name=='capability_renaming':
        from hepta.hia_capability_flow import Capability,_reference_rename_capabilities
        caps=dict(a=Capability('buffer','a'),r=Capability('readbuf','a','a'))
        for label,edges in [('carry',dict(a='x',r='y')),('lose',dict(a='x')),('merge',dict(a='x',r='x'))]:
            packet,syms=m.encode_graph(caps,edges)
            out=64+len(edges)*48
            work=out+len(syms)*24
            if label=='carry':
                def check(status,data,w):
                    result=type('Readback',(),{'run':lambda self,raw:data})()
                    need(status==out and m.NativeCapabilityRenaming.rename(result,caps,edges)==
                         _reference_rename_capabilities(caps,edges),'owner or parent lost')
                    return 'owner x and loan y with root and parent x'
                yield Case(label,'capability',packet,out,work,a=out),check
            else:
                code=0xfffffffb if label=='lose' else 0xfffffffd
                yield Case(label,'negative',packet,out,work,a=out,code=code),None
    elif name=='agent_slice':
        fn=assemble_program(rs.SCALAR).as_dict()['functions'][0]
        block=fn['blocks'][0]
        for i,left,right in [(0,[],[1,2,3]),(1,[0],[2,3]),(3,[0,1,2],[])]:
            packet,_,_=m.encode_function(fn,block,i)
            _,nb,no,nv,*_=struct.unpack_from('<8Q',packet)
            out=64+8*(nb+no+nv)
            work=out+8*nb
            def check(status,data,w):
                result=type('Readback',(),{'run':lambda self,raw:data})()
                deps,uses,downstream=m.native_edit_slice(result,fn,block,i)
                need(status==out and deps==set(left) and [x['index'] for x in uses]==right and not downstream,
                     ('slice',deps,uses,downstream))
                return dict(dependencies=left,users=right)
            yield Case('select-'+str(i),'slice',packet,out,work,a=out),check
    elif name=='task_helpers':
        yield from helpers(m)


def emit(ledger,prior,name,module):
    path='examples/hia_bootstrap/'+name+'.hepta'
    record=ledger[path]
    source=pin(rs.root/path,record['v1_sha256'])
    wide=record['command']==['exec-wide']
    ref=rs.e.admit(source,wide)
    ordinary,raw=rs.e.package(record,source,wide)
    need(digest(ordinary)==prior[path],'ordinary ELF')
    checks=[]
    for t,check in follow(name,module):
        vm=rs.replay.vm(ref,t)
        status,out,workspace,ticks=vm
        if check:
            facts=check(status,out,workspace)
        else:
            need(status==t.code and (t.expected is None or out.startswith(t.expected)),
                 (name,t.label,status,t.code,out[:32]))
            facts='status and content' if t.expected else 'status'
        observed=rs.replay.observe(raw,t,vm,ordinary,wide)
        checks.append(dict(case=t.label,group=t.group,status=status,ticks=ticks,bytes=len(t.data),request=digest(t.data),
                           output=digest(out),work=digest(workspace),capture=[t.a,t.b],capacity=[t.out,t.work],
                           initial=digest(t.initial),facts=facts,**observed))
    need(any(c['group']!='negative' for c in checks),'no successful case')
    return dict(path=path,elf=prior[path],object=record['sha256'],checks=checks)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for option in ('root','compiler','allocator','ledger','entries','tests','scratch'):
        p.add_argument('--'+option,type=lambda n:Path(n).resolve(strict=True),required=True)
    args=p.parse_args()
    gaps={row['path'] for row in map(json.loads,pin(args.tests/'remaining.jsonl',rs.SUPPORT['remaining.jsonl']).splitlines())}
    with rs.setup(args) as (ledger,prior,_):
        errors=[]
        for item,sha in MODULES.items():
            name=item[4:-7]
            pin(args.root/'hepta'/(item+'.py'),sha)
            need('examples/hia_bootstrap/'+name+'.hepta' in gaps,'unbound input')
            module=import_module('hepta.'+item)
            try:
                row=emit(ledger,prior,name,module)
            except Exception as err:
                row=dict(name=name,error=repr(err)[:500])
                errors.append(name)
            print(json.dumps(row,sort_keys=True,separators=(',',':')),flush=True)
        pin(args.root/'hepta/hia_worker_request_native.py','38d65bea0fe1ea7d5694bbecb06276183afe987405dbfa40f43224e20e43e9b0')
        for name in transitions.NAMES:
            need('examples/hia_bootstrap/'+name+'.hepta' in gaps,'unbound transition')
            try:
                row=emit(ledger,prior,name,None)
            except Exception as err:
                row=dict(name=name,error=repr(err)[:500])
                errors.append(name)
            print(json.dumps(row,sort_keys=True,separators=(',',':')),flush=True)
        need(not errors,errors)


if __name__=='__main__':
    main()

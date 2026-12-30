"""Independent bounded fixtures. Keep returned programs as data."""
import json
from drive import need,digest,q,MIB
from scaled import probe


def workspace():
    from hepta.hia_core_module_graph_native import encode_workspace
    from hepta.hia_agent_assembly import render_assembly
    from hepta.hia_program import verify_program
    def fn(name,op,attrs):
        operation=dict(op=op,args=[],out=[dict(name='v1',type='u64')],attrs=attrs)
        body=dict(id='entry',params=[],ops=[operation],term=dict(op='ret',values=['v1']))
        return dict(name=name,params=[],returns=['u64'],effects=[],entry='entry',blocks=[body])
    schema='hepta.hia.program.v8'
    def unit(m,f,imports):
        return dict(core=dict(module=m,schema=schema,functions=[f]),exports=['work'],imports=imports)
    modules=[unit('app',fn('work','call',dict(function='use')),[dict(alias='use',module='lib',symbol='work')]),
             unit('lib',fn('work','const',dict(value=37)),[])]
    payload=json.dumps(dict(schema='hepta.hia.core-workspace.v1',entry='app',modules=modules)).encode()
    core=dict(schema=schema,module='core_workspace',exports=['work'],
              functions=[fn('work','call',dict(function='f1')),fn('f1','const',dict(value=37))])
    expected=render_assembly(verify_program(core)).encode()
    facts=encode_workspace(payload)[0]
    for name,size,data in [('facts',64*MIB+4096,facts),('materialize',88*MIB,expected)]:
        n,out,work,trace=probe('core_workspace_'+name,'two-modules',payload,size,16*MIB+8192)
        need(n==len(data) and out[:n]==data,(name,n,len(data),out[:80],data[:80]))
        trace['facts']=dict(expected=digest(data),size=n)
        del out,work


def canonical():
    raw=b'{"z":0,"a":1.5,"z":12,"nest":[true,null]}'
    expected=b'{"a":1.5,"nest":[true,null],"z":12}'
    for label,delta,wire,status in (('canonical',0,raw,len(expected)),('sdk',1,raw,1),('incomplete',1,raw[:-1],0xfffffff0)):
        n,out,_,trace=probe('mcp_canonical',label,wire,8*MIB+delta,23085120,denied=label=='incomplete')
        need(n==status and (delta or out[:n]==expected),(label,n,out[:64]))
        trace['facts']=dict(status=n,body=digest(out[:n]) if not delta else None)


def groups():
    from services import config,admission,reply,ping,diagnostic,journal,slots
    from jobs import address,launch,submit,binding,compat
    from nominal import record
    return (canonical,workspace,config,admission,reply,ping,diagnostic,journal,slots,
            address,launch,submit,binding,compat,record)

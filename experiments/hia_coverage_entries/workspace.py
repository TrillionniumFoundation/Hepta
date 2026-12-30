"""Two-part JSON workspace generation and link. CPU limits apply to the original byte loops."""
import json
from drive import BOOT,component,q,record,word,need,digest,MIB,source
from bundle import E,reject,encode


def function(i):
    name='f'+str(i)
    op=dict(op='const',args=[],attrs={'value':37}) if i else dict(op='call',args=[],attrs={'function':'f1'})
    op['out']=[dict(name='v1',type='u64')]
    block=dict(id='b0',params=[],ops=[op],term=dict(op='ret',values=['v1']))
    return dict(name=name,params=[],returns=['u64'],effects=[],entry='b0',blocks=[block])


def writer(d):
    funcs=[function(i) for i in range(2)]
    graph=q(2,2,2)+q(0,0,0,1,1)+q(0,0,0,0,0)+bytes([0,1,0,0])
    options=dict(out=MIB,work=2048)
    assembled=b''
    modules=[]
    for part in (0,1):
        wire=graph+q(part,0,2,4)+b'\x08demo'+b''.join(record(encode(f)) for f in funcs)
        status,out,_=d('part'+str(part),wire,**options)
        need(1<status<=MIB and out[0]==1,('workspace writer',status,out[:16]))
        fragment=out[1:status]
        assembled+=fragment
        modules.append(dict(core=dict(functions=[funcs[1-part]],module=f'demo_part_{part}',
                                      schema='hepta.hia.program.v8'),exports=['f'+str(1-part)],
                            imports=[dict(alias='f1',module='demo_part_0',symbol='f1')] if part else []))
        d.facts(piece=digest(fragment),joined=digest(assembled))
    expected=encode(dict(entry='demo_part_1',modules=modules,schema='hepta.hia.core-workspace.v1'))
    need(expected==assembled,('assembled',assembled[:96]))
    writer.assembled=assembled
    reject(d,wire[:104]+bytes([1])+wire[105:],**options)


def resolver(d):
    raw=writer.assembled
    n,out,_=d('resolve',raw,out=MIB,work=MIB)
    need(10<n<MIB,('resolved',n))
    core=json.loads(out[:n])
    need(core['schema']=='hepta.hia.program.v8' and core['exports']==['f0'],'workspace schema')
    provider,caller=core['functions']
    need(provider==function(1) and caller==function(0),('bodies',provider,caller))
    d.facts(workspace=digest(raw),program=digest(out[:n]),module=core['module'])
    changed=raw.replace(b'"symbol":"f1"',b'"symbol":"no"')
    bad,_,_=d('unresolved',changed,out=MIB,work=MIB,denied=True)
    need(bad>0xffff0000,('unknown symbol',bad))
    d.facts(missing='no')


def transaction(d):
    raw=component(BOOT+'agent_store/namespace_init.hepta')
    packet=b'FI'+record(raw)
    expected=b'HIALPK01'+record(raw)
    d.expect('namespace',packet,expected,out=MIB,work=0)
    d.facts(component=digest(raw),pack=digest(d.prior[0][:len(expected)]))
    reject(d,packet[:-1],out=MIB,work=0)


def tests():
    return {E+'workspace_writer/writer.hepta':writer,BOOT+'core_workspace_json.hepta':resolver,
            BOOT+'agent_transaction_build.hepta':transaction}

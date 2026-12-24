"""New anonymous cases in the untouched earlier two-module A64 experiment."""
import copy,hashlib,importlib.util,json,re
from pathlib import Path
from hepta.hia_module_interface import module_workspace_projection,ModuleInterfaceRejected
from hepta.hia_agent_assembly import render_assembly,assemble_program
HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'hia_arm64_authored_modular_pure_20261224/profile.py'
WORD_SOURCE=HERE.parent/'hia_arm64_pure_call_graph_static_20261224/pure_call_graph_a64.hepta'
sha=lambda b:hashlib.sha256(b).hexdigest()
SPEC=importlib.util.spec_from_file_location('old_a64_modular_pure_profile',OLD);old=importlib.util.module_from_spec(SPEC);SPEC.loader.exec_module(old)
OPS={1:'int.add.wrap',2:'int.sub.wrap',3:'int.mul.wrap'}
def p(n):return {'name':n,'type':'u64'}
def op(k,args,n,attrs=None):return {'op':k,'args':args,'out':[p(n)],'attrs':attrs or {}}
def fun(name,ops,r):
    ps=[p('a'),p('b')];return {'name':name,'params':ps,'returns':['u64'],'effects':[],'entry':'entry','blocks':[{'id':'entry','params':ps,'ops':ops,'term':{'op':'ret','values':[r]}}]}
def signature(name):return {'name':name,'params':['u64','u64'],'results':['u64'],'effects':[]}
def workspace(k,post,imm):
    lf=fun('f1',[op(OPS[k],['a','b'],'r')],'r');ops=[op('call',['a','b'],'v',{'function':'f1'})];r='v'
    if post:
        ops.extend([op('const',[],'k',{'value':imm}),op(OPS[post],['v','k'],'r')]);r='r'
    cf=fun('f0',ops,r)
    return {'schema':old.SCHEMA,'target':old.TARGET,'modules':[{'name':'m0','function':cf,'exports':[signature('f0')],'imports':[{'module':'m1',**signature('f1')}]},{'name':'m1','function':lf,'exports':[signature('f1')],'imports':[]}]}
def cases():
    return [(f'pair_{k}_{post}',k,post,(0 if post==0 else 2+k+post)) for k in (1,2,3) for post in (0,1,2,3)]
def ordinary_wrapper(w):
    target=w['target'];mods=[]
    for m in w['modules']:
        ex=[{'symbol':e['name'],'params':e['params'],'results':e['results'],'effects':e['effects'],'return_loans':[None]} for e in m['exports']]
        im=[{'alias':e['name'],'namespace':e['module'],'symbol':e['name'],'params':e['params'],'results':e['results'],'effects':e['effects'],'return_loans':[None]} for e in m['imports']]
        mods.append({'core':{'schema':'hepta.hia.program.v8','module':m['name'],'functions':[m['function']]},'interface':{'schema':'hepta.hia.module-interface.v1','namespace':m['name'],'core_schema':'hepta.hia.program.v8','targets':[target],'exports':ex,'imports':im}})
    return {'schema':'hepta.hia.module-workspace.v1','target':target,'entry':'m0','modules':mods}
def stock_refusal(w):
    wrapper=ordinary_wrapper(w)
    try:module_workspace_projection(wrapper,target=w['target'])
    except ModuleInterfaceRejected as e:
        assert e.code=='E_HIA_MODULE_TARGET' and str(e)=='E_HIA_MODULE_TARGET: explicit supported target required: x86_64-unknown-linux-gnu'
        return {'actual_code':e.code,'actual_message':str(e),'ordinary_target':w['target'],'synthetic_workspace':wrapper,'ordinary_route_stopped':True}
    raise AssertionError('ordinary target admission unexpected; stop profile')
def admit(w):
    c,packet=old.admit(w);doc=c.as_dict();assert [m['function'] for m in w['modules']]==doc['functions'] and doc['exports']==['f0'] and len(packet)==864
    raw=render_assembly(doc).encode();assert assemble_program(raw).canonical_bytes==c.canonical_bytes
    return c,packet,raw

def decode_source(c,w):
    d=c.as_dict();f0,f1=d['functions'];assert [x['name'] for x in (f0,f1)]==['f0','f1'] and d['exports']==['f0'] and w['modules'][0]['imports']==[{'module':'m1',**signature('f1')}] and w['modules'][1]['imports']==[]
    for f in (f0,f1):assert f['params']==[p('a'),p('b')] and f['returns']==['u64'] and f['effects']==[] and len(f['blocks'])==1 and f['blocks'][0]['params']==f['params']
    b=f1['blocks'][0];assert len(b['ops'])==1;o=b['ops'][0];k=next(k for k,n in OPS.items() if n==o['op']);assert o==op(OPS[k],['a','b'],'r') and b['term']=={'op':'ret','values':['r']}
    b=f0['blocks'][0];ops=b['ops'];assert len(ops) in (1,3) and ops[0]==op('call',['a','b'],'v',{'function':'f1'});post=imm=0;r='v'
    if len(ops)==3:
        imm=ops[1]['attrs']['value'];post=next(k for k,n in OPS.items() if n==ops[2]['op']);assert type(imm)==int and 0<=imm<=65535 and ops[1]==op('const',[],'k',{'value':imm}) and ops[2]==op(OPS[post],['v','k'],'r');r='r'
    assert b['term']=={'op':'ret','values':[r]};return k,post,imm

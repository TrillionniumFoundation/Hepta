"""Independent exact typed two-module projection, source admission and fixture oracle."""
import importlib.util,struct,sys,re
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
BASE=HERE.parent/'hia_arm64_authored_calls_cfg_20261224/profile.py'
spec=importlib.util.spec_from_file_location('old_cfg2_profile',BASE);old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
if not __debug__:raise RuntimeError('strict profile needs assertions')
TARGET='aarch64-unknown-linux-gnu';SCHEMA='hia.arm64.modular-pure.experimental.v1'
def signature(f):return {'params':[x['type'] for x in f['params']],'results':f['returns'],'effects':f['effects']}
def admit(workspace):
    assert set(workspace)=={'schema','target','modules'} and workspace['schema']==SCHEMA and workspace['target']==TARGET
    modules=workspace['modules'];assert type(modules) is list and len(modules)==2
    for m in modules:
        assert set(m)=={'name','function','imports','exports'} and type(m['name']) is str and re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]{0,63}',m['name'])
        f=m['function'];assert f['returns']==['u64'] and f['effects']==[] and len(f['params'])<=4 and all(x['type']=='u64' for x in f['params']) and len(f['blocks'])==1
        assert m['exports']==[{'name':f['name'],**signature(f)}] and f['blocks'][0]['term']['op']=='ret'
        assert all(op['op'] in ('const','int.add.wrap','int.sub.wrap','int.mul.wrap','call') for op in f['blocks'][0]['ops'])
    a,b=modules;assert a['name']!=b['name'] and a['function']['name']!=b['function']['name']
    assert b['imports']==[] and a['imports']==[{'module':b['name'],**b['exports'][0]}]
    af,bf=a['function'],b['function'];calls=[op for op in af['blocks'][0]['ops'] if op['op']=='call'];assert len(calls)==1 and calls[0]['attrs']=={'function':bf['name']} and not any(op['op']=='call' for op in bf['blocks'][0]['ops'])
    d={'schema':'hepta.hia.program.v8','module':a['name']+'_linked_core','functions':[af,bf],'exports':[af['name']]}
    p,packet=old.admit(d);assert len(packet)==864 and p.as_dict()['functions']==[af,bf]
    return p,packet

def fixtures():
    from tools.qualify_hia_program import function,block,operation,ret,constant
    import itertools
    vals=(0,1,7,255,1<<32,1<<63,(1<<64)-1);mask=(1<<64)-1
    params=[('a','u64'),('b','u64')]
    def ar(op,args,out):return operation(op,args,[(out,'u64')])
    rows=[]
    for letter in ('a','b'):
        root='hia_mod_'+letter+'_entry';callee='hia_mod_'+letter+'_helper'
        if letter=='a':
            helper=function(callee,params,['u64'],[],[block('entry',params,[ar('int.mul.wrap',['a','b'],'p'),ar('int.sub.wrap',['p','a'],'r')],ret('r'))]);entry=function(root,params,['u64'],[],[block('entry',params,[ar('int.add.wrap',['a','b'],'s'),operation('call',['s','b'],[('r','u64')],function=callee),ar('int.sub.wrap',['r','a'],'z')],ret('z'))]);hf=lambda a,b:(a*b-a)&mask;rf=lambda a,b:(hf((a+b)&mask,b)-a)&mask
        else:
            helper=function(callee,params,['u64'],[],[block('entry',params,[ar('int.add.wrap',['a','b'],'s'),ar('int.mul.wrap',['s','b'],'r')],ret('r'))]);entry=function(root,params,['u64'],[],[block('entry',params,[operation('call',['b','a'],[('r','u64')],function=callee),constant('n','u64',3),ar('int.mul.wrap',['r','n'],'z')],ret('z'))]);hf=lambda a,b:((a+b)*b)&mask;rf=lambda a,b:(hf(b,a)*3)&mask
        ma={'name':'mod_'+letter+'_caller','function':entry,'exports':[{'name':root,**signature(entry)}],'imports':[]};mb={'name':'mod_'+letter+'_callee','function':helper,'exports':[{'name':callee,**signature(helper)}],'imports':[]};ma['imports']=[{'module':mb['name'],**mb['exports'][0]}]
        w={'schema':SCHEMA,'target':TARGET,'modules':[ma,mb]};p,packet=admit(w)
        cases=[{'name':f['name'],'type':'u64','document':{'functions':[f]},'cases':[{'arguments':[a,b],'expected':f_oracle(a,b)} for a,b in itertools.product(vals,vals)]} for f,f_oracle in ((entry,rf),(helper,hf))]
        rows.append({'name':root,'workspace':w,'cases':cases})
    return rows

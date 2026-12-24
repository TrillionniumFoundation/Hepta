"""Explicit new pure tail-only source domain, exact old HCFG6402 wire."""
import itertools,importlib.util,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
spec=importlib.util.spec_from_file_location('prior_compact_call_profile',HERE.parent/'hia_arm64_authored_compact_calls_20261224/profile.py');old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
if not __debug__:raise RuntimeError('strict source requires assertions')
def admit(doc):
    core,wire=old.admit(doc);fs=core.as_dict()['functions'];arity={f['name']:len(f['params']) for f in fs}
    for f in fs:
        b=f['blocks'][0];ops=b['ops'];calls=[x for x in ops if x['op']=='call']
        if calls:
            assert len(ops)==len(calls)==1 and b['term']['values']==[calls[0]['out'][0]['name']] and len(calls[0]['args'])==len(f['params'])==arity[calls[0]['attrs']['function']] and set(calls[0]['args'])<={x['name'] for x in f['params']}
    return core,wire
def fixtures():
    from tools.qualify_hia_program import function,block,operation,ret
    p=[('a','u64'),('b','u64'),('c','u64')];m=(1<<64)-1
    def wrap(name,target,args):return function(name,p,['u64'],[],[block('entry',p,[operation('call',args,[('r','u64')],function=target)],ret('r'))])
    def leaf(name,op1,op2):return function(name,p,['u64'],[],[block('entry',p,[operation(op1,['a','b'],[('v','u64')]),operation(op2,['v','c'],[('r','u64')])],ret('r'))])
    r1=wrap('hia_tail_swap','tail_sub',['b','a','b']);l1=leaf('tail_sub','int.mul.wrap','int.sub.wrap')
    r2=wrap('hia_tail_chain','tail_mid',['c','b','a']);l2=leaf('tail_sum','int.add.wrap','int.mul.wrap');mid=wrap('tail_mid','tail_sum',['b','a','c'])
    def row(root,fs,oracle):
        name=root['name'];doc={'schema':'hepta.hia.program.v8','module':name+'_core','functions':fs,'exports':[name]};vals=(0,1,2,255,1<<63,m);cases=[{'arguments':[a,b,c],'expected':oracle(a,b,c)&m} for a,b,c in itertools.product(vals,repeat=3)];return {'name':name,'type':'u64','document':doc,'cases':cases}
    return [row(r1,[r1,l1],lambda a,b,c:a*b-b),row(r2,[r2,l2,mid],lambda a,b,c:(b+c)*a)]

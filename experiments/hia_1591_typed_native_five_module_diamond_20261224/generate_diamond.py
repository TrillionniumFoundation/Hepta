"""Deterministic pure u8 five-module diamond, independent modular arithmetic oracle."""
import json,hashlib,sys,copy
from pathlib import Path
from hepta.hia_program import verify_program,execute_program
from hepta.hia_core_module_graph_image import WORKSPACE_SCHEMA
MASK=255;ROUNDS=32;LEAVES=20;ROUTES=24
def sha(b):return hashlib.sha256(b).hexdigest()
def wire(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def v(n):return {'name':n,'type':'u8'}
def op(k,args,n,attrs=None):return {'op':k,'args':args,'out':[v(n)],'attrs':attrs or {}}
def fn(n,arity,ops,answer):
 params=[v('p'+str(i)) for i in range(arity)]
 return {'name':n,'params':params,'returns':['u8'],'effects':[],'entry':'b0','blocks':[{'id':'b0','params':params,'ops':ops,'term':{'op':'ret','values':[answer]}}]}
def name(prefix,i):return f'{prefix}{i:02}'
def k(m,f,j):return ((m*53+f*29+j*17)*2+1)&MASK
def oracle_steps(m,f,args,initial):
 r=initial
 for j in range(ROUNDS):
  c=k(m,f,j);r=(((r*c+args[j%len(args)])&MASK)^c)&MASK
 return r
def ops_steps(m,f,arity,initial):
 prev=initial;ops=[]
 for j in range(ROUNDS):
  a=f'k{j}';b=f'mul{j}';c=f'add{j}';d=f'xor{j}'
  ops.extend([op('const',[],a,{'value':k(m,f,j)}),op('int.mul.wrap',[prev,a],b),op('int.add.wrap',[b,f'p{j%arity}'],c),op('bit.xor',[c,a],d)]);prev=d
 return ops,prev
def leaf_value(m,f,args):return oracle_steps(m,f,args,args[0])
def tweak_value(m,initial):return (initial ^ ((m*37+19)&MASK))
def route_value(m,f,args):
 a=leaf_value(3,f%LEAVES,[args[0]])
 b=leaf_value(4,(f*5+3)%LEAVES,[args[-1],args[0]])
 return oracle_steps(m,f,args,tweak_value(m,(a+b)&MASK))
def module(n,funcs,exports,imports):
 return {'core':{'schema':'hepta.hia.program.v8','module':n,'functions':funcs},'exports':exports,'imports':imports}
def leaf(n,m,arity):
 fs=[]
 for f in range(LEAVES):
  ops,end=ops_steps(m,f,arity,'p0');fs.append(fn(name('mix',f),arity,ops,end))
 return module(n,fs,[f['name'] for f in fs],[])
def mid(n,m,arity):
 fs=[fn('tweak',1,[op('const',[],'c',{'value':(m*37+19)&MASK}),op('bit.xor',['p0','c'],'t')],'t')];imports={}
 for f in range(ROUTES):
  x=name('mix',f%LEAVES);y=name('mix',(f*5+3)%LEAVES);ax='x_'+x;ay='y_'+y
  imports[ax]={'alias':ax,'module':'leaf_x','symbol':x};imports[ay]={'alias':ay,'module':'leaf_y','symbol':y}
  prefix=[op('call',['p0'],'vx',{'function':ax}),op('call',[f'p{arity-1}','p0'],'vy',{'function':ay}),op('int.add.wrap',['vx','vy'],'combined'),op('call',['combined'],'initial',{'function':'tweak'})]
  ops,end=ops_steps(m,f,arity,'initial');fs.append(fn(name('route',f),arity,prefix+ops,end))
 return module(n,fs,[name('route',i) for i in range(ROUTES)],list(imports.values()))
def root():
 ops=[op('const',[],'r0',{'value':0})];imports={};rows=[];prev='r0'
 def check(qual,m,f,symbol,arity,j):
  nonlocal prev
  i=len(rows);args=[(m*41+f*17+t*83+j*101+9)&MASK for t in range(arity)];alias=qual+'_'+symbol
  imports[alias]={'alias':alias,'module':qual,'symbol':symbol}
  cs=[]
  for t,a in enumerate(args):
   nm=f'a{i}_{t}';ops.append(op('const',[],nm,{'value':a}));cs.append(nm)
  expected=route_value(m,f,args) if qual.startswith('mid_') else leaf_value(m,f,args)
  ops.extend([op('call',cs,f'v{i}',{'function':alias}),op('const',[],f'e{i}',{'value':expected}),op('bit.xor',[f'v{i}',f'e{i}'],f'd{i}'),op('bit.or',[prev,f'd{i}'],f'r{i+1}')]);prev=f'r{i+1}'
  rows.append({'module':qual,'symbol':symbol,'arguments':args,'expected':expected,'case':j})
 for m,qual,arity in ((1,'mid_a',2),(2,'mid_b',3)):
  for f in range(ROUTES):
   for j in (0,1):check(qual,m,f,name('route',f),arity,j)
 for m,qual,arity in ((3,'leaf_x',1),(4,'leaf_y',2)):
  for f in (0,7,13,19):check(qual,m,f,name('mix',f),arity,2)
 return module('app',[fn('check_all',0,ops,prev)],['check_all'],list(imports.values())),rows
def flatten(modules):
 result=[]
 for m in modules:
  namespace=m['core']['module'];mapping={f['name']:namespace+'__'+f['name'] for f in m['core']['functions']}
  mapping.update({i['alias']:i['module']+'__'+i['symbol'] for i in m['imports']})
  for f in m['core']['functions']:
   a=copy.deepcopy(f);a['name']=mapping[f['name']]
   for b in a['blocks']:
    for z in b['ops']:
     if z['op']=='call':z['attrs']['function']=mapping[z['attrs']['function']]
   result.append(a)
 return {'schema':'hepta.hia.program.v8','module':'diamond_flat_reference','functions':result,'exports':['app__check_all']}
def main():
 out=Path(sys.argv[1]);out.mkdir()
 app,rows=root();mods=[app,mid('mid_a',1,2),mid('mid_b',2,3),leaf('leaf_x',3,1),leaf('leaf_y',4,2)]
 workspace={'schema':WORKSPACE_SCHEMA,'entry':'app','modules':mods};raw=wire(workspace);(out/'workspace.json').write_bytes(raw)
 core=verify_program(flatten(mods));r=execute_program(core,'app__check_all',[]);assert r['status']=='returned' and r['result']==0
 info=[]
 for m in mods:
  fs=m['core']['functions'];edges=[z['attrs']['function'] for f in fs for b in f['blocks'] for z in b['ops'] if z['op']=='call'];imp={i['alias']:i['module'] for i in m['imports']};counts={d:sum(1 for e in edges if imp.get(e)==d) for d in sorted(set(imp.values()))};ops=sum(len(b['ops']) for f in fs for b in f['blocks'])
  info.append({'name':m['core']['module'],'functions':len(fs),'operations':ops,'exports':len(m['exports']),'declared_imports':len(m['imports']),'expected_external_call_sites_by_module':counts,'local_call_sites':sum(e not in imp for e in edges)})
 assert all(z['operations']<8192 for z in info) and sum(z['operations'] for z in info)>8192
 fixture={'workspace_sha256':sha(raw),'workspace_bytes':len(raw),'module_infos':info,'total_functions':sum(z['functions'] for z in info),'total_operations':sum(z['operations'] for z in info),'actual_expected_external_call_sites':sum(sum(z['expected_external_call_sites_by_module'].values()) for z in info),'fixed_root_oracle_rows':rows,'host_flattened_core_sha256':core.sha256,'host_vm_result':0,'all_full_u8_values':True}
 (out/'fixture.json').write_bytes(wire(fixture))
if __name__=='__main__':main()

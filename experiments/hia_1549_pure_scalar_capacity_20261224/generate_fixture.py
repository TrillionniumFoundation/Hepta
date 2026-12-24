"""Generate three disjoint pure scalar modules; same function bodies in all views."""
import json,hashlib,sys
from pathlib import Path
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program import verify_program,execute_program
from hepta.hia_core_module_graph_image import WORKSPACE_SCHEMA
M=3;F=24;ROUNDS=32;MASK=255
def sha(b):return hashlib.sha256(b).hexdigest()
def wire(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def names(m):return [f'm{m}_f{f:02}' for f in range(F)]
def arguments(m):return [f'p{i}' for i in range(m+1)]
def kvalue(m,f,j):return ((m*53+f*29+j*17)*2+1)&MASK
def oracle(m,f,args):
 r=args[0]
 for j in range(ROUNDS):
  k=kvalue(m,f,j)
  r=(((r*k+args[j%len(args)])&MASK)^k)&MASK
 return r
def body(m,f):
 name=names(m)[f];p=arguments(m);params=','.join(x+':u8' for x in p)
 rows=[f'fn {name}({params}) -> (u8) effects() entry(b0)',f'block b0({params})'];prev=p[0]
 for j in range(ROUNDS):
  q=f'k{j}';u=f'mul{j}';v=f'add{j}';w=f'xor{j}';k=kvalue(m,f,j)
  rows.extend([f'  {q}:u8 = const() {{"value":{k}}}',f'  {u}:u8 = int.mul.wrap({prev},{q})',f'  {v}:u8 = int.add.wrap({u},{p[j%len(p)]})',f'  {w}:u8 = bit.xor({v},{q})']);prev=w
 rows+=['  ret('+prev+')','end'];return '\n'.join(rows)+'\n'
def source(name,exports,body):return ('hia-asm.v1 hepta.hia.program.v8 '+name+'\nexports('+','.join(exports)+')\n'+body).encode()
def val(n):return {'name':n,'type':'u8'}
def op(k,args,n,attrs=None):return {'op':k,'args':args,'out':[val(n)],'attrs':attrs or {}}
def root_body():
 ops=[op('const',[],'r0',{'value':0})];rows=[];prev='r0';imports=[]
 for m in range(M):
  for f,name in enumerate(names(m)):
   i=m*F+f;args=[(m*41+f*17+t*83+9)&255 for t in range(m+1)];cs=[]
   for t,a in enumerate(args):
    v=f'a{i}_{t}';ops.append(op('const',[],v,{'value':a}));cs.append(v)
   alias=name if m==0 else f'use_{name}'
   if m:imports.append({'alias':alias,'module':f'mod{m}','symbol':name})
   ops+= [op('call',cs,f'v{i}',{'function':alias}),op('const',[],f'e{i}',{'value':oracle(m,f,args)}),op('bit.xor',[f'v{i}',f'e{i}'],f'd{i}'),op('bit.or',[prev,f'd{i}'],f'r{i+1}')]
   prev=f'r{i+1}';rows.append({'module':m,'function':f,'symbol':name,'arguments':args,'expected':oracle(m,f,args)})
 fn={'name':'check_all','params':[],'returns':['u8'],'effects':[],'entry':'b0','blocks':[{'id':'b0','params':[],'ops':ops,'term':{'op':'ret','values':[prev]}}]}
 return fn,imports,rows
def main():
 d=Path(sys.argv[1]);d.mkdir();modules=[];bodies=[];infos=[]
 for m in range(M):
  joined=''.join(body(m,f) for f in range(F));bodies.append(joined);raw=source(f'mod{m}',names(m),joined);(d/(f'mod{m}.hepta')).write_bytes(raw);c=assemble_program(raw);doc=c.as_dict();doc.pop('exports',None)
  modules.append({'core':doc,'exports':names(m),'imports':[]})
  infos.append({'name':f'mod{m}','source_sha256':sha(raw),'source_bytes':len(raw),'core_sha256':c.sha256,'functions':F,'operations':sum(len(b['ops']) for f in doc['functions'] for b in f['blocks']),'arity':m+1})
 # Monolithic exact same 72 bodies, no root added, so only aggregate operation count changes.
 combined=source('all_modules',[n for m in range(M) for n in names(m)],''.join(bodies));(d/'combined.hepta').write_bytes(combined);host=assemble_program(combined)
 assert {f['name']:f for f in host.as_dict()['functions']}=={f['name']:f for m in modules for f in m['core']['functions']}
 assert sum(i['operations'] for i in infos)==9216
 # Boundary at precisely 8192 vs 8320 ops, same syntax and no extra functions/blocks cap.
 for count in (64,65):
  rs=[(m,f) for m in range(M) for f in range(F)][:count];raw=source('capacity'+str(count),[names(m)[f] for m,f in rs],''.join(body(m,f) for m,f in rs));c=assemble_program(raw)
  (d/('capacity'+str(count)+'.hepta')).write_bytes(raw)
  infos.append({'name':'capacity'+str(count),'source_sha256':sha(raw),'source_bytes':len(raw),'core_sha256':c.sha256,'functions':count,'operations':count*128})
 root,imports,rows=root_body();modules[0]['core']['functions'].append(root);modules[0]['exports'].append('check_all');modules[0]['imports']=imports
 workspace={'schema':WORKSPACE_SCHEMA,'entry':'mod0','modules':modules};w=wire(workspace);(d/'workspace.json').write_bytes(w)
 # Host canonical monolith root uses exact same functions but resolved direct names.
 resolved=json.loads(wire(root))
 for z in resolved['blocks'][0]['ops']:
  if z['op']=='call':z['attrs']['function']=z['attrs']['function'].removeprefix('use_')
 hd=host.as_dict();hd['functions'].append(resolved);hd['exports'].append('check_all')
 oracle_core=verify_program(hd);assert execute_program(oracle_core,'check_all',[])['result']==0
 (d/'fixture.json').write_bytes(wire({'modules':infos,'combined':{'source_sha256':sha(combined),'source_bytes':len(combined),'core_sha256':host.sha256,'functions':72,'operations':9216},'workspace_sha256':sha(w),'workspace_bytes':len(w),'workspace_total_operations':9216+len(root['blocks'][0]['ops']),'cross_module_fixed_oracle_rows':rows,'host_vm_aggregate_result':0,'host_vm_core_sha256':oracle_core.sha256,'not_host_codegen':True}))
if __name__=='__main__':main()

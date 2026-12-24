"""Exact 1024 modules/functions/exports in one closed pure u64 graph."""
V='u64'
def workspace():
 from tests.test_hia_program import b,c,f,i,m,ret
 from hepta.hia_core_module_graph_native import WORKSPACE_SCHEMA
 def fn(name,ops):
  return f(name,[('a',V)],[V],[],[b('entry',[('a',V)],ops,ret('r'))])
 def call(alias,out):return i('call',['a'],[(out,V)],function=alias)
 def add(out,x,y):return i('int.add.wrap',[x,y],[(out,V)])
 def sub(out,x,y):return i('int.sub.wrap',[x,y],[(out,V)])
 def module(name,function,imports):
  core=m(function);core['module']=name;core['schema']='hepta.hia.program.v8'
  return {'core':core,'exports':[function['name']],'imports':[{'alias':a,'module':n,'symbol':s} for a,n,s in imports]}
 node=lambda n:f'node{n:04}'
 modules=[module('app',fn('work',[call('root','x'),call('branch','y'),sub('r','x','y')]),[('root',node(1),'step'),('branch',node(3),'step')])]
 for n in range(1,1024):
  imports=[]
  if n>=512:ops=[c('k',V,13*n+19),add('r','a','k')]
  else:
   imports=[('left',node(n*2),'step'),('right',node(n*2+1),'step')]
   ops=[call('left','x'),call('right','y'),add('s' if n<=127 else 'r','x','y')]
   if n<=127:
    imports.append(('extra1',node(1023),'step'));ops.extend([call('extra1','z1'),add('s2' if n<=31 else 'r','s','z1')])
   if n<=31:
    imports.append(('extra2',node(1022),'step'));ops.extend([call('extra2','z2'),add('s3' if n<=7 else 'r','s2','z2')])
   if n<=7:
    imports.append(('extra3',node(1021),'step'));ops.extend([call('extra3','z3'),add('s4' if n==1 else 'r','s3','z3')])
   if n==1:
    imports.append(('extra4',node(1020),'step'));ops.extend([call('extra4','z4'),add('r','s4','z4')])
  modules.append(module(node(n),fn('step',ops),imports))
 return {'schema':WORKSPACE_SCHEMA,'entry':'app','modules':modules}

"""512 modules with a distinct two-tree/one-function-per-node pure DAG."""
U='u32';V='u64'
def workspace():
 from tests.test_hia_program import b,c,f,i,m,ret
 from hepta.hia_core_module_graph_native import WORKSPACE_SCHEMA
 def fn(name,params,typ,ops,result='r'):
  return f(name,params,[typ],[],[b('entry',params,ops,ret(result))])
 def call(alias,out,typ,*args):return i('call',list(args),[(out,typ)],function=alias)
 def add(out,x,y,typ):return i('int.add.wrap',[x,y],[(out,typ)])
 def sub(out,x,y,typ):return i('int.sub.wrap',[x,y],[(out,typ)])
 def cast(out,x,typ):return i('int.cast',[x],[(out,typ)],mode='wrap')
 def module(name,functions,exports,imports):
  core=m(*functions);core['module']=name;core['schema']='hepta.hia.program.v8'
  return {'core':core,'exports':exports,'imports':[{'alias':a,'module':n,'symbol':s} for a,n,s in imports]}
 p=lambda t:[('a',t)]
 pp=lambda t:[('a',t),('b',t)]
 nodes=lambda bits,n:f'tree{bits}_{n:03}'
 modules=[
  module('app',[
   fn('work32',p(U),U,[call('root32','r',U,'a')]),
   fn('work64',p(V),V,[call('root64','r',V,'a')]),
   fn('mix',[('a',U),('b',V)],V,[call('join','r',V,'a','b')]),
   fn('narrow',p(V),U,[call('root64','big',V,'a'),cast('r','big',U)]),
   fn('cross32',pp(U),U,[call('root32','x',U,'a'),call('sub32','y',U,'b'),sub('r','x','y',U)]),
   fn('cross64',pp(V),V,[call('root64','x',V,'a'),call('sub64','y',V,'b'),add('r','x','y',V)])],
   ['work32','work64','mix','narrow','cross32','cross64'],
   [('root32',nodes(32,1),'step'),('root64',nodes(64,1),'step'),('join','join','mix'),('sub32',nodes(32,2),'step'),('sub64',nodes(64,3),'step')]),
  module('join',[fn('mix',[('a',U),('b',V)],V,[call('small','x',U,'a'),cast('wide','x',V),call('big','y',V,'b'),add('r','wide','y',V)])],['mix'],
   [('small',nodes(32,1),'step'),('big',nodes(64,1),'step')])]
 for bits,typ,early1,early2,shared1,shared2,slope,offset in ((32,U,63,7,255,254,6,5),(64,V,31,15,253,252,11,17)):
  for n in range(1,256):
   imports=[]
   if n>=128:ops=[c('k',typ,slope*n+offset),add('r','a','k',typ)]
   else:
    imports.extend([('left',nodes(bits,n*2),'step'),('right',nodes(bits,n*2+1),'step')])
    ops=[call('left','x',typ,'a'),call('right','y',typ,'a'),add('s' if n<=early1 else 'r','x','y',typ)]
    if n<=early1:
     imports.append(('shared',nodes(bits,shared1),'step'));ops.extend([call('shared','z',typ,'a'),add('s2' if n<=early2 else 'r','s','z',typ)])
    if n<=early2:
     imports.append(('second',nodes(bits,shared2),'step'));ops.extend([call('second','z2',typ,'a'),add('r','s2','z2',typ)])
   modules.append(module(nodes(bits,n),[fn('step',p(typ),typ,ops)],['step'],imports))
 return {'schema':WORKSPACE_SCHEMA,'entry':'app','modules':modules}

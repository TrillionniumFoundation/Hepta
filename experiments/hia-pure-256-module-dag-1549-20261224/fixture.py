"""256 modules: consumer plus 255 forward-declared tree nodes with shared leaf."""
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
 nodes=lambda n:f'node{n:03}'
 modules=[
  module('app',[
   fn('work32',p(U),U,[call('root32','r',U,'a')]),
   fn('work64',p(V),V,[call('root64','r',V,'a')]),
   fn('mix',[('a',U),('b',V)],V,[call('root32','small',U,'a'),cast('wide','small',V),call('root64','big',V,'b'),add('r','wide','big',V)]),
   fn('narrow',p(V),U,[call('root64','big',V,'a'),cast('r','big',U)]),
   fn('cross32',pp(U),U,[call('root32','x',U,'a'),call('sub32','y',U,'b'),sub('r','x','y',U)]),
   fn('cross64',pp(V),V,[call('root64','x',V,'a'),call('sub64','y',V,'b'),add('r','x','y',V)])],
   ['work32','work64','mix','narrow','cross32','cross64'],[('root32',nodes(1),'step32'),('root64',nodes(1),'step64'),('sub32',nodes(2),'step32'),('sub64',nodes(3),'step64')])]
 for n in range(1,256):
  functions=[];imports=[]
  for typ,bits,constant in ((U,'32',4*n+3),(V,'64',9*n+13)):
   if n>=128:ops=[c('k',typ,constant),add('r','a','k',typ)]
   else:
    imports.extend([('left'+bits,nodes(n*2),'step'+bits),('right'+bits,nodes(n*2+1),'step'+bits)])
    ops=[call('left'+bits,'x',typ,'a'),call('right'+bits,'y',typ,'a'),add('s' if n<=63 else 'r','x','y',typ)]
    if n<=63:
     imports.append(('shared'+bits,nodes(255),'step'+bits));ops.extend([call('shared'+bits,'z',typ,'a'),add('s2' if n<=15 else 'r','s','z',typ)])
    if n<=15:
     imports.append(('second'+bits,nodes(254),'step'+bits));ops.extend([call('second'+bits,'z2',typ,'a'),add('s3' if n<=7 else 'r','s2','z2',typ)])
    if n<=7:
     imports.append(('third'+bits,nodes(253),'step'+bits));ops.extend([call('third'+bits,'z3',typ,'a'),add('s4' if n<=3 else 'r','s3','z3',typ)])
    if n<=3:
     imports.append(('fourth'+bits,nodes(252),'step'+bits));ops.extend([call('fourth'+bits,'z4',typ,'a'),add('r','s4','z4',typ)])
   functions.append(fn('step'+bits,p(typ),typ,ops))
  modules.append(module(nodes(n),functions,['step32','step64'],imports))
 return {'schema':WORKSPACE_SCHEMA,'entry':'app','modules':modules}

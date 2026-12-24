"""One explicit 16-module pure numeric DAG in the original graph schema."""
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
 mix=[('a',U),('b',V)]
 def chain(prefix,t,constant):
  top=prefix+'_top';left=prefix+'_mid_a';right=prefix+'_mid_b';leaf1=prefix+'_leaf_a';leaf2=prefix+'_leaf_b'
  return [
   module(top,[fn('step',p(t),t,[call('left','x',t,'a'),call('right','y',t,'a'),add('r','x','y',t)]),
               fn('pair',pp(t),t,[call('left','x',t,'a'),call('right','y',t,'b'),sub('r','x','y',t)])],['step','pair'],[('left',left,'step'),('right',right,'step')]),
   module(left,[fn('step',p(t),t,[call('incr','x',t,'a'),call('combine','y',t,'a','a'),add('r','x','y',t)])],['step'],[('incr',leaf1,'step'),('combine',leaf2,'combine')]),
   module(right,[fn('step',p(t),t,[call('incr','x',t,'a'),call('combine','r',t,'a','x')])],['step'],[('incr',leaf1,'step'),('combine',leaf2,'combine')]),
   module(leaf1,[fn('step',p(t),t,[c('k',t,constant),add('r','a','k',t)])],['step'],[]),
   module(leaf2,[fn('combine',pp(t),t,[add('r','a','b',t)])],['combine'],[])]
 modules=[
  module('app',[
   fn('work32',p(U),U,[call('u32step','r',U,'a')]),
   fn('work64',p(V),V,[call('u64step','r',V,'a')]),
   fn('mix',mix,V,[call('mixedwide','r',V,'a','b')]),
   fn('narrow',p(V),U,[call('mixednarrow','r',U,'a')]),
   fn('pair32',pp(U),U,[call('u32pair','r',U,'a','b')]),
   fn('pair64',pp(V),V,[call('u64pair','r',V,'a','b')])],['work32','work64','mix','narrow','pair32','pair64'],
   [('u32step','u32_top','step'),('u64step','u64_top','step'),('mixedwide','mixed_top','wide'),('mixednarrow','mixed_top','narrow'),('u32pair','u32_top','pair'),('u64pair','u64_top','pair')])]
 modules.extend(chain('u32',U,3));modules.extend(chain('u64',V,7))
 modules.extend([
  module('mixed_top',[fn('wide',mix,V,[call('leftwide','x',V,'a','b'),call('rightwide','y',V,'a','b'),add('r','x','y',V)]),
                      fn('narrow',p(V),U,[call('leftnarrow','x',U,'a'),call('rightnarrow','y',U,'a'),add('r','x','y',U)])],['wide','narrow'],
          [('leftwide','mixed_mid_a','wide'),('rightwide','mixed_mid_b','wide'),('leftnarrow','mixed_mid_a','narrow'),('rightnarrow','mixed_mid_b','narrow')]),
  module('mixed_mid_a',[fn('wide',mix,V,[call('smallstep','small',U,'a'),call('lift','x',V,'small'),call('bigstep','y',V,'b'),add('r','x','y',V)]),
                        fn('narrow',p(V),U,[call('bigstep','x',V,'a'),call('low','r',U,'x')])],['wide','narrow'],
          [('smallstep','u32_top','step'),('lift','mixed_leaf_a','lift'),('bigstep','u64_top','step'),('low','mixed_leaf_b','low')]),
  module('mixed_mid_b',[fn('wide',mix,V,[call('low','small',U,'b'),call('smallpair','v',U,'a','small'),call('lift','x',V,'v'),call('bigpair','y',V,'b','b'),add('r','x','y',V)]),
                        fn('narrow',p(V),U,[call('low','small',U,'a'),call('smallstep','x',U,'small'),add('r','small','x',U)])],['wide','narrow'],
          [('low','mixed_leaf_b','low'),('smallpair','u32_top','pair'),('lift','mixed_leaf_a','lift'),('bigpair','u64_top','pair'),('smallstep','u32_top','step')]),
  module('mixed_leaf_a',[fn('lift',p(U),V,[cast('r','a',V)])],['lift'],[]),
  module('mixed_leaf_b',[fn('low',p(V),U,[cast('r','a',U)])],['low'],[])])
 return {'schema':WORKSPACE_SCHEMA,'entry':'app','modules':modules}

"""Closed author graph controls: chain, cycles, resource/entry and parallel edges."""
if not __debug__:raise SystemExit('qualification requires active assertions')
from copy import deepcopy

def p(n,t='u64'):return {'name':n,'type':t}
def b(n,params,term,ops=()):return {'id':n,'params':params,'ops':list(ops),'term':term}
def jump(target,args):return {'op':'jump','target':target,'args':args}
def branch(c,yes,no):return {'op':'branch','cond':c,'then':{'target':yes[0],'args':yes[1]},'else':{'target':no[0],'args':no[1]}}
def ret(a):return {'op':'ret','values':[a]}
def fn(name,blocks,entry='start',returns='u64',effects=()):
 first=next(b for b in blocks if b['id']==entry)
 return {'name':name,'params':deepcopy(first['params']),'returns':[returns],'effects':list(effects),'entry':entry,'blocks':blocks}
def controls():
 fs=[]
 fs.append(fn('parallel_branch',[
  b('start',[p('c','bool'),p('x'),p('y')],branch('c',('edge',['x','y']),('edge',['y','x']))),
  b('edge',[p('a'),p('b')],jump('again',['b','a','b'])),
  b('again',[p('u'),p('v'),p('w')],jump('finish',['u','v','w'])),
  b('finish',[p('a0'),p('a1'),p('a2')],ret('total'),[
       {'op':'int.add.wrap','args':['a0','a1'],'out':[p('sum')],'attrs':{}},
       {'op':'int.add.wrap','args':['sum','a2'],'out':[p('total')],'attrs':{}}])]))
 fs.append(fn('cycle',[
  b('start',[p('x')],jump('left',['x'])),b('left',[p('a')],jump('right',['a'])),b('right',[p('b')],jump('left',['b']))]))
 fs.append(fn('self_loop',[
  b('start',[p('x')],jump('loop',['x'])),b('loop',[p('a')],jump('loop',['a']))]))
 fs.append(fn('entry_preserved',[b('start',[p('x')],jump('finish',['x'])),b('finish',[p('v')],ret('v'))]))
 fs.append(fn('nonfirst_entry',[
  b('finish',[p('z')],ret('z')),b('mid',[p('a')],jump('finish',['a'])),b('start',[p('x')],jump('mid',['x']))]))
 fs.append(fn('resource',[
  b('start',[p('r','readbuf'),p('i','usize')],jump('reader',['r','i'])),
  b('reader',[p('s','readbuf'),p('j','usize')],jump('finish',['s','j'])),
  b('finish',[p('t','readbuf'),p('k','usize')],ret('v'),[{'op':'buffer.load','args':['t','k'],'out':[p('v','u8')],'attrs':{}}])],returns='u8',effects=('read','trap')))
 fs.append(fn('checked_effect_retained',[
  b('start',[p('x'),p('y')],jump('effect',['x','y'])),
  b('effect',[p('a'),p('b')],jump('mid',['quotient']),[{'op':'int.div.checked','args':['a','b'],'out':[p('quotient')],'attrs':{}}]),
  b('mid',[p('q')],jump('finish',['q'])),b('finish',[p('v')],ret('v'))],effects=('trap',)))
 # Max block count; reverse array order is deliberate to test original ordinal selection.
 bs=[b('start',[p('v0')],jump('b1',['v0']))]
 for i in range(1,255):bs.append(b('b'+str(i),[p('v'+str(i))],jump('b'+str(i+1),['v'+str(i)])))
 bs.append(b('b255',[p('v255')],ret('v255')))
 fs.append(fn('max_chain',[bs[0],*reversed(bs[1:])]))
 # Maximum branch edge count, no forwarding candidates: preserve branch order and cycles.
 bs=[]
 for i in range(256):
  target='b'+str(min(i+1,255));n='b'+str(i);c='c'+str(i)
  bs.append(b(n,[p(c,'bool')],branch(c,(target,[c]),(target if i==0 else n,[c]))))
 fs.append(fn('max_branch_edges',bs,entry='b0'))
 # Exact 16-parameter parallel permutation and duplicate arguments; all used at terminal.
 start=[p('x'+str(i)) for i in range(16)];mid=[p('m'+str(i)) for i in range(16)];end=[p('z'+str(i)) for i in range(16)]
 ops=[];v='z0'
 for i in range(1,16):
  n='t'+str(i);ops.append({'op':'int.add.wrap','args':[v,'z'+str(i)],'out':[p(n)],'attrs':{}});v=n
 fs.append(fn('max_params',[b('start',start,jump('mid',[x['name'] for x in start])),b('mid',mid,jump('finish',['m'+str((i*5)%16) for i in range(16)])),b('finish',end,ret(v),ops)]))
 return {'schema':'hepta.hia.program.v8','module':'native_author_forward_controls','functions':fs}

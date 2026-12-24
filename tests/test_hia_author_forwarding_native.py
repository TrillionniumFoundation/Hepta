"""Closed author graph controls: chain, cycles, resource/entry and parallel edges."""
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

from pathlib import Path
import struct,tempfile,unittest
from unittest.mock import patch
from hepta import hia_author_forwarding_native as native
from hepta.hia_author_forwarding_frame import frame,apply,MAGIC
from hepta.hia_program import verify_program
from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_selfhost as author
from tools.generate_hia_author_forwarding import generate
ROOT=Path(__file__).resolve().parents[1]
class AuthorForwardingSourceTests(unittest.TestCase):
 def test_package_source_reproducible(self):
  with tempfile.TemporaryDirectory() as d:
   out=Path(d)/'forward.hepta';r=generate(ROOT,out)
   self.assertEqual(out.read_bytes(),native.SOURCE.read_bytes());self.assertEqual(r['source_sha256'],native.SOURCE_SHA256);self.assertEqual(r['core_sha256'],native.CORE_SHA256);self.assertLessEqual(r['max_block_params'],16)
 def test_default_never_selects_forwarding(self):
  with patch.object(native,'forward_authoring_cfg_native',side_effect=AssertionError('ordinary selected native')):
   fixture=controls();result=author.compact_authoring_cfg(fixture);verify_program(result)
   doc,_=author.document();self.assertEqual(render_assembly(doc).encode(),(ROOT/'examples/hia_bootstrap/selfhost.hepta').read_bytes())
 def test_structural_guards(self):
  f=controls()['functions'][0];packet,names,rows,er=frame(f);n=len(rows);e=len(er)
  # Neutral keep plan structurally preserves all blocks/edges. Injected plan, not a native observation.
  x=struct.pack('<4Q',MAGIC,n,e,0)+struct.pack('<'+'Q'*n,*([1]*n))+b''.join(struct.pack('<19Q',*v) for v in er)
  self.assertEqual(apply(f,names,rows,er,x),(f,0))
  for at,v in [(0,0),(8,999),(32,0),(32+8*n,999),(32+8*n+8,n)]:
   q=bytearray(x);struct.pack_into('<Q',q,at,v)
   with self.assertRaises(ValueError):apply(f,names,rows,er,bytes(q))
  with self.assertRaises(ValueError):apply(f,names,rows,er,x[:-1])
  with self.assertRaises(ValueError):frame({'blocks':[{}]*257})
 def test_invalid_core_and_pin_refuse_before_mapping(self):
  fixture=controls();bad=deepcopy(fixture);f=next(f for f in bad['functions'] if f['name']=='entry_preserved');f['blocks'][0]['term']['target']='start'
  with patch.object(native,'NativeHiaJsonImage',side_effect=AssertionError('invalid admission reached mapping')):
   for doc in (bad,fixture):
    with self.assertRaises(ValueError):native.forward_authoring_cfg_native(doc,manifest='absent',manifest_sha256='x'*64)
if __name__=='__main__':unittest.main()

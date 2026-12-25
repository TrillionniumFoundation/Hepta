"""Cache key controls only for synthetic explicit Builder calls, not executable Core."""
import ast

def builder_node():return ast.parse('def synthetic(x:u64,y:u64,c:bool,r:readbuf,w:mutbuf)->u64:\n    return x\n').body[0]
def controls(b):
 x,y,c,r,w=b.params
 # c key preserves distinct Python value type, even when numerically equal.
 for t in ('u64','bool','i64'):
  for v in (1,True,1,True,0,False,0,False,-1,-1):b.c(v,t)
 # Direct const op is not c's memo namespace.
 b.op('const',[],'u64',value=1);b.op('const',[],'u64',value=1)
 for op,args,t in [('int.add.wrap',[x,y],'u64'),('int.add.wrap',[y,x],'u64'),('int.sub.wrap',[x,y],'u64'),('int.mul.wrap',[x,y],'u64'),('bit.and',[x,y],'u64'),('bit.or',[x,y],'u64'),('bit.xor',[x,y],'u64'),('bit.not',[x],'u64'),('bool.and',[c,c],'bool'),('bool.or',[c,c],'bool'),('bool.not',[c],'bool'),('compare.eq',[x,y],'bool'),('compare.ne',[x,y],'bool'),('compare.lt',[x,y],'bool'),('compare.le',[x,y],'bool'),('compare.gt',[x,y],'bool'),('compare.ge',[x,y],'bool'),('select',[c,x,y],'u64')]:
  b.op(op,args,t);b.op(op,args,t)
 # Required cast mode; checked/effect/trap/read/call/resource never reuse.
 for mode in ('wrap','checked','wrap','checked'):b.op('int.cast',[x],'u32',mode=mode)
 idx=b.c(0,'usize');val=b.c(1,'u8')
 for op,args,t,kw in [('int.add.checked',[x,y],'u64',{}),('int.shl.checked',[x,y],'u64',{}),('int.div.checked',[x,y],'u64',{}),('buffer.load',[r,idx],'u8',{}),('buffer.len',[r],'usize',{}),('buffer.store',[w,idx,val],None,{}),('call',[x],'u64',{'function':'f1'}),('int.add.wrap',[x,y],'readbuf',{})]:
  b.op(op,args,t,**kw);b.op(op,args,t,**kw)
 # Key-only probes with arbitrary attrs/mismatched Core types are never executed
 # and not presented as valid Core. Original Python cache key equality oracle.
 b.op('int.add.wrap',[x,y],'u64',function='f1',value=1)
 b.op('int.add.wrap',[x,y],'u64',value=True,function='f1')
 b.op('int.add.wrap',[x,y],'u64',value=2,function='f1')
 b.op('int.add.wrap',[x,y],'u64',value=2,function='f2')
 b.op('int.add.wrap',[x,y],'u32');b.op('int.add.wrap',[x,y],'u32')
 first=b.block;ret=b.op('int.add.wrap',[x,y],'u64');b.block,_=b.fresh(b.env)
 # Same raw operand identities deliberately relay two block scopes in this key-only test.
 cross=b.op('int.add.wrap',[x,y],'u64');assert cross!=ret
 b.block=first;assert b.op('int.add.wrap',[x,y],'u64')==ret

from pathlib import Path
import tempfile,unittest
from unittest.mock import patch
from hepta import hia_author_cache_native as native
from hepta.hia_author_cache_frame import Relay
from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_selfhost as author
from tools.generate_hia_author_cache import generate
ROOT=Path(__file__).resolve().parents[1]
class AuthorCacheSourceTests(unittest.TestCase):
 def test_reproducible(self):
  with tempfile.TemporaryDirectory() as d:
   out=Path(d)/'cache.hepta';r=generate(ROOT,out);self.assertEqual(out.read_bytes(),native.SOURCE.read_bytes());self.assertEqual(r['source_sha256'],native.SOURCE_SHA256);self.assertEqual(r['core_sha256'],native.CORE_SHA256);self.assertLessEqual(r['max_block_params'],16)
 def test_default_never_selects_cache(self):
  with patch.object(native,'AuthorMemoImage',side_effect=AssertionError('ordinary selected cache')):
   doc,_=author.document();self.assertEqual(render_assembly(doc).encode(),(ROOT/'examples/hia_bootstrap/selfhost.hepta').read_bytes())
 def test_neutral_raw_history_and_bounds(self):
  relay=Relay();row=relay.event('b0','int.add.wrap',[('v0','u64'),('v1','u64')],'u64',{});self.assertEqual(len(row),336);self.assertEqual(len(relay.packet(row,3)),400);relay.record(row,3);self.assertEqual(len(relay.packet(row,4)),736)
  for action in (lambda:relay.event('b256','const',[],'u64',{},1,True),lambda:relay.event('b0','nonopcode',[],'u64',{}),lambda:relay.packet(row,2049),lambda:relay.record(b'',0)):
   with self.assertRaises(ValueError):action()
 def test_invalid_pin_and_incomplete_owner_refuse(self):
  with patch.object(native,'NativeHiaJsonImage',side_effect=AssertionError('invalid admission reached mapping')):
   owner=native.AuthorMemoImage(manifest='absent',manifest_sha256='x'*64)
   with self.assertRaises(ValueError):owner.receipt()
   with self.assertRaises(ValueError):
    with owner:pass
if __name__=='__main__':unittest.main()

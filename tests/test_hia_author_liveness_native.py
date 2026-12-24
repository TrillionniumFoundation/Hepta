"""Source-only reproducibility and explicit pure author selected API controls."""
from pathlib import Path
import struct,tempfile,unittest
from unittest.mock import patch
from hepta.hia_agent_assembly import assemble_program,render_assembly
from hepta import hia_author_liveness_native as native
from hepta import hia_author_liveness_frame as frame
from tools import generate_hia_selfhost as author
from tools.generate_hia_author_liveness import generate
ROOT=Path(__file__).resolve().parents[1]
DEAD='''hia-asm.v1 hepta.hia.program.v8 liveness_dead
fn f0(x:u64) -> (u64) effects() entry(start)
block start(x:u64)
  jump finish(x,x)
block finish(live:u64,dead:u64)
  ret(live)
end
'''
CYCLE='''hia-asm.v1 hepta.hia.program.v8 liveness_cycle
fn f0(x:u64) -> (u64) effects(trap) entry(start)
block start(x:u64)
  jump left(x)
block left(a:u64)
  jump right(a)
block right(b:u64)
  jump left(b)
end
'''
TRAP='''hia-asm.v1 hepta.hia.program.v8 liveness_trap
fn f0(x:u64) -> (u64) effects(trap) entry(start)
block start(x:u64)
  jump work(x,x)
block work(dead:u64,live:u64)
  one:u64 = const() {"value":1}
  ignored:u64 = int.div.checked(one,live)
  jump finish(dead)
block finish(forwarded_dead:u64)
  result:u64 = const() {"value":42}
  ret(result)
end
'''
class AuthorLivenessSourceTests(unittest.TestCase):
    def test_package_source_reproducible(self):
        with tempfile.TemporaryDirectory() as d:
            output=Path(d)/'new'
            generate(ROOT,output)
            self.assertEqual((output/'author_liveness_worklist.hepta').read_bytes(),native.SOURCE.read_bytes())
    def test_ordinary_author_compactor_never_selects_native(self):
        for src in (DEAD,CYCLE,TRAP):
            doc=assemble_program(src).as_dict()
            with patch.object(native,'_plan_verified_function',side_effect=AssertionError('ordinary path selected native')):
                result=author.compact_authoring_cfg(doc)
            self.assertTrue(render_assembly(result))
    def test_independent_witness_refuses_false_fixed_points(self):
        raw=frame.pack([(1,0)]*5,[(0,1)],[(0,1),(1,2),(3,4),(4,3)])
        n=5;cap=32+n;ws=(2*n+1)*8+8
        _,result=frame.reference(raw,cap,ws);work=frame.workspace_reference(raw,ws)
        self.assertTrue(frame.verify_native_witness(raw,result,work))
        def forged(mask,queue):
            payload=struct.pack('<QQQQ',frame.OUT_MAGIC,1,n,sum(mask))+bytes(mask)
            scratch=bytearray(work);scratch[:n*8]=b'\x6b'*(n*8)
            for i,p in enumerate(queue):struct.pack_into('<Q',scratch,i*8,p)
            return payload,bytes(scratch)
        cases=[
            forged([0,1,1,0,0],[1,2]), # missing root
            forged([1,1,0,0,0],[0,1]), # not closed
            forged([1,1,1,1,1],[0,1,2,3,4]), # extraneous unrooted cycle
            forged([1,1,1,0,0],[0,1,1]), # duplicate queue
            forged([1,1,1,0,0],[2,1,0]), # missing earlier predecessor
        ]
        for at in (3*8, n*8, (2*n+1)*8):
            x=bytearray(work);x[at]^=1;cases.append((result,bytes(x)))
        cases.append((result[:-1],work))
        for r,w in cases:
            with self.assertRaises(ValueError):frame.verify_native_witness(raw,r,w)

    def test_partial_selector_refuses(self):
        doc=assemble_program(DEAD).as_dict()
        for kwargs in ({'liveness_manifest':'not-a-manifest'},{'liveness_manifest_sha256':'0'*64},{'_liveness_receipts':[]}):
            with self.assertRaises(ValueError):
                author.compact_authoring_cfg(doc,**kwargs)
if __name__=='__main__':unittest.main()

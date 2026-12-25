"""Independent ordered join oracle and explicit native author controls."""
from __future__ import annotations
from hashlib import sha256
from itertools import permutations
from pathlib import Path
import ast,os,struct,unittest
from hepta.hia_author_environment_join_frame import (build,neutral_environments,decode,materialize,apply_plan,
    MAGIC,OUT_MAGIC,MAX_KEYS,LIMIT,INVALID,NO_SPACE)
from hepta.hia_author_environment_join_native import plan_author_environment_join,_admit,_invoke
PIN='HEPTA_HIA_AUTHOR_JOIN_TEST_PIN'


def reference(yes,no,yl,nl):
    live=[edge for edge,mask in ((yes,yl),(no,nl)) if mask]
    if not live:return 0,()
    if len(live)==1:return (1 if yl else 2),tuple(live[0])
    return 3,tuple(x for x in live[0] if all(x in row for row in live))


class AuthorEnvironmentJoinFrameTests(unittest.TestCase):
    def test_neutral_ordered_binding_and_no_values_wire(self):
        yes={'y':('v0','u64'),'shared2':('v1','u64'),'shared1':('v2','bool')}
        no={'shared1':('v9','bool'),'n':('v8','u8'),'shared2':('v7','u64')}
        frame,binding=neutral_environments(yes,no,yes_live=True,no_live=True)
        self.assertEqual(binding,('y','shared2','shared1','n'))
        self.assertEqual(struct.unpack('<12Q',frame),(MAGIC,1,1,1,3,3,0,1,2,2,3,1))
        self.assertNotIn(b'v0',frame)
        self.assertEqual(materialize(struct.pack('<6Q',OUT_MAGIC,1,3,2,1,2),binding),(3,('shared2','shared1')))

    def test_bad_output_extent_header_duplicate_unknown_identity_refuses(self):
        for raw in (b'',struct.pack('<4Q',0,1,0,0),struct.pack('<4Q',OUT_MAGIC,2,0,0),
            struct.pack('<4Q',OUT_MAGIC,1,4,0),struct.pack('<5Q',OUT_MAGIC,1,0,1,1),
            struct.pack('<6Q',OUT_MAGIC,1,3,2,1,1),struct.pack('<4Q',OUT_MAGIC,1,3,2)):
            with self.subTest(raw=raw.hex()),self.assertRaises(ValueError):decode(raw)
        with self.assertRaises(ValueError):materialize(struct.pack('<5Q',OUT_MAGIC,1,3,1,9),('x',))


@unittest.skipUnless(os.environ.get(PIN),'actual explicit developer join manifest required')
class ActualNativeEnvironmentJoinTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest=Path(os.environ[PIN]);cls.manifest_sha=sha256(cls.manifest.read_bytes()).hexdigest();_,cls.image=_admit(cls.manifest,cls.manifest_sha)

    def raw(self,frame,cap=32+MAX_KEYS*8+17,workspace=24):
        status,output,work=_invoke(self.image,frame,cap,workspace,self.manifest_sha)
        self.assertEqual(work,b'\x6b'*workspace)
        if status in (INVALID,NO_SPACE):self.assertEqual(output,b'\xa5'*cap)
        else:self.assertEqual(output[status:],b'\xa5'*(cap-status))
        return status,output[:status] if status not in (INVALID,NO_SPACE) else None

    def plan(self,yes,no,yl,nl):
        return plan_author_environment_join(yes,no,yes_live=yl,no_live=nl,manifest=self.manifest,manifest_sha256=self.manifest_sha)

    def test_exhaustive_ordered_small_opaque_domain_and_all_live_masks(self):
        ids=(0,0x8000000000000021,(1<<64)-1)
        rows=[row for n in range(4) for row in permutations(ids,n)]
        self.assertEqual(len(rows),16);cases=0
        for yes in rows:
            for no in rows:
                for yl in (False,True):
                    for nl in (False,True):
                        frame=build(yes,no,yes_live=yl,no_live=nl);status,raw=self.raw(frame)
                        expected=reference(yes,no,yl,nl)
                        self.assertEqual(status,32+len(expected[1])*8);self.assertEqual(decode(raw),expected);cases+=1
        self.assertEqual(cases,1024)

    def test_exact_cap_empty_disjoint_reversed_and_capacity_refusals(self):
        y=tuple(range(MAX_KEYS));n=tuple(reversed(y));frame=build(y,n,yes_live=True,no_live=True)
        status,raw=self.raw(frame,cap=32+MAX_KEYS*8,workspace=0)
        self.assertEqual(decode(raw),(3,y));self.assertEqual(status,32+MAX_KEYS*8)
        self.assertEqual(self.raw(frame,cap=status-1)[0],NO_SPACE)
        self.assertEqual(self.raw(frame,cap=LIMIT+1)[0],NO_SPACE)
        self.assertEqual(self.raw(frame,workspace=LIMIT+1)[0],NO_SPACE)
        disjoint=build(y,tuple(range(MAX_KEYS,MAX_KEYS*2)),yes_live=True,no_live=True)
        status,raw=self.raw(disjoint,cap=32);self.assertEqual((status,decode(raw)),(32,(3,())))
        empty=build((),(),yes_live=True,no_live=False);status,raw=self.raw(empty,cap=32)
        self.assertEqual((status,decode(raw)),(32,(1,())));self.assertEqual(self.raw(empty,cap=31)[0],NO_SPACE)

    def test_malformed_duplicate_dead_edge_invalid_before_capacity(self):
        valid=build((1,2),(2,),yes_live=True,no_live=True)
        malformed=[b'',valid[:-1],valid+b'\0',build((1,1),(),yes_live=False,no_live=False),
                   build((),(2,2),yes_live=True,no_live=False),
                   struct.pack('<6Q',MAGIC,1,1,1,MAX_KEYS+1,0)+b'\0'*((MAX_KEYS+1)*8),
                   struct.pack('<6Q',MAGIC,1,1,1,(1<<64)-1,0)]
        for offset,value in ((0,0),(8,2),(16,2),(24,(1<<64)-1),(32,0),(40,0)):
            changed=bytearray(valid);struct.pack_into('<Q',changed,offset,value);malformed.append(bytes(changed))
        for row in malformed:
            with self.subTest(raw=row[:48].hex()):self.assertEqual(self.raw(row,cap=0)[0],INVALID)

    def test_selected_environment_uses_actual_native_order_and_manifest_custody(self):
        yes={'y':('v0','u64'),'b':('v1','u64'),'a':('v2','bool')};no={'a':('v9','bool'),'n':('v8','u8'),'b':('v7','u64')}
        for yl,nl,expected in ((True,True,(3,('b','a'))),(True,False,(1,tuple(yes))),
            (False,True,(2,tuple(no))),(False,False,(0,()))):
            a,keys,receipt=self.plan(yes,no,yl,nl)
            self.assertEqual((a,keys),expected);self.assertTrue(receipt['native_entry_observed']);self.assertFalse(receipt['hosted_intersection_recomputed']);self.assertFalse(receipt['runtime_authority'])
        with self.assertRaises(ValueError):plan_author_environment_join(yes,no,yes_live=True,no_live=True,manifest=self.manifest,manifest_sha256='0'*64)

    def test_mixed_type_order_distinct_predecessor_and_parallel_arguments(self):
        from tools.generate_hia_selfhost import Builder
        def make():
            node=ast.parse('def f(x:u64) -> u64:\n    return x\n').body[0]
            b=Builder(node,{},{});yb,y=b.fresh({'b':('oldb','u64'),'a':('olda','bool'),'y_only':('oldy','u8')});nb,n=b.fresh({'a':('olda','bool'),'b':('oldb','u64'),'n_only':('oldn','u16')})
            return b,yb,y,nb,n
        old,oyb,oy, onb,on=make();old._join_if_environment(oyb,oy,onb,on)
        b,yb,y,nb,n=make();a,keys,_=self.plan(y,n,True,True);self.assertEqual((a,keys),(3,('b','a')))
        apply_plan(b,yb,y,nb,n,a,keys)
        self.assertEqual([x['type'] for x in b.block['params']],['u64','bool'])
        self.assertEqual(yb['term']['args'],[y['b'][0],y['a'][0]])
        self.assertEqual(nb['term']['args'],[n['b'][0],n['a'][0]])
        self.assertNotEqual(yb['term']['args'],nb['term']['args'])
        self.assertEqual((b.blocks,b.env,b.serial),(old.blocks,old.env,old.serial))
        # One/no fallthrough keeps the original selected object, not a copy.
        for yl,nl in ((True,False),(False,True),(False,False)):
            b,yb,y,nb,n=make();a,keys,_=self.plan(y,n,yl,nl);apply_plan(b,yb,y,nb,n,a,keys)
            self.assertIs(b.env,n if nl else y)

    def test_actual_synthetic_swap_parallel_values_and_original_type_refusal(self):
        from tools.generate_hia_selfhost import Builder,_make_native_environment_join_builder,AUTHORING_SCHEMA
        from hepta.hia_program import verify_program,execute_program,HIAProgramRejected
        def planner(yes,no,yl,nl):return self.plan(yes,no,yl,nl)
        selected=_make_native_environment_join_builder(Builder,planner)
        def lower(cls,source):
            node=ast.parse(source).body[0];b=cls(node,{'f':'f0'},{'f':([a.annotation.id for a in node.args.args],node.returns.id)})
            b.statements(node.body)
            return {'schema':AUTHORING_SCHEMA,'module':'join_control','functions':[{'name':'f0','params':[b.param(x) for x in b.params],
                'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks}]}
        swap='''def f(x:u64,y:u64,t:bool) -> u64:
    if t:
        old = x
        x = y
        y = old
    else:
        x = x + 1
        y = y + 2
    return x * 100 + y
'''
        old=lower(Builder,swap);new=lower(selected,swap);self.assertEqual(old,new)
        self.assertEqual(verify_program(old).canonical_bytes,verify_program(new).canonical_bytes)
        for flag,expected in ((True,905),(False,611)):
            self.assertEqual(execute_program(old,'f0',[5,9,flag]),execute_program(new,'f0',[5,9,flag]))
            self.assertEqual(execute_program(new,'f0',[5,9,flag])['values'],[expected])
        mismatch='''def f(x:u64,t:bool) -> u64:
    if t:
        x = x == x
        y = 1
    else:
        x = x + 1
        y = 2
    return y
'''
        bad_old=lower(Builder,mismatch);bad_new=lower(selected,mismatch);self.assertEqual(bad_old,bad_new)
        with self.assertRaises(HIAProgramRejected) as e0:verify_program(bad_old)
        with self.assertRaises(HIAProgramRejected) as e1:verify_program(bad_new)
        self.assertEqual((e0.exception.code,str(e0.exception),e0.exception.location),(e1.exception.code,str(e1.exception),e1.exception.location))

    def test_actual_all_author_functions_raw_compact_and_assembly_exact(self):
        from tools.generate_hia_selfhost import document,document_native_environment_join,compact_authoring_cfg,fold_authoring_constants
        from hepta.hia_agent_assembly import render_assembly,assemble_program
        from hepta.hia_program import verify_program
        ordinary,names=document(compact=False)
        raw,selected_names,receipts=document_native_environment_join(manifest=self.manifest,manifest_sha256=self.manifest_sha,compact=False)
        self.assertEqual(names,selected_names);self.assertEqual(raw,ordinary)
        self.assertEqual(verify_program(raw).sha256,verify_program(ordinary).sha256)
        self.assertTrue(receipts);self.assertTrue(all(r['native_entry_observed'] and not r['hosted_intersection_recomputed'] for r in receipts))
        compact=fold_authoring_constants(compact_authoring_cfg(raw));original,original_names=document()
        self.assertEqual(compact,original);self.assertEqual(original_names,names)
        self.assertEqual(render_assembly(compact),render_assembly(original));self.assertEqual(assemble_program(render_assembly(compact)).sha256,assemble_program(render_assembly(original)).sha256)

if __name__=='__main__':unittest.main()

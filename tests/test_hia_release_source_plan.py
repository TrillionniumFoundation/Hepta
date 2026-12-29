"""Source-plan parsing, file custody and native cold transition controls."""
from pathlib import Path
from types import SimpleNamespace
import ast
import json
import os
import tempfile
import unittest
from tools import hia_release_source_plan as p
from tools.hia_release_current_cold import project_cold_policy

def specimen():
    return {'schema':p.SCHEMA,'member_recipe':p.BOOT+'current_selected_release_member_sources.tsv',
            'stage_paths':[p.BOOT+'release_stage_current_collection.hiastd']}

def wire(value):
    return (json.dumps(value,sort_keys=True)+'\n').encode()

class SourcePlanTests(unittest.TestCase):
    def test_explicit_order_and_original_31_stage_bound(self):
        value=specimen();value['stage_paths']=[p.BOOT+f'release_stage_s{i}.hiastd' for i in range(31)]
        self.assertEqual(p.parse(wire(value)).document(),value)
        for stages in ([],value['stage_paths']+[p.BOOT+'release_stage_s31.hiastd'],True,value['stage_paths'][:1]*2):
            with self.subTest(stages=stages),self.assertRaises(ValueError):p.parse(wire(dict(value,stage_paths=stages)))

    def test_exact_json_fields_and_finite_values(self):
        for value in (dict(specimen(),unknown=1),{'schema':p.SCHEMA},[],None):
            with self.subTest(value=value),self.assertRaises(ValueError):p.parse(wire(value))
        for raw in (b'{"schema":1,"schema":2}',b'{"x":NaN}',b'',b' '*(p.MAX_PLAN_BYTES+1)):
            with self.subTest(raw=raw[:50]),self.assertRaises(ValueError):p.parse(raw)

    def test_paths_stay_inside_declared_namespaces(self):
        for name in ('../escape.tsv',p.BOOT+'../x.tsv','/tmp/a.tsv',p.BOOT+'a/b.tsv',True):
            with self.subTest(name=name),self.assertRaises(ValueError):p.parse(wire(dict(specimen(),member_recipe=name)))
        for name in (p.BOOT+'a.hiastd',p.BOOT+'release_stage_../x.hiastd','prepared_products/x',False):
            with self.subTest(name=name),self.assertRaises(ValueError):p.parse(wire(dict(specimen(),stage_paths=[name])))

    def test_regular_read_rejects_alias_hardlink_fifo_and_unsafe_modes(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory).resolve();target=root/'plan';target.write_bytes(wire(specimen()))
            alias=root/'alias';alias.symlink_to(target)
            with self.assertRaises(ValueError):p.load(alias)
            hard=root/'hard';os.link(target,hard)
            with self.assertRaises(ValueError):p.load(target)
            hard.unlink();fifo=root/'fifo';os.mkfifo(fifo)
            with self.assertRaises(ValueError):p.load(fifo)
            target.chmod(0o666)
            with self.assertRaises(ValueError):p.load(target)
            target.chmod(0o600);self.assertEqual(p.load(target).document(),specimen())

    def test_owner_globals_and_plan_bytes_close_on_all_exits(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory).resolve();path=root/'plan';path.write_bytes(wire(specimen()))
            owner=SimpleNamespace(RELEASE_DAGS=('original',),TEXT={'RECIPE_PATH':b'old'},POLICY='policy')
            old=owner.RELEASE_DAGS,owner.TEXT,owner.POLICY
            with p.configured_owner(owner,root,path):self.assertEqual(owner.RELEASE_DAGS,('current_collection',))
            self.assertEqual((owner.RELEASE_DAGS,owner.TEXT,owner.POLICY),old)
            with self.assertRaisesRegex(RuntimeError,'finite'):
                with p.configured_owner(owner,root,path):raise RuntimeError('finite')
            self.assertEqual((owner.RELEASE_DAGS,owner.TEXT,owner.POLICY),old)
            with self.assertRaisesRegex(ValueError,'changed'):
                with p.configured_owner(owner,root,path):path.write_bytes(wire(dict(specimen(),stage_paths=[p.BOOT+'release_stage_changed.hiastd'])))
            self.assertEqual((owner.RELEASE_DAGS,owner.TEXT,owner.POLICY),old)

    def test_inventory_needs_explicit_plan_and_boolean_flag(self):
        owner=SimpleNamespace(RELEASE_DAGS=(),TEXT={},POLICY='')
        for flag in (True,1):
            with self.subTest(flag=flag),self.assertRaises(ValueError):
                with p.configured_owner(owner,Path('/'),current_core_inventory=flag):pass

    def test_external_output_requires_empty_independent_directory_and_plan(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory).resolve();core=root/'Core';core.mkdir();out=root/'products';out.mkdir()
            source=root/'plan';source.write_bytes(wire(specimen()))
            self.assertEqual(p.output_directory(core,source,out),out)
            for base,selected,target in ((core,None,out),(core,source,core),(root,source,out)):
                with self.subTest(base=base,selected=selected),self.assertRaises(ValueError):p.output_directory(base,selected,target)
            (out/'old').write_bytes(b'old')
            with self.assertRaises(ValueError):p.output_directory(core,source,out)

    def test_external_publication_is_create_only_and_checks_complete_bytes(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory).resolve();path=root/'source.hepta'
            p.write_author_output(path,b'whole source',exclusive=True)
            p.write_author_output(path,b'whole source',checking=True)
            with self.assertRaises(FileExistsError):p.write_author_output(path,b'replacement',exclusive=True)
            self.assertEqual(path.read_bytes(),b'whole source')
            with self.assertRaises(ValueError):p.write_author_output(path,b'whole sourcf',checking=True)
            alias=root/'alias';alias.symlink_to(path)
            with self.assertRaises(ValueError):p.write_author_output(alias,b'whole source',checking=True)

    def test_cold_projection_changes_only_one_function_and_fixed_count(self):
        from tools.generate_hia_release_owner import POLICY
        revised=project_cold_policy(POLICY,2475)
        before={n.name:ast.get_source_segment(POLICY,n) for n in ast.parse(POLICY).body}
        after={n.name:ast.get_source_segment(revised,n) for n in ast.parse(revised).body}
        self.assertEqual(before.keys(),after.keys())
        self.assertEqual({n for n in before if before[n]!=after[n]},{'cold_admission'})
        self.assertIn('get(w, 49192) != 2475',after['cold_admission'])
        for phase in range(4314,4319):self.assertEqual(after['cold_admission'].count('if phase == '+str(phase)+':'),1)
        for count in (0,4097,True):
            with self.subTest(count=count),self.assertRaises(ValueError):project_cold_policy(POLICY,count)
        with self.assertRaises(ValueError):project_cold_policy(revised,2475)

    def test_cold_keeps_full_frame_and_closes_projector_before_cold(self):
        from tools.generate_hia_release_owner import POLICY
        revised=project_cold_policy(POLICY,2475)
        node=next(n for n in ast.parse(revised).body if n.name=='cold_admission')
        w={144:70,120:80,1531024:90}
        functions={'readbuf':bytes,'mutbuf':dict,'u32':int,'u64':int,
                   'get':lambda w,k:w.get(k,0),'put':lambda w,k,v:w.__setitem__(k,v),
                   'capture_request':lambda o,w,request,phase:('capture',request,phase),
                   'capture_kit':lambda *args:(100,), 'launch':lambda o,w,*args:('launch',args),
                   'call':lambda o,w,*args:('call',args),
                   'C_CURRENT_INVENTORY_POLICY':1,'L_CURRENT_INVENTORY_POLICY':2,
                   'C_PACKER_ROLE':3,'L_PACKER_ROLE':4,'MAGIC_KIT':5}
        exec(compile(ast.Module(body=[node],type_ignores=[]),'<finite-cold-transition>','exec'),functions)
        f=functions['cold_admission']
        self.assertEqual(f(b'',{},w,4306,0),('capture',(100,),4314));self.assertEqual(w[1531040],70)
        w[144]=71;self.assertEqual(f(b'',{},w,4314,0),('launch',(80,71,3,0,4315)))
        w[144]=72;self.assertEqual(f(b'',{},w,4315,0)[1][:3],(4316,91,72))
        self.assertEqual(f(b'',{},w,4316,0),('launch',(72,70,3,0,4317)))
        w[144]=73;self.assertEqual(f(b'',{},w,4317,0)[1][:3],(4318,3,72))
        self.assertEqual(f(b'',{},w,4318,0),('launch',(90,73,3,0,4307)))

if __name__=='__main__':unittest.main()

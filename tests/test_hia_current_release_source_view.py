"""Finite source controls. No native product or installation qualification."""
import copy
import importlib.util
import os
from pathlib import Path
import shutil
import stat
import struct
import subprocess
import sys
import tempfile
import types
import unittest
from unittest import mock
ROOT=Path(__file__).resolve().parents[1]
PLAN_ROOT=ROOT if (ROOT/'tools/hia_release_source_plan.py').is_file() else ROOT.parent/'basis'
sys.path.insert(0,str(PLAN_ROOT))
from tools import hia_release_source_plan as plan_api
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module;spec.loader.exec_module(module);return module
v=load('current_source_view_controls',ROOT/'tools/hia_current_release_source_view.py')
m=load('current_member_controls',ROOT/'tools/generate_hia_current_release_member_sources.py')
HISTORICAL=(ROOT/'examples/hia_bootstrap/release_member_sources.tsv' if (ROOT/'examples/hia_bootstrap/release_member_sources.tsv').exists()
  else ROOT.parent/'basis/examples/hia_bootstrap/release_member_sources.tsv')
OWNER=(ROOT/'tools/hia_selfhost_process_owner.py' if (ROOT/'tools/hia_selfhost_process_owner.py').exists()
  else ROOT.parent/'basis/tools/hia_selfhost_process_owner.py')

class BoundaryControls(unittest.TestCase):
    def test_fixed_bootstrap_full_bytes(self):
        self.assertEqual(len(v.AUTHOR_BOOTSTRAP.encode()),142)
        self.assertEqual(v.digest(v.AUTHOR_BOOTSTRAP.encode()),'5e1d98c7fef98d510a2887dafc92435c55c344d95cf5c8b0d202972147309421')
    def test_direct_command_retained(self):
        a=['/python','-I','-B','/Core/tools/generate_hia_x.py','--output','/output']
        self.assertEqual(v.checked_author_arguments(a,'/python','/Core','tools/generate_hia_x.py'),a[4:])
    def test_isolated_command_retained(self):
        a=v.isolated_author_command('/python','/Core','tools/generate_hia_x.py',['--output','/output'])
        self.assertEqual(v.checked_author_arguments(a,'/python','/Core','tools/generate_hia_x.py'),['--output','/output'])
    def test_arbitrary_c_text_rejected(self):
        a=v.isolated_author_command('/python','/Core','tools/generate_hia_x.py',['--x','y']);a[4]+='pass\n'
        with self.assertRaises(ValueError):v.checked_author_arguments(a,'/python','/Core','tools/generate_hia_x.py')
    def test_python_role_cannot_drift(self):
        a=v.isolated_author_command('/another','/Core','tools/generate_hia_x.py',['--x','y'])
        with self.assertRaises(ValueError):v.checked_author_arguments(a,'/python','/Core','tools/generate_hia_x.py')
    def test_duplicate_json_rejected(self):
        with self.assertRaises(ValueError):v.document(b'{"a":1,"a":1}')
    def test_nonfinite_json_rejected(self):
        with self.assertRaises(ValueError):v.document(b'{"a":NaN}')
    def test_owner_flag_duplicates_rejected(self):
        with self.assertRaises(ValueError):v.flag_arguments(['--source-plan','x','--source-plan','y'])
    def test_all_relative_escape_forms_rejected(self):
        for x in ('../x','a/../x','a//x','/x','.git/x','a\\x','a\x00x'):
            with self.subTest(path=x),self.assertRaises((ValueError,UnicodeError)):v.relative(x)
    def test_inventory_original_wire(self):
        rows={'a':{'bytes':7,'sha256':'01'*32},'z/x':{'bytes':0,'sha256':'ab'*32}}
        expected=b'HIASPI01'+struct.pack('<Q',2)+struct.pack('<Q',1)+bytes.fromhex('01'*32)+b'a'
        expected+=struct.pack('<Q',3)+bytes.fromhex('ab'*32)+b'z/x'
        self.assertEqual(v.inventory(rows),expected)
    def test_inventory_count_bound(self):
        with self.assertRaises(ValueError):v.inventory({'f'+str(i):{'bytes':0,'sha256':'00'*32} for i in range(4097)})
    def test_inventory_byte_bound(self):
        with self.assertRaises(ValueError):v.inventory({('a'*4000)+str(i):{'bytes':0,'sha256':'00'*32} for i in range(300)})
    def test_inventory_bool_extent_rejected(self):
        with self.assertRaises(ValueError):v.inventory({'a':{'bytes':True,'sha256':'00'*32}})
    def test_source_plan_original_31_limit(self):
        p={'schema':'hepta.hia.release-source-plan.v1','member_recipe':m.SELECTED_TABLE,
          'stage_paths':[m.PROGRAMS+'release_stage_s'+str(i)+'.hiastd' for i in range(31)]}
        self.assertEqual(v.decode_plan(v.wire(p)),p);p['stage_paths'].append(m.PROGRAMS+'release_stage_extra.hiastd')
        with self.assertRaises(ValueError):v.decode_plan(v.wire(p))
    def test_source_plan_duplicate_rejected(self):
        s=m.PROGRAMS+'release_stage_x.hiastd'
        with self.assertRaises(ValueError):v.decode_plan(v.wire({'schema':'hepta.hia.release-source-plan.v1','member_recipe':m.SELECTED_TABLE,'stage_paths':[s,s]}))

class SharedSourcePlanControls(unittest.TestCase):
    def plan(self,member='Upper-Case.Member.tsv',stage='Stage_9'):
        return {'schema':plan_api.SCHEMA,'member_recipe':m.PROGRAMS+member,
          'stage_paths':[m.PROGRAMS+'release_stage_'+stage+'.hiastd']}
    def test_both_entry_points_accept_full_original_name_grammar(self):
        for member,stage in [('A.tsv','A'),('9x-.long_name.tsv','9A_2'),
                             ('A'*130+'.tsv','Z'*131)]:
            with self.subTest(member=member,stage=stage):
                raw=v.wire(self.plan(member,stage))
                self.assertEqual(v.decode_plan(raw),plan_api.parse(raw).document())
    def test_both_entry_points_preserve_exact_16k_extent(self):
        raw=v.wire(self.plan());raw+=b' '*(16384-len(raw))
        self.assertEqual(v.decode_plan(raw),plan_api.parse(raw).document())
        for parse in (v.decode_plan,plan_api.parse):
            with self.assertRaises(ValueError):parse(raw+b' ')
    def test_both_entry_points_reject_identical_invalid_documents(self):
        cases=[b'',b'{}',b'{"schema":1,"schema":2}',b'NaN',b'\xff']
        for member,stage in [('.hidden.tsv','x'),('a/b.tsv','x'),('a.tsv','a-b'),('a.tsv','a.b'),('a.tsv','')]:
            cases.append(v.wire(self.plan(member,stage)))
        for field,value in [('member_recipe',False),('stage_paths',[False]),('stage_paths',[]),('schema','wrong')]:
            value_plan=self.plan();value_plan[field]=value;cases.append(v.wire(value_plan))
        for raw in cases:
            for parse in (v.decode_plan,plan_api.parse):
                with self.subTest(raw=raw,parse=parse.__name__),self.assertRaises(ValueError):parse(raw)
    def test_actual_selected_parser_is_captured_from_same_core(self):
        path=PLAN_ROOT/'tools/hia_release_source_plan.py';raw=path.read_bytes()
        core=types.SimpleNamespace(root=PLAN_ROOT,rows={'tools/hia_release_source_plan.py':{'blob':v.blob(raw)}})
        cap=v.Capture();request=v.wire(self.plan())
        self.assertEqual(v.decode_plan(request,core=core,capture=cap),plan_api.parse(request).document())
        self.assertEqual(cap.records[str(path)]['sha256'],v.digest(raw));cap.close()
    def test_actual_parser_from_other_checkout_is_rejected(self):
        with tempfile.TemporaryDirectory(prefix='source-plan-other-') as directory:
            root=Path(directory);(root/'tools').mkdir();path=root/'tools/hia_release_source_plan.py'
            raw=(PLAN_ROOT/'tools/hia_release_source_plan.py').read_bytes();path.write_bytes(raw)
            core=types.SimpleNamespace(root=root,rows={'tools/hia_release_source_plan.py':{'blob':v.blob(raw)}})
            with self.assertRaisesRegex(ValueError,'another checkout'):
                v.decode_plan(v.wire(self.plan()),core=core,capture=v.Capture())

class CompleteFileControls(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='source-view-file-');self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.path=self.root/'source';self.path.write_bytes(b'actual bytes')
    def test_full_native9_and_bytes_rechecked(self):
        c=v.Capture();self.assertEqual(c.read(self.path),b'actual bytes');c.close()
        self.assertEqual(set(c.records[str(self.path)]['physical']),set(v.FIELDS))
    def test_content_tamper_refused(self):
        c=v.Capture();c.read(self.path);self.path.write_bytes(b'changed bytes')
        with self.assertRaises(ValueError):c.close()
    def test_same_bytes_new_inode_refused(self):
        c=v.Capture();raw=c.read(self.path);p=self.root/'other';p.write_bytes(raw);p.replace(self.path)
        with self.assertRaises(ValueError):c.close()
    def test_hardlink_refused(self):
        os.link(self.path,self.root/'alias')
        with self.assertRaises(ValueError):v.Capture().read(self.path)
    def test_symlink_refused(self):
        p=self.root/'alias';p.symlink_to(self.path)
        with self.assertRaises(ValueError):v.Capture().read(p)
    def test_symlink_parent_refused(self):
        p=self.root/'dir';p.mkdir();(p/'x').write_bytes(b'x');(self.root/'alias').symlink_to(p,target_is_directory=True)
        with self.assertRaises(ValueError):v.Capture().read(self.root/'alias/x')
    def test_group_write_refused(self):
        self.path.chmod(0o660)
        with self.assertRaises(ValueError):v.Capture().read(self.path)
    def test_original_bound_not_widened(self):
        with self.assertRaises(ValueError):v.Capture().read(self.path,limit=3)
    def test_full_pin_mismatch_refused(self):
        ref=v.pin(self.path.read_bytes(),self.path);ref['sha256']='00'*32
        with self.assertRaises(ValueError):v.Capture().pinned(ref)
    def test_new_copy_single_link_readonly(self):
        p=self.root/'copy';r=v.new_file(p,b'complete');self.assertEqual(v.Capture().pinned(r),b'complete')
        self.assertEqual(stat.S_IMODE(p.stat().st_mode),0o400);self.assertEqual(p.stat().st_nlink,1)
    def test_prepared_input_cannot_shadow_core(self):
        core=types.SimpleNamespace(root=self.root,rows={'source':{}});ref=v.pin(self.path.read_bytes(),self.path)
        with self.assertRaises(ValueError):v.add_material({},'source',ref,'prepared-product',core,v.Capture())
    def test_core_path_cannot_be_remapped(self):
        core=types.SimpleNamespace(root=self.root,rows={'other':{}});ref=v.pin(self.path.read_bytes(),self.path)
        with self.assertRaises(ValueError):v.add_material({},'other',ref,'core-source',core,v.Capture())
    def test_recipe_cannot_enter_prepared_domain(self):
        core=types.SimpleNamespace(root=self.root,rows={});ref=v.pin(self.path.read_bytes(),self.path)
        with self.assertRaises(ValueError):v.add_material({},'prepared_products/x',ref,'generated-native-recipe',core,v.Capture())

class ActualMemberControls(unittest.TestCase):
    def setUp(self):self.historical=HISTORICAL.read_bytes();self.rows=m.select_members(self.historical)
    def test_exact_207_and_current_201(self):
        self.assertEqual(len(m.parse_table(self.historical,207)),207);self.assertEqual(len(self.rows),201)
        self.assertEqual(self.rows[0],m.parse_table(self.historical,207)[0])
        self.assertEqual(m.encode_table(self.rows),m.encode_table(m.parse_table(m.encode_table(self.rows),201)))
    def test_exact_two_owner_changes(self):
        selected=m.selected_rows(self.historical,m.encode_table(self.rows))
        self.assertEqual(sum(a!=b for a,b in zip(self.rows,selected)),2)
        self.assertEqual(len([a for a,b in zip(self.rows,selected) if a==b]),199)
    def test_header_is_not_member(self):
        raw=m.encode_table(self.rows);self.assertTrue(raw.startswith(b'members\t201\n'))
        self.assertNotIn('members',[x[0] for x in m.parse_table(raw,201)])
    def test_all_packers_and_alias_sources(self):
        paths=m.source_paths(self.rows)
        for _,packer,aliases in self.rows:
            self.assertIn(m.PROGRAMS+packer,paths)
            for _,source in aliases:self.assertIn(m.PROGRAMS+source,paths)
    def test_historical_byte_change_rejected(self):
        with self.assertRaises(ValueError):m.select_members(self.historical.replace(b'members',b'Members',1))
    def test_missing_member_rejected(self):
        with self.assertRaises(ValueError):m.parse_table(m.encode_table(self.rows[:-1]),201)
    def test_preserved_row_change_rejected(self):
        raw=m.encode_table(self.rows).replace(b'hia-agent-adopt-diagnostic',b'hia-agent-adopt-diagnostiX',1)
        with self.assertRaises(ValueError):m.selected_rows(self.historical,raw)
    def test_duplicate_product_or_alias_rejected(self):
        for rows in ((('a','x.hepta',()),('a','y.hepta',())),(('a','x.hepta',(('z.hepta','a.hepta'),('z.hepta','b.hepta'))),)):
            with self.subTest(rows=rows),self.assertRaises(ValueError):m.encode_table(rows)

class PreparedGroupSourceControls(unittest.TestCase):
    """Synthetic producer records test dispatch only, never producer admission."""
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='source-view-groups-');self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.context={'selected':'finite source fixture'}
        self.compiler={'path':'/compiler','bytes':1,'sha256':'01'*32};self.cold={'path':'/cold','bytes':1,'sha256':'02'*32}
        self.refs=[];self.reports=[];self.called=[];self.stages=[]
        self.old=types.SimpleNamespace(SCHEMA='hepta.hia.current-worker-prepared-inputs.v2')
        self.new=types.SimpleNamespace(SCHEMA='hepta.hia.current-worker-remaining-inputs.v1')
        def admitted(reference,context):
            report=v.document(v.Capture().pinned(reference));self.called.append(report['kind'])
            return types.SimpleNamespace(reference=reference,report=report)
        self.old.admit_prepared=admitted;self.new.admit_prepared=admitted
        for i,kind in enumerate(v.GROUPS):
            paths=[m.PROGRAMS+'release_stage_'+kind+'_first.hiastd',m.PROGRAMS+'release_stage_'+kind+'_consumer.hiastd']
            self.stages+=paths;report={'schema':self.old.SCHEMA if i<3 else self.new.SCHEMA,
              'kind':kind,'context':self.context,'stage_paths':paths,'stages':{p:{} for p in paths}}
            if i<3:report.update(compiler=self.compiler,cold_report=self.cold)
            else:report['producer_config']={'compiler':self.compiler,'cold_report':self.cold}
            self.reports.append(report)
        self.save()
    def save(self):
        self.refs=[]
        for i,report in enumerate(self.reports):
            p=self.root/(str(i)+'.json');raw=v.wire(report);p.write_bytes(raw);self.refs.append(v.pin(raw,p))
    def run_groups(self):
        with mock.patch.object(v,'actual_module',side_effect=lambda core,cap,name:self.new if name.endswith('remaining_inputs') else self.old):
            return v.prepared_admissions(self.refs,self.context,self.compiler,self.cold,
              {'stage_paths':self.stages},None,v.Capture())
    def test_all_eight_original_readers_invoked(self):
        selected,pairs=self.run_groups();self.assertEqual(len(selected),8);self.assertEqual(self.called,list(v.GROUPS))
        self.assertEqual(sum(len(x['stage_paths']) for x in pairs),16)
    def test_missing_eighth_group_rejected(self):
        self.refs.pop()
        with self.assertRaises(ValueError):self.run_groups()
    def test_duplicate_kind_rejected(self):
        self.reports[-1]['kind']='typed';self.save()
        with self.assertRaises(ValueError):self.run_groups()
    def test_cross_schema_group_rejected(self):
        self.reports[0]['kind']='nominal';self.save()
        with self.assertRaises(ValueError):self.run_groups()
    def test_unknown_schema_rejected(self):
        self.reports[0]['schema']='made-up';self.save()
        with self.assertRaises(ValueError):self.run_groups()
    def test_old_prepared_v1_is_not_current_v2(self):
        self.old.SCHEMA='hepta.hia.current-worker-prepared-inputs.v1'
        with self.assertRaises(ValueError):self.run_groups()
    def test_changed_current_context_rejected(self):
        self.reports[-1]['context']={'other':'Core'};self.save()
        with self.assertRaises(ValueError):self.run_groups()
    def test_changed_nested_compiler_rejected(self):
        self.reports[-1]['producer_config']['compiler']={'path':'/old','bytes':1,'sha256':'03'*32};self.save()
        with self.assertRaises(ValueError):self.run_groups()
    def test_changed_top_level_cold_rejected(self):
        self.reports[0]['cold_report']={'path':'/old','bytes':1,'sha256':'04'*32};self.save()
        with self.assertRaises(ValueError):self.run_groups()
    def test_reversed_pair_rejected(self):
        self.stages[0],self.stages[1]=self.stages[1],self.stages[0]
        with self.assertRaises(ValueError):self.run_groups()
    def test_separated_pair_rejected(self):
        self.stages[1],self.stages[2]=self.stages[2],self.stages[1]
        with self.assertRaises(ValueError):self.run_groups()
    def test_omitted_stage_rejected(self):
        self.stages.pop()
        with self.assertRaises(ValueError):self.run_groups()
    def test_reader_output_cannot_replace_original(self):
        def wrong(reference,context):return types.SimpleNamespace(reference=reference,report={'schema':'other'})
        self.old.admit_prepared=wrong
        with self.assertRaises(ValueError):self.run_groups()

class PipelineRelationControls(unittest.TestCase):
    def setUp(self):
        self.initial=tuple('p'+str(i) for i in range(201));self.plan={'stage_paths':['a','b']}
        self.records={'a':{'imports':['p0'],'outputs':['new-a'],'captures':[('x','source')]},
          'b':{'imports':['new-a'],'outputs':['new-b'],'captures':[]}}
    def check(self):
        return v.stage_graph(self.plan,{k:k.encode() for k in self.records},self.initial,{'source':{}},
          lambda raw:self.records[raw.decode()])
    def test_full_dependency_order(self):self.assertEqual(len(self.check()['all_products']),203)
    def test_future_dependency_refused(self):
        self.records['a']['imports']=['new-b']
        with self.assertRaises(ValueError):self.check()
    def test_duplicate_publication_refused(self):
        self.records['b']['outputs']=['p0']
        with self.assertRaises(ValueError):self.check()
    def test_unpinned_capture_refused(self):
        self.records['b']['captures']=[('x','not-captured')]
        with self.assertRaises(ValueError):self.check()

class OwnerInputGraphControls(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='owner-graph-');self.addCleanup(self.tmp.cleanup)
        self.base=Path(self.tmp.name);self.cap=v.Capture()
        self.compiler=self.base/'compiler';self.compiler.write_bytes(b'actual compiler input')
        self.cold=self.base/'cold';self.cold.write_bytes(b'actual cold input')
        self.inputs=v.owner_imports(v.pin(self.compiler.read_bytes(),self.compiler),
          v.pin(self.cold.read_bytes(),self.cold),self.cap)
        self.initial=tuple('p'+str(i) for i in range(201));self.plan={'stage_paths':['actual-stage']}
        self.record={'imports':['selfhost.image.bin','hia-release-cold-report.json'],
          'outputs':['new-product'],'captures':[]}
    def graph(self,inputs=None):
        return v.stage_graph(self.plan,{'actual-stage':b'actual complete stage'},self.initial,{},
          lambda raw:self.record,owner_inputs=self.inputs if inputs is None else inputs)
    def test_original_inputs_bound_separately_from_published_members(self):
        result=self.graph();self.cap.close()
        self.assertEqual(result['owner_inputs'],self.inputs)
        self.assertEqual(len(result['initial_products']),201)
        self.assertEqual(len(result['all_products']),202)
        self.assertNotIn('selfhost.image.bin',result['all_products'])
        self.assertEqual(self.inputs['selfhost.image.bin']['physical'],v.physical(self.compiler.stat()))
    def test_complete_two_input_domain_required(self):
        for name in self.inputs:
            subset=copy.deepcopy(self.inputs);subset.pop(name)
            with self.subTest(name=name),self.assertRaises(ValueError):self.graph(subset)
    def test_unknown_or_unproven_seed_input_rejected(self):
        for name in ('hia-source-build','another-compiler'):
            extra=copy.deepcopy(self.inputs);extra[name]=copy.deepcopy(next(iter(extra.values())))
            with self.subTest(name=name),self.assertRaises(ValueError):self.graph(extra)
        self.record['imports']=['hia-source-build']
        with self.assertRaises(ValueError):self.graph()
    def test_reserved_input_cannot_be_published_or_shadowed(self):
        for name in ('selfhost.image.bin','hia-release-cold-report.json','hia-source-build'):
            self.record['outputs']=[name]
            with self.subTest(name=name),self.assertRaises(ValueError):self.graph()
        self.record['outputs']=['new-product'];self.initial=('selfhost.image.bin',*self.initial[1:])
        with self.assertRaises(ValueError):self.graph()
    def test_changed_original_file_bytes_rejected(self):
        self.compiler.write_bytes(b'different compiler bytes')
        with self.assertRaises(ValueError):self.cap.close()
    def test_same_bytes_replaced_original_inode_rejected(self):
        raw=self.compiler.read_bytes();replacement=self.base/'replacement';replacement.write_bytes(raw)
        replacement.replace(self.compiler)
        with self.assertRaises(ValueError):self.cap.close()
    def test_malformed_pin_or_physical_relation_rejected(self):
        for field,value in [('bytes',True),('sha256','zz'*32),('authority_domain','prepared-product')]:
            changed=copy.deepcopy(self.inputs);changed['selfhost.image.bin'][field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):self.graph(changed)
        for field,value in [('st_size',999),('st_nlink',2),('st_mode',stat.S_IFREG|0o666)]:
            changed=copy.deepcopy(self.inputs);changed['selfhost.image.bin']['physical'][field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):self.graph(changed)
    def test_original_two_files_cannot_alias(self):
        ref=v.pin(self.compiler.read_bytes(),self.compiler)
        with self.assertRaises(ValueError):v.owner_imports(ref,ref,self.cap)
        changed=copy.deepcopy(self.inputs);changed['hia-release-cold-report.json']=copy.deepcopy(changed['selfhost.image.bin'])
        with self.assertRaises(ValueError):self.graph(changed)
    def test_publication_512_bound_counts_products_not_external_inputs(self):
        self.record['outputs']=['new-'+str(i) for i in range(311)]
        self.assertEqual(len(self.graph()['all_products']),512)
        self.record['outputs'].append('new-311')
        with self.assertRaises(ValueError):self.graph()
    def test_import_without_original_input_relation_remains_rejected(self):
        with self.assertRaises(ValueError):self.graph({})

@unittest.skipUnless(sys.platform=='linux','the original process owner is Linux-only')
class RealMetadataOwnerControls(unittest.TestCase):
    """Real Git fixture and original Linux owner; metadata author only."""
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='source-view-owner-');self.addCleanup(self.tmp.cleanup)
        self.base=Path(self.tmp.name);self.core=self.base/'Core';(self.core/'tools').mkdir(parents=True)
        (self.core/'docs').mkdir();(self.base/'home').mkdir();(self.base/'tmp').mkdir()
        shutil.copyfile(ROOT/'tools/hia_current_release_source_view.py',self.core/v.READER)
        shutil.copyfile(OWNER,self.core/'tools/hia_selfhost_process_owner.py')
        author="from tools.fixture_helper import body\nfrom pathlib import Path\nimport sys\np=Path(sys.argv[2])\nwith p.open('xb') as f:f.write(body)\n"
        (self.core/'tools/generate_hia_fixture.py').write_text(author)
        (self.core/'tools/fixture_helper.py').write_text("body=b'complete authored bytes\\n'\n")
        files={p.relative_to(self.core).as_posix():v.digest(p.read_bytes()) for p in self.core.rglob('*.py')}
        (self.core/v.CONTRACT).write_bytes(v.wire({'source_identity':{'files':files}}))
        for path in self.core.rglob('*'):
            if path.is_file():path.chmod(0o644)
        self.env={'PATH':os.environ['PATH'],'HOME':str(self.base/'home'),'TMPDIR':str(self.base/'tmp'),
          'GIT_OPTIONAL_LOCKS':'0','PYTHONDONTWRITEBYTECODE':'1','LC_ALL':'C'}
        def git(*args):
            r=subprocess.run([shutil.which('git'),'-C',str(self.core),*args],env=self.env,stdin=subprocess.DEVNULL,
              stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=10,check=True);return r.stdout
        git('init','-q');git('add','.');git('-c','user.name=Finite Control','-c','user.email=finite@example.invalid','commit','-qm','finite source fixture')
        rows={}
        for p in self.core.rglob('*'):
            if p.is_file() and '.git' not in p.relative_to(self.core).parts:
                raw=p.read_bytes();rows[p.relative_to(self.core).as_posix()]={'mode':'100644','bytes':len(raw),'sha256':v.digest(raw),'blob':v.blob(raw)}
        raw=git('cat-file','commit','HEAD');(self.base/'COMMIT.raw').write_bytes(raw)
        (self.base/'ROWS.json').write_bytes(v.wire(rows));(self.base/'NATIVE.json').write_bytes(v.wire({'schema':v.NATIVE_SCHEMA,'source_inputs':{}}))
        def reference(p):return v.pin(p.read_bytes(),p)
        self.context={'schema':v.CONTEXT_SCHEMA,'core':{'root':str(self.core),'head':git('rev-parse','HEAD').decode().strip(),
          'tree':git('rev-parse','HEAD^{tree}').decode().strip(),'raw_commit':reference(self.base/'COMMIT.raw'),
          'source_rows':reference(self.base/'ROWS.json')},'native_sources':reference(self.base/'NATIVE.json')}
        self.old={key:sys.modules.get(key) for key in ('tools','tools.hia_selfhost_process_owner')}
        package=types.ModuleType('tools');package.__path__=[str(self.core/'tools')];sys.modules['tools']=package
        sys.modules.pop('tools.hia_selfhost_process_owner',None)
        def restore():
            for key,value in self.old.items():
                if value is None:sys.modules.pop(key,None)
                else:sys.modules[key]=value
        self.addCleanup(restore)
        self.module=load('source_view_fixture_'+str(id(self)),self.core/v.READER)
        self.output=self.base/'author'
        python=Path(sys.executable).resolve(strict=True)
        self.spec={'schema':v.AUTHOR_INPUT_SCHEMA,'context':self.context,'author':'tools/generate_hia_fixture.py',
          'argv':v.isolated_author_command(python,self.core,'tools/generate_hia_fixture.py',['--output',str(self.output/'products/result.hepta')]),
          'env':self.env,'cwd':str(self.core),'qualification_seconds':20,'cleanup_seconds':3,'inputs':{},
          'outputs':{m.PROGRAMS+'result.hepta':str(self.output/'products/result.hepta')},'tools':{'python':reference(python)}}
    def run_author(self):return self.module.run_recipe_author(self.spec,self.output)
    def test_real_isolated_package_author_and_readmission(self):
        report,ref=self.run_author();self.assertEqual(report['status'],'SOURCE_AUTHOR_COMPLETED')
        self.assertEqual(report['owner_returned']['status'],'OWNED_PROCESS_COMPLETED')
        self.assertTrue(report['owner_returned']['cleanup']['observed_echild'])
        self.module.admit_recipe_author(ref,self.context).recheck()
    def test_actual_direct_import_failure_preserved(self):
        self.spec['argv']=[self.spec['tools']['python']['path'],'-I','-B',str(self.core/self.spec['author']),*self.spec['argv'][-2:]]
        with self.assertRaises(ValueError):self.run_author()
        report=v.document((self.output/'AUTHOR_REPORT.json').read_bytes())
        self.assertEqual(report['status'],'SOURCE_AUTHOR_FAILED')
        self.assertEqual(report['owner_returned']['status'],'QUALIFICATION_FAILED')
        self.assertIn(b'ModuleNotFoundError',(self.output/'stderr.bin').read_bytes())
    def test_authored_output_tamper_refused(self):
        report,ref=self.run_author();p=Path(next(iter(report['outputs'].values()))['path']);p.chmod(0o600);p.write_bytes(b'altered')
        with self.assertRaises(ValueError):self.module.admit_recipe_author(ref,self.context)
    def test_request_byte_tamper_refused(self):
        report,ref=self.run_author();p=Path(report['owner_files']['request']['path']);p.write_bytes(p.read_bytes()+b' ')
        with self.assertRaises(ValueError):self.module.admit_recipe_author(ref,self.context)
    def test_returned_owner_cannot_discard_persisted_fields(self):
        report,_=self.run_author();returned=copy.deepcopy(report['owner_returned']);returned.pop('events')
        paths={k:report['owner_files'][k]['path'] for k in ('stdout_path','stderr_path','receipt_path')}
        with self.assertRaises(ValueError):v.validate_owner(returned,Path(report['owner_files']['request']['path']).read_bytes(),
          Path(paths['receipt_path']).read_bytes(),argv=self.spec['argv'],cwd=self.core,env=self.env,seconds=20,cleanup=3,
          implementation=v.digest(OWNER.read_bytes()),paths=paths)
    def test_supervisor_error_not_promoted(self):
        report,_=self.run_author();returned=copy.deepcopy(report['owner_returned']);returned['supervisor_returncode']=1
        paths={k:report['owner_files'][k]['path'] for k in ('stdout_path','stderr_path','receipt_path')}
        with self.assertRaises(ValueError):v.validate_owner(returned,Path(report['owner_files']['request']['path']).read_bytes(),
          Path(paths['receipt_path']).read_bytes(),argv=self.spec['argv'],cwd=self.core,env=self.env,seconds=20,cleanup=3,
          implementation=v.digest(OWNER.read_bytes()),paths=paths)

    def diagnostic_owner(self, code, seconds=20):
        """One real inert original owner; never a native installation."""
        owner=load('diagnostic_owner_'+str(id(self)),OWNER)
        python=Path(sys.executable).resolve(strict=True)
        argv=[str(python),'-I','-S','-B','-c',code]
        paths={k:str(self.base/('diagnostic-'+name)) for k,name in
          (('stdout_path','stdout.bin'),('stderr_path','stderr.bin'),('receipt_path','owner.json'))}
        returned=owner.run_owned(argv,cwd=self.core,env=self.env,**paths,
          qualification_seconds=seconds,cleanup_seconds=3)
        request=Path(paths['receipt_path']+'.request.json').read_bytes()
        receipt=Path(paths['receipt_path']).read_bytes()
        arguments={'argv':argv,'cwd':self.core,'env':self.env,'seconds':seconds,'cleanup':3,
          'implementation':v.digest(OWNER.read_bytes()),'paths':paths}
        return returned,request,receipt,arguments
    def test_actual_timeout_preserves_its_bound_receipt_diagnostic(self):
        returned,request,receipt,arguments=self.diagnostic_owner('import time;time.sleep(5)',1)
        actual=v.document(receipt)
        self.assertEqual(actual['status'],'QUALIFICATION_TIMEOUT')
        self.assertEqual(actual['returncode'],-9)
        self.assertTrue(actual['timed_out'])
        self.assertTrue(actual['cleanup']['complete'])
        self.assertTrue(actual['cleanup']['observed_echild'])
        self.assertEqual(actual['cleanup']['remaining_direct_children'],[])
        original=v.document(request)
        self.assertEqual(original['deadline_ns']-original['started_ns'],1_000_000_000)
        with self.assertRaises(ValueError) as caught:
            v.validate_owner(returned,request,receipt,**arguments)
        reason=caught.exception.args[0]['actual completed owner required']
        self.assertEqual(reason,{'status':'QUALIFICATION_TIMEOUT','returncode':-9,'timed_out':True,
          'supervisor_returncode':1,'qualification_seconds':1,'cleanup_seconds':3,
          'request_sha256':v.digest(request),'receipt_sha256':v.digest(receipt)})
    def test_actual_nonzero_exit_preserves_its_bound_receipt_diagnostic(self):
        returned,request,receipt,arguments=self.diagnostic_owner('raise SystemExit(7)')
        self.assertEqual(v.document(receipt)['status'],'QUALIFICATION_FAILED')
        self.assertEqual(returned['returncode'],7)
        with self.assertRaises(ValueError) as caught:
            v.validate_owner(returned,request,receipt,**arguments)
        reason=caught.exception.args[0]['actual completed owner required']
        self.assertEqual(reason['status'],'QUALIFICATION_FAILED')
        self.assertEqual(reason['returncode'],7)
        self.assertIs(reason['timed_out'],False)
        self.assertEqual(reason['request_sha256'],v.digest(request))
        self.assertEqual(reason['receipt_sha256'],v.digest(receipt))
    def test_failure_diagnostic_requires_exact_returned_receipt_first(self):
        returned,request,receipt,arguments=self.diagnostic_owner('raise SystemExit(7)')
        variants=[]
        for name in ('events','status','receipt_sha256','supervisor_returncode'):
            changed=copy.deepcopy(returned);changed.pop(name);variants.append(changed)
        changed=copy.deepcopy(returned);changed['unreviewed']=True;variants.append(changed)
        changed=copy.deepcopy(returned);changed['returncode']=0;variants.append(changed)
        changed=copy.deepcopy(returned);changed['receipt_sha256']='0'*64;variants.append(changed)
        for changed in variants:
            with self.subTest(changed=changed),self.assertRaisesRegex(ValueError,
                    '^full persisted receipt and exact two returned fields required$'):
                v.validate_owner(changed,request,receipt,**arguments)
    def test_failure_diagnostic_requires_original_request_identity_first(self):
        returned,request,receipt,arguments=self.diagnostic_owner('raise SystemExit(7)')
        original=v.document(request)
        variants=[]
        for key,value in (('command',['/unselected']),('cwd','/another'),
                          ('qualification_seconds',21),('cleanup_seconds',4),
                          ('implementation_sha256','0'*64)):
            changed=copy.deepcopy(original);changed[key]=value;variants.append(changed)
        for changed in variants:
            with self.subTest(changed=changed),self.assertRaisesRegex(ValueError,
                    'owner argv/environment/path/implementation/budget differs'):
                v.validate_owner(returned,v.wire(changed),receipt,**arguments)
    def test_completed_receipt_with_supervisor_failure_is_not_promoted(self):
        returned,request,receipt,arguments=self.diagnostic_owner('pass')
        self.assertEqual(v.document(receipt)['status'],'OWNED_PROCESS_COMPLETED')
        self.assertEqual(returned['supervisor_returncode'],0)
        relation=v.validate_owner(returned,request,receipt,**arguments)
        self.assertEqual(relation['receipt_sha256'],v.digest(receipt))
        changed=copy.deepcopy(returned);changed['supervisor_returncode']=1
        with self.assertRaises(ValueError) as caught:
            v.validate_owner(changed,request,receipt,**arguments)
        reason=caught.exception.args[0]['actual completed owner required']
        self.assertEqual(reason['status'],'OWNED_PROCESS_COMPLETED')
        self.assertEqual(reason['supervisor_returncode'],1)
        self.assertEqual(reason['returncode'],0)
    def test_failure_diagnostic_requires_persisted_request_binding(self):
        returned,request,receipt,arguments=self.diagnostic_owner('raise SystemExit(7)')
        actual=v.document(receipt)
        for key,value in (('schema','wrong'),('request_sha256','0'*64),
                          ('implementation_sha256','0'*64),('parent_pid',actual['parent_pid']+1),
                          ('qualification_seconds',21),('cleanup_seconds',4)):
            changed=copy.deepcopy(actual);changed[key]=value;raw=v.wire(changed)
            bound={**changed,'supervisor_returncode':returned['supervisor_returncode'],
                   'receipt_sha256':v.digest(raw)}
            with self.subTest(field=key),self.assertRaisesRegex(ValueError,
                    '^persisted owner receipt binding differs$'):
                v.validate_owner(bound,request,raw,**arguments)
    def test_completed_owner_semantic_and_cleanup_guards_remain_strict(self):
        returned,request,receipt,arguments=self.diagnostic_owner('pass')
        actual=v.document(receipt);variants=[]
        for key,value in (('schema','wrong'),('status','QUALIFICATION_TIMEOUT'),('returncode',7),
                          ('timed_out',True),('exit_observed_before_deadline',False),
                          ('qualification_started',False),('subreaper_enabled',False),
                          ('event_overflow',True),('interrupted_signals',[15]),('owner_error','injected')):
            changed=copy.deepcopy(actual);changed[key]=value;variants.append(changed)
        for key,value in (('attempted',False),('complete',False),('observed_echild',False),
                          ('leader_reaped',False),('deadline_exceeded',True),('errors',['injected']),
                          ('remaining_direct_children',[1]),('elapsed_ns',3_000_000_000)):
            changed=copy.deepcopy(actual);changed['cleanup'][key]=value;variants.append(changed)
        for changed in variants:
            raw=v.wire(changed);bound={**changed,'supervisor_returncode':0,'receipt_sha256':v.digest(raw)}
            with self.subTest(changed=changed),self.assertRaises(ValueError):
                v.validate_owner(bound,request,raw,**arguments)

if __name__=='__main__':unittest.main()

"""Finite source admission controls; no native owner or installation is run."""
import ast
import copy
from pathlib import Path
from types import SimpleNamespace
import unittest

from tools import hia_current_release_source_view as v

ROOT = Path(__file__).resolve().parents[1]
BOOT = 'examples/hia_bootstrap/'
MISSING = (
    'release_build_entry.hepta', 'release_build_entry_bind.hepta', 'release_build_entry_packer.hepta',
    'worker_install_entry.hepta', 'worker_install_entry_bind.hepta', 'worker_install_entry_packer.hepta',
    'source_release_kit.hepta', 'source_release_member_plan.hepta', 'source_release_stage_plan.hepta',
    'source_compiler_manifest.hepta',
)
MISSING = tuple(BOOT + name for name in MISSING) + (
    'tools/hia_direct_call_syscalls.S', 'tools/hia_job_receipt_syscalls.S',
    'tools/hia_scalar_reference_syscalls.S',
)

def assignments(path):
    return {node.targets[0].id: node.value for node in ast.parse(path.read_bytes()).body
      if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)}


def owner_model():
    source = assignments(ROOT/'tools/generate_hia_release_owner.py')
    text = {key.value: value.value for key, value in zip(source['TEXT'].keys, source['TEXT'].values)
      if isinstance(key, ast.Constant) and isinstance(value, ast.Constant) and type(value.value) is bytes}
    declarations = assignments(ROOT/'tools/hia_worker_installation_declarations.py')
    roles = {ast.literal_eval(key): (None, None, ast.literal_eval(value.elts[2]), None, None)
      for key, value in zip(declarations['DIRECT_CALL_ROLES'].keys, declarations['DIRECT_CALL_ROLES'].values)}
    variants = assignments(ROOT/'tools/build_hia_agent_batch_commit.py')['VARIANTS']
    variants = {ast.literal_eval(key): tuple(ast.literal_eval(part) for part in value.elts[:4]) + (None,)
      for key, value in zip(variants.keys, variants.values)}
    return SimpleNamespace(TEXT=text, POLICY=ast.literal_eval(source['POLICY']),
      DAG_POLICY=ast.literal_eval(source['DAG_POLICY']), RESOURCES=ast.literal_eval(source['RESOURCES']),
      RELEASE_DAGS=('capture_fixture', 'consume_fixture'), ROLES=roles, VARIANTS=variants,
      REFERENCE_CLI_ADAPTER=ast.literal_eval(declarations['REFERENCE_CLI_ADAPTER']))


class NativeCaptureClosureControls(unittest.TestCase):
    def setUp(self):
        self.owner = owner_model()
        self.plan = {'schema':'hepta.hia.release-source-plan.v1',
          'member_recipe':BOOT+'current_selected_release_member_sources.tsv',
          'stage_paths':[BOOT+'release_stage_'+x+'.hiastd' for x in self.owner.RELEASE_DAGS]}
        self.owner.TEXT['RECIPE_PATH'] = self.plan['member_recipe'].encode()
        self.members = [BOOT+'member_a.hepta', BOOT+'member_a_packer.hepta']
        self.graph = {'stages':[{'stage':path, 'captures':[]} for path in self.plan['stage_paths']]}

    def requirements(self):
        return v.native_capture_requirements(self.owner, self.plan, self.members, self.graph)

    def materials(self, requirements):
        return {name:{'authority_domain':'core-source'} for name in requirements['required_paths']}

    def test_actual_thirteen_missing_sources_are_required(self):
        result = self.requirements()
        self.assertTrue(set(MISSING) <= set(result['required_paths']))
        self.assertEqual(result['indexed_capture_sites'], 5)
        self.assertIs(result['execution_authorized'], False)

    def test_complete_capture_domain_is_admitted(self):
        result = self.requirements()
        v.require_native_capture_materials(result, self.materials(result))

    def test_each_actual_missing_capture_is_rejected(self):
        result = self.requirements()
        for name in MISSING:
            with self.subTest(path=name):
                materials = self.materials(result); del materials[name]
                with self.assertRaises(ValueError) as caught:
                    v.require_native_capture_materials(result, materials)
                self.assertEqual(caught.exception.args[0], {'missing_native_owner_capture_sources':[name]})

    def test_all_missing_captures_are_reported_together(self):
        result = self.requirements(); materials = self.materials(result)
        for name in MISSING: del materials[name]
        with self.assertRaises(ValueError) as caught:
            v.require_native_capture_materials(result, materials)
        self.assertEqual(caught.exception.args[0], {'missing_native_owner_capture_sources':sorted(MISSING)})

    def test_fixed_capture_cannot_be_prepared_product(self):
        result = self.requirements(); materials = self.materials(result)
        materials[MISSING[0]]['authority_domain'] = 'prepared-product'
        with self.assertRaises(ValueError): v.require_native_capture_materials(result, materials)

    def test_authored_capture_retains_its_distinct_authority(self):
        result = self.requirements(); materials = self.materials(result)
        materials[MISSING[0]]['authority_domain'] = 'generated-native-recipe'
        v.require_native_capture_materials(result, materials)

    def test_actual_stage_product_capture_is_retained(self):
        name = 'prepared_products/service/native.bin'
        self.graph['stages'][0]['captures'] = [{'alias':'native', 'source':name}]
        result = self.requirements(); materials = self.materials(result)
        materials[name]['authority_domain'] = 'prepared-product'
        v.require_native_capture_materials(result, materials)
        del materials[name]
        with self.assertRaises(ValueError): v.require_native_capture_materials(result, materials)

    def test_new_resource_and_member_are_derived_from_actual_tables(self):
        resource = 'docs/new_complete_resource.json'
        member = BOOT+'new_member.hepta'
        self.owner.RESOURCES += (resource,)
        self.members.append(member)
        result = self.requirements()
        self.assertIn(resource, result['domains']['resources'])
        self.assertIn(member, result['domains']['members'])
        materials = self.materials(result); del materials[resource]
        with self.assertRaises(ValueError): v.require_native_capture_materials(result, materials)

    def test_new_current_binding_adapter_is_not_hidden_by_old_count(self):
        name = 'tools/new_current_binding.S'
        self.owner.ROLES['new-kind'] = (None, None, name, 0, None)
        result = self.requirements(); self.assertIn(name, result['domains']['bindings'])
        materials = self.materials(result); del materials[name]
        with self.assertRaises(ValueError): v.require_native_capture_materials(result, materials)

    def test_new_agent_binding_adapter_is_required(self):
        name = 'tools/new_agent_binding.S'
        self.owner.VARIANTS['new'] = ('hia-new', b'TAG00001', BOOT+'packer.hepta', name, {})
        self.assertIn(name, self.requirements()['domains']['bindings'])

    def test_actual_stage_count_is_not_fixed(self):
        self.owner.RELEASE_DAGS += ('later_fixture',)
        path = BOOT+'release_stage_later_fixture.hiastd'
        self.plan['stage_paths'].append(path)
        self.graph['stages'].append({'stage':path, 'captures':[]})
        result = self.requirements()
        self.assertEqual(result['domains']['stages'], sorted(self.plan['stage_paths']))

    def test_original_31_stage_limit_remains(self):
        self.owner.RELEASE_DAGS = tuple('s'+str(n) for n in range(32))
        self.plan['stage_paths'] = [BOOT+'release_stage_'+n+'.hiastd' for n in self.owner.RELEASE_DAGS]
        self.graph['stages'] = [{'stage':p,'captures':[]} for p in self.plan['stage_paths']]
        with self.assertRaises(ValueError): self.requirements()

    def test_stage_order_and_configured_member_table_must_match(self):
        self.graph['stages'].reverse()
        with self.assertRaises(ValueError): self.requirements()
        self.graph['stages'].reverse()
        self.owner.TEXT['RECIPE_PATH'] = (BOOT+'another_table.tsv').encode()
        with self.assertRaises(ValueError): self.requirements()

    def test_fixed_text_change_adds_actual_new_path(self):
        self.owner.TEXT['ENTRY_POLICY'] = b'new_release_entry.hepta'
        self.assertIn(BOOT+'new_release_entry.hepta', self.requirements()['required_paths'])

    def test_capture_path_length_constant_cannot_diverge(self):
        old = 'C_ENTRY_POLICY, L_ENTRY_POLICY'
        self.assertEqual(self.owner.POLICY.count(old), 1)
        self.owner.POLICY = self.owner.POLICY.replace(old, 'C_ENTRY_POLICY, L_SHA_SOURCE')
        with self.assertRaises(ValueError): self.requirements()

    def test_changed_capture_helper_is_rejected(self):
        old = '530000 + L_CORE_PREFIX, source, count'
        self.assertEqual(self.owner.POLICY.count(old), 1)
        self.owner.POLICY = self.owner.POLICY.replace(old, '530001 + L_CORE_PREFIX, source, count')
        with self.assertRaises(ValueError): self.requirements()

    def test_unknown_capture_indirection_is_rejected(self):
        self.owner.POLICY += '\n\ndef unreviewed(s:readbuf, w:mutbuf) -> u64:\n    return capture_one(s, w, get(w, 800), get(w, 808), C_DATA_ALIAS, L_DATA_ALIAS, MAGIC_RAW)\n'
        with self.assertRaises(ValueError): self.requirements()

    def test_unknown_capture_operation_is_rejected(self):
        self.owner.POLICY += '\n\ndef unreviewed(s:readbuf, w:mutbuf) -> u64:\n    return capture_new(s, w)\n'
        with self.assertRaises(ValueError): self.requirements()

    def test_noncanonical_logical_capture_names_are_rejected(self):
        for value in (b'../escape', b'/absolute', b'name\0trailer', b''):
            with self.subTest(value=value):
                self.owner.TEXT['ENTRY_POLICY'] = value
                with self.assertRaises((ValueError, UnicodeError)): self.requirements()

    def test_actual_current_cold_projection_is_included(self):
        from tools.hia_release_current_cold import project_cold_policy
        for count in (1, 2762, 4096):
            with self.subTest(count=count):
                owner = copy.deepcopy(self.owner)
                owner.POLICY = project_cold_policy(owner.POLICY, count)
                owner.TEXT['CURRENT_INVENTORY_POLICY'] = b'source_current_release_inventory.hepta'
                result = v.native_capture_requirements(owner, self.plan, self.members, self.graph)
                self.assertIn(BOOT+'source_current_release_inventory.hepta', result['required_paths'])


def current_worker_model(base):
    """Execute the exact current composition functions over explicit test inputs."""
    import re
    import struct
    from types import ModuleType
    path = ROOT/'tools/generate_hia_worker_install_owner.py'
    source = path.read_bytes(); tree = ast.parse(source)
    names = {'STAGES','TEXT','WORKER_POLICY','WORKER_DAG','WORKER_RUNNER_CHILD'}
    definitions = set(v._WORKER_AUTHOR_AST_SHA256)
    body = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name in definitions]
    namespace = ModuleType('capture_control_current_worker')
    namespace.__dict__.update(base=base, ast=ast, re=re, struct=struct, Path=Path, ROOT=ROOT)
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            if node.targets[0].id in names:
                namespace.__dict__[node.targets[0].id] = ast.literal_eval(node.value)
    exec(compile(ast.Module(body=body, type_ignores=[]), str(path), 'exec'), namespace.__dict__)
    return namespace, source


def captured_worker_recipe(index, *, extended=False, retained=False):
    import struct
    from tools.hia_native_worker_recipe import NativeWorkerRecipe, capture_payload
    from tools.hia_worker_installation_declarations import RELEASE_ALIASES
    path = BOOT+'worker_capture_fixture_'+str(index)+'.hepta'
    if not extended and not retained:
        recipe = NativeWorkerRecipe()
        value = recipe.capture({'fixture.hepta':path})
        recipe.publish('worker-fixture-'+str(index), value)
        recipe.release_dead_views()
        return recipe.binary()
    nodes = [(1,1,(int.from_bytes(b'HIANAM01','little'),),capture_payload({'fixture.hepta':path}))]
    if retained:
        nodes.extend(((21,0,(1,),b'worker-retained'),(22,0,(1,),b'')))
    else:
        nodes.extend((12,identity,(),b'') for identity in range(2,7))
        nodes.append((10,0,(2,3,1,2,3,4,5,6),b''))
        source, destination, mode = RELEASE_ALIASES[0]
        nodes.extend(((11,7,(),source.encode()),(13,8,(7,),b''),
          (23,0,(7,mode,8),(source+'\0'+destination).encode()),(22,0,tuple(range(1,9)),b'')))
    result = bytearray(struct.pack('<8s2Q',b'HIASTD01',len(nodes),1))
    for operation, identity, args, payload in nodes:
        result += struct.pack('<4Q',operation,identity,len(args),len(payload))
        result += struct.pack('<'+'Q'*len(args),*args)+payload
    return bytes(result)


class RawCaptureCallerControls(unittest.TestCase):
    def setUp(self):
        self.case = NativeCaptureClosureControls(); self.case.setUp()

    def test_new_raw_request_caller_is_rejected(self):
        self.case.owner.POLICY += '\n\ndef extra(o:mutbuf, w:mutbuf) -> u32:\n    return capture_request(o, w, get(w, 800), 900)\n'
        with self.assertRaises(ValueError): self.case.requirements()

    def test_new_raw_begin_caller_is_rejected(self):
        self.case.owner.POLICY += '\n\ndef extra(s:readbuf, w:mutbuf) -> u64:\n    return capture_begin(s, w, MAGIC_RAW, 1)\n'
        with self.assertRaises(ValueError): self.case.requirements()

    def test_changed_complete_raw_helpers_are_rejected(self):
        for before, after in (('put(w, 393240, count)','put(w, 393240, count + 1)'),
          ('put(w, 1064, after)','put(w, 1064, after + 1)')):
            with self.subTest(anchor=before):
                owner = copy.deepcopy(self.case.owner)
                self.assertEqual(owner.POLICY.count(before),1)
                owner.POLICY = owner.POLICY.replace(before,after)
                with self.assertRaises(ValueError):
                    v.native_capture_requirements(owner,self.case.plan,self.case.members,self.case.graph)

    def test_existing_raw_request_cannot_select_an_unmodelled_buffer(self):
        before='capture_request(o, w, at - 393216, 4501)'
        self.assertEqual(self.case.owner.POLICY.count(before),1)
        self.case.owner.POLICY=self.case.owner.POLICY.replace(before,'capture_request(o, w, get(w, 800), 4501)')
        with self.assertRaises(ValueError): self.case.requirements()

    def test_capture_alias_and_attribute_callees_are_rejected(self):
        for body in ('alias = capture_request\n    return 0','return aliases.capture_request(o, w, 8, 900)'):
            with self.subTest(body=body):
                owner=copy.deepcopy(self.case.owner)
                owner.POLICY+='\n\ndef extra(o:mutbuf, w:mutbuf) -> u32:\n    '+body+'\n'
                with self.assertRaises(ValueError):
                    v.native_capture_requirements(owner,self.case.plan,self.case.members,self.case.graph)

    def test_duplicate_raw_call_is_not_collapsed(self):
        before='    return capture_request(o, w, at - 393216, 4501)'
        self.assertEqual(self.case.owner.POLICY.count(before),1)
        self.case.owner.POLICY=self.case.owner.POLICY.replace(before,before+'\n'+before)
        with self.assertRaises(ValueError): self.case.requirements()

    def test_raw_call_order_is_not_sorted(self):
        before='capture_begin(s, w, MAGIC_AUDIT, count)'
        after='capture_request(o, w, at - 393216, 4501)'
        source=self.case.owner.POLICY
        self.assertEqual(source.count(before),1); self.assertEqual(source.count(after),1)
        self.case.owner.POLICY=source.replace(before,'RAW_SWAP').replace(after,before).replace('RAW_SWAP',after)
        with self.assertRaises(ValueError): self.case.requirements()

    def test_current_cold_raw_variant_has_no_extra_optional_call(self):
        from tools.hia_release_current_cold import project_cold_policy
        self.case.owner.POLICY=project_cold_policy(self.case.owner.POLICY,2762)
        self.case.owner.TEXT['CURRENT_INVENTORY_POLICY']=b'source_current_release_inventory.hepta'
        self.case.requirements()
        before='capture_request(o, w, at - 393216, 4501)'
        self.case.owner.POLICY=self.case.owner.POLICY.replace(before,before.replace('4501','4502'))
        with self.assertRaises(ValueError): self.case.requirements()


class WorkerCaptureClosureControls(unittest.TestCase):
    def setUp(self):
        from tools.hia_worker_installation_declarations import protocol
        from tools.hia_worker_install_recipe_admission import decode_installation_recipe
        self.case=NativeCaptureClosureControls(); self.case.setUp()
        self.worker,self.source=current_worker_model(self.case.owner)
        self.protocol=protocol('03'); self.decoder=decode_installation_recipe

    def worker_requirements(self):
        return v.native_worker_capture_requirements(self.case.owner,self.worker,self.source,self.protocol)

    def stages(self, requirements):
        return {path:captured_worker_recipe(i,extended=i==0,retained=i==1)
          for i,path in enumerate(requirements['stage_paths'])}

    def complete(self):
        worker=self.worker_requirements()
        worker=v.worker_stage_capture_requirements(worker,self.stages(worker),self.decoder)
        return v.complete_native_capture_requirements(self.case.requirements(),worker)

    def test_complete_fifteen_missing_sources_and_both_domains(self):
        result=self.complete()
        missing=(*MISSING,BOOT+'worker_config_bind.hepta',BOOT+'worker_config_bind_packer.hepta')
        self.assertEqual(len(missing),15)
        self.assertTrue(set(missing)<=set(result['required_paths']))
        self.assertEqual(len(result['worker']['stage_paths']),17)
        self.assertEqual(len(result['domains']['stages']),2)
        self.assertFalse(set(result['worker']['stage_paths'])&set(result['domains']['stages']))
        v.require_native_capture_materials(result,self.case.materials(result))
        self.assertIs(result['execution_authorized'],False)

    def test_each_fifteen_missing_source_is_rejected(self):
        result=self.complete()
        for name in (*MISSING,BOOT+'worker_config_bind.hepta',BOOT+'worker_config_bind_packer.hepta'):
            with self.subTest(path=name):
                materials=self.case.materials(result);del materials[name]
                with self.assertRaises(ValueError) as caught:v.require_native_capture_materials(result,materials)
                self.assertEqual(caught.exception.args[0],{'missing_native_owner_capture_sources':[name]})

    def test_all_fifteen_missing_sources_are_reported_together(self):
        result=self.complete(); materials=self.case.materials(result)
        missing=(*MISSING,BOOT+'worker_config_bind.hepta',BOOT+'worker_config_bind_packer.hepta')
        for name in missing:del materials[name]
        with self.assertRaises(ValueError) as caught:v.require_native_capture_materials(result,materials)
        self.assertEqual(caught.exception.args[0],{'missing_native_owner_capture_sources':sorted(missing)})

    def test_actual_ordered_worker_table_and_declared_stem(self):
        result=self.worker_requirements()
        expected=[BOOT+self.protocol.install_stem+'_'+kind+'.hiastd' for kind in self.worker.STAGES]
        self.assertEqual(result['stage_paths'],expected)
        self.assertEqual(result['constant_relation']['stage_table_offset'],1812000)
        self.assertEqual(result['constant_relation']['stage_count'],17)
        self.assertEqual(result['protocol']['options_magic'],'HIAWOP03')

    def test_each_worker_stage_is_mandatory(self):
        result=self.complete()
        for name in result['worker']['stage_paths']:
            with self.subTest(path=name):
                materials=self.case.materials(result);del materials[name]
                with self.assertRaises(ValueError):v.require_native_capture_materials(result,materials)

    def test_all_actual_worker_dags_are_decoded_with_extensions(self):
        from tools.hia_release_prelude_recipe import decode_prelude
        result=self.worker_requirements(); stages=self.stages(result)
        with self.assertRaises(ValueError):decode_prelude(stages[result['stage_paths'][0]])
        decoded=v.worker_stage_capture_requirements(result,stages,self.decoder)
        self.assertEqual([row['stage'] for row in decoded['stage_graph']],result['stage_paths'])
        self.assertEqual(len(decoded['stage_captures']),17)
        operations=set()
        for raw in stages.values():operations.update(row[0] for row in self.decoder(raw)['nodes'])
        self.assertTrue({10,20,21,22,23}<=operations)

    def test_complete_stage_set_and_unknown_operation_are_rejected(self):
        result=self.worker_requirements(); stages=self.stages(result); first=result['stage_paths'][0]
        missing=dict(stages); del missing[first]
        with self.assertRaises(ValueError):v.worker_stage_capture_requirements(result,missing,self.decoder)
        unknown=dict(stages);raw=bytearray(unknown[first]);raw[24:32]=(99).to_bytes(8,'little');unknown[first]=bytes(raw)
        with self.assertRaises(ValueError):v.worker_stage_capture_requirements(result,unknown,self.decoder)
        trailing=dict(stages);trailing[first]+=b'\0'
        with self.assertRaises(ValueError):v.worker_stage_capture_requirements(result,trailing,self.decoder)

    def test_all_worker_stage_capture_gaps_are_reported_together(self):
        result=self.complete();materials=self.case.materials(result)
        names=result['domains']['worker_stage_captures']
        for name in names:del materials[name]
        with self.assertRaises(ValueError) as caught:v.require_native_capture_materials(result,materials)
        self.assertEqual(caught.exception.args[0],{'missing_native_owner_capture_sources':names})

    def test_worker_captures_require_original_source_authority(self):
        result=self.complete()
        for domain in ('worker_fixed','worker_stages','worker_stage_captures'):
            with self.subTest(domain=domain):
                materials=self.case.materials(result);name=result['domains'][domain][0]
                materials[name]['authority_domain']='prepared-product'
                with self.assertRaises(ValueError):v.require_native_capture_materials(result,materials)
                materials[name]['authority_domain']='generated-native-recipe'
                v.require_native_capture_materials(result,materials)

    def test_complete_worker_composition_function_changes_are_rejected(self):
        tree=ast.parse(self.source)
        for name in v._WORKER_AUTHOR_AST_SHA256:
            with self.subTest(function=name):
                changed=copy.deepcopy(tree)
                function=next(n for n in changed.body if isinstance(n,ast.FunctionDef) and n.name==name)
                function.body.append(ast.Pass());ast.fix_missing_locations(changed)
                with self.assertRaises(ValueError):
                    v.native_worker_capture_requirements(self.case.owner,self.worker,ast.unparse(changed).encode(),self.protocol)

    def test_worker_raw_capture_addition_and_alias_are_rejected(self):
        for body in ('return capture_request(o, w, get(w, 800), 900)',
          'alias = capture_kit\n    return 0'):
            with self.subTest(body=body):
                worker,_=current_worker_model(self.case.owner)
                worker.WORKER_POLICY+='\n\ndef added(o:mutbuf, w:mutbuf) -> u32:\n    '+body+'\n'
                with self.assertRaises(ValueError):
                    v.native_worker_capture_requirements(self.case.owner,worker,self.source,self.protocol)

    def test_worker_configuration_and_result_full_bodies_are_bound(self):
        for before,after in (('put(w, 1800640, get(w, 144))','put(w, 1800640, get(w, 144) + 1)'),
          ('return finish(o, w, 0)','return finish(o, w, 1)')):
            with self.subTest(anchor=before):
                worker,_=current_worker_model(self.case.owner)
                self.assertEqual(worker.WORKER_POLICY.count(before),1)
                worker.WORKER_POLICY=worker.WORKER_POLICY.replace(before,after)
                with self.assertRaises(ValueError):
                    v.native_worker_capture_requirements(self.case.owner,worker,self.source,self.protocol)

    def test_worker_capture_length_and_path_are_strict(self):
        worker,_=current_worker_model(self.case.owner)
        worker.WORKER_POLICY=worker.WORKER_POLICY.replace('W_C_CONFIG_POLICY, W_L_CONFIG_POLICY','W_C_CONFIG_POLICY, W_L_CONFIG_JSON')
        with self.assertRaises(ValueError):v.native_worker_capture_requirements(self.case.owner,worker,self.source,self.protocol)
        for value in (b'../escape',b'/absolute',b'bad\0suffix',b''):
            with self.subTest(value=value):
                worker,_=current_worker_model(self.case.owner);worker.TEXT['CONFIG_POLICY']=value
                with self.assertRaises(ValueError):
                    v.native_worker_capture_requirements(self.case.owner,worker,self.source,self.protocol)

    def test_worker_stage_constants_cannot_change_bytes_or_extent(self):
        original=self.worker.constant_source
        for changed in ('pointer','size','body'):
            with self.subTest(changed=changed):
                def broken(number):
                    words,body=original(number)
                    if changed=='pointer':words['W_C_STAGE_0']+=8
                    elif changed=='size':words['W_L_STAGE_0']+=1
                    else:body=body.replace('put(w, 1812000,','put(w, 1812001,')
                    return words,body
                self.worker.constant_source=broken
                with self.assertRaises(ValueError):self.worker_requirements()
        self.worker.constant_source=original

    def test_worker_stage_pointer_partial_overwrite_is_rejected(self):
        original=self.worker.constant_source
        def overlapping(number):
            words,body=original(number)
            lines=body.splitlines(keepends=True)
            matches=[i for i,line in enumerate(lines) if line.lstrip().startswith('put(w, 1812000,')]
            self.assertEqual(len(matches),1)
            lines.insert(matches[0]+1,'    put(w, 1812004, 0)\n')
            return words,''.join(lines)
        self.worker.constant_source=overlapping
        with self.assertRaisesRegex(ValueError,'scalar byte ranges overlap'):
            self.worker_requirements()

    def test_worker_protocol_and_stage_domain_do_not_expand_release_limit(self):
        for protocol in (SimpleNamespace(number='01',options_magic=b'HIAWOP01',install_stem='worker_install'),
          SimpleNamespace(number='03',options_magic=b'HIAWOP03',install_stem='other')):
            with self.subTest(protocol=protocol):
                with self.assertRaises(ValueError):
                    v.native_worker_capture_requirements(self.case.owner,self.worker,self.source,protocol)
        for stages in (self.worker.STAGES[:-1],self.worker.STAGES+(self.worker.STAGES[0],),
          self.worker.STAGES[:-1]+(self.worker.STAGES[0],)):
            with self.subTest(stages=stages):
                worker,_=current_worker_model(self.case.owner);worker.STAGES=stages
                with self.assertRaises(ValueError):
                    v.native_worker_capture_requirements(self.case.owner,worker,self.source,self.protocol)

    def test_current_cold_projection_is_present_in_worker_composition(self):
        from tools.hia_release_current_cold import project_cold_policy
        self.case.owner.POLICY=project_cold_policy(self.case.owner.POLICY,2762)
        self.case.owner.TEXT['CURRENT_INVENTORY_POLICY']=b'source_current_release_inventory.hepta'
        result=self.complete()
        self.assertIn(BOOT+'source_current_release_inventory.hepta',result['required_paths'])
        self.assertEqual(len(result['worker']['stage_graph']),17)

    def test_worker_constants_and_aliases_use_current_declarations(self):
        from tools.hia_worker_installation_declarations import CONTROLLER_ROLES, RELEASE_ALIASES, ALL_WORKSPACE_ALIASES
        words,_=self.worker.constant_source('03')
        self.assertEqual(words['W_CONTROLLER_ROLE_COUNT'],len(CONTROLLER_ROLES))
        self.assertEqual(words['W_CONTROLLER_INPUT_COUNT'],len(CONTROLLER_ROLES)+3)
        self.assertEqual(len(RELEASE_ALIASES)+len(ALL_WORKSPACE_ALIASES),6)
        result=self.complete()
        self.assertEqual(result['worker']['stage_graph'][0]['imports'],[RELEASE_ALIASES[0][0]])



if __name__ == '__main__':
    unittest.main()

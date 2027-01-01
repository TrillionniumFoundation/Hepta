"""Source controls for the complete new call native qualification candidate.

These controls never execute HIA VM, load a native image, or claim an original
owner terminal. Negative observed fixtures below are deliberately synthetic
and can only reach rejection. The parent sequencing test mocks checkout
admission and cannot grant native qualification.
"""
from __future__ import annotations
import ast,base64,copy,json,os,sys,tempfile,unittest
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
from tools import hia_core_call_result_native_cases as cases
from tools import qualify_hia_core_call_result as qualifier
from hepta import hia_core_call_result as component
from hepta import hia_program
ROOT=Path(__file__).resolve().parents[1]
HEAD='9a26894ff9da20a9da97e616205b28c9f58c65ad'
AST_PINS={
  "tools/hia_core_call_result_native_child.py": {
    "image_identity": "04bffc190e8796af46f2729e2237761d23cf056ebc74e309067f81ed3dba374e",
    "no_host": "64870555e93be848e08f53a27df08de879dbd92e85a2a39af2d7d13682b186f1",
    "observed_ffi": "355c712428caf0efd0eff4a09a431e93304d206b087a1fcc41e27c9c56e9c6a9",
    "retained_tuple": "afadffef1448d41a93e9cd8eeaf6f4853e62209d3bdf7495fd9db40d7f2d1db3",
    "verify_binding": "803f467e81542a60c955e62cafb0ed364dbd88c2a96593c87f10c0e54f534b3f"
  },
  "tools/qualify_hia_core_call_result.py": {
    "_context": "33b3412eec9fa947f31fc75dfdcdcf51d05162f153f63cee11b4eadbd30bcc86",
    "_git": "99963137af63f55099af732c0c8da0068aefd742224926bb85bd908a6cafe7bd",
    "native_child_context": "911bb45d4df7326bcd4c52ba54a39ee953a414c5bf18258e68bd2c52cf58b6d1",
    "physical": "6b2789277d03bc770dc4815f44a986adbb389a3f1418b9c167864727f2b007a9",
    "source_snapshot": "cd9448a0f76e63f0fe8eadbab87809002d89d10b15ffa62c9a041145ecbd2ab6"
  }
}
TOTALS={'matrix_inputs':481,'retained_inputs':87,'new_inputs':394,
        'source_tests':12,'groups':17,'private_vm_calls':489,
        'observations':540,'native_executions':0}
def forbidden(*args,**kwargs):
    raise AssertionError('forbidden input policy, VM, or native execution')
def negative_header():
    # It intentionally has no observed producer state, no owner receipts and
    # no usable expected diagnostics. Every test mutates an admission field.
    return {'schema':'hepta.hia.core-call-result-native-reference.v1',
      'status':'COMPLETE_NEW_CALL_SOURCE_VM_RECONCILED',
      'source_fixture_sha256':cases.FROZEN_CASES_SHA256,
      'hia_sha256':cases.HIA_SHA256,'source_base_commit':HEAD,
      'totals':dict(TOTALS),'rows':[None]*481,
      'synthetic_negative_source_control':True}
class CoreCallResultQualificationSourceTests(unittest.TestCase):
    def _reject_observed(self,value):
        wire=json.dumps(value,sort_keys=True,separators=(',',':')).encode()
        frozen=cases.frozen_matrix()
        with tempfile.TemporaryDirectory(prefix='hia-call-negative-source-')as name:
            root=Path(name);target=root/'tests/fixtures/hia_core_call_result_native_v1.json'
            target.parent.mkdir(parents=True);target.write_bytes(wire)
            with(patch.object(cases,'ROOT',root),
                 patch.object(cases,'OBSERVED_CASES_SHA256',sha256(wire).hexdigest()),
                 patch.object(cases,'frozen_matrix',return_value=frozen),
                 patch.object(hia_program,'verify_program',side_effect=forbidden)as verify):
                with self.assertRaises(AssertionError)as caught:
                    cases.build_groups()
                self.assertEqual(str(caught.exception),'')
                verify.assert_not_called()

    def test_01_all_qualification_sources_and_counters_are_bound(self):
        required={'hepta/hia_core_call_result.py','tools/generate_hia_core_call_result.py',
          'tools/generate_hia_core_flow_result.py','tools/hia_core_call_result_cases.py',
          'tests/test_hia_core_call_result.py','tests/test_hia_core_call_result_qualification.py',
          'examples/hia_bootstrap/core_call_result.hepta',
          'tests/fixtures/hia_core_flow_result_v1.json',
          'tests/fixtures/hia_core_call_result_v1.json',
          'tests/fixtures/hia_core_call_result_native_v1.json',
          'tools/qualify_hia_core_call_result.py',
          'tools/hia_core_call_result_native_cases.py',
          'tools/hia_core_call_result_native_child.py'}
        self.assertEqual(set(qualifier.QUALIFIED_SOURCE_FILES),required)
        self.assertEqual(len(qualifier.QUALIFIED_SOURCE_FILES),len(required))
        self.assertEqual((qualifier.EXPECTED_FIXTURES,qualifier.EXPECTED_GROUPS,
          qualifier.PROTOCOL_OBSERVATIONS,qualifier.PROTOCOL_NATIVE_CALLS),(481,17,70,13))
        self.assertEqual(sha256((ROOT/'examples/hia_bootstrap/core_call_result.hepta').read_bytes()).hexdigest(),
          cases.HIA_SHA256)
        self.assertEqual(cases.HIA_SHA256,
          'ec837bcb0d0c697638e0bd537228d7a6803cd810d2919e8609ded90901b2d177')

    def test_02_missing_observed_fixture_refuses_before_read_or_input_policy(self):
        with(patch.object(cases,'OBSERVED_CASES_SHA256',None),
             patch.object(cases,'frozen_matrix',side_effect=forbidden)as frozen,
             patch.object(Path,'read_bytes',side_effect=forbidden)as reads,
             patch.object(hia_program,'verify_program',side_effect=forbidden)as verify):
            with self.assertRaisesRegex(ValueError,'complete new call source/VM observed fixture has not been frozen'):
                cases.build_groups()
            frozen.assert_not_called();reads.assert_not_called();verify.assert_not_called()

    def test_03_wrong_observed_hash_refuses_before_json_or_input_policy(self):
        frozen=cases.frozen_matrix()
        with tempfile.TemporaryDirectory(prefix='hia-call-hash-negative-')as name:
            root=Path(name);target=root/'tests/fixtures/hia_core_call_result_native_v1.json'
            target.parent.mkdir(parents=True);target.write_bytes(b'{unparsed')
            with(patch.object(cases,'ROOT',root),
                 patch.object(cases,'OBSERVED_CASES_SHA256','0'*64),
                 patch.object(cases,'frozen_matrix',return_value=frozen),
                 patch.object(cases.json,'loads',side_effect=forbidden)as decoder,
                 patch.object(hia_program,'verify_program',side_effect=forbidden)as verify):
                with self.assertRaises(AssertionError)as caught:cases.build_groups()
                self.assertEqual(str(caught.exception),'')
                decoder.assert_not_called();verify.assert_not_called()

    def test_04_incomplete_or_other_source_observed_record_refuses(self):
        changes=[('schema','other'),('status','UNKNOWN'),
          ('source_fixture_sha256','0'*64),('hia_sha256','0'*64),
          ('source_base_commit','0'*40),
          ('totals',{**TOTALS,'source_tests':4}),
          ('totals',{**TOTALS,'private_vm_calls':488}),
          ('totals',{**TOTALS,'native_executions':1}),
          ('rows',[]),('rows',[None]*480),('rows',[None]*482)]
        for field,value in changes:
            with self.subTest(field=field,value_length=len(value)if isinstance(value,list)else None):
                record=negative_header();record[field]=value;self._reject_observed(record)

    def test_05_observed_row_identity_precedes_input_reference_evaluation(self):
        first=cases.frozen_matrix()['rows'][0]
        for replacement in (
            {'label':'other-input','input_sha256':first['input_sha256']},
            {'label':first['label'],'input_sha256':'0'*64}):
            with self.subTest(replacement=replacement):
                record=negative_header();record['rows'][0]=replacement
                self._reject_observed(record)

    def test_06_full_matrix_protocol_and_tuple_denominators(self):
        frozen=cases.frozen_matrix();plan=cases.protocol_plan()
        self.assertEqual(len(frozen['rows']),481)
        self.assertEqual(len({r['label']for r in frozen['rows']}),481)
        self.assertEqual(len(plan['observation_labels']),70)
        self.assertEqual(len(plan['native_entry_labels']),13)
        self.assertEqual(len(plan['baselines']),7)
        self.assertEqual((2*len(frozen['rows'])+len(plan['native_entry_labels']),
                         2*len(frozen['rows'])+len(plan['observation_labels'])),(975,1032))
        self.assertEqual(len(plan['call_mutation_names']),16)
        self.assertTrue(set(plan['native_entry_labels'])<=set(plan['observation_labels']))
        for _,group,label in plan['baselines']:
            self.assertEqual(group,cases.fixture_group(label))
        related_lengths=[]
        for row in frozen['rows']:
            reference=row['reference_tuple']
            if reference is None:continue
            value={'type':reference[0],'code':reference[1],'message':reference[2],
                   'location':reference[3],'related_values':reference[4]}
            wire=cases.tuple_bytes(value)
            self.assertEqual(json.loads(wire),value)
            self.assertEqual(json.loads(wire)['location'],reference[3])
            self.assertEqual(json.loads(wire)['related_values'],reference[4])
            related_lengths.append(len(reference[4]))
        self.assertGreaterEqual(max(related_lengths),129)

    def test_07_parent_refusal_prevents_execute_in_mock_checkout_context(self):
        with tempfile.TemporaryDirectory(prefix='hia-call-main-negative-')as name:
            output=Path(name)/'output'
            with(patch.dict(os.environ,{},clear=True),
                 patch.object(qualifier.sys,'platform','linux'),
                 patch.object(qualifier.platform,'machine',return_value='x86_64'),
                 patch.object(qualifier,'source_snapshot',return_value={'mock_source_only':True}),
                 patch.object(qualifier,'_prepare',side_effect=lambda context:cases.build_groups())as prepare,
                 patch.object(qualifier,'_execute',side_effect=forbidden)as execute,
                 patch.object(cases,'OBSERVED_CASES_SHA256',None)):
                with self.assertRaisesRegex(ValueError,'complete new call source/VM observed fixture has not been frozen'):
                    qualifier.main(['--expected-commit',HEAD,'--output',str(output)])
                prepare.assert_called_once();execute.assert_not_called()

    def test_08_retained_source_ffi_tuple_and_owner_helpers_match_original_AST(self):
        # These retained pins include the empty list fields hidden by newer defaults.
        dump_options={'show_empty':True}if sys.version_info>=(3,13)else{}
        retained_nodes={}
        for path,functions in AST_PINS.items():
            # Only the component module/path spelling is normalized.
            source=(ROOT/path).read_text().replace('hia_core_call_result','hia_core_value_result')
            tree=ast.parse(source)
            actual={node.name:node for node in tree.body if isinstance(node,ast.FunctionDef)}
            retained_nodes[path]=actual
            for name,expected in functions.items():
                with self.subTest(path=path,function=name):
                    canonical=ast.dump(actual[name],include_attributes=False,**dump_options).encode()
                    self.assertEqual(sha256(canonical).hexdigest(),expected)

        # A serializer compatibility fix must still reject every changed guard.
        mutations=(
            ('tools/qualify_hia_core_call_result.py','physical','inode'),
            ('tools/qualify_hia_core_call_result.py','source_snapshot','alternates'),
            ('tools/hia_core_call_result_native_child.py','observed_ffi','owned_entry'),
            ('tools/hia_core_call_result_native_child.py','verify_binding','source_binding'),
        )
        for path,name,kind in mutations:
            with self.subTest(changed_helper=name,mutation=kind):
                node=copy.deepcopy(retained_nodes[path][name])
                if kind=='inode':
                    targets=[item for item in ast.walk(node)
                             if isinstance(item,ast.Attribute)and item.attr=='st_ino']
                    self.assertEqual(len(targets),1);targets[0].attr='st_dev'
                elif kind=='alternates':
                    targets=[item for item in ast.walk(node)
                             if isinstance(item,ast.Constant)and item.value=='objects/info/alternates']
                    self.assertEqual(len(targets),1);targets[0].value='objects/info/ignored'
                elif kind=='owned_entry':
                    targets=[item for item in ast.walk(node)
                             if isinstance(item,ast.Compare)and len(item.ops)==1
                             and isinstance(item.ops[0],ast.Is)
                             and isinstance(item.left,ast.Name)and item.left.id=='entry'
                             and len(item.comparators)==1
                             and isinstance(item.comparators[0],ast.Name)and item.comparators[0].id=='owned']
                    self.assertEqual(len(targets),1);targets[0].ops[0]=ast.IsNot()
                else:
                    targets=[item for item in ast.walk(node)
                             if isinstance(item,ast.Constant)and item.value=='source_sha256']
                    self.assertEqual(len(targets),1);targets[0].value='image_sha256'
                altered=ast.dump(node,include_attributes=False,**dump_options).encode()
                with self.assertRaises(AssertionError):
                    self.assertEqual(sha256(altered).hexdigest(),AST_PINS[path][name])

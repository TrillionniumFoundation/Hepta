"""Complete five-file source relation and actual current stage21 controls."""
from __future__ import annotations
import copy,json,os,struct,unittest
from pathlib import Path
from tools import hia_sidecar_callback_release_binding as binding
from tools.hia_native_toolchain_binding import parse_graph,encode_graph
ROOT=Path(__file__).resolve().parents[1]

class SidecarCallbackReleaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ctx=binding.context(ROOT)
        cls.record,cls.old,cls.sources,cls.old_sources,cls.captured=cls.ctx
        cls.outputs=binding._endpoints(cls.ctx)
        cls.before={**cls.old,**cls.old_sources}
        cls.actual={name:(ROOT/name).read_bytes() for name in binding.NATIVE_PATHS}
        if cls.outputs!=cls.actual:raise ValueError('complete five current endpoints required')
        cls.graph=parse_graph(cls.outputs[binding.RECIPE])
        cls.old_graph=parse_graph(cls.old[binding.RECIPE])
        path=Path(os.environ['HIA_SIDECAR_FINAL_NATIVE_REPORT'])
        cls.native_raw=path.read_bytes();cls.native=json.loads(cls.native_raw)
    def test_complete_five_predecessors_and_terminal_readback(self):
        read=lambda name:(ROOT/name).read_bytes()
        self.assertEqual(binding.predecessors(read,ROOT),self.before)
        self.assertEqual(set(binding.checked_relations(ROOT)),set(binding.NATIVE_PATHS))
        self.assertEqual(len(self.before),5)
    def test_complete_original_graph_and_twenty_literals(self):
        before=self.old_graph[1];after=self.graph[1]
        self.assertEqual(self.old_graph[0],1);self.assertEqual(self.graph[0],1)
        self.assertEqual(len(before),1250);self.assertEqual(len(after),1250)
        changed=[i for i,(a,b) in enumerate(zip(before,after,strict=True)) if a!=b]
        self.assertEqual(changed,[552,555,558,561,756,759,762,765,842,845,954,956,
            1218,1221,1225,1228,1234,1237,1245,1248])
        self.assertTrue(all(a[:3]==b[:3] for a,b in zip(before,after,strict=True)))
        self.assertTrue(all(after[i][0]==12 and len(after[i][3])==len(before[i][3]) for i in changed))
        self.assertEqual([n for n in before if n[0]==7],[n for n in after if n[0]==7])
        self.assertEqual(len(encode_graph(*self.graph)),71117)
    def test_all_forty_five_actual_native_modules_and_source_bytes(self):
        after=json.loads(self.outputs[binding.METADATA])
        self.assertEqual(set(after['source_files']),set(self.record['source_files']))
        self.assertEqual(len(after['modules']),45);self.assertEqual(len(after['source_files']),46)
        for path,identity in after['source_files'].items():
            self.assertEqual(binding.pin((ROOT/path).read_bytes()),identity)
        for row in after['modules']:
            actual=self.record['compiled'][row['path']]
            for key in ('source','flat','stats'):self.assertEqual(row[key],actual[key])
            self.assertGreaterEqual(len(self.record['compiled_calls'][row['path']]),2)
        self.assertEqual(after['component_inputs'],json.loads(self.old[binding.METADATA])['component_inputs'])
    def test_exact_abi_and_unaffected_native_products_retained(self):
        before=json.loads(self.old[binding.METADATA]);after=json.loads(self.outputs[binding.METADATA])
        self.assertEqual(sorted(before['exports']),sorted(after['exports']))
        self.assertEqual(before['mechanical_resources'][:9],after['mechanical_resources'][:9])
        self.assertEqual(after['algorithm_roles'],before['algorithm_roles'])
        for left,right in zip(before['native_construction_graph'],after['native_construction_graph'],strict=True):
            self.assertEqual(left['id'],right['id']);self.assertEqual(left['segments'],right['segments'])
            self.assertEqual(left['packer'],right['packer'])
            if left['id'] not in ('code','sidecar-object','sidecar-image'):self.assertEqual(left,right)
        for name,row in before['wrappers'].items():
            if name!='generation_sidecar_canonical_future_packer':self.assertEqual(row,after['wrappers'][name])
        self.assertEqual(after['source_bound_dynamic_imports'][:4],before['source_bound_dynamic_imports'][:4])
    def test_strict_current_physical_native_full_graph_executed(self):
        actual=self.native
        self.assertTrue(actual['passed']);self.assertTrue(actual['all_original_comparisons_passed'])
        self.assertFalse(actual['historical_source_substitutions']);self.assertFalse(actual['source_modified'])
        self.assertTrue(actual['complete_source_bytes_and_nine_identity_fields_unchanged'])
        self.assertEqual(len(actual['native_calls']),39)
        self.assertEqual(actual['graph'],binding.pin(self.outputs[binding.RECIPE]))
        self.assertEqual(actual['metadata'],binding.pin(self.outputs[binding.METADATA]))
        observed=actual['observation']
        self.assertEqual(observed['nodes'],1250);self.assertEqual(observed['original_publications'],1)
        self.assertEqual(len(observed['comparisons']),392);self.assertEqual(observed['literal_edits'],[])
        self.assertEqual(observed['publications'],json.loads(self.outputs[binding.METADATA])['products'])
        self.assertTrue(all(row['matched'] and row['left']==row['right'] for row in observed['comparisons']))
        for row in actual['native_calls']:
            self.assertEqual(row['returncode'],0);self.assertTrue(row['sealed_memfd'])
            self.assertEqual(row['environment'],{'PATH':''});self.assertLessEqual(row['elapsed_seconds'],120)
    def test_original_limits_and_whole_qualification_not_transferred(self):
        metadata=json.loads(self.outputs[binding.METADATA]);scope=metadata['sidecar_callback_successor']
        self.assertEqual((scope['private_request_bytes'],scope['private_result_bytes']),(128,256))
        self.assertEqual((scope['original_owner_functions_retained'],scope['other_carrier_groups_retained']),(40,9))
        self.assertFalse(scope['original_native_limits_changed'])
        for name in ('whole_cold_qualified','whole_release_qualified','whole_installed_qualified'):self.assertFalse(scope[name])
        for name in ('behavior_qualified','installed_final_graph_qualified','full_release_pass','production_activated'):self.assertFalse(metadata[name])
        self.assertEqual((self.native['budget_seconds'],self.native['per_native_call_seconds']),(1830,120))
        self.assertLessEqual(len(self.outputs[binding.METADATA]),1<<20)
    def test_complete_predecessor_refuses_unknown_source_or_metadata_bytes(self):
        for name in binding.NATIVE_PATHS:
            raw=self.outputs[name]
            changed=raw[:-1]+bytes([raw[-1]^1])
            with self.subTest(path=name),self.assertRaises(ValueError):
                binding.predecessor(name,changed,ROOT)
    def test_complete_graph_relation_refuses_a_changed_consumer(self):
        record=copy.deepcopy(self.record)
        record['actual_stage21_graph']['bindings'][0]['consumers'].append(1241)
        ctx=(record,*self.ctx[1:])
        with self.assertRaises(ValueError):binding._graph(ctx,self.outputs[binding.METADATA])
    def test_complete_graph_relation_refuses_an_unregistered_current_product(self):
        record=copy.deepcopy(self.record)
        record['actual_stage21_graph']['subjects']['owner_flat']['bytes']+=1
        ctx=(record,*self.ctx[1:])
        with self.assertRaises(ValueError):binding._graph(ctx,self.outputs[binding.METADATA])
    def test_physical_terminal_readback_refuses_source_drift(self):
        counts={}
        def read(name):
            counts[name]=counts.get(name,0)+1
            raw=(ROOT/name).read_bytes()
            if name==binding.admission.SOURCE and counts[name]>1:return raw+b'\n'
            return raw
        with self.assertRaises(ValueError):binding.predecessors(read,ROOT)
    def test_complete_fixture_and_executed_author_bytes_are_bound(self):
        for target in (binding.PROFILE,binding.SELF,binding.AUTHOR,binding.admission.FIXTURE):
            def read(name):
                raw=(ROOT/name).read_bytes()
                return raw+b'\n' if name==target else raw
            with self.subTest(path=target),self.assertRaises(ValueError):binding.context(ROOT,read=read)
    def test_root_owned_stage_twenty_four_is_unmodified(self):
        for name,identity in self.record['stage24_unchanged'].items():
            self.assertEqual(binding.pin((ROOT/name).read_bytes()),identity)

if __name__=='__main__':unittest.main()

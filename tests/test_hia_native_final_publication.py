"""Final-domain observer factories; production remains a separate gate."""
import ast
from pathlib import Path
import unittest
from copy import deepcopy
import json,subprocess
from unittest.mock import patch
from tools import hia_native_final_source_profile as current
from tools import hia_native_final_source_derivation as selected
from tools import derive_hia_native_final_publication as publication
from tools import export_hia_native_final_bootstrap as export
from tools import author_hia_native_final_distribution_frontend as frontend
from tools import hia_native_final_source_history as history
ROOT=Path(__file__).resolve().parents[1]

class NativeFinalPublicationSelectionTests(unittest.TestCase):
    def test_complete_source_observer_selects_actual_1878_domain(self):
        raw=(ROOT/current.AUTHORITY).read_bytes()
        paths=selected.selected_authority_paths(raw,current.PROFILE)
        self.assertEqual(len(paths),1878)
        self.assertFalse(set(paths)&set(current.RETIRED))
        self.assertTrue(set(current.ADDITIONS)<=set(paths))
        with self.assertRaises(ValueError):
            selected.selected_authority_paths(raw,selected.previous.PROFILE)
        with self.assertRaises(ValueError):
            selected.selected_authority_paths(current.inverse_authority(raw),current.PROFILE)
        self.assertTrue(callable(selected.capture_function()))

    def test_original_publication_asts_select_explicit_final_entries(self):
        prepare=publication.preparation_program();derive=publication.derivation_program()
        compile(ast.fix_missing_locations(prepare),'<final-prepare>','exec')
        compile(ast.fix_missing_locations(derive),'<final-derive>','exec')
        values=[n.value for n in ast.walk(derive) if isinstance(n,ast.Constant) and type(n.value)is str]
        for value in (selected.SELF,selected.preparation.SELF,export.SELF,
                      publication.FRONTEND_AUTHOR,current.OPERATOR_PROFILE):
            self.assertIn(value,values)
        self.assertIn('NATIVE_FINAL_THIRTEEN_PRODUCTS_PASS',values)
        observation,committed=publication.observation_classes()
        self.assertEqual((observation.__name__,committed.__name__),('Observation','CommittedObservation'))

    def test_complete_frontend_inverse_and_parent_pin(self):
        raw=(ROOT/frontend.PARENT).read_bytes()
        compile(ast.fix_missing_locations(frontend.selected_program(raw)),'<final-frontend>','exec')
        for changed in (raw+b'\n',raw[:-1]):
            with self.assertRaises(ValueError):frontend.selected_program(changed)
        imports=[n for n in ast.walk(frontend.selected_program(raw)) if isinstance(n,ast.ImportFrom)
                 and n.module=='tools' and any(a.name=='hia_native_final_source_history' for a in n.names)]
        self.assertEqual(len(imports),1)

    def test_original_export_factory_retains_all_callbacks(self):
        fn=export.export_function()
        self.assertEqual(fn.__name__,'main')
        self.assertIs(fn.__globals__['_check_u64_export_sources'],export.check_executed_sources)
        self.assertIs(fn.__globals__['_check_u64_preparation_selection'],export.check_preparation_selection)
        self.assertIs(fn.__globals__['_reviewed_u64_metadata'],export.reviewed_metadata)

    def test_pending_history_cannot_grant_source_qualification(self):
        if history.PROFILE_PIN is None:
            with self.assertRaises((ValueError,FileNotFoundError)):history.load_relation()
        else:
            relation=history.load_relation()
            self.assertFalse(relation['whole_native_delivery_qualified'])
            self.assertEqual(relation['source_count'],1878)
            self.assertEqual(relation['parent_source_count'],1934)


class NativeFinalDefaultWorkerObservationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools import generate_hia_worker_protocol_manifest as manifest
        from tools import generate_hia_native_final_source_history as author
        cls.before={role:subprocess.check_output(
            ['/usr/bin/git','--no-replace-objects','-C',str(ROOT),'show',history.BASE_COMMIT+':'+name])
            for role,name in history.WORKER_PATHS.items()}
        cls.files,cls.stats=manifest.generated_files(ROOT/current.AUTHORITY,protocol='03')
        cls.rows={name:author.relation(name,cls.before[role],cls.files[name])
                  for role,name in history.WORKER_PATHS.items()}
        cls.relation={'relations':cls.rows}

    def test_complete_protocol03_git_blobs_and_all_three_inverses(self):
        for role,name in history.WORKER_PATHS.items():
            before,after=self.before[role],self.files[name]
            self.assertEqual(history.checked_worker_base(role,before),before)
            self.assertEqual(history.worker_predecessor(role,after,relation=self.relation),before)
            self.assertEqual(history.worker_current(role,before,relation=self.relation),after)
            self.assertEqual(history.worker_current(role,after,relation=self.relation),after)
            for changed in (before+b'\n',before[:-1]):
                with self.assertRaises(ValueError):history.checked_worker_base(role,changed)
        old=(ROOT/history.previous.WORKER_PATHS['record']).read_bytes()
        with self.assertRaises(ValueError):history.checked_worker_base('record',old)

    def test_complete_record_allows_only_five_source_bindings(self):
        name=history.WORKER_PATHS['record'];raw=self.files[name]
        endpoints={role:self.rows[path]['after'] for role,path in history.WORKER_PATHS.items()}
        self.assertEqual(history.checked_worker_record(raw,self.before['record'],endpoints),raw)
        original=json.loads(raw)
        changed=[]
        value=deepcopy(original);value['request']='HIAWMF02';changed.append(value)
        value=deepcopy(original);value['records'][0]['mode']+=1;changed.append(value)
        value=deepcopy(original);value['sources']['native_source_authority']['paths'].pop();changed.append(value)
        value=deepcopy(original);value['source_path']=history.previous.WORKER_PATHS['policy'];changed.append(value)
        value=deepcopy(original);value['table_bytes']+=1;changed.append(value)
        for value in changed:
            with self.assertRaises(ValueError):
                history.checked_worker_record(history.canonical(value),self.before['record'],endpoints)
        with self.assertRaises(ValueError):
            history.checked_worker_record(raw+b'\n',self.before['record'],endpoints)
        self.assertEqual(len(original['sources']['native_source_authority']['paths']),1878)
        self.assertFalse(set(original['sources']['native_source_authority']['paths'])&set(current.RETIRED))

    def test_original_record_observer_keeps_full_bodies_with_default_paths(self):
        original=selected.previous.previous.previous.previous_products
        old_paths=(original.DEVELOPMENT_RECORD,original.TABLE,original.POLICY)
        with patch.object(history,'load_relation',return_value=self.relation):
            scope=selected.product_scope()
        self.assertEqual(scope['_SERVICE_RECORD'],history.WORKER_PATHS['record'])
        captured=scope['_service_record_capture']
        expected={'DEVELOPMENT_RECORD':'record','TABLE':'table','POLICY':'policy'}
        for key,role in expected.items():
            self.assertEqual(captured.__globals__[key],history.WORKER_PATHS[role])
        self.assertEqual(captured.__code__.co_code,original._capture_record.__code__.co_code)
        self.assertEqual(captured.__code__.co_consts,original._capture_record.__code__.co_consts)
        verified=scope['_service_record_verify']
        self.assertEqual(verified.__globals__['DEVELOPMENT_RECORD'],history.WORKER_PATHS['record'])
        self.assertEqual(verified.__code__.co_code,original._verify_record.__code__.co_code)
        self.assertEqual(verified.__code__.co_consts,original._verify_record.__code__.co_consts)
        self.assertEqual((original.DEVELOPMENT_RECORD,original.TABLE,original.POLICY),old_paths)
        self.assertEqual(original.DEVELOPMENT_RECORD,history.previous.WORKER_PATHS['record'])

if __name__=='__main__':unittest.main()

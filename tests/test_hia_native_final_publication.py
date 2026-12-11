"""Final-domain observer factories; production remains a separate gate."""
import ast
from pathlib import Path
import unittest
from copy import deepcopy
import json,subprocess
from unittest.mock import patch
from contextlib import contextmanager
import os,tempfile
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

    def test_native_preparation_emits_the_exact_final_cold_catalog(self):
        from tools import hia_native_cold_prepare as original
        raw=Path(original.__file__).read_bytes()
        program=selected.preparation.select_main(raw)
        initial=[n for n in ast.walk(ast.parse(raw)) if isinstance(n,ast.Assign)
                 and any(isinstance(t,ast.Name) and t.id=='source_files' for t in n.targets)]
        self.assertEqual(len(initial),1)
        scope={'paths':json.loads((ROOT/current.AUTHORITY).read_bytes())['paths'],
               'CONTRACT_PATH':current.CONTRACT}
        exec(compile(ast.fix_missing_locations(ast.Module(body=initial,type_ignores=[])),
                     '<original-cold-catalog-input>','exec'),scope)
        self.assertEqual(list(scope['source_files']),['schema','mode','files'])
        blocks=[]
        for node in ast.walk(program):
            body=getattr(node,'body',None)
            if isinstance(body,list):
                for index,item in enumerate(body):
                    if isinstance(item,ast.ImportFrom) and any(
                            alias.asname=='_final_cold_canonical' for alias in item.names):
                        blocks.append(body[index:index+4])
        self.assertEqual(len(blocks),1)
        writes={}
        class Destination:
            def __truediv__(self,name):
                self.name=name
                return self
            def write_bytes(self,data):
                writes[self.name]=data
                return len(data)
            def read_bytes(self):
                return writes.get(self.name,b'')
        scope['source']=Destination()
        exec(compile(ast.fix_missing_locations(ast.Module(body=blocks[0],type_ignores=[])),
                     '<actual-selected-cold-catalog-write>','exec'),scope)
        expected=(ROOT/current.COLD_FILES).read_bytes()
        self.assertEqual(writes,{current.COLD_FILES:expected})
        self.assertEqual(current.pin(expected),current.COLD_PIN)
        self.assertEqual(json.loads(expected),scope['source_files'])
        self.assertEqual(len(scope['source_files']['files']),1877)

    def test_canonical_selection_keeps_original_process_and_writer_bodies(self):
        from tools import hia_native_cold_prepare as original
        native=selected.preparation
        raw=Path(original.__file__).read_bytes()
        before=native.service.retained_function(native.previous,'select_main',
            native.PREVIOUS_PIN,native.scope())(raw)
        after=native.select_main(raw)
        for name in ('invoke','module','write_json'):
            old=[n for n in ast.walk(before) if isinstance(n,ast.FunctionDef) and n.name==name]
            new=[n for n in ast.walk(after) if isinstance(n,ast.FunctionDef) and n.name==name]
            self.assertEqual(len(old),1)
            self.assertEqual(len(new),1)
            self.assertEqual(ast.dump(old[0],include_attributes=False),
                             ast.dump(new[0],include_attributes=False))
        def producer(tree):
            return [n for n in ast.walk(tree) if isinstance(n,ast.Call)
                    and isinstance(n.func,ast.Name) and n.func.id=='invoke' and n.args
                    and isinstance(n.args[0],ast.Constant) and n.args[0].value=='native-contract-producer']
        self.assertEqual(len(producer(before)),1)
        self.assertEqual(len(producer(after)),1)
        self.assertEqual(ast.dump(producer(before)[0],include_attributes=False),
                         ast.dump(producer(after)[0],include_attributes=False))
        raw=Path(native.__file__).read_bytes()
        canonical=raw
        for before,after in reversed(native.release.IDEMPOTENT_WRITE_ENTRYPOINT_EDITS):
            self.assertEqual(canonical.count(after),1)
            canonical=canonical.replace(after,before,1)
        self.assertEqual(current.pin(canonical),native.release.CANONICAL_COLD_ENTRYPOINT_PIN)
        old_edit,new_edit=native.release.CANONICAL_COLD_ENTRYPOINT_EDIT
        predecessor=canonical.replace(new_edit,old_edit,1)
        for endpoint in (predecessor,canonical,raw):
            restored=native.release.entrypoint_predecessor(native.SELF,endpoint)
            self.assertEqual(current.pin(restored),tuple(native.release.ENTRYPOINT_PINS[native.SELF]))
        self.assertTrue(callable(native.preparation_function()))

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
        program=selected.native_record_program(original)
        compile(ast.fix_missing_locations(program),'<native-record-complete-inverse>','exec')
        self.assertIn('native_record_relation',captured.__code__.co_consts)
        self.assertIn('native_record_relations',captured.__code__.co_consts)
        self.assertNotIn('development_record',captured.__code__.co_consts)
        verified=scope['_service_record_verify']
        self.assertEqual(verified.__globals__['DEVELOPMENT_RECORD'],history.WORKER_PATHS['record'])
        self.assertEqual(verified.__code__.co_code,original._verify_record.__code__.co_code)
        self.assertEqual(verified.__code__.co_consts,original._verify_record.__code__.co_consts)
        self.assertEqual((original.DEVELOPMENT_RECORD,original.TABLE,original.POLICY),old_paths)
        self.assertEqual(original.DEVELOPMENT_RECORD,history.previous.WORKER_PATHS['record'])


class NativeFinalNativeRecordCustodyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.relation=history.load_relation()
        cls.paths=history.WORKER_PATHS
        cls.after={role:(ROOT/name).read_bytes() for role,name in cls.paths.items()}
        cls.before={role:subprocess.check_output(
            ['/usr/bin/git','--no-replace-objects','-C',str(ROOT),'show',history.BASE_COMMIT+':'+name])
            for role,name in cls.paths.items()}
        cls.scope=selected.product_scope()
        cls.callback=staticmethod(cls.scope['_service_record_capture'])
        cls.terminal=staticmethod(cls.scope['_service_record_verify'])
        cls.prior=selected.previous.previous.previous.previous_products.prior
        raw=Path(cls.prior.__file__).read_bytes()
        if current.pin(raw)!=current.SERVICE.PRIOR_PRODUCTS_PIN:
            raise AssertionError('complete original native observer differs')
        capture=next(n for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef) and n.name=='capture')
        loops=[n for n in ast.walk(capture) if isinstance(n,ast.For)
               and isinstance(n.target,ast.Name) and n.target.id=='name'
               and isinstance(n.iter,ast.Name) and n.iter.id=='names'
               and any(isinstance(v,ast.Assign) and any(isinstance(t,ast.Subscript)
                       and isinstance(t.value,ast.Name) and t.value.id=='payloads' for t in v.targets)
                       for v in ast.walk(n))]
        if len(loops)!=1:raise AssertionError('one complete original native publication loop required')
        cls.native_loop=ast.Module(body=loops,type_ignores=[])

    @contextmanager
    def captured_fixture(self,change='none'):
        # A local component fixture executes the original native capture loop;
        # it is not a complete source export or a native delivery qualification.
        with tempfile.TemporaryDirectory(prefix='hia-default-record-native-capture-') as directory:
            source=Path(directory)/'source';source.mkdir(mode=0o700)
            before=self.before if change=='bytes' else self.after
            for role,name in self.paths.items():
                path=source/name;path.parent.mkdir(parents=True,exist_ok=True)
                path.write_bytes(before[role]);path.chmod(0o644)
            argv=['/usr/bin/git','--no-replace-objects','-c','user.name=HIA Runtime Agent',
                  '-c','user.email=hia-runtime-agent@local.invalid','-C',str(source)]
            def git(*args):
                return subprocess.check_output([*argv,*args],stderr=subprocess.PIPE)
            git('init','-q');git('add','--',*self.paths.values());git('commit','-q','-m','Native record capture fixture')
            tracked={}
            for row in git('ls-tree','-r','-z','HEAD').split(b'\0'):
                if row:
                    metadata,name=row.split(b'\t',1)
                    tracked[name.decode()]=tuple(metadata.decode().split())
            for role,name in self.paths.items():
                path=source/name
                if change=='bytes':path.write_bytes(self.after[role])
            if change=='mode':(source/self.paths['record']).chmod(0o755)
            with self.prior.SourceTree(source) as reader:
                namespace=dict(vars(self.prior),reader=reader,names=sorted(self.paths.values()),
                    before={self.paths[role]:self.prior.pin(raw) for role,raw in before.items()},
                    git_sources={name:(row[0],row[2]) for name,row in tracked.items()},
                    observed={},states={},payloads={},mode_changes=[],native_alias_bytes=None,
                    result={'files':[]})
                exec(compile(ast.fix_missing_locations(deepcopy(self.native_loop)),
                             '<complete-original-native-capture-loop>','exec'),namespace)
                yield source,reader,tracked,namespace
                reader.verify()

    def invoke(self,source,reader,tracked,namespace):
        return self.callback(source,reader,tracked,True,namespace['observed'],
                             namespace['states'],namespace['payloads'],namespace['result'])

    def test_unchanged_native_record_has_no_extra_payload(self):
        with self.captured_fixture() as (source,reader,tracked,namespace):
            captured=self.invoke(source,reader,tracked,namespace)
            row,=namespace['result']['native_record_relations']
            self.assertIs(row['native_authority_member'],True)
            self.assertEqual(row['kind'],'native_record_relation')
            self.assertFalse(row['changed'] or row['mode_changed'] or row['producer_rerun'])
            self.assertNotIn('development_records',namespace['result'])
            self.assertEqual(namespace['result']['files'],[])
            self.assertEqual(namespace['payloads'],{})
            self.terminal(reader,captured)

    def test_changed_bytes_and_modes_reuse_original_native_publication(self):
        for change in ('bytes','mode'):
            with self.subTest(change=change),self.captured_fixture(change) as (source,reader,tracked,namespace):
                before_files=deepcopy(namespace['result']['files'])
                before_payloads=deepcopy(namespace['payloads'])
                captured=self.invoke(source,reader,tracked,namespace)
                row,=namespace['result']['native_record_relations']
                self.assertIs(row['native_authority_member'],True)
                self.assertEqual(row['member'],before_payloads[self.paths['record']][0])
                self.assertEqual(namespace['result']['files'],before_files)
                self.assertEqual(namespace['payloads'],before_payloads)
                self.assertEqual(row['changed'],change=='bytes')
                self.assertEqual(row['mode_changed'],change=='mode')
                self.terminal(reader,captured)

    def test_inconsistent_or_duplicate_native_publications_refuse(self):
        for change in ('missing','duplicate','kind','member','bytes','before'):
            with self.subTest(change=change),self.captured_fixture('bytes') as (source,reader,tracked,namespace):
                name=self.paths['record']
                row=next(row for row in namespace['result']['files'] if row['path']==name)
                if change=='missing':namespace['payloads'].pop(name)
                elif change=='duplicate':namespace['result']['files'].append(deepcopy(row))
                elif change=='kind':row['kind']='development'
                elif change=='member':row['member']='foreign.bin'
                elif change=='bytes':
                    member,raw=namespace['payloads'][name];namespace['payloads'][name]=(member,raw+b'\0')
                else:row['before']={'bytes':0,'sha256':'0'*64}
                with self.assertRaises(ValueError):self.invoke(source,reader,tracked,namespace)

    def test_native_record_pin_and_fd_identity_must_match_original_capture(self):
        for field in ('pin','identity'):
            with self.subTest(field=field),self.captured_fixture() as (source,reader,tracked,namespace):
                name=self.paths['record']
                if field=='pin':namespace['observed'][name]={'bytes':1,'sha256':'0'*64}
                else:
                    broken=list(namespace['states'][name]);broken[1]+=1
                    namespace['states'][name]=tuple(broken)
                with self.assertRaises(ValueError):self.invoke(source,reader,tracked,namespace)

    def test_native_terminal_verifier_keeps_original_rewrite_refusal(self):
        with self.captured_fixture() as (source,reader,tracked,namespace):
            captured=self.invoke(source,reader,tracked,namespace)
            path=source/self.paths['record'];path.write_bytes(path.read_bytes())
            with self.assertRaises(ValueError):self.terminal(reader,captured)

if __name__=='__main__':unittest.main()

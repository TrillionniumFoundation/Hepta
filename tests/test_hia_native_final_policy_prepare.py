"""Whole policy source history, physical records, and complete copied controls."""
from __future__ import annotations
import ast
from contextlib import contextmanager
from copy import deepcopy
import gzip
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from tools import hia_native_final_policy_prepare as selected
from tools import hia_borrowed_u64_release_binding as release
ROOT=Path(__file__).resolve().parents[1]
old=selected.previous

class WholePolicyPreparationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.owner=selected.PolicyReader(ROOT)
        cls.current=cls.owner.current_files
        cls.previous=cls.owner.previous_files

    @classmethod
    def tearDownClass(cls):
        cls.owner.verify()

    def setUp(self):
        self.namespaces=selected._policy_namespaces()
        self.physical=selected.Capture(ROOT)
        for name in selected.SOURCES:
            self.physical.read(name)

    def tearDown(self):
        self.physical.verify()
        old._verify_namespaces(self.namespaces)

    def test_complete_predecessor_code_and_entrypoint_inverses(self):
        self.assertEqual(selected.pin(selected.checked_previous()),tuple(selected.PREVIOUS_PIN))
        for name,expected in selected.ENTRYPOINT_PINS.items():
            raw=(ROOT/name).read_bytes()
            self.assertEqual(selected.pin(selected.entrypoint_predecessor(name,raw)),tuple(expected))
            for after in (raw[:-1],raw+b'\n'):
                with self.subTest(path=name),self.assertRaises(ValueError):
                    selected.entrypoint_predecessor(name,after)
        for name in ('bridge_program','copied_fixture_program','store_batch_program'):
            self.assertTrue(getattr(selected,name)())

    def test_all_eleven_complete_preimages_keep_current_descriptors(self):
        self.assertEqual(len(self.current),11)
        self.assertEqual(set(self.current),set(self.previous))
        for name in selected.CURRENT_PATHS:
            self.assertEqual(self.owner.read(name),self.previous[name])
            self.assertEqual(self.owner.physical.rows[name][0],(ROOT/name).read_bytes())
            self.assertEqual(self.current[name],(ROOT/name).read_bytes())
            self.assertNotEqual(self.current[name],self.previous[name])
        record=self.owner.record()
        self.assertEqual(record['registered_whole_predecessors'],11)
        for key in ('actual_physical_source_capture_rewritten',
                    'historical_buffers_written_to_current_source',
                    'historical_qualification_transferred','native_execution_claimed',
                    'whole_cold_qualified','whole_native_delivery_qualified'):
            self.assertIs(record[key],False)

    def test_complete_original_457_and_seven_builder_inputs_are_read(self):
        observed=selected.Capture(ROOT)
        evidence=json.loads(gzip.decompress(observed.read(old.BRIDGE.EVIDENCE)))
        builder=json.loads(observed.read(old.BRIDGE.BUILDER_EVIDENCE))
        self.assertEqual(len(evidence['source_inputs']),457)
        self.assertEqual(len(builder['source_inputs']),7)
        value=selected.bridge_view().load_profile(ROOT,read=observed.read)
        self.assertIsInstance(value,dict)
        self.assertTrue(set(evidence['source_inputs'])<=set(observed.rows))
        self.assertTrue(set(builder['source_inputs'])<=set(observed.rows))
        for name in selected.CURRENT_PATHS:
            self.assertEqual(observed.rows[name][0],self.current[name])
        observed.verify()
        with self.assertRaises(ValueError):
            old.BRIDGE.load_profile(ROOT)
        with self.assertRaises(ValueError):
            old.bridge_view().load_profile(ROOT)

    def test_every_current_policy_callback_refuses_old_truncated_extended_and_corrupt(self):
        for name in selected.CURRENT_PATHS:
            raw=self.current[name]
            alternatives=(self.previous[name],raw[:-1],raw+b'\0',bytes((raw[0]^1,))+raw[1:])
            for after in alternatives:
                with self.subTest(path=name,bytes=len(after)),self.assertRaises(ValueError):
                    selected.PolicyReader(ROOT,lambda item:
                        after if item==name else (ROOT/item).read_bytes())

    def test_complete_support_and_unrelated_historical_inputs_remain_pinned(self):
        names=(*selected.HOST_INPUT_PINS,*selected.ENTRYPOINT_PINS,
               old.BRIDGE.EVIDENCE,old.BRIDGE.BUILDER_EVIDENCE)
        for name in names:
            original=(ROOT/name).read_bytes()
            with self.subTest(path=name),self.assertRaises(ValueError):
                selected.bridge_view().load_profile(ROOT,read=lambda item:
                    original+b'\0' if item==name else (ROOT/item).read_bytes())

    def test_terminal_callback_drift_is_rejected(self):
        values={}
        owner=selected.PolicyReader(ROOT,lambda name:
                                    values.get(name,(ROOT/name).read_bytes()))
        for name in selected.CURRENT_PATHS:
            values[name]=self.previous[name]
            with self.subTest(path=name),self.assertRaises(ValueError):
                owner.verify()
            del values[name]
        owner.verify()

    def test_three_whole_graphs_recover_and_forward_without_losing_guards(self):
        owner=self.owner
        view=selected.bridge_view()
        profile=view.load_profile(ROOT)
        for stage,name in selected.GRAPH_PATHS.items():
            self.assertEqual(view.retained_graph(self.current[name],stage,profile=profile),
                             self.previous[name])
            self.assertEqual(view.bind_graph(self.previous[name],stage,profile=profile),
                             self.current[name])
            self.assertEqual(owner.forward_graph(stage,self.previous[name]),self.current[name])
            for altered in (self.current[name][:-1],self.current[name]+b'\0',self.previous[name]):
                with self.subTest(stage=stage),self.assertRaises(ValueError):
                    view.retained_graph(altered,stage,profile=profile)

    def test_original_fourteen_authors_remain_readonly_and_write_noops(self):
        captured=selected.Capture(ROOT)
        for stage in release.STAGES:
            captured.read((Path(release.BOOT)/('release_stage_'+stage+'.hiastd')).as_posix())
        for write in (False,True):
            result=selected.prepare(ROOT,write=write)
            self.assertEqual(result['retained_preparation']['retained_graphs_replayed'],14)
            self.assertIs(result['complete_original_function_inverse_verified'],True)
            self.assertIs(result['physical_capture_rewritten'],False)
            self.assertEqual(result['native_final_policy_selection']['registered_whole_predecessors'],11)
            captured.verify()

    def test_actual_native_selection_keeps_all_nine_identity_fields(self):
        view=selected.native_bridge_view()
        bridge=view.capture_selection(ROOT)
        generation=view.capture_retained_generation(ROOT)
        for record in (bridge,generation):
            for name,row in record['selection_sources'].items():
                self.assertEqual((row['bytes'],row['sha256']),selected.pin((ROOT/name).read_bytes()))
                self.assertEqual(len(row['identity']),9)
        view.unchanged(ROOT,bridge)
        view.unchanged_retained_generation(ROOT,generation)
        for verify,record in ((view.unchanged,bridge),(view.unchanged_retained_generation,generation)):
            changed=deepcopy(record)
            name=sorted(changed['selection_sources'])[0]
            changed['selection_sources'][name]['identity'][1]+=1
            with self.assertRaises(ValueError):
                verify(ROOT,changed)

    def test_complete_native_factory_selects_exact_original_three_commands(self):
        common=selected.common_native_view()
        base=common.previous.previous.borrowed.retained
        tree=common.select_main(Path(base.__file__).read_bytes())
        commands=[node.args[0].value for node in ast.walk(tree)
                  if isinstance(node,ast.Call) and isinstance(node.func,ast.Name)
                  and node.func.id=='module' and len(node.args)>=2
                  and isinstance(node.args[1],ast.Constant)
                  and node.args[1].value==selected.MODULE]
        self.assertEqual(sorted(commands),['u64-data-binding-controls',
                                          'u64-release-bindings','u64-release-bindings-check'])
        self.assertTrue(callable(common.preparation_function()))
        view=selected.bridge_derivation_view()
        for name in ('validate_preparation_selection','product_scope','capture_products'):
            self.assertEqual(old.LOADED._code_shape(getattr(view,name).__code__),
                             old.LOADED._code_shape(getattr(old.DERIVATION,name).__code__))
        self.assertIs(view.controls.generation,view.generation)
        self.assertIsNot(view.preparation,old.NATIVE)

    def test_modified_original_or_policy_runtime_function_is_rejected(self):
        with patch.object(old.BRIDGE,'pin',lambda raw:{}):
            with self.assertRaises(ValueError):
                selected.bridge_view()
        with patch.object(selected.store,'predecessor',lambda *args:b''):
            with self.assertRaises(ValueError):
                selected.PolicyReader(ROOT)
        with patch.object(old,'pin',lambda raw:(0,'')):
            with self.assertRaises(ValueError):
                selected.checked_previous()
        self.owner.verify()

    @contextmanager
    def copied_source(self):
        with tempfile.TemporaryDirectory(prefix='hia-whole-policy-copy-control-') as directory:
            source=Path(directory)/'source'
            source.mkdir()
            for name,raw in self.current.items():
                target=source/name;target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes(raw);target.chmod(0o644)
            companion=source/'companion.bin';companion.write_bytes(b'complete companion bytes\0')
            companion.chmod(0o755)
            (source/'empty').mkdir(mode=0o751)
            yield source,Path(directory)/'fixture'

    def test_complete_copied_domain_has_exact_eleven_differences(self):
        copier=selected._previous_view().CopiedFixture
        with self.copied_source() as (source,fixture):
            with copier(source,fixture,self.current,self.previous) as captured:
                record=captured.record()
                self.assertEqual(record['files'],12)
                self.assertEqual(record['changed_paths'],list(selected.CURRENT_PATHS))
                self.assertIs(record['all_complete_bytes_and_modes_checked'],True)
                self.assertIs(record['all_source_and_fixture_descriptors_rechecked'],True)
                for name in selected.CURRENT_PATHS:
                    self.assertEqual((source/name).read_bytes(),self.current[name])
                    self.assertEqual((fixture/name).read_bytes(),self.previous[name])
                    self.assertNotEqual((source/name).stat().st_ino,(fixture/name).stat().st_ino)

    def test_altered_copy_never_reaches_original_controls(self):
        copier=selected._previous_view().CopiedFixture
        original=old.shutil.copytree
        for change in ('bytes','mode','extra','directory'):
            with self.subTest(change=change),self.copied_source() as (source,fixture):
                def changed_copy(*args,**kwargs):
                    result=original(*args,**kwargs)
                    if Path(args[1])==fixture:
                        if change=='bytes':(fixture/'companion.bin').write_bytes(b'changed')
                        elif change=='mode':(fixture/'companion.bin').chmod(0o600)
                        elif change=='extra':(fixture/'extra').write_bytes(b'changed')
                        else:(fixture/'extra-directory').mkdir()
                    return result
                with patch.object(old.shutil,'copytree',changed_copy),self.assertRaises(ValueError):
                    with copier(source,fixture,self.current,self.previous):
                        self.fail('altered copied source reached original controls')

    def test_terminal_bytes_modes_domains_and_aliases_are_rejected(self):
        copier=selected._previous_view().CopiedFixture
        for change in ('bytes','mode','extra','directory','delete','symlink','hardlink'):
            with self.subTest(change=change),self.copied_source() as (source,fixture):
                with self.assertRaises(ValueError):
                    with copier(source,fixture,self.current,self.previous):
                        target=fixture/'companion.bin'
                        if change=='bytes':target.write_bytes(b'changed')
                        elif change=='mode':target.chmod(0o600)
                        elif change=='extra':(fixture/'extra').write_bytes(b'changed')
                        elif change=='directory':(fixture/'extra-directory').mkdir()
                        else:
                            target.unlink()
                            if change=='symlink':target.symlink_to(source/'companion.bin')
                            elif change=='hardlink':os.link(source/'companion.bin',target)

    def test_same_bytes_source_and_copy_rewrites_change_physical_identity(self):
        copier=selected._previous_view().CopiedFixture
        for where in ('source','fixture'):
            with self.subTest(where=where),self.copied_source() as (source,fixture):
                with self.assertRaises(ValueError):
                    with copier(source,fixture,self.current,self.previous):
                        target=(source if where=='source' else fixture)/'companion.bin'
                        raw=target.read_bytes();target.write_bytes(raw)

    def test_missing_extra_swapped_and_corrupt_declared_buffers_are_rejected(self):
        for change in ('missing','extra','swapped','corrupt'):
            current,previous=dict(self.current),dict(self.previous)
            first=selected.CURRENT_PATHS[0]
            if change=='missing':del previous[first]
            elif change=='extra':current['extra']=b'x';previous['extra']=b'y'
            elif change=='swapped':current[first],previous[first]=previous[first],current[first]
            else:previous[first]+=b'\0'
            with self.subTest(change=change),self.assertRaises(ValueError):
                selected.checked_preimages(current,previous)

    def test_complete_original_eight_borrowed_methods_and_full_fixture_execute(self):
        result=selected.run_borrowed(ROOT)
        self.assertEqual(result['tests'],8)
        self.assertEqual((result['failures'],result['errors'],result['skips']),(0,0,0))
        custody=result['copied_fixture_custody']
        self.assertGreater(custody['files'],9900)
        self.assertEqual(custody['changed_paths'],list(selected.CURRENT_PATHS))
        self.assertIs(custody['all_complete_bytes_and_modes_checked'],True)
        self.assertIs(custody['all_source_and_fixture_descriptors_rechecked'],True)
        self.assertIs(custody['source_and_fixture_files_are_independent_inodes'],True)
        self.assertIs(result['current_physical_capture_rewritten'],False)
        self.assertIs(result['whole_native_delivery_qualified'],False)
        self.assertEqual(result['native_final_policy_selection']['registered_whole_predecessors'],11)

if __name__=='__main__':
    unittest.main()

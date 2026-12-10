"""Exercise real Git archive custody and the complete current package source reader."""
import hashlib
import json
import os
from pathlib import Path
import unittest

from tools import hia_native_package_custody as c
from tools import hia_component_input_custody as component
from tests import test_hia_native_package_custody as old
from tools import hia_primitive_archive_package_successor as successor
from tests import hia_current_caller_input_profile as custody

ROOT = Path(__file__).resolve().parents[1]
NAMES = successor.DEVELOPMENT_PATHS

class PrimitiveArchiveControls(unittest.TestCase):
 setUp=old.NativePackageCustodyTests.setUp
 git=old.NativePackageCustodyTests.git
 commit=old.NativePackageCustodyTests.commit
 capture=old.NativePackageCustodyTests.capture
 _builder_fixture=old.NativePackageCustodyTests._builder_fixture
 _verify_builder_fixture=old.NativePackageCustodyTests._verify_builder_fixture
 def add(self,names=NAMES):
  for n in names:self.captured[n]=('DATA-ONLY custody fixture for '+n+chr(10)).encode()
  self.captured['MANIFEST.in']=''.join('include '+n+chr(10) for n in names).encode()
  for n,b in self.captured.items():
   p=self.root/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b);p.chmod(0o644)
  self.names=tuple(sorted(self.captured));self.commit()
 def test_exact_archives_bind_complete_git_bytes_separately(self):
  self.add();receipt=self.capture()
  self.assertEqual(set(receipt['development_package_inputs']),set(NAMES))
  self.assertEqual(set(receipt['native_inputs']),set(self.sources))
  for n in NAMES:
   row=receipt['development_package_inputs'][n]
   self.assertEqual(self.git('cat-file','blob',row['git_blob']),self.captured[n])
   self.assertEqual(row['sha256'],hashlib.sha256(self.captured[n]).hexdigest())
   self.assertNotIn(n,receipt['native_inputs'])
  self.assertFalse(receipt['development_package_is_native_qualified']);self.assertFalse(receipt['whole_native_delivery_qualified'])
 def test_both_original_native_execution_guards_refuse_each_archive(self):
  self.add();value=self._builder_fixture()
  ordinary={n:b for n,b in self.captured.items() if n not in NAMES}
  self._verify_builder_fixture(value,captured=ordinary)
  for n in NAMES:
   with self.subTest(path=n,guard='package'),self.assertRaisesRegex(ValueError,'package-only development source is outside'):
    self._verify_builder_fixture(value,captured={n:self.captured[n]})
   with self.subTest(path=n,guard='component'),self.assertRaisesRegex(ValueError,'native implementation source is absent from cold authority'):
    component.capture_component_custody(self.compiler,json.dumps(self.report).encode(),self.sources,{n:self.captured[n]},root=self.root)
 def test_missing_duplicate_or_unlisted_declaration_refused(self):
  self.add()
  for n in NAMES:
   line=('include '+n+chr(10)).encode()
   for raw in (self.captured['MANIFEST.in'].replace(line,b''),self.captured['MANIFEST.in']+line):
    with self.subTest(path=n),self.assertRaisesRegex(ValueError,'exact declared package member'):
     self.capture(captured={**self.captured,'MANIFEST.in':raw})
   with self.assertRaisesRegex(ValueError,'exact declared package member'):
    self.capture(names=tuple(p for p in self.names if p!=n))
 def test_unknown_neighbor_is_not_admitted(self):
  self.add(('examples/hia_bootstrap/core_primitive_json_unknown.hepta',))
  with self.assertRaisesRegex(ValueError,'absent from native authority'):self.capture()
 def test_hidden_physical_mutation_is_refused(self):
  self.add();n=NAMES[0];p=self.root/n
  self.git('update-index','--assume-unchanged',n);p.write_bytes(self.captured[n]+b'changed')
  self.assertEqual(self.git('status','--porcelain','--untracked-files=no'),b'')
  with self.assertRaises(ValueError):self.capture()
 def test_noncanonical_mode_and_hardlink_are_refused(self):
  self.add();p=self.root/NAMES[0];p.chmod(0o600)
  with self.assertRaises(ValueError):self.capture()
  p.chmod(0o644);q=self.root/'alias';os.link(p,q)
  with self.assertRaises(ValueError):self.capture()
 def test_original_native_input_cannot_be_demoted(self):
  self.add();self.sources.clear()
  with self.assertRaisesRegex(ValueError,'absent from native authority'):self.capture()


class PrimitiveArchiveSourceProfileTests(unittest.TestCase):
    def read(self, name):
        return (ROOT / name).read_bytes()

    def changed(self, name, raw):
        return lambda path: raw if path == name else self.read(path)

    def test_complete_current_profile_preserves_physical_bytes_and_native_domain(self):
        captured = custody.Capture(ROOT)
        selected = successor.profile(captured.read)
        retained = successor.retained_reader(captured.read, selected)
        self.assertEqual(selected['status'], successor.STATUS)
        self.assertEqual(set(selected['source_relations']), set(successor.RELATION_PATHS))
        self.assertEqual(len(selected['source_relations']), 5)
        before, after = retained(successor.TARGET), captured.read(successor.TARGET)
        self.assertNotEqual(before, after)
        self.assertEqual(successor.pin(before), successor.BEFORE_PIN)
        self.assertEqual(successor.pin(after), successor.AFTER_PIN)
        self.assertEqual(captured.rows[successor.TARGET][0], after)
        successor.validate_feature(before, after)
        native = selected['native_state']
        self.assertEqual((native['authority_count'], native['cold_source_count']), (1934, 1933))
        self.assertEqual(native['reviewed_changed_native_sources'], [])
        self.assertEqual(native['native_production_source_head'], successor.previous.production.SOURCE_HEAD)
        self.assertEqual(native['native_production_source_tree'], successor.previous.production.SOURCE_TREE)
        for field in ('native_production_record_relabelled', 'new_native_execution_claimed',
                      'whole_cold_qualified', 'whole_native_delivery_qualified'):
            self.assertIs(native[field], False)
        self.assertFalse(set(captured.rows).intersection(successor.CHECKOUT_ONLY))
        captured.verify()

    def test_current_caller_keeps_original_producer_reader_and_exact_support(self):
        captured = custody.Capture(ROOT)
        value = custody.profile(captured, current_package=True)
        self.assertEqual(value['current_manifest'], successor.pin(captured.read(successor.MANIFEST)))
        self.assertTrue(set(successor.ADDITIONAL_SUPPORT).issubset(value['additional_sdist_support']))
        scoped = value['primitive_archive_package_successor']
        self.assertEqual(scoped['physical_custody_module'], successor.AFTER_PIN)
        self.assertIs(scoped['native_source_inputs_unchanged'], True)
        self.assertIs(scoped['native_production_record_relabelled'], False)
        self.assertIs(scoped['whole_native_delivery_qualified'], False)
        production = successor.require_current_native_production(captured.read)
        self.assertIsInstance(production, dict)
        captured.verify()

    def test_custody_mutation_and_old_endpoint_are_refused(self):
        selected = json.loads(self.read(successor.PROFILE))
        before = successor.roundtrip(self.read(successor.TARGET), selected['source_relations'][successor.TARGET])
        for raw in (self.read(successor.TARGET) + b'\n', before):
            with self.subTest(bytes=len(raw)), self.assertRaises(ValueError):
                successor.profile(self.changed(successor.TARGET, raw))

    def test_each_support_and_registration_mutation_is_refused(self):
        for name in (*successor.ADDITIONAL_SUPPORT, *successor.REGISTRATION):
            with self.subTest(path=name), self.assertRaises(ValueError):
                successor.profile(self.changed(name, self.read(name) + b'\n'))

    def test_full_feature_binding_refuses_function_and_unlisted_neighbor(self):
        selected = json.loads(self.read(successor.PROFILE))
        after = self.read(successor.TARGET)
        before = successor.roundtrip(after, selected['source_relations'][successor.TARGET])
        successor.validate_feature(before, after)
        additions = (
            after + b'\ndef unreviewed_semantics():\n    return True\n',
            after.replace(NAMES[0].encode(), b'examples/hia_bootstrap/core_primitive_json_unknown.hepta'),
        )
        for raw in additions:
            with self.subTest(sha256=hashlib.sha256(raw).hexdigest()), self.assertRaises(ValueError):
                successor.validate_feature(before, raw)

    def test_actual_native_source_mutation_is_refused(self):
        name = 'examples/hia_bootstrap/source_release_stage_plan.hepta'
        self.assertIn(name, json.loads(self.read(successor.AUTHORITY))['paths'])
        with self.assertRaises(ValueError):
            successor.profile(self.changed(name, self.read(name) + b'\n'))

    def test_change_between_physical_reads_is_refused(self):
        calls = 0
        def changing(name):
            nonlocal calls
            raw = self.read(name)
            if name == successor.TARGET:
                calls += 1
                return raw if calls == 1 else raw + b'\n'
            return raw
        with self.assertRaises(ValueError):
            successor.profile(changing)
        self.assertGreater(calls, 1)


if __name__ == '__main__':
    unittest.main()

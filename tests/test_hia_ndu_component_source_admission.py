"""Synthetic admission fixtures; no fixture is a cold or product qualification."""
from pathlib import Path
from hashlib import sha256
import copy,json,stat,tempfile,unittest
from tools.qualify_hia_ndu_native_package import _admit_component_source,_check_component_source_snapshot

class NativeNduComponentSourceAdmissionTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.source=self.root/"source";self.source.mkdir()
        self.component=self.root/"component";self.component.mkdir()
        self.file=self.source/"module.hepta";self.file.write_bytes(b"complete synthetic source\n");self.file.chmod(0o644)
        self.snapshot={"module.hepta":{"bytes":len(self.file.read_bytes()),"sha256":sha256(self.file.read_bytes()).hexdigest(),"mode":0o644}}
        self.raw=(json.dumps(self.snapshot,sort_keys=True,indent=2)+"\n").encode()
        for name in ("source-before.json","source-after.json"):(self.component/name).write_bytes(self.raw)
        self.previous={"schema":"hepta.hia.ndu-native-component-wheel.v1","status":"PASS","scope":"DEVELOPMENT_ONLY_COMPONENT_WHEEL",
          "physical_inputs_unchanged":True,"matching_current_cold":False,"whole_native_delivery_qualified":False,
          "retained_runner_unchanged":True,"installed_bytes_modes_restored":True,"source_tree_fallback_used":False,
          "original_installed_methods":17,"default_entries":3,"rank_mutation_controls":97}
    def admit(self,report=None):
        return _admit_component_source(self.source,self.component,self.previous if report is None else report,Path.read_bytes)
    def test_exact_named_wheel_and_complete_physical_source(self):
        self.assertEqual(self.admit(),self.snapshot)
    def test_retained_original_source_unchanged_path(self):
        self.assertIsNone(self.admit({"status":"PASS","source_unchanged":True}))
        for value in (False,None,1,"true"):
            with self.subTest(value=value),self.assertRaises(ValueError):
                self.admit({"status":"PASS","source_unchanged":value})
    def test_unknown_schema_cannot_use_current_flag(self):
        report=dict(self.previous,schema="hepta.hia.ndu-native-component-wheel.v99")
        with self.assertRaises(ValueError):self.admit(report)
    def test_every_named_report_requirement_is_mandatory(self):
        for key in self.previous:
            if key=="schema":continue
            bad=dict(self.previous);bad.pop(key)
            with self.subTest(missing=key),self.assertRaises(ValueError):self.admit(bad)
        for key in ("physical_inputs_unchanged","retained_runner_unchanged","installed_bytes_modes_restored"):
            with self.subTest(false=key),self.assertRaises(ValueError):
                self.admit(dict(self.previous,**{key:False,"source_unchanged":True}))
        with self.assertRaises(ValueError):self.admit(dict(self.previous,original_installed_methods=True))
    def test_both_complete_snapshot_files_are_required(self):
        for name in ("source-before.json","source-after.json"):
            p=self.component/name;p.unlink()
            with self.subTest(name=name),self.assertRaises(FileNotFoundError):self.admit()
            p.write_bytes(self.raw)
    def test_snapshot_mutation_and_foreign_domain_are_refused(self):
        altered=copy.deepcopy(self.snapshot);altered["module.hepta"]["sha256"]="0"*64
        (self.component/"source-after.json").write_text(json.dumps(altered))
        with self.assertRaises(ValueError):self.admit()
        for name in ("source-before.json","source-after.json"):(self.component/name).write_text(json.dumps(altered))
        with self.assertRaises(ValueError):self.admit()
    def test_actual_bytes_modes_names_and_symlinks_are_checked(self):
        self.file.write_bytes(b"x"*len(self.file.read_bytes()))
        with self.assertRaises(ValueError):self.admit()
        self.file.write_bytes(b"complete synthetic source\n");self.file.chmod(0o600)
        with self.assertRaises(ValueError):self.admit()
        self.file.chmod(0o644);extra=self.source/"extra";extra.write_bytes(b"x")
        with self.assertRaises(ValueError):self.admit()
        extra.unlink();self.file.unlink()
        with self.assertRaises(ValueError):self.admit()
        target=self.root/"target";target.write_bytes(b"complete synthetic source\n");self.file.symlink_to(target)
        with self.assertRaises(ValueError):self.admit()
    def test_terminal_physical_mutation_is_refused(self):
        captured=self.admit();self.file.write_bytes(b"later mutation")
        with self.assertRaises(ValueError):_check_component_source_snapshot(self.source,captured)
    def test_noncanonical_extent_and_digest_records_are_refused(self):
        mutations=[{},{"module.hepta":{"bytes":True,"sha256":self.snapshot["module.hepta"]["sha256"],"mode":0o644}},
           {"module.hepta":dict(self.snapshot["module.hepta"],sha256="g"*64)},
           {"module.hepta":dict(self.snapshot["module.hepta"],mode=True)},
           {"module.hepta":dict(self.snapshot["module.hepta"],extra=1)}]
        for value in mutations:
            raw=(json.dumps(value)+"\n").encode()
            for name in ("source-before.json","source-after.json"):(self.component/name).write_bytes(raw)
            with self.subTest(value=value),self.assertRaises(ValueError):self.admit()

if __name__=="__main__":unittest.main()

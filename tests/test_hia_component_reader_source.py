"""Physical refusal controls for the current component reader's exact history."""
from contextlib import contextmanager
from pathlib import Path
import importlib.util
import os
import stat
import sys
import tempfile
import unittest
from unittest.mock import patch

from tests import hia_installed_resource_history as existing
from tools import hia_component_reader_source as subject

ROOT = Path(__file__).resolve().parents[1]


class ComponentReaderSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.current = (ROOT / subject.COMPONENT).read_bytes()
        cls.prior, cls.admission = subject.prepare(ROOT, cls.current)
        cls.files = dict(cls.admission.captured)

    @classmethod
    def tearDownClass(cls):
        subject.verify_unchanged(cls.admission)

    def stage(self):
        owner = tempfile.TemporaryDirectory(prefix='hia-component-reader-source-')
        self.addCleanup(owner.cleanup)
        root = Path(owner.name)
        for name, (raw, mode) in self.files.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(mode)
        return root

    @contextmanager
    def change(self, root, name, raw):
        path = root / name
        previous, mode = path.read_bytes(), stat.S_IMODE(path.stat().st_mode)
        if raw is None:
            path.unlink()
        else:
            path.write_bytes(raw)
        try:
            yield path
        finally:
            if path.is_symlink():
                path.unlink()
            path.write_bytes(previous)
            path.chmod(mode)

    def test_complete_current_reader_keeps_the_exact_bidirectional_predecessor(self):
        self.assertEqual(subject.pin(self.current), subject.CURRENT)
        self.assertEqual(subject.pin(self.prior), subject.ORIGINAL)
        self.assertEqual(self.prior, existing.component_authoring_predecessor(
            subject.COMPONENT, self.current, root=ROOT))
        self.assertEqual(set(self.files), {
            subject.COMPONENT, subject.HISTORY, subject.FIXTURE, subject.SOURCE})
        self.assertEqual((ROOT / subject.COMPONENT).read_bytes(), self.current)
        proof = self.admission.review
        self.assertEqual(proof['physical'], subject.CURRENT)
        self.assertEqual(proof['comparison'], subject.ORIGINAL)
        self.assertEqual(proof['inputs'],
                         {name: subject.pin(raw) for name, (raw, _) in self.files.items()})
        for name in ('historical_bytes_executed',
                     'original_caller_qualification_transferred',
                     'native_distribution_qualified'):
            self.assertIs(proof[name], False)

    def test_selected_foreign_root_retains_all_physical_sources_and_authorities(self):
        root = self.stage()
        reads = []

        def take(path):
            self.assertTrue(path.is_relative_to(root))
            reads.append(path.relative_to(root).as_posix())
            return path.read_bytes()

        prior, admission = subject.prepare(root, self.current, take=take)
        self.assertEqual(prior, self.prior)
        self.assertEqual(admission.review, self.admission.review)
        self.assertEqual(set(reads), set(self.files))
        subject.verify_unchanged(admission)

    def test_old_unknown_truncated_and_mutable_inputs_cannot_claim_the_new_relation(self):
        called = []

        def forbidden(path):
            called.append(path)
            raise AssertionError('authority read before complete current identity')

        for raw in (self.prior, self.current + b'\n', self.current[:-1],
                    bytearray(self.current), memoryview(self.current)):
            with self.subTest(type=type(raw).__name__, size=len(raw)):
                with self.assertRaises(ValueError):
                    subject.prepare(ROOT, raw, take=forbidden)
        self.assertEqual(called, [])

    def test_every_consumed_physical_input_rejects_missing_or_changed_bytes(self):
        root = self.stage()
        for name, (raw, _) in self.files.items():
            for changed in (None, raw + b'\n'):
                with self.subTest(path=name, missing=changed is None):
                    with self.change(root, name, changed):
                        with self.assertRaises(ValueError):
                            subject.prepare(root, self.current)

    def test_physical_and_callback_views_cannot_form_a_mixed_source_group(self):
        root = self.stage()
        with self.change(root, subject.COMPONENT, self.prior):
            with self.assertRaises(ValueError):
                subject.prepare(root, self.current)

        def old_source(path):
            return self.prior if path == root / subject.COMPONENT else path.read_bytes()

        with self.assertRaises(ValueError):
            subject.prepare(root, self.current, take=old_source)
        for name in (subject.HISTORY, subject.FIXTURE):
            with self.subTest(authority=name):
                def mixed(path):
                    raw = path.read_bytes()
                    return raw + b'\n' if path == root / name else raw
                with self.assertRaises(ValueError):
                    subject.prepare(root, self.current, take=mixed)

    def test_every_source_byte_and_mode_is_rechecked_at_terminal(self):
        root = self.stage()
        for name, (raw, mode) in self.files.items():
            with self.subTest(path=name):
                _, admission = subject.prepare(root, self.current)
                with self.change(root, name, raw + b'\n'):
                    with self.assertRaises(ValueError):
                        subject.verify_unchanged(admission)
                path = root / name
                path.chmod(mode ^ 0o020)
                try:
                    with self.assertRaises(ValueError):
                        subject.verify_unchanged(admission)
                finally:
                    path.chmod(mode)
                subject.verify_unchanged(admission)

    def test_symlinks_hardlinks_and_parent_aliases_are_not_physical_inputs(self):
        root = self.stage()
        path = root / subject.COMPONENT
        raw, mode = self.files[subject.COMPONENT]
        path.unlink()
        path.symlink_to(ROOT / subject.COMPONENT)
        try:
            with self.assertRaises(ValueError):
                subject.prepare(root, self.current)
        finally:
            path.unlink()
            path.write_bytes(raw)
            path.chmod(mode)
        alias = root / 'component-link.py'
        os.link(path, alias)
        try:
            with self.assertRaises(ValueError):
                subject.prepare(root, self.current)
        finally:
            alias.unlink()
        original = root / 'tests'
        held = root / 'held-tests'
        original.rename(held)
        original.symlink_to(held, target_is_directory=True)
        try:
            with self.assertRaises(ValueError):
                subject.prepare(root, self.current)
        finally:
            original.unlink()
            held.rename(original)
        subject.prepare(root, self.current)

    def test_final_callback_cannot_change_an_input_that_was_already_checked(self):
        root = self.stage()
        armed = []
        touched = []
        target = root / subject.COMPONENT

        def take(path):
            raw = path.read_bytes()
            if armed and path == root / subject.SOURCE:
                target.write_bytes(self.current + b'\n')
                touched.append(True)
            return raw

        _, admission = subject.prepare(root, self.current, take=take)
        armed.append(True)
        try:
            with self.assertRaises(ValueError):
                subject.verify_unchanged(admission)
            self.assertTrue(touched)
        finally:
            target.write_bytes(self.current)
            target.chmod(self.files[subject.COMPONENT][1])

    def test_executing_reader_origin_is_bound_and_rechecked(self):
        root = self.stage()
        origin = root / 'loaded-source-copy.py'
        raw = (ROOT / subject.HISTORY).read_bytes()
        origin.write_bytes(raw)
        # A source-only origin stand-in exercises the already-loaded reader
        # custody path; it is not an execution or native qualification claim.
        with patch.object(existing, '__file__', str(origin)):
            _, admission = subject.prepare(root, self.current)
            origin.write_bytes(raw + b'\n')
            with self.assertRaises(ValueError):
                subject.verify_unchanged(admission)
            with self.assertRaises(ValueError):
                subject.prepare(root, self.current)
        with patch.object(existing, '__file__', None):
            with self.assertRaises(ValueError):
                subject.prepare(root, self.current)


    def test_first_admission_rejects_source_changed_after_import(self):
        root = self.stage()
        path = root / subject.SOURCE
        raw = path.read_bytes()
        name = 'hia_component_reader_import_custody_control'
        specification = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(specification)
        with patch.dict(sys.modules, {name: module}):
            specification.loader.exec_module(module)
            self.assertEqual(module._EXECUTED_SOURCE, raw)
            self.assertEqual(module._EXECUTED_PATH, path)
            addition = b'\n# post-import source change before first admission'
            self.assertEqual(len(addition), 51)
            path.write_bytes(raw + addition)
            try:
                with self.assertRaisesRegex(ValueError, 'import-time source'):
                    module.prepare(root, self.current)
            finally:
                path.write_bytes(raw)
            # The import snapshot also binds the actual loaded source path.
            other = root / 'other-executed-source.py'
            other.write_bytes(raw)
            with patch.object(module, '__file__', str(other)):
                with self.assertRaisesRegex(ValueError, 'import-time source'):
                    module.prepare(root, self.current)
            original, admission = module.prepare(root, self.current)
            self.assertEqual(original, self.prior)
            module.verify_unchanged(admission)

    def test_capture_aliases_and_scope_cannot_be_rewritten_after_admission(self):
        root = self.stage()
        _, admission = subject.prepare(root, self.current)
        saved = admission.captured[subject.COMPONENT]
        admission.captured[subject.COMPONENT] = (self.prior, saved[1])
        with self.assertRaises(ValueError):
            subject.verify_unchanged(admission)
        admission.captured[subject.COMPONENT] = saved
        take = admission.take
        admission.take = lambda path: path.read_bytes()
        with self.assertRaises(ValueError):
            subject.verify_unchanged(admission)
        admission.take = take
        previous_root = admission.root
        admission.root = ROOT
        with self.assertRaises(ValueError):
            subject.verify_unchanged(admission)
        admission.root = previous_root
        proof = admission.review
        proof['native_distribution_qualified'] = True
        self.assertIs(admission.review['native_distribution_qualified'], False)
        subject.verify_unchanged(admission)


if __name__ == '__main__':
    unittest.main()

"""A shared pathname prefix must never replace a fresh physical source read.

These controls exercise current descriptor reads and real checkout resources.
The two callback controls inject a changed resource-location answer only; they
do not stand in for a compiled native image or the original runtime deadlines.
"""
from collections import Counter
from pathlib import Path
import os
import tempfile
import unittest
from unittest.mock import patch

from hepta import hia_current_checker_sources as sources


class CurrentCheckerPathPhaseTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='hia-source-path-phase-')
        self.addCleanup(temporary.cleanup)
        self.foreign = Path(temporary.name)
        self.snapshot = sources.SourceSnapshot(())
        self.native_name = next(name for name in reversed(self.snapshot.raw)
                                if name.endswith('.hepta'))
        self.native_path = sources._physical(self.native_name, root=self.snapshot.root)

    def test_repeated_checks_keep_each_named_physical_read_and_mode(self):
        actual_read = sources.read_source_record
        observations = []
        for _ in range(2):
            with patch.object(sources, 'read_source_record', wraps=actual_read) as read:
                self.snapshot.check()
            observed = Counter(str(call.args[0]) for call in read.call_args_list)
            self.assertTrue(set(self.snapshot.physical) <= set(observed))
            observations.append(observed)
        self.assertEqual(observations[0], observations[1])
        self.assertEqual(set(self.snapshot.physical.values()), set(self.snapshot.raw))

    def test_another_resource_location_is_rejected_before_consumption(self):
        with patch.object(sources, 'source_resource_path',
                          side_effect=lambda anchor, name: self.foreign / name), \
             self.assertRaisesRegex(ValueError, 'source locations changed'):
            self.snapshot.check()
        self.snapshot.check()

    def test_location_changed_by_the_last_native_read_is_rejected(self):
        actual_read, actual_route = sources.read_source_record, sources.source_resource_path
        changed = [False]

        def read(path):
            result = actual_read(path)
            if Path(path) == self.native_path:
                changed[0] = True
            return result

        def route(anchor, name):
            return self.foreign / name if changed[0] else actual_route(anchor, name)

        with patch.object(sources, 'source_resource_path', side_effect=route), \
             patch.object(sources, 'read_source_record', side_effect=read), \
             self.assertRaisesRegex(ValueError, 'source locations changed'):
            self.snapshot.check()
        self.assertTrue(changed[0])
        self.snapshot.check()

    def test_location_changed_during_initial_capture_is_rejected(self):
        actual_read, actual_route = sources.read_source_record, sources.source_resource_path
        changed = [False]

        def read(path):
            result = actual_read(path)
            if Path(path) == self.native_path:
                changed[0] = True
            return result

        def route(anchor, name):
            return self.foreign / name if changed[0] else actual_route(anchor, name)

        with patch.object(sources, 'source_resource_path', side_effect=route), \
             patch.object(sources, 'read_source_record', side_effect=read), \
             self.assertRaisesRegex(ValueError, 'source locations changed'):
            sources.SourceSnapshot(())
        self.assertTrue(changed[0])

    def test_real_checkout_to_installed_location_change_is_rejected(self):
        project = sources.ROOT / 'pyproject.toml'
        held = self.foreign / 'original-pyproject.toml'
        raw, mode = sources.read_source_record(project)
        project.rename(held)
        try:
            with self.assertRaisesRegex(ValueError, 'source locations changed'):
                self.snapshot.check()
        finally:
            held.rename(project)
        self.assertEqual(sources.read_source_record(project), (raw, mode))
        self.snapshot.check()

    def test_same_byte_symlink_after_a_warm_check_is_rejected(self):
        self.snapshot.check()
        held = self.foreign / 'native-source.hepta'
        before = sources.read_source_record(self.native_path)
        self.native_path.rename(held)
        try:
            self.native_path.symlink_to(held)
            with self.assertRaises((OSError, ValueError)):
                self.snapshot.check()
        finally:
            self.native_path.unlink(missing_ok=True)
            held.rename(self.native_path)
        self.assertEqual(sources.read_source_record(self.native_path), before)
        self.snapshot.check()

    def test_warm_source_bytes_and_mode_are_still_independently_rejected(self):
        raw, mode = sources.read_source_record(self.native_path)
        try:
            self.native_path.write_bytes(raw + b'\n')
            with self.assertRaisesRegex(ValueError, 'source changed'):
                self.snapshot.check()
            self.native_path.write_bytes(raw)
            self.native_path.chmod(mode ^ 0o100)
            with self.assertRaisesRegex(ValueError, 'source changed'):
                self.snapshot.check()
        finally:
            self.native_path.write_bytes(raw)
            self.native_path.chmod(mode)
        self.snapshot.check()

    def test_location_changed_by_final_module_callback_is_rejected(self):
        actual_modules, actual_route = self.snapshot._check_modules, sources.source_resource_path
        changed = [False]

        def modules(*args, **keywords):
            result = actual_modules(*args, **keywords)
            changed[0] = True
            return result

        def route(anchor, name):
            return self.foreign / name if changed[0] else actual_route(anchor, name)

        with patch.object(self.snapshot, '_check_modules', side_effect=modules), \
             patch.object(sources, 'source_resource_path', side_effect=route), \
             self.assertRaisesRegex(ValueError, 'source locations changed'):
            self.snapshot.check()
        self.assertTrue(changed[0])
        self.snapshot.check()


    def test_warm_path_projection_still_observes_each_phase_resource_root(self):
        names = tuple(self.snapshot.raw)
        actual = sources.source_resource_path
        sources._path_projection.cache_clear()
        with patch.object(sources, 'source_resource_path', wraps=actual) as lookup:
            before = sources._physical_paths(names)
            self.assertEqual(lookup.call_count, 1)
            after = sources._physical_paths(names)
            self.assertEqual(lookup.call_count, 2)
        self.assertEqual(before, after)
        self.assertIsNot(before, after)
        before.clear()
        self.assertEqual(sources._physical_paths(names), after)

    def test_warm_path_projection_cannot_mask_a_new_prefix_answer(self):
        names = tuple(self.snapshot.raw)
        current = sources._physical_paths(names)
        with patch.object(sources, 'source_resource_path', return_value=self.foreign):
            foreign = sources._physical_paths(names)
            self.assertNotEqual(current, foreign)
            with self.assertRaisesRegex(ValueError, 'source locations changed'):
                self.snapshot.check()
        self.snapshot.check()

    def test_warm_path_projection_keeps_original_complete_name_validation(self):
        sources._physical_paths(tuple(self.snapshot.raw))
        for name in ('../outside.py', 'hepta/../other.py', '/rooted.py',
                     'hepta//other.py', 'hepta/./other.py', 'hepta/other\\file.py',
                     'hepta/\u96ea.py', None, []):
            with self.subTest(name=name):
                with self.assertRaisesRegex(ValueError, 'source path'):
                    sources._physical_paths((name,))


if __name__ == '__main__':
    unittest.main()

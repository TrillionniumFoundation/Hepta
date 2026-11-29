"""Real source snapshots retain the setup inputs needed by a portable build."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from tools import hia_native_sdist as sdist
from tools import hia_selfhost_contract as contract
from tools import build_hia_native_distribution as distribution


ROOT = Path(__file__).resolve().parents[1]
SETUP_INPUTS = (
    'setup.py',
    'hepta/native/slot_mechanical_build.py',
    'hepta/native/slot_mechanical.c',
)


class SourceSnapshotSetupTests(unittest.TestCase):
    @contextmanager
    def fixture(self, extra=()):
        with tempfile.TemporaryDirectory(prefix='hia-setup-source-snapshot-') as directory:
            base = Path(directory)
            source, target = base / 'original', base / 'snapshot'
            source.mkdir(); target.mkdir()
            names = sorted(set(sdist.REQUIRED) | set(SETUP_INPUTS) | set(extra))
            for name in names:
                original = ROOT / name
                path = source / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(original.read_bytes())
                path.chmod(original.stat().st_mode & 0o777)
            environment = dict(os.environ,
                GIT_CONFIG_GLOBAL='/dev/null', GIT_CONFIG_NOSYSTEM='1',
                GIT_AUTHOR_NAME='HIA source fixture', GIT_AUTHOR_EMAIL='fixture@hia.invalid',
                GIT_COMMITTER_NAME='HIA source fixture', GIT_COMMITTER_EMAIL='fixture@hia.invalid')
            for argv in (['/usr/bin/git', 'init', '--quiet'],
                         ['/usr/bin/git', 'add', '--all', '--force'],
                         ['/usr/bin/git', '-c', 'commit.gpgsign=false', 'commit', '--quiet',
                          '-m', 'Record exact portable setup inputs']):
                subprocess.run(argv, cwd=source, env=environment,
                               check=True, capture_output=True)
            # The real producer must include its own setup closure even when
            # the separately declared HIA source inventory has no such entries.
            with patch.object(contract, 'SOURCE_FILES', ()):
                yield source, target

    def test_portable_snapshot_contains_and_materializes_actual_setup_inputs(self):
        self.assertTrue(set(SETUP_INPUTS) <= set(sdist.REQUIRED))
        with self.fixture() as (source, target):
            report = sdist.stage_source_snapshot(target, root=source)
            self.assertTrue(set(SETUP_INPUTS) <= set(report['files']))
            with sdist.materialized_source(target) as (actual, identity):
                self.assertNotEqual(identity['new_build_source_head'], identity['origin_head'])
                self.assertFalse(identity['historical_commit_recovered'])
                for name in report['files']:
                    self.assertEqual((actual / name).read_bytes(), (source / name).read_bytes())
                    self.assertEqual((actual / name).stat().st_mode & 0o777,
                                     (source / name).stat().st_mode & 0o777)

    def test_missing_physical_setup_helper_cannot_publish_a_snapshot_marker(self):
        with self.fixture() as (source, target):
            (source / SETUP_INPUTS[1]).unlink()
            with self.assertRaises((OSError, ValueError)):
                sdist.stage_source_snapshot(target, root=source)
            self.assertFalse((target / sdist.MARKER).exists())

    def test_record_omitting_setup_helper_is_refused_before_materialization(self):
        with self.fixture() as (source, target):
            report = sdist.stage_source_snapshot(target, root=source)
            del report['files'][SETUP_INPUTS[1]]
            (target / sdist.MARKER).write_text(json.dumps(report) + '\n')
            with self.assertRaisesRegex(ValueError, 'unrecognized native source distribution'):
                with sdist.materialized_source(target):
                    self.fail('an incomplete setup closure was materialized')

    def test_late_physical_setup_source_drift_is_detected(self):
        with self.fixture() as (source, target):
            original = distribution.fingerprint
            last = target / max(sdist.REQUIRED)
            changed = False

            def observed(path):
                nonlocal changed
                value = original(path)
                if Path(path) == last and not changed:
                    changed = True
                    helper = source / SETUP_INPUTS[1]
                    helper.write_bytes(helper.read_bytes() + b'\n')
                return value

            with patch.object(distribution, 'fingerprint', observed):
                with self.assertRaisesRegex(ValueError, 'source input changed at staging readback'):
                    sdist.stage_source_snapshot(target, root=source)
            self.assertTrue(changed)

    def test_complete_tracked_project_is_captured_without_untracked_process_files(self):
        extra = ('tools/hia_release_contract.py', 'hepta/__init__.py')
        with self.fixture(extra) as (source, target):
            (source / 'untracked-process.log').write_text('temporary diagnostic output')
            report = sdist.stage_source_snapshot(target, root=source)
            self.assertTrue(set(extra) <= set(report['files']))
            self.assertNotIn('untracked-process.log', report['files'])
            with sdist.materialized_source(target) as (actual, _):
                for name in extra:
                    self.assertEqual((actual / name).read_bytes(), (source / name).read_bytes())

    def test_deleted_tracked_dependency_prevents_marker_publication(self):
        name = 'tools/hia_release_contract.py'
        with self.fixture((name,)) as (source, target):
            (source / name).unlink()
            with self.assertRaises((OSError, ValueError)):
                sdist.stage_source_snapshot(target, root=source)
            self.assertFalse((target / sdist.MARKER).exists())

    def _late_git_change(self, kind):
        name = 'tools/hia_release_contract.py'
        with self.fixture((name,)) as (source, target):
            original = distribution.fingerprint
            last = target / max((*sdist.REQUIRED, name))
            changed = False
            def observed(path):
                nonlocal changed
                value = original(path)
                if Path(path) == last and not changed:
                    changed = True
                    if kind == 'add':
                        added = source / 'new-tracked-input.py'
                        added.write_text('VALUE = 1\n')
                        argv = ['add', '--', added.name]
                    elif kind == 'remove':
                        argv = ['rm', '--cached', '--', name]
                    else:
                        argv = ['-c', 'user.name=HIA source fixture',
                                '-c', 'user.email=fixture@hia.invalid',
                                '-c', 'commit.gpgsign=false', 'commit', '--allow-empty',
                                '--quiet', '-m', 'Move the actual build origin']
                    subprocess.run(['/usr/bin/git', *argv], cwd=source,
                                   check=True, capture_output=True)
                return value
            with patch.object(distribution, 'fingerprint', observed):
                with self.assertRaisesRegex(ValueError, 'Git origin or complete tracked inventory changed'):
                    sdist.stage_source_snapshot(target, root=source)
            self.assertTrue(changed)
            self.assertFalse((target / sdist.MARKER).exists())

    def test_last_capture_cannot_add_a_tracked_input(self):
        self._late_git_change('add')

    def test_last_capture_cannot_remove_a_tracked_input(self):
        self._late_git_change('remove')

    def test_last_capture_cannot_change_the_actual_git_origin(self):
        self._late_git_change('head')


if __name__ == '__main__':
    unittest.main()

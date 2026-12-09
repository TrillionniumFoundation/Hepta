"""Independent physical cuts for the source contract capture repair."""
from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import time
import unittest
from unittest.mock import patch

ROOT = Path('<audit-worktree>')
sys.path.insert(0, str(ROOT))
from tests import test_hia_source_contract_input_capture as fixture


class PhysicalReview(unittest.TestCase):
    def setUp(self):
        self.fixture = fixture.SourceContractInputCaptureTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)

    def test_unlinked_original_path_after_descriptor_admission_is_refused(self):
        for name, path, call in self.fixture.readers():
            with self.subTest(reader=name):
                raw = path.read_bytes()
                with self.fixture.observe_reads(path, path.unlink) as (reads, changed):
                    self.fixture.refuse(call)
                self.assertEqual(changed, [True])
                self.assertTrue(reads)
                path.write_bytes(raw)

    def test_stable_authority_symlink_swapped_to_fifo_before_open_is_refused(self):
        path = self.fixture.catalog
        expected = fixture.authority.load_native_source_authority(path)
        original = path.with_name('original-catalog.json')
        path.rename(original)
        path.symlink_to(original.name)
        self.assertEqual(fixture.authority.load_native_source_authority(path), expected)
        fifo = path.with_name('replacement-fifo')
        os.mkfifo(fifo, 0o600)
        def redirect():
            path.unlink()
            path.symlink_to(fifo.name)
        with self.fixture.before_open(path, redirect) as changed:
            self.fixture.refuse(lambda: fixture.authority.load_native_source_authority(path))
        self.assertEqual(changed, [True])

    def test_native_source_shrinking_after_admission_is_refused(self):
        path = self.fixture.source
        before = path.stat()
        def shrink():
            with path.open('r+b', buffering=0) as stream:
                stream.truncate(before.st_size - 7)
                os.fsync(stream.fileno())
        with self.fixture.observe_reads(path, shrink) as (reads, changed):
            self.fixture.refuse(lambda: fixture.admit.native_authority_contract(
                self.fixture.root, self.fixture.catalog))
        self.assertEqual(changed, [True])
        self.assertEqual(path.stat().st_size, before.st_size - 7)
        self.assertEqual(sum(row['returned'] for row in reads), before.st_size - 7)

    def test_exact_original_one_mib_authority_limit_remains_accepted(self):
        path = self.fixture.catalog
        raw = path.read_bytes()
        expected = fixture.authority.load_native_source_authority(path)
        path.write_bytes(raw + b' ' * (1048576 - len(raw)))
        before_fds = self.fixture.fds()
        with self.fixture.observe_reads(path) as (reads, changed):
            self.assertEqual(fixture.authority.load_native_source_authority(path), expected)
        self.assertEqual(sum(row['returned'] for row in reads), 1048576)
        self.assertEqual(changed, [])
        self.assertEqual(self.fixture.fds(), before_fds)

    def test_fragmented_actual_regular_file_reads_preserve_all_three_results(self):
        original_fdopen = os.fdopen
        counts = []
        class Fragmented:
            def __init__(self, stream):
                self.stream = stream
            def __enter__(self):
                self.stream.__enter__()
                return self
            def __exit__(self, *args):
                return self.stream.__exit__(*args)
            def fileno(self):
                return self.stream.fileno()
            def read(self, size=-1):
                data = self.stream.read(min(size, 7))
                counts.append(len(data))
                return data
        def fragmented(fd, *args, **kwargs):
            return Fragmented(original_fdopen(fd, *args, **kwargs))
        for name, path, call in self.fixture.readers():
            with self.subTest(reader=name):
                expected = call()
                before_fds = self.fixture.fds()
                with patch.object(os, 'fdopen', fragmented):
                    self.assertEqual(call(), expected)
                self.assertEqual(self.fixture.fds(), before_fds)
        self.assertGreater(len(counts), 50)
        self.assertLessEqual(max(counts), 7)


if __name__ == '__main__':
    out = Path(__file__).parent
    paths = ['tools/hia_release_contract.py', 'tools/hia_native_worker_source_authority.py',
             'tools/generate_hia_source_release_cold_admit.py',
             'tests/test_hia_source_contract_input_capture.py']
    def pins():
        return {p: {'bytes': (ROOT/p).stat().st_size,
                    'sha256': sha256((ROOT/p).read_bytes()).hexdigest()} for p in paths}
    before = pins()
    start = time.monotonic()
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(PhysicalReview)
    with (out/'source-contract-independent-review.stderr').open('x') as stream:
        result = unittest.TextTestRunner(verbosity=2, stream=stream).run(suite)
    after = pins()
    report = {'schema': 'hia.audit.source-contract-independent-physical-review.v1',
              'parent': '7479a34c3d33eb8dca133400d8fe962d68ebf4d5',
              'methods': result.testsRun, 'failures': len(result.failures),
              'errors': len(result.errors), 'skips': len(result.skipped),
              'source_before': before, 'source_after': after,
              'source_unchanged': before == after,
              'elapsed_seconds': time.monotonic() - start,
              'script_sha256': sha256(Path(__file__).read_bytes()).hexdigest(),
              'native_execution_qualified': False}
    report['passed'] = (result.testsRun == 5 and result.wasSuccessful()
                        and not result.skipped and before == after)
    (out/'source-contract-independent-review.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ('source_before','source_after')}))
    raise SystemExit(0 if report['passed'] else 1)

"""The wheel frontend obtains B3 only from the complete cold-report reader."""
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import subprocess
import sys
import unittest
from unittest.mock import patch

from tools import hia_wheel_backend as backend
from tools import hia_cold_compiler as compiler
from tools import replay_hia_selfhost_cold as replay


class WheelColdCompilerBindingTests(unittest.TestCase):
    def test_actual_hosted_export_keeps_the_contract_reader_import_closure(self):
        from tools.hia_selfhost_contract import SOURCE_FILES
        root = Path(__file__).resolve().parents[1]
        names = ('tools/hia_release_contract.py',
                 'tools/hia_native_worker_source_authority.py',
                 'tools/hia_selfhost_contract.py', 'tools/hia_selfhost_limits.py')
        self.assertTrue(set(names) <= set(SOURCE_FILES), sorted(set(names) - set(SOURCE_FILES)))
        with tempfile.TemporaryDirectory() as directory:
            exported = Path(directory)
            for name in names:
                target = exported / name; target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes((root / name).read_bytes()); target.chmod(0o400)
            code = ("import sys;sys.path.insert(0,sys.argv[1]);"
                    "from tools.hia_release_contract import source_domain;"
                    "assert source_domain({'source_identity':{'roles':"
                    "{'seed_entry':'tools/qualify_hia_selfhost.py:build_seed'}}})=='hosted'")
            result = subprocess.run([sys.executable, '-I', '-S', '-B', '-c', code, str(exported)],
                                    cwd=exported, capture_output=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr.decode(errors='replace'))
            for name in names:
                self.assertEqual((exported / name).read_bytes(), (root / name).read_bytes())

    def test_success_uses_the_admitted_physical_location_after_replay(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            report = root / 'cold.json'
            actual = root / 'actual-generation' / 'B3.flat'
            events = []
            raw = b'{"test_only_routing_observation":true}\n'
            def produce(path):
                self.assertEqual(path, report)
                path.write_bytes(raw)
                events.append('replay')
            def admit(path):
                self.assertEqual(path, report)
                self.assertEqual(path.read_bytes(), raw)
                self.assertEqual(events, ['replay'])
                events.append('reader')
                return actual
            # This is a routing unit control, not a cold qualification claim.
            with patch.object(replay, 'cold_replay', side_effect=produce), \
                    patch.object(compiler, 'compiler_from_cold_report', side_effect=admit):
                self.assertEqual(backend._cold_inputs(root), (actual, report))
            self.assertEqual(events, ['replay', 'reader'])

    def test_replay_error_never_reaches_the_compiler_reader(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(replay, 'cold_replay', side_effect=ValueError('actual replay refused')), \
                    patch.object(compiler, 'compiler_from_cold_report') as reader:
                with self.assertRaisesRegex(ValueError, 'actual replay refused'):
                    backend._cold_inputs(Path(directory))
                reader.assert_not_called()

    def test_reader_refusal_never_returns_a_historical_fallback_path(self):
        with tempfile.TemporaryDirectory() as directory:
            def produce(path):
                path.write_text('{}\n')
            with patch.object(replay, 'cold_replay', side_effect=produce), \
                    patch.object(compiler, 'compiler_from_cold_report',
                                 side_effect=ValueError('complete physical cold binding refused')):
                with self.assertRaisesRegex(ValueError, 'complete physical cold binding refused'):
                    backend._cold_inputs(Path(directory))

    def test_actual_reader_rejects_an_unknown_report_domain(self):
        with tempfile.TemporaryDirectory() as directory:
            def produce(path):
                path.write_text('{"schema":"unreviewed.cold.v0"}\n')
            with patch.object(replay, 'cold_replay', side_effect=produce):
                with self.assertRaisesRegex(ValueError, 'unrecognized cold source domain'):
                    backend._cold_inputs(Path(directory))

    def test_actual_reader_rejects_a_later_changed_generation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            raw = b'not-qualified-only-a-physical-drift-control'
            rows = []
            for name in ('first.flat', 'second.flat', 'third.flat'):
                path = root / name; path.write_bytes(raw)
                rows.append({'produced_image': str(path), 'produced_sha256': sha256(raw).hexdigest()})
            nested = root / 'nested.json'
            nested_raw = (json.dumps({'generations': rows}, sort_keys=True) + '\n').encode()
            nested.write_bytes(nested_raw)
            report = {'schema': 'hepta.hia.selfhost-cold-replay.v1',
                      'nested_report': str(nested),
                      'nested_report_sha256': sha256(nested_raw).hexdigest()}
            def produce(path):
                path.write_text(json.dumps(report) + '\n')
                (root / 'second.flat').write_bytes(raw + b'!')
            with patch.object(replay, 'cold_replay', side_effect=produce):
                with self.assertRaisesRegex(ValueError, 'legacy physical generation bytes differ'):
                    backend._cold_inputs(root)

    def test_actual_reader_rejects_a_changed_complete_nested_report(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); nested = root / 'nested.json'
            raw = b'{"generations":[]}\n'; nested.write_bytes(raw)
            def produce(path):
                path.write_text(json.dumps({'schema': 'hepta.hia.selfhost-cold-replay.v1',
                    'nested_report': str(nested), 'nested_report_sha256': sha256(raw).hexdigest()}) + '\n')
                nested.write_bytes(raw + b' ')
            with patch.object(replay, 'cold_replay', side_effect=produce):
                with self.assertRaisesRegex(ValueError, 'legacy nested cold report bytes differ'):
                    backend._cold_inputs(root)


if __name__ == '__main__':
    unittest.main()

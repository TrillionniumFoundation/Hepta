"""Full current stdio source stays distinct from the original131 data endpoint."""
from pathlib import Path
import tempfile
import unittest

from tools import hia_current_source_generation as history

ROOT = Path(__file__).resolve().parents[1]
CURRENT = {'bytes': 50679, 'sha256': '1737b0604bbaef91a76eb8034c21c61ca80cabae0d897cdc0001563382cf6765'}
PRIOR = {'bytes': 45571, 'sha256': 'a61b3445e179ffe2ac11cff4969b52904de593d8552b5cea2d30e374e745cfcb'}


class RetainedStdioSourceTests(unittest.TestCase):
    def setUp(self):
        from tests.hia_borrowed_u64_retained_inputs import bind
        bind(self, globals(), 'stdio')

    def test_full_current_module_and_unified_group_replay_the_complete_old_endpoint(self):
        captured = history.PhysicalHistory(ROOT, Path.read_bytes)
        physical = captured.capture(ROOT / history.STDIO_SOURCE)
        old, review = history.retained_stdio_source_predecessor(captured, physical)
        self.assertEqual(history.pin(physical), CURRENT)
        self.assertEqual(history.pin(old), PRIOR)
        self.assertEqual(captured.captures[history.STDIO_SOURCE], physical)
        self.assertEqual(review['original_git_blob'], 'da1059db1bd72271c93d9970630ad64599f405c6')
        self.assertEqual(review['current_git_blob'], 'cc43e9cd624305bebbf020933ab5acf1ae7e6d10')
        self.assertTrue(review['complete_inverse_and_forward_replay_verified'])
        self.assertFalse(review['current_test_module_rewritten'])
        self.assertFalse(review['current_product_execution_qualified'])
        sources, group = history._unified393_sources(captured, history.UNIFIED393_CURRENT)
        self.assertEqual({name: history.pin(raw) for name, raw in sources.items()},
                         history.UNIFIED393_PRIOR)
        self.assertEqual(group['complete_current_sources'][history.STDIO_SOURCE], CURRENT)
        self.assertEqual(group['complete_relation_current_sources'], history.UNIFIED393_CURRENT)
        self.assertEqual(group['original_131_source_domain_count'], 131)
        self.assertEqual(group['current_stdio_source_relation'], review)
        resource_review = group['current_resource_reader_relation']
        self.assertEqual(resource_review['complete_physical_current'], {
            'bytes': 35287, 'sha256': '779f30ac16c569f6c782ff194346ddfa2a85c923d9beae92f923a82f8cde4894'})
        self.assertEqual(resource_review['complete_retained_comparison'],
                         history.CURRENT_RESOURCE_INPUTS[history.RESOURCE_HISTORY])
        self.assertEqual(group['current_resource_companions'][history.RESOURCE_HISTORY],
                         resource_review['complete_physical_current'])
        self.assertEqual(group['retained_resource_companions'], history.CURRENT_RESOURCE_INPUTS)
        history._terminal_physical(captured)
        from tools.hia_selfhost_contract import SOURCE_FILES
        for name in (history.STDIO_SOURCE_FIXTURE, 'tests/test_hia_retained_stdio_source.py'):
            self.assertEqual(SOURCE_FILES.count(name), 1)

    def test_unknown_argument_file_or_authority_and_terminal_drift_are_rejected(self):
        names = (history.STDIO_SOURCE, history.STDIO_SOURCE_FIXTURE, history.ENGINE)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for name in names:
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes((ROOT / name).read_bytes())
            current = (root / history.STDIO_SOURCE).read_bytes()
            captured = history.PhysicalHistory(root, Path.read_bytes)
            with self.assertRaises(ValueError):
                history.retained_stdio_source_predecessor(captured, current + b'\n')
            for name in names:
                path = root / name
                original = path.read_bytes()
                with self.subTest(path=name):
                    path.write_bytes(original + b'\n')
                    try:
                        capture = history.PhysicalHistory(root, Path.read_bytes)
                        physical = (root / history.STDIO_SOURCE).read_bytes()
                        with self.assertRaises(ValueError):
                            history.retained_stdio_source_predecessor(capture, physical)
                    finally:
                        path.write_bytes(original)
            captured = history.PhysicalHistory(root, Path.read_bytes)
            history.retained_stdio_source_predecessor(captured, current)
            (root / history.STDIO_SOURCE).write_bytes(current + b'\n')
            with self.assertRaises(ValueError):
                history._terminal_physical(captured)

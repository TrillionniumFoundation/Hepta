"""Prevent a changed complete tool catalog from leaving Journal admission stale."""
from pathlib import Path
import unittest

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_agent_journal import document, SOURCE_PATH

ROOT = Path(__file__).resolve().parents[1]


class JournalCatalogBindingTests(unittest.TestCase):
    def test_complete_current_catalog_is_bound_by_the_original_author(self):
        self.assertEqual((ROOT / SOURCE_PATH).read_bytes(),
                         render_assembly(document()).encode(),
                         'regenerate agent_journal.hepta after changing its complete tool catalog')


if __name__ == '__main__':
    unittest.main()

"""Keep the independent decoder inside the unchanged selfhost source budget."""
from __future__ import annotations

import json
from pathlib import Path
import unittest


class SafeCoreDecoderAuthorBudgetTests(unittest.TestCase):
    def test_generated_decoder_fits_the_original_native_compiler_limits(self):
        from hepta.hia_agent_assembly import render_assembly
        from tools.generate_hia_safe_core_x64_decode import document

        root = Path(__file__).resolve().parents[1]
        limits = json.loads((root / "docs/HIA_SELFHOST_CORE_SUPPORT.json").read_text())["limits"]
        self.assertEqual(limits["functions"], 128)
        self.assertEqual(limits["blocks_total"], 1536)
        self.assertEqual(limits["instructions"], 8192)
        value = document()
        functions = value["functions"]
        blocks = [block for function in functions for block in function["blocks"]]
        self.assertLessEqual(len(functions), limits["functions"])
        self.assertLessEqual(len(blocks), limits["blocks_total"])
        self.assertLessEqual(sum(len(block["ops"]) for block in blocks), limits["instructions"])
        self.assertTrue(all(len(function["blocks"]) <= limits["blocks_per_function"]
                            for function in functions))
        self.assertEqual(
            (root / "examples/hia_bootstrap/safe_core_x64_decode.hepta").read_text(),
            render_assembly(value),
        )


if __name__ == "__main__":
    unittest.main()

# Copyright 2026 TrillionniumFoundation. SPDX-License-Identifier: Apache-2.0
"""Assemble the actual programs produced by all four .hepta.inc fragments."""
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT)]
from location import env, digest
from prepare import changed_source
from verify_words import stream_text
import cursor
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program import verify_program


class DecimalSources(unittest.TestCase):
    def test_batch(self):
        self.check_program(env.source_text, env.SOURCE, env.CORE)

    def test_length(self):
        self.check_program(changed_source,
            "dc8381ef91ac3d8a9343bbc4ffcf64b59966f982ff170ab22480276982ac8839",
            "3a3f76840b27b170703381e0a199e4161852040d8611c809862d164ac158698d")

    def test_stream(self):
        self.check_program(stream_text,
            "e123bf4c485b6ca09df5e18bf68168660d0b9dde1795f03f6723d346e9db116b",
            "90734f90b3213796f56cbc6aa363e0ebad50e441e4b6ed86e31c44f31160465a")

    def test_cursor(self):
        self.check_program(cursor.source,
            "4391b876d2daed0131556704de12162fce50265090a3c73494334408574d4990",
            "d680491556895c22884f1020082eb6013fe80aeed896be29621dcc2b440f2a36")

    def check_program(self, load, source_pin, core_pin):
        data = load(ROOT)
        self.assertEqual(digest(data), source_pin)
        program = verify_program(assemble_program(data))
        self.assertEqual(program.sha256, core_pin)
        self.assertEqual(program.as_dict()["schema"], "hepta.hia.program.v8")


if __name__ == "__main__":
    unittest.main()

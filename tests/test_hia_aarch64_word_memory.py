"""Public v9 AArch64 admission and direct object production.

Execution and whole-buffer canaries are covered by the independent AArch64
word-memory qualification tool; these tests make no execution claim.
"""
from copy import deepcopy
from pathlib import Path
import json
import platform
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_core_api import build_core, build_profiles
from hepta.hia_program import verify_program
from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
from tools.hia_word_memory_cases import WORD_OPS, foreign_program, owned_program

ROOT = Path(__file__).resolve().parents[1]


class AArch64WordMemoryTests(unittest.TestCase):
    def test_all_four_word_operations_are_publicly_emitted(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'owned.o'
            receipt = build_core(owned_program(), output, backend='aarch64-direct')
            self.assertTrue(output.is_file())
            self.assertTrue(set(WORD_OPS) <= set(receipt['supported_opcodes']))
            self.assertIn('hepta.hia.program.v9', receipt['supported_core_schemas'])
            self.assertTrue(receipt['claims']['direct_machine_code'])
            self.assertFalse(receipt['claims']['assembler_used'])
            self.assertFalse(receipt['claims']['native_execution_qualified'])
            declared = build_profiles()['aarch64-direct']
            self.assertEqual(declared['opcodes'], receipt['supported_opcodes'])
            self.assertEqual(declared['core_schemas'], receipt['supported_core_schemas'])

    def test_borrowed_word_io_uses_the_explicit_byte_abi(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'borrowed.o'
            receipt = build_core(foreign_program(), output, backend='aarch64-direct',
                                 foreign_buffer_exports=(('f0', 64),))
            self.assertEqual(receipt['foreign_buffer_exports'], [['f0', 64]])
            self.assertEqual(receipt['exports'], ['f0'])
            self.assertTrue(receipt['claims']['foreign_buffer_entrypoints_exposed'])
            self.assertFalse(receipt['claims']['backend_refinement_proved'])

    def test_v9_scalar_retains_existing_v8_machine_bytes(self):
        document = json.loads((ROOT / 'examples/hia_safe_core/scalar_add.core.hepta').read_text())
        document['schema'] = 'hepta.hia.program.v8'
        previous = emit_program_aarch64_direct(verify_program(document))
        document['schema'] = 'hepta.hia.program.v9'
        current = emit_program_aarch64_direct(verify_program(document))
        self.assertEqual(current.text_bytes, previous.text_bytes)
        self.assertEqual(current.object_bytes, previous.object_bytes)
        self.assertNotEqual(current.core_sha256, previous.core_sha256)

    def test_v8_cannot_silently_admit_v9_word_operations(self):
        document = deepcopy(owned_program())
        document['schema'] = 'hepta.hia.program.v8'
        with self.assertRaises(ValueError):
            verify_program(document)

    def test_word_memory_cannot_extend_a_narrow_scalar_qualification(self):
        from tools.hia_platform_evidence import main
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for mode in ('linux-x86_64-reference', 'macos-arm64-scalar-object-hosted',
                         'linux-aarch64-reference'):
                output = root / mode
                with self.subTest(mode=mode), self.assertRaisesRegex(ValueError, 'native Linux AArch64'):
                    main(['--mode', mode, '--expected-commit', '0' * 40,
                          '--fixtures', str(root / 'unread-fixtures'),
                          '--word-memory', '--output', str(output)])
                self.assertFalse(output.exists())

    def test_word_native_request_records_wrong_host_failure_without_fallback(self):
        from tools.hia_platform_evidence import main
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'evidence'
            # Always exercise a cold lazy uname result, independent of the
            # process-wide platform cache left by earlier source tests.
            uname = platform.uname_result('Linux', 'test-host', '0', '0', 'x86_64')
            with patch('platform.system', return_value='Linux'), \
                 patch('platform.machine', return_value='x86_64'), \
                 patch('platform.uname', return_value=uname), \
                 patch('subprocess.Popen', side_effect=AssertionError('unadmitted process')):
                with self.assertRaisesRegex(ValueError, 'actual native host differs'):
                    main(['--mode', 'linux-aarch64-native', '--expected-commit', '0' * 40,
                          '--word-memory', '--output', str(output)])
            report = json.loads((output / 'TERMINAL.json').read_bytes())
            self.assertEqual(report['status'], 'FAIL')
            self.assertTrue(report['word_memory_requested'])
            self.assertFalse(report['emulator_fallback'])
            self.assertEqual(report['commands'], [])

    def test_fresh_v9_object_producer_uses_no_external_codegen(self):
        child = r'''
import builtins,json,pathlib,subprocess,sys
sys.path.insert(0, sys.argv[1])
original = builtins.__import__
def restricted(name, *args, **kwargs):
    if any(part in name for part in ('llvm', 'hia_program_native', 'hia_machine_x64')):
        raise AssertionError('unselected object producer: ' + name)
    return original(name, *args, **kwargs)
builtins.__import__ = restricted
def no_process(*args, **kwargs):
    raise AssertionError('object producer started an external process')
subprocess.Popen = no_process
from hepta.hia_program import verify_program
from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
document = json.loads(pathlib.Path(sys.argv[2]).read_text())
image = emit_program_aarch64_direct(verify_program(document))
assert image.object_bytes[:7] == b'\x7fELF\x02\x01\x01'
assert not any('llvm' in name for name in sys.modules)
print(image.sha256)
'''
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'word.core.json'
            path.write_text(json.dumps(owned_program()))
            result = subprocess.run([sys.executable, '-I', '-B', '-c', child,
                str(ROOT), str(path)], cwd=ROOT, capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertRegex(result.stdout.strip(), r'^[0-9a-f]{64}$')


    def test_borrowed_caller_keeps_the_complete_frozen_240_case_oracle(self):
        from hashlib import sha256
        from tools.hia_aarch64_word_memory_fixtures import borrowed_case, borrowed_rows
        rows = borrowed_rows()
        self.assertEqual(len(rows), 240)
        wire = (json.dumps(rows, sort_keys=True, indent=2) + "\n").encode("ascii")
        self.assertEqual(sha256(wire).hexdigest(),
                         "b9aaa8c6573e6f00d40079f1348e0c38db52b9d09e3913bc4d474389901540da")
        case = borrowed_case(rows)
        self.assertEqual(case["document"], foreign_program())
        self.assertEqual(case["foreign"], (("f0", 64),))
        self.assertEqual(case["expected_lines"],
                         ["HIA_DIRECT_AARCH64 case " + str(i) + " 8" for i in range(240)]
                         + ["HIA_AARCH64 resources 0 0 0 0"])

    def test_borrowed_caller_table_preserves_all_bytes_with_one_checked_row_body(self):
        from tools.hia_aarch64_word_memory_fixtures import borrowed_case, borrowed_rows
        rows = borrowed_rows()
        caller = borrowed_case(rows)["caller"]
        declaration = "static const struct borrowed_row borrowed_cases[] = {\n"
        self.assertEqual(caller.count(declaration), 1)
        body = caller.split(declaration, 1)[1].split("\n};", 1)[0]
        actual = [json.loads(line.strip().removesuffix(",").replace("{", "[").replace("}", "]"))
                  for line in body.splitlines()]
        self.assertEqual(actual, [[row["size"], row["command"], row["initial"],
                                   row["target_after"], row["result_after"]] for row in rows])
        self.assertEqual(caller.count("if (f0("), 1)
        self.assertIn("static __attribute__((noinline)) int check_borrowed_row(", caller)
        for check in (
            "for (hepta_size i = 0; i < 17; ++i) if (source[i + 1] != row->command[i]) return 51;",
            "for (hepta_size i = 0; i < 64; ++i) if (target[i + 1] != row->target_after[i]) return 52;",
            "for (hepta_size i = 0; i < 8; ++i) if (result[i + 1] != row->result_after[i]) return 53;",
            "source[0] != 0x5a", "source[18] != 0x5a",
            "target[0] != 0xa5", "target[65] != 0xa5",
            "result[0] != 0xc3", "result[9] != 0xc3",
            "trace_case(index, 8);",
            "successful_allocations || releases || outstanding || denied_allocations ? 55 : 0;"):
            self.assertIn(check, caller)



if __name__ == '__main__':
    unittest.main()

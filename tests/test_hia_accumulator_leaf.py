"""Opt-in register-only scalar folds must preserve semantics and reject layout drift."""
from importlib.util import find_spec
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import unittest

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_machine_elf import write_elf_object
from hepta.hia_safe_core import (LEAF_LAYOUT, LEAF_ACCUMULATOR_POLICY, LEAF_ACCUMULATOR_ARTIFACT_PROFILE,
                                 SELFHOST_MULTI_U8_LAYOUT, SafeCoreRejected, validate_safe_core_artifact)


SOURCE = (Path(__file__).resolve().parents[1] / 'experiments/hia_assembler_android/sum.hepta').read_bytes()
OPTIONS = dict(artifact_layout=LEAF_LAYOUT, scalar_instruction_profile=LEAF_ACCUMULATOR_POLICY)
FLAGS = ['-m', 'elf_x86_64', '-shared', '-z', 'defs', '-z', 'noexecstack', '-z', 'relro',
         '-z', 'now', '--build-id=none', '--hash-style=both']
SUM = bytes.fromhex('48 89 f8 48 01 f0 48 81 e0 ff 00 00 00 c3')


@unittest.skipUnless(sys.platform == 'linux' and platform.machine() == 'x86_64' and
                     shutil.which('ld') and find_spec('z3'), 'GNU ld on Linux x86-64 and Z3 required')
class Accumulator(unittest.TestCase):
    def check(self, text=SUM, options=OPTIONS, source=SOURCE):
        core = assemble_program(source)
        obj = write_elf_object(text, [{'name':'combine', 'offset':0, 'size':len(text), 'global':True}], [])
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp)/'unit.o').write_bytes(obj)
            subprocess.run(['ld', *FLAGS, 'unit.o', '-o', 'unit.so'], cwd=tmp, timeout=10, check=True)
            elf = (Path(tmp)/'unit.so').read_bytes()
        return validate_safe_core_artifact(core, obj, elf, **options)

    def test_all_inputs_verified(self):
        result = self.check()
        self.assertEqual(result['profile'], LEAF_ACCUMULATOR_ARTIFACT_PROFILE)
        self.assertEqual(result['model_counts']['maximum_observed_stack_bytes'], 0)
        self.assertTrue(result['ok'] and result['complete'] and result['claims']['no_calls_imports_or_relocations'])
        self.assertEqual(result['subject']['u8_argument_count'], 2)

    def test_explicit_layout_selection_required(self):
        for cfg in ({'artifact_layout': LEAF_LAYOUT}, {**OPTIONS, 'artifact_layout': SELFHOST_MULTI_U8_LAYOUT},
                    {**OPTIONS, 'profile_version': 2}, {**OPTIONS, 'scalar_instruction_profile':'other'}):
            with self.subTest(cfg=cfg), self.assertRaises(SafeCoreRejected):
                self.check(options=cfg)

    def test_wrong_register_and_normalization_rejected_before_queries(self):
        for data in (SUM[:5]+b'\xf8'+SUM[6:], SUM[:9]+b'\x7f'+SUM[10:], SUM[:-8]+SUM[-1:],
                     SUM[:3]+SUM, SUM[:4]+b'\x31'+SUM[5:]):
            with self.subTest(data=data), self.assertRaises(SafeCoreRejected) as seen:
                self.check(data)
            self.assertIsNone(seen.exception.validation)

    def test_subtraction_conflicts_with_addition(self):
        with self.assertRaises(SafeCoreRejected) as seen:
            self.check(SUM[:4]+b'\x29'+SUM[5:])
        exc = seen.exception
        self.assertEqual(exc.validation['status'], 'refuted')
        self.assertFalse(exc.validation['claims'])
        self.assertNotEqual((exc.counterexample['abi_words'][1]*2) & 255, 0)

    def test_even_an_equivalent_reordered_addition_is_outside_policy(self):
        with self.assertRaisesRegex(SafeCoreRejected, 'argument order'):
            self.check(bytes.fromhex('48 89 f0 48 01 f8')+SUM[6:])


if __name__ == '__main__':
    unittest.main()

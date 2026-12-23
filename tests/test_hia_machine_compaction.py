"""Explicit v5 stack-slot omission, independent ABI/trap observations and custody."""
from __future__ import annotations

from copy import deepcopy
import ctypes
from pathlib import Path
import platform
import shutil
import signal
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_contract import PLAN_SCHEMA, validate
from hepta.hia_machine_plan import (
    MACHINE_V4, MACHINE_V5, MachinePlanRejected, VALUE_REGISTERS,
    compact_frame_witness, preservation_checks, validate_plan,
)
from hepta import hia_program_native as native
from hepta.hia_program import execute_program, verify_program
from tests.test_hia_program_native_review import (
    _abi_program, _bounds_program, ABI_WITNESS, BOUNDS_OBSERVER,
)
from tools.qualify_hia_machine_registers import (
    _block, _const, _function, _op, _ret, explicit_plan, fixture,
)

NATIVE = platform.system() == "Linux" and platform.machine() == "x86_64" and shutil.which("ld")
CC = shutil.which("cc")


def compact_plan(program, assignments=None, **kwargs):
    return {**explicit_plan(program, assignments, **kwargs), "schema": MACHINE_V5}


class CompactFrameValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        document, cls.assignments = fixture()
        cls.program = verify_program(document)

    def test_empty_v5_preserves_canonical_bytes_and_schema_remains_explicit(self):
        plan = compact_plan(self.program)
        validate(plan, PLAN_SCHEMA)
        self.assertEqual(native.emit_program_machine(self.program).object_bytes,
                         native.emit_program_machine(self.program, machine_plan=plan).object_bytes)
        for change in ({"stack_slots": {}}, {"frame_bytes": 0}, {"schema": "hepta.hia.agent.machine-plan.v6"}):
            with self.subTest(change=change), self.assertRaises(MachinePlanRejected):
                validate_plan(self.program, {**plan, **change})
        for field in plan:
            incomplete = deepcopy(plan)
            del incomplete[field]
            with self.subTest(field=field), self.assertRaises(MachinePlanRejected):
                validate_plan(self.program, incomplete)

    def test_v5_cannot_omit_resources_unknown_values_or_unsafe_register_lifetimes(self):
        invalid = [
            {"memory_calls": {"data": "r12"}},
            {"plus7": {"missing": "r8"}},
            {"plus7": {"x": "r8", "seven": "r8"}},
            {"plus7": {"x": "rax"}},
            {"across_calls": {"x": "r8"}},
            {"memory_calls": {"x": "r9"}},
        ]
        for assignments in invalid:
            with self.subTest(assignments=assignments), self.assertRaises(MachinePlanRejected):
                validate_plan(self.program, compact_plan(self.program, assignments))

    def test_independent_witness_accounts_for_each_frame_and_keeps_auxiliary_areas(self):
        plan = compact_plan(self.program, self.assignments)
        before = native.emit_program_machine(self.program, machine_plan={**plan, "schema": MACHINE_V4})
        after = native.emit_program_machine(self.program, machine_plan=plan)
        witness = compact_frame_witness(self.program, validate_plan(self.program, plan))
        self.assertEqual(dict(after.function_frames),
                         {name: row["planned_frame_bytes"] for name, row in witness["functions"].items()})
        for name, row in witness["functions"].items():
            self.assertEqual(row["omitted_scalar_slots"], sorted(self.assignments[name]))
            self.assertEqual(row["reserved_value_bytes"] - row["planned_value_bytes"],
                             8 * len(self.assignments[name]))
            self.assertEqual(row["reserved_frame_bytes"], dict(before.function_frames)[name])
            self.assertLess(row["planned_frame_bytes"], row["reserved_frame_bytes"], name)
            self.assertEqual(row["planned_frame_bytes"] % 16, 0)
        checks = preservation_checks(plan, self.program)
        self.assertIn("register_slot_compaction", [row["choice"] for row in checks])
        # Resource pairs remain in memory while their scalar arguments move.
        self.assertGreaterEqual(witness["functions"]["memory_calls"]["planned_value_bytes"], 32)

    def test_emission_rejects_frame_drift_and_old_plan_cannot_authorize_new_image(self):
        plan = compact_plan(self.program, self.assignments)
        render = native._Emitter.render

        def wrong_frame(emitter):
            result = render(emitter)
            name, size = emitter.frames[0]
            emitter.frames[0] = name, size + 16
            return result

        with patch.object(native._Emitter, "render", wrong_frame):
            with self.assertRaisesRegex(ValueError, "independent v5 layout witness"):
                native.emit_program_machine(self.program, machine_plan=plan)
        image = native.emit_program_machine(self.program, machine_plan=plan)
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaisesRegex(ValueError, "E_HIA_PROGRAM_ORIGIN"):
                native.compile_program_machine(image, program=self.program, kind="object",
                    output=Path(folder) / "wrong.o", machine_plan={**plan, "schema": MACHINE_V4})


@unittest.skipUnless(NATIVE, "v5 execution observations require Linux x86-64 and GNU ld")
class CompactFrameExecutionTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-frame-v5-")
        self.addCleanup(self.temporary.cleanup)
        self.folder = Path(self.temporary.name)

    def test_compaction_crosses_stack_probe_boundary_and_preserves_unassigned_spills(self):
        params = [("x", "u64")]
        operations = [_const("padding" + str(i), "u64", i) for i in range(700)]
        operations.append(_op("int.add.wrap", ["x", "padding699"], [("answer", "u64")]))
        program = verify_program({"schema": "hepta.hia.program.v1", "module": "compact_spills",
            "functions": [_function("answer", params, ["u64"], [_block("entry", params, operations, _ret("answer"))])]})
        assignments = {"answer": {"padding" + str(i): "r8" for i in range(600)}}
        plan = compact_plan(program, assignments)
        images = {}
        for schema in (MACHINE_V4, MACHINE_V5):
            selected = {**plan, "schema": schema}
            image = images[schema] = native.emit_program_machine(program, machine_plan=selected)
            path = self.folder / (schema.rsplit(".", 1)[-1] + ".so")
            native.compile_program_machine(image, program=program, output=path, linker="ld", machine_plan=selected)
            library = ctypes.CDLL(str(path))
            function = library.answer
            function.argtypes, function.restype = [ctypes.c_uint64], ctypes.c_uint64
            for value in (0, 1, (1 << 32), (1 << 64) - 1):
                self.assertEqual(function(value), (value + 699) & ((1 << 64) - 1))
        self.assertGreater(dict(images[MACHINE_V4].function_frames)["answer"], 4096)
        self.assertLess(dict(images[MACHINE_V5].function_frames)["answer"], 4096)
        self.assertEqual(dict(images[MACHINE_V4].function_frames)["answer"] -
                         dict(images[MACHINE_V5].function_frames)["answer"], 4800)
        self.assertLess(len(images[MACHINE_V5].text_bytes), len(images[MACHINE_V4].text_bytes))

    @unittest.skipUnless(CC, "independent SysV witness requires a C compiler")
    def test_sysv_callee_saves_dirty_narrow_and_stack_arguments_with_and_without_probes(self):
        program = verify_program(_abi_program())
        args = [-128, 250, -32767, 0xfeed, -2147483647, 0xdeadbeef,
                0x8123456789abcdef - (1 << 64), 0xfedcba9876543210, True, 0xa5]
        expected = execute_program(program, "narrow_mix", args)["result"]
        for compact_padding in (False, True):
            directory = self.folder / str(compact_padding)
            directory.mkdir()
            assignments = {"a" + str(i): reg for i, reg in enumerate(VALUE_REGISTERS)}
            if compact_padding:
                assignments.update({"padding" + str(i): "r8" for i in range(599)})
            plan = compact_plan(program, {"narrow_mix": assignments}, select="cmov_scalar", compact=True)
            image = native.emit_program_machine(program, machine_plan=plan)
            frame = dict(image.function_frames)["narrow_mix"]
            self.assertEqual(frame > 4096, not compact_padding)
            obj, witness, driver, binary = [directory / name for name in ("case.o", "witness.S", "driver.c", "observe")]
            native.compile_program_machine(image, program=program, output=obj, kind="object", machine_plan=plan)
            witness.write_text(ABI_WITNESS)
            driver.write_text('#include <stdint.h>\n#include <stdio.h>\nuint64_t abi_witness(void);\n'
                              'int main(void){printf("%llu\\n",(unsigned long long)abi_witness());return 0;}\n')
            built = subprocess.run([CC, "-O2", str(driver), str(witness), str(obj), "-o", str(binary)],
                                   capture_output=True, text=True, timeout=30)
            self.assertEqual(built.returncode, 0, built.stdout + built.stderr)
            observed = subprocess.run([str(binary)], capture_output=True, text=True, timeout=10)
            self.assertEqual(observed.returncode, 0, observed.stdout + observed.stderr)
            self.assertEqual(int(observed.stdout), expected)

    @unittest.skipUnless(CC, "pre-write trap observer requires a C compiler")
    def test_resource_pairs_auxiliary_storage_and_traps_before_partial_writes(self):
        program = verify_program(_bounds_program())
        assignments = {fn["name"]: {"offset": "r12", "count": "r13", "four": "r14"}
                       for fn in program.as_dict()["functions"]}
        plan = compact_plan(program, assignments, select="cmov_scalar", compact=True)
        image = native.emit_program_machine(program, machine_plan=plan)
        obj, driver, binary = [self.folder / name for name in ("bounds.o", "observer.c", "observe")]
        native.compile_program_machine(image, program=program, output=obj, kind="object", machine_plan=plan)
        driver.write_text(BOUNDS_OBSERVER)
        flags = ["-Wl,--wrap=" + name for name in ("calloc", "free", "memset", "memcpy", "memmove", "abort")]
        built = subprocess.run([CC, "-O0", "-fno-builtin", str(driver), str(obj), *flags, "-o", str(binary)],
                               capture_output=True, text=True, timeout=30)
        self.assertEqual(built.returncode, 0, built.stdout + built.stderr)
        cases = [("bad_swap", 4, 0), ("bad_swap", (1 << 64) - 1, 0)]
        cases += [(name, offset, count) for name in ("bad_fill", "bad_move", "bad_copy")
                  for offset, count in ((3, 2), ((1 << 64) - 1, 0), (0, (1 << 64) - 1))]
        for name, offset, count in cases:
            observed = subprocess.run([str(binary), name, str(offset), str(count)],
                                      capture_output=True, text=True, timeout=10)
            self.assertEqual(observed.returncode, 90, (name, offset, count, observed.stdout, observed.stderr))

    def test_checked_overflow_retains_nonreturning_abort(self):
        params = [("a", "u64"), ("b", "u64")]
        program = verify_program({"schema": "hepta.hia.program.v1", "module": "compact_trap", "functions": [
            _function("checked_add", params, ["u64"], [_block("entry", params, [
                _op("int.add.checked", ["a", "b"], [("result", "u64")])], _ret("result"))], ["trap"])]})
        plan = compact_plan(program, {"checked_add": {"a": "r8", "b": "r9", "result": "r12"}})
        image = native.emit_program_machine(program, machine_plan=plan)
        path = self.folder / "overflow.so"
        native.compile_program_machine(image, program=program, output=path, linker="ld", machine_plan=plan)
        script = ('import ctypes,resource,sys;resource.setrlimit(resource.RLIMIT_CORE,(0,0));'
                  'f=ctypes.CDLL(sys.argv[1]).checked_add;f.argtypes=[ctypes.c_uint64]*2;f.restype=ctypes.c_uint64;'
                  'assert f(1,2)==3;f((1<<64)-1,1)')
        observed = subprocess.run([sys.executable, "-c", script, str(path)], capture_output=True, timeout=10)
        self.assertEqual(observed.returncode, -signal.SIGABRT, observed.stderr)


if __name__ == "__main__":
    unittest.main()

"""Explicit CLI assembly admission with the primitive Core API unchanged."""
from __future__ import annotations

from contextlib import redirect_stdout, redirect_stderr
import io
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from hepta import cli
from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program import HIAProgramRejected, VerifiedProgram, verify_program
from hepta.hia_program_tools import verify_program_input
from tests.test_hia_agent_entry import fixture


class CliSourceInputTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-cli-source-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.assembly = render_assembly(fixture())
        self.source = self.root / "input.hepta"
        self.core = self.root / "input.core.hepta"
        self.source.write_text(self.assembly)
        self.core.write_text(json.dumps(fixture()))

    def invoke(self, *arguments):
        output, errors = io.StringIO(), io.StringIO()
        environment = {key: value for key, value in os.environ.items()
                       if not key.startswith("HEPTA_HIA_")}
        with (patch.dict(os.environ, environment, clear=True),
              redirect_stdout(output), redirect_stderr(errors)):
            status = cli._reference_hia_main(list(map(str, arguments)))
        return status, output.getvalue(), errors.getvalue()

    def test_explicit_source_matches_core_for_user_actions(self):
        cases = [
            ("verify",), ("inspect",), ("normalize",), ("render-assembly",),
            ("edit-query", "--function", "calculate", "--block", "entry",
             "--value", "y", "--fields", "op"),
        ]
        for wire in (self.assembly, "\r\n \t\r\n" + self.assembly.replace("\n", "\r\n")):
            self.source.write_bytes(wire.encode())
            for action, *options in cases:
                with self.subTest(action=action, prefix=wire[:20]):
                    expected = self.invoke(action, self.core, *options)
                    actual = self.invoke(action, self.source, *options)
                    self.assertEqual(actual, expected)
                    self.assertEqual(actual[0], 0, actual)
        normalized = self.root / "normalized.core.hepta"
        self.assertEqual(self.invoke("normalize", self.source, "-o", normalized)[0], 0)
        self.assertEqual(verify_program(normalized.read_bytes()).sha256,
                         verify_program(fixture()).sha256)

    @unittest.skipUnless(platform.system() == "Linux" and platform.machine() == "x86_64",
                         "the direct object backend is Linux x86_64")
    def test_assembly_build_emits_real_object_and_independent_c_caller(self):
        compiler = shutil.which("cc")
        if compiler is None:
            self.skipTest("independent C caller requires the system C compiler")
        obj = self.root / "program.o"
        # The HIA object build must not discover an external compiler/linker.
        with patch.dict(os.environ, {"PATH": ""}):
            result = self.invoke("build", self.source, "--backend", "native", "-o", obj)
        self.assertEqual(result[0], 0, result)
        original = obj.read_bytes()
        self.assertEqual(original[:4], b"\x7fELF")
        with patch.dict(os.environ, {"PATH": ""}):
            refused = self.invoke("build", self.source, "--backend", "native", "-o", obj)
        self.assertEqual(refused[0], 2, refused)
        self.assertEqual(obj.read_bytes(), original)
        caller = self.root / "caller.c"
        caller.write_text(
            "#include <stdint.h>\n"
            "extern uint32_t calculate(uint32_t);\n"
            "extern uint32_t caller(uint32_t);\n"
            "int main(void) {\n"
            " const uint32_t xs[] = {0, 1, 9, UINT32_MAX};\n"
            " for (unsigned i = 0; i < 4; ++i) {\n"
            "  const uint32_t expected = xs[i] + UINT32_C(1);\n"
            "  if (calculate(xs[i]) != expected || caller(xs[i]) != expected) return 1;\n"
            " }\n"
            " return 0;\n"
            "}\n")
        binary = self.root / "caller"
        linked = subprocess.run([compiler, str(caller), str(obj), "-o", str(binary)],
                                capture_output=True, text=True, timeout=30)
        self.assertEqual(linked.returncode, 0, linked.stderr)
        executed = subprocess.run([str(binary)], capture_output=True, timeout=10)
        self.assertEqual(executed.returncode, 0, executed.stderr)
        self.assertFalse(list(self.root.glob(".hia-direct-*")))

    def test_invalid_explicit_source_never_falls_back_or_publishes(self):
        cases = [
            self.assembly.replace("hia-asm.v1", "hia-asm.v99", 1),
            self.assembly.replace("int.add.wrap", "unknown.operation", 1),
            self.assembly.replace("int.add.wrap", "owner.drop", 1),
            self.assembly + "\nthis is not an instruction\n",
            "hia-asm.v1\n" + " " * (1024 * 1024),
        ]
        for index, source in enumerate(cases):
            with self.subTest(index=index):
                self.source.write_text(source)
                for action in ("normalize", "build"):
                    target = self.root / ("%s-%d.out" % (action, index))
                    outcome = self.invoke(action, self.source, "-o", target)
                    self.assertEqual(outcome[0], 2, outcome)
                    self.assertFalse(target.exists())
                selected = []
                with self.assertRaises(ValueError):
                    verify_program_input(source, verifier=lambda value: selected.append(value))
                self.assertEqual(selected, [])

    def test_input_selection_preserves_selected_verifier_and_core_api(self):
        captured = []
        sentinel = object()
        def selected(value):
            captured.append(value)
            return sentinel
        for value in (fixture(), self.core.read_bytes(), self.core.read_text(), sentinel):
            self.assertIs(verify_program_input(value, verifier=selected), sentinel)
            self.assertIs(captured.pop(), value)
        for value in (self.assembly, self.assembly.encode()):
            self.assertIs(verify_program_input(value, verifier=selected), sentinel)
            program = captured.pop()
            self.assertIsInstance(program, VerifiedProgram)
            self.assertEqual(program.sha256, assemble_program(self.assembly).sha256)
            with self.assertRaises(HIAProgramRejected):
                verify_program(value)
        for value in ('{"module":"hia-asm.v1"}', b"hia-assembly.v1"):
            self.assertIs(verify_program_input(value, verifier=selected), sentinel)
            self.assertIs(captured.pop(), value)
        self.assertFalse(captured)

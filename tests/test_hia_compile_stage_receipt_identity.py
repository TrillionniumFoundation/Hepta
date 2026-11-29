"""Complete compiler receipt identity and current observer option controls.

These recording-only calls execute the production publication guard. They do
not execute a native compiler and make no native qualification claim.
"""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from tests import test_hia_compile_stage_custody as custody
from tools.qualify_hia_selfhost import CAPACITY, compile_stage


class CompileStageReceiptIdentityTests(unittest.TestCase):
    def test_declared_kernel_workspace_is_bound_without_changing_output_capacity(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            compiler = root / "compiler"
            compiler.write_bytes(b"recording compiler; never executed")
            source = b"recording source"
            output = custody.CompileStageCustodyTests.output()
            for declared in (CAPACITY, 2 * CAPACITY):
                receipt = custody.CompileStageCustodyTests.receipt(compiler, source)
                receipt["limits"]["workspace_bytes"] = declared
                label = "workspace-" + str(declared)
                with self.subTest(workspace=declared), patch(
                        "tools.qualify_hia_selfhost.invoke", return_value=(receipt, output)) as observe:
                    produced, result = compile_stage(
                        root, label, compiler, source, workspace_size=declared)
                self.assertEqual(produced.read_bytes(), b"code")
                self.assertEqual(result["limits"]["output_capacity"], CAPACITY)
                self.assertEqual(len(output), CAPACITY)
                options = {"image_format": "flat-x86-64", "workspace_fill": 0,
                           "compiler_function_offsets": ()}
                if declared != CAPACITY:
                    options["workspace_size"] = declared
                observe.assert_called_once_with(root, label, compiler, source, **options)
            for label, options, observed in (
                    ("implicit-two", {}, 2 * CAPACITY),
                    ("kernel-receipt-one", {"workspace_size": 2 * CAPACITY}, CAPACITY),
                    ("ordinary-receipt-two", {"workspace_size": CAPACITY}, 2 * CAPACITY)):
                receipt = custody.CompileStageCustodyTests.receipt(compiler, source)
                receipt["limits"]["workspace_bytes"] = observed
                with self.subTest(case=label), patch(
                        "tools.qualify_hia_selfhost.invoke", return_value=(receipt, output)):
                    with self.assertRaises(AssertionError):
                        compile_stage(root, label, compiler, source, **options)
                self.assertFalse((root / (label + ".image.bin")).exists())

    def test_undeclared_workspace_profiles_refuse_before_observation(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for number, value in enumerate((False, True, 0, -1, CAPACITY + 1,
                                          3 * CAPACITY, float(CAPACITY), None, "2097152")):
                label = "invalid-" + str(number)
                with self.subTest(workspace=value), patch("tools.qualify_hia_selfhost.invoke") as observe:
                    with self.assertRaisesRegex(ValueError, "undeclared compiler workspace profile"):
                        compile_stage(root, label, root / "absent-compiler", b"source",
                                      workspace_size=value)
                    observe.assert_not_called()
                self.assertFalse((root / (label + ".image.bin")).exists())

    def test_original_receipt_identity_fields_reject_malformed_success(self):
        mutations = (
            ("high-return-word", lambda r: r.update(result_u64=(1 << 32) + 4)),
            ("boolean-return-word", lambda r: r.update(result_u64=True)),
            ("float-return-word", lambda r: r.update(result_u64=4.0)),
            ("negative-return-word", lambda r: r.update(result_u64=-1)),
            ("wrong-return-encoding", lambda r: r.update(return_encoding="incorrect")),
            ("wrong-source-sha", lambda r: r.update(source_sha256="1" * 64)),
            ("wrong-image-sha", lambda r: r.update(image_sha256="2" * 64)),
            ("wrong-output-sha", lambda r: r.update(output_sha256="3" * 64)),
            ("missing-limits", lambda r: r.pop("limits")),
            ("non-map-limits", lambda r: r.update(limits=[])),
            ("missing-output-capacity", lambda r: r["limits"].pop("output_capacity")),
            ("wrong-output-capacity", lambda r: r["limits"].update(output_capacity=0)),
            ("float-output-capacity", lambda r: r["limits"].update(output_capacity=float(CAPACITY))),
            ("missing-workspace-extent", lambda r: r["limits"].pop("workspace_bytes")),
            ("wrong-workspace-extent", lambda r: r["limits"].update(workspace_bytes=0)),
            ("float-workspace-extent", lambda r: r["limits"].update(workspace_bytes=float(CAPACITY))),
        )
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            compiler = root / "compiler"
            compiler.write_bytes(b"recording compiler; never executed")
            source = b"recording source"
            output = custody.CompileStageCustodyTests.output()
            base = custody.CompileStageCustodyTests.receipt(compiler, source)
            for label, mutate in mutations:
                receipt = deepcopy(base)
                mutate(receipt)
                with self.subTest(case=label), patch(
                        "tools.qualify_hia_selfhost.invoke", return_value=(receipt, output)):
                    with self.assertRaises(AssertionError):
                        compile_stage(root, label, compiler, source)
                    self.assertFalse((root / (label + ".image.bin")).exists())
            for label, wrong_output in (("truncated-output", output[:4]),
                                         ("wrong-output-type", bytearray(output))):
                receipt = deepcopy(base)
                receipt["output_sha256"] = sha256(wrong_output).hexdigest()
                with self.subTest(case=label), patch(
                        "tools.qualify_hia_selfhost.invoke", return_value=(receipt, wrong_output)):
                    with self.assertRaises(AssertionError):
                        compile_stage(root, label, compiler, source)
                    self.assertFalse((root / (label + ".image.bin")).exists())

    def test_formats_and_current_observer_options_are_preserved(self):
        encodings = {
            "seed-shared": "packed-ABI-status-and-u32",
            "flat-x86-64": "zero-extended-u32",
            "linked-selfhost": "zero-extended-u32",
        }
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            compiler = root / "compiler"
            compiler.write_bytes(b"recording compiler; never executed")
            source = b"recording source"
            for image_format, encoding in encodings.items():
                receipt = custody.CompileStageCustodyTests.receipt(compiler, source)
                receipt.update(format=image_format, return_encoding=encoding)
                options = {"compiler_function_offsets": (0, 8), "workspace_fill": 17}
                if image_format == "flat-x86-64":
                    options["flat_observer"] = b"explicit pinned observer bytes"
                with self.subTest(format=image_format), patch(
                        "tools.qualify_hia_selfhost.invoke",
                        return_value=(receipt, custody.CompileStageCustodyTests.output())) as observe:
                    produced, result = compile_stage(
                        root, image_format, compiler, source, image_format=image_format,
                        output_extension=".flat", **options)
                    observe.assert_called_once_with(
                        root, image_format, compiler, source, image_format=image_format, **options)
                    self.assertEqual(produced, root / (image_format + ".flat"))
                    self.assertEqual(produced.read_bytes(), b"code")
                    self.assertEqual(result["produced_sha256"], sha256(b"code").hexdigest())

    def test_source_mutation_cannot_rebind_a_success_receipt(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            compiler = root / "compiler"
            compiler.write_bytes(b"recording compiler; never executed")
            source = bytearray(b"original source")
            receipt = custody.CompileStageCustodyTests.receipt(compiler, source)

            def changed_source(*args, **kwargs):
                source[:] = b"rebound source"
                receipt.update(source_sha256=sha256(source).hexdigest(),
                               input_sha256=sha256(source).hexdigest(), input_bytes=len(source))
                return receipt, custody.CompileStageCustodyTests.output()

            with patch("tools.qualify_hia_selfhost.invoke", side_effect=changed_source):
                with self.assertRaises(AssertionError):
                    compile_stage(root, "changed-source", compiler, source)
            self.assertFalse((root / "changed-source.image.bin").exists())

    def test_new_receipt_guard_survives_optimized_python(self):
        source_root = Path(__file__).resolve().parents[1]
        script = """
import sys
sys.path.insert(0, sys.argv[1])
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from tests import test_hia_compile_stage_custody as custody
from tools.qualify_hia_selfhost import compile_stage
with TemporaryDirectory() as temporary:
    root = Path(temporary)
    compiler = root / 'compiler'
    compiler.write_bytes(b'recording compiler')
    receipt = custody.CompileStageCustodyTests.receipt(compiler, b'source')
    receipt['result_u64'] = (1 << 32) + 4
    with patch('tools.qualify_hia_selfhost.invoke',
               return_value=(receipt, custody.CompileStageCustodyTests.output())):
        try:
            compile_stage(root, 'forbidden', compiler, b'source')
        except AssertionError:
            if (root / 'forbidden.image.bin').exists():
                raise SystemExit('refused image was published')
        else:
            raise SystemExit('optimized execution bypassed receipt identity')
"""
        result = subprocess.run(
            [sys.executable, "-I", "-S", "-B", "-O", "-c", script, str(source_root)],
            capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()


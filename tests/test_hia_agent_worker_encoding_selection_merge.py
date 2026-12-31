"""Cross-mode admission for the merged Worker encoding selector."""
from contextlib import ExitStack, redirect_stderr
import io
import unittest
from unittest.mock import patch

from hepta import hia_agent_worker as worker
from hepta.hia_linux_owned_profile import MODE as LINUX_MODE
from hepta.hia_macos_scalar_profile import MODE as MACOS_MODE
from hepta.hia_scalar_call_execution_scope import PROFILE as SCALAR_PROFILE


class WorkerEncodingSelectionMergeTests(unittest.TestCase):
    ENCODING = [
        "--scalar-call-encoding-manifest", "/operator/encoding.json",
        "--scalar-call-encoding-manifest-sha256", "a" * 64,
    ]
    SCALAR = ["--scalar-call-execution-profile", SCALAR_PROFILE]
    LINUX = [
        "--execution-mode", LINUX_MODE, "--state-root", "/operator/state",
        "--linux-owned-owner", "owner", "--linux-owned-namespace", "namespace",
        "--linux-owned-binding-sha256", "b" * 64, "--linux-owned-access", "observe_only",
    ]
    MACOS = [
        "--execution-mode", MACOS_MODE,
        "--macos-clang", "/operator/clang", "--macos-sdk", "/operator/sdk",
    ]

    def _call(self, arguments):
        # Test dispatch before any manifest, state-root or compiler is opened.
        # Native scope implementations retain their separate validation suites.
        errors = io.StringIO()
        with ExitStack() as stack:
            reference = stack.enter_context(patch.object(worker, "_reference_run", return_value=0))
            scalar = stack.enter_context(patch(
                "hepta.hia_scalar_call_execution_scope.scalar_call_execution_scope", autospec=True))
            linux = stack.enter_context(patch(
                "hepta.hia_linux_owned_scope.linux_owned_execution_scope", autospec=True))
            macos = stack.enter_context(patch(
                "hepta.hia_macos_scalar_scope.macos_scalar_execution_scope", autospec=True))
            stack.enter_context(redirect_stderr(errors))
            status = worker.main(list(arguments))
        return status, errors.getvalue(), reference, scalar, linux, macos

    def _assert_rejected_before_scope(self, arguments, message):
        status, errors, reference, scalar, linux, macos = self._call(arguments)
        self.assertEqual(status, 2)
        self.assertIn(message, errors)
        for boundary in (reference, scalar, linux, macos):
            boundary.assert_not_called()

    def test_scalar_without_encoding_keeps_reference_selection(self):
        status, errors, reference, scalar, linux, macos = self._call(self.SCALAR)
        self.assertEqual((status, errors), (0, ""))
        scalar.assert_called_once_with(
            SCALAR_PROFILE, encoding_manifest=None, encoding_manifest_sha256=None)
        reference.assert_called_once()
        linux.assert_not_called()
        macos.assert_not_called()

    def test_complete_encoding_is_forwarded_without_rewriting(self):
        status, errors, reference, scalar, linux, macos = self._call(self.SCALAR + self.ENCODING)
        self.assertEqual((status, errors), (0, ""))
        scalar.assert_called_once_with(
            SCALAR_PROFILE, encoding_manifest="/operator/encoding.json",
            encoding_manifest_sha256="a" * 64)
        reference.assert_called_once()
        linux.assert_not_called()
        macos.assert_not_called()

    def test_incomplete_encoding_is_rejected_before_scalar_scope(self):
        for fields in (self.ENCODING[:2], self.ENCODING[2:],
                       ["--scalar-call-encoding-manifest", "",
                        "--scalar-call-encoding-manifest-sha256", "a" * 64]):
            with self.subTest(fields=fields):
                self._assert_rejected_before_scope(
                    self.SCALAR + fields, "checked encoding requires scalar-call execution")

    def test_encoding_requires_an_explicit_scalar_profile(self):
        self._assert_rejected_before_scope(
            self.ENCODING, "checked encoding requires scalar-call execution")

    def test_linux_owned_cannot_ignore_encoding_fields(self):
        for fields in (self.ENCODING, self.ENCODING[:2], self.ENCODING[2:]):
            with self.subTest(fields=fields):
                self._assert_rejected_before_scope(
                    self.LINUX + fields, "checked encoding requires scalar-call execution")

    def test_macos_cannot_ignore_encoding_fields(self):
        for fields in (self.ENCODING, self.ENCODING[:2], self.ENCODING[2:]):
            with self.subTest(fields=fields):
                self._assert_rejected_before_scope(
                    self.MACOS + fields, "checked encoding requires scalar-call execution")

    def test_ordinary_modes_without_encoding_keep_their_dispatch(self):
        for arguments, selected in ((self.LINUX, "linux"), (self.MACOS, "macos")):
            with self.subTest(mode=selected):
                status, errors, reference, scalar, linux, macos = self._call(arguments)
                self.assertEqual((status, errors), (0, ""))
                reference.assert_called_once()
                scalar.assert_not_called()
                if selected == "linux":
                    linux.assert_called_once_with(
                        LINUX_MODE, owner="owner", namespace="namespace",
                        binding_sha256="b" * 64, access="observe_only",
                        state_root="/operator/state")
                    macos.assert_not_called()
                else:
                    macos.assert_called_once_with(
                        MACOS_MODE, clang="/operator/clang", sdk="/operator/sdk")
                    linux.assert_not_called()

    def test_complete_scalar_encoding_is_exclusive_with_ordinary_modes(self):
        for arguments in (self.LINUX, self.MACOS):
            with self.subTest(mode=arguments[1]):
                self._assert_rejected_before_scope(
                    arguments + self.SCALAR + self.ENCODING,
                    "exclusive with all other producers and helpers")


if __name__ == "__main__":
    unittest.main()

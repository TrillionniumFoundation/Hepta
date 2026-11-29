"""Consumer entry, deadline, resource cleanup and macro inventory controls."""
from __future__ import annotations

from hashlib import sha256
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from hepta import hia_current_checker_identity as identity
from hepta import hia_scalar_lowering_check as scalar
from hepta import hia_finite_context as finite
from hepta import hia_x86_search as search
from hepta.hia_current_checker_sources import build_asset_paths
from tests.test_hia_current_checker_identity import changed_source
from tests.test_hia_scalar_lowering_check import scalar_program
from tests.test_hia_finite_context import shift_program, shift_oracle

ROOT = Path(__file__).resolve().parents[1]


class CurrentCheckerConsumerTests(unittest.TestCase):
    def test_scalar_scope_exists_before_its_first_real_verify_and_emit(self):
        original_verify, original_emit = scalar.verify_program, scalar.emit_program_llvm
        seen = []
        def verify(*args, **kwargs):
            self.assertIsNotNone(identity.current_capture(scalar._CHECKER_INPUTS))
            seen.append("verify")
            return original_verify(*args, **kwargs)
        def emit(*args, **kwargs):
            self.assertIsNotNone(identity.current_capture(scalar._CHECKER_INPUTS))
            seen.append("emit")
            return original_emit(*args, **kwargs)
        with patch.object(scalar, "verify_program", verify), patch.object(scalar, "emit_program_llvm", emit):
            report = scalar.verify_scalar_lowering(scalar_program("int.add.wrap"))
        self.assertEqual(report["status"], "verified")
        self.assertEqual(seen[:2], ["verify", "emit"])
        self.assertFalse(report["checker_inputs"]["whole_native_stack_qualified"])

    def test_source_change_by_actual_emitter_is_refused_before_a_proof_can_escape(self):
        original = scalar.emit_program_llvm
        path = ROOT / "hepta/hia_initialization.py"
        raw = path.read_bytes()
        def changed(*args, **kwargs):
            result = original(*args, **kwargs)
            path.write_bytes(raw + b"\n# emitter late-source control\n")
            return result
        try:
            with patch.object(scalar, "emit_program_llvm", changed), self.assertRaises(ValueError):
                scalar.verify_scalar_lowering(scalar_program("int.add.wrap"))
        finally:
            path.write_bytes(raw)
        self.assertIsNone(identity.current_capture(scalar._CHECKER_INPUTS))

    def test_original_solver_deadline_still_covers_the_final_custody_read(self):
        original_finish, clock = identity.CheckerCapture.finish, scalar.time.monotonic_ns
        late = [False]
        def finish(capture):
            result = original_finish(capture)
            late[0] = True
            return result
        def current_time():
            return clock() + (31_000_000_000 if late[0] else 0)
        with patch.object(identity.CheckerCapture, "finish", finish), \
             patch.object(scalar.time, "monotonic_ns", current_time), \
             self.assertRaisesRegex(scalar.ScalarLoweringRejected, "final input custody"):
            scalar.verify_scalar_lowering(scalar_program("int.add.wrap"))
        self.assertIsNone(identity.current_capture(scalar._CHECKER_INPUTS))

    def test_finite_factory_captures_before_verify_and_closes_owner_on_final_refusal(self):
        # The compilation/pinning preconditions are unit doubles. The real bank
        # constructor, checker custody, factory error path and close ownership
        # execute here; the original native finite-bank tests remain unchanged.
        original_verify, original_close = finite.checked_profile, finite.FiniteU32Bank.close
        original_finish = identity.CheckerCapture.finish
        verified, closed = [], []
        def verify(*args, **kwargs):
            self.assertIsNotNone(identity.current_capture(finite._IMPLEMENTATION_INPUTS))
            verified.append(True)
            return original_verify(*args, **kwargs)
        def close(bank):
            result = original_close(bank)
            closed.append((bank._closed, result))
            return result
        def refuse(capture):
            original_finish(capture)
            raise identity.CurrentCheckerIdentityRejected("finite late terminal control")
        report = {}
        with tempfile.TemporaryDirectory(prefix="hia-checker-bank-") as directory, \
             patch.object(finite, "checked_profile", verify), \
             patch.object(finite, "_build_image", return_value="a" * 64), \
             patch.object(finite, "_build_driver", return_value={"path": "unit-driver", "sha256": "b" * 64}), \
             patch.object(finite.FiniteU32Bank, "_pin", side_effect=lambda path, digest: {"path": path, "sha256": digest}), \
             patch.object(finite.FiniteU32Bank, "close", close), \
             patch.object(identity.CheckerCapture, "finish", refuse), \
             self.assertRaisesRegex(identity.CurrentCheckerIdentityRejected, "finite late terminal"):
            program = shift_program()
            finite.build_bank(program, {"baseline": program}, directory, clang="unit-precondition",
                              cases=[[1, 0]], oracle=shift_oracle, report=report)
        self.assertGreaterEqual(len(verified), 2)
        self.assertEqual(len(closed), 1)
        self.assertTrue(closed[0][0] and closed[0][1]["complete"])
        self.assertEqual(report["status"], "preparation-failed")
        self.assertIsNone(identity.current_capture(finite._IMPLEMENTATION_INPUTS))

    def test_real_x86_publication_is_withdrawn_if_terminal_checker_custody_refuses(self):
        compiler = shutil.which(os.environ.get("HEPTA_CLANG", "clang-20"))
        self.assertIsNotNone(compiler, "the original native consumer gate requires Clang 20+")
        candidate = next(row for row in search.enumerate_candidates()
                         if row["recipe"] == [{"op": "lea", "imm": 12}])
        original_publish, original_finish = search.publish_verified, identity.CheckerCapture.finish
        published = []
        def publish(*args, **kwargs):
            result = original_publish(*args, **kwargs)
            self.assertTrue(Path(args[1]).is_file())
            published.append(True)
            return result
        def refuse(capture):
            original_finish(capture)
            raise identity.CurrentCheckerIdentityRejected("publication late terminal control")
        with tempfile.TemporaryDirectory(prefix="hia-checker-publish-") as directory:
            output = Path(directory) / "candidate.so"
            with patch.object(search, "publish_verified", publish), \
                 patch.object(identity.CheckerCapture, "finish", refuse), \
                 self.assertRaisesRegex(identity.CurrentCheckerIdentityRejected, "publication late terminal"):
                search.build_candidate(search.affine_program(12), candidate, output, clang=compiler)
            self.assertEqual(published, [True])
            self.assertFalse(output.exists())


class CurrentMacroWorkerInputsTests(unittest.TestCase):
    def test_actual_worker_inventory_contains_all_existing_python_docs_and_native_roles(self):
        from tools import qualify_hia_macro_campaign as macro
        from hepta.hia_agent_contract import DISCOVERY_FILES
        class Recorder:
            def put(self, raw, *, binary):
                self_outer.assertTrue(binary)
                return sha256(raw).hexdigest()
        self_outer = self
        captured = macro._worker_sources(Recorder())
        expected = {str(path.relative_to(ROOT)) for path in (ROOT / "hepta").rglob("*.py")}
        expected.update("docs/" + name for name in DISCOVERY_FILES)
        expected.update(build_asset_paths(ROOT))
        self.assertEqual(set(captured), expected)
        for name in build_asset_paths(ROOT):
            self.assertEqual(captured[name], sha256((ROOT / name).read_bytes()).hexdigest())

    def test_last_evidence_callback_cannot_hide_early_physical_source_drift(self):
        from tools import qualify_hia_macro_campaign as macro
        from hepta.hia_agent_contract import DISCOVERY_FILES
        paths = {str(path.relative_to(ROOT)) for path in (ROOT / "hepta").rglob("*.py")}
        paths.update("docs/" + name for name in DISCOVERY_FILES)
        paths.update(build_asset_paths(ROOT))
        target = ROOT / "hepta/hia_initialization.py"
        raw = target.read_bytes()
        class Recorder:
            calls = 0
            def put(self, value, *, binary):
                self.calls += 1
                if self.calls == len(paths):
                    target.write_bytes(raw + b"\n# last evidence callback\n")
                return sha256(value).hexdigest()
        try:
            with self.assertRaisesRegex(ValueError, "input changed"):
                macro._worker_sources(Recorder())
        finally:
            target.write_bytes(raw)

    def test_original_macro_hardlink_refusal_remains_in_force(self):
        from tools import qualify_hia_macro_campaign as macro
        class Recorder:
            def put(self, raw, *, binary):
                return sha256(raw).hexdigest()
        with tempfile.TemporaryDirectory(prefix="hia-checker-hardlink-") as directory:
            target = ROOT / "hepta/hia_initialization.py"
            link = Path(directory) / "source-link"
            os.link(target, link)
            try:
                with self.assertRaises(ValueError):
                    macro._worker_sources(Recorder())
            finally:
                link.unlink()


if __name__ == "__main__":
    unittest.main()

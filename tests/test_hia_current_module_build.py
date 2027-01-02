"""Public current-module boundary controls.

Fake producers below exercise publication and failure ordering only. They do
not constitute native compilation, installation, or Worker qualification.
"""
from contextlib import contextmanager, redirect_stdout, redirect_stderr
from copy import deepcopy
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from hepta import cli
from hepta import hia_core_api as api
from hepta import hia_current_module_build as public
from hepta.hia_current_module_sources import current_module_profiles, module_build_profile_registry
from hepta.hia_program import verify_program
from tests.test_hia_module_compiler_v9_core_producer import document


class PublicModuleSelectionTests(unittest.TestCase):
    def setUp(self):
        self.profiles = current_module_profiles()
        self.profile = self.profiles[0]["profile"]
        self.pin = "1" * 64

    def selection(self, **overrides):
        values = dict(backend="current-module", module_profile=self.profile,
            manifest="/absent/module-manifest.json", manifest_sha256=self.pin)
        values.update(overrides)
        return api._validate_build_selection(**values)

    def test_public_descriptor_uses_the_same_five_closed_profiles_without_selection(self):
        with patch("subprocess.Popen", side_effect=AssertionError("process")), \
                patch.object(public, "import_module", side_effect=AssertionError("producer import")):
            row = api.build_profiles()["current-module"]
        self.assertEqual(row["profiles"], self.profiles)
        self.assertEqual(row["required_api_options"], ["module_profile", "manifest", "manifest_sha256"])
        self.assertEqual(row["assembly_core_schemas"], [])
        self.assertFalse(row["default_selected"])
        self.assertFalse(row["native_cli_supported"])
        self.assertFalse(row["native_cli_fallback"])
        self.assertTrue(module_build_profile_registry()["ordinary_build_core_profiles"])
        row["profiles"][0]["core_schemas"].clear()
        self.assertEqual(api.build_profiles()["current-module"]["profiles"], self.profiles)


    def test_native_reference_grammar_stays_closed_with_hosted_extension(self):
        from hepta import hia_program_tools
        from tools import generate_hia_cli_control as control
        original = ("native", "selfhost", "aarch64-direct",
            "macos-arm64-scalar-object-hosted", "android-arm64-scalar-object-hosted",
            "complete-pipeline-source-object")
        self.assertEqual(api.NATIVE_CLI_BUILD_BACKENDS, original)
        self.assertEqual(control.CHOICES[4], original)
        self.assertEqual(api.BUILD_BACKENDS, (*original, "current-module"))
        self.assertNotIn("module_profile", control.FIELDS)
        self.assertNotIn("--module-profile", [text for text, _field in control.TOKENS])
        prefix = ["build", "/absent/input.json", "-o", "/absent/output.o"]
        tails = (["--backend", "current-module"],
                 ["--module-profile", self.profile])
        for tail in tails:
            with self.subTest(tail=tail), redirect_stdout(io.StringIO()), \
                    redirect_stderr(io.StringIO()), \
                    patch.object(hia_program_tools, "read_bounded",
                                 side_effect=AssertionError("input read")) as read, \
                    patch.object(api, "build_core",
                                 side_effect=AssertionError("backend entered")) as build:
                with self.assertRaises(SystemExit) as stopped:
                    cli._reference_hia_main(prefix + tail, _native_build_grammar=True)
                self.assertEqual(stopped.exception.code, 2)
                read.assert_not_called()
                build.assert_not_called()
        for value in (None, 0, 1, "native"):
            with self.subTest(selector=value), self.assertRaises(TypeError):
                cli._reference_hia_main(["build", "--help"], _native_build_grammar=value)
        for selected in (True, False):
            output = io.StringIO()
            with redirect_stdout(output), self.assertRaises(SystemExit) as stopped:
                cli._reference_hia_main(["build", "--help"], _native_build_grammar=selected)
            self.assertEqual(stopped.exception.code, 0)
            self.assertEqual("current-module" in output.getvalue(), not selected)
            self.assertEqual("--module-profile" in output.getvalue(), not selected)
        with self.assertRaisesRegex(ValueError, "unknown current-module"):
            self.selection(_native_build_grammar=True)
        for hidden in ("--native-build-grammar", "--_native-build-grammar"):
            with self.subTest(hidden=hidden), redirect_stdout(io.StringIO()), \
                    redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as stopped:
                cli.hia_main(prefix + [hidden])
            self.assertEqual(stopped.exception.code, 2)

    def test_original_native_cli_generated_sources_remain_exact(self):
        root = Path(__file__).resolve().parents[1]
        originals = {
            "cli_control.hepta": (270499, "92d1fbeffece3e47108764634d7d4a98321ddf61a352e40298d7441476fee1d5"),
            "cli_format.hepta": (368500, "f8d05880c2cb271fde6c3790e599121c2d0ec609fb864a03e88c994114f23738"),
        }
        for name, expected in originals.items():
            raw = (root / "examples/hia_bootstrap" / name).read_bytes()
            self.assertEqual((len(raw), sha256(raw).hexdigest()), expected)

    def test_unknown_legacy_and_omitted_profiles_refuse_before_producer_import(self):
        for profile in (None, False, "", "__import__", "module-built-classic-object-development-v1"):
            with self.subTest(profile=profile), patch.object(public, "import_module",
                    side_effect=AssertionError("producer import")), self.assertRaises(ValueError):
                self.selection(module_profile=profile)

    def test_every_existing_profile_is_an_explicit_canonical_object_selection(self):
        with patch.dict(os.environ, {}, clear=True):
            for row in self.profiles:
                self.assertEqual(self.selection(module_profile=row["profile"]), public.MODULE_TARGET)

    def test_manifest_pair_and_exact_pin_are_required(self):
        for change in ({"manifest": None}, {"manifest_sha256": None},
                       {"manifest_sha256": True}, {"manifest_sha256": "A" * 64},
                       {"manifest_sha256": "1" * 63}):
            with self.subTest(change=change), self.assertRaises((ValueError, TypeError)):
                self.selection(**change)

    def test_other_backends_cannot_consume_module_profile(self):
        for backend in api.BUILD_BACKENDS:
            if backend != "current-module":
                with self.subTest(backend=backend), self.assertRaisesRegex(ValueError, "module_profile"):
                    api.build_core(object(), "/absent/output", backend=backend, module_profile=self.profile)

    def test_target_plan_linker_encoding_and_unknown_options_refuse(self):
        changes = ({"target": "aarch64-unknown-linux-gnu"}, {"target": True}, {"kind": "shared"},
            {"linker": "cc"}, {"machine_plan": {}}, {"foreign_buffer_exports": (("f", 8),)},
            {"foreign_buffer_exports": False}, {"arbitrary": 1},
            {"encoding_manifest": "/absent/encoding"}, {"encoding_manifest_sha256": self.pin})
        for change in changes:
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.selection(**change)

    def test_original_finite_compiler_budget_is_not_coerced_or_extended(self):
        for timeout in (True, False, 0, -1, 3601, float("nan"), float("inf"), "30"):
            with self.subTest(timeout=timeout), self.assertRaises(ValueError):
                self.selection(timeout_seconds=timeout)

    def test_ambient_selectors_and_existing_producer_refuse_before_manifest_read(self):
        from hepta.hia_producer_scope_state import COMPILER_PRODUCER
        for selector in ("HEPTA_HIA_CLI_MANIFEST", "HEPTA_HIA_CORE_ADMISSION_MANIFEST",
                         "HEPTA_HIA_JSON_DECODE_MANIFEST"):
            with patch.dict(os.environ, {selector: ""}, clear=True), self.assertRaises(ValueError):
                self.selection()
        token = COMPILER_PRODUCER.set(object())
        try:
            with self.assertRaises(ValueError):
                self.selection()
        finally:
            COMPILER_PRODUCER.reset(token)

    def test_native_json_requires_original_bytes_before_any_selection(self):
        with patch.dict(os.environ, {}, clear=True), patch.object(public, "_selected",
                side_effect=AssertionError("selection before bytes")):
            for value in (document(), verify_program(document()), json.dumps(document())):
                with self.subTest(type=type(value).__name__), self.assertRaises(TypeError):
                    api.build_core(value, "/absent/output", backend="current-module",
                        module_profile=self.profiles[-1]["profile"],
                        manifest="/absent/module-manifest.json", manifest_sha256=self.pin)

    def test_public_caller_is_local_to_module_intake_and_keeps_all_five_stages(self):
        from hepta.hia_core_json_intake_native import RawCoreArtifactIntake
        from hepta.hia_module_core_json_intake import ModuleRawCoreArtifactIntake, validate_intake
        from tests.test_hia_module_compiler_v9_generation_json import observation_fixture
        self.assertFalse(RawCoreArtifactIntake._caller_allowed("public_build_core"))
        self.assertTrue(ModuleRawCoreArtifactIntake._caller_allowed("public_build_core"))
        value, raw, canonical, reference, owners = observation_fixture()
        value["caller_kind"] = "public_build_core"
        self.assertIs(validate_intake(value, raw, canonical, reference, owners), value)
        for mutate in (lambda v: v["stages"].pop(), lambda v: v.update(caller_kind="public_execute"),
                       lambda v: v["completed_owner_calls_by_role"].update(json_decode_identity=2)):
            bad = deepcopy(value); mutate(bad)
            with self.assertRaises(ValueError):
                validate_intake(bad, raw, canonical, reference, owners)

    def test_hosted_cli_retains_original_bytes_and_explicit_profile(self):
        raw = b"  " + json.dumps(document()).encode() + b"\n"
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "input.json"; source.write_bytes(raw)
            calls = []
            def observe(program, output, **kwargs):
                calls.append((program, output, kwargs))
                return {"ok": True, "test_transport_only": True}
            argv = ["build", str(source), "-o", str(Path(directory) / "result.o"),
                "--backend", "current-module", "--module-profile", self.profiles[-1]["profile"],
                "--selfhost-manifest", str(Path(directory) / "manifest.json"),
                "--selfhost-manifest-sha256", self.pin]
            with patch.dict(os.environ, {}, clear=True), patch.object(api, "build_core", side_effect=observe), \
                    patch.object(cli, "_admit_program_input", side_effect=AssertionError("hosted admission")), \
                    redirect_stdout(io.StringIO()):
                self.assertEqual(cli.hia_main(argv), 0)
            self.assertEqual(len(calls), 1)
            self.assertEqual(calls[0][0], raw)
            self.assertEqual(calls[0][2]["module_profile"], self.profiles[-1]["profile"])
            self.assertFalse((Path(directory) / "result.o").exists())

    def test_hosted_cli_unknown_profile_refuses_before_input_read(self):
        from hepta import hia_program_tools
        with patch.object(hia_program_tools, "read_bounded", side_effect=AssertionError("input read")), \
                redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as caught:
            cli._reference_hia_main(["build", "/absent/core", "-o", "/absent/out",
                "--backend", "current-module", "--module-profile", "arbitrary"])
        self.assertEqual(caught.exception.code, 2)


class PublicModulePublicationTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.root = Path(self.directory.name)
        self.output = self.root / "result.o"
        self.profile = current_module_profiles()[0]["profile"]
        self.events = []
        self.stage = None
        self.failure = None
        self.clock = 100.0

    def tearDown(self):
        self.directory.cleanup()

    @contextmanager
    def selected(self, profile, manifest, pin):
        case = self
        case.clock += 0.001
        class FakeProducer:
            def require_core(self, value):
                return verify_program(value)
            def build(self, program, output, **options):
                case.events.append(("build", options["timeout_seconds"]))
                case.stage = Path(output)
                case.stage.write_bytes(b"publication-order fixture; not a native ELF")
                if case.failure == "timeout":
                    case.clock += 1.0
                return {"test_wire_only": True, "core": program.sha256,
                        "sha256": sha256(case.stage.read_bytes()).hexdigest()}
            def check_receipt(self, receipt, program, data):
                case.events.append(("receipt", case.output.exists()))
                if case.failure == "receipt" or receipt["core"] != program.sha256 or receipt["sha256"] != sha256(data).hexdigest():
                    raise ValueError("retained receipt differs")
            def description(self):
                case.events.append(("selection", case.output.exists()))
                if case.failure == "selection" and case.output.exists():
                    raise ValueError("selection changed after publication")
                return {"test_fixture_not_native_authority": True}
        yield FakeProducer(), current_module_profiles()[0]
        if case.failure == "exit":
            raise ValueError("scope exit failed")

    def build(self, timeout=30):
        with patch.dict(os.environ, {}, clear=True), patch.object(public, "_selected", self.selected), \
                patch.object(public.time, "monotonic", side_effect=lambda: self.clock):
            return api.build_core(document(), self.output, backend="current-module",
                module_profile=self.profile, manifest=str(self.root / "manifest.json"),
                manifest_sha256="1" * 64, timeout_seconds=timeout)

    def test_complete_receipt_is_checked_on_both_sides_of_final_publication(self):
        result = self.build()
        self.assertEqual(self.output.read_bytes(), b"publication-order fixture; not a native ELF")
        self.assertEqual([x for x in self.events if x[0] == "receipt"], [("receipt", False), ("receipt", True)])
        self.assertFalse(self.stage.exists())
        self.assertFalse(result["generated_program_executed"])
        self.assertFalse(result["whole_worker_self_hosted"])
        self.assertFalse(result["whole_native_delivery_qualified"])

    def test_invalid_receipt_leaves_no_user_output(self):
        self.failure = "receipt"
        with self.assertRaisesRegex(ValueError, "receipt"):
            self.build()
        self.assertFalse(self.output.exists())

    def test_selection_change_withdraws_only_this_published_object(self):
        self.failure = "selection"
        with self.assertRaisesRegex(ValueError, "selection changed"):
            self.build()
        self.assertFalse(self.output.exists())

    def test_scope_exit_failure_cannot_return_a_published_success(self):
        self.failure = "exit"
        with self.assertRaisesRegex(ValueError, "scope exit"):
            self.build()
        self.assertFalse(self.output.exists())

    def test_existing_output_bytes_are_never_replaced(self):
        self.output.write_bytes(b"existing")
        with self.assertRaises(ValueError):
            self.build()
        self.assertEqual(self.output.read_bytes(), b"existing")
        self.assertEqual(self.events, [])

    def test_original_deadline_includes_selection_and_publication(self):
        self.failure = "timeout"
        with self.assertRaisesRegex(ValueError, "deadline"):
            self.build(0.01)
        self.assertFalse(self.output.exists())
        budgets = [x[1] for x in self.events if x[0] == "build"]
        if budgets:
            self.assertLess(budgets[0], 0.01)

    def _reset_delivery_case(self):
        if self.output.exists() or self.output.is_symlink():
            self.output.unlink()
        self.clock = 100.0
        self.failure = None
        self.stage = None
        self.events.clear()

    def test_complete_result_hashing_obeys_the_original_delivery_deadline(self):
        original = public.sha256
        payload = b"publication-order fixture; not a native ELF"
        for boundary in (109.999, 110.0, 110.001):
            with self.subTest(boundary=boundary):
                self._reset_delivery_case()
                calls = []
                case = self
                class CompletedDigest:
                    def __init__(self, digest):
                        self.digest = digest
                    def hexdigest(self):
                        value = self.digest.hexdigest()
                        calls.append(value)
                        if len(calls) == 2:
                            case.clock = boundary
                        return value
                def digest(data):
                    self.assertEqual(data, payload)
                    return CompletedDigest(original(data))
                with patch.object(public, "sha256", side_effect=digest):
                    if boundary < 110.0:
                        result = self.build(timeout=10)
                        self.assertTrue(result["ok"])
                        self.assertEqual(result["object_sha256"], original(payload).hexdigest())
                    else:
                        with self.assertRaisesRegex(ValueError, "original build deadline") as failure:
                            self.build(timeout=10)
                        self.assertEqual(failure.exception.code, "E_HIA_SELFHOST_TIMEOUT")
                self.assertEqual(calls, [original(payload).hexdigest()] * 2)
                self.assertEqual(self.output.exists(), boundary < 110.0)
                self.assertFalse(self.stage.exists())

    def test_actual_post_close_replacement_keeps_its_full_identity(self):
        import errno
        import stat
        original_close = os.close
        original_cleanup = tempfile.TemporaryDirectory.cleanup
        payload = b"publication-order fixture; not a native ELF"
        for kind in ("regular", "symlink"):
            for boundary in (110.0, 110.001):
                with self.subTest(kind=kind, boundary=boundary):
                    self._reset_delivery_case()
                    foreign = self.root / "post-close-foreign"
                    foreign.write_bytes(payload)
                    cleaned, replaced = [], []
                    def cleanup(temporary):
                        result = original_cleanup(temporary)
                        if Path(temporary.name).name.startswith(".hia-current-module-"):
                            self.assertFalse(Path(temporary.name).exists())
                            cleaned.append(True)
                        return result
                    def close(descriptor):
                        held = os.fstat(descriptor)
                        current = self.output.lstat() if cleaned and self.output.exists() else None
                        selected = (current is not None and stat.S_ISREG(held.st_mode)
                                    and (held.st_dev, held.st_ino) == (current.st_dev, current.st_ino))
                        result = original_close(descriptor)
                        if selected:
                            with self.assertRaises(OSError) as failure:
                                os.fstat(descriptor)
                            self.assertEqual(failure.exception.errno, errno.EBADF)
                            self.output.unlink()
                            if kind == "symlink":
                                self.output.symlink_to(foreign)
                                attempts = 1
                            else:
                                # Observe real allocation; the test never forges
                                # stat data or assumes inode reuse is guaranteed.
                                for attempts in range(1, 65):
                                    self.output.write_bytes(payload)
                                    os.chmod(self.output, stat.S_IMODE(held.st_mode))
                                    os.utime(self.output, ns=(held.st_mtime_ns, held.st_mtime_ns))
                                    info = self.output.lstat()
                                    if ((info.st_dev, info.st_ino) == (held.st_dev, held.st_ino)
                                            or attempts == 64):
                                        break
                                    self.output.unlink()
                            info = self.output.lstat()
                            self.assertNotEqual(info.st_ctime_ns, held.st_ctime_ns)
                            replaced.append((held, info, attempts))
                            self.clock = boundary
                        return result
                    with patch.object(os, "close", close), \
                            patch.object(tempfile.TemporaryDirectory, "cleanup", cleanup):
                        with self.assertRaisesRegex(ValueError, "original build deadline") as failure:
                            self.build(timeout=10)
                    self.assertEqual(failure.exception.code, "E_HIA_SELFHOST_TIMEOUT")
                    self.assertEqual(cleaned, [True])
                    self.assertEqual(len(replaced), 1)
                    held, replacement, attempts = replaced[0]
                    reused = (held.st_dev, held.st_ino) == (replacement.st_dev, replacement.st_ino)
                    with self.subTest(inode_reused=reused, attempts=attempts):
                        self.assertEqual(self.output.lstat(), replacement)
                        self.assertEqual(self.output.is_symlink(), kind == "symlink")
                        self.assertEqual(self.output.read_bytes(), payload)
                        self.assertEqual(foreign.read_bytes(), payload)
                    self.assertFalse(self.stage.exists())

    def test_actual_temporary_cleanup_obeys_the_original_delivery_deadline(self):
        original = tempfile.TemporaryDirectory.cleanup
        for boundary in (109.999, 110.0, 110.001):
            with self.subTest(boundary=boundary):
                self._reset_delivery_case()
                cleaned = []
                def cleanup(temporary):
                    original(temporary)
                    if Path(temporary.name).name.startswith(".hia-current-module-"):
                        self.assertFalse(Path(temporary.name).exists())
                        cleaned.append(temporary.name)
                        self.clock = boundary
                with patch.object(tempfile.TemporaryDirectory, "cleanup", cleanup):
                    if boundary < 110.0:
                        self.assertTrue(self.build(timeout=10)["ok"])
                    else:
                        with self.assertRaisesRegex(ValueError, "original build deadline") as failure:
                            self.build(timeout=10)
                        self.assertEqual(failure.exception.code, "E_HIA_SELFHOST_TIMEOUT")
                self.assertEqual(len(cleaned), 1)
                self.assertEqual(self.output.exists(), boundary < 110.0)
                self.assertFalse(self.stage.exists())

    def test_actual_directory_close_and_retained_file_close_precede_delivery(self):
        from hepta.hia_program_selfhost import _OutputDirectory
        import errno
        original_close = _OutputDirectory.close
        original_open = os.open
        for boundary in (109.999, 110.0, 110.001):
            with self.subTest(boundary=boundary):
                self._reset_delivery_case()
                descriptors = []
                closed_directories = []
                def observe_open(path, flags, *args, **kwargs):
                    descriptor = original_open(path, flags, *args, **kwargs)
                    if self.stage is not None and path == self.stage:
                        descriptors.append(descriptor)
                    return descriptor
                def close(directory):
                    descriptor = directory.fd
                    original_close(directory)
                    with self.assertRaises(OSError) as absent:
                        os.fstat(descriptor)
                    self.assertEqual(absent.exception.errno, errno.EBADF)
                    closed_directories.append(descriptor)
                    self.clock = boundary
                with patch.object(os, "open", side_effect=observe_open), \
                        patch.object(_OutputDirectory, "close", close):
                    if boundary < 110.0:
                        self.assertTrue(self.build(timeout=10)["ok"])
                    else:
                        with self.assertRaisesRegex(ValueError, "original build deadline") as failure:
                            self.build(timeout=10)
                        self.assertEqual(failure.exception.code, "E_HIA_SELFHOST_TIMEOUT")
                self.assertEqual(len(closed_directories), 1)
                self.assertTrue(descriptors, "the publication inode must remain pinned through cleanup")
                for descriptor in descriptors:
                    with self.assertRaises(OSError) as absent:
                        os.fstat(descriptor)
                    self.assertEqual(absent.exception.errno, errno.EBADF)
                self.assertEqual(self.output.exists(), boundary < 110.0)
                self.assertFalse(self.stage.exists())

    def test_cleanup_failure_preserves_the_original_error_and_foreign_output(self):
        from hepta.hia_program_selfhost import _OutputDirectory
        original_cleanup = tempfile.TemporaryDirectory.cleanup
        original_close = _OutputDirectory.close
        for phase in ("temporary", "directory"):
            for foreign in (False, True):
                with self.subTest(phase=phase, foreign=foreign):
                    self._reset_delivery_case()
                    observed = []
                    expected = OSError("original cleanup observation after actual " + phase)
                    def fail():
                        observed.append(phase)
                        self.clock = 110.001
                        if foreign:
                            self.output.unlink()
                            self.output.write_bytes(b"independent replacement")
                        raise expected
                    def cleanup(temporary):
                        original_cleanup(temporary)
                        if (phase == "temporary"
                                and Path(temporary.name).name.startswith(".hia-current-module-")):
                            self.assertFalse(Path(temporary.name).exists())
                            fail()
                    def close(directory):
                        original_close(directory)
                        if phase == "directory":
                            fail()
                    with patch.object(tempfile.TemporaryDirectory, "cleanup", cleanup), \
                            patch.object(_OutputDirectory, "close", close):
                        with self.assertRaises(OSError) as failure:
                            self.build(timeout=10)
                    self.assertIs(failure.exception, expected)
                    self.assertEqual(observed, [phase])
                    self.assertEqual(self.output.exists(), foreign)
                    if foreign:
                        self.assertEqual(self.output.read_bytes(), b"independent replacement")
                    self.assertFalse(self.stage.exists())

    def test_late_cleanup_preserves_a_newly_selected_native_publication_owner(self):
        original_cleanup = tempfile.TemporaryDirectory.cleanup
        for boundary in (110.0, 110.001):
            with self.subTest(boundary=boundary):
                self._reset_delivery_case()
                cleaned = []
                def cleanup(temporary):
                    original_cleanup(temporary)
                    if Path(temporary.name).name.startswith(".hia-current-module-"):
                        self.assertFalse(Path(temporary.name).exists())
                        cleaned.append(temporary.name)
                        os.environ["HEPTA_HIA_ARTIFACT_PUBLICATION_MANIFEST"] = "/not-invoked/selected.json"
                        self.clock = boundary
                with patch.object(tempfile.TemporaryDirectory, "cleanup", cleanup), \
                        patch("hepta.artifact_publication_native.invoke_native",
                              side_effect=AssertionError("no post-cleanup native invocation")):
                    with self.assertRaisesRegex(ValueError, "original build deadline") as failure:
                        self.build(timeout=10)
                self.assertEqual(failure.exception.code, "E_HIA_SELFHOST_TIMEOUT")
                self.assertEqual(len(cleaned), 1)
                self.assertEqual(self.output.read_bytes(), b"publication-order fixture; not a native ELF")
                self.assertFalse(self.stage.exists())

    def test_original_withdrawal_false_or_error_is_not_retried_after_cleanup(self):
        from hepta import artifact_publication
        original = artifact_publication.withdraw_own_link
        for outcome in ("removed", "refused", "error"):
            with self.subTest(outcome=outcome):
                self._reset_delivery_case()
                self.failure = "selection"
                calls = []
                expected = OSError("original withdrawal failed")
                def withdraw(stage, destination):
                    calls.append((stage, destination))
                    if outcome == "refused":
                        return False
                    if outcome == "error":
                        raise expected
                    return original(stage, destination)
                with patch.object(artifact_publication, "withdraw_own_link", side_effect=withdraw):
                    if outcome == "error":
                        with self.assertRaises(OSError) as failure:
                            self.build(timeout=10)
                        self.assertIs(failure.exception, expected)
                    else:
                        with self.assertRaisesRegex(ValueError, "selection changed"):
                            self.build(timeout=10)
                self.assertEqual(len(calls), 1)
                self.assertEqual(self.output.exists(), outcome != "removed")
                if self.output.exists():
                    self.assertEqual(self.output.read_bytes(), b"publication-order fixture; not a native ELF")
                self.assertFalse(self.stage.exists())

"""Pure M3/Core boundary controls; no native qualification is fabricated.

Wire fixtures below are deliberately not execution observations. Native
compiler/interruption/functional/Worker evidence requires fresh real builders.
"""
from __future__ import annotations
from contextlib import contextmanager, redirect_stderr
from copy import deepcopy
from dataclasses import replace
import io
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from tests.test_hia_module_compiler_v9_producer import capture_source_roster

from hepta import hia_module_compiler_v9_generation_core_producer as policy
from hepta.hia_producer_scope_state import COMPILER_PRODUCER
from experiments.hia_compiler_modules_v9_generations import build_core_profile as builder


class OriginalCustodyTests(unittest.TestCase):
    def test_real_original_nine_fields_and_each_field_change(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "original.bin"
            path.write_bytes(b"actual original custody")
            path.chmod(0o600)
            item = policy.capture_original(path)
            pin = policy.original_pin(item)
            self.assertEqual(len(pin["identity"]), 9)
            self.assertEqual(policy.check_original(path, pin).raw, item.raw)
            for index in range(9):
                with self.subTest(field=index):
                    changed = deepcopy(pin)
                    changed["identity"][index] += 1
                    with self.assertRaises(policy.SelfhostBuildRejected):
                        policy.check_original(path, changed)
            changed = deepcopy(pin)
            changed["identity"].pop(4)
            with self.assertRaisesRegex(policy.SelfhostBuildRejected, "pin differs"):
                policy.check_original(path, changed)
            changed = deepcopy(pin)
            changed["identity"][0] = True
            with self.assertRaises(policy.SelfhostBuildRejected):
                policy.check_original(path, changed)

    def test_same_bytes_new_inode_cannot_restore_original_custody(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "original.bin"
            path.write_bytes(b"same bytes")
            path.chmod(0o600)
            pin = policy.original_pin(policy.capture_original(path))
            replacement = Path(directory) / "replacement.bin"
            replacement.write_bytes(path.read_bytes())
            replacement.chmod(0o600)
            os.replace(replacement, path)
            with self.assertRaisesRegex(policy.SelfhostBuildRejected, "nine-field"):
                policy.check_original(path, pin)

    def test_hard_link_and_symbolic_link_are_not_original_single_link_inputs(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "original.bin"
            path.write_bytes(b"original")
            path.chmod(0o600)
            pin = policy.original_pin(policy.capture_original(path))
            alias = Path(directory) / "alias.bin"
            alias.symlink_to(path)
            with self.assertRaises((OSError, ValueError)):
                policy.check_original(alias, pin)
            alias.unlink()
            os.link(path, alias)
            with self.assertRaises((OSError, ValueError)):
                policy.check_original(path, pin)


class ClosedCompositionTests(unittest.TestCase):
    def header(self):
        # Only a schema fixture; it cannot pass complete selection or map code.
        return {"schema": policy.SCHEMA, "profile": policy.PROFILE, "target": policy.module.TARGET,
            "qualification": "development", "scope": policy.scope(), "checkout": {},
            "source_map_sha256": "1" * 64, "module_manifest": "/unselected/module-generation-manifest.json",
            "module_manifest_pin": {}, "files": {name: {} for name in policy.FILES}}

    def test_closed_header_cannot_upgrade_scope_or_substitute_old_profile(self):
        value = self.header()
        policy.check_header(value)
        for key, replacement in (("profile", policy.core_policy.PROFILE),
                ("schema", policy.generation.SCHEMA), ("qualification", "release"),
                ("target", "linux-aarch64"), ("source_map_sha256", True)):
            with self.subTest(field=key):
                changed = deepcopy(value)
                changed[key] = replacement
                with self.assertRaises(policy.SelfhostBuildRejected):
                    policy.check_header(changed)
        for changed in ({**value, "unknown": True}, {k:v for k,v in value.items() if k != "checkout"}):
            with self.assertRaises(policy.SelfhostBuildRejected):
                policy.check_header(changed)
        changed = deepcopy(value)
        changed["scope"]["execution_authority"] = True
        with self.assertRaises(policy.SelfhostBuildRejected):
            policy.check_header(changed)

    def test_unclosed_package_refused_before_m3_or_native_mapping(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory) / "installation-files"
            folder.mkdir()
            path = folder / policy.MANIFEST_NAME
            raw = policy.wire({"schema": policy.SCHEMA})
            path.write_bytes(raw)
            path.chmod(0o600)
            with (patch.object(policy.generation, "ModuleV9GenerationSelection",
                    side_effect=AssertionError("M3 selected before closed header")),
                  patch.object(policy.core.NativeCoreAdmission, "__init__",
                    side_effect=AssertionError("native mapping before admission"))):
                with self.assertRaisesRegex(policy.SelfhostBuildRejected, "closed explicit"):
                    policy.ModuleV9GenerationCoreSelection(path, policy.digest(raw))
                with self.assertRaisesRegex(policy.SelfhostBuildRejected, "operator pin"):
                    policy.ModuleV9GenerationCoreSelection(path, "0" * 64)

    def test_original_three_scopes_and_new_call_counts_are_distinct(self):
        scope = policy.scope()
        self.assertEqual((scope["baseline_m0_native_build_calls"], scope["generation_native_calls"],
            scope["generation_installation_native_calls"], scope["core_native_compile_calls"]), (38, 175, 16, 1))
        self.assertEqual((scope["core_native_compile_wall_seconds"], scope["core_native_compile_cpu_seconds"],
            scope["core_native_compile_address_bytes"], scope["core_native_compile_stack_bytes"],
            scope["cleanup_seconds"]), (20, 10, 256 << 20, 8 << 20, 3))
        self.assertEqual(scope["worker_complete_compiler_object_executions"], 0)
        self.assertFalse(scope["execution_authority"])
        self.assertFalse(scope["full_cold_qualification_inherited"])
        self.assertNotEqual(policy.PROFILE, policy.generation.PROFILE)
        self.assertNotEqual(policy.PROFILE, policy.core_policy.PROFILE)
        self.assertNotEqual(policy.SCHEMA, policy.generation.SCHEMA)
        self.assertEqual(policy.helper_value("1" * 64)["helpers"], [{
            "selector": policy.core.SELECTOR, "manifest_path": "core-admission.manifest.json",
            "manifest_sha256": "1" * 64}])

    def test_actual_source_roster_contains_all_new_owners_and_controls(self):
        value, captures = capture_source_roster(self, policy.module, extra=policy.generation.SOURCE_EXTRA)
        for name in (policy.CORE_SOURCE, policy.BUILDER,
                "hepta/hia_module_compiler_v9_generation_core_producer.py",
                "experiments/hia_compiler_modules_v9_generations/run_core_controls.py",
                "experiments/hia_compiler_modules_v9_generations/run_core_worker_qualification.py",
                "tests/test_hia_module_compiler_v9_generation_core.py", "docs/HIA_M3_NATIVE_CORE_COMPOSITION.md"):
            self.assertIn(name, value["files"])
            self.assertEqual(value["files"][name]["sha256"], policy.digest((policy.ROOT / name).read_bytes()))
        self.assertEqual(value["files"][policy.CORE_SOURCE]["sha256"], policy.CORE_SOURCE_SHA)
        self.assertEqual(len(captures), len(value["files"]))

    def test_frozen_m3_core_profile_refuses_the_new_capacity_compiler_source(self):
        from hepta import hia_module_compiler_v9_producer as classic
        from hepta import hia_module_compiler_v9_capacity_v96_producer as previous
        from hepta import hia_module_compiler_v9_capacity_v97_producer as current
        source = "examples/hia_bootstrap/selfhost.hepta"
        pin = policy.digest((policy.ROOT / source).read_bytes())
        self.assertIs(policy.module, current)
        self.assertEqual(pin, current.SOURCE_SHA)
        capture, _ = policy.capture_sources()
        roster = current._decode(capture)
        self.assertEqual(roster["schema"], policy.SOURCE_SCHEMA)
        self.assertEqual(roster["files"][source]["sha256"], pin)
        for old, reason in ((classic, "E_HIA_MODULE_V9_INSTALLATION"),
                            (previous, "E_HIA_MODULE_V9_CAPACITY_V96_INSTALLATION")):
            with self.subTest(profile=old.PROFILE):
                self.assertNotEqual(pin, old.SOURCE_SHA)
                with self.assertRaises(current.SelfhostBuildRejected) as caught:
                    old.capture_sources()
                self.assertEqual(caught.exception.code, reason)
                self.assertEqual(str(caught.exception), reason + ": "
                    "this explicit profile requires its complete current v9 compiler source")
                with patch.object(current, "SOURCE_SHA", old.SOURCE_SHA):
                    with self.assertRaisesRegex(current.SelfhostBuildRejected, "complete current v9"):
                        policy.capture_sources()


class SharedSourceTests(unittest.TestCase):
    """Real file reads with metadata fixtures, never an installation or native qualification."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.source = self.root / "source.py"
        self.source.write_bytes(b"original source")
        self.limit = policy.module.SOURCE_FILE_LIMIT
        generation = policy.generation
        for owner, name, result in ((policy.module, "source_paths", (self.source.name,)),
                                    (policy.module, "check_repository_imports", None),
                                    (generation, "require_checkout", None)):
            hook = patch.object(owner, name, return_value=result)
            hook.start()
            self.addCleanup(hook.stop)
        self.m0 = m0 = object.__new__(policy.module.ModuleV9CapacityV97Selection)
        m0.value, m0.proof = {}, {}
        m0._metadata_preimage = policy.wire({"manifest": {}, "proof": {}})
        m0.source_names = (self.source.name,)
        m0.base = SimpleNamespace(check=lambda: None)
        m0.snapshots = [(policy.module._read(self.source, self.limit), self.limit)]
        self.m3 = m3 = object.__new__(generation.ModuleV9GenerationSelection)
        m3.baseline, m3.base = m0, m0.base
        m3.value, m3.proof, m3.generation, m3.checkout = {}, {}, {}, {}
        m3._metadata_preimage = policy.wire({"manifest": {}, "proof": {}, "generation": {}, "checkout": {}})
        self.core = core = object.__new__(policy.ModuleV9GenerationCoreSelection)
        core.module_selection = m3
        core.value, core.core_manifest = {}, {}
        core._preimage = policy.wire({"manifest": {}, "core": {}})
        core.originals = []
        for selection, child, filename in ((m3, m0, "m3.bin"), (core, m3, "core.bin")):
            path = self.root / filename
            path.write_bytes(filename.encode())
            selection.snapshots = [(policy.module._read(path, 1024), 1024)]
            selection._source_binding = (child, (policy.module._read(self.source, self.limit),))

    def test_every_pass_reopens_the_shared_source_and_each_distinct_artifact(self):
        with patch.object(policy.module, "_read", wraps=policy.module._read) as reader:
            for _ in range(2):
                self.core.check()
                self.assertCountEqual([args.args[0] for args in reader.call_args_list],
                    (self.source, self.root / "m3.bin", self.root / "core.bin"))
                reader.reset_mock()
        for layer in (self.m3, self.core):
            path = layer.snapshots[0][0].path
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, "artifact changed"):
                path.write_bytes(b"different artifact")
                self.core.check()
            path.write_bytes(path.name.encode())
            layer.snapshots = [(policy.module._read(path, 1024), 1024)]

    def test_new_inode_cannot_replace_one_or_all_lower_source_snapshots(self):
        self.core.check()
        copy = self.root / "replacement.py"
        copy.write_bytes(self.source.read_bytes())
        copy.replace(self.source)
        with self.assertRaisesRegex(ValueError, "selection changed"):
            self.core.check()
        renewed = policy.module._read(self.source, self.limit)
        self.m0.snapshots = [(renewed, self.limit)]
        with self.assertRaisesRegex(ValueError, "source custody"):
            self.core.check()
        self.m3._source_binding = (self.m0, (renewed,))
        with self.assertRaisesRegex(ValueError, "source custody"):
            self.core.check()

    def test_missing_extra_changed_or_rebound_snapshots_are_refused(self):
        for layer in (self.m3, self.core):
            owner, captures = layer._source_binding
            for changed in ((), captures * 2, (replace(captures[0], raw=b"altered"),),
                            (replace(captures[0], path=self.root / "other.py"),)):
                with patch.object(layer, "_source_binding", (owner, changed)), self.assertRaisesRegex(
                        ValueError, "source custody"):
                    self.core.check()
            with patch.object(layer, "_source_binding", (object(), captures)), self.assertRaisesRegex(
                    ValueError, "source owner"):
                self.core.check()

    def test_source_change_during_package_recheck_cannot_return_success(self):
        def change_original():
            self.source.write_bytes(b"changed in flight")
        self.core.originals.append(SimpleNamespace(recheck=change_original))
        with self.assertRaisesRegex(ValueError, "selection changed"):
            self.core.check()

    def test_generation_requires_the_original_closed_roster(self):
        missing = policy.wire({"schema": policy.module.SOURCE_MAP_SCHEMA, "files": {}})
        with patch.object(policy.module, "capture_sources", return_value=(missing, ())), self.assertRaisesRegex(
                ValueError, "original M0 closure"):
            policy.generation.capture_sources()


class NativeRecordWireTests(unittest.TestCase):
    def setUp(self):
        source = policy.capture_original(policy.ROOT / policy.CORE_SOURCE, policy.module.SOURCE_FILE_LIMIT)
        self.image = b"not an executable: wire fixture only"
        source_pin = policy.original_pin(source)
        self.request = {"module_manifest_pin": {"fixture": True}, "generation": {"generation": 3},
                        "m3_candidate_pins": {"fixture": True}, "core_source_pin": source_pin}
        self.request_raw = policy.wire(self.request)
        self.process = {"started_ns": 100, "deadline_ns": 200}
        output = self.image + b"\xa5" * (policy.LIMIT - len(self.image))
        workspace = bytes(policy.LIMIT)
        identity = {"dev": 1, "ino": 2, "mode": stat.S_IFREG | 0o600, "uid": os.getuid(),
                    "gid": os.getgid(), "nlink": 1, "size": policy.LIMIT + 32}
        row = {"name": policy.CALL_NAME, "core_u32": len(self.image), "C_status": 0,
            "ABI": "three-logical-16-byte-slots-and-result", "source_sha256": policy.CORE_SOURCE_SHA,
            "output_sha256": policy.digest(output), "workspace_sha256": policy.digest(workspace),
            "output_storage": policy.STORAGE_FILES[0], "workspace_storage": policy.STORAGE_FILES[1],
            "output_identity": identity, "workspace_identity": {**identity, "ino": 3},
            "source_unchanged": True, "slots_unchanged": True, "guards_unchanged": True,
            "actual_backings_disjoint": True, "Core_result_zero_extended_u32": True,
            "image_sha256": policy.module.IMAGE_SHA, "native_started_ns": 101, "native_finished_ns": 199}
        entry = {"schema": "hepta.audit.compiler-module-slot-entry.v5",
            "profile": "hia.classic-compiler-slots.v5-linux-x86_64", "callable_offset": policy.module.ENTRY_OFFSET,
            "descriptor_sha256": policy.module.DESCRIPTOR_SHA, "image_sha256": policy.module.IMAGE_SHA,
            "payload_sha256": policy.module.PAYLOAD_SHA,
            "entry_symbol": ".hia_compiler_v5_r6m7m7_r3_e0e_p03.f0", "object_index": 3,
            "object_sha256": policy.module.OBJECT_SHA[3], "symbol_index": 3,
            "parameters": ["readbuf", "mutbuf", "mutbuf"], "returns": ["u32"],
            "effects": ["read", "write", "trap"], "os_entry_action": "trap",
            "memory_authority_required": "owned-disjoint-readbuf-two-exclusive-mutbuf.v1",
            "pointer_ownership_established": False}
        self.native = {"schema": policy.NATIVE_SCHEMA, "stage": "m3-core-admission-compile",
            "request_sha256": policy.digest(self.request_raw), **deepcopy(self.request), "entry": entry,
            "compiler_image_sha256": policy.module.IMAGE_SHA, "compiler_payload_sha256": policy.module.PAYLOAD_SHA,
            "observations": [row], "completed_native_calls": 1, "source_unchanged": True}
        self.files = {"core-admission.image.bin": self.image, "core-admission.input.bin": source.raw,
            policy.STORAGE_FILES[0]: b"\xa7" * 16 + output + b"\x7a" * 16,
            policy.STORAGE_FILES[1]: b"\xa7" * 16 + workspace + b"\x7a" * 16}

    def check(self, native=None, files=None):
        return policy.check_native(self.native if native is None else native, self.request, self.request_raw,
                                   self.process, self.files if files is None else files)

    def test_wire_validation_does_not_map_or_claim_native_qualification(self):
        with patch.object(policy.core.NativeCoreAdmission, "__init__", side_effect=AssertionError("wire mapped code")):
            self.assertEqual(self.check()["core_u32"], len(self.image))

    def test_actual_interval_must_be_strictly_inside_owner_window(self):
        for field, value in (("native_started_ns", 99), ("native_started_ns", 200),
                ("native_finished_ns", 200), ("native_finished_ns", 100),
                ("native_started_ns", True), ("native_finished_ns", False)):
            with self.subTest(field=field, value=value):
                native = deepcopy(self.native)
                native["observations"][0][field] = value
                with self.assertRaises(policy.SelfhostBuildRejected):
                    self.check(native)

    def test_original_return_abi_counts_and_unknown_fields_are_not_coerced(self):
        for field, value in (("core_u32", True), ("C_status", False), ("C_status", 1),
                ("ABI", "classic-six-C-arguments"), ("source_unchanged", 1),
                ("image_sha256", policy.module.COLD_IMAGE_SHA)):
            native = deepcopy(self.native)
            native["observations"][0][field] = value
            with self.subTest(field=field), self.assertRaises(policy.SelfhostBuildRejected):
                self.check(native)
        for field, value in (("completed_native_calls", True), ("completed_native_calls", 0),
                ("stage", "m2-core-admission-compile"), ("compiler_image_sha256", policy.module.COLD_IMAGE_SHA),
                ("source_unchanged", False), ("schema", "unknown")):
            native = deepcopy(self.native)
            native[field] = value
            with self.subTest(field=field), self.assertRaises(policy.SelfhostBuildRejected):
                self.check(native)
        for native in ({**self.native, "unknown": True}, deepcopy(self.native)):
            if "unknown" not in native:
                native["observations"][0]["unknown"] = True
            with self.assertRaises(policy.SelfhostBuildRejected):
                self.check(native)

    def test_complete_output_workspace_and_guards_are_required(self):
        for name in policy.STORAGE_FILES:
            for position in (0, 16, len(self.files[name]) - 1):
                files = dict(self.files)
                raw = bytearray(files[name])
                raw[position] ^= 1
                files[name] = bytes(raw)
                with self.subTest(name=name, position=position), self.assertRaises(policy.SelfhostBuildRejected):
                    self.check(files=files)
            files = dict(self.files)
            files[name] = files[name][:-1]
            with self.assertRaises(policy.SelfhostBuildRejected):
                self.check(files=files)

    def test_rehashed_output_tail_and_changed_slot_descriptor_are_refused(self):
        files, native = dict(self.files), deepcopy(self.native)
        raw = bytearray(files[policy.STORAGE_FILES[0]])
        raw[-17] ^= 1
        files[policy.STORAGE_FILES[0]] = bytes(raw)
        native["observations"][0]["output_sha256"] = policy.digest(raw[16:-16])
        with self.assertRaises(policy.SelfhostBuildRejected):
            self.check(native, files)
        native = deepcopy(self.native)
        native["entry"]["callable_offset"] += 1
        with self.assertRaises(policy.SelfhostBuildRejected):
            self.check(native)

    def test_changed_source_or_m3_metadata_cannot_match_another_request(self):
        for key, value in (("generation", {"generation": 2}), ("module_manifest_pin", {}),
                ("core_source_pin", {}), ("m3_candidate_pins", {})):
            native = deepcopy(self.native)
            native[key] = value
            with self.subTest(key=key), self.assertRaises(policy.SelfhostBuildRejected):
                self.check(native)
        files = dict(self.files)
        files["core-admission.input.bin"] += b"\n"
        with self.assertRaises(policy.SelfhostBuildRejected):
            self.check(files=files)


class ExplicitRoutingTests(unittest.TestCase):
    def flags(self, profile=policy.WORKER_PROFILE):
        return ["--selfhost-module-profile", profile, "--selfhost-compiler-manifest",
            "/operator/module-generation-core-manifest.json", "--selfhost-compiler-sha256",
            "1" * 64, "--installation-manifest"]

    def test_only_exact_fourth_profile_enters_new_scope(self):
        from hepta import hia_agent_worker as worker
        entered = []
        @contextmanager
        def route(manifest, pin):
            entered.append((manifest, pin))
            yield None
        with (patch.object(policy, "module_compiler_v9_generation_core_scope", side_effect=route),
              patch.object(policy.generation, "module_compiler_v9_generation_scope", side_effect=AssertionError("old M3 route")),
              patch.object(policy.core_policy, "module_compiler_v9_capacity_v97_core_scope", side_effect=AssertionError("old Core route")),
              patch.object(worker, "_reference_run", return_value=37)):
            self.assertEqual(worker.main(self.flags()), 37)
        self.assertEqual(entered, [("/operator/module-generation-core-manifest.json", "1" * 64)])

    def test_existing_three_profiles_cannot_implicitly_upgrade(self):
        from hepta import hia_agent_worker as worker
        @contextmanager
        def route(*args, **kwargs):
            yield None
        for owner, name, profile in ((policy.module, "module_compiler_v9_capacity_v97_scope", policy.module.WORKER_PROFILE),
                (policy.generation, "module_compiler_v9_generation_scope", policy.generation.WORKER_PROFILE),
                (policy.core_policy, "module_compiler_v9_capacity_v97_core_scope", policy.core_policy.WORKER_PROFILE)):
            with self.subTest(profile=profile), patch.object(owner, name, side_effect=route), patch.object(
                    policy, "module_compiler_v9_generation_core_scope", side_effect=AssertionError("implicit upgrade")), patch.object(
                    worker, "_reference_run", return_value=29):
                self.assertEqual(worker.main(self.flags(profile)), 29)

    def test_external_helper_and_execution_selections_remain_exclusive(self):
        from hepta import hia_agent_worker as worker
        for option in ("--native-helpers-manifest", "--expected-native-helpers-sha256",
                       "--selfhost-delivery-profile", "--selfhost-execution-profile"):
            stream = io.StringIO()
            with self.subTest(option=option), redirect_stderr(stream), patch.object(
                    policy, "module_compiler_v9_generation_core_scope", side_effect=AssertionError("premature route")):
                self.assertEqual(worker.main(self.flags() + [option, "unselected"]), 2)
            self.assertIn("exclusive with other producer", stream.getvalue())

    def test_two_operator_pins_remain_required(self):
        from hepta import hia_agent_worker as worker
        stream = io.StringIO()
        with redirect_stderr(stream), patch.object(policy, "module_compiler_v9_generation_core_scope",
                                                   side_effect=AssertionError("premature route")):
            self.assertEqual(worker.main(["--selfhost-module-profile", policy.WORKER_PROFILE]), 2)
        self.assertIn("both administrator manifest pins", stream.getvalue())


class ScopeAndPathTests(unittest.TestCase):
    def test_context_token_restored_after_exception_and_nested_refusal(self):
        entered, exited = [], []
        @contextmanager
        def helper(*args):
            entered.append(threading.get_ident())
            try:
                yield object()
            finally:
                exited.append(threading.get_ident())
        class WireProducer:
            def __init__(self, *args):
                self.composition = SimpleNamespace(helper_path=Path("/fixture"), helper_sha256="1" * 64)
            def bind(self, value):
                pass
            def check_selection(self):
                pass
        self.assertIsNone(COMPILER_PRODUCER.get())
        with patch.object(policy, "ModuleV9GenerationCoreProducer", WireProducer), patch.object(
                policy.helpers, "native_helpers_scope", side_effect=helper):
            with self.assertRaisesRegex(RuntimeError, "caller failed"):
                with policy.module_compiler_v9_generation_core_scope("/fixture", "1" * 64) as producer:
                    self.assertIs(COMPILER_PRODUCER.get(), producer)
                    with self.assertRaisesRegex(policy.SelfhostBuildRejected, "already selected"):
                        with policy.module_compiler_v9_generation_core_scope("/other", "2" * 64):
                            self.fail("nested producer accepted")
                    raise RuntimeError("caller failed")
        self.assertIsNone(COMPILER_PRODUCER.get())
        self.assertEqual(entered, exited)

    def test_builder_path_and_head_refusals_precede_output_creation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "source"
            source.mkdir()
            manifest = root / "m3" / "module-generation-manifest.json"
            manifest.parent.mkdir()
            manifest.write_bytes(b"not a selected manifest")
            output = root / "output"
            valid = SimpleNamespace(expected_head="a" * 40, module_manifest_sha256="b" * 64,
                                    module_manifest=manifest, output=output)
            with patch.object(builder, "ROOT", source):
                self.assertEqual(builder.validate_arguments(valid), (manifest, output))
                changes = [("expected_head", "main"), ("expected_head", "A" * 40),
                    ("module_manifest_sha256", True), ("module_manifest", Path("relative.json")),
                    ("output", source / ".ignored"), ("output", Path("relative-output")),
                    ("output", manifest.parent / "nested")]
                for field, value in changes:
                    args = deepcopy(valid)
                    setattr(args, field, value)
                    with self.subTest(field=field, value=value), self.assertRaises((policy.SelfhostBuildRejected, ValueError)):
                        builder.validate_arguments(args)
            self.assertFalse(output.exists())
            self.assertEqual(list(source.iterdir()), [])

    def test_real_host_entry_mode_controls_precede_worker_dispatch(self):
        import jsonschema
        self.assertTrue(callable(jsonschema.Draft202012Validator))
        script = policy.ROOT / "experiments/hia_compiler_modules_v9_generations/run_core_worker_qualification.py"
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            manifest = folder / "installation-files" / policy.MANIFEST_NAME
            manifest.parent.mkdir()
            raw = policy.wire({"schema": policy.SCHEMA})
            manifest.write_bytes(raw)
            manifest.chmod(0o600)
            environment = {k:v for k,v in os.environ.items() if not k.startswith(("HEPTA_", "HIA_"))}
            cases = [("normal-site", ["-I", "-B"], {}, True, "closed explicit M3 native Core"),
                     ("no-site", ["-I", "-S", "-B"], {}, False, "normal-site"),
                     ("not-isolated", ["-B"], {}, False, "normal-site"),
                     ("ambient", ["-I", "-B"], {"HIA_TEST_SELECTION": "1"}, False, "ambient selection")]
            for label, flags, extra, created, message in cases:
                output = folder / label
                result = subprocess.run([sys.executable, *flags, str(script), "--manifest", str(manifest),
                    "--manifest-sha256", policy.digest(raw), "--output", str(output)],
                    env={**environment, **extra}, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=20)
                with self.subTest(case=label):
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(message, result.stderr.decode())
                    self.assertEqual(output.exists(), created)
                    if created:
                        self.assertEqual([p.name for p in output.iterdir()], ["inputs"])
                        self.assertEqual(list((output / "inputs").iterdir()), [])


if __name__ == "__main__":
    unittest.main()

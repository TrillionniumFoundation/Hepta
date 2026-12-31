"""Separate v97 routing and refusal boundaries; no native qualification."""
from contextlib import contextmanager, redirect_stderr
from concurrent.futures import ThreadPoolExecutor
from contextvars import copy_context
from copy import deepcopy
import importlib
import io
import os
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import patch


PREFIX = "hepta.hia_module_compiler_v9_capacity_v97_generation"
WORKER_PROFILES = (
    "module-built-classic-v9-capacity-v97-generational-object-development-v1",
    "module-built-classic-v9-capacity-v97-generational-native-core-object-development-v1",
    "module-built-classic-v9-capacity-v97-generational-native-json-core-object-development-v1",
)


class CapacityV97GenerationalBoundaryTests(unittest.TestCase):
    def policies(self):
        return tuple(importlib.import_module(PREFIX + suffix + "_producer")
                     for suffix in ("", "_core", "_json"))

    def test_administrator_profiles_require_both_pins_before_scope_entry(self):
        from hepta import hia_agent_worker as worker
        for profile in WORKER_PROFILES:
            with self.subTest(profile=profile), redirect_stderr(io.StringIO()) as error:
                self.assertEqual(worker.main(["--selfhost-module-profile", profile]), 2)
                self.assertIn("requires both administrator manifest pins", error.getvalue())

    def test_administrator_profiles_remain_exclusive_before_scope_entry(self):
        from hepta import hia_agent_worker as worker
        for profile in WORKER_PROFILES:
            with self.subTest(profile=profile), redirect_stderr(io.StringIO()) as error:
                self.assertEqual(worker.main([
                    "--selfhost-module-profile", profile,
                    "--selfhost-compiler-manifest", "/unselected/manifest.json",
                    "--selfhost-compiler-sha256", "1" * 64,
                    "--native-helpers-manifest", "/unselected/helper.json",
                    "--expected-native-helpers-sha256", "2" * 64]), 2)
                self.assertIn("exclusive with other producer", error.getvalue())

    def test_each_profile_routes_only_its_explicit_scope(self):
        from hepta import hia_agent_worker as worker
        for index, (profile, policy, suffix) in enumerate(zip(
                WORKER_PROFILES, self.policies(), ("", "_core", "_json"), strict=True)):
            seen = []

            @contextmanager
            def selected(path, pin):
                seen.append((path, pin))
                yield object()

            with self.subTest(profile=profile), patch.object(
                    policy, "module_compiler_v9_generation" + suffix + "_scope", selected), patch.object(
                    worker, "_reference_run", return_value=71 + index):
                result = worker.main(["--selfhost-module-profile", profile,
                    "--selfhost-compiler-manifest", "/unselected/manifest.json",
                    "--selfhost-compiler-sha256", "1" * 64])
                self.assertEqual(result, 71 + index)
                self.assertEqual(seen, [("/unselected/manifest.json", "1" * 64)])

    def test_new_profiles_have_distinct_source_and_installation_identities(self):
        old = tuple(importlib.import_module("hepta.hia_module_compiler_v9_generation" + suffix + "_producer")
                    for suffix in ("", "_core", "_json"))
        for current, prior, profile in zip(self.policies(), old, WORKER_PROFILES, strict=True):
            with self.subTest(profile=profile):
                self.assertEqual(current.WORKER_PROFILE, profile)
                self.assertNotEqual(current.SCHEMA, prior.SCHEMA)
                self.assertNotEqual(current.PROFILE, prior.PROFILE)
                self.assertNotEqual(current.SOURCE_SCHEMA, prior.SOURCE_SCHEMA)
                self.assertIsNot(current.module, prior.module)
                self.assertEqual(current.module.SOURCE_SHA,
                    "4e6059cf0e6c84074910fdec9ebc812af9c621afba4cd731fc94a59d9f4e616c")
                self.assertEqual(prior.module.SOURCE_SHA,
                    "30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35")

    def test_current_source_is_capturable_only_by_the_new_generation_profile(self):
        policy, core, private = self.policies()
        from hepta import hia_module_compiler_v9_generation_producer as old
        for selected in (policy, core, private):
            raw, captures = selected.capture_sources()
            files = policy.decode(raw)["files"]
            self.assertGreater(len(captures), 0)
            self.assertEqual(files["examples/hia_bootstrap/selfhost.hepta"]["sha256"],
                             policy.module.SOURCE_SHA)
            self.assertIn("hepta/hia_module_core_json_router.py", files)
            self.assertIn("hepta/hia_module_capacity_v97_core_json_intake.py", files)
        with self.assertRaises(old.SelfhostBuildRejected):
            old.capture_sources()

    def test_original_generation_plan_and_resource_limits_are_preserved(self):
        policy, core, private = self.policies()
        from hepta import hia_module_compiler_v9_generation_producer as old
        self.assertEqual(policy.fixed_plan(), old.fixed_plan())
        self.assertEqual(len(policy.fixed_plan()), 19)
        self.assertEqual(sum(row["native_calls"] for row in policy.fixed_plan()), 175)
        for scope in (core.scope(), private.scope()):
            self.assertEqual(scope["baseline_m0_native_build_calls"], 38)
            self.assertEqual(scope["generation_native_calls"], 175)
            self.assertEqual(scope["generation_installation_native_calls"], 16)
            self.assertFalse(scope["execution_authority"])
            self.assertFalse(scope["full_cold_qualification_inherited"])
            self.assertEqual(scope["cleanup_seconds"], 3)

    def test_private_observation_profiles_cannot_cross_admit(self):
        from tests.test_hia_module_compiler_v9_generation_json import observation_fixture
        from hepta import hia_module_core_json_intake as old
        new = importlib.import_module("hepta.hia_module_capacity_v97_core_json_intake")
        value, raw, canonical, artifact, owners = observation_fixture()
        old.validate_intake(value, raw, canonical, artifact, owners)
        with self.assertRaises(ValueError):
            new.validate_intake(value, raw, canonical, artifact, owners)
        changed = deepcopy(value)
        changed["owner_profile"] = new.PROFILE
        new.validate_intake(changed, raw, canonical, artifact, owners)
        with self.assertRaises(ValueError):
            old.validate_intake(changed, raw, canonical, artifact, owners)

    def test_router_rejects_unknown_types_and_restores_empty_context(self):
        router = importlib.import_module("hepta.hia_module_core_json_router")
        from hepta.hia_producer_scope_state import MODULE_CORE_JSON_OWNER, MODULE_CORE_JSON_INTAKE
        for variable, read in ((MODULE_CORE_JSON_OWNER, router.selected_owner),
                               (MODULE_CORE_JSON_INTAKE, router.current_intake)):
            self.assertIsNone(read())
            token = variable.set(object())
            try:
                with self.assertRaisesRegex(ValueError, "unknown private"):
                    read()
            finally:
                variable.reset(token)
            self.assertIsNone(read())

    def test_classic_reader_keeps_rejecting_a_v97_owner(self):
        router = importlib.import_module("hepta.hia_module_core_json_router")
        from hepta import hia_module_core_json_intake as old
        new = importlib.import_module("hepta.hia_module_capacity_v97_core_json_intake")
        from hepta.hia_producer_scope_state import MODULE_CORE_JSON_OWNER
        instance = object.__new__(new.ModuleCoreJsonOwner)
        token = MODULE_CORE_JSON_OWNER.set(instance)
        try:
            with patch.object(new.ModuleCoreJsonOwner, "check", return_value=None) as check:
                self.assertIs(router.selected_owner(), instance)
                check.assert_called_once_with()
                with self.assertRaisesRegex(ValueError, "unknown private"):
                    old.selected_owner()
        finally:
            MODULE_CORE_JSON_OWNER.reset(token)

    def test_mixed_or_foreign_intake_pairs_refuse_before_owner_entry(self):
        router = importlib.import_module("hepta.hia_module_core_json_router")
        from hepta import hia_module_core_json_intake as old
        new = importlib.import_module("hepta.hia_module_capacity_v97_core_json_intake")
        from hepta.hia_producer_scope_state import MODULE_CORE_JSON_OWNER, MODULE_CORE_JSON_INTAKE
        for left, right in ((old, new), (new, old), (new, new)):
            owner = object.__new__(left.ModuleCoreJsonOwner)
            intake = object.__new__(right.ModuleRawCoreArtifactIntake)
            intake.binding = (object.__new__(left.ModuleCoreJsonOwner) if left is right else owner)
            a, b = MODULE_CORE_JSON_OWNER.set(owner), MODULE_CORE_JSON_INTAKE.set(intake)
            try:
                with patch.object(left.ModuleCoreJsonOwner, "check", side_effect=AssertionError("owner entered")):
                    for read in (router.selected_owner, router.current_intake):
                        with self.assertRaisesRegex(ValueError, "mixed profile"):
                            read()
            finally:
                MODULE_CORE_JSON_INTAKE.reset(b)
                MODULE_CORE_JSON_OWNER.reset(a)

    def test_router_rejects_subclasses_instead_of_duck_typing(self):
        router = importlib.import_module("hepta.hia_module_core_json_router")
        new = importlib.import_module("hepta.hia_module_capacity_v97_core_json_intake")
        from hepta.hia_producer_scope_state import MODULE_CORE_JSON_OWNER

        class ForeignOwner(new.ModuleCoreJsonOwner):
            def check(self):
                raise AssertionError("subclass entered")

        token = MODULE_CORE_JSON_OWNER.set(object.__new__(ForeignOwner))
        try:
            with self.assertRaisesRegex(ValueError, "unknown private"):
                router.selected_owner()
        finally:
            MODULE_CORE_JSON_OWNER.reset(token)

    def test_copied_context_cannot_transfer_owner_to_another_thread(self):
        router = importlib.import_module("hepta.hia_module_core_json_router")
        new = importlib.import_module("hepta.hia_module_capacity_v97_core_json_intake")
        from hepta.hia_producer_scope_state import MODULE_CORE_JSON_OWNER
        owner = object.__new__(new.ModuleCoreJsonOwner)
        owner.owner = (os.getpid(), threading.get_ident())
        token = MODULE_CORE_JSON_OWNER.set(owner)
        try:
            context = copy_context()
            with ThreadPoolExecutor(max_workers=1) as pool:
                with self.assertRaisesRegex(ValueError, "original process and thread"):
                    pool.submit(context.run, router.selected_owner).result()
        finally:
            MODULE_CORE_JSON_OWNER.reset(token)

    @contextmanager
    def private_scope_fixture(self, policy):
        # Real scope and validation logic, with inert image entries. This is a
        # ContextVar/ownership control and performs no machine-code mapping.
        core_identity = {"manifest_sha256": "1" * 64, "source_sha256": "2" * 64,
                         "image_sha256": "3" * 64}
        producer = SimpleNamespace(
            binding=SimpleNamespace(check=lambda: None), check_selection=lambda: None,
            core_image=SimpleNamespace(_observation_identity=lambda: dict(core_identity)),
            json_composition=SimpleNamespace(owner_identities=lambda: {
                "core_admission_identity": dict(core_identity)}), json_owner=None)
        with patch.object(policy, "_PrivateJsonImage", side_effect=lambda *_: SimpleNamespace(check=lambda: None)):
            yield producer

    def test_nested_profiles_and_exceptional_exit_restore_original_context(self):
        router = importlib.import_module("hepta.hia_module_core_json_router")
        from hepta import hia_module_core_json_intake as old
        new = importlib.import_module("hepta.hia_module_capacity_v97_core_json_intake")
        from hepta.hia_producer_scope_state import MODULE_CORE_JSON_OWNER, MODULE_CORE_JSON_INTAKE
        for outer in (old, new):
            with self.private_scope_fixture(outer) as producer:
                with self.assertRaisesRegex(RuntimeError, "controlled scope exit"):
                    with outer.private_owner_scope(producer) as owner:
                        self.assertIs(router.selected_owner(), owner)
                        for inner in (old, new):
                            with self.assertRaisesRegex(ValueError, "cannot nest"):
                                with inner.private_owner_scope(producer):
                                    self.fail("nested scope entered")
                        raise RuntimeError("controlled scope exit")
                self.assertIsNone(producer.json_owner)
                self.assertIsNone(MODULE_CORE_JSON_OWNER.get())
                self.assertIsNone(MODULE_CORE_JSON_INTAKE.get())
                self.assertIsNone(router.selected_owner())

    def test_raw_scope_exception_restores_owner_and_clears_intake(self):
        router = importlib.import_module("hepta.hia_module_core_json_router")
        new = importlib.import_module("hepta.hia_module_capacity_v97_core_json_intake")
        from hepta.hia_producer_scope_state import MODULE_CORE_JSON_INTAKE
        with self.private_scope_fixture(new) as producer, new.private_owner_scope(producer) as owner:
            raw = b"{}"
            artifact = {"id": "fixture", "uri": "hia:fixture", "sha256": new.sha256(raw).hexdigest()}
            with self.assertRaisesRegex(RuntimeError, "controlled raw exit"):
                with owner.raw_scope(raw, artifact_ref=artifact, caller="agent_candidate_import") as intake:
                    self.assertIs(router.current_intake(), intake)
                    with self.assertRaisesRegex(ValueError, "cannot nest"):
                        with owner.raw_scope(raw, artifact_ref=artifact, caller="agent_candidate_import"):
                            self.fail("nested raw intake entered")
                    raise RuntimeError("controlled raw exit")
            self.assertTrue(intake.closed)
            self.assertTrue(intake.failed)
            self.assertIsNone(owner._json_intake)
            self.assertIsNone(MODULE_CORE_JSON_INTAKE.get())
            self.assertIs(router.selected_owner(), owner)


if __name__ == "__main__":
    unittest.main()

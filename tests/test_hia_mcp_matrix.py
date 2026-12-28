"""Rejection controls for development receipt summaries. These fixtures perform no qualification."""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools import summarize_hia_mcp_matrix as matrix


class MatrixControls(unittest.TestCase):
    def test_terminal_jobs_are_unique_succeeded_and_published(self):
        job = dict(state="succeeded", exit_code=0, terminal_publication_confirmed=True, job_id="original",
                   output_complete=True, automatic_retry=False, timed_out=False, cancelled=False)
        self.assertEqual(matrix.terminal([job]), {"original"})
        for row in ([], [job, job], [{**job, "state": "running"}], [{**job, "exit_code": False}],
                    [{**job, "terminal_publication_confirmed": 1}], [{**job, "cancelled": True}]):
            with self.subTest(row=row), self.assertRaises(ValueError):
                matrix.terminal(row)

    def test_restart_and_fresh_worker_differ(self):
        replay = dict(original_owner_id="first", exact_worker_receipt_equal=True,
                      exact_response_equal=True, new_codegen_claimed=False)
        obs = dict(bytes=123, sha256="0" * 64)
        subject = dict(original_worker_id="first", controller_restart=dict(replay, owner_id="first"),
                       fresh_worker=dict(replay, owner_id="other", retained_build_receipt_bytes_equal=True),
                       object_sha256=obs["sha256"], object_bytes=123, generated_object_invocations=0)

        def check(row):
            matrix.replay(row, {"first"}, {"other"}, obs)
        check(subject)
        for label, field, replacement in (
                ("controller_restart", "owner_id", "other"), ("controller_restart", "exact_response_equal", 1),
                ("fresh_worker", "owner_id", "first"), ("fresh_worker", "new_codegen_claimed", True),
                ("fresh_worker", "retained_build_receipt_bytes_equal", False)):
            row = deepcopy(subject)
            row[label][field] = replacement
            with self.subTest(label=label, field=field), self.assertRaises(ValueError):
                check(row)
        for update in (dict(object_bytes=124), dict(generated_object_invocations=1), dict(object_sha256="1" * 64)):
            with self.assertRaises(ValueError):
                check({**subject, **update})

    def test_discovery_owner_error_retains_the_actual_key(self):
        key = "joint-discovery:first"
        params = dict(name="hia_describe", arguments=dict(section="language", observation_key=key))
        data = dict(code="HIA_OWNER_UNAVAILABLE", observation_key=key, request_key=None,
                    retry_action="observe_original", tool="hia_describe")
        row = dict(conflict=dict(request=dict(id=1, params=params),
                                 response=dict(id=1, error=dict(code=-32603, data=data))))
        for label in ("first", "fresh"):
            receipt = dict(owner=dict(id=label), worker=dict(request_sha256=label))
            args = dict(section="manifest", observation_key="joint-discovery:" + label)
            row[label] = dict(arguments=args, response=dict(status="completed", result=args),
                              receipt=receipt, restart=deepcopy(receipt))
        matrix.discovery(row)
        for label, part, name in (("first", "worker", "request_sha256"), ("fresh", "owner", "id")):
            changed = deepcopy(row)
            changed[label]["restart"][part][name] = "foreign"
            with self.assertRaises(ValueError):
                matrix.discovery(changed)
        for change in (dict(observation_key="other"), dict(request_key=key), dict(tool="hia_emit")):
            changed = deepcopy(row)
            changed["conflict"]["response"]["error"]["data"].update(change)
            with self.assertRaises(ValueError):
                matrix.discovery(changed)

    def test_same_source_and_private_ssh_cleanup_required(self):
        sources = {"hepta": {"commit": "a" * 40}}
        report = dict(status="PASS", sources=sources, sources_after=sources, cleanup_errors=[],
                      checks=dict(private_same_user_host_and_resource_properties_observed=True),
                      environment_profile="private-local-ssh-v1", runtime_binary_sha256="b" * 64,
                      elapsed_ns="100", transport_sessions=[{}], calls=[{}])
        cleanup = dict(errors=[], existing_ssh_configuration_restored_or_modified=False,
                       original_daemon_returncode=0,
                       removed_private_credentials=["client_key", "host_key", "authorized_keys"])
        with TemporaryDirectory() as root:
            base = Path(root)

            def verify(data, close):
                (base / "report.json").write_text(json.dumps(data))
                (base / "private-local-ssh-cleanup.json").write_text(json.dumps(close))
                return matrix.ssh_report(base, sources, report["runtime_binary_sha256"])

            self.assertEqual(verify(report, cleanup)[1]["checks"], 1)
            for change in (dict(sources_after={}), dict(cleanup_errors=["unfinished"]), dict(status="HOLD"),
                           dict(environment_profile="other"), dict(runtime_binary_sha256="c" * 64)):
                with self.assertRaises(ValueError):
                    verify({**report, **change}, cleanup)
            for change in (dict(errors=["unfinished"]), dict(original_daemon_returncode=False),
                           dict(removed_private_credentials=[]), dict(existing_ssh_configuration_restored_or_modified=True)):
                with self.assertRaises(ValueError):
                    verify(report, {**cleanup, **change})

    def test_held_generation_survives_rollback_and_release(self):
        scene = dict(adoption=dict(current=dict(generation="1", epoch="1"), active_artifact="new"),
                     rollback=dict(current=dict(generation="0", epoch="2"), active_artifact="base"),
                     released=[{"released": True}, {"released": True}], calls=[{}, {}],
                     released_lease_refusal=dict(ok=False, error=dict(code="E_HIA_LEASE")),
                     lease_observations=[])
        for argument, artifact, generation in ((255, "new", "1"), (128, "new", "1"), (0, "base", "0")):
            lease = dict(artifact=artifact, generation=generation)
            observation = dict(lease, values=[(argument + 7) & 255], status="returned", termination_confirmed=True)
            scene["lease_observations"].append(dict(argument=argument, lease=lease, observation=observation))
        self.assertEqual(matrix.lease_cycle(scene)["lease_invocations"], 3)
        for path, change in ((("lease_observations", 1, "lease"), dict(artifact="base")),
                             (("lease_observations", 2, "observation"), dict(generation="1")),
                             (("released", 0), dict(released=False)), (("released_lease_refusal",), dict(ok=True))):
            data = deepcopy(scene)
            row = data
            for field in path:
                row = row[field]
            row.update(change)
            with self.assertRaises(ValueError):
                matrix.lease_cycle(data)

    def test_typed_owner_replay_binds_all_three_manifests(self):
        from hashlib import sha256
        from unittest.mock import patch
        status = dict(state="succeeded", job_id="original", terminal_publication_confirmed=True, exit_code=0)
        roles = ["graph", "object", "linker"]
        pins = {role: sha256(role.encode()).hexdigest() for role in roles}
        snapshots = {role: dict(raw_utf8=role, sha256=pin) for role, pin in pins.items()}
        owner = dict(status="PASS", owner_manifests_before=snapshots, owner_manifests_after=deepcopy(snapshots),
                     original_owner={"id": "original"}, original_owner_terminal=status, owner_after_replay=dict(status),
                     scope=dict(owners=roles, target_executed=False, independent_machine_proof_executed=False),
                     observation={"emission_response": {"id": 2}}, replay={"id": 2}, calls=[{}],
                     operator_selection={f"typed_scalar_workspace_{k}_manifest_sha256": v for k, v in pins.items()})
        keys = ("actual_MCP_SSH_compile_only", "original_raw_module_Core_ELF_binding",
                "machine_proof_and_execution_routes_refused", "restart_replay_keeps_original_owner")
        report = dict(cold_report_sha256="cold", keyed_discovery={}, typed_workspace=owner,
                      checks={"typed_workspace_" + key: True for key in keys})
        with patch.object(matrix, "discovery"):
            self.assertEqual(matrix.typed_workspace(report, "cold")["manifests"], pins)
            for field, value in (("owner_after_replay", dict(status, job_id="new")),
                                 ("owner_manifests_after", {}), ("replay", {"id": 3})):
                damaged = {**report, "typed_workspace": {**owner, field: value}}
                with self.assertRaises(ValueError):
                    matrix.typed_workspace(damaged, "cold")
            owner["operator_selection"]["typed_scalar_workspace_linker_manifest_sha256"] = pins["graph"]
            with self.assertRaises(ValueError):
                matrix.typed_workspace(report, "cold")

    def test_arm_objects_require_both_targets_without_target_invocation(self):
        from unittest.mock import patch
        checks = ("hosted_arm64_proof_actual_sdist_wheel_and_installed_source_binding",
                  "native_arm64_two_actual_matching_cold_components",
                  "native_core_arm64_three_actual_matching_cold_components",
                  "native_json_core_arm64_six_actual_matching_cold_components")
        scope = dict(output_kind="object", target_native_calls=0, target_hardware_observed=False,
                     target_linked_or_loaded=False, activation_attempted=False)
        cases = []
        for profile in (None, "proof"):
            for name, target, kind in (("macos", "arm64-apple-macos13", "MACHO64"),
                                       ("android", "aarch64-linux-android", "ELF64")):
                cases.append(dict(status="PASS", proof_profile=profile, scope=scope.copy(),
                                  selection=dict(label=name, target=target, format=kind),
                                  owner_inputs_before={"input": "original"}, owner_inputs_after={"input": "original"}))
        row = dict(checks=dict.fromkeys(checks, True), cold_report_sha256="cold", keyed_discovery={},
                   hosted_arm64_objects=cases[:2], hosted_arm64_object_proofs=cases[2:],
                   native_arm64_owner_objects=cases, native_core_arm64_owner_objects=cases,
                   native_json_core_arm64_owner_objects=deepcopy(cases))
        with patch.object(matrix, "discovery"):
            self.assertEqual(sum(matrix.arm_objects(row, "cold")["scenarios"].values()), 16)
            for damage in (cases[:-1], cases[:3]+cases[:1],
                           [*cases[:3], dict(cases[3], owner_inputs_after={})],
                           [*cases[:3], dict(cases[3], scope=dict(scope, target_native_calls=1))]):
                with self.assertRaises(ValueError):
                    matrix.arm_objects(dict(row, native_json_core_arm64_owner_objects=damage), "cold")

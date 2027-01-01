"""M3 issuer controls retain original reports, owner limits and lineage bindings."""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import importlib.util
import json
import tempfile
import unittest

from hepta.hia_compiler_object_service import CompilerObjectServiceRejected
from hepta.hia_program_selfhost import _read

PATH = Path(__file__).with_name("test_hia_compiler_object_service_qualification.py")
spec = importlib.util.spec_from_file_location("compiler_m3_original_issuer_fixtures", PATH)
original = importlib.util.module_from_spec(spec)
spec.loader.exec_module(original)
cli = original.cli


def fixture_m3():
    report, pin, _, _ = original.fixture_report()
    profile = report["local_observer_profile"]
    profile["profile"] = cli.M3_JSON_ISSUER_PROFILE
    report["schema"], report["status"] = cli.issuer_contract(cli.M3_JSON_ISSUER_PROFILE)
    body = {"schema": "hia-agent-worker-request-v1", "tool": "hia_emit",
            "arguments": report["tool_calls"][0]["arguments"],
            "profile_sha256": cli.digest(cli.wire(profile)),
            "catalog_sha256": report["installation"]["catalog_sha256"]}
    request = {**body, "request_sha256": cli.digest(cli.wire(body))}
    request_raw = cli.wire(request)
    envelope = {"schema": "hia-agent-worker-report-v1", "complete": True,
        **{key: request[key] for key in ("tool", "request_sha256", "profile_sha256", "catalog_sha256")},
        "worker_sha256": report["installation"]["worker_sha256"],
        "backend_sha256": report["installation"]["backend_sha256"],
        "response": report["tool_calls"][0]["response"]}
    response_raw = cli.wire(envelope) + b"\n"
    for index in (1, 3):
        report["worker_calls"][index].update(stdin_sha256=cli.digest(request_raw),
                                            stdout_sha256=cli.digest(response_raw))
    return report, pin, request_raw, response_raw


class M3IssuerControls(unittest.TestCase):
    def test_m3_requires_explicit_selection_and_preserves_original_references(self):
        report, pin, _, _ = fixture_m3()
        before = deepcopy(report)
        with self.assertRaises(CompilerObjectServiceRejected):
            cli.extract_issuer(report, pin)
        subject = cli.extract_issuer(report, pin, issuer_profile=cli.M3_JSON_ISSUER_PROFILE)
        self.assertEqual(subject["tool_indices"], [0, 1])
        self.assertEqual(subject["worker_indices"], [1, 3])
        self.assertEqual(subject["references"]["build_receipt"],
                         report["complete_compiler"]["emission"]["build_receipt"])
        self.assertEqual(report, before)
        subject["references"]["candidate"]["sha256"] = "0" * 64
        self.assertEqual(report, before)

    def test_m3_cannot_accept_m0_or_an_unknown_selector(self):
        report, pin, _, _ = original.fixture_report()
        with self.assertRaises(CompilerObjectServiceRejected):
            cli.extract_issuer(report, pin, issuer_profile=cli.M3_JSON_ISSUER_PROFILE)
        for profile in (None, False, 1, "", "module-v9", "different-profile"):
            with self.subTest(profile=profile), self.assertRaises(CompilerObjectServiceRejected):
                cli.extract_issuer(report, pin, issuer_profile=profile)

    def test_m3_preserves_all_original_scope_subject_and_replay_refusals(self):
        before, pin, _, _ = fixture_m3()
        changes = [
            (("schema",), cli.ISSUER_SCHEMA),
            (("status",), cli.ISSUER_STATUS),
            (("manifest_sha256",), "0" * 64),
            (("checks",), {}),
            (("checks",), {"unobserved": False}),
            (("scope", "local_worker_owner_seconds"), 46),
            (("scope", "cleanup_seconds"), 4),
            (("scope", "generated_object_invocations"), 1),
            (("scope", "copied_state_restores_physical_custody"), True),
            (("local_observer_profile", "profile"), cli.M0_ISSUER_PROFILE),
            (("complete_compiler", "functions"), 125),
            (("complete_compiler", "all_original_function_bodies_retained"), False),
            (("complete_compiler", "native_target_executions"), 1),
            (("complete_compiler", "compiler_entry_f0_exported"), True),
            (("complete_compiler", "object_sha256"), "0" * 64),
        ]
        for keys, value in changes:
            with self.subTest(keys=keys):
                report = deepcopy(before)
                parent = report
                for key in keys[:-1]:
                    parent = parent[key]
                parent[keys[-1]] = value
                with self.assertRaises(CompilerObjectServiceRejected):
                    cli.extract_issuer(report, pin, issuer_profile=cli.M3_JSON_ISSUER_PROFILE)
        for mutation in (
                lambda r: r["tool_calls"][1]["arguments"].update(request_key="different"),
                lambda r: r["worker_calls"][3].update(stdin_sha256="0" * 64),
                lambda r: r["worker_calls"].pop()):
            report = deepcopy(before)
            mutation(report)
            with self.assertRaises(CompilerObjectServiceRejected):
                cli.extract_issuer(report, pin, issuer_profile=cli.M3_JSON_ISSUER_PROFILE)

    def test_m3_full_original_envelopes_are_bound_without_changing_owner_limits(self):
        report, pin, request, response = fixture_m3()
        subject = cli.extract_issuer(report, pin, issuer_profile=cli.M3_JSON_ISSUER_PROFILE)
        with tempfile.TemporaryDirectory(prefix="hia-m3-issuer-structural-") as temporary:
            folder = Path(temporary)
            for index in (1, 3):
                where = folder / ("worker-%03d" % index)
                where.mkdir()
                for name, raw in (
                        ("owner.json", cli.wire(original.fixture_owner()) + b"\n"),
                        ("stdin.bin", request), ("stdout.raw", response)):
                    path = where / name
                    path.write_bytes(raw)
                    path.chmod(0o600)
            take = lambda p, limit: _read(p, limit).raw
            rows = cli.capture_emissions(report, subject, folder, take)
            self.assertEqual([row["worker_directory"] for row in rows], ["worker-001", "worker-003"])
            changed = deepcopy(report)
            changed["local_observer_profile"]["profile"] = cli.M0_ISSUER_PROFILE
            with self.assertRaises(CompilerObjectServiceRejected):
                cli.extract_issuer(changed, pin, issuer_profile=cli.M3_JSON_ISSUER_PROFILE)
            path = folder / "worker-001" / "owner.json"
            owner = json.loads(path.read_text())
            owner["qualification_seconds"] = 46
            raw = cli.wire(owner)
            path.write_bytes(raw)
            report["worker_calls"][1]["owner"] = {
                **owner, "supervisor_returncode": 0, "receipt_sha256": cli.digest(raw)}
            with self.assertRaises(CompilerObjectServiceRejected):
                cli.capture_emissions(report, subject, folder, take)

    def test_live_m3_selection_requires_the_same_head_and_every_original_installation(self):
        head = "a" * 40
        identities = {
            "generation_installation": {"generation": 3, "sha256": "1" * 64},
            "native_core_installation": {"core": "2" * 64},
            "native_json_installation": {"json": "3" * 64},
        }
        producer = SimpleNamespace(
            module_selection=SimpleNamespace(checkout={"head": head},
                identity=lambda: deepcopy(identities["generation_installation"])),
            composition=SimpleNamespace(identity=lambda: deepcopy(identities["native_core_installation"])),
            json_composition=SimpleNamespace(identity=lambda: deepcopy(identities["native_json_installation"])))
        cli.check_issuer_binding(producer, deepcopy(identities), head, cli.M3_JSON_ISSUER_PROFILE)
        for key in identities:
            with self.subTest(key=key):
                report = deepcopy(identities)
                report[key]["unexpected"] = True
                with self.assertRaises(CompilerObjectServiceRejected):
                    cli.check_issuer_binding(producer, report, head, cli.M3_JSON_ISSUER_PROFILE)
                report.pop(key)
                with self.assertRaises(CompilerObjectServiceRejected):
                    cli.check_issuer_binding(producer, report, head, cli.M3_JSON_ISSUER_PROFILE)
        with self.assertRaises(CompilerObjectServiceRejected):
            cli.check_issuer_binding(producer, identities, "b" * 40, cli.M3_JSON_ISSUER_PROFILE)


if __name__ == "__main__":
    unittest.main()

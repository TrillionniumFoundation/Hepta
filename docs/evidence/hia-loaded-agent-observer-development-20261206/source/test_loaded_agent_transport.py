"""Mechanical transport negatives; no synthetic parent is ever qualified."""
from __future__ import annotations

import ast
import copy
import io
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
import time
import types
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import loaded_agent_artifacts as a
import loaded_agent_owner as owner_module
import loaded_agent_transport as t
from loaded_agent_io import Capture
from loaded_agent_parents import validate_owner, witnessed_exit
from test_loaded_agent_inputs import ArtifactInputControls


def relation_inputs():
    """In-memory relationship fixture, intentionally not a valid parent report."""
    root = "/mechanical-relation-only"
    job_id = "mechanical-no-real-operation"
    identity = {"job_id": job_id, "launch_nonce": "a" * 32}
    job = root + "/jobs/" + job_id
    refs = {"identity": identity}
    paths = {"owner": root + "/not-a-qualification-report.json",
        "owner_source": root + "/sealed-input/owner.py", "stdin": root + "/sealed-input/stdin.base64",
        "manifest": root + "/sealed-input/manifest.json", "handoff": root + "/transport-handoff/handoff.json",
        "resource_before": root + "/resources/resource-before.json",
        "resource_after": root + "/resources/resource-after.json",
        "request": job + "/request.json", "exit": job + "/exit.json",
        "witness": job + "/exit.witness.json", "stdout": job + "/stdout.log", "stderr": job + "/stderr.log"}
    for key, value in paths.items():
        refs[key] = {"path": value}
    raw = {"owner": b'{"mechanical_only":true}',
           "owner_source": b"# Not a qualification owner; never executed.\n",
           "stdin": b"", "launcher_source": b"# Relationship placeholder; never executed.\n"}
    manifest = {"schema": "hia.audit.fd-bound-original-owner-input.v1", "scope": "DATA_ONLY_NO_QUALIFICATION",
        "python": "/usr/bin/python3.12", "data_directory": root + "/sealed-input",
        "original_work_seconds": 19800, "original_outer_seconds": 19820,
        "qualification_granted": False, "owner": a.pin(raw["owner_source"]),
        "stdin_base64": a.pin(b""), "decoded_bundle": a.pin(b""),
        "handoff_receipt": paths["handoff"], "prior_unknown_or_failure": "MECHANICAL_ONLY",
        "data_preparation_receipt": {"path": root + "/review", **a.pin(b"not authority")}}
    raw["manifest"] = a.canonical(manifest)
    config = {"job_id": job_id, "job_dir": job, "unit": "hia-" + job_id,
        "evidence_dir": root + "/resources", "owner_argv": ["/usr/bin/python3.12", "-I", "-B", "-c",
            raw["launcher_source"].decode(), paths["manifest"], a.pin(raw["manifest"])["sha256"], str(len(raw["manifest"]))]}
    raw["resource_source"] = ("# Relationship fixture; no executable body.\nCONFIG = " + repr(config) + "\n").encode()
    submitted = {"executable": "/usr/bin/python3.12", "args": ["-I", "-B", "-c", raw["resource_source"].decode()],
        "cwd": None, "timeout_seconds": 19820, "cpu_quota_percent": 400, "memory_max_bytes": 17179869184,
        "nice": 10, "unit": config["unit"], "execution_mode": "operator", "platform": "linux",
        "allow_detached_fallback": False, "allow_job_network": True, "job_id": job_id, "job_dir": job}
    digest = t.request_digest(submitted)
    submitted["request_digest"] = submitted["request_fingerprint"] = digest
    request = {**submitted, **identity, "default_cwd": "/mechanical-relation-only", "terminal_publication_protocol": 1}
    raw["submitted_request"], raw["request"] = a.canonical(submitted), a.canonical(request)
    def meta(inode, mode, size):
        return {"st_dev": 8, "st_ino": inode, "st_mode": mode, "st_uid": os.geteuid(), "st_gid": os.getegid(),
                "st_nlink": 1, "st_size": size, "st_mtime_ns": 1, "st_ctime_ns": 1}
    identities = {key: meta(index, stat.S_IFREG | 0o400, len(raw[key]))
                  for index, key in enumerate(("owner_source", "stdin", "manifest"), 20)}
    directory = meta(30, stat.S_IFDIR | 0o500, 0)
    handoff = {"schema": "hia.audit.fd-bound-owner-handoff-data-receipt.v1", "scope": "DATA_ONLY_NO_QUALIFICATION",
        "manifest": {"path": paths["manifest"], **a.pin(raw["manifest"])}, "source_data_directory": directory,
        "source_files": {"owner.py": identities["owner_source"], "stdin.base64": identities["stdin"],
                         "manifest.json": identities["manifest"]},
        "owner_sealed_copy": {**a.pin(raw["owner_source"]), "kernel_seals": 15, "mode": 0o400},
        "stdin_sealed_copy": {**a.pin(b""), "kernel_seals": 15, "mode": 0o400},
        "original_work_seconds": 19800, "original_outer_seconds": 19820,
        "prior_unknown_or_failure": manifest["prior_unknown_or_failure"],
        "data_preparation_receipt": manifest["data_preparation_receipt"],
        "started_monotonic_ns": 2000, "handoff_monotonic_ns": 3000, "elapsed_before_exec_ns": 1000,
        "owner_gate_execution_confirmed": False, "qualification_granted": False}
    raw["handoff"] = a.canonical(handoff)
    before = {"scope": "RESOURCE_ADMISSION_ONLY", "qualification_granted": False,
        "pid": 1002, "supervisor_pid": 1001, "group": "/mechanical-only/" + config["unit"] + ".service",
        "directory": meta(40, stat.S_IFDIR | 0o755, 0), "cpu_max": "40000 10000\n",
        "memory_max": "17179869184\n", "values": {"cpu_period": 10000, "cpu_quota": 40000,
        "memory_max_bytes": 17179869184, "nice": 10}, "cgroup_procs": [1001, 1002],
        "request": a.pin(raw["request"]), "launch_nonce": identity["launch_nonce"],
        "request_digest": digest, "observed_monotonic_ns": 1000}
    after = {**before, "scope": "RESOURCE_READBACK_AND_RETAINED_OWNER_WAIT_ONLY",
        "owner_pid": 1003, "owner_returncode": 0, "retained_owner_reaped": True,
        "no_other_cgroup_processes": True, "observed_monotonic_ns": 4000}
    raw["resource_before"], raw["resource_after"] = a.canonical(before), a.canonical(after)
    owner = {"ownership_admission": {"pid": 1003}}  # Deliberately lacks every parent qualification field.
    phase = "mechanical-publication-not-a-gate"
    events = [{"phase": "sealed-owner-input-handoff-ready", "qualification_granted": False,
        "receipt": {"path": paths["handoff"], **a.pin(raw["handoff"])}},
        {"phase": phase, "passed": True, "report": {"path": paths["owner"], **a.pin(raw["owner"])}}]
    return refs, raw, identities, directory, owner, events, phase


def change(raw, key, mutate):
    value = a.strict(raw[key])
    mutate(value)
    raw[key] = a.canonical(value)


class TransportInputControls(unittest.TestCase):
    def test_full_relation_accepts_variable_actual_cpu_period_but_not_a_parent(self):
        parts = relation_inputs()
        result = t.validate_transport("common", *parts)
        self.assertEqual(result["resource_after"]["values"]["cpu_period"], 10000)
        self.assertFalse(result["request_code_executed_by_reader"])
        with self.assertRaises(ValueError):
            validate_owner("common", parts[4], {"path": "/not-a-parent", **a.pin(b"no")})

    def test_actual_failed_common_is_not_admitted(self):
        path = Path('/workspace/scratch/cfc999f40bb2/backend-R3-ROG-release-v1/common-environment-final-v2/actual-failure-v1/owner-terminal-report.json')
        row = a.strict(path.read_bytes())
        self.assertIs(row["passed"], False)
        with self.assertRaises(ValueError):
            validate_owner("common", row, {"path": "/not-used", **a.pin(b"no")})

    def test_request_nonce_and_protocol_are_exact(self):
        for field, value in (("launch_nonce", "b" * 32), ("terminal_publication_protocol", True)):
            with self.subTest(field=field):
                refs, raw, *_ = relation_inputs()
                change(raw, "request", lambda x: x.__setitem__(field, value))
                with self.assertRaises(ValueError):
                    t.validate_request("common", refs, raw, refs["identity"])

    def test_request_digest_and_original_submitted_body_cannot_be_replaced(self):
        for update_both in (False, True):
            with self.subTest(update_both=update_both):
                refs, raw, *_ = relation_inputs()
                for key in (("request", "submitted_request") if update_both else ("request",)):
                    change(raw, key, lambda x: x.__setitem__("nice", 9))
                    if update_both:
                        row = a.strict(raw[key]); row["request_digest"] = row["request_fingerprint"] = t.request_digest(row)
                        raw[key] = a.canonical(row)
                with self.assertRaises(ValueError):
                    t.validate_request("common", refs, raw, refs["identity"])

    def test_resource_script_and_nested_launcher_are_bound_whole_bytes(self):
        for key in ("resource_source", "launcher_source"):
            with self.subTest(key=key):
                refs, raw, *_ = relation_inputs()
                raw[key] += b"# replaced\n"
                with self.assertRaises(ValueError):
                    t.validate_request("common", refs, raw, refs["identity"])

    def test_terminal_and_resource_paths_cannot_be_retargeted(self):
        for key in ("request", "exit", "witness", "stdout", "stderr", "resource_before", "resource_after"):
            with self.subTest(key=key):
                refs, raw, *_ = relation_inputs()
                refs[key]["path"] += ".copied"
                with self.assertRaises(ValueError):
                    t.validate_request("common", refs, raw, refs["identity"])

    def test_config_is_never_executed_or_accepts_reassignment(self):
        for raw in (b"CONFIG = __import__('os').getpid()\n", b"CONFIG = {}\nCONFIG = {}\n"):
            with self.subTest(raw=raw):
                with self.assertRaises(ValueError):
                    t.configuration(raw)

    def test_rehashed_sealed_manifest_does_not_retarget_original_owner(self):
        refs, raw, ids, directory, *_ = relation_inputs()
        change(raw, "manifest", lambda x: x.__setitem__("owner", a.pin(b"replacement-owner")))
        change(raw, "handoff", lambda x: x.__setitem__("manifest", {"path": refs["manifest"]["path"], **a.pin(raw["manifest"])}))
        with self.assertRaisesRegex(ValueError, "another original owner"):
            t.validate_handoff(refs, raw, ids, directory)

    def test_sealed_mode_seals_and_physical_descriptor_are_required(self):
        for field in ("seal", "inode", "mode", "directory"):
            with self.subTest(field=field):
                refs, raw, ids, directory, *_ = relation_inputs()
                if field == "seal":
                    change(raw, "handoff", lambda x: x["owner_sealed_copy"].__setitem__("kernel_seals", 7))
                elif field == "inode":
                    ids["owner_source"]["st_ino"] += 1
                elif field == "mode":
                    ids["owner_source"]["st_mode"] = stat.S_IFREG | 0o600
                else:
                    directory["st_ino"] += 1
                with self.assertRaises(ValueError):
                    t.validate_handoff(refs, raw, ids, directory)

    def test_handoff_data_receipt_never_grants_execution_qualification(self):
        for field in ("owner_gate_execution_confirmed", "qualification_granted"):
            with self.subTest(field=field):
                refs, raw, ids, directory, *_ = relation_inputs()
                change(raw, "handoff", lambda x: x.__setitem__(field, True))
                with self.assertRaises(ValueError):
                    t.validate_handoff(refs, raw, ids, directory)

    def test_resource_pair_binds_original_request_and_nonce(self):
        for field, value in (("request_digest", "f" * 64), ("request", a.pin(b"other-request")), ("launch_nonce", "f" * 32)):
            with self.subTest(field=field):
                refs, raw, ids, directory, owner, *_ = relation_inputs()
                change(raw, "resource_after", lambda x: x.__setitem__(field, value))
                with self.assertRaises(ValueError):
                    t.validate_resources(raw, a.strict(raw["request"]), owner, a.strict(raw["handoff"]))

    def test_actual_after_resources_not_before_or_requested_limits(self):
        for field, value in (("cpu_max", "20000 10000\n"), ("memory_max", "2147483648\n"),
                             ("owner_returncode", False), ("owner_returncode", 65), ("owner_pid", 1009),
                             ("retained_owner_reaped", False), ("no_other_cgroup_processes", False)):
            with self.subTest(field=field, value=value):
                refs, raw, ids, directory, owner, *_ = relation_inputs()
                change(raw, "resource_after", lambda x: x.__setitem__(field, value))
                with self.assertRaises(ValueError):
                    t.validate_resources(raw, a.strict(raw["request"]), owner, a.strict(raw["handoff"]))

    def test_extra_process_or_changed_actual_cgroup_fails(self):
        for key in ("cgroup_procs", "directory", "group"):
            with self.subTest(key=key):
                refs, raw, ids, directory, owner, *_ = relation_inputs()
                after = a.strict(raw["resource_after"])
                if key == "cgroup_procs": after[key].append(1003)
                elif key == "directory": after[key]["st_ino"] += 1
                else: after[key] = "/other/other.service"
                raw["resource_after"] = a.canonical(after)
                with self.assertRaises(ValueError):
                    t.validate_resources(raw, a.strict(raw["request"]), owner, a.strict(raw["handoff"]))

    def test_resource_after_must_follow_this_handoff_within_original_timeout(self):
        for value in (2000, 19820 * 1_000_000_000 + 1000):
            with self.subTest(value=value):
                refs, raw, ids, directory, owner, *_ = relation_inputs()
                change(raw, "resource_after", lambda x: x.__setitem__("observed_monotonic_ns", value))
                with self.assertRaises(ValueError):
                    t.validate_resources(raw, a.strict(raw["request"]), owner, a.strict(raw["handoff"]))

    def test_whole_stdout_must_publish_exact_handoff_then_exact_terminal(self):
        for poison in ("reverse", "duplicate", "old-handoff", "late-failed-owner"):
            with self.subTest(poison=poison):
                refs, raw, ids, directory, owner, events, phase = relation_inputs()
                if poison == "reverse": events.reverse()
                elif poison == "duplicate": events.append(copy.deepcopy(events[0]))
                elif poison == "old-handoff": events[0]["receipt"]["sha256"] = "f" * 64
                else: events[1]["passed"] = False
                with self.assertRaises(ValueError):
                    t.validate_publications(refs, raw, events, phase)

    def test_witness_cannot_launder_rewritten_full_stdout(self):
        identity = {"job_id": "mechanical-only", "launch_nonce": "a" * 32}
        old = b"original full stream\n"
        record = {**identity, "terminal_publication_protocol": 1, "exit_code": 0, "cancelled": False,
            "timed_out": False, "output_complete": True, "output_durable": True,
            "log_bytes": {"stdout": {"seen": len(old), "stored": len(old)}, "stderr": {"seen": 0, "stored": 0}},
            "log_errors": {"stdout": None, "stderr": None}, "log_synced": {"stdout": True, "stderr": True},
            "log_truncated": {"stdout": False, "stderr": False}}
        raw = a.canonical(record)
        witness = {**identity, "terminal_publication_protocol": 1, "exit_sha256": a.pin(raw)["sha256"]}
        changed = b"rewritten different stream\n"
        with self.assertRaises(ValueError):
            witnessed_exit(raw, witness, identity, changed, b"")
        record["log_bytes"]["stdout"] = {"seen": len(changed), "stored": len(changed)}
        with self.assertRaises(ValueError):
            witnessed_exit(a.canonical(record), witness, identity, changed, b"")

    def test_real_sealed_directory_refuses_replacement_and_extra_file(self):
        with tempfile.TemporaryDirectory(prefix="loaded-sealed-control-", dir=HERE) as temp:
            root = Path(temp) / "sealed-input"; root.mkdir()
            for name in ("manifest.json", "owner.py", "stdin.base64"):
                (root / name).write_bytes(b"mechanical"); (root / name).chmod(0o400)
            root.chmod(0o500)
            first = t.descriptor(root)
            root.chmod(0o700); (root / "extra").write_bytes(b"no"); root.chmod(0o500)
            with self.assertRaises(ValueError): t.descriptor(root)
            root.chmod(0o700)
            self.assertEqual(stat.S_IMODE(first["st_mode"]), 0o500)

    def test_old_jobs_helper_missing_alias_fails_then_same_bytes_parse_real_file(self):
        original = (HERE / "review-v1/loaded_agent_owner.py").read_text()
        current = (HERE / "loaded_agent_owner.py").read_text()
        def body(source):
            main = next(n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef) and n.name == "main")
            node = next(n for n in main.body if isinstance(n, ast.FunctionDef) and n.name == "jobs")
            return node, ast.get_source_segment(source, node)
        old, old_text = body(original); new, new_text = body(current)
        self.assertEqual(old_text, new_text)
        with tempfile.TemporaryDirectory(prefix="loaded-jobs-control-", dir=HERE) as temp:
            root = Path(temp); (root / "jobs").mkdir(); (root / "jobs/only.json").write_bytes(b'{}')
            globals_ = {"Path": Path, "config": {"state_dir": str(root)}, "installation": "no-run", "target": "no-run",
                "consumer": types.SimpleNamespace(job_query=lambda *args: {"job_id": "only"}),
                "ordinary": lambda path, *args: Path(path).read_bytes(), "pin": a.pin, "require": a.require}
            exec(compile(ast.Module(body=[old], type_ignores=[]), "old-extracted-jobs", "exec"), globals_)
            with self.assertRaisesRegex(NameError, "strict_json"):
                globals_["jobs"]()
            globals_["strict_json"] = owner_module.strict_json
            result = globals_["jobs"]()
            self.assertEqual(list(result), ["only.json"])
            self.assertEqual(result["only.json"]["record"], {})


def main():
    started = time.monotonic_ns()
    suite = unittest.TestSuite([unittest.defaultTestLoader.loadTestsFromTestCase(ArtifactInputControls),
                               unittest.defaultTestLoader.loadTestsFromTestCase(TransportInputControls)])
    names = [test.id() for group in suite for test in group]
    count = suite.countTestCases()
    stream = io.StringIO()
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    raw = stream.getvalue().encode()
    output = HERE / "mechanical-controls-v2"
    output.mkdir(mode=0o700)
    (output / "unittest.log").write_bytes(raw)
    report = {"schema": "hepta.audit.loaded-agent-input-controls.v2", "scope": "MECHANICAL_INPUT_CUSTODY_ONLY",
        "passed": result.wasSuccessful() and result.testsRun == count and not result.skipped,
        "tests": names, "planned": count, "run": result.testsRun, "failures": len(result.failures),
        "errors": len(result.errors), "skipped": len(result.skipped), "elapsed_ns": time.monotonic_ns() - started,
        "actual_Agent_executed": False, "actual_ELF_loaded": False, "native_checker_executed": False,
        "real_parent_or_C2_operation_created": False, "old_NameError_reproduced_and_retained": True,
        "log": a.pin(raw), "source": {p.name: a.pin(p.read_bytes()) for p in sorted(HERE.glob("*.py"))}}
    (output / "REPORT.json").write_bytes(a.canonical(report) + b"\n")
    print(stream.getvalue(), end="")
    print(json.dumps({key: report[key] for key in ("passed", "planned", "run", "failures", "errors", "skipped", "scope")}))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

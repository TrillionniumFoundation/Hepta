"""Matching-cold B3 -> service proof -> current live bytes in one owned child.

This integration observes actual supplied bytes; it does not grant service
evaluation, generation-lease or production execution authority.
"""
from __future__ import annotations

import base64
import ctypes
import _ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from tests import test_hia_agent_selfhost_shared as shared

ROOT = Path(__file__).resolve().parents[1]
COLD = "HEPTA_HIA_SOURCE_BUILD_COLD_REPORT"
DEVELOPMENT = "HEPTA_HIA_SELFHOST_BUILD_DEVELOPMENT_COMPILER"
SCHEMA = "hepta.hia.selfhost-current-compiler-loaded-integration.v1"


def _current_compiler_chain():
    from hepta.hia_native_differential import _pin_native_artifact
    from hepta.hia_proof_contract import SELFHOST_SCALAR_METHOD
    from hepta.hia_safe_core import ARTIFACT_OBLIGATIONS, SELFHOST_SCALAR_ARTIFACT_PROFILE
    from hepta.hia_safe_core_loaded import bind_loaded_selfhost_scalar_artifact
    from hepta.hia_safe_core_selfhost_elf import bind_selfhost_scalar_artifact

    if not os.environ.get(COLD) or os.environ.get(DEVELOPMENT):
        raise AssertionError("matching cold report required; development compiler refused")
    # Local composition reuses setup/cleanup without recollecting 14 old tests.
    class FixtureOwner(unittest.TestCase):
        pass
    owner = FixtureOwner()
    library = descriptor = None
    try:
        shared.AgentSelfhostSharedTests.setUpClass.__func__(FixtureOwner)
        shared.AgentSelfhostSharedTests.setUp(owner)
        owner.assertIsNotNone(owner.fixture.cold_report)
        cold_sha = sha256(owner.fixture.cold_report.read_bytes()).hexdigest()
        compiler_sha = sha256(owner.fixture.compiler.read_bytes()).hexdigest()
        owner.assertEqual(owner.fixture.manifest_value["cold_report_sha256"], cold_sha)
        owner.assertEqual(owner.fixture.manifest_value["compiler_sha256"], compiler_sha)
        backend = owner.session.read_json(owner.session.manifest["profile_manifests"]["backend"])
        owner.assertFalse(backend["evaluation_enabled"])
        owner.assertFalse(backend["adoption_enabled"])
        candidate, admission = shared.AgentSelfhostSharedTests.prepare(owner)
        with patch("hepta.hia_program_native.emit_program_machine", side_effect=AssertionError("Python emitter")), \
                patch("hepta.hia_machine_elf.write_elf_object", side_effect=AssertionError("Python object writer")):
            emitted = owner.session.emit(candidate, receipts=[admission])
        owner.assertEqual(emitted["codegen_backend"], "hia-selfhost")
        built, final_bytes, object_bytes, program = owner.service._build_inputs(
            emitted["build_receipt"], owner.session.context, emitted["native_artifact"])
        producer_receipt = built["native_build"]["producer_receipt"]
        owner.assertEqual(producer_receipt["compiler_cold_report_sha256"], cold_sha)
        owner.assertEqual(producer_receipt["compiler_provenance"]["compiler_sha256"], compiler_sha)
        owner.assertTrue(producer_receipt["claims"]["compiler_executed"])
        owner.assertFalse(producer_receipt["claims"]["python_emitter_used"])
        owner.assertEqual(owner.session.read(built["object_artifact"]), object_bytes)
        owner.assertEqual(owner.session.read(emitted["native_artifact"]), final_bytes)
        proof_arguments = shared.AgentSelfhostSharedTests.proof_arguments(owner, candidate, emitted)
        with patch.object(owner.producer, "build", side_effect=AssertionError("proof called compiler")), \
                patch.object(owner.producer.linker, "link", side_effect=AssertionError("proof called linker")), \
                patch.object(owner.service, "_compile", side_effect=AssertionError("proof reemitted")):
            proof = owner.client.result("hia_verify", proof_arguments)
        check = proof["checks"][0]
        owner.assertEqual(check["status"], "proved")
        owner.assertEqual(check["checker"]["method"], SELFHOST_SCALAR_METHOD)
        owner.assertFalse(check["execution_authority_granted"])
        evidence = owner.session.read_json(check["evidence_artifact"])
        validation = evidence["validation"]
        owner.assertEqual(validation["profile"], SELFHOST_SCALAR_ARTIFACT_PROFILE)
        owner.assertEqual([(r["name"], r["result"]) for r in validation["obligations"]], list(ARTIFACT_OBLIGATIONS))
        owner.assertEqual(validation["subject"]["object_sha256"], sha256(object_bytes).hexdigest())
        owner.assertEqual(validation["subject"]["final_image_sha256"], sha256(final_bytes).hexdigest())
        owner.assertFalse(validation["checker"]["producer_reemission_used"])
        binding_ref, association = owner.service._retained_selfhost_proof_binding(
            proof["verification_receipt"], owner.session.context, candidate)
        material = association["material"]
        owner.assertEqual(material["image_binding"], validation["image_binding"])
        owner.assertFalse(material["execution_authority_granted"])
        queries = []
        owner.assertEqual(len(evidence["queries"]), 5)
        for query, obligation in zip(evidence["queries"], validation["obligations"]):
            data = owner.session.read(query["artifact"])
            owner.assertEqual(sha256(data).hexdigest(), query["sha256"])
            owner.assertEqual(query["sha256"], obligation["query_sha256"])
            queries.append({**query, "bytes_base64": base64.b64encode(data).decode("ascii")})

        export = program.as_dict()["functions"][0]["name"]
        owner.assertEqual(export, "transform")
        # Exact no-init ELF and fresh proof agree before dlopen. The observer
        # does not perform or confer the separate semantic check itself.
        owner.assertEqual(bind_selfhost_scalar_artifact(object_bytes, final_bytes, export)["binding"],
                          validation["image_binding"])
        path = owner.root / "observed-current-compiler.so"
        path.write_bytes(final_bytes)
        pinned, _, descriptor = _pin_native_artifact(path)
        owner.assertEqual(pinned, final_bytes)
        library = ctypes.CDLL("/proc/self/fd/" + str(descriptor), mode=os.RTLD_LOCAL | os.RTLD_NOW)
        function = getattr(library, export)
        function.argtypes, function.restype = [ctypes.c_uint8], ctypes.c_uint8
        before = bind_loaded_selfhost_scalar_artifact(object_bytes, final_bytes, export, descriptor, function)
        owner.assertEqual(before["image_binding"], validation["image_binding"])
        owner.assertEqual(before["entry_file_offset"], material["expected_symbol_file_offsets"][export])
        owner.assertTrue(before["exact_live_executable_bytes_observed"])
        owner.assertFalse(before["execution_authority_granted"])
        observations = []
        for value in range(256):
            returned = function(value)
            owner.assertEqual(returned, (value + 7) & 255)
            observations.append({"input": value, "returned": returned})
        after = bind_loaded_selfhost_scalar_artifact(object_bytes, final_bytes, export, descriptor, function)
        owner.assertEqual(after, before)
        owner.assertEqual(owner.service.store.db.execute("SELECT COUNT(*) FROM slots").fetchone()[0], 0)
        owner.assertEqual(owner.service.store.db.execute("SELECT COUNT(*) FROM leases").fetchone()[0], 0)
        report = {"schema": SCHEMA, "cold_report_sha256": cold_sha, "compiler_b3_sha256": compiler_sha,
            "compiler_manifest": owner.fixture.manifest_value, "build_receipt": built,
            "candidate": candidate, "verification_receipt": proof["verification_receipt"],
            "proof_evidence": evidence, "queries": queries, "proof_binding_artifact": binding_ref,
            "proof_association": association, "core_bytes_base64": base64.b64encode(program.canonical_bytes).decode("ascii"),
            "object_bytes_base64": base64.b64encode(object_bytes).decode("ascii"),
            "final_bytes_base64": base64.b64encode(final_bytes).decode("ascii"),
            "loaded_before": before, "loaded_after": after, "observations": observations,
            "native_calls": len(observations), "service_lifecycle_used": False,
            "execution_authority_granted": False, "scope": "one matching-cold compiler candidate; sequential owned child"}
    finally:
        try:
            if library is not None:
                _ctypes.dlclose(library._handle)
        finally:
            try:
                if descriptor is not None:
                    os.close(descriptor)
            finally:
                clean = owner.doCleanups()
                FixtureOwner.doClassCleanups()
                fixture_errors = getattr(getattr(FixtureOwner, "fixture", None), "tearDown_exceptions", ())
                if not clean or FixtureOwner.tearDown_exceptions or fixture_errors:
                    raise AssertionError("the owned shared fixture did not clean up")
    report["resources_closed"] = True
    return report


class AgentSelfhostLoadedIntegrationTests(unittest.TestCase):
    def test_matching_cold_compiler_proof_and_live_bytes_precede_original_u8_calls(self):
        self.assertTrue(os.environ.get(COLD), "matching cold report is mandatory for this integration")
        self.assertFalse(os.environ.get(DEVELOPMENT), "development compiler cannot qualify this chain")
        with tempfile.TemporaryDirectory(prefix="hia-current-selfhost-loaded-") as temporary:
            env = {name: value for name, value in os.environ.items() if not name.startswith("HEPTA_")}
            env.update({COLD: os.environ[COLD], "TMPDIR": temporary, "PYTHONDONTWRITEBYTECODE": "1"})
            script = ("import sys,json; sys.path.insert(0,sys.argv[1]); "
                      "from tests.test_hia_agent_selfhost_loaded import _current_compiler_chain; "
                      "print(json.dumps(_current_compiler_chain(),sort_keys=True))")
            result = subprocess.run([sys.executable, "-I", "-B", "-c", script, str(ROOT)], cwd=ROOT,
                                    env=env, capture_output=True, timeout=120)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual(result.stderr, b"")
            report = json.loads(result.stdout)
            self.assertEqual(report["schema"], SCHEMA)
            self.assertEqual(report["cold_report_sha256"], sha256(Path(os.environ[COLD]).read_bytes()).hexdigest())
            self.assertEqual(report["native_calls"], 256)
            self.assertEqual(report["observations"], [{"input": value, "returned": (value + 7) & 255}
                                                     for value in range(256)])
            self.assertEqual(report["loaded_before"], report["loaded_after"])
            self.assertEqual(report["loaded_before"]["image_binding"], report["proof_evidence"]["validation"]["image_binding"])
            self.assertTrue(report["resources_closed"])
            self.assertFalse(report["service_lifecycle_used"])
            self.assertFalse(report["execution_authority_granted"])
            # Preserve actual object/final/query/proof/observation bytes in the
            # original gate stdout, despite the fixture's normal temp cleanup.
            sys.stdout.buffer.write(result.stdout)
            sys.stdout.buffer.flush()


if __name__ == "__main__":
    unittest.main()

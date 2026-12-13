"""Real reference-Worker business behind the actual native MCP preparation.

The native HIA compiler emits an actual object and the configured Python
reference Worker owns its lifecycle. These tests deliberately do not assert
native Worker qualification or leaf delivery support.
"""
from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from hepta.hia_agent_contract import installation_manifest
from hepta.hia_agent_store import wire
from hepta.hia_compiler_producer import compiler_producer_scope
from tests import test_hia_mcp_selfhost_native as native
from tests.test_hia_mcp_selfhost_profile import (
    MANIFEST, PIN, DELIVERY, EXECUTION, SHARED, SHARED_EXECUTION, canonical,
)
from tools import generate_hia_mcp_service_config as config
from tools.hia_agent_native_qualification import Session, ToolClient, add_program, exhaustive_u8_workload

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(os.environ.get("HIA_TEST_MCP_SELFHOST_NATIVE"), "requires fresh source-bound native MCP components")
class McpSelfhostReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        native.McpSelfhostNativeTests.setUpClass.__func__(cls)
        from tests.test_hia_program_selfhost import SelfhostBuildNativeTests
        class CompilerFixture(SelfhostBuildNativeTests):
            pass
        compiler = cls.directory / "compiler/B3.image.bin"
        keys = ("HEPTA_HIA_SOURCE_BUILD_COLD_REPORT", "HEPTA_HIA_SELFHOST_BUILD_DEVELOPMENT_COMPILER")
        old = {key: os.environ.pop(key, None) for key in keys}
        try:
            os.environ[keys[1]] = str(compiler)
            CompilerFixture.setUpClass()
        finally:
            for key in keys:
                os.environ.pop(key, None)
                if old[key] is not None:
                    os.environ[key] = old[key]
        cls.addClassCleanup(CompilerFixture.doClassCleanups)
        cls.compiler_fixture = CompilerFixture
        cls.compiler_manifest = CompilerFixture.folder / "compiler-manifest.json"
        cls.compiler_manifest.write_bytes(wire(CompilerFixture.manifest_value) + b"\n")
        cls.compiler_pin = sha256(cls.compiler_manifest.read_bytes()).hexdigest()

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="hia-mcp-reference-business-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.observed = []
        self.selected = None

    def configuration(self, *, delivery=None, execution=None, state=None):
        with compiler_producer_scope(self.compiler_manifest, self.compiler_pin,
                                     delivery_profile=delivery, execution_profile=execution):
            identity = installation_manifest()
        selected = {MANIFEST: str(self.compiler_manifest), PIN: self.compiler_pin}
        if delivery:
            selected[DELIVERY] = delivery
        if execution:
            selected[EXECUTION] = execution
        profile = dict(selected, host="worker", python_executable=sys.executable,
                       working_directory=str(ROOT), state_root=str(state or self.root / "state"),
                       artifact_roots=[], timeout_seconds=120, memory_max_bytes=1073741824,
                       **{key: identity[key] for key in ("worker_sha256", "backend_sha256", "catalog_sha256")})
        host = dict(ssh_target="local-component-boundary", remote_state_dir=str(self.root / "jobs"),
                    platform="linux", execution_mode="operator", allow_execute=True, allow_write=True,
                    allow_job_network=True, allowed_read_path_prefixes=["/"],
                    allowed_write_path_prefixes=[str(self.root)], native_jobs=None)
        value = {"configuration": {"hosts": {"worker": host}, "hia_worker": profile},
                 "catalog_sha256": identity["catalog_sha256"], "default_state_dir": str(self.root / "mcp-private")}
        count, raw = self.images["configuration"].bytes_call(canonical(value), config.OUTPUT_BYTES, config.WORKSPACE_BYTES)
        self.assertLessEqual(count, config.OUTPUT_BYTES)
        return json.loads(raw)

    def launch(self, prepared):
        binding = json.loads(prepared["binding"])
        environment = {key: value for key, value in os.environ.items()
                       if not key.startswith("HEPTA_") and key != "PYTHONPATH"}
        environment.update(binding["env"])
        return subprocess.run([binding["executable"], *binding["args"]],
                              input=binding["stdin"].encode(), cwd=binding["cwd"],
                              env=environment, capture_output=True, timeout=120)

    def call(self, tool, arguments):
        prepared = native.prepare(self.images, self.worker, self.selected, tool, arguments)
        run = self.launch(prepared)
        self.assertEqual((run.returncode, run.stderr), (0, b""))
        packet = b'{"expected":' + prepared["expected"] + b',"exit_code":0,"report":' + run.stdout + b'}'
        count, raw = self.images["report"].bytes_call(packet, (8 << 20) + 32,
                                                    64 + 262144 * 72 + (8 << 20))
        self.assertLess(count, 0xfffffff0, (tool, run.stdout[:300]))
        response = json.loads(raw)
        self.observed.append((tool, prepared, run.stdout))
        return response

    def test_actual_discovery_changes_with_object_shared_and_execution_selections(self):
        backends = []
        for delivery, execution in ((None, None), (SHARED, None), (SHARED, SHARED_EXECUTION)):
            self.selected = self.configuration(delivery=delivery, execution=execution,
                                               state=self.root / ("state-" + str(len(backends))))
            session = Session(ToolClient(self.call), prefix="selected-producer")
            backend = session.read_json(session.manifest["profile_manifests"]["backend"])
            producer = backend["producer"]
            self.assertEqual(producer["compiler_manifest_sha256"], self.compiler_pin)
            self.assertEqual(producer["compiler_executable_sha256"],
                             self.compiler_fixture.manifest_value["executable_sha256"])
            self.assertEqual(producer.get("delivery_profile"), delivery)
            self.assertEqual(producer.get("execution_profile"), execution)
            self.assertEqual(backend["output_kinds"], ["shared" if delivery else "object"])
            if delivery:
                self.assertEqual(backend["evaluate_supported"], execution is not None)
            else:
                self.assertNotIn("evaluate_supported", backend)
            self.assertFalse(producer["whole_worker_self_hosted"])
            backends.append(session.manifest["installation"]["backend_sha256"])
        self.assertEqual(len(set(backends)), 3)

    def test_actual_object_emission_and_replay_use_the_pinned_native_compiler(self):
        self.selected = self.configuration()
        client = ToolClient(self.call)
        session = Session(client, prefix="selfhost-object-through-native-owner")
        session.freeze(exhaustive_u8_workload())
        program = add_program()
        program["schema"] = "hepta.hia.program.v8"
        candidate = session.import_program(program)
        verified = session.verify(candidate)
        args = session.arguments(candidate=candidate, backend_profile=session.backend, output_kind="object",
            codegen={"kind": "canonical", "lowering_profile": session.profiles["lowering"]},
            verification_receipts=[verified["verification_receipt"]])
        first = client.call("hia_emit", args)
        second = client.call("hia_emit", args)
        self.assertEqual(first, second)
        emitted = first["result"]
        self.assertEqual(emitted["codegen_backend"], "hia-selfhost")
        self.assertFalse(emitted["linker_used"])
        receipt = session.read_json(emitted["build_receipt"])
        product = session.read(emitted["native_artifact"])
        producer = receipt["native_build"]["producer_receipt"]
        self.assertEqual(producer["artifact_sha256"], sha256(product).hexdigest())
        self.assertEqual(producer["capture"]["execution"], "sealed-memfd-exec")
        self.assertEqual(producer["capture"]["returncode"], 0)
        self.assertFalse(producer["claims"]["python_emitter_used"])
        self.assertFalse(producer["claims"]["external_linker_used"])
        self.assertFalse(producer["claims"]["whole_native_delivery_qualified"])
        obj = self.root / "product.o"
        obj.write_bytes(product)
        caller = self.root / "caller.c"
        caller.write_text("#include <stdint.h>\nextern uint8_t transform(uint8_t);\n"
                          "int main(void){for(unsigned x=0;x<256;++x)"
                          "if(transform((uint8_t)x)!=(uint8_t)(x+7))return 1;return 0;}\n")
        executable = self.root / "observed-object"
        built = subprocess.run(["cc", "-std=c11", "-Werror", str(caller), str(obj),
            "-Wl,-z,defs,-z,noexecstack", "-o", str(executable)], capture_output=True, timeout=20)
        self.assertEqual(built.returncode, 0, built.stderr)
        observed = subprocess.run([str(executable)], capture_output=True, timeout=5)
        self.assertEqual((observed.returncode, observed.stdout, observed.stderr), (0, b"", b""))
        emits = [value for tool, value, _ in self.observed if tool == "hia_emit"]
        self.assertEqual(len(emits), 2)
        self.assertEqual(emits[0], emits[1])

    def test_a_well_formed_wrong_manifest_hash_reaches_the_worker_and_refuses_before_state(self):
        self.selected = self.configuration()
        self.selected["profile"][PIN] = "0" * 64 if self.compiler_pin != "0" * 64 else "1" * 64
        prepared = native.prepare(self.images, self.worker, self.selected, "hia_describe", {"section": "manifest"})
        run = self.launch(prepared)
        self.assertEqual((run.returncode, run.stdout), (2, b""))
        self.assertIn(b"E_HIA_SELFHOST_PIN", run.stderr)
        self.assertFalse((self.root / "state").exists())


if __name__ == "__main__":
    unittest.main()

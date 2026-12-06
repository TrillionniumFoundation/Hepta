"""The published workspace entry emits admitted Core for the existing Agent.

Native component controls do not qualify a complete installed release. The
same generated entry recipe below is used by the ordinary protocol-03 owner;
the full installed MCP campaign retains its separate source/custody gates.
"""
from contextlib import ExitStack
import ctypes
from hashlib import sha256
import json
import shutil
import struct
import subprocess
import unittest
from unittest.mock import patch

from tests import test_hia_core_workspace_pipeline as pipeline
from tests.hia_worker_release_alias_controls import (
    ARGS, HANDLE, PAYLOAD, RETAINED, fixture, put, registry, vm, word,
)
from tests.test_hia_agent_workspace_import import workspace
from tools.generate_hia_core_workspace_pipeline import BUNDLE_LIMIT
from tools.generate_hia_worker_install_recipes import WorkerRecipe, recipes
from tools.generate_hia_worker_install_workspace import (
    DESCRIPTOR, SOURCES, WORKSPACE_ALIASES, publish_workspace,
)
from tools.hia_worker_protocols import recipe_path


def workspace_alias_fixture():
    state = fixture()
    raw = b"hia-workspace-compile\0hia-workspace-compile"
    state[PAYLOAD:PAYLOAD + len(raw)] = raw
    put(state, 1500080, len(raw))
    put(state, 1500088, PAYLOAD + len(raw))
    put(state, HANDLE, 105)
    put(state, HANDLE + 16, 1549608)
    registry(state, (*RETAINED, ("hia-workspace-compile", 105, 1549608)))
    return state


class WorkspacePublicationTests(unittest.TestCase):
    def test_same_release_member_has_an_explicit_digest_bound_installed_name(self):
        self.assertEqual(WORKSPACE_ALIASES,
            (("hia-workspace-compile", "hia-workspace-compile", 0o500),))
        recipe = WorkerRecipe()
        publish_workspace(recipe)
        self.assertEqual(recipe.published, ["hia-workspace-compile", DESCRIPTOR])
        aliases = [node for node in recipe.nodes if node[0] == 23]
        self.assertEqual(len(aliases), 1)
        operation, identity, arguments, payload = aliases[0]
        self.assertEqual((operation, identity, arguments[1], payload),
            (23, 0, 0o500, b"hia-workspace-compile\0hia-workspace-compile"))
        self.assertGreater(arguments[2], 0)
        self.assertEqual(set(recipe.source_views), set(SOURCES))
        self.assertIn(("source_worker_install_identity.hepta", "source_build_packer.hepta"), recipe.kits)
        for number in ("01", "02"):
            with self.assertRaises(ValueError):
                publish_workspace(WorkerRecipe(number))
        entry = recipes()["entry"]
        self.assertEqual(entry.binary(), (pipeline.ROOT / recipe_path("03", "entry")).read_bytes())
        self.assertEqual(entry.published[-2:], ["hia-workspace-compile", DESCRIPTOR])

    def test_independent_VM_alias_policy_retains_original_registry_and_refuses_wrong_custody(self):
        state = workspace_alias_fixture()
        code, output, after = vm("worker_release_alias", state)
        self.assertEqual((code, output), (1, bytes(128)))
        self.assertEqual(after[1600000:1600000 + 5 * 160], state[1600000:1600000 + 5 * 160])
        self.assertEqual(after[1820400:1820422], b"hia-workspace-compile\0")
        logical = b"@mcp-file/hia-workspace-compile"
        self.assertEqual(after[1821000:1821000 + len(logical)], logical)
        self.assertEqual((word(after, 1500072), word(after, 1500080)), (1821000, len(logical)))
        for label, change in (
            ("writable", lambda s: put(s, ARGS + 8, 0o700)),
            ("missing_digest", lambda s: put(s, ARGS + 16, 0)),
            ("partial_product", lambda s: put(s, HANDLE + 16, 1549607)),
            ("missing_retained", lambda s: registry(s, RETAINED)),
            ("duplicate", lambda s: registry(s, (*RETAINED,
                ("hia-workspace-compile", 105, 1549608),
                ("@mcp-file/hia-workspace-compile", 106, 1549608)))),
        ):
            rejected = workspace_alias_fixture()
            change(rejected)
            with self.subTest(case=label):
                self.assertEqual(vm("worker_release_alias", rejected), (0, bytes(128), bytes(rejected)))


class WorkspaceCoreOutputTests(unittest.TestCase):
    # Retain the original independent VM-before-native controls, original
    # compiler generations and every capacity. No host encoder substitutes
    # for a failed native stage.
    call = staticmethod(pipeline.CoreWorkspacePipelineNativeTests.call)
    native_limits = staticmethod(pipeline.CoreWorkspacePipelineNativeTests.native_limits)
    run_cli = pipeline.CoreWorkspacePipelineNativeTests.run_cli

    @classmethod
    def setUpClass(cls):
        pipeline.CoreWorkspacePipelineNativeTests.setUpClass.__func__(cls)

    @classmethod
    def tearDownClass(cls):
        pipeline.CoreWorkspacePipelineNativeTests.tearDownClass.__func__(cls)

    def test_actual_native_installer_dag_matches_complete_independent_VM_states(self):
        from hepta.hia_json_preflight_native import NativeHiaJsonImage
        from tools.qualify_hia_selfhost import compile_stage
        compiler = self.cold_inputs.compiler if self.cold_inputs else self.folder / "B2.image.bin"
        path, _ = compile_stage(self.folder, "workspace-install-dag", compiler,
            (pipeline.ROOT / "examples/hia_bootstrap/worker_install_dag.hepta").read_bytes())
        raw = path.read_bytes()
        native = NativeHiaJsonImage(raw, sha256(raw).hexdigest())
        try:
            for offset, value in ((None, None), (ARGS + 8, 0o700), (ARGS + 16, 0),
                (HANDLE + 8, 1), (HANDLE + 16, 1549607)):
                state = workspace_alias_fixture()
                if offset is not None:
                    put(state, offset, value)
                expected = vm("stage", state)
                request = ctypes.create_string_buffer(128)
                answer = ctypes.create_string_buffer(128)
                scratch = ctypes.create_string_buffer(bytes(state), len(state))
                code = native._entry(request, 128, answer, 128, scratch, len(state))
                with self.subTest(changed_offset=offset):
                    self.assertEqual((code, answer.raw, scratch.raw), expected)
                    self.assertEqual(request.raw, bytes(128))
                    self.assertEqual((code, word(answer.raw, 0)), (1, 319 if offset is None else 60))
        finally:
            native._mapping.close()

    def test_complete_three_module_business_and_agent_core_without_host_pipeline(self):
        documents = [pipeline.sha256_project(word_memory=word)[0] for word in (False, True)]
        for optimized in (False, True):
            project = workspace(optimized=optimized)
            for module in project["modules"]:
                module["core"]["schema"] = "hepta.hia.program.v8"
            documents.append(project)
        wires = [json.dumps(item, separators=(",", ":")).encode() for item in documents]
        expected = [self.workspace.run(raw) for raw in wires]
        tracer = shutil.which("strace")
        self.assertIsNotNone(tracer)
        rows = []
        with ExitStack() as stack:
            for name in ("json.loads", "hepta.hia_core_workspace_json_native.link_workspace",
                "hepta.hia_core_module_graph_native.link_workspace",
                "hepta.hia_core_module_graph_native.encode_workspace",
                "hepta.hia_agent_assembly.render_assembly", "hepta.hia_program.verify_program",
                "hepta.hia_program_native.emit_program_machine"):
                stack.enter_context(patch(name, side_effect=AssertionError("host pipeline entered: " + name)))
            for index, (wire, wanted) in enumerate(zip(wires, expected)):
                trace = self.folder / ("core-json-" + str(index) + ".trace")
                result = subprocess.run([tracer, "-f", "-e", "trace=execve,openat,clone,fork,vfork",
                    "-o", str(trace), str(self.executable), "--core-json"], input=wire,
                    capture_output=True, env={"PATH": ""}, cwd=self.folder, timeout=20,
                    preexec_fn=self.native_limits)
                self.assertEqual((result.returncode, result.stdout, result.stderr), (0, wanted, b""))
                text = trace.read_text()
                self.assertEqual(text.count("execve("), 1)
                for forbidden in ("openat(", "clone(", "fork(", "vfork("):
                    self.assertNotIn(forbidden, text)
                # Default object output remains a native compiler path with
                # exactly the same admitted input, including shipping SHA.
                obj = self.run_cli(wire)
                self.assertEqual((obj.returncode, obj.stderr), (0, b""))
                self.assertEqual(obj.stdout[:4], b"\x7fELF")
                self.assertEqual(struct.unpack_from("<HH", obj.stdout, 16), (1, 62))
                (self.folder / ("linked-" + str(index) + ".core.json")).write_bytes(wanted)
                rows.append({"workspace_sha256": sha256(wire).hexdigest(),
                    "core_sha256": sha256(wanted).hexdigest(), "object_sha256": sha256(obj.stdout).hexdigest(),
                    "one_exec_no_file_open_or_child": True, "host_pipeline_disabled": True})
        (self.folder / "core-json-component-controls.json").write_text(json.dumps({
            "cases": rows, "whole_installed_release_qualified": False}, indent=2) + "\n")

    def test_core_json_never_bypasses_admission_and_only_exact_argv_is_admitted(self):
        raw = json.dumps(pipeline.executable_project(1)).encode()
        for arguments in (("",), ("-",), ("--core",), ("--core-jsonx",), ("--core-json", "extra")):
            with self.subTest(arguments=arguments):
                result = self.run_cli(raw, *arguments)
                self.assertEqual((result.returncode, result.stdout, result.stderr), (64, b"", b""))
        for status, expected in ((0xfffffff8, 2), (0xfffffffe, 3), (0xfffffffd, 2)):
            admission = b"\xb8" + struct.pack("<I", status) + b"\xc3"
            parts = (self.parts[0], admission, *self.parts[2:])
            size, packed = self.call(self.packer, pipeline.frame(*parts), BUNDLE_LIMIT, 0)
            self.assertEqual(size, len(packed))
            path = self.folder / ("core-json-admission-refusal-" + str(status))
            path.write_bytes(packed)
            path.chmod(0o700)
            result = subprocess.run([str(path), "--core-json"], input=raw, capture_output=True,
                env={"PATH": ""}, timeout=20, preexec_fn=self.native_limits)
            self.assertEqual((result.returncode, result.stdout, result.stderr), (expected, b"", b""))
        invalid = pipeline.executable_project(1)
        invalid["modules"][1]["core"]["functions"][0]["blocks"][0]["ops"][0]["attrs"]["value"] = -1
        invalid_raw = json.dumps(invalid).encode()
        self.assertTrue(self.workspace.run(invalid_raw))  # raw linking is insufficient
        result = self.run_cli(invalid_raw, "--core-json")
        self.assertEqual((result.returncode, result.stdout, result.stderr), (2, b"", b""))


if __name__ == "__main__":
    unittest.main()

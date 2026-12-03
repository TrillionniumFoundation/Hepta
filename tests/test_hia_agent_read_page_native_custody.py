"""Read-page/MCP authoring custody controls; fixture images are never executed.

Only cold admission and the native packing call are substituted. The original
physical generation/index reader and complete Git source custody are exercised.
Successful controls are not native compilation or release qualification.
"""
from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from tools import build_hia_agent_read_page as builder
from tools import build_hia_json_preflight as shared
from tools.hia_cold_compiler import ColdBuildInputs, NATIVE_CUSTODY_INPUTS
from tools.hia_native_cold_admission import SCHEMA
from tools.hia_native_worker_source_authority import SOURCE_SUFFIXES

ROOT = Path(__file__).resolve().parents[1]


class AgentReadPageNativeCustodyTests(unittest.TestCase):
    KINDS = ("mcp-request", "mcp-reply", "mcp-terminal", "mcp-negotiation",
             "mcp-connection", "mcp-catalog", "mcp-uri", "read-page")

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="hia-read-page-custody-")
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve()
        self.root = self.base / "authoring"
        self.root.mkdir()
        names = {builder.DRIVER, builder.STDIO_PACKER, *NATIVE_CUSTODY_INPUTS}
        names.update("examples/hia_bootstrap/" + builder.VARIANTS[kind][0] + ".hepta"
                     for kind in self.KINDS)
        self.raw = {}
        for name in names:
            raw = ((ROOT / name).read_bytes() if name.endswith(".py")
                   else ("unexecuted source custody fixture: " + name).encode())
            self.raw[name] = raw
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(0o644)
        self.git("init", "-q")
        self.git("add", ".")
        self.git("-c", "user.name=Control", "-c", "user.email=control@example.invalid",
                 "commit", "-qm", "Unexecuted native authoring custody fixture")
        self.head = self.git("rev-parse", "HEAD").strip()
        self.sources = {name: sha256(raw).hexdigest() for name, raw in self.raw.items()
                        if Path(name).suffix in SOURCE_SUFFIXES}
        self.compiler_bytes = b"unexecuted compiler custody fixture"
        self.generations = tuple(self.base / (name + ".flat") for name in ("B1", "B2", "B3"))
        for path in self.generations:
            path.write_bytes(self.compiler_bytes)
            path.chmod(0o600)
        self.compiler = self.generations[-1]
        self.cold = self.base / "cold.json"
        self.index = self.cold.with_suffix(".generations.json")
        self.report = {"schema": SCHEMA, "source_manifest": self.sources,
                       "generation_sha256": [sha256(self.compiler_bytes).hexdigest()] * 3}
        self.write_cold()
        self.calls = []
        self.mutation = None
        self.counter = 0

    def git(self, *args, cwd=None):
        return subprocess.check_output(
            ["git", *args], cwd=self.root if cwd is None else cwd, text=True,
            stderr=subprocess.STDOUT)

    def write_cold(self):
        self.cold.write_text(json.dumps(self.report))
        self.cold.chmod(0o600)
        rows = [{"name": name, "produced_image": str(path),
                 "produced_bytes": len(self.compiler_bytes),
                 "produced_sha256": sha256(self.compiler_bytes).hexdigest()}
                for name, path in zip(("B1", "B2", "B3"), self.generations)]
        self.index.write_text(json.dumps({
            "schema": "hepta.hia.native-cold-generation-index.v1",
            "source_head": self.head, "location_index_only": True,
            "hosted_qualification_claimed": False, "generations": rows,
            "native_report": {"path": str(self.cold), "bytes": self.cold.stat().st_size,
                              "sha256": sha256(self.cold.read_bytes()).hexdigest()},
        }))
        self.index.chmod(0o600)

    def invoke(self, kind="mcp-request", *, legacy=False, compiler=None, root=None,
               omitted_legacy_driver=False):
        self.counter += 1
        directory = self.base / ("images-" + str(self.counter))
        directory.mkdir()
        symbol, schema = builder.VARIANTS[kind]
        source = "examples/hia_bootstrap/" + symbol + ".hepta"
        image = directory / "input-image.bin"
        image.write_bytes(b"unexecuted native image custody fixture")
        manifest = directory / "manifest.json"
        manifest.write_text(json.dumps({
            "schema": schema, "source_sha256": sha256(self.raw[source]).hexdigest(),
            "compiler_sha256": sha256(self.compiler_bytes).hexdigest(),
            "image_path": image.name, "image_sha256": sha256(image.read_bytes()).hexdigest(),
        }))
        cold = self.cold
        admitted = self.sources
        if legacy:
            admitted = {name: sha256(raw).hexdigest() for name, raw in self.raw.items()}
            if omitted_legacy_driver:
                del admitted[builder.DRIVER]
            cold = self.base / ("legacy-" + str(self.counter) + ".json")
            cold.write_text(json.dumps({"schema": "hepta.hia.selfhost-cold-replay.v1",
                                        "source_manifest": admitted}))
        output = self.base / ("output-" + str(self.counter))
        self.last_output = output

        def packing(output, selected_compiler, sources, mode, selected_image, pins):
            self.calls.append((mode, sources, selected_image))
            if self.mutation is not None:
                self.mutation()
            return b"unexecuted executable custody fixture", {
                "custody_control": True, "native_execution": False}

        with ExitStack() as stack:
            stack.enter_context(patch.object(builder, "ROOT", self.root if root is None else root))
            stack.enter_context(patch.object(builder, "admit_cold_build", return_value=admitted))
            stack.enter_context(patch.object(shared, "admit_cold_build", return_value=admitted))
            stack.enter_context(patch.object(builder, "current_sources", return_value=admitted))
            stack.enter_context(patch.object(builder, "pack_stdio", side_effect=packing))
            target = builder.build(output, compiler or self.compiler, cold, manifest, kind=kind)
        return target, json.loads((output / "build.json").read_bytes())

    def test_all_eight_native_routes_bind_the_full_original_inputs_and_physical_campaign(self):
        for kind in self.KINDS:
            with self.subTest(kind=kind):
                target, report = self.invoke(kind)
                custody = report["component_input_custody"]
                symbol = builder.VARIANTS[kind][0]
                native = {"examples/hia_bootstrap/" + symbol + ".hepta", builder.STDIO_PACKER}
                host = {builder.DRIVER, *NATIVE_CUSTODY_INPUTS}
                self.assertEqual(set(custody["native_inputs"]), native)
                self.assertEqual(set(custody["host_authoring_inputs"]), host)
                self.assertEqual(custody["source_head"], self.head)
                self.assertEqual(custody["source_tree"], self.git("rev-parse", "HEAD^{tree}").strip())
                self.assertFalse(custody["host_authoring_is_native_qualified"])
                self.assertFalse(report["host_authoring_is_native_qualified"])
                self.assertFalse(report["whole_native_delivery_qualified"])
                self.assertEqual(report["source_manifest"], self.sources)
                self.assertNotIn(builder.DRIVER, report["source_manifest"])
                self.assertEqual(report["source_sha256"][builder.DRIVER],
                                 sha256(self.raw[builder.DRIVER]).hexdigest())
                for path in (self.cold, self.index, *self.generations):
                    self.assertEqual(report["physical_input_modes"][str(path)], 0o600)
                self.assertEqual(target.read_bytes(), b"unexecuted executable custody fixture")
                self.assertEqual(target.stat().st_mode & 0o777, 0o500)
        self.assertEqual(len(self.calls), len(self.KINDS))

    def test_hosted_domain_keeps_its_original_complete_source_requirement_and_receipt(self):
        target, report = self.invoke(legacy=True)
        original_fields = {"schema", "source_sha256", "binding", "executable_sha256",
                           "native_packing"}
        self.assertEqual(set(report), original_fields)
        self.assertIn(builder.DRIVER, report["source_sha256"])
        self.assertEqual(report["executable_sha256"], sha256(target.read_bytes()).hexdigest())
        self.assertEqual((target.parent / "build.json").read_bytes(),
                         (json.dumps(report, indent=2) + "\n").encode())
        with self.assertRaisesRegex(ValueError, "agent-mcp-request build needs matching cold sources"):
            self.invoke(legacy=True, omitted_legacy_driver=True)
        self.assertFalse(self.last_output.exists())
        self.assertEqual(len(self.calls), 1)

    def test_native_implementation_omission_is_not_reclassified_as_host_authoring(self):
        del self.sources[builder.STDIO_PACKER]
        self.write_cold()
        with self.assertRaisesRegex(ValueError, "native implementation source is absent"):
            self.invoke()
        self.assertFalse(self.last_output.exists())
        self.assertEqual(self.calls, [])

    def test_each_physical_generation_and_index_binding_is_required_before_build(self):
        paths = (*self.generations, self.index, self.cold)
        originals = {path: path.read_bytes() for path in paths}
        for path in paths:
            for original, raw in originals.items():
                original.write_bytes(raw)
            path.write_bytes(originals[path] + b" changed")
            with self.subTest(path=path.name), self.assertRaises(ValueError):
                self.invoke()
            self.assertFalse(self.last_output.exists())
        self.assertEqual(self.calls, [])

    def test_identical_compiler_bytes_at_another_path_do_not_replace_physical_B3(self):
        alias = self.base / "other-compiler.flat"
        alias.write_bytes(self.compiler_bytes)
        with self.assertRaisesRegex(ValueError, "physical native cold campaign"):
            self.invoke(compiler=alias)
        self.assertFalse(self.last_output.exists())
        self.assertEqual(self.calls, [])

    def test_same_tree_with_a_different_commit_is_not_the_same_cold_campaign(self):
        tree = self.git("rev-parse", "HEAD^{tree}")
        self.git("-c", "user.name=Control", "-c", "user.email=control@example.invalid",
                 "commit", "--allow-empty", "-qm", "Distinct authoring identity")
        self.assertEqual(self.git("rev-parse", "HEAD^{tree}"), tree)
        self.assertNotEqual(self.git("rev-parse", "HEAD").strip(), self.head)
        with self.assertRaisesRegex(ValueError, "commit differs"):
            self.invoke()
        self.assertFalse(self.last_output.exists())
        self.assertEqual(self.calls, [])

    def test_a_nested_copy_cannot_impersonate_the_authoring_worktree_root(self):
        other = self.root / "nested"
        for name, raw in self.raw.items():
            path = other / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(0o644)
        with self.assertRaisesRegex(ValueError, "not the Git worktree root"):
            self.invoke(root=other)
        self.assertFalse(self.last_output.exists())
        self.assertEqual(self.calls, [])

    def test_changed_or_untracked_host_source_is_refused_before_output_creation(self):
        driver = self.root / builder.DRIVER
        driver.write_bytes(self.raw[builder.DRIVER] + b"\n")
        with self.assertRaises(ValueError):
            self.invoke()
        self.assertFalse(self.last_output.exists())
        driver.write_bytes(self.raw[builder.DRIVER])
        self.git("rm", "--cached", "--", builder.DRIVER)
        with self.assertRaises(ValueError):
            self.invoke()
        self.assertFalse(self.last_output.exists())
        self.assertEqual(self.calls, [])

    def test_source_bytes_and_source_modes_are_reread_after_native_packing(self):
        driver = self.root / builder.DRIVER
        for mutation in (
                lambda: driver.write_bytes(self.raw[builder.DRIVER] + b"\n"),
                lambda: driver.chmod(0o600)):
            driver.write_bytes(self.raw[builder.DRIVER])
            driver.chmod(0o644)
            self.mutation = mutation
            with self.assertRaises(ValueError):
                self.invoke()
            self.assertFalse((self.last_output / "hia-agent-mcp-request").exists())
        self.assertEqual(len(self.calls), 2)

    def test_all_original_cold_files_and_modes_are_reread_after_native_packing(self):
        paths = (self.cold, self.index, *self.generations)
        originals = {path: path.read_bytes() for path in paths}
        for path in paths:
            for original, raw in originals.items():
                original.write_bytes(raw)
                original.chmod(0o600)
            self.mutation = lambda path=path: path.write_bytes(originals[path] + b"\n")
            with self.subTest(path=path.name, mutation="bytes"), self.assertRaises(ValueError):
                self.invoke()
            self.assertFalse((self.last_output / "hia-agent-mcp-request").exists())
        for original, raw in originals.items():
            original.write_bytes(raw)
            original.chmod(0o600)
        self.mutation = lambda: self.generations[0].chmod(0o644)
        with self.assertRaisesRegex(ValueError, "physical native build inputs changed"):
            self.invoke()
        self.assertFalse((self.last_output / "hia-agent-mcp-request").exists())

    def test_a_returned_custody_record_cannot_promote_host_authoring_into_native_qualification(self):
        original = ColdBuildInputs.capture_custody

        def changed(inputs, captured, *, root):
            value = deepcopy(original(inputs, captured, root=root))
            value["host_authoring_is_native_qualified"] = True
            return value

        with patch.object(ColdBuildInputs, "capture_custody", changed), self.assertRaisesRegex(
                ValueError, "false authority claim"):
            self.invoke()
        self.assertFalse((self.last_output / "hia-agent-mcp-request").exists())

    def test_final_readback_rejects_changes_after_the_last_custody_callback(self):
        original = builder.verify_component_custody
        cold_original = self.generations[1].read_bytes()
        for kind in ("generation-bytes", "generation-mode", "host-mode", "published-output"):
            self.generations[1].write_bytes(cold_original)
            self.generations[1].chmod(0o600)
            (self.root / builder.DRIVER).chmod(0o644)
            calls = []

            def verify(*args, **kwargs):
                original(*args, **kwargs)
                calls.append(1)
                if len(calls) == 2:
                    if kind == "generation-bytes":
                        self.generations[1].write_bytes(cold_original + b"\n")
                    elif kind == "generation-mode":
                        self.generations[1].chmod(0o644)
                    elif kind == "host-mode":
                        (self.root / builder.DRIVER).chmod(0o600)
                    else:
                        target = self.last_output / "hia-agent-mcp-request"
                        target.chmod(0o700)
                        target.write_bytes(b"changed output")

            with self.subTest(kind=kind), patch.object(
                    builder, "verify_component_custody", side_effect=verify), self.assertRaises(ValueError):
                self.invoke()
            self.assertEqual(len(calls), 2)


if __name__ == "__main__":
    unittest.main()

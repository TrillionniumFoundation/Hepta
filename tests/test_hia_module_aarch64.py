"""Real native module resolution into the explicitly selected A64 object route."""
from copy import deepcopy
from hashlib import sha256
import io
import json
from pathlib import Path
import platform
import shutil
import struct
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_core_api import adapt_workspace_interfaces, build_module_workspace, link_module_workspace
from hepta.hia_core_module_graph_native import CoreModuleRejected, NativeCoreModuleGraph, SCHEMA, SOURCE
from hepta.hia_module_interface import (
    AARCH64_TARGET, TARGET, TARGETS, ModuleInterfaceRejected, check_module_workspace_receipt,
    module_build_profiles, module_interface_profile, module_workspace_projection,
)
from hepta.hia_module_package import (
    PACKAGE_SCHEMA, ModulePackageRejected, build_locked_module_package,
    create_module_package_lock, main as package_main, module_package_profile,
)
from hepta.hia_program import HIAProgramRejected
from hepta.hia_program_aarch64_direct import (
    HIAProgramAArch64DirectRejected, compile_program_aarch64_direct, emit_program_aarch64_direct,
)
from hepta.hia_program_runtime import execute_program
from tests.test_hia_core_module_graph_native import project
from tests import test_hia_module_interface as interface_fixtures
from tests import test_hia_module_package as package_fixtures

_NATIVE = platform.system() == "Linux" and platform.machine() == "x86_64" and shutil.which("ld")


class ModuleAArch64DeclarationTests(unittest.TestCase):
    def test_profiles_bind_target_kinds_and_keep_installed_and_object_map_scopes(self):
        with patch("os.open", side_effect=AssertionError("discovery opened a file")), \
                patch("subprocess.Popen", side_effect=AssertionError("discovery launched a process")):
            profile = module_interface_profile()
            package = module_package_profile()
        self.assertEqual(profile["targets"], sorted(TARGETS))
        self.assertEqual(package["targets"], sorted(TARGETS))
        expected = module_build_profiles()
        self.assertEqual(profile["target_build_profiles"], expected)
        self.assertEqual(package["target_build_profiles"], expected)
        self.assertEqual(expected[AARCH64_TARGET]["backend"], "aarch64-direct")
        self.assertEqual(expected[AARCH64_TARGET]["kinds"], ["object"])
        self.assertFalse(expected[AARCH64_TARGET]["external_linker_used"])
        self.assertFalse(expected[AARCH64_TARGET]["native_execution_qualified"])
        self.assertEqual(profile["build_backend_target"], TARGET)
        self.assertEqual(profile["MCP_producer"]["targets"], [TARGET])
        self.assertEqual(profile["MCP_import"]["target"], TARGET)
        self.assertEqual(profile["object_source_map"]["targets"], [TARGET])
        expected[AARCH64_TARGET]["kinds"].append("shared")
        self.assertEqual(module_build_profiles()[AARCH64_TARGET]["kinds"], ["object"])

    def test_unsupported_targets_kinds_and_linkers_refuse_before_graph_and_output(self):
        variants = [
            ("aarch64-linux-android", "object", "ld"),
            ("arm64-apple-macos13", "object", "ld"),
            (AARCH64_TARGET, "shared", "ld"),
            (AARCH64_TARGET, "object", "ld.lld"),
            (AARCH64_TARGET, "object", None),
        ]
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "never.o"
            for target, kind, linker in variants:
                with self.subTest(target=target, kind=kind, linker=linker), \
                        patch("hepta.hia_module_interface.link_module_workspace",
                              side_effect=AssertionError("invalid selection reached graph")):
                    with self.assertRaisesRegex(ModuleInterfaceRejected, "E_HIA_MODULE_TARGET"):
                        build_module_workspace({}, output, native=object(), target=target,
                                               kind=kind, linker=linker)
                self.assertFalse(output.exists())

    def test_package_cli_refuses_aarch64_shared_or_linker_before_manifest_loading(self):
        for extra in (["--kind", "shared"], ["--linker", "ld.lld"]):
            with self.subTest(extra=extra), \
                    patch("hepta.hia_core_module_graph_native.installed_module_graph",
                          side_effect=AssertionError("invalid profile loaded graph")), \
                    patch("sys.stderr", new_callable=io.StringIO) as stream:
                rc = package_main(["build", "--directory", "/unused", "--output", "/unused.o",
                                   "--target", AARCH64_TARGET, "--graph-manifest", "/unused.json",
                                   "--graph-manifest-sha256", "0" * 64, *extra])
            self.assertEqual(rc, 2)
            self.assertEqual(json.loads(stream.getvalue())["code"], "E_HIA_MODULE_TARGET")

    def test_module_object_map_remains_x86_only_before_source_or_graph_admission(self):
        from hepta.hia_module_source_map import emit_module_workspace_machine_with_map
        with patch("hepta.hia_module_interface.link_module_workspace",
                   side_effect=AssertionError("object map widened its target")):
            with self.assertRaisesRegex(ValueError, "only x86-64"):
                emit_module_workspace_machine_with_map(b"{}", native=object(), target=AARCH64_TARGET)


@unittest.skipUnless(_NATIVE, "actual native module graph requires Linux x86-64 and ld")
class NativeModuleAArch64Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools.qualify_hia_selfhost import build_seed, compile_stage
        cls.temporary = tempfile.TemporaryDirectory(prefix="hia-module-aarch64-")
        folder = Path(cls.temporary.name)
        seed, _ = build_seed(folder)
        image, cls.compiler_receipt = compile_stage(
            folder, "aarch64-module-graph", seed, SOURCE.read_bytes(), image_format="seed-shared")
        image_bytes = image.read_bytes()
        cls.native = NativeCoreModuleGraph(image_bytes, sha256(image_bytes).hexdigest())
        cls.manifest = folder / "manifest.json"
        cls.manifest.write_text(json.dumps({
            "schema": SCHEMA, "source_sha256": sha256(SOURCE.read_bytes()).hexdigest(),
            "image_path": image.name, "image_sha256": cls.native.image_sha256,
            "compiler_sha256": sha256(seed.read_bytes()).hexdigest(),
        }))
        cls.manifest_sha256 = sha256(cls.manifest.read_bytes()).hexdigest()

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    def typed(self, document=None, *, multiple_targets=False):
        wrapper, _ = adapt_workspace_interfaces(
            project() if document is None else document, native=self.native, target=AARCH64_TARGET)
        if multiple_targets:
            for module in wrapper["modules"]:
                module["interface"]["targets"] = sorted(TARGETS)
        return wrapper

    def package(self, root):
        typed = self.typed(multiple_targets=True)
        (root / "src").mkdir()
        (root / "src/app.hepta").write_bytes(package_fixtures.APP_SOURCE)
        (root / "src/lib.json").write_text(json.dumps(typed["modules"][1]["core"], indent=2) + "\n")
        manifest = {"schema": PACKAGE_SCHEMA, "target": AARCH64_TARGET, "entry": "app", "modules": [
            {"path": "src/app.hepta", "format": "hia-asm.v2",
             "interface": deepcopy(typed["modules"][0]["interface"])},
            {"path": "src/lib.json", "format": "core-json",
             "interface": deepcopy(typed["modules"][1]["interface"])},
        ]}
        (root / "hia.package.json").write_text(json.dumps(manifest, indent=2) + "\n")
        return create_module_package_lock(root, "hia.package.json", native=self.native, target=AARCH64_TARGET)

    def image(self):
        checked, _ = link_module_workspace(self.typed(), native=self.native, target=AARCH64_TARGET)
        return checked, emit_program_aarch64_direct(checked, target=AARCH64_TARGET)

    def test_real_graph_build_retains_complete_core_calls_and_exact_a64_object(self):
        wrapper = self.typed(project(increment=7), multiple_targets=True)
        checked, linked = link_module_workspace(wrapper, native=self.native, target=AARCH64_TARGET)
        x86 = deepcopy(wrapper)
        x86["target"] = TARGET
        x86_checked, _ = link_module_workspace(x86, native=self.native, target=TARGET)
        self.assertEqual(checked.canonical_bytes, x86_checked.canonical_bytes)
        functions = checked.as_dict()["functions"]
        self.assertEqual(len(functions), 2)
        calls = [op for fn in functions for block in fn["blocks"] for op in block["ops"]
                 if op["op"] == "call"]
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0]["attrs"]["function"], linked["imports"][0]["linked_name"])
        expected = emit_program_aarch64_direct(checked, target=AARCH64_TARGET)
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "module.o"
            with patch.object(self.native, "run", wraps=self.native.run) as observed, \
                    patch("hepta.hia_program_native.emit_program_machine",
                          side_effect=AssertionError("A64 dispatched to x86")), \
                    patch("hepta.hia_program_llvm.build_program_native",
                          side_effect=AssertionError("A64 dispatched to LLVM")):
                report = build_module_workspace(wrapper, output, native=self.native, target=AARCH64_TARGET)
            self.assertEqual(observed.call_count, 1)
            self.assertEqual(output.read_bytes(), expected.object_bytes)
            self.assertEqual(struct.unpack_from("<H", output.read_bytes(), 18)[0], 183)
            self.assertEqual(report["binding"]["linked_core_sha256"], checked.sha256)
            self.assertEqual(report["binding"]["artifact_sha256"], expected.sha256)
            self.assertEqual(report["native"]["function_frames"], dict(expected.function_frames))
            self.assertFalse(report["native"]["claims"]["external_linker_used"])
            self.assertFalse(report["native"]["claims"]["native_execution_qualified"])
            self.assertFalse(report["claims"]["generated_program_executed"])
            self.assertEqual(report["interfaces"]["interfaces"],
                             [module["interface"] for module in wrapper["modules"]])
        self.assertEqual(self.compiler_receipt["forbidden_compiler_modules_loaded"], [])

    def test_v8_v9_returned_loans_and_resources_use_the_same_whole_core(self):
        for version in (8, 9):
            with self.subTest(version=version), tempfile.TemporaryDirectory() as directory:
                wrapper = self.typed(interface_fixtures.returned_loan_workspace(version))
                checked, _ = link_module_workspace(wrapper, native=self.native, target=AARCH64_TARGET)
                expected = emit_program_aarch64_direct(checked, target=AARCH64_TARGET)
                output = Path(directory) / "loan.o"
                result = build_module_workspace(wrapper, output, native=self.native, target=AARCH64_TARGET)
                self.assertEqual(result["binding"]["linked_core_sha256"], checked.sha256)
                self.assertEqual(output.read_bytes(), expected.object_bytes)
                self.assertEqual(len(checked.as_dict()["functions"]), 2)
                observed = execute_program(checked, "entrypoint", [])
                self.assertEqual(observed["result"], 17)
                self.assertEqual(observed["resources"]["live_owners"], 0)
                self.assertEqual(observed["resources"]["live_local_loans"], 0)

    def test_matching_declarations_do_not_bypass_actual_call_type_or_effect_checks(self):
        wrong_type = self.typed()
        function = wrong_type["modules"][0]["core"]["functions"][0]
        function["params"][0]["type"] = function["blocks"][0]["params"][0]["type"] = "u64"
        wrong_type["modules"][0]["interface"]["exports"][0]["params"] = ["u64"]
        wrong_effect = self.typed()
        wrong_effect["modules"][1]["core"]["functions"][0]["effects"] = ["trap"]
        wrong_effect["modules"][1]["interface"]["exports"][0]["effects"] = ["trap"]
        wrong_effect["modules"][0]["interface"]["imports"][0]["effects"] = ["trap"]
        for wrapper in (wrong_type, wrong_effect):
            with tempfile.TemporaryDirectory() as directory, self.assertRaises(HIAProgramRejected):
                build_module_workspace(wrapper, Path(directory) / "never.o",
                                       native=self.native, target=AARCH64_TARGET)

    def test_returned_loan_mismatch_refuses_before_a64_emission(self):
        wrapper = self.typed(interface_fixtures.returned_loan_workspace())
        provider = wrapper["modules"][1]["core"]["functions"][0]
        provider["return_loans"] = ["right"]
        provider["blocks"][0]["term"] = interface_fixtures.ret("right")
        wrapper["modules"][1]["interface"]["exports"][0]["return_loans"] = [1]
        with tempfile.TemporaryDirectory() as directory, \
                patch("hepta.hia_program_aarch64_direct.emit_program_aarch64_direct",
                      side_effect=AssertionError("mismatched loan reached emitter")):
            with self.assertRaisesRegex(ModuleInterfaceRejected, "imports.*return_loans"):
                build_module_workspace(wrapper, Path(directory) / "never.o",
                                       native=self.native, target=AARCH64_TARGET)

    def test_multiple_target_receipt_keeps_full_declarations_and_rejects_changes(self):
        wrapper = self.typed(multiple_targets=True)
        checked, receipt = link_module_workspace(wrapper, native=self.native, target=AARCH64_TARGET)
        graph = {k: v for k, v in receipt["graph"].items()
                 if k not in {"native_graph_input_sha256", "native_graph_result_sha256"}}
        expected, _, _ = module_workspace_projection(wrapper, target=AARCH64_TARGET)
        with patch.object(self.native, "run", side_effect=AssertionError("readback called graph")):
            self.assertEqual(check_module_workspace_receipt(
                wrapper, checked.canonical_bytes, graph, receipt, target=AARCH64_TARGET), expected)
            modified_receipt = deepcopy(receipt)
            modified_receipt["interfaces"][0]["targets"] = [AARCH64_TARGET]
            with self.assertRaises(ModuleInterfaceRejected):
                check_module_workspace_receipt(wrapper, checked.canonical_bytes, graph,
                                               modified_receipt, target=AARCH64_TARGET)
            modified_wrapper = deepcopy(wrapper)
            modified_wrapper["modules"][0]["interface"]["targets"] = [AARCH64_TARGET]
            with self.assertRaises(ModuleInterfaceRejected):
                check_module_workspace_receipt(modified_wrapper, checked.canonical_bytes, graph,
                                               receipt, target=AARCH64_TARGET)
        x86 = deepcopy(wrapper)
        x86["target"] = TARGET
        checked_x86, x86_receipt = link_module_workspace(x86, native=self.native, target=TARGET)
        x86_graph = {k: v for k, v in x86_receipt["graph"].items()
                     if k not in {"native_graph_input_sha256", "native_graph_result_sha256"}}
        self.assertEqual(checked_x86.canonical_bytes, checked.canonical_bytes)
        check_module_workspace_receipt(x86, checked_x86.canonical_bytes, x86_graph, x86_receipt, target=TARGET)

    def test_native_visibility_and_cycle_refusals_remain_authoritative(self):
        private = self.typed()
        private["modules"][1]["interface"]["exports"] = []
        cyclic = self.typed()
        declaration = deepcopy(cyclic["modules"][0]["interface"]["imports"][0])
        declaration.update(alias="back", namespace="app")
        cyclic["modules"][1]["interface"]["imports"].append(declaration)
        for wrapper, reason in ((private, "private"), (cyclic, "cycle")):
            with tempfile.TemporaryDirectory() as directory, self.assertRaisesRegex(CoreModuleRejected, reason):
                build_module_workspace(wrapper, Path(directory) / "never.o",
                                       native=self.native, target=AARCH64_TARGET)

    def test_target_membership_and_installed_mcp_do_not_expand_from_general_linking(self):
        from hepta.hia_installed_module_workspace import module_workspace_projection as installed_projection
        wrapper = self.typed()
        with self.assertRaisesRegex(ModuleInterfaceRejected, "E_HIA_MODULE_TARGET"):
            installed_projection(json.dumps(wrapper).encode())
        wrapper["modules"][1]["interface"]["targets"] = [TARGET]
        with patch.object(self.native, "run", side_effect=AssertionError("target refusal entered graph")):
            with self.assertRaisesRegex(ModuleInterfaceRejected, "E_HIA_MODULE_TARGET"):
                link_module_workspace(wrapper, native=self.native, target=AARCH64_TARGET)

    def test_original_module_source_map_binds_a64_target_and_unchanged_core(self):
        from hepta import hia_module_source_map as module_maps
        from tests import test_hia_context_source_map as complete_fixtures
        for version in (None, 8, 9):
            with self.subTest(loan_version=version):
                document = project() if version is None else interface_fixtures.returned_loan_workspace(version)
                wrapper = self.typed(document, multiple_targets=True)
                original_wrapper = deepcopy(wrapper)
                raw = ("\r\n" + json.dumps(wrapper, ensure_ascii=False, indent=2).replace("\n", "\r\n")
                       + "\r\n").encode()
                linked = {}
                ordinary_link = module_maps._link_adapted_workspace

                def capture_link(*args, **kwargs):
                    checked, receipt = ordinary_link(*args, **kwargs)
                    linked["canonical"] = checked.canonical_bytes
                    linked["receipt"] = deepcopy(receipt)
                    return checked, receipt

                with patch.object(self.native, "run", wraps=self.native.run) as observed, \
                        patch.object(module_maps, "_link_adapted_workspace", side_effect=capture_link):
                    checked, receipt, mapping = module_maps.link_module_workspace_with_map(
                        raw, native=self.native, target=AARCH64_TARGET, source_name="modules.json",
                        complete=True)
                self.assertEqual(observed.call_count, 1)
                self.assertEqual(wrapper, original_wrapper)
                self.assertEqual(checked.canonical_bytes, linked["canonical"])
                self.assertEqual(receipt, linked["receipt"])
                index = complete_fixtures.ContextCompleteSourceMapTests.assert_complete(
                    self, checked, raw, mapping)
                owner = mapping["metadata_owner"]
                self.assertEqual(owner["target"], AARCH64_TARGET)
                self.assertEqual(owner["kind"], "same-invocation-native-module-graph")
                self.assertFalse(owner["additional_graph_or_object_owner"])
                for field in ("native_graph_input_sha256", "native_graph_result_sha256"):
                    self.assertEqual(owner[field], receipt["graph"][field])
                self.assertEqual(owner["native_graph_image_sha256"],
                                 receipt["graph"]["native_image_sha256"])
                all_relations = [row for row in mapping["nodes"] if row["kind"] == "relation"]
                active = [row for row in all_relations if row["relation"] == "module_target"]
                declared = [row for row in all_relations if row["relation"] == "module_declared_target"]
                self.assertEqual(len(active), len(wrapper["modules"]))
                self.assertEqual(len(declared), 2 * len(wrapper["modules"]))
                for mi, module in enumerate(wrapper["modules"]):
                    interface_id = f"source:/modules/{mi}/interface"
                    for ti, target in enumerate(module["interface"]["targets"]):
                        identifier = interface_id + f"/targets/{ti}"
                        node = index[identifier]
                        self.assertEqual(node["target"], target)
                        self.assertEqual(node["coordinate_kind"], "source")
                        self.assertEqual(node["span"], index[node["token_id"]]["span"])
                        span = node["span"]
                        self.assertEqual(json.loads(raw[span["byte_start"]:span["byte_end"]]), target)
                        for field in ("line", "column", "end_line", "end_column"):
                            self.assertGreaterEqual(span[field], 1)
                        declaration = [row for row in declared if row["from"] == identifier]
                        self.assertEqual(len(declaration), 1)
                        self.assertEqual(declaration[0]["to"], interface_id)
                        self.assertEqual(declaration[0]["declared_target"], target)
                        selection = [row for row in active if row["from"] == identifier]
                        if target == AARCH64_TARGET:
                            self.assertEqual(len(selection), 1)
                            self.assertEqual(selection[0]["to"], "source:/target")
                            self.assertEqual(selection[0]["interface_id"], interface_id)
                        else:
                            self.assertEqual(selection, [])
                core_nodes = [row for row in mapping["nodes"]
                              if row["domain"] == "core" and row["kind"] != "relation"]
                linked_origins = {row["from"] for row in all_relations
                                  if row["relation"] == "module_link"}
                self.assertTrue(all(row["id"] in linked_origins for row in core_nodes))
                origins = {row["from"]: row["to"] for row in all_relations
                           if row["relation"] == "module_link"}

                def require_relation(kind, source_id, target_id, **details):
                    matches = [row for row in all_relations
                               if row["relation"] == kind
                               and row["from"] == source_id and row["to"] == target_id]
                    self.assertEqual(len(matches), 1, (kind, source_id, target_id))
                    for field, value in details.items():
                        self.assertEqual(matches[0][field], value)
                    return matches[0]

                core_document = checked.as_dict()
                functions = {fn["name"]: (fi, fn)
                             for fi, fn in enumerate(core_document["functions"])}
                call_count = returned_loan_count = 0
                for fi, fn in enumerate(core_document["functions"]):
                    for bi, block in enumerate(fn["blocks"]):
                        for oi, operation in enumerate(block["ops"]):
                            if operation["op"] != "call":
                                continue
                            call_count += 1
                            call_id = f"core:/functions/{fi}/blocks/{bi}/ops/{oi}"
                            reference_id = call_id + "/attrs/function"
                            callee_index, callee = functions[operation["attrs"]["function"]]
                            callee_id = f"core:/functions/{callee_index}"
                            self.assertEqual(index[reference_id]["kind"], "function_reference")
                            self.assertEqual(index[reference_id]["name"], callee["name"])
                            require_relation("function_reference", reference_id, callee_id,
                                             at=call_id)
                            source_reference = index[origins[reference_id]]
                            self.assertEqual(source_reference["kind"], "function_reference")
                            self.assertEqual(source_reference["span"],
                                             index[source_reference["token_id"]]["span"])
                            span = source_reference["span"]
                            self.assertEqual(json.loads(raw[span["byte_start"]:span["byte_end"]]),
                                             source_reference["name"])
                            require_relation("function_reference", origins[reference_id],
                                             origins[callee_id], at=origins[call_id])
                            for ai, argument in enumerate(operation["args"]):
                                argument_id = call_id + f"/args/{ai}"
                                parameter_id = callee_id + f"/params/{ai}"
                                self.assertEqual(index[argument_id]["name"], argument)
                                require_relation("call_argument", argument_id, parameter_id,
                                                 call=call_id)
                                require_relation("call_argument", origins[argument_id],
                                                 origins[parameter_id], call=origins[call_id])
                            for ri, origin in enumerate(callee.get("return_loans", ())):
                                if origin is None:
                                    continue
                                returned_loan_count += 1
                                ai = next(i for i, parameter in enumerate(callee["params"])
                                          if parameter["name"] == origin)
                                argument_id = call_id + f"/args/{ai}"
                                definitions = [row for row in all_relations
                                               if row["relation"] == "definition_use"
                                               and row["from"] == argument_id]
                                self.assertEqual(len(definitions), 1)
                                definition_id = definitions[0]["to"]
                                result_id = call_id + f"/out/{ri}"
                                contract_id = callee_id + f"/return_loans/{ri}"
                                require_relation("call_returned_loan", result_id, definition_id,
                                                 call=call_id, argument_id=argument_id,
                                                 contract_id=contract_id)
                                require_relation("call_returned_loan", origins[result_id],
                                                 origins[definition_id], call=origins[call_id],
                                                 argument_id=origins[argument_id],
                                                 contract_id=origins[contract_id])
                self.assertGreater(call_count, 0)
                self.assertEqual(returned_loan_count, 0 if version is None else 1)
                if version is not None:
                    self.assertTrue(any(row["relation"] == "module_returned_loan_origin"
                                        for row in all_relations))
                    self.assertTrue(any(row["kind"] == "resource_transition"
                                        for row in mapping["nodes"]))
                bad = deepcopy(wrapper)
                bad["modules"][0]["interface"]["targets"] = [TARGET]
                with patch.object(self.native, "run",
                                  side_effect=AssertionError("undeclared target reached graph")), \
                        self.assertRaisesRegex(ModuleInterfaceRejected, "E_HIA_MODULE_TARGET"):
                    module_maps.link_module_workspace_with_map(
                        json.dumps(bad).encode(), native=self.native, target=AARCH64_TARGET,
                        complete=True)

    def test_mixed_source_package_lock_and_build_keep_one_graph_and_actual_a64_bytes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            lock, created = self.package(root)
            self.assertEqual(lock["target"], AARCH64_TARGET)
            self.assertEqual(created["status"], "VERIFIED_PACKAGE_LOCK_CREATED")
            output = root / "module.o"
            with patch.object(self.native, "run", wraps=self.native.run) as observed:
                result = build_locked_module_package(root, lock, output, native=self.native, target=AARCH64_TARGET)
            self.assertEqual(observed.call_count, 1)
            self.assertEqual(result["binding"]["linked_core_sha256"], lock["linked_core_sha256"])
            self.assertEqual(result["binding"]["artifact_sha256"], sha256(output.read_bytes()).hexdigest())
            self.assertEqual(result["build"]["native"]["target"], AARCH64_TARGET)
            self.assertEqual(struct.unpack_from("<H", output.read_bytes(), 18)[0], 183)
            self.assertTrue(result["claims"]["exact_source_bytes_locked"])
            self.assertFalse(result["claims"]["network_resolution_used"])

    def test_a64_package_refuses_source_drift_before_graph_or_publication(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            lock, _ = self.package(root)
            path = root / "src/app.hepta"
            path.write_bytes(path.read_bytes() + b"# changed locked bytes\n")
            output = root / "never.o"
            with patch.object(self.native, "run", side_effect=AssertionError("drift entered graph")):
                with self.assertRaisesRegex(ModulePackageRejected, "E_HIA_MODULE_PACKAGE_LOCK"):
                    build_locked_module_package(root, lock, output, native=self.native, target=AARCH64_TARGET)
            self.assertFalse(output.exists())

    def test_cli_consumes_actual_installed_graph_pin_and_publishes_a64_object(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            lock, _ = self.package(root)
            (root / "hia.lock.json").write_text(json.dumps(lock, indent=2) + "\n")
            output = root / "cli.o"
            with patch("sys.stdout", new_callable=io.StringIO) as stdout, \
                    patch("sys.stderr", new_callable=io.StringIO) as stderr:
                rc = package_main(["build", "--directory", str(root), "--target", AARCH64_TARGET,
                                   "--output", str(output), "--graph-manifest", str(self.manifest),
                                   "--graph-manifest-sha256", self.manifest_sha256])
            self.assertEqual(rc, 0, stderr.getvalue())
            result = json.loads(stdout.getvalue())
            self.assertEqual(result["target"], AARCH64_TARGET)
            self.assertEqual(result["binding"]["linked_core_sha256"], lock["linked_core_sha256"])
            self.assertEqual(result["binding"]["artifact_sha256"], sha256(output.read_bytes()).hexdigest())
            self.assertEqual(struct.unpack_from("<H", output.read_bytes(), 18)[0], 183)

    def test_a64_publication_rejects_invalid_or_expired_absolute_deadline(self):
        checked, image = self.image()
        for deadline in (True, "1", float("nan"), float("inf"), 0.0):
            with self.subTest(deadline=deadline), tempfile.TemporaryDirectory() as directory:
                output = Path(directory) / "never.o"
                with self.assertRaisesRegex(HIAProgramAArch64DirectRejected, "deadline"):
                    compile_program_aarch64_direct(image, program=checked, output=output, deadline=deadline)
                self.assertFalse(output.exists())

    def test_a64_deadline_expiring_during_reemission_prevents_publication(self):
        checked, image = self.image()
        clock = [100.0]
        original_emit = emit_program_aarch64_direct
        def late_emit(*args, **kwargs):
            result = original_emit(*args, **kwargs)
            clock[0] = 102.0
            return result
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "never.o"
            with patch("time.monotonic", side_effect=lambda: clock[0]), \
                    patch("hepta.hia_program_aarch64_direct.emit_program_aarch64_direct", side_effect=late_emit):
                with self.assertRaisesRegex(HIAProgramAArch64DirectRejected, "deadline exhausted"):
                    compile_program_aarch64_direct(image, program=checked, output=output, deadline=101.0)
            self.assertFalse(output.exists())
            self.assertEqual(list(Path(directory).iterdir()), [])

    def test_a64_deadline_expiring_after_publication_withdraws_only_own_output(self):
        from hepta import artifact_publication
        checked, image = self.image()
        clock = [100.0]
        original_publish = artifact_publication.publish_verified
        def late_publish(*args, **kwargs):
            result = original_publish(*args, **kwargs)
            clock[0] = 102.0
            return result
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "never.o"
            retained = Path(directory) / "unrelated"
            retained.write_bytes(b"original unrelated bytes")
            with patch("time.monotonic", side_effect=lambda: clock[0]), \
                    patch("hepta.artifact_publication.publish_verified", side_effect=late_publish):
                with self.assertRaisesRegex(HIAProgramAArch64DirectRejected, "deadline exhausted"):
                    compile_program_aarch64_direct(image, program=checked, output=output, deadline=101.0)
            self.assertFalse(output.exists())
            self.assertEqual(retained.read_bytes(), b"original unrelated bytes")
            self.assertEqual(sorted(p.name for p in Path(directory).iterdir()), ["unrelated"])

    def test_a64_deadline_expiring_during_published_byte_recheck_withdraws_output(self):
        from hepta import artifact_publication
        checked, image = self.image()
        clock = [100.0]
        original_verify = artifact_publication.verify_published
        def late_verify(*args, **kwargs):
            result = original_verify(*args, **kwargs)
            clock[0] = 102.0
            return result
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "never.o"
            with patch("time.monotonic", side_effect=lambda: clock[0]), \
                    patch("hepta.artifact_publication.verify_published", side_effect=late_verify):
                with self.assertRaisesRegex(HIAProgramAArch64DirectRejected, "deadline exhausted"):
                    compile_program_aarch64_direct(image, program=checked, output=output, deadline=101.0)
            self.assertFalse(output.exists())
            self.assertEqual(list(Path(directory).iterdir()), [])

    def test_module_keeps_original_deadline_across_actual_graph_admission(self):
        wrapper = self.typed()
        clock = [100.0]
        original_run = self.native.run
        def late_graph(*args, **kwargs):
            result = original_run(*args, **kwargs)
            clock[0] = 102.0
            return result
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "never.o"
            with patch("time.monotonic", side_effect=lambda: clock[0]), \
                    patch.object(self.native, "run", side_effect=late_graph) as observed:
                with self.assertRaisesRegex(ModuleInterfaceRejected, "deadline exhausted after interface"):
                    build_module_workspace(wrapper, output, native=self.native, target=AARCH64_TARGET,
                                           timeout_seconds=1)
            self.assertEqual(observed.call_count, 1)
            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()

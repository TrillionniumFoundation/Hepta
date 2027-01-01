"""Source controls for current controller qualifiers; no HIA/native image executes.

Real child commands use only harmless Python fixtures. Schema admissions and
installer receipts used below are labelled synthetic control fixtures, never
evidence of native compilation, installation, Worker or production qualification.
"""
from __future__ import annotations
import argparse
import contextlib
import io
import copy
import importlib.util
import json
import os
from pathlib import Path
import shutil
import selectors
import struct
import subprocess
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


def module(name, relative):
    path = ROOT / relative
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        value = importlib.util.module_from_spec(spec)
        sys.modules[name] = value
        spec.loader.exec_module(value)
    return sys.modules[name]


h = module("_hia_current_controller_helpers_v1",
           "experiments/hia_controller_components/current_controller.py")
q = module("_hia_current_schema_source_controls",
           "experiments/hia_schema_controller/qualify_current.py")
a = module("_hia_current_assembly_source_controls",
           "experiments/hia_controller_components/assemble_current.py")
c = h.c


def write(path, raw):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if not isinstance(raw, bytes):
        raw = c.canonical(raw)
    path.write_bytes(raw)
    path.chmod(0o600)
    return path


class Area(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="hia-current-controller-source-")
        self.base = Path(self.tmp.name).resolve()
        self.addCleanup(self.tmp.cleanup)

    def folder(self, name):
        path = self.base / name
        path.mkdir(mode=0o700, parents=True)
        return path

    def source(self):
        root = self.folder("source")
        write(root / "tools/safe_fixture.py", b'print("harmless source-control fixture")\n')
        write(root / "tools/refused_fixture.py", b'raise SystemExit(7)\n')
        for name, _ in h.SCHEMAS.values():
            write(root / "examples/hia_bootstrap" / (name + ".hepta"), ("fixture:" + name).encode())
        env = {"PATH": os.defpath, "LC_ALL": "C", "GIT_CONFIG_NOSYSTEM": "1",
               "GIT_CONFIG_GLOBAL": os.devnull, "GIT_TERMINAL_PROMPT": "0"}
        for arguments in (
            ["init", "-q"], ["config", "user.name", "Source Control"],
            ["config", "user.email", "source-control@example.invalid"], ["add", "."],
            ["-c", "commit.gpgsign=false", "commit", "-q", "-m", "Source fixture"],
        ):
            subprocess.run(["git", "-C", str(root), *arguments], env=env, check=True,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        head = c.git(root, "rev-parse", "HEAD").decode().strip()
        tree = c.git(root, "rev-parse", "HEAD^{tree}").decode().strip()
        return root, head, tree

    def session(self):
        root, head, tree = self.source()
        return h.Session.open(root, head, tree, Path(a.__file__))

    def inputs(self, session):
        args = argparse.Namespace()
        for key in q.PREDECESSORS:
            folder = self.folder(key)
            name = "chain.json" if key in ("baseline", "generations") else "report.json"
            path = write(folder / name, {"fixture": key})
            setattr(args, key, folder)
            setattr(args, key + "_report_sha256", c.digest(path.read_bytes()))
        for key, (source, _role) in h.SCHEMAS.items():
            consumer = self.folder(source)
            bridge = self.folder(source + "-bridge")
            data = (session.source.root / "examples/hia_bootstrap" / (source + ".hepta")).read_bytes()
            write(consumer / "input.hepta", data)
            for kind, folder, name, value in (
                ("consumer", consumer, "report.json", {
                    "completed_native_calls": 10, "object_folder": str(args.object)}),
                ("bridge", bridge, "bridge.json", {"fixture": key + "-bridge"}),
            ):
                path = write(folder / name, value)
                setattr(args, key + "_" + kind, folder)
                setattr(args, key + "_" + kind + "_report_sha256", c.digest(path.read_bytes()))
        return args, q.input_bindings(session, args, schemas=True)


class SourceCustodyControls(Area):
    def test_actual_git_head_and_tree_required(self):
        root, head, tree = self.source()
        for wanted_head, wanted_tree in (("0" * 40, tree), (head, "0" * 40)):
            with self.subTest(head=wanted_head, tree=wanted_tree), self.assertRaises(ValueError):
                h.Session.open(root, wanted_head, wanted_tree, Path(a.__file__))

    def test_actual_source_content_drift_rejected(self):
        session = self.session()
        write(session.source.root / "tools/safe_fixture.py", b"changed\n")
        with self.assertRaises(ValueError):
            session.recheck()

    def test_same_bytes_source_inode_drift_rejected(self):
        session = self.session()
        path = session.source.root / "tools/safe_fixture.py"
        replacement = write(path.with_name("replacement.py"), path.read_bytes())
        os.replace(replacement, path)
        self.assertEqual(c.git(session.source.root, "status", "--porcelain"), b"")
        with self.assertRaises(ValueError):
            session.recheck()

    def test_qualifier_content_and_same_bytes_inode_rejected(self):
        path = write(self.base / "entry.py", b"fixture = True\n")
        captured = h.qualifier_capture(path)
        write(path, b"fixture = False\n")
        with self.assertRaises(ValueError):
            h.recheck_all(captured)
        captured = h.qualifier_capture(path)
        os.replace(write(self.base / "replacement.py", path.read_bytes()), path)
        with self.assertRaises(ValueError):
            h.recheck_all(captured)

    def test_extra_qualifier_capture_precedes_source_and_rejects_drift(self):
        root, head, tree = self.source()
        extra = write(self.base / "extra_qualifier.py", b"fixture = True\n")
        original_capture = c.SourceCapture

        def mutate_during_source_capture(*args, **kwargs):
            write(extra, b"fixture = False\n")
            return original_capture(*args, **kwargs)

        with patch.object(c, "SourceCapture", side_effect=mutate_during_source_capture):
            with self.assertRaises(ValueError):
                h.Session.open(root, head, tree, Path(a.__file__),
                               extra_qualifier_files=(extra,))
        for same_bytes in (False, True):
            with self.subTest(same_bytes=same_bytes):
                write(extra, b"fixture = True\n")
                session = h.Session.open(root, head, tree, Path(a.__file__),
                                         extra_qualifier_files=(extra,))
                self.assertEqual(session.require_qualifier(extra).path, extra)
                if same_bytes:
                    os.replace(write(self.base / "replacement_extra.py", extra.read_bytes()), extra)
                else:
                    write(extra, b"fixture = False\n")
                with self.assertRaises(ValueError):
                    session.recheck()

    def test_schema_module_import_requires_early_qualifier_capture(self):
        session = self.session()
        with patch.object(a.importlib.util, "spec_from_file_location",
                          side_effect=AssertionError("uncaptured qualifier import attempted")) as imported:
            with self.assertRaisesRegex(ValueError, "not captured before product preflight"):
                a.current_schema_module(session)
            imported.assert_not_called()

    def test_complete_evidence_content_inventory_and_inode_rejected(self):
        root = self.folder("evidence")
        path = write(root / "native-result.json", {"fixture": True})
        tree = h.TreeCapture(root)
        write(path, {"fixture": False})
        with self.assertRaises(ValueError):
            tree.recheck()
        tree = h.TreeCapture(root)
        write(root / "extra", b"extra")
        with self.assertRaises(ValueError):
            tree.recheck()
        (root / "extra").unlink()
        tree = h.TreeCapture(root)
        os.replace(write(self.base / "replacement", path.read_bytes()), path)
        with self.assertRaises(ValueError):
            tree.recheck()

    def test_nonordinary_evidence_and_output_overlap_rejected(self):
        root = self.folder("evidence")
        target = write(root / "file", b"fixture")
        (root / "link").symlink_to(target)
        with self.assertRaises(ValueError):
            h.TreeCapture(root)
        with self.assertRaises(ValueError):
            c.fresh_directory(root / "new", (root,))


class OriginalCommandControls(Area):
    def test_real_harmless_command_and_exact_return_fields(self):
        session = self.session()
        controls, temporary = self.folder("controls"), self.folder("temporary")
        result, item = h.run_original(session, "tools/safe_fixture.py", [], controls, "safe", temporary)
        self.assertEqual(result["returncode"], 0)
        self.assertEqual(item.path, controls / "safe-result.json")
        h.check_original_result(session, result, "tools/safe_fixture.py", [], controls, "safe", temporary)
        for value in (False, 0.0, 1, None):
            altered = copy.deepcopy(result)
            altered["returncode"] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                h.check_original_result(session, altered, "tools/safe_fixture.py", [], controls, "safe", temporary)
        altered = copy.deepcopy(result)
        altered["command"].append("--different")
        with self.assertRaises(ValueError):
            h.check_original_result(session, altered, "tools/safe_fixture.py", [], controls, "safe", temporary)
        altered = copy.deepcopy(result)
        altered["original_inner_limits"]["G3_consumer_and_bridge"]["wall_seconds"] = 21
        with self.assertRaises(ValueError):
            h.check_original_result(session, altered, "tools/safe_fixture.py", [], controls, "safe", temporary)

    def test_real_command_failure_is_recorded_not_success(self):
        session = self.session()
        controls, temporary = self.folder("controls"), self.folder("temporary")
        with self.assertRaises(ValueError):
            h.run_original(session, "tools/refused_fixture.py", [], controls, "refused", temporary)
        value = c.document((controls / "refused-result.json").read_bytes())
        self.assertEqual(value["returncode"], 7)
        self.assertEqual(value["status"], "RETURNED")
        self.assertTrue((controls / "refused-intent.json").is_file())
        self.assertFalse((controls / "controller.json").exists())

    def test_original_output_inode_drift_rejected(self):
        session = self.session()
        controls, temporary = self.folder("controls"), self.folder("temporary")
        result, _ = h.run_original(session, "tools/safe_fixture.py", [], controls, "safe", temporary)
        path = controls / "safe.stdout"
        os.replace(write(self.base / "replacement", path.read_bytes()), path)
        with self.assertRaises(ValueError):
            h.check_original_result(session, result, "tools/safe_fixture.py", [], controls, "safe", temporary)


class SchemaIdentityControls(Area):
    def test_all_explicit_report_hashes_and_original_pairing(self):
        session = self.session()
        args, inputs = self.inputs(session)
        inputs.recheck()
        altered = copy.deepcopy(args)
        altered.input_consumer_report_sha256 = "0" * 64
        with self.assertRaises(ValueError):
            q.input_bindings(session, altered, schemas=True)
        other = self.folder("wrong-bridge-location")
        shutil.copyfile(args.input_bridge / "bridge.json", other / "bridge.json")
        altered = copy.deepcopy(args)
        altered.input_bridge = other
        with self.assertRaises(ValueError):
            q.input_bindings(session, altered, schemas=True)

    def test_complete_schema_domain_and_frozen_bindings(self):
        session = self.session()
        _args, inputs = self.inputs(session)
        value = copy.deepcopy(inputs.record())
        del value["schemas"]["verify"]
        with self.assertRaises(ValueError):
            q.inputs_from_record(session, value)
        value = copy.deepcopy(inputs.record())
        value["schemas"]["other"] = value["schemas"]["input"]
        with self.assertRaises(ValueError):
            q.inputs_from_record(session, value)
        inputs.predecessors["object"]["report_sha256"] = "1" * 64
        with self.assertRaises(ValueError):
            inputs.recheck()

    def test_actual_input_source_or_location_drift_rejected(self):
        session = self.session()
        args, inputs = self.inputs(session)
        path = args.input_consumer / "input.hepta"
        write(path, b"different complete source")
        with self.assertRaises(ValueError):
            q.input_bindings(session, args, schemas=True)
        with self.assertRaises(ValueError):
            inputs.recheck()

    def test_retained_report_same_bytes_inode_rejected(self):
        session = self.session()
        args, inputs = self.inputs(session)
        path = args.response_consumer / "report.json"
        os.replace(write(self.base / "replacement", path.read_bytes()), path)
        with self.assertRaises(ValueError):
            inputs.recheck()

    def gate_fixture(self, session, inputs, bad=None):
        """An explicit mocked admission boundary, never a native success claim."""
        calls = []
        context = types.SimpleNamespace(
            selection=types.SimpleNamespace(capture_file=lambda path, bound: c.capture_file(path, maximum=bound)),
            recheck=lambda: None)
        current = types.SimpleNamespace(BUDGETS=dict(h.G3_BUDGETS), CurrentG3=lambda *args: context)

        def admit(context, bridge, bridge_sha, consumer, consumer_sha, packer, packer_sha):
            key = next(k for k, row in inputs.schemas.items() if row["consumer_folder"] == str(consumer))
            source = (consumer / "input.hepta").read_bytes()
            image = ("synthetic-classic:" + key).encode()
            value = {
                "all_160_predecessor_calls_admitted": True, "classic_entry_offset": 0,
                "image_sha256": c.digest(image), "source_sha256": c.digest(source),
                "object_report_sha256": inputs.predecessors["object"]["report_sha256"],
                "packer_report_sha256": packer_sha, "bridge_report_sha256": bridge_sha,
            }
            calls.append((key, str(bridge), bridge_sha, str(consumer), consumer_sha, str(packer), packer_sha))
            if bad is not None:
                bad(key, value)
            return image, value, (context, c.capture_file(bridge / "bridge.json", maximum=2 << 20))

        return types.SimpleNamespace(current=lambda: current, admit_bridge=admit), calls

    def test_original_admission_called_for_all_three_ordered_subjects(self):
        session = self.session()
        _args, inputs = self.inputs(session)
        gate, calls = self.gate_fixture(session, inputs)
        with patch.object(q, "original_bridge", return_value=gate):
            images, details, retained = q.admit_schemas(session, inputs, self.base)
        self.assertEqual(list(images), ["input", "response", "verify"])
        self.assertEqual([row[0] for row in calls], ["input", "response", "verify"])
        self.assertEqual(set(details), set(h.SCHEMAS))
        self.assertTrue(retained)

    def test_declared_object_directory_must_match_original_consumer(self):
        session = self.session()
        args, _inputs = self.inputs(session)
        copied = self.folder("same-report-different-object-directory")
        write(copied / "report.json", (args.object / "report.json").read_bytes())
        changed = copy.deepcopy(args)
        changed.object = copied
        inputs = q.input_bindings(session, changed, schemas=True)
        gate, calls = self.gate_fixture(session, inputs)
        with patch.object(q, "original_bridge", return_value=gate):
            with self.assertRaisesRegex(ValueError, "object directory differs"):
                q.admit_schemas(session, inputs, self.base)
        self.assertEqual([row[0] for row in calls], ["input"])

    def test_wrong_original_admission_identity_has_no_fallback(self):
        session = self.session()
        _args, inputs = self.inputs(session)
        for field, value in (("object_report_sha256", "0" * 64), ("source_sha256", "1" * 64),
                             ("image_sha256", "2" * 64), ("all_160_predecessor_calls_admitted", 1),
                             ("classic_entry_offset", 16)):
            def alter(key, row, field=field, value=value):
                if key == "input":
                    row[field] = value
            gate, calls = self.gate_fixture(session, inputs, alter)
            with self.subTest(field=field), patch.object(q, "original_bridge", return_value=gate):
                with self.assertRaises(ValueError):
                    q.admit_schemas(session, inputs, self.base)
            self.assertEqual(len(calls), 1)

    def test_last_admission_same_bytes_source_replacement_refused(self):
        session = self.session()
        _args, inputs = self.inputs(session)
        def alter(key, _row):
            if key == "verify":
                path = session.source.root / "examples/hia_bootstrap/agent_schema.hepta"
                os.replace(write(self.base / "replacement", path.read_bytes()), path)
        gate, calls = self.gate_fixture(session, inputs, alter)
        with patch.object(q, "original_bridge", return_value=gate), self.assertRaises(ValueError):
            q.admit_schemas(session, inputs, self.base)
        self.assertEqual(len(calls), 3)


class ComponentShapeControls(Area):
    def stdio_fixture(self):
        root = self.folder("fixture-source")
        entries = {}
        names = {"selfhost", *h.compiled_names("stdio"), *(name for name, _ in h.SCHEMAS.values())}
        paths = {"tools/fixture.py", "hepta/fixture.py", "tests/fixture.py",
                 "docs/HIA_SELFHOST_CORE_SUPPORT.json", "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json"}
        paths.update("examples/hia_bootstrap/" + name + ".hepta" for name in names)
        for name in paths:
            raw = ("synthetic source " + name).encode()
            path = write(root / name, raw)
            entries[name] = c.capture_file(path).public()
        session = types.SimpleNamespace(source=types.SimpleNamespace(root=root, entries=entries))
        folder = self.folder("stdio")
        write(folder / "compiled/B1.image.bin", b"fixture-compiler")
        write(folder / "compiled/B2.image.bin", b"fixture-compiler")
        compiler_sha = c.digest(b"fixture-compiler")
        generations = []
        for index in range(3):
            row = {"synthetic_fixture": "B" + str(index)}
            write(folder / "compiled" / ("B" + str(index) + ".receipt.json"), row)
            generations.append(row)
        compiled = {}
        for name in h.compiled_names("stdio"):
            raw = ("synthetic-image:" + name).encode()
            target = write(folder / "compiled" / (name + ".image.bin"), raw)
            source = (root / "examples/hia_bootstrap" / (name + ".hepta")).read_bytes()
            write(folder / "compiled" / (name + ".input.bin"), source)
            row = {"status": "returned", "abi_status": 0, "source_unchanged": True,
                   "forbidden_compiler_modules_loaded": [], "produced_image": str(target),
                   "produced_bytes": len(raw), "produced_sha256": c.digest(raw),
                   "input_sha256": c.digest(source), "artifact_sha256": compiler_sha}
            write(folder / "compiled" / (name + ".receipt.json"), row)
            compiled[name] = row
        products = {}
        for key, name in h.component_products("stdio").items():
            raw = ("synthetic-ELF:" + name).encode()
            target = write(folder / "packed" / name, raw)
            receipt = {"status": "returned", "abi_status": 0, "core_u32": len(raw),
                       "source_unchanged": True, "forbidden_compiler_modules_loaded": []}
            write(folder / "packed" / ("pack-" + key + ".receipt.json"), receipt)
            write(folder / "packed" / ("pack-" + key + ".output.bin"), raw)
            products[key] = {"path": str(target), "bytes": len(raw), "sha256": c.digest(raw),
                             "packing_receipt": receipt}
        report = {
            "schema": h.COMPONENTS["stdio"][2], "complete": True, "tests": 26,
            "source_root": str(root), "whole_controller_qualified": False,
            "full_cold_chain_qualified": False, "production_activated": False,
            "source_inputs": {path: {"bytes": entries[path]["physical"]["size"], "sha256": entries[path]["sha256"]}
                              for path in h.component_sources(session, "stdio")},
            "compiler_generations": generations, "compilation_receipts": compiled, "products": products,
            **{key: [] for key in ("skipped", "errors", "failures", "expected_failures", "unexpected_successes")},
        }
        write(folder / "REPORT.json", report)
        return session, folder, report

    def test_full_declared_source_product_image_and_receipt_domain(self):
        session, folder, report = self.stdio_fixture()
        _value, products, captures, tree = h.component_report(session, "stdio", folder)
        self.assertEqual(set(products), set(h.component_products("stdio").values()))
        self.assertTrue(captures)
        tree.recheck()
        for key in ("source_inputs", "products", "compilation_receipts"):
            altered = copy.deepcopy(report)
            altered[key].pop(next(iter(altered[key])))
            write(folder / "REPORT.json", altered)
            with self.subTest(key=key), self.assertRaises(ValueError):
                h.component_report(session, "stdio", folder)
        write(folder / "REPORT.json", report)

    def test_false_or_noninteger_success_and_missing_case_refused(self):
        session, folder, report = self.stdio_fixture()
        for key, value in (("complete", 1), ("tests", 26.0), ("tests", True),
                           ("skipped", [["case", "skip"]]), ("production_activated", True)):
            altered = copy.deepcopy(report)
            altered[key] = value
            write(folder / "REPORT.json", altered)
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                h.component_report(session, "stdio", folder)

    def test_original_pack_receipt_cannot_differ_from_summary(self):
        session, folder, _report = self.stdio_fixture()
        path = folder / "packed/pack-mcp-request.receipt.json"
        row = c.document(path.read_bytes())
        row["abi_status"] = 1
        write(path, row)
        with self.assertRaises(ValueError):
            h.component_report(session, "stdio", folder)


class InstallerReconciliationControls(Area):
    def fixture(self):
        stage, positive, negative = (self.folder(name) for name in ("release", "action", "action_refusals"))
        for name in (*h.ROLES, *h.TOOLS, h.INSTALLER):
            path = write(stage / name, ("synthetic bytes: " + name).encode())
            path.chmod(0o400 if name == h.CATALOG else 0o500)
        rolepins = {name: c.digest((stage / name).read_bytes()) for name in h.ROLES}
        toolpins = {name: c.digest((stage / name).read_bytes()) for name in h.TOOLS}
        package = c.digest(b"synthetic package identity; not native evidence")
        manifest = c.canonical({"schema": "hepta.hia.mcp.controller.v26", "files": rolepins})
        installed = positive / "controller" / package
        installed.mkdir(mode=0o700, parents=True)
        for name in h.ROLES:
            write(installed / name, (stage / name).read_bytes())
        write(installed / "hia-controller.json", manifest)
        (positive / "scratch").mkdir(mode=0o700)
        write(positive / "stdout.bin", struct.pack("<8sQQ32s32sQ", b"HIACTO01", 26, 20,
              bytes.fromhex(package), bytes.fromhex(c.digest(manifest)), 0))
        write(positive / "stderr.bin", b"")
        executed = [str(i) + ' execveat(3, "", ["fixture"], [], AT_EMPTY_PATH) = 0' for i in range(87)]
        write(positive / "trace.log", ("\n".join(executed) + "\n").encode())
        installer_sha = c.digest((stage / h.INSTALLER).read_bytes())
        a_report = {
            "status": "passed", "rc": 0, "stdout_bytes": 96, "stderr_bytes": 0,
            "scratch_empty": True, "independent_inventory_matches": True,
            "component_sha256": installer_sha, "roles": rolepins,
            "tools": [{"path": str(stage / name), "sha256": toolpins[name]} for name in h.TOOLS],
            "controller_package_sha256": package, "controller_manifest_sha256": c.digest(manifest),
            "exec_records": executed,
        }
        write(positive / "qualification.json", a_report)
        cases = []
        for name, code in sorted(a.refusal_domain().items()):
            (negative / name / "controller").mkdir(mode=0o700, parents=True)
            row = {"case": name, "rc": code, "stdout_bytes": 0, "stderr_bytes": 0, "published_entries": 0}
            if name == "bound_wrong_protocol":
                write(negative / name / "trace.log", b'execveat(3, "", [], [], 0) = 0\nexecveat(4, "", [], [], 0) = 0\n')
                row["actual_native_child_exec"] = 2
            cases.append(row)
        b_report = {"status": "passed", "count": 36, "component_sha256": installer_sha, "cases": cases}
        write(negative / "report.json", b_report)
        return stage, positive, negative, installed, a_report, b_report

    def test_complete_original_inventory_and_refusal_domain(self):
        stage, positive, negative, _installed, _a_report, _b_report = self.fixture()
        result, captures = a.check_installation(stage, positive, negative)
        self.assertEqual(result["installed_files"], 20)
        self.assertEqual(result["positive_exec_records"], 87)
        self.assertEqual(result["refusal_cases"], 36)
        self.assertEqual(len(result["stage_pins"]), 23)
        h.recheck_all(captures)

    def test_missing_or_extra_role_refused_before_staging(self):
        sources = {}
        for name in (*h.ROLES, *h.TOOLS, h.INSTALLER):
            sources[name] = c.capture_file(write(self.base / ("input-" + name), b"synthetic"))
        missing = dict(sources)
        missing.pop("hia-job-entry")
        for i, value in enumerate((missing, {**sources, "extra": next(iter(sources.values()))})):
            stage = self.folder("stage" + str(i))
            with self.assertRaises(ValueError):
                a.stage_inputs(value, stage)
            self.assertEqual(list(stage.iterdir()), [])

    def test_wrong_installation_receipt_or_exec_count_refused(self):
        stage, positive, negative, _installed, report, _negative = self.fixture()
        wrong = copy.deepcopy(report)
        wrong["controller_package_sha256"] = "0" * 64
        write(positive / "qualification.json", wrong)
        with self.assertRaises(ValueError):
            a.check_installation(stage, positive, negative)
        write(positive / "qualification.json", report)
        write(positive / "trace.log", ("\n".join(report["exec_records"][:-1]) + "\n").encode())
        with self.assertRaises(ValueError):
            a.check_installation(stage, positive, negative)

    def test_refusal_omission_duplicate_wrong_code_or_publication_refused(self):
        stage, positive, negative, _installed, _report, original = self.fixture()
        variants = []
        missing = copy.deepcopy(original)
        missing["cases"].pop()
        variants.append(missing)
        duplicate = copy.deepcopy(original)
        duplicate["cases"][-1] = duplicate["cases"][0]
        variants.append(duplicate)
        bad = copy.deepcopy(original)
        bad["cases"][0]["rc"] = 0
        variants.append(bad)
        boolean = copy.deepcopy(original)
        boolean["cases"][0]["stdout_bytes"] = False
        variants.append(boolean)
        for i, value in enumerate(variants):
            write(negative / "report.json", value)
            with self.subTest(variant=i), self.assertRaises(ValueError):
                a.check_installation(stage, positive, negative)
        write(negative / "report.json", original)
        write(negative / original["cases"][0]["case"] / "controller" / "published", b"unexpected")
        with self.assertRaises(ValueError):
            a.check_installation(stage, positive, negative)

    def test_changed_installed_bytes_or_extra_member_refused(self):
        stage, positive, negative, installed, _report, _negative = self.fixture()
        path = installed / h.ROLES[0]
        raw = path.read_bytes()
        write(path, b"changed")
        with self.assertRaises(ValueError):
            a.check_installation(stage, positive, negative)
        write(path, raw)
        write(installed / "extra", b"extra")
        with self.assertRaises(ValueError):
            a.check_installation(stage, positive, negative)

    def test_budgets_and_scope_do_not_collapse_distinct_profiles(self):
        self.assertEqual(len(h.ROLES), 19)
        self.assertEqual(len(set(h.ROLES) | set(h.TOOLS) | {h.INSTALLER}), 23)
        self.assertEqual(h.BUDGETS["G3_consumer_and_bridge"], {"wall_seconds": 20, "CPU_seconds": 10, "cleanup_seconds": 3})
        self.assertEqual(h.BUDGETS["full62_package_reference"], {"wall_seconds": 120, "CPU_seconds": 10, "cleanup_seconds": 3})
        self.assertFalse(h.BUDGETS["component_default"]["separate_cleanup_seconds_asserted_here"])
        self.assertEqual(h.BUDGETS["installer_positive"], {"request_seconds": 90, "subprocess_seconds": 120})
        self.assertEqual(h.BUDGETS["installer_refusal"], {"request_seconds": 30, "subprocess_seconds": 40})


class CurrentCLIInterfaceControls(Area):
    """Real argument parsing and harmless CLI failures; no HIA/native admission."""
    def arguments(self, entry):
        action = "components" if entry is a else "build-missing"
        options = [
            action, "--root", str(self.base / "unread-source"),
            "--expected-head", "1" * 40, "--expected-tree", "2" * 40,
            "--output", str(self.base / "new-output"),
        ]
        if entry is q:
            for name in q.PREDECESSORS:
                flag = name.replace("_", "-")
                options.extend(("--" + flag, str(self.base / ("unread-" + flag)),
                                "--" + flag + "-report-sha256", "3" * 64))
        options.append("--allow-private-local-controller-" +
                       ("install" if entry is a else "qualification"))
        return options

    def before_preflight(self, entry, arguments):
        stop = RuntimeError("source control stops at product preflight")
        stream = io.StringIO()
        with patch.object(sys, "argv", [entry.__file__, *arguments]), \
                patch.object(h, "check_cli"), \
                patch.object(h.os, "umask", return_value=0o077), \
                patch.object(h.Session, "open", side_effect=stop) as opened, \
                contextlib.redirect_stderr(stream):
            try:
                entry.main()
            except BaseException as error:
                return error, stream.getvalue(), opened.call_count, stop
        self.fail("CLI unexpectedly returned beyond mocked product preflight")

    def test_exact_options_reach_preflight_once_with_fresh_parse_state(self):
        for entry in (a, q):
            for _ in range(2):
                error, output, count, stop = self.before_preflight(entry, self.arguments(entry))
                self.assertIs(error, stop)
                self.assertEqual((output, count), ("", 1))

    def test_abbreviated_identity_and_authorization_refused_before_preflight(self):
        for entry in (a, q):
            for full, short in (
                ("--root", "--roo"), ("--expected-head", "--expected-he"),
                ("--expected-tree", "--expected-tr"), ("--output", "--out"),
                (self.arguments(entry)[-1], "--allow-private-local-controller"),
            ):
                with self.subTest(entry=entry.__name__, option=short):
                    args = self.arguments(entry)
                    args[args.index(full)] = short
                    error, output, count, _ = self.before_preflight(entry, args)
                    self.assertIsInstance(error, SystemExit)
                    self.assertEqual((error.code, count), (2, 0))
                    self.assertIn("error:", output)

    def test_repeated_options_refused_without_last_value_wins(self):
        for entry in (a, q):
            args = self.arguments(entry)
            options = [(name, args[args.index(name) + 1]) for name in
                       ("--root", "--expected-head", "--expected-tree", "--output")]
            if entry is q:
                options.append(("--object-report-sha256", "3" * 64))
            for name, original in options:
                index = args.index(name)
                first_forms = (args, [*args[:index], name + "=" + original, *args[index + 2:]])
                for first in first_forms:
                    for value in (original, "different-value"):
                        for second in ([name, value], [name + "=" + value]):
                            with self.subTest(entry=entry.__name__, first=first, second=second):
                                error, output, count, _ = self.before_preflight(entry, [*first, *second])
                                self.assertIsInstance(error, SystemExit)
                                self.assertEqual((error.code, count), (2, 0))
                                self.assertIn("may be supplied only once", output)
            error, output, count, _ = self.before_preflight(entry, [*args, args[-1]])
            self.assertIsInstance(error, SystemExit)
            self.assertEqual((error.code, count), (2, 0))
            self.assertIn("may be supplied only once", output)
        # These aliases belong only to a parser fixture, not to the product CLI.
        parser = h.ExplicitArgumentParser()
        parser.add_argument("--root", "--source", dest="root")
        self.assertEqual(parser.parse_args(["--source=/first"]).root, "/first")
        self.assertEqual(parser.parse_args(["--root", "/second"]).root, "/second")
        for left, right in (("--root", "--source"), ("--source", "--root")):
            for options in ([left, "/one", right + "=/two"],
                            [left + "=/one", right, "/two"]):
                errors = io.StringIO()
                with contextlib.redirect_stderr(errors):
                    with self.assertRaises(SystemExit) as raised:
                        parser.parse_args(options)
                self.assertEqual(raised.exception.code, 2)
                self.assertIn("may be supplied only once", errors.getvalue())

    def test_unknown_missing_and_unapproved_requests_remain_refused(self):
        for entry in (a, q):
            args = self.arguments(entry)
            missing = args.copy()
            start = missing.index("--root")
            del missing[start:start + 2]
            for values in ([*args, "--not-a-current-option"], missing, ["invalid-action", *args[1:]]):
                error, _, count, _ = self.before_preflight(entry, values)
                self.assertIsInstance(error, SystemExit)
                self.assertEqual((error.code, count), (2, 0))
            error, _, count, _ = self.before_preflight(entry, args[:-1])
            self.assertIsInstance(error, ValueError)
            self.assertEqual(count, 0)
            self.assertIn("explicit private local controller", str(error))

    def test_cli_failure_summary_preserves_exception_and_unknown_cleanup(self):
        for original in (ValueError("explicit input refused"), KeyboardInterrupt("fixture interrupt")):
            def failed():
                raise original
            output = io.StringIO()
            with contextlib.redirect_stderr(output):
                with self.assertRaises(type(original)) as raised:
                    h.run_cli(failed)
            self.assertIs(raised.exception, original)
            self.assertTrue(output.getvalue().startswith("HIA_CURRENT_CONTROLLER_ERROR "))
            record = c.document(output.getvalue().removeprefix("HIA_CURRENT_CONTROLLER_ERROR ").encode())
            self.assertEqual(record["schema"], "hepta.audit.current-controller-cli-failure.v1")
            self.assertEqual(record["status"], "CLI_DID_NOT_COMPLETE")
            self.assertFalse(record["qualification_pass"])
            self.assertTrue(record["execution_may_have_occurred"])
            self.assertEqual(record["child_or_subtree_cleanup"], "NOT_ESTABLISHED_BY_THIS_RECORD")
            self.assertEqual(record["exception"], type(original).__name__)
            self.assertEqual(record["message"], str(original))
        original = ValueError("must survive a failed stderr write")
        broken = types.SimpleNamespace(write=lambda _value: (_ for _ in ()).throw(OSError("closed")),
                                       flush=lambda: None)
        def failed():
            raise original
        with patch.object(sys, "stderr", broken):
            with self.assertRaises(ValueError) as raised:
                h.run_cli(failed)
        self.assertIs(raised.exception, original)

    def test_success_and_argparse_exit_do_not_gain_failure_records(self):
        output = io.StringIO()
        marker = object()
        with contextlib.redirect_stderr(output):
            self.assertIs(h.run_cli(lambda: marker), marker)
            for code in (0, 2):
                original = SystemExit(code)
                def ended():
                    raise original
                with self.assertRaises(SystemExit) as raised:
                    h.run_cli(ended)
                self.assertIs(raised.exception, original)
        self.assertEqual(output.getvalue(), "")
        for entry in (a, q):
            for flag in ("--help", "-h"):
                help_text = io.StringIO()
                with contextlib.redirect_stdout(help_text):
                    error, errors, count, _ = self.before_preflight(entry, [flag])
                self.assertIsInstance(error, SystemExit)
                self.assertEqual((error.code, errors, count), (0, "", 0))
                self.assertIn("--expected-head", help_text.getvalue())
                self.assertIn(self.arguments(entry)[-1], help_text.getvalue())

    def test_interrupt_with_live_harmless_child_keeps_cleanup_unknown(self):
        # Test-only child; explicit cleanup below is not performed by run_cli.
        child = subprocess.Popen(
            [sys.executable, "-I", "-B", "-c",
             'import sys; print("ready", flush=True); sys.stdin.buffer.read(1)'],
            cwd=self.base, env={"PATH": os.defpath, "LC_ALL": "C"},
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            with selectors.DefaultSelector() as selected:
                selected.register(child.stdout, selectors.EVENT_READ)
                self.assertTrue(selected.select(5), "harmless child did not reach its ready point")
            self.assertEqual(child.stdout.readline(), b"ready\n")
            self.assertIsNone(child.poll())
            original = KeyboardInterrupt("source-control interruption after child start")
            def interrupted():
                raise original
            stream = io.StringIO()
            with contextlib.redirect_stderr(stream):
                with self.assertRaises(KeyboardInterrupt) as raised:
                    h.run_cli(interrupted)
            self.assertIs(raised.exception, original)
            self.assertIsNone(child.poll(), "CLI failure reporting must not invent or perform cleanup")
            event = stream.getvalue()
            self.assertTrue(event.startswith("HIA_CURRENT_CONTROLLER_ERROR "))
            record = c.document(event.removeprefix("HIA_CURRENT_CONTROLLER_ERROR ").encode())
            self.assertTrue(record["execution_may_have_occurred"])
            self.assertEqual(record["child_or_subtree_cleanup"], "NOT_ESTABLISHED_BY_THIS_RECORD")
            self.assertFalse(record["qualification_pass"])
        finally:
            try:
                child.communicate(b"x", timeout=3)
            except subprocess.TimeoutExpired:
                child.kill()
                child.communicate(timeout=3)
                raise
        self.assertEqual(child.returncode, 0)

    def test_real_cli_preflight_failure_described_without_dispatch_or_output(self):
        for entry in (a, q):
            result = subprocess.run(
                [sys.executable, "-I", "-B", entry.__file__, *self.arguments(entry)],
                cwd=self.base, env={"PATH": os.defpath, "LC_ALL": "C", "PYTHONDONTWRITEBYTECODE": "1"},
                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                timeout=10, check=False)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(result.stdout, b"")
            marker = b"HIA_CURRENT_CONTROLLER_ERROR "
            self.assertIn(b"Traceback (most recent call last):", result.stderr)
            records = [c.document(line[len(marker):]) for line in result.stderr.splitlines()
                       if line.startswith(marker)]
            self.assertEqual(len(records), 1)
            self.assertEqual(records[0]["status"], "CLI_DID_NOT_COMPLETE")
            self.assertEqual(records[0]["exception"], "FileNotFoundError")
            self.assertFalse(records[0]["qualification_pass"])
            self.assertTrue(records[0]["execution_may_have_occurred"])
            self.assertEqual(records[0]["child_or_subtree_cleanup"], "NOT_ESTABLISHED_BY_THIS_RECORD")
            self.assertFalse((self.base / "new-output").exists())

    def test_existing_output_refused_without_overwriting_original_evidence(self):
        root, head, tree = self.source()
        output = self.folder("retained-output")
        write(output / "original.json", {"retained": True})
        retained = h.TreeCapture(output)
        args = ["components", "--root", str(root), "--expected-head", head,
                "--expected-tree", tree, "--output", str(output),
                "--allow-private-local-controller-install"]
        error_stream = io.StringIO()
        with patch.object(sys, "argv", [a.__file__, *args]), \
                patch.object(h, "check_cli"), \
                patch.object(h.os, "umask", return_value=0o077), \
                patch.object(h, "run_original", side_effect=AssertionError("unexpected dispatch")) as dispatch, \
                contextlib.redirect_stderr(error_stream):
            with self.assertRaisesRegex(ValueError, "output must be absent"):
                h.run_cli(a.main)
        dispatch.assert_not_called()
        retained.recheck()
        self.assertEqual({p.name for p in output.iterdir()}, {"original.json"})
        self.assertTrue(error_stream.getvalue().startswith("HIA_CURRENT_CONTROLLER_ERROR "))
        record = c.document(error_stream.getvalue().removeprefix("HIA_CURRENT_CONTROLLER_ERROR ").encode())
        self.assertEqual(record["status"], "CLI_DID_NOT_COMPLETE")


if __name__ == "__main__":
    os.umask(0o077)
    unittest.main(verbosity=2)

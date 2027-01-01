"""Source-only controls for explicit current MCP readmission.

Git and files below are real, private temporary fixtures. Package headers and
the discovery transport are test doubles, never native-qualification evidence.
No HIA image, strace process, service or Worker is run by this suite.
"""
from __future__ import annotations

import ast
from dataclasses import replace
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "experiments/hia_mcp_native_rebuild"


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    sys.modules[name] = value
    spec.loader.exec_module(value)
    return value


r = module("_test_current_mcp_readmit", HERE / "readmit_current.py")
d = module("_test_current_mcp_discovery", HERE / "discovery_current.py")
c = r.c


def write(path, raw, mode=0o600):
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    path.write_bytes(raw)
    path.chmod(mode)


def commit(root):
    c.git(root, "add", "--all")
    c.git(root, "-c", "user.name=HIA source control", "-c", "user.email=source-control@example.invalid",
          "commit", "-qm", "private source-only control")
    return c.git(root, "rev-parse", "HEAD").strip().decode(), c.git(root, "rev-parse", "HEAD^{tree}").strip().decode()


class SourceCustodyControls(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-current-source-control-")
        self.addCleanup(self.temporary.cleanup)
        self.base = Path(self.temporary.name)
        self.root = self.base / "source"
        self.root.mkdir(mode=0o700)
        c.git(self.root, "init", "-q")
        write(self.root / "plain.txt", b"complete original bytes\n")
        write(self.root / "entry", b"#!/bin/sh\nexit 0\n", 0o700)
        os.symlink("plain.txt", self.root / "reference")
        self.head, self.tree = commit(self.root)

    def test_real_raw_git_and_source_capture(self):
        value = c.SourceCapture(self.root, self.head, self.tree)
        self.assertEqual(c.object_id("commit", value.commit_raw), self.head)
        self.assertEqual(c.object_id("tree", value.tree_raw), self.tree)
        self.assertEqual(value.entries["entry"]["git_mode"], "100755")
        self.assertEqual(value.entries["reference"]["git_mode"], "120000")
        value.recheck()

    def test_wrong_full_head_and_tree_refuse(self):
        for head, tree, message in (("f" * 40, self.tree, "HEAD"),
                                    (self.head, "f" * 40, "tree")):
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                c.SourceCapture(self.root, head, tree)

    def test_assume_unchanged_does_not_hide_changed_bytes(self):
        c.git(self.root, "update-index", "--assume-unchanged", "plain.txt")
        write(self.root / "plain.txt", b"changed bytes hidden from status\n")
        self.assertEqual(c.git(self.root, "status", "--porcelain=v1"), b"")
        with self.assertRaisesRegex(ValueError, "raw Git tree"):
            c.SourceCapture(self.root, self.head, self.tree)

    def test_same_bytes_new_inode_refuses_recheck(self):
        value = c.SourceCapture(self.root, self.head, self.tree)
        old = self.root / "plain.txt"
        other = self.base / "replacement"
        write(other, old.read_bytes())
        os.replace(other, old)
        self.assertEqual(c.git(self.root, "status", "--porcelain=v1"), b"")
        with self.assertRaisesRegex(ValueError, "custody"):
            value.recheck()

    def test_mode_and_symlink_changes_refuse(self):
        value = c.SourceCapture(self.root, self.head, self.tree)
        (self.root / "plain.txt").chmod(0o700)
        with self.assertRaises(ValueError):
            value.recheck()
        (self.root / "plain.txt").chmod(0o600)
        (self.root / "reference").unlink()
        os.symlink("entry", self.root / "reference")
        with self.assertRaises(ValueError):
            c.SourceCapture(self.root, self.head, self.tree)

    def test_missing_raw_blob_refuses_even_with_working_file(self):
        value = c.SourceCapture(self.root, self.head, self.tree)
        oid = value.entries["plain.txt"]["git_blob_id"]
        (self.root / ".git/objects" / oid[:2] / oid[2:]).unlink()
        with self.assertRaisesRegex(ValueError, "Git"):
            c.SourceCapture(self.root, self.head, self.tree)

    def test_alternate_and_promisor_refuse(self):
        alternate = self.root / ".git/objects/info/alternates"
        write(alternate, b"")
        with self.assertRaisesRegex(ValueError, "alternate"):
            c.SourceCapture(self.root, self.head, self.tree)
        alternate.unlink()
        c.git(self.root, "config", "remote.untrusted.promisor", "true")
        with self.assertRaisesRegex(ValueError, "promisor"):
            c.SourceCapture(self.root, self.head, self.tree)

    def test_hardlink_and_symlink_evidence_refuse(self):
        original = self.base / "original.json"
        write(original, b"{}\n")
        linked = self.base / "hard.json"
        os.link(original, linked)
        with self.assertRaisesRegex(ValueError, "one link"):
            c.capture_file(original)
        linked.unlink()
        alias = self.base / "alias.json"
        alias.symlink_to(original)
        with self.assertRaises(ValueError):
            c.capture_file(alias)

    def test_real_file_hash_and_parent_relocation_refuse(self):
        folder = self.base / "evidence"
        folder.mkdir(mode=0o700)
        path = folder / "report.json"
        write(path, b'{"kind":"source-only"}\n')
        with self.assertRaisesRegex(ValueError, "SHA256"):
            c.pinned_file(path, "0" * 64, 4096)
        record = c.capture_file(path)
        folder.rename(self.base / "moved-evidence")
        with self.assertRaises((ValueError, OSError)):
            record.recheck()

    def test_duplicate_json_and_bool_identity_fields_refuse(self):
        with self.assertRaisesRegex(ValueError, "duplicate"):
            c.document(b'{"a":1,"a":2}')
        with self.assertRaises(ValueError):
            c.Expected(True, self.tree, "0" * 64, "0" * 64, "0" * 64,
                       tuple((name, "0" * 64) for name in c.FAMILIES),
                       tuple((name, "0" * 64) for name in c.FAMILIES))


class FileCaptureRaceControls(unittest.TestCase):
    """Real replacement at open, bounded independently of the source gate."""

    def assert_replacement_refused(self, kind):
        child_source = r"""
import errno
import importlib.util
import os
from pathlib import Path
import sys

contract, target, replacement = (Path(value) for value in sys.argv[1:])
name = "_hia_current_capture_race_child"
spec = importlib.util.spec_from_file_location(name, contract)
module = importlib.util.module_from_spec(spec)
sys.modules[name] = module
spec.loader.exec_module(module)
original_open = module.os.open
opened = []
swapped = False

def open_after_replacement(path, flags, *args, **kwargs):
    global swapped
    if Path(path) != target or swapped:
        raise AssertionError("unexpected open in single-file custody control")
    os.replace(replacement, target)
    swapped = True
    descriptor = original_open(path, flags, *args, **kwargs)
    opened.append(descriptor)
    return descriptor

module.os.open = open_after_replacement
try:
    module.capture_file(target)
except ValueError as error:
    if str(error) != "file changed before opening":
        raise
else:
    raise AssertionError("replacement file was admitted")
finally:
    module.os.open = original_open

if not swapped or len(opened) != 1:
    raise AssertionError("the actual replacement descriptor was not observed")
try:
    os.fstat(opened[0])
except OSError as error:
    if error.errno != errno.EBADF:
        raise
else:
    raise AssertionError("refused descriptor was not closed")
print("REPLACEMENT_REFUSED_DESCRIPTOR_CLOSED")
"""
        with tempfile.TemporaryDirectory(prefix="hia-current-open-race-") as temporary:
            base = Path(temporary)
            target, replacement = base / "original", base / "replacement"
            write(target, b"complete original bytes\n")
            if kind == "fifo":
                os.mkfifo(replacement, 0o600)
            elif kind == "same-bytes":
                write(replacement, target.read_bytes())
                self.assertNotEqual(target.stat().st_ino, replacement.stat().st_ino)
            else:
                self.fail("unknown replacement control")
            process = subprocess.Popen(
                [sys.executable, "-I", "-B", "-c", child_source,
                 str(HERE / "current_contract.py"), str(target), str(replacement)],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
            try:
                stdout, stderr = process.communicate(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                stdout, stderr = process.communicate()
                self.fail("capture blocked before custody rejection: "
                          + repr((kind, stdout, stderr)))
            self.assertEqual(process.returncode, 0, repr((stdout, stderr)))
            self.assertEqual(stdout, b"REPLACEMENT_REFUSED_DESCRIPTOR_CLOSED\n")
            self.assertEqual(stderr, b"")

    def test_fifo_replacement_before_open_refuses_without_blocking(self):
        self.assert_replacement_refused("fifo")

    def test_same_bytes_inode_replacement_before_open_refuses_and_closes(self):
        self.assert_replacement_refused("same-bytes")


class HeaderFixture:
    """Real Git and real files; intentionally NOT a successful native package."""
    def __init__(self, base):
        self.root, self.work = base / "source", base / "original-build"
        self.root.mkdir(mode=0o700)
        self.work.mkdir(mode=0o700)
        c.git(self.root, "init", "-q")
        builder = b"# Source-only immutable builder fixture; never executed.\n"
        write(self.root / "experiments/hia_mcp_native_rebuild/build.py", builder)
        write(self.root / "experiments/hia_current_mcp_package/package_admission.py",
              b"# Source-only gate identity fixture; never imported.\n")
        roles, files = {}, {}
        for index in range(62):
            name = "examples/hia_bootstrap/source_" + str(index).zfill(2) + ".hepta"
            raw = ("source-only fixture " + str(index) + "\n").encode()
            write(self.root / name, raw)
            roles["role_" + str(index)] = name
            files[name] = {"sha256": c.digest(raw)}
        roles["shared_role_62"] = roles["role_0"]
        roles["shared_role_63"] = roles["role_1"]
        write(self.root / "docs/HIA_MCP_CURRENT_AUTHOR_SOURCES_V1.json",
              c.canonical({"author_closure": {"roles": roles}, "files": files}))
        self.head, self.tree = commit(self.root)
        consumers = {}
        for name in sorted(files):
            stem = Path(name).stem
            consumer, bridge = self.work / stem, self.work / (stem + "-bridge")
            consumer.mkdir(mode=0o700)
            bridge.mkdir(mode=0o700)
            consumers[name] = {"source_sha256": files[name]["sha256"], "consumer_folder": str(consumer),
                               "bridge_folder": str(bridge), "consumer_report_sha256": "1" * 64,
                               "bridge_report_sha256": "2" * 64}
        self.manifest = {"schema": "hepta.audit.current-mcp-package-inputs.v1",
                         "source_root": str(self.root), "consumers": consumers}
        for name in ("baseline", "generations", "object", "slot_packer"):
            folder = base / name
            folder.mkdir(mode=0o700)
            self.manifest[name] = {"folder": str(folder), "report_sha256": "3" * 64}
        products = {}
        self.call_pins, self.product_pins = [], []
        for name in c.FAMILIES:
            raw = ("UNEXECUTED_UNIT_FIXTURE_" + name).encode()
            write(self.work / "products" / c.PRODUCT_FILES[name], raw)
            case = {"schema": "hepta.audit.current-mcp-package-native-call.v1",
                    "status": "NATIVE_MCP_PACKER_CASE_OBSERVED", "family": name, "case": "complete",
                    "assembled_ELF_executed": False, "fixture_only": True}
            case_raw = c.canonical(case)
            write(self.work / "products" / name / "case-000/native-result.json", case_raw)
            self.call_pins.append((name, c.digest(case_raw)))
            self.product_pins.append((name, c.digest(raw)))
            records = [{"case": "complete", "native_report_sha256": c.digest(case_raw), "native": case}]
            records += [{"fixture_only": True} for _ in range(c.COUNTS[name] - 1)]
            products[name] = {"file": c.PRODUCT_FILES[name], "sha256": c.digest(raw), "bytes": len(raw),
                              "ELF_executed": False, "complete_native_call_count": c.COUNTS[name],
                              "cases": records}
        self.package = {"schema": "hepta.audit.current-mcp-package.v1", "status": r.PACKAGE_STATUS,
                        "source_root": str(self.root), "target_services_executed": False, "products": products}
        self.build = {"schema": "hepta.audit.mcp-native-rebuild.v1", "head": self.head, "tree": self.tree,
                      "driver_sha256": c.digest(builder), "status": r.PACKAGE_STATUS, "failures": {},
                      "services_executed": 0, "jobs": 1, "receipts": consumers}

    def freeze(self):
        manifest_raw = c.canonical(self.manifest)
        self.package["manifest_sha256"] = c.digest(manifest_raw)
        package_raw = c.canonical(self.package)
        self.build["manifest_sha256"], self.build["package_sha256"] = c.digest(manifest_raw), c.digest(package_raw)
        build_raw = c.canonical(self.build)
        for name, raw in (("manifest.json", manifest_raw), ("products/package.json", package_raw),
                          ("build.json", build_raw)):
            write(self.work / name, raw)
        return c.Expected(self.head, self.tree, c.digest(build_raw), c.digest(manifest_raw),
                          c.digest(package_raw), tuple(self.call_pins), tuple(self.product_pins))


class CurrentBuildPreflightControls(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-current-header-control-")
        self.addCleanup(self.temporary.cleanup)
        self.base = Path(self.temporary.name)
        self.fixture = HeaderFixture(self.base)

    def test_complete_real_files_stop_at_preflight_without_native_admission(self):
        expected = self.fixture.freeze()
        with patch.object(r.runpy, "run_path", side_effect=AssertionError("preflight imported native gate")):
            value = r.preflight(self.fixture.root, self.fixture.work, expected)
        self.assertEqual(len(value.source_pins), 62)
        self.assertEqual(len(value.roles), 64)
        self.assertIsInstance(value, r.Prepared)  # This is not an Admitted result or PASS receipt.

    def test_each_explicit_report_hash_and_family_pin_refuses(self):
        expected = self.fixture.freeze()
        variants = [replace(expected, **{key: "0" * 64}) for key in ("build", "manifest", "package")]
        variants += [replace(expected, call_reports=tuple((name, "0" * 64 if name == chosen else pin)
                                                         for name, pin in expected.call_reports))
                     for chosen in c.FAMILIES]
        variants += [replace(expected, products=tuple((name, "0" * 64 if name == chosen else pin)
                                                     for name, pin in expected.products))
                     for chosen in c.FAMILIES]
        for value in variants:
            with self.subTest(expected=value), self.assertRaisesRegex(ValueError, "SHA256"):
                r.preflight(self.fixture.root, self.fixture.work, value)

    def test_omitted_source_refuses_even_when_outer_hashes_are_fresh(self):
        name = next(iter(self.fixture.manifest["consumers"]))
        del self.fixture.manifest["consumers"][name]
        expected = self.fixture.freeze()
        with self.assertRaisesRegex(ValueError, "inventory"):
            r.preflight(self.fixture.root, self.fixture.work, expected)

    def test_moved_build_refuses_even_when_every_file_byte_is_copied(self):
        expected = self.fixture.freeze()
        copied = self.base / "copied-build"
        shutil.copytree(self.fixture.work, copied)
        with self.assertRaisesRegex(ValueError, "location"):
            r.preflight(self.fixture.root, copied, expected)

    def test_wrong_count_and_bool_zero_refuse(self):
        self.fixture.build["services_executed"] = False
        expected = self.fixture.freeze()
        with self.assertRaisesRegex(ValueError, "build receipt"):
            r.preflight(self.fixture.root, self.fixture.work, expected)
        self.fixture.build["services_executed"] = 0
        self.fixture.package["products"]["audit"]["complete_native_call_count"] = 26
        expected = self.fixture.freeze()
        with self.assertRaisesRegex(ValueError, "count"):
            r.preflight(self.fixture.root, self.fixture.work, expected)

    def test_original_package_gate_is_called_and_refusal_has_no_fallback(self):
        expected = self.fixture.freeze()
        prepared = r.preflight(self.fixture.root, self.fixture.work, expected)
        scratch = self.base / "readmission"
        scratch.mkdir(mode=0o700)
        sentinel = RuntimeError("ORIGINAL_PACKAGE_GATE_REFUSED_UNIT_FIXTURE")
        original = Mock(side_effect=sentinel)
        current = SimpleNamespace(bootstrap=Mock(), CurrentG3=Mock(return_value=object()))
        package = SimpleNamespace(
            __file__=str(self.fixture.root / "experiments/hia_current_mcp_package/package_admission.py"),
            current=lambda: current, catalog=lambda _root: SimpleNamespace(ROLE_PATHS=prepared.roles),
            validate_manifest=Mock(), admit_package=original)
        with patch.object(r.runpy, "run_path", return_value={"admission_module": lambda: package}):
            with self.assertRaisesRegex(RuntimeError, "ORIGINAL_PACKAGE_GATE_REFUSED"):
                r.admit(prepared, scratch)
        original.assert_called_once()
        args = original.call_args.args
        self.assertEqual(args[1:], (self.fixture.work / "products", expected.package,
                                   self.fixture.work / "manifest.json", expected.manifest))
        self.assertFalse((scratch / "reconciled.json").exists())


class DiscoveryScopeControls(unittest.TestCase):
    def test_original_sample_and_request_AST_are_unchanged(self):
        old = ast.parse((HERE / "discovery.py").read_text())
        new = ast.parse((HERE / "discovery_current.py").read_text())
        for name in ("sample", "request"):
            left = [node for node in ast.walk(old) if isinstance(node, ast.FunctionDef) and node.name == name]
            right = [node for node in ast.walk(new) if isinstance(node, ast.FunctionDef) and node.name == name]
            self.assertEqual(len(left), 1)
            self.assertEqual(len(right), 1)
            self.assertEqual(ast.dump(left[0], include_attributes=False), ast.dump(right[0], include_attributes=False))

    def test_only_original_discovery_and_three_readonly_calls_are_sent(self):
        with tempfile.TemporaryDirectory(prefix="hia-discovery-transport-unit-") as temporary:
            work = Path(temporary)
            config, manifest, exe = (work / name for name in ("config.json", "manifest.json", "fixture.bin"))
            service = b"UNEXECUTED_TRANSPORT_UNIT_FIXTURE"
            for path, raw in ((config, b"{}\n"), (manifest, b"{}\n"), (exe, service)):
                write(path, raw)
            tools = [{"name": "hia_fixture_" + str(i), "inputSchema": {"type": "object"}} for i in range(12)]
            catalog = work / "catalog.json"
            write(catalog, c.canonical({"tools": tools}))
            controller = SimpleNamespace(manifest=c.capture_file(manifest), catalog=c.capture_file(catalog),
                                         recheck=Mock())
            names = ["request_history", "request_archive", "usage_stats"]
            expected_tools = tools + [{"name": name, "inputSchema": {"type": "object"}} for name in names]
            replies = [
                {"jsonrpc": "2.0", "id": 1, "result": {"protocolVersion": "2025-06-18"}},
                {"jsonrpc": "2.0", "id": 2, "result": {}},
                {"jsonrpc": "2.0", "id": 3, "result": {"tools": expected_tools}},
                {"jsonrpc": "2.0", "id": 4, "result": {"resources": []}},
            ]
            values = [
                {"requests": [], "history_is_live": True},
                {"requests": [], "total": 0, "contains_parameters_or_output": False},
                {"schema": "hepta-private-usage-v1", "tool_counts": {},
                 **dict.fromkeys(("active", "completed", "failed", "unknown", "total_requests"), 0)},
            ]
            extra = [{"jsonrpc": "2.0", "id": index + 5,
                      "result": {"content": [{"type": "text", "text": json.dumps(value)}]}}
                     for index, value in enumerate(values)]
            calls = []
            def transport(argv, **kwargs):
                # Deliberately no subprocess is started. The assertions test protocol scope.
                calls.append((argv, kwargs))
                trace = Path(argv[argv.index("-o") + 1])
                label = trace.stem
                valid = label in ("discover", "restart", "readbacks", "reopen")
                raw = 'execve("fixture", [], []) = 0\n'
                if valid:
                    raw += 'execveat(3, "", ["hia-mcp-request-audit"], [], AT_EMPTY_PATH) = 0\n'
                trace.write_text(raw)
                output = replies + (extra if label in ("readbacks", "reopen") else [])
                return SimpleNamespace(returncode=0 if valid else 65, stderr=b"",
                                       stdout=b"".join(c.canonical(v) for v in output) if valid else b"")
            with patch.object(d.shutil, "which", return_value="/usr/bin/strace"), \
                 patch.object(d.subprocess, "run", side_effect=transport):
                result = d.exercise(work, config, controller, exe, service, [])
            self.assertEqual(len(calls), 7)
            self.assertEqual(result["tools"][-3:], names)
            for _argv, kwargs in calls:
                self.assertEqual(kwargs["timeout"], 55)
                self.assertEqual(kwargs["env"], {"HOME": str(work), "TMPDIR": str(work)})
                records = [json.loads(line) for line in kwargs["input"].splitlines()]
                invoked = [record["params"]["name"] for record in records if record["method"] == "tools/call"]
                self.assertIn(invoked, ([], names))
                self.assertFalse(any(name.startswith("hia_") for name in invoked))



class DiscoveryQualifierCustodyControls(unittest.TestCase):
    """Real file custody only; no fixture is imported or executed as a qualifier."""
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-discovery-qualifier-unit-")
        self.addCleanup(self.temporary.cleanup)
        self.base = Path(self.temporary.name)
        self.paths = {
            "discovery": self.base / "discovery_current.py",
            "readmission": self.base / "readmit_current.py",
            "contract": self.base / "current_contract.py",
        }
        for name, path in self.paths.items():
            write(path, ("# UNEXECUTED qualifier custody fixture: " + name + "\n").encode())

    def capture(self):
        with patch.object(d, "__file__", str(self.paths["discovery"])), \
             patch.object(d.r, "__file__", str(self.paths["readmission"])), \
             patch.object(d.c, "__file__", str(self.paths["contract"])):
            value = d.capture_qualifier_sources()
        self.assertEqual(tuple(value), ("discovery", "readmission", "contract"))
        for name, item in value.items():
            self.assertEqual(item.path, self.paths[name])
            self.assertEqual(item.sha256, c.digest(self.paths[name].read_bytes()))
        d.recheck_qualifier_sources(value)
        return value

    def test_each_qualifier_content_drift_refuses(self):
        for name, path in self.paths.items():
            with self.subTest(role=name):
                captured = self.capture()
                original = path.read_bytes()
                path.write_bytes(original[:-1] + b"X")
                self.assertEqual(path.stat().st_ino, captured[name].physical["ino"])
                with self.assertRaisesRegex(ValueError, "custody"):
                    d.recheck_qualifier_sources(captured)

    def test_each_same_bytes_qualifier_inode_replacement_refuses(self):
        for name, path in self.paths.items():
            with self.subTest(role=name):
                captured = self.capture()
                replacement = self.base / ("replacement-" + name)
                write(replacement, path.read_bytes())
                os.replace(replacement, path)
                self.assertEqual(c.digest(path.read_bytes()), captured[name].sha256)
                self.assertNotEqual(path.stat().st_ino, captured[name].physical["ino"])
                with self.assertRaisesRegex(ValueError, "custody"):
                    d.recheck_qualifier_sources(captured)


class ReadmissionQualifierCustodyControls(unittest.TestCase):
    """Preflight binds real qualifier files; fake package headers are never admitted."""
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-readmission-qualifier-unit-")
        self.addCleanup(self.temporary.cleanup)
        self.base = Path(self.temporary.name)
        self.fixture = HeaderFixture(self.base)
        self.expected = self.fixture.freeze()
        self.paths = (self.base / "readmit_current.py", self.base / "current_contract.py")
        for path in self.paths:
            write(path, ("# UNEXECUTED qualifier custody fixture: " + path.name + "\n").encode())

    def prepare(self):
        with patch.object(r, "__file__", str(self.paths[0])), \
             patch.object(r.c, "__file__", str(self.paths[1])), \
             patch.object(r.runpy, "run_path", side_effect=AssertionError("preflight imported native gate")):
            prepared = r.preflight(self.fixture.root, self.fixture.work, self.expected)
        self.assertEqual(tuple(item.path for item in prepared.qualifier_sources), self.paths)
        prepared.recheck()
        return prepared

    def test_preflight_retains_qualifier_content_before_admission(self):
        for index, path in enumerate(self.paths):
            with self.subTest(role=path.name):
                prepared = self.prepare()
                captured = prepared.qualifier_sources[index]
                original = path.read_bytes()
                path.write_bytes(original[:-1] + b"X")
                self.assertEqual(path.stat().st_ino, captured.physical["ino"])
                with self.assertRaisesRegex(ValueError, "custody"):
                    prepared.recheck()

    def test_preflight_retains_same_bytes_qualifier_inode_before_admission(self):
        for index, path in enumerate(self.paths):
            with self.subTest(role=path.name):
                prepared = self.prepare()
                captured = prepared.qualifier_sources[index]
                replacement = self.base / ("replacement-" + path.name)
                write(replacement, path.read_bytes())
                os.replace(replacement, path)
                self.assertEqual(c.digest(path.read_bytes()), captured.sha256)
                self.assertNotEqual(path.stat().st_ino, captured.physical["ino"])
                with self.assertRaisesRegex(ValueError, "custody"):
                    prepared.recheck()


class ControllerBindingControls(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-current-controller-control-")
        self.addCleanup(self.temporary.cleanup)
        self.base = Path(self.temporary.name)
        self.root = self.base / "source"
        self.root.mkdir(mode=0o700)
        c.git(self.root, "init", "-q")
        self.catalog_raw = c.canonical({"tools": [{"name": "unit_" + str(i)} for i in range(12)]})
        write(self.root / "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json", self.catalog_raw)
        head, tree = commit(self.root)
        self.source = c.SourceCapture(self.root, head, tree)
        self.package_id = c.digest(b"UNEXECUTED_CONTROLLER_UNIT_FIXTURE")
        self.folder = self.base / self.package_id
        self.folder.mkdir(mode=0o700)
        names = ["hia-job-entry", "hia-job-submit", "hia-job-observation", "hia-job-cancel", "hia-job-launch",
                 "HIA_AGENT_NATIVE_TOOL_CATALOG.json"] + ["aux-" + str(i) for i in range(13)]
        self.pins = {}
        for name in names:
            raw = self.catalog_raw if name.endswith(".json") else ("UNEXECUTED_" + name).encode()
            write(self.folder / name, raw)
            self.pins[name] = c.digest(raw)
        self.manifest_sha = self.freeze_manifest()

    def freeze_manifest(self):
        raw = c.canonical({"files": self.pins, "unit_fixture_only": True})
        write(self.folder / "hia-controller.json", raw)
        return c.digest(raw)

    def binding(self, manifest=None, catalog=None, folder=None):
        return d.controller_binding(folder or self.folder, self.package_id,
                                    manifest or self.manifest_sha, catalog or c.digest(self.catalog_raw), self.source)

    def test_explicit_controller_pins_and_complete_role_set_are_required(self):
        self.binding().recheck()  # File binding only; no controller executable is run.
        for kwargs in ({"manifest": "0" * 64}, {"catalog": "0" * 64}):
            with self.subTest(kwargs=kwargs), self.assertRaisesRegex(ValueError, "SHA256"):
                self.binding(**kwargs)
        del self.pins["hia-job-launch"]
        raw = b"UNEXECUTED_UNUSED_MEMBER"
        write(self.folder / "unused-member", raw)
        self.pins["unused-member"] = c.digest(raw)
        self.manifest_sha = self.freeze_manifest()
        with self.assertRaisesRegex(ValueError, "roles"):
            self.binding()

    def test_same_bytes_inode_and_moved_controller_refuse(self):
        bound = self.binding()
        original = self.folder / "hia-job-entry"
        temporary = self.base / "same-controller-bytes"
        write(temporary, original.read_bytes())
        os.replace(temporary, original)
        with self.assertRaisesRegex(ValueError, "custody"):
            bound.recheck()
        moved = self.base / ("f" * 64)
        self.folder.rename(moved)
        with self.assertRaisesRegex(ValueError, "directory"):
            self.binding(folder=moved)


if __name__ == "__main__":
    unittest.main()

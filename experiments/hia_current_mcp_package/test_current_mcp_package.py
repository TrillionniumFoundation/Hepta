#!/usr/bin/env python3
"""Source/protocol/custody checks; no HIA compilation or native image runs."""
from __future__ import annotations
import argparse
import ast
import copy
import importlib.util
import os
from pathlib import Path
import struct
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument("--compiler-root", type=Path, required=True)
ARGS = parser.parse_args()
ROOT = ARGS.compiler_root.resolve(strict=True)
if sys.flags.isolated != 1 or not sys.dont_write_bytecode:
    raise ValueError("isolated source checks without bytecode writes required")
sys.path.insert(0, str(ROOT))
from experiments.hia_compiler_modules_v5_workspace import owner_selection as selection
from experiments.hia_compiler_modules_v5_workspace import compile_workspace as observer
from tools.hia_selfhost_process_owner import run_owned

spec = importlib.util.spec_from_file_location("_hia_current_mcp_package_source_driver", HERE / "run_current_mcp_package.py")
driver = importlib.util.module_from_spec(spec)
spec.loader.exec_module(driver)
p = driver.admission_module()
n, a = p.native(), p.current()


def manifest():
    """Schema fixture only: no successful source/owner/product evidence."""
    return {"schema": p.MANIFEST_SCHEMA, "source_root": str(ROOT),
        **{name: {"folder": "/source-test/" + name, "report_sha256": "1" * 64}
           for name in ("baseline", "generations", "object", "slot_packer")},
        "consumers": {path: {"source_sha256": "2" * 64,
            "consumer_folder": "/source-test/consumer-" + str(index), "consumer_report_sha256": "3" * 64,
            "bridge_folder": "/source-test/bridge-" + str(index), "bridge_report_sha256": "4" * 64}
            for index, path in enumerate(sorted(set(p.catalog(ROOT).ROLE_PATHS.values())))}}


def request(family="bridge"):
    capacity, workspace = n.FAMILIES[family]
    return {"schema": n.REQUEST_SCHEMA, "family": family, "case": "source-check-only",
        "source_root": str(ROOT), "driver_root": str(HERE),
        **{key: "1" * 64 for key in ("manifest_sha256", "lineage_sha256", "driver_source_map_sha256",
                                    "image_sha256", "input_sha256")},
        "capacity": capacity, "workspace": workspace, "expected_status": 0xffffffff,
        "profile": dict(n.PROFILE)}


def parts_for(spec):
    # Deliberately nonexecutable bodies. Only the packet/ELF composition math
    # is exercised; these bytes never enter admission or a native call.
    return {role: bytes([index + 1]) * (index + 3) for index, role in enumerate(spec["roles"])}


class CurrentMcpPackageSources(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.families = p.families(ROOT)

    def test_manifest_requires_all_64_roles_and_62_complete_source_origins(self):
        roles, value = p.catalog(ROOT).ROLE_PATHS, manifest()
        self.assertEqual((len(roles), len(set(roles.values()))), (64, 62))
        p.validate_manifest(value, ROOT, roles)
        for key in value:
            bad = copy.deepcopy(value)
            del bad[key]
            with self.subTest(missing=key), self.assertRaises(ValueError):
                p.validate_manifest(bad, ROOT, roles)
        for key in ("partial_image", "compiler_image", "skip_cases"):
            with self.subTest(extra=key), self.assertRaises(ValueError):
                p.validate_manifest({**value, key: "caller-selected"}, ROOT, roles)
        path = next(iter(value["consumers"]))
        for mutate in ("missing", "extra", "same-consumer", "same-bridge"):
            bad = copy.deepcopy(value)
            if mutate == "missing":
                del bad["consumers"][path]
            elif mutate == "extra":
                bad["consumers"]["unreviewed.hepta"] = bad["consumers"][path]
            else:
                key = "consumer_folder" if mutate == "same-consumer" else "bridge_folder"
                list(bad["consumers"].values())[1][key] = bad["consumers"][path][key]
            with self.subTest(mutate=mutate), self.assertRaises(ValueError):
                p.validate_manifest(bad, ROOT, roles)

    def test_manifest_rejects_missing_digests_relative_paths_and_legacy_schema(self):
        roles, value = p.catalog(ROOT).ROLE_PATHS, manifest()
        for replacement in ("", "1" * 63, "G" * 64, True, None, 1):
            for section in ("baseline", "generations", "object", "slot_packer"):
                bad = copy.deepcopy(value)
                bad[section]["report_sha256"] = replacement
                with self.subTest(section=section, replacement=replacement), self.assertRaises(ValueError):
                    p.validate_manifest(bad, ROOT, roles)
        for path in ("relative/path", "/absolute/../changed", "/absolute//other"):
            bad = copy.deepcopy(value)
            next(iter(bad["consumers"].values()))["consumer_folder"] = path
            with self.subTest(path=path), self.assertRaises(ValueError):
                p.validate_manifest(bad, ROOT, roles)
        with self.assertRaises(ValueError):
            p.validate_manifest({**value, "schema": "legacy.seed-packager"}, ROOT, roles)
        for raw in (b'{"schema":1,"schema":2}', b'{"value":NaN}', b'{"value":Infinity}'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                n.document(raw)

    def test_noncontext_cannot_select_partial_images_or_package_reports(self):
        for context in (None, object(), SimpleNamespace(root=ROOT, recheck=lambda: None)):
            with self.subTest(context=type(context).__name__), self.assertRaises(ValueError):
                p.prepare(context, Path("/absent/manifest.json"), "1" * 64)
            with self.subTest(context=type(context).__name__), self.assertRaises(ValueError):
                p.admit_package(context, Path("/absent/package"), "2" * 64, Path("/absent/manifest.json"), "1" * 64)

    def test_original_roles_magic_resource_bounds_and_case_counts(self):
        closure = p.catalog(ROOT)
        for name, roles, count, magic, maximum, workspace in (
            ("bridge", closure.BRIDGE_ROLES, 18, b"HIAJBP01", 8 << 20, 4096),
            ("audit", closure.AUDIT_ROLES, 21, b"HIARAU05", 16 << 20, 4096),
            ("service", closure.SERVICE_ROLES, 24, b"HIAMSP03", 64 << 20, 65536)):
            spec = self.families[name]
            self.assertEqual((spec["roles"], len(spec["roles"]), spec["magic"]), (roles, count, magic))
            self.assertEqual((spec["maximum"], spec["workspace"]), (maximum, workspace))
            self.assertEqual(spec["packer_source"], closure.ROLE_PATHS[name + ":packer"])
            self.assertEqual(len(p.case_names(spec)), 27 if name == "audit" else 4)
            self.assertEqual(spec["prefix"][:7], b"\x7fELF\x02\x01\x01")
        self.assertEqual(sum(len(p.case_names(spec)) for spec in self.families.values()), 35)
        self.assertEqual(a.BUDGETS, {"wall_seconds": 20, "CPU_seconds": 10, "cleanup_seconds": 3})
        self.assertEqual(n.PROFILE, {"wall_seconds": 120, "CPU_seconds": 10, "cleanup_seconds": 3,
                                    "address_bytes": 512 << 20, "stack_bytes": 8 << 20})

    def test_complete_prefix_bodies_offsets_extents_and_service_pins(self):
        for name, spec in self.families.items():
            with self.subTest(name=name):
                parts = parts_for(spec)
                packet, expected = p.composition(spec, parts)
                count, prefix = len(spec["roles"]), spec["prefix"]
                self.assertEqual(packet[:8], spec["magic"])
                self.assertEqual(struct.unpack_from("<" + "Q" * count, packet, 8),
                                 tuple(len(parts[role]) for role in spec["roles"]))
                self.assertEqual(expected[len(prefix):], b"".join(parts[role] for role in spec["roles"]))
                self.assertEqual(struct.unpack_from("<QQ", expected, 96), (len(expected), len(expected)))
                changed, offset = set(range(96, 112)), len(prefix)
                for role in spec["roles"]:
                    at = spec["holes"][role]
                    self.assertEqual(struct.unpack_from("<i", expected, at)[0] + at + 4, offset)
                    self.assertEqual(expected[offset:offset + len(parts[role])], parts[role])
                    changed.update(range(at, at + 4))
                    offset += len(parts[role])
                head = 8 + count * 8
                if name == "service":
                    pins = b""
                    for role in ("bridge", "audit"):
                        at, pin_at = spec["holes"][role + "_size"], spec["holes"][role + "_pin"]
                        self.assertEqual(struct.unpack_from("<I", expected, at)[0], len(parts[role]))
                        pin = bytes.fromhex(n.digest(parts[role]))
                        self.assertEqual(expected[pin_at:pin_at + 32], pin)
                        changed.update(range(at, at + 4))
                        changed.update(range(pin_at, pin_at + 32))
                        pins += pin
                    self.assertEqual(packet[head:head + 64], pins)
                    head += 64
                self.assertEqual(packet[head:], expected[len(prefix):])
                self.assertEqual(bytes(expected[index] for index in range(len(prefix)) if index not in changed),
                                 bytes(prefix[index] for index in range(len(prefix)) if index not in changed))

    def test_component_domain_empty_and_original_size_refusals(self):
        for name, spec in self.families.items():
            parts, first = parts_for(spec), spec["roles"][0]
            for replacement in (b"", bytearray(b"x"), bytes((1 << 20) + 1)):
                bad = {**parts, first: replacement}
                with self.subTest(name=name, kind=type(replacement).__name__, size=len(replacement)), self.assertRaises(ValueError):
                    p.composition(spec, bad)
            with self.assertRaises(ValueError):
                p.composition(spec, {key: raw for key, raw in parts.items() if key != first})
            with self.assertRaises(ValueError):
                p.composition(spec, {**parts, "unexpected": b"x"})
            with self.assertRaises(ValueError):
                p.composition({**spec, "maximum": 176}, parts)
        spec = self.families["service"]
        with self.assertRaises(ValueError):
            p.composition(spec, {**parts_for(spec), "bridge": bytes((16 << 20) + 1)})

    def test_original_positive_and_all_negative_packet_controls(self):
        for name, spec in self.families.items():
            packet, expected = p.composition(spec, parts_for(spec))
            rows = list(p.cases(spec, packet, expected))
            self.assertEqual(tuple(row[0] for row in rows), p.case_names(spec))
            self.assertEqual(rows[0][1], packet)
            self.assertEqual(rows[0][3], len(expected))
            self.assertEqual(rows[1][1], packet[:-1])
            self.assertEqual(rows[2][1], packet + b"\0")
            self.assertEqual(rows[3][1], bytes(8) + packet[8:])
            self.assertTrue(all(row[3] == 0xffffffff for row in rows[1:]))
            self.assertTrue(all(row[2] == (len(expected) if name == "service" else spec["maximum"]) for row in rows))
            if name == "audit":
                self.assertEqual(rows[4][1], b"")
                self.assertEqual(rows[5][1], b"HIARAU01" + packet[8:])
                for index, row in enumerate(rows[6:]):
                    at = 8 + index * 8
                    self.assertEqual(row[1], packet[:at] + bytes(8) + packet[at + 8:])

    def test_closed_native_request_disallows_resource_expansion_and_float_relabeling(self):
        for family in n.FAMILIES:
            value = request(family)
            n.validate_request(value, Path.cwd())
            for key in value:
                bad = dict(value)
                del bad[key]
                with self.subTest(family=family, missing=key), self.assertRaises(ValueError):
                    n.validate_request(bad, Path.cwd())
            for key in ("capacity", "workspace", "expected_status"):
                for replacement in (True, float(value[key]), -1, 1 << 40):
                    with self.subTest(family=family, key=key, replacement=replacement), self.assertRaises(ValueError):
                        n.validate_request({**value, key: replacement}, Path.cwd())
            for key, amount in n.PROFILE.items():
                for replacement in (amount + 1, float(amount)):
                    bad = {**value, "profile": {**value["profile"], key: replacement}}
                    with self.subTest(family=family, profile=key), self.assertRaises(ValueError):
                        n.validate_request(bad, Path.cwd())

    def test_closed_driver_inventory_custody_and_native_source_map(self):
        for extra in ("ambient.py", "__pycache__/cached.pyc", "unexpected.txt", "empty-directory/"):
            with self.subTest(extra=extra), tempfile.TemporaryDirectory() as tmp:
                folder = Path(tmp)
                for name in p.SOURCE_FILES:
                    (folder / name).write_bytes((HERE / name).read_bytes())
                with patch.object(p, "HERE", folder), patch.object(p, "current", return_value=a), patch.object(n, "HERE", folder):
                    raw, captures = p.snapshot(selection, observer)
                    n.verify_sources(raw, n.digest(raw))
                    member = folder / extra
                    if extra.endswith("/"):
                        member.mkdir()
                    else:
                        member.parent.mkdir(parents=True, exist_ok=True)
                        member.write_bytes(b"unexpected")
                    with self.assertRaises(ValueError):
                        p.snapshot(selection, observer)
                    with self.assertRaises(ValueError):
                        n.verify_sources(raw, n.digest(raw))
                    if not extra.endswith("/"):
                        with self.assertRaises(ValueError):
                            captures[-1].recheck()

    def test_changed_missing_and_nonordinary_driver_sources_are_refused(self):
        for mutation in ("bytes", "missing", "symlink", "hardlink", "same-bytes-new-custody"):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as tmp:
                folder = Path(tmp)
                for name in p.SOURCE_FILES:
                    (folder / name).write_bytes((HERE / name).read_bytes())
                with patch.object(p, "HERE", folder), patch.object(p, "current", return_value=a), patch.object(n, "HERE", folder):
                    raw, captures = p.snapshot(selection, observer)
                    retained = n.verify_sources(raw, n.digest(raw))
                    path = folder / "README.md"
                    if mutation == "bytes":
                        path.write_bytes(path.read_bytes() + b"\n")
                    elif mutation == "same-bytes-new-custody":
                        info = path.stat()
                        os.utime(path, ns=(info.st_atime_ns, info.st_mtime_ns + 1000000))
                    else:
                        path.unlink()
                        if mutation == "symlink":
                            path.symlink_to(HERE / "README.md")
                        elif mutation == "hardlink":
                            os.link(folder / "package_admission.py", path)
                    with self.assertRaises((ValueError, OSError)):
                        captures[-1].recheck()
                    if mutation != "same-bytes-new-custody":
                        with self.assertRaises((ValueError, OSError)):
                            n.verify_sources(raw, n.digest(raw))
                    else:
                        old = next(item for item in retained if item[0] == path)
                        self.assertNotEqual(n.capture(path, 1 << 20), old[1:])

    def test_actual_small_physical_backings_guards_tail_and_custody(self):
        for role, fill in (("output", 0xa5), ("workspace", 0)):
            with self.subTest(role=role), tempfile.TemporaryDirectory() as tmp:
                region = n.Region(Path(tmp), role + ".bin", 128, fill)
                try:
                    region.verify()
                    self.assertTrue(region.equal_fill(0, fill))
                    item = selection.capture_file(region.path, 160)
                    value = {role + "_identity": region.original, role + "_sha256": region.payload_sha256()}
                    p.reconcile_backing(item, role, 128, b"", value)
                    bad = {**value, role + "_identity": {**region.original, "ino": region.original["ino"] + 1}}
                    with self.assertRaises(ValueError):
                        p.reconcile_backing(item, role, 128, b"", bad)
                    region.mapping[16 + 64] ^= 1
                    region.verify()
                    changed = selection.capture_file(region.path, 160)
                    # Even truthful new hashes cannot replace expected untouched
                    # output/scratch bytes after the physical allocation changes.
                    fresh_hash = {**value, role + "_sha256": region.payload_sha256()}
                    with self.assertRaises(ValueError):
                        p.reconcile_backing(changed, role, 128, b"", fresh_hash)
                    with self.assertRaises(ValueError):
                        item.recheck()
                    region.mapping[0] ^= 1
                    with self.assertRaises(ValueError):
                        region.verify()
                finally:
                    region.close()

    def test_physical_output_requires_every_produced_byte_and_untouched_tail(self):
        with tempfile.TemporaryDirectory() as tmp:
            region = n.Region(Path(tmp), "output.bin", 128, 0xa5)
            try:
                wanted = b"complete-prefix-and-all-bodies"
                region.mapping[16:16 + len(wanted)] = wanted
                region.verify()
                item = selection.capture_file(region.path, 160)
                value = {"output_identity": region.original, "output_sha256": region.payload_sha256()}
                p.reconcile_backing(item, "output", 128, wanted, value)
                for altered in (wanted[:-1], wanted + b"x", wanted[:-1] + b"x"):
                    with self.subTest(altered=altered), self.assertRaises(ValueError):
                        p.reconcile_backing(item, "output", 128, altered, value)
                region.path.unlink()
                region.path.write_bytes(item.raw)
                with self.assertRaises(ValueError):
                    region.verify()
            finally:
                region.close()

    def test_call_tree_handoff_rejects_changes_between_old_and_new_observations(self):
        # These are custody-only byte fixtures, never native reports or owner
        # receipts. Exercise the production transition with real FrozenFiles
        # and EvidenceTree, injecting writes at its observation boundaries.
        original_tree, original_recheck = a.EvidenceTree, selection.FrozenFile.recheck
        for change in ("unchanged", "output-before-tree", "report-before-tree", "output-after-old-recheck"):
            with self.subTest(change=change), tempfile.TemporaryDirectory() as tmp:
                folder = Path(tmp)
                for name in p.CALL_FILES:
                    (folder / name).write_bytes(("custody-only: " + name).encode())
                original = selection.capture_file(folder / "native-result.json", 65536)
                captures = tuple(selection.capture_file(folder / name, 65536)
                                 for name in p.CALL_FILES if name != "native-result.json")

                def change_before_tree(root, selected):
                    if change in ("output-before-tree", "report-before-tree"):
                        target = folder / ("output.backing.bin" if change == "output-before-tree" else "native-result.json")
                        target.write_bytes(target.read_bytes() + b" changed")
                    return original_tree(root, selected)

                def change_after_old_recheck(item):
                    original_recheck(item)
                    if item is original and change == "output-after-old-recheck":
                        target = folder / "output.backing.bin"
                        target.write_bytes(target.read_bytes() + b" changed")

                with patch.object(a, "EvidenceTree", side_effect=change_before_tree), \
                        patch.object(selection.FrozenFile, "recheck", change_after_old_recheck):
                    if change == "unchanged":
                        tree = driver.retain_call_tree(folder, captures, original, selection)
                        tree.recheck()
                        self.assertEqual(set(tree.files), set(p.CALL_FILES))
                    else:
                        with self.assertRaises(ValueError):
                            driver.retain_call_tree(folder, captures, original, selection)


    def test_selected_frontend_retains_real_origin_bytes_and_inode(self):
        # Custody-only files, never successful compiler or package evidence.
        frontend = p.bridge().word64().sibling("word64_frontend_admission")
        for mutation in ("bytes", "same-bytes-new-inode"):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as tmp:
                folder = Path(tmp)
                data = b"custody fixture only"
                (folder / "report.json").write_bytes(data)
                value = {"schema": frontend.REPORT_SCHEMA, "frontend_folder": str(folder),
                    "frontend_report_sha256": n.digest(data)}
                trees = {}
                retained = p.retain_frontend_tree(value, trees, selection)
                retained.recheck()
                self.assertIs(p.retain_frontend_tree(value, trees, selection), retained)
                if mutation == "bytes":
                    (folder / "report.json").write_bytes(data + b" changed")
                else:
                    replacement = folder / "replacement"
                    replacement.write_bytes(data)
                    replacement.replace(folder / "report.json")
                with self.assertRaises(ValueError):
                    retained.recheck()
                with self.assertRaises(ValueError):
                    p.retain_frontend_tree(value, trees, selection)

    def test_frontend_origin_cannot_hide_an_unknown_profile_or_overlap(self):
        w = p.bridge().word64()
        frontend = w.sibling("word64_frontend_admission")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / "frontend"
            folder.mkdir(mode=0o700)
            data = b"custody fixture only"
            (folder / "report.json").write_bytes(data)
            value = {"schema": frontend.REPORT_SCHEMA, "frontend_folder": str(folder),
                "frontend_report_sha256": n.digest(data)}
            for bad in ({**value, "schema": "unknown"}, {**value, "schema": w.REPORT_SCHEMA},
                    {**value, "frontend_report_sha256": "0" * 64},
                    {**value, "frontend_folder": "relative"}):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    p.retain_frontend_tree(bad, {}, selection)
            ancestor = a.EvidenceTree(root, selection)
            with self.assertRaises(ValueError):
                p.retain_frontend_tree(value, {str(root): ancestor}, selection)
            self.assertIsNone(p.retain_frontend_tree({"schema": w.REPORT_SCHEMA}, {}, selection))

    def test_child_uses_only_standard_library_and_unchanged_native_resource_calls(self):
        tree = ast.parse((HERE / "owned_package_packer.py").read_bytes())
        imports = {alias.name.split(".")[0] for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names}
        imports.update(node.module.split(".")[0] for node in ast.walk(tree) if isinstance(node, ast.ImportFrom))
        self.assertTrue(imports <= set(sys.stdlib_module_names))
        limits = {node.args[0].attr: ast.dump(node.args[1], include_attributes=False)
            for node in ast.walk(tree) if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
            and isinstance(node.func.value, ast.Name) and node.func.value.id == "resource" and node.func.attr == "setrlimit"}
        expected = {"RLIMIT_CORE": "(0, 0)", "RLIMIT_CPU": "(10, 10)",
                    "RLIMIT_AS": "(512 << 20, 512 << 20)", "RLIMIT_STACK": "(8 << 20, 8 << 20)"}
        self.assertEqual(limits, {key: ast.dump(ast.parse(value, mode="eval").body, include_attributes=False)
                                  for key, value in expected.items()})
        functions = {node.name: node for node in ast.parse((HERE / "package_admission.py").read_bytes()).body
                     if isinstance(node, ast.FunctionDef)}
        self.assertTrue(any(isinstance(node, ast.Yield) for node in ast.walk(functions["cases"])))
        recheck_calls = [(node.func.id, node.lineno) for node in ast.walk(functions["reconcile_call"])
                         if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)]
        self.assertLess(min(line for name, line in recheck_calls if name == "bind_owner"),
                        min(line for name, line in recheck_calls if name == "take"))
        self.assertEqual(set(p.SOURCE_FILES), set(n.SOURCE_FILES))

    def test_actual_short_owner_receipt_cannot_be_relabelled_as_packer_call(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            actual = run_owned([sys.executable, "-I", "-B", "-c", "pass"], cwd=folder,
                env={"PATH": os.defpath, "PYTHONDONTWRITEBYTECODE": "1"},
                stdout_path=folder / "child.stdout.raw", stderr_path=folder / "child.stderr.raw",
                receipt_path=folder / "owner.json", qualification_seconds=120, cleanup_seconds=3)
            self.assertTrue(p.owner_completed(actual))
            context = SimpleNamespace(root=ROOT, selection=selection)
            with self.assertRaises(ValueError):
                p.bind_owner(folder, actual, context, "1" * 64)
            for key, replacement in (("returncode", True), ("qualification_seconds", 121),
                                     ("timed_out", True), ("exit_observed_before_deadline", False)):
                self.assertFalse(p.owner_completed({**actual, key: replacement}))
            self.assertFalse(p.owner_completed({**actual, "cleanup": {**actual["cleanup"], "observed_echild": False}}))


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0]], verbosity=2)

"""Finite read/custody controls; synthetic receipts do not qualify native builds."""
from __future__ import annotations
import copy
import json
import os
from pathlib import Path
import stat
import struct
import tempfile
import types
import unittest
from unittest import mock

from tools import hia_current_worker_producer_prelude as c
from tools import hia_current_worker_prepared_inputs as p
from tools import hia_current_store_prelude as store
from tools import generate_hia_worker_install_mcp_profile as mcp
from tools import hia_current_worker_products as io
from tools import hia_current_worker_controller_products as control
from tools.hia_release_prelude_recipe import decode_prelude


class ReadBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-producer-read-controls-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.module_context = mock.patch.object(c, "modules", return_value=(io, control, None, None))
        self.module_context.start()
        self.addCleanup(self.module_context.stop)

    def write(self, name, data, mode=0o600):
        path = self.root / name
        with path.open("xb") as stream:
            stream.write(data)
        path.chmod(mode)
        return path

    def native(self):
        folder = self.root / "stage"
        folder.mkdir()
        predecessor = self.write("compiler.image.bin", b"synthetic-compiler")
        source, image = b"synthetic-source", b"synthetic-image"
        request = {"format": "flat-x86-64", "image": str(predecessor),
            "image_sha256": c.digest(predecessor.read_bytes()),
            "source": str(folder / "case.input.bin"), "source_sha256": c.digest(source),
            "capacity": c.CAPACITY, "workspace_size": c.CAPACITY, "workspace_fill": 0,
            "output": str(folder / "case.output.bin")}
        output = image + b"\xa5" * (c.CAPACITY - len(image))
        child = {"status": "returned", "abi_status": 0, "core_u32": len(image),
            "result_u64": len(image), "return_encoding": "zero-extended-u32",
            "source_unchanged": True, "forbidden_compiler_modules_loaded": [],
            "limits": c.LIMITS, "source_sha256": c.digest(source),
            "image_sha256": c.digest(predecessor.read_bytes()), "output_sha256": c.digest(output)}
        receipt = {**child, "case": "case", "input_sha256": c.digest(source),
            "input_bytes": len(source), "artifact_sha256": c.digest(predecessor.read_bytes()),
            "format": "flat-x86-64", "runner_sha256": "a" * 64, "wall_elapsed_ns": 10,
            "produced_image": str(folder / "case.image.bin"), "produced_bytes": len(image),
            "produced_sha256": c.digest(image)}
        for suffix, raw in {".input.bin": source, ".output.bin": output,
            ".request.json": c.encoded(request), ".stdout.log": c.encoded(child),
            ".stderr.log": b"", ".receipt.json": c.encoded(receipt), ".image.bin": image}.items():
            self.write("stage/case" + suffix, raw)
        return folder, predecessor, source, image

    def invoke(self, fixture, capture=None):
        folder, predecessor, source, _ = fixture
        capture = capture or control.Capture()
        result = c.native_stage(capture, folder, "case", predecessor,
                                predecessor.read_bytes(), source, "a" * 64)
        return capture, result

    def alter_json(self, fixture, suffix, changes):
        path = fixture[0] / ("case" + suffix)
        doc = json.loads(path.read_bytes())
        doc.update(changes)
        path.write_bytes(c.encoded(doc))

    def test_complete_original_stage_is_read_without_dispatch(self):
        fixture = self.native()
        with mock.patch("subprocess.Popen", side_effect=AssertionError("reader dispatched")):
            capture, (path, image, receipt, files) = self.invoke(fixture)
            capture.close()
        self.assertEqual(path, fixture[0] / "case.image.bin")
        self.assertEqual(image, fixture[3])
        self.assertEqual(set(files), set(c.SUFFIXES))
        self.assertEqual(receipt["abi_status"], 0)

    def test_previously_captured_compiler_retains_its_original_read_bound(self):
        fixture = self.native()
        capture = control.Capture()
        capture.pinned(c.pin(fixture[1], fixture[1].read_bytes()))
        before = capture.limits[str(fixture[1])]
        self.invoke(fixture, capture)
        self.assertEqual(capture.limits[str(fixture[1])], before)
        capture.close()

    def test_actual_size_bound_is_not_relaxed_by_prior_capture(self):
        path = self.write("large", b"x" * 33)
        capture = control.Capture()
        capture.read(path, limit=64)
        with self.assertRaisesRegex(ValueError, "original bound"):
            c.read_bounded(capture, path, 32)

    def test_request_cannot_select_another_compiler(self):
        fixture = self.native()
        self.alter_json(fixture, ".request.json", {"image": str(self.root / "elsewhere")})
        with self.assertRaises(ValueError):
            self.invoke(fixture)

    def test_request_capacity_cannot_increase(self):
        fixture = self.native()
        self.alter_json(fixture, ".request.json", {"capacity": c.CAPACITY + 1})
        with self.assertRaises(ValueError):
            self.invoke(fixture)

    def test_missing_original_child_field_is_refused(self):
        fixture = self.native()
        path = fixture[0] / "case.stdout.log"
        doc = json.loads(path.read_bytes()); del doc["limits"]
        path.write_bytes(c.encoded(doc))
        with self.assertRaises(ValueError):
            self.invoke(fixture)

    def test_receipt_boolean_cannot_replace_native_integer(self):
        fixture = self.native()
        for suffix in (".stdout.log", ".receipt.json"):
            self.alter_json(fixture, suffix, {"abi_status": False})
        with self.assertRaises(ValueError):
            self.invoke(fixture)

    def test_receipt_extra_authority_field_is_refused(self):
        fixture = self.native()
        self.alter_json(fixture, ".receipt.json", {"worker_installation_qualified": True})
        with self.assertRaises(ValueError):
            self.invoke(fixture)

    def test_full_output_tail_is_checked_even_with_new_digest(self):
        fixture = self.native()
        path = fixture[0] / "case.output.bin"
        raw = path.read_bytes()[:-1] + b"\0"; path.write_bytes(raw)
        for suffix in (".stdout.log", ".receipt.json"):
            self.alter_json(fixture, suffix, {"output_sha256": c.digest(raw)})
        with self.assertRaises(ValueError):
            self.invoke(fixture)

    def test_short_full_output_is_refused(self):
        fixture = self.native()
        (fixture[0] / "case.output.bin").write_bytes(fixture[3])
        with self.assertRaises(ValueError):
            self.invoke(fixture)

    def test_original_stderr_must_be_retained_and_empty(self):
        fixture = self.native()
        (fixture[0] / "case.stderr.log").write_bytes(b"native refusal")
        with self.assertRaises(ValueError):
            self.invoke(fixture)

    def test_duplicate_receipt_key_is_refused(self):
        fixture = self.native()
        path = fixture[0] / "case.receipt.json"
        raw = path.read_bytes()
        path.write_bytes(b'{"case":"other",' + raw[1:])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            self.invoke(fixture)

    def test_nonfinite_json_is_refused(self):
        for raw in (b'{"x":NaN}', b'{"x":Infinity}', b'{"x":-Infinity}'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                c.document(raw)

    def test_integer_and_boolean_reports_do_not_compare_equal(self):
        self.assertFalse(c.same({"value": 0}, {"value": False}))
        self.assertFalse(c.same({"value": 1}, {"value": True}))

    def test_hardlinked_native_output_is_refused(self):
        fixture = self.native()
        os.link(fixture[0] / "case.image.bin", self.root / "second-link")
        with self.assertRaises(ValueError):
            self.invoke(fixture)

    def test_symlinked_stage_directory_is_refused(self):
        fixture = self.native()
        alias = self.root / "alias"; alias.symlink_to(fixture[0], target_is_directory=True)
        with self.assertRaises(ValueError):
            self.invoke((alias, *fixture[1:]))

    def test_original_file_replacement_after_read_is_refused(self):
        fixture = self.native()
        capture, _ = self.invoke(fixture)
        path = fixture[0] / "case.image.bin"
        replacement = self.write("replacement", path.read_bytes())
        replacement.replace(path)
        with self.assertRaises(ValueError):
            capture.close()

    def test_original_content_drift_after_read_is_refused(self):
        fixture = self.native()
        capture, _ = self.invoke(fixture)
        (fixture[0] / "case.input.bin").write_bytes(b"changed")
        with self.assertRaises(ValueError):
            capture.close()

    def test_prepared_copy_has_separate_custody_and_preserves_original_pin(self):
        source = self.write("original", b"complete original product", 0o500)
        originals = {"product": c.pin(source, source.read_bytes())}
        before = copy.deepcopy(originals)
        output = self.root / "prepared"; output.mkdir()
        capture = control.Capture()
        original, copied, relations, closed = p._write(capture, output, originals, {},
            {"product": "private-product"}, lambda: None)
        self.assertEqual(original, before)
        target = Path(copied["private-product"]["path"])
        self.assertEqual(target.read_bytes(), source.read_bytes())
        self.assertNotEqual(target.stat().st_ino, source.stat().st_ino)
        self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o400)
        self.assertEqual(relations["private-product"]["authority_domain"], "prepared-product")
        self.assertEqual(set(closed), {str(target)})
        capture.close()

    def test_prepared_copy_late_original_drift_is_refused(self):
        source = self.write("original", b"original")
        output = self.root / "prepared"; output.mkdir()
        def drift():
            source.write_bytes(b"changed!")
        with self.assertRaises(ValueError):
            p._write(control.Capture(), output, {"product": c.pin(source, b"original")}, {},
                     {"product": "private-product"}, drift)
        self.assertFalse((output / "PREPARED_INPUTS.json").exists())

    def test_prepared_copy_late_destination_replacement_is_refused(self):
        source = self.write("original", b"original")
        output = self.root / "prepared"; output.mkdir()
        def drift():
            replacement = self.write("replacement", b"original", 0o400)
            replacement.replace(output / "prepared_products" / "private-product")
        with self.assertRaises(ValueError):
            p._write(control.Capture(), output, {"product": c.pin(source, b"original")}, {},
                     {"product": "private-product"}, drift)

    def test_prepared_namespace_never_allows_path_aliases(self):
        source = self.write("original", b"original")
        for index, name in enumerate(("../bad", "/absolute", "sub/name", "@reserved")):
            output = self.root / ("prepared" + str(index)); output.mkdir()
            with self.subTest(name=name), self.assertRaises(ValueError):
                p._write(control.Capture(), output, {"product": c.pin(source, b"original")}, {},
                         {"product": name}, lambda: None)

    def test_prepared_dag_captures_checks_recaptures_then_publishes(self):
        names = p.expected_names("prerequisites")
        refs = {name: c.pin(self.root / name, b"product" + name.encode()) for name in names}
        doc = decode_prelude(p.prepared_recipe("prerequisites", refs).binary())
        self.assertEqual(doc["imports"], ())
        self.assertEqual(doc["outputs"], names)
        ops = [row[0] for row in doc["nodes"]]
        self.assertEqual(ops.count(9), len(names))
        self.assertGreater(ops.count(1), len(names))
        self.assertGreater(ops.index(7), max(i for i, op in enumerate(ops) if op == 1))
        self.assertEqual({path for alias, path in doc["captures"]},
                         {"prepared_products/" + name for name in names})

    def test_prepared_dag_refuses_missing_or_extra_product(self):
        refs = {name: c.pin(self.root / name, b"product") for name in p.expected_names("prerequisites")}
        wrong = [dict(list(refs.items())[:1]), {**refs, "unexpected": c.pin(self.root / "unexpected", b"x")}]
        for values in wrong:
            with self.subTest(values=values), self.assertRaises(ValueError):
                p.prepared_recipe("prerequisites", values)

    def test_store_imports_all_five_and_only_publishes_real_root_name(self):
        records = {name: c.pin(self.root / name, b"product" + name.encode()) for name in store.PRODUCTS}
        selected = store.StoreProducts(self.root, {}, {}, {}, None, {}, records, {}, {}, None)
        with mock.patch.object(store.StoreProducts, "recheck", autospec=True) as recheck:
            doc = decode_prelude(selected.prelude().binary())
        self.assertEqual(recheck.call_count, 2)
        self.assertEqual(doc["imports"], tuple(store.PRIVATE[name] for name in store.PRODUCTS))
        self.assertEqual(doc["outputs"], ("hia-agent-store",))
        self.assertEqual(sum(row[0] == 9 for row in doc["nodes"]), 5)


class StoreFrameTests(unittest.TestCase):
    def setUp(self):
        self.parts = {"a": b"first", "b": b"second"}
        self.units = {name: {"id": i, "image_bytes": len(raw), "image_sha256": c.digest(raw)}
                      for i, (name, raw) in enumerate(self.parts.items())}
        self.group = {"role": 0, "units": ["a", "b"]}
        self.packet = struct.pack("<8s11Q", b"HIAUBPK1", 1, 2, 0, 5, 6, *([0] * 6)) + b"firstsecond"

    def test_exact_module_frame_preserves_every_filtered_byte(self):
        images = {}
        self.assertEqual(store.module_parts(self.packet, self.group, self.units, images), (b"first", b"second"))
        self.assertEqual(images, self.parts)

    def test_module_reserved_and_unused_slots_are_not_ignored(self):
        for index in (3, 6):
            raw = bytearray(self.packet)
            struct.pack_into("<Q", raw, 8 * index, 1)
            with self.subTest(index=index), self.assertRaises(ValueError):
                store.module_parts(bytes(raw), self.group, self.units, {})

    def test_module_trailing_and_truncated_bytes_are_refused(self):
        for raw in (self.packet + b"x", self.packet[:-1]):
            with self.subTest(size=len(raw)), self.assertRaises(ValueError):
                store.module_parts(raw, self.group, self.units, {})

    def test_module_corrupted_unit_is_refused(self):
        with self.assertRaises(ValueError):
            store.module_parts(self.packet[:-1] + b"x", self.group, self.units, {})

    def test_module_repeated_name_is_refused(self):
        with self.assertRaises(ValueError):
            store.module_parts(self.packet, {"role": 0, "units": ["a", "a"]}, self.units, {})

    def test_existing_unit_binding_cannot_be_replaced(self):
        with self.assertRaises(ValueError):
            store.module_parts(self.packet, self.group, self.units, {"a": b"wrong"})

    def root(self):
        units = {name: {"image_bytes": 1, "image_sha256": c.digest(raw)}
                 for name, raw in (("loader", b"L"), ("owner", b"O"), ("JSON_hub", b"J"))}
        return struct.pack("<8s4Q", b"HIA4PK01", 1, 1, 4, 1) + b"LOMETAJ", units

    def test_root_manifest_is_complete_and_not_a_digest_substitute(self):
        packet, units = self.root()
        images = {}
        self.assertEqual(store.root_parts(packet, b"META", units, images)["manifest"], b"META")
        self.assertEqual(set(images), {"loader", "owner", "JSON_hub"})
        with self.assertRaises(ValueError):
            store.root_parts(packet, b"ELSE", units, {})

    def test_root_extent_and_each_member_are_checked(self):
        packet, units = self.root()
        for raw in (packet[:-1], packet + b"x", packet[:-1] + b"K"):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                store.root_parts(raw, b"META", units, {})


class ExplicitMcpSelectionTests(unittest.TestCase):
    def test_current_and_historical_profile_counts_remain_separate(self):
        old, current = mcp.selection_fields(), mcp.selection_fields(current=True)
        self.assertEqual((old["default_public_tool_count"], old["compatibility_public_tool_count"]), (16, 14))
        self.assertEqual((current["default_public_tool_count"], current["compatibility_public_tool_count"]), (14, 12))
        self.assertNotEqual(old["schema"], current["schema"])
        self.assertEqual(current["controller_schema"], "hepta.hia.mcp.controller.v26")
        self.assertEqual(current["source_profile"], "hia-mcp-job-control-v1.json")
        self.assertEqual(current["source_profile_kind"], "current-Core-native-job-control-v1")

    def test_profile_selector_requires_a_boolean(self):
        for value in (0, 1, None, "current", [], {}):
            with self.subTest(value=value), self.assertRaises(ValueError):
                mcp.selection_fields(current=value)

    def test_current_alias_whitelist_is_exact(self):
        self.assertEqual(mcp.RELEASE_ALIASES, (
            ("hia-mcp-service-jobs-v1", "hia-mcp-service", 0o500),
            ("hia-mcp-service", "hia-mcp-service-legacy14", 0o500),
            ("hia-mcp-job-control-v1.json", "hia-mcp-job-control-v1.json", 0o400),
            ("HIA_JOB_CONTROL_V1_CATALOG_EXTENSION.json", "HIA_JOB_CONTROL_V1_CATALOG_EXTENSION.json", 0o400)))
        self.assertEqual(len(mcp.CONTROLLER_FILES), 19)
        self.assertEqual(len(set(mcp.CONTROLLER_FILES)), 19)

    def test_worker_publication_uses_original_four_argument_api(self):
        class Recipe:
            protocol = types.SimpleNamespace(number="03")
            def __init__(self): self.aliases, self.publications = [], []
            def import_product(self, name): return name.encode()
            def literal(self, value): return value
            def hexdigest(self, value): return c.digest(value).encode()
            def digest(self, value): return bytes.fromhex(c.digest(value))
            def concat(self, *parts): return b"".join(parts)
            def publish_release_alias(self, *values): self.aliases.append(values)
            def publish(self, *values): self.publications.append(values)
        recipe = Recipe()
        mcp.publish_default_mcp(recipe, current=True)
        self.assertEqual([(r[0], r[1], r[3]) for r in recipe.aliases], list(mcp.RELEASE_ALIASES))
        self.assertEqual(len(recipe.publications), 1)
        name, raw, mode, digest = recipe.publications[0]
        self.assertEqual((name, mode, digest), ("native-mcp-profile.json", 0o400, bytes.fromhex(c.digest(raw))))
        self.assertEqual(c.document(raw)["default_public_tool_count"], 14)
        recipe.protocol = types.SimpleNamespace(number="02")
        with self.assertRaises(ValueError):
            mcp.publish_default_mcp(recipe, current=True)


class McpLoadedSourceClosureTests(unittest.TestCase):
    """Real loaded-source reads on private files; no native dispatch."""
    def setUp(self):
        import hashlib
        import sys
        self.hashlib, self.sys = hashlib, sys
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-mcp-loaded-source-controls-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        (self.root / "tools").mkdir()
        self.capture = control.Capture()
        self.rows, self.values, self.registered = {}, {}, {}
        for name, raw in (("early", b"EARLY = 1\n"), ("late", b"LATE = 2\n")):
            path = self.root / "tools" / (name + ".py")
            path.write_bytes(raw)
            relative = path.relative_to(self.root).as_posix()
            self.rows[relative] = {"mode": "100644", "bytes": len(raw), "sha256": c.digest(raw),
                "blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}
            self.values[relative] = {"bytes": len(raw), "sha256": c.digest(raw)}
            module = types.ModuleType("_hia_mcp_closure_" + name)
            module.__file__ = str(path)
            self.registered[module.__name__] = module
        self.patched = mock.patch.dict(sys.modules, self.registered)
        self.patched.start(); self.addCleanup(self.patched.stop)
        self.jobs = c.modules()[2]
        self.authority = self.jobs.author.CurrentAuthority.__new__(self.jobs.author.CurrentAuthority)
        self.authority.capture = self.capture
        self.authority.root, self.authority.rows = self.root, self.rows
        self.authority.pins = {"tools/early.py": dict(self.values["tools/early.py"])}
        self.plan = {"test": "synthetic geometry, no native qualification"}
        self.variant = {"base_geometry": self.plan,
                        "current_source_pins": copy.deepcopy(self.authority.pins)}
        self.calls = []

    def replay(self, callback=None):
        producers = {family: {role: {"test": family + "/" + role} for role in control.PRODUCTS}
                     for family in ("base", "current-jobs")}
        def observe(*args):
            family, role, loaded = args[2], args[3], args[-1]
            self.calls.append({"family": family, "role": role, "loaded": copy.deepcopy(loaded)})
            if callback is not None:
                callback(family, role, loaded)
            return {"path": str(self.root / (family + "-" + role)),
                    "bytes": 3, "sha256": c.digest(b"ELF")}, b"ELF", {"test": "observation only"}
        with mock.patch.object(control, "current_plan", return_value=self.plan), \
             mock.patch.object(self.jobs, "current_variant", return_value=(self.variant, {}, self.authority)), \
             mock.patch.object(c, "_controller_report", side_effect=observe), \
             mock.patch("subprocess.Popen", side_effect=AssertionError("finite source control dispatched")):
            return c.inspect_mcp_producers(self.capture, {}, {}, {}, {}, b"seed", b"cold", producers)

    def test_all_six_reports_receive_the_complete_late_loaded_source_snapshot(self):
        self.replay()
        self.assertEqual([(r["family"], r["role"]) for r in self.calls],
                         [(f, r) for f in ("base", "current-jobs") for r in control.PRODUCTS])
        self.assertTrue(all(row["loaded"] == self.values for row in self.calls))
        self.capture.close()

    def test_early_variant_snapshot_is_preserved_separately(self):
        before = copy.deepcopy(self.variant)
        _, _, returned, _ = self.replay()
        self.assertEqual(returned, before)
        self.assertEqual(self.variant, before)
        self.assertEqual(set(returned["current_source_pins"]), {"tools/early.py"})
        self.assertEqual(set(self.authority.pins), {"tools/early.py", "tools/late.py"})

    def test_early_variant_cannot_contradict_the_full_original_source_pin(self):
        self.variant["current_source_pins"]["tools/early.py"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "early current source snapshot"):
            self.replay()
        self.assertEqual(self.calls, [])

    def test_loaded_source_absent_from_the_declared_core_tree_is_refused(self):
        del self.rows["tools/late.py"]
        with self.assertRaisesRegex(ValueError, "current source declaration absent"):
            self.replay()
        self.assertEqual(self.calls, [])

    def test_loaded_source_content_must_match_the_complete_declared_pin(self):
        (self.root / "tools/late.py").write_bytes(b"LATE = 3\n")
        with self.assertRaises(ValueError):
            self.replay()
        self.assertEqual(self.calls, [])

    def test_new_loaded_source_during_report_reconstruction_is_refused(self):
        def introduce(family, role, loaded):
            if len(self.calls) != 1:
                return
            raw = b"ADDED = 4\n"
            path = self.root / "tools/added.py"; path.write_bytes(raw)
            self.rows["tools/added.py"] = {"mode": "100644", "bytes": len(raw), "sha256": c.digest(raw),
                "blob": self.hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}
            module = types.ModuleType("_hia_mcp_closure_added"); module.__file__ = str(path)
            self.sys.modules[module.__name__] = module
        with self.assertRaisesRegex(ValueError, "current job-control author source closure changed"):
            self.replay(introduce)
        self.assertEqual(len(self.calls), 6)

    def test_loaded_source_changes_after_the_snapshot_are_refused(self):
        def alter(family, role, loaded):
            if len(self.calls) == 1:
                (self.root / "tools/late.py").write_bytes(b"LATE = 9\n")
        with self.assertRaises(ValueError):
            self.replay(alter)

    def test_loaded_source_removal_after_the_snapshot_is_refused(self):
        def remove(family, role, loaded):
            if len(self.calls) == 1:
                (self.root / "tools/late.py").unlink()
        with self.assertRaises((OSError, ValueError)):
            self.replay(remove)



class McpProducerObservationTests(unittest.TestCase):
    """Separate actual file custody for producer observations and reader loads."""
    def setUp(self):
        McpLoadedSourceClosureTests.setUp(self)
        self.variant.update(core="1" * 40, core_tree="2" * 40, core_root=str(self.root))
        self.compiler = {"path": str(self.root / "seed.bin"), "bytes": 1, "sha256": "3" * 64}
        self.cold = {"path": str(self.root / "cold.json"), "bytes": 1, "sha256": "4" * 64}
        self.folder = self.root.parent / (self.root.name + "-producer")
        self.folder.mkdir()
        self.addCleanup(__import__('shutil').rmtree, self.folder)
        self.observation = self.jobs.source_observation_document(
            self.variant, "bridge", self.compiler["sha256"], self.cold["sha256"], self.values)
        self.raw = c.encoded(self.observation)
        self.path = self.folder / self.jobs.SOURCE_OBSERVATION_NAME
        self.path.write_bytes(self.raw); self.path.chmod(0o400)
        self.reference = c.pin(self.path, self.raw)
        row = {**self.reference, "mode": 0o400, "physical": control.physical(self.path.lstat())}
        self.report = {"schema": self.jobs.SCHEMA,
                       "loaded_current_source_pins": copy.deepcopy(self.values),
                       "loaded_source_observation": self.reference,
                       "loaded_source_observation_before": {str(self.path): row},
                       "loaded_source_observation_after": {str(self.path): copy.deepcopy(row)},
                       "loaded_source_observation_closed": True}
        self.reader = copy.deepcopy(self.values)

    def read_observation(self, *, role="bridge", compiler=None, cold=None):
        manifest = c.modules()[3]
        with mock.patch.object(c, "ROOT", self.root), \
             mock.patch.object(manifest, "core_inputs", return_value=(self.root, self.rows, {})):
            return c._producer_source_observation(self.capture, self.folder, self.report,
                role, {}, self.variant, compiler or self.compiler, cold or self.cold, self.reader)

    def replace_observation(self, document):
        raw = c.encoded(document)
        self.path.chmod(0o600); self.path.write_bytes(raw); self.path.chmod(0o400)
        reference = c.pin(self.path, raw)
        row = {**reference, "mode": 0o400, "physical": control.physical(self.path.lstat())}
        self.report.update(loaded_source_observation=reference,
                           loaded_source_observation_before={str(self.path): row},
                           loaded_source_observation_after={str(self.path): copy.deepcopy(row)})

    def add_existing_source(self, name="tools/not_loaded.py"):
        raw = b"EXISTING_NOT_LOADED = 1\n"
        path = self.root / name; path.write_bytes(raw)
        self.rows[name] = {"mode": "100644", "bytes": len(raw), "sha256": c.digest(raw),
            "blob": self.hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}
        return name, {"bytes": len(raw), "sha256": c.digest(raw)}

    def test_complete_producer_observation_is_reconstructed_from_actual_core_bytes(self):
        loaded, fields = self.read_observation()
        self.assertEqual(loaded, self.values)
        self.assertEqual(fields, {k: v for k, v in self.report.items()
                                  if k not in ("schema", "loaded_current_source_pins")})
        self.capture.close()

    def test_reader_additional_loaded_sources_do_not_rewrite_producer_observation(self):
        name, pin = self.add_existing_source()
        module = types.ModuleType("_hia_mcp_reader_additional"); module.__file__ = str(self.root / name)
        self.sys.modules[module.__name__] = module
        self.authority.close_loaded_sources()
        self.reader = c._reader_source_snapshot(self.authority, self.variant["current_source_pins"])
        self.assertEqual(self.reader[name], pin)
        loaded, _ = self.read_observation()
        self.assertEqual(loaded, self.values)
        self.assertNotIn(name, loaded)
        self.capture.close()

    def test_legacy_v1_report_is_explicitly_refused_without_reclassification(self):
        self.report["schema"] = "hepta.hia.current-native-worker-job-control-products.v1"
        with self.assertRaisesRegex(ValueError, "explicit v2 original job producer report"):
            self.read_observation()

    def test_report_without_the_original_observation_is_refused(self):
        for key in tuple(self.report):
            if key not in ("schema", "loaded_current_source_pins"):
                del self.report[key]
        with self.assertRaisesRegex(ValueError, "complete original producer source observation"):
            self.read_observation()

    def test_reported_loaded_member_deletion_is_refused(self):
        del self.report["loaded_current_source_pins"]["tools/late.py"]
        with self.assertRaisesRegex(ValueError, "reported producer source set"):
            self.read_observation()

    def test_reported_loaded_pin_change_is_refused(self):
        self.report["loaded_current_source_pins"]["tools/late.py"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "reported producer source set"):
            self.read_observation()

    def test_reported_existing_but_not_producer_loaded_source_is_refused(self):
        name, pin = self.add_existing_source()
        self.report["loaded_current_source_pins"][name] = pin
        with self.assertRaisesRegex(ValueError, "reported producer source set"):
            self.read_observation()

    def test_observation_role_compiler_and_cold_are_independently_bound(self):
        for change in ({"role": "audit"}, {"compiler": {**self.compiler, "sha256": "5" * 64}},
                       {"cold": {**self.cold, "sha256": "6" * 64}}):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "observation document differs"):
                self.read_observation(**change)

    def test_observation_complete_identity_and_variant_are_not_ignored(self):
        for field, value in (("schema", "another-schema"), ("core", "5" * 40),
                             ("core_tree", "6" * 40), ("profile", "another-profile"),
                             ("variant", {"bytes": 1, "sha256": "7" * 64}),
                             ("independent_semantic_refinement_proof", True)):
            with self.subTest(field=field):
                changed = copy.deepcopy(self.observation); changed[field] = value
                self.replace_observation(changed); self.capture = control.Capture()
                with self.assertRaisesRegex(ValueError, "observation document differs"):
                    self.read_observation()

    def test_observation_unknown_extra_field_is_refused(self):
        self.replace_observation({**self.observation, "unrequested_authority": True})
        with self.assertRaisesRegex(ValueError, "observation document differs"):
            self.read_observation()

    def test_producer_source_not_in_the_actual_core_tree_is_refused(self):
        del self.rows["tools/late.py"]
        with self.assertRaisesRegex(ValueError, "current source declaration absent"):
            self.read_observation()

    def test_observed_source_pin_cannot_replace_actual_core_bytes(self):
        changed = copy.deepcopy(self.observation)
        changed["loaded_current_source_pins"]["tools/late.py"]["sha256"] = "0" * 64
        self.replace_observation(changed)
        with self.assertRaisesRegex(ValueError, "observation pin differs from Core"):
            self.read_observation()

    def test_snapshot_same_byte_replacement_breaks_original_custody(self):
        replacement = self.folder / "replacement"
        replacement.write_bytes(self.raw); replacement.chmod(0o400)
        os.replace(replacement, self.path)
        with self.assertRaisesRegex(ValueError, "physical custody"):
            self.read_observation()

    def test_snapshot_extra_output_cannot_hide_in_the_original_closed_set(self):
        self.report["loaded_source_observation_before"]["extra"] = {}
        self.report["loaded_source_observation_after"]["extra"] = {}
        with self.assertRaisesRegex(ValueError, "single actual producer output closure"):
            self.read_observation()

    def test_reader_loaded_module_removal_during_admission_is_refused(self):
        def remove(family, role, loaded):
            if len(self.calls) == 1:
                del self.sys.modules["_hia_mcp_closure_late"]
        with self.assertRaisesRegex(ValueError, "current job-control author source closure changed"):
            McpLoadedSourceClosureTests.replay(self, remove)


if __name__ == "__main__":
    unittest.main()

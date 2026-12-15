"""Keep the complete original cold graphs while deriving mutation lengths."""
from hashlib import sha256
from pathlib import Path
import gzip
import json
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from tools import generate_hia_cold_source_phase_plans as author
from tools.generate_hia_cold_qualification_plan import Plan
from tools.hia_cold_qualification_plan_parts import mutation_frame


PREDECESSORS = {
    "base": (1340550, 3394, "c4bf8874508ff2e8a6d9da90275912c133693102f6c2fbda7cf7adf76ef9645c"),
    "reference-names": (1184703, 8220, "0d9a2dce8365a026cec0c6c492174d95882e70b87995e292619915e6b138cf13"),
}
PREDECESSOR_SOURCE_BYTES = 474960


def legacy_frame(plan, handles, wrapper):
    head = plan.literal(b"HIAQMU01" + struct.pack(
        "<2Q", len(wrapper), PREDECESSOR_SOURCE_BYTES) + wrapper)
    return head, plan.concat(head, handles["source"])


def nodes(plan):
    result = []
    for index, (raw, description) in enumerate(plan.nodes):
        operation, identifier, count, size = struct.unpack_from("<4Q", raw)
        args = struct.unpack_from("<" + "Q" * count, raw, 32)
        data = raw[32 + count * 8:]
        if len(data) != size:
            raise AssertionError("node extent differs")
        result.append({"operation": operation, "id": identifier, "args": args,
                       "data": data, "label": description["label"], "index": index})
    return result


def collapse_frame(plan):
    """Replace only the new length expression with its frozen predecessor value.

    This is a review projection, never a runtime plan.  Every other operation,
    literal, scalar, call, assertion and publication must remain equal under the
    resulting handle renaming.  The native mutation verifier is not changed.
    """
    rows = nodes(plan)
    starts = [i for i, row in enumerate(rows)
              if row["operation"] == 2 and row["data"].startswith(b"HIAQMU01")]
    if len(starts) != 1:
        raise AssertionError("expected exactly one source mutation frame")
    start = starts[0]
    prefix = rows[start]
    if len(prefix["data"]) != 16:
        raise AssertionError("source length is still a literal")
    cursor = start + 1
    imported = []
    if rows[cursor]["operation"] == 1:
        if rows[cursor]["data"] != b"source":
            raise AssertionError("mutation depends on a different import")
        imported.append(rows[cursor])
        cursor += 1
    size, name, head, drop, request = rows[cursor:cursor + 5]
    if (size["operation"] != 10 or len(size["args"]) != 1
            or name["operation"] != 2 or name["args"]
            or head["operation"] != 4
            or head["args"] != (prefix["id"], size["id"], name["id"])
            or drop["operation"] != 11 or drop["args"] != head["args"]
            or request["operation"] != 4
            or request["args"] != (head["id"], size["args"][0])):
        raise AssertionError("mutation frame data flow differs")
    if struct.unpack_from("<Q", prefix["data"], 8)[0] != len(name["data"]):
        raise AssertionError("wrapper extent differs")
    replacement = {**head, "operation": 2, "args": (), "label": "",
                   "data": prefix["data"] + struct.pack("<Q", PREDECESSOR_SOURCE_BYTES)
                           + name["data"]}
    return [*rows[:start], replacement, *imported, *rows[cursor + 4:]]


def graph_mapping(before, after):
    old, new = nodes(before), collapse_frame(after)
    if len(old) != len(new):
        raise AssertionError("original operation inventory changed")
    live = {}
    mapping = []
    for left, right in zip(old, new):
        op = left["operation"]
        if (op, left["data"], left["label"], len(left["args"])) != (
                right["operation"], right["data"], right["label"], len(right["args"])):
            raise AssertionError(("original node changed", left["index"], right["index"]))
        if op in (4, 11):
            references = set(range(len(left["args"])))
        elif op == 5:
            references = {0, 1, *range(5, len(left["args"]))}
            if left["args"][3]:
                references.add(3)
        elif op == 6:
            references = {0, 1}
        elif op in (3, 7, 8, 9, 10, 12, 13, 14, 15, 16, 17):
            references = {0}
        else:
            references = set()
        expected = tuple(live[value] if i in references else value
                         for i, value in enumerate(left["args"]))
        if expected != right["args"]:
            raise AssertionError(("original dependencies changed", left["index"], right["index"]))
        if op == 11:
            for handle in left["args"]:
                del live[handle]
        if left["id"]:
            if (left["id"] in live or right["id"] == 0
                    or right["id"] in live.values()):
                raise AssertionError("live handle was overwritten")
            live[left["id"]] = right["id"]
        elif right["id"]:
            raise AssertionError("a side effect acquired a result")
        mapping.append({"old_node": left["index"], "new_node": right["index"],
                        "operation": op, "label": left["label"]})
    return mapping


class ColdSourcePhasePlanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch("tools.hia_cold_qualification_chain_plan.mutation_frame", legacy_frame), \
             patch.object(author, "mutation_frame", legacy_frame):
            cls.old = {"base": author.compose_base(author.ROOT),
                       "reference-names": author.compose_names()}
        cls.new = {"base": author.compose_base(author.ROOT),
                   "reference-names": author.compose_names()}

    def test_recovered_complete_authors_reproduce_exact_original_plans(self):
        for name, plan in self.old.items():
            raw = plan.pack()
            with self.subTest(phase=name):
                self.assertEqual((len(raw), len(plan.nodes), sha256(raw).hexdigest()),
                                 PREDECESSORS[name])

    def test_every_original_node_is_preserved_under_handle_renaming(self):
        for name, plan in self.new.items():
            with self.subTest(phase=name):
                mapping = graph_mapping(self.old[name], plan)
                self.assertEqual(len(mapping), PREDECESSORS[name][1])
                self.assertEqual(len(plan.nodes), len(mapping) + 4)

    def test_frame_uses_complete_captured_source_at_different_lengths(self):
        plan = Plan()
        handles = author.Imports(plan)
        head, request = mutation_frame(plan, handles, b"f13")
        for length in (0, 1, 31, 474309, PREDECESSOR_SOURCE_BYTES, 1048576):
            source = b"s" * length
            values = {}
            for row in nodes(plan):
                op, args = row["operation"], row["args"]
                if op == 1:
                    self.assertEqual(row["data"], b"source")
                    value = source
                elif op == 2:
                    value = row["data"]
                elif op == 10:
                    value = struct.pack("<Q", len(values[args[0]]))
                elif op == 4:
                    value = b"".join(values[handle] for handle in args)
                elif op == 11:
                    for handle in args:
                        del values[handle]
                    continue
                else:
                    self.fail("unexpected operation in mutation framing")
                values[row["id"]] = value
            with self.subTest(source_bytes=length):
                self.assertEqual(values[head], b"HIAQMU01" + struct.pack("<2Q", 3, length) + b"f13")
                self.assertEqual(values[request], values[head] + source)
                self.assertEqual(len(values[request]), 24 + 3 + length)

    def fixture_root(self, temporary):
        from tools.generate_hia_cold_toolchain_build import BUNDLE_RECIPE, phase_sources

        root = Path(temporary)
        recipe = (author.ROOT / BUNDLE_RECIPE).read_bytes()
        paths = [*phase_sources(recipe), BUNDLE_RECIPE, author.CATALOG, author.METADATA,
                 "examples/hia_bootstrap/bytesum.hepta", author.COMPILER_SOURCE,
                 author.CORE_INPUTS, author.EXPORT_INPUTS]
        for name in paths:
            destination = root / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(author.ROOT / name, destination)
        return root

    def test_regeneration_is_idempotent_and_preserves_other_54_catalog_entries(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = self.fixture_root(temporary)
            before = json.loads((root / author.CATALOG).read_bytes())
            author.generate(root)
            result = author.generate(root, check=True)
            self.assertEqual(result["changed"], [])
            first = {name: (root / name).read_bytes() for name in author.source_outputs(root)}
            self.assertEqual(author.generate(root)["changed"], [])
            self.assertEqual(first, {name: (root / name).read_bytes() for name in first})
            after = json.loads((root / author.CATALOG).read_bytes())
            for left, right in zip(before, after):
                if left["id"] not in {*self.new, "reference-core", "reference-exports",
                                      "modified-exports", "original-exports"}:
                    self.assertEqual(left, right)
                else:
                    self.assertEqual({k: v for k, v in left.items() if k not in ("plan_sha256", "node_count")},
                                     {k: v for k, v in right.items() if k not in ("plan_sha256", "node_count")})
            self.assertEqual(len(after), 60)
            qualification = json.loads((root / author.METADATA).read_bytes())["native_cold_qualification"]
            self.assertEqual(qualification["phase_plan_catalog"], after)
            self.assertEqual(qualification["qualification_wall_limit_seconds"], 180)
            self.assertEqual(qualification["cleanup_wall_limit_seconds"], 3)

    def test_mismatched_existing_catalog_is_refused_before_publication(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = self.fixture_root(temporary)
            before = {name: (root / name).read_bytes() for name in (author.CATALOG, author.METADATA,
                      author.PLANS + "base.hiacases", author.PLANS + "reference-names.hiacases")}
            changed = root / (author.PLANS + "reference-signed.hiacases")
            data = bytearray(changed.read_bytes())
            data[-1] ^= 1
            changed.write_bytes(data)
            with self.assertRaisesRegex(ValueError, "not bound by the catalog: reference-signed"):
                author.generate(root)
            self.assertEqual(before, {name: (root / name).read_bytes() for name in before})

    def test_metadata_conflicts_duplicates_and_changed_deadlines_are_not_normalized(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = self.fixture_root(temporary)
            raw = (root / author.METADATA).read_bytes()
            originals = {name: (root / name).read_bytes() for name in (author.CATALOG,
                         author.PLANS + "base.hiacases", author.PLANS + "reference-names.hiacases")}
            invalid = []
            for field, value in (("qualification_wall_limit_seconds", 181),
                                 ("cleanup_wall_limit_seconds", 4),
                                 ("phase_plan_catalog", [])):
                changed = json.loads(raw)
                changed["native_cold_qualification"][field] = value
                invalid.append(json.dumps(changed).encode())
            qualification = json.loads(raw)["native_cold_qualification"]
            invalid.append(b'{"native_cold_qualification":' + json.dumps(qualification).encode()
                           + b"," + raw[1:])
            for data in invalid:
                with self.subTest(metadata_sha256=sha256(data).hexdigest()):
                    (root / author.METADATA).write_bytes(data)
                    with self.assertRaises(ValueError):
                        author.generate(root)
                    self.assertEqual((root / author.METADATA).read_bytes(), data)
                    self.assertEqual(originals, {name: (root / name).read_bytes() for name in originals})

    def test_development_snapshot_includes_the_actual_authors_and_regression(self):
        from tools.hia_selfhost_contract import SOURCE_FILES

        self.assertIn("tests/test_hia_cold_source_phase_plans.py", SOURCE_FILES)
        script = '''import json, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from tools import generate_hia_cold_source_phase_plans as author
from tools.hia_selfhost_contract import SOURCE_FILES
author.source_outputs(author.ROOT)
missing = []
for module in list(sys.modules.values()):
    path = getattr(module, "__file__", None)
    if path and Path(path).resolve().is_relative_to(author.ROOT / "tools"):
        name = Path(path).resolve().relative_to(author.ROOT).as_posix()
        if name not in SOURCE_FILES:
            missing.append(name)
print(json.dumps(sorted(set(missing))))
'''
        output = subprocess.check_output(
            [sys.executable, "-I", "-B", "-c", script, str(author.ROOT)])
        self.assertEqual(json.loads(output), [])

    def test_cli_cannot_author_a_different_source_checkout(self):
        with tempfile.TemporaryDirectory() as temporary, \
             patch.object(sys, "argv", ["source-phase-author", "--source", temporary]):
            with self.assertRaisesRegex(ValueError, "selected source directory"):
                author.main()
            self.assertEqual(list(Path(temporary).iterdir()), [])


class ColdCoreSourceReferenceTests(unittest.TestCase):
    """Preserve all 504 original nodes while deriving current source counts."""

    @classmethod
    def setUpClass(cls):
        cls.inputs = author.core_reference_inputs(author.ROOT)
        cls.source = (author.ROOT / author.COMPILER_SOURCE).read_bytes()
        cls.old = Plan()
        author.reference_core(cls.old, author.Imports(cls.old), cls.inputs)
        cls.current = author.compose_reference_core(author.ROOT)

    def test_frozen_inputs_reproduce_the_complete_original_504_node_plan(self):
        self.assertEqual(self.inputs["structure"], {
            "functions": 127, "blocks": 1502,
            "backward_direct_calls": 1153, "direct_tail_self_calls": 1})
        raw = self.old.pack()
        self.assertEqual((len(raw), len(self.old.nodes), sha256(raw).hexdigest()),
                         (64761, 504, "1234727c5f130d51412fa2eaa7bd83d83fbc004cd1e8f86cf802a0cfedacc115"))

    def test_current_complete_graph_changes_only_two_source_derived_assertions(self):
        old, current = nodes(self.old), nodes(self.current)
        self.assertEqual(len(old), 504)
        self.assertEqual(len(current), 504)
        differences = []
        counts = author.compiler_structure(self.source)
        self.assertEqual((len(self.source), sha256(self.source).hexdigest()),
                         (477114, "07ee6df7b1ff1ede23ba23434d1324f0de29dec461b6a24ec7bafc530decf37f"))
        self.assertEqual(counts, {"functions": 127, "blocks": 1526,
                                 "backward_direct_calls": 1167, "direct_tail_self_calls": 1})
        self.assertEqual((len(self.current.pack()), sha256(self.current.pack()).hexdigest()),
                         (64761, "787285960f7e4ed3406702a175db927d731446a43d50aaef3dee00fb11725ff2"))
        for before, after in zip(old, current):
            if before != after:
                differences.append(before["index"])
                self.assertIn(before["index"], (498, 499))
                field = "blocks" if before["index"] == 498 else "backward_direct_calls"
                self.assertEqual(before["label"], "core-reference:actual-" + field)
                self.assertEqual(before["operation"], 7)
                self.assertEqual(after["args"], (*before["args"][:3], counts[field], before["args"][4]))
                self.assertEqual({k: v for k, v in before.items() if k != "args"},
                                 {k: v for k, v in after.items() if k != "args"})
        self.assertEqual(differences, [498, 499])
        self.assertEqual(len(self.old.pack()), len(self.current.pack()))
        self.assertEqual((author.ROOT / (author.PLANS + "reference-core.hiacases")).read_bytes(),
                         self.current.pack())

    def test_complete_borrowed_u64_source_and_plan_regression_remains_admitted(self):
        from tools import hia_borrowed_u64_cold_profile as retained_source

        # Complete source from the retained 81635e24 supplier, not a synthetic
        # count fixture. Its original profile and inverse remain unchanged.
        source = gzip.decompress((author.ROOT / (
            "tests/fixtures/hia_cold_core_borrowed_u64_source.hepta.gz")).read_bytes())
        self.assertEqual((len(source), sha256(source).hexdigest()), retained_source.COMPILER)
        self.assertEqual(author.compiler_structure(source), {
            "functions": 127, "blocks": 1516,
            "backward_direct_calls": 1156, "direct_tail_self_calls": 1})
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name, raw in ((author.CORE_INPUTS, (author.ROOT / author.CORE_INPUTS).read_bytes()),
                              (author.COMPILER_SOURCE, source)):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
            plan = author.compose_reference_core(root).pack()
        self.assertEqual((len(plan), sha256(plan).hexdigest()), retained_source.CURRENT_PLAN)
        predecessor = retained_source.plan_predecessor(plan)
        self.assertEqual((len(predecessor), sha256(predecessor).hexdigest()),
                         retained_source.PREVIOUS_PLAN)

    def test_invalid_compiler_source_and_foreign_module_are_refused(self):
        from hepta.hia_program import HIAProgramRejected

        for source in (self.source[:-4], self.source.replace(b"selfhost\n", b"foreign\n", 1),
                       self.source.replace(b'"function":"f36"', b'"function":"absent"', 1)):
            with self.subTest(source_sha256=sha256(source).hexdigest()), \
                    self.assertRaises((ValueError, HIAProgramRejected)):
                author.compiler_structure(source)
        for source in (self.source.decode(), bytearray(self.source)):
            with self.subTest(type=type(source).__name__), self.assertRaisesRegex(ValueError, "immutable"):
                author.compiler_structure(source)

    def test_changed_source_requires_normal_regeneration_without_writing_on_check(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = ColdSourcePhasePlanTests.fixture_root(self, temporary)
            author.generate(root)
            paths = (*author.source_outputs(root), author.CORE_INPUTS)
            before = {name: (root / name).read_bytes() for name in paths}
            source = root / author.COMPILER_SOURCE
            original = source.read_bytes()
            source.write_bytes((root / "examples/hia_bootstrap/bytesum.hepta").read_bytes())
            with self.assertRaisesRegex(ValueError, "actual compiler word helper is not unique"):
                author.generate(root, check=True)
            self.assertEqual(before, {name: (root / name).read_bytes() for name in paths})
            generated = author.compose_reference_core(root)
            actual = nodes(generated)
            changed_counts = author.compiler_structure(source.read_bytes())
            for index, field in enumerate(("functions", "blocks", "backward_direct_calls", "direct_tail_self_calls")):
                self.assertEqual(actual[497 + index]["args"][3], changed_counts[field])
            source.write_bytes(original)
            self.assertEqual(author.generate(root, check=True)["changed"], [])

    def test_unreviewed_reference_inputs_are_refused_before_any_publication(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = ColdSourcePhasePlanTests.fixture_root(self, temporary)
            paths = (author.CATALOG, author.METADATA, author.PLANS + "reference-core.hiacases")
            before = {name: (root / name).read_bytes() for name in paths}
            fixture = root / author.CORE_INPUTS
            original = fixture.read_bytes()
            for raw in (original + b"\n", original.replace(b'"blocks": 1502', b'"blocks": 1514', 1), b'{}'):
                self.assertNotEqual(raw, original)
                fixture.write_bytes(raw)
                with self.subTest(input_sha256=sha256(raw).hexdigest()), \
                        self.assertRaisesRegex(ValueError, "complete retained Core reference inputs"):
                    author.generate(root)
                self.assertEqual(before, {name: (root / name).read_bytes() for name in paths})

    def test_core_reference_author_dependencies_are_in_the_development_snapshot(self):
        from tools.hia_selfhost_contract import SOURCE_FILES

        self.assertIn(author.CORE_INPUTS, SOURCE_FILES)
        self.assertIn("tools/hia_cold_qualification_reference_plan.py", SOURCE_FILES)


class SourceFrameRecipeProfileTests(unittest.TestCase):
    """The new recipe selects two complete existing graphs, never arbitrary counts."""

    def fixture_root(self, directory):
        from tools import generate_hia_cold_toolchain_build as build

        root = Path(directory)
        recipe = (author.ROOT / build.BUNDLE_RECIPE).read_bytes()
        if struct.unpack_from("<Q", recipe, 16)[0] == 56:
            recipe = build.qualification_factory_predecessor(recipe)
        paths = [*build.phase_sources(recipe), build.BUNDLE_RECIPE,
                 author.CATALOG, author.METADATA]
        for name in paths:
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            if name == build.BUNDLE_RECIPE:
                target.write_bytes(recipe)
            else:
                shutil.copyfile(author.ROOT / name, target)
        return root

    def serialize(self, records):
        return b"HIAQPL01" + struct.pack("<3Q", len(records), 0, 0) + b"".join(
            struct.pack("<4Q", op, identifier, len(args), len(data))
            + struct.pack("<" + "Q" * len(args), *args) + data
            for op, identifier, args, data in records)

    def test_both_actual_complete_graphs_have_exact_old_and_forward_bytes(self):
        for name, expected in PREDECESSORS.items():
            raw = (author.ROOT / (author.PLANS + name + ".hiacases")).read_bytes()
            with self.subTest(phase=name):
                previous = author.source_frame_predecessor(raw, name)
                self.assertEqual((len(previous), struct.unpack_from("<Q", previous, 8)[0],
                                  sha256(previous).hexdigest()), expected)
                self.assertEqual(author._source_frame_expand(previous), raw)
                self.assertEqual(struct.unpack_from("<Q", raw, 8)[0], expected[1] + 4)

    def test_changed_old_call_budget_and_nonframe_literal_are_refused(self):
        for name in PREDECESSORS:
            raw = (author.ROOT / (author.PLANS + name + ".hiacases")).read_bytes()
            records = author._source_frame_records(raw)
            call_index = next(i for i, row in enumerate(records) if row[0] == 5)
            op, identifier, args, data = records[call_index]
            calls = list(records)
            calls[call_index] = (op, identifier, (*args[:2], 21, *args[3:]), data)
            literal_index = next(i for i, row in enumerate(records)
                                 if row[0] == 2 and row[3] and not row[3].startswith(b"HIAQMU01"))
            op, identifier, args, data = records[literal_index]
            literals = list(records)
            literals[literal_index] = (op, identifier, args, bytes([data[0] ^ 1]) + data[1:])
            for changed in (calls, literals):
                with self.subTest(phase=name, changed_index=call_index if changed is calls else literal_index):
                    with self.assertRaises(ValueError):
                        author.source_frame_predecessor(self.serialize(changed), name)

    def test_frame_must_measure_the_same_live_source_and_keep_all_operations(self):
        for name in PREDECESSORS:
            raw = (author.ROOT / (author.PLANS + name + ".hiacases")).read_bytes()
            records = author._source_frame_records(raw)
            start = author._source_frame_start(records)
            cursor = start + 1 + (records[start + 1][0] == 1)
            changed = list(records)
            op, identifier, args, data = changed[cursor]
            changed[cursor] = (op, identifier, (4096,), data)
            header = list(records)
            op, identifier, args, data = header[start]
            header[start] = (op, identifier, args, data[:8] + struct.pack("<Q", 129))
            for variant in (self.serialize(changed), self.serialize(header), raw + b"x", raw[:-1]):
                with self.subTest(phase=name, sha256=sha256(variant).hexdigest()), self.assertRaises(ValueError):
                    author.source_frame_predecessor(variant, name)
        with self.assertRaisesRegex(ValueError, "unknown"):
            author.source_frame_predecessor(b"", "reference-core")

    def test_recipe_changes_only_the_two_known_node_count_words(self):
        from tools import generate_hia_cold_toolchain_build as build

        raw = (author.ROOT / build.BUNDLE_RECIPE).read_bytes()
        if struct.unpack_from("<Q", raw, 16)[0] == 56:
            raw = build.qualification_factory_predecessor(raw)
        previous = build.qualification_helper_recipe(author.source_frame_recipe_predecessor(raw))
        expected = bytearray(previous)
        roots = struct.unpack_from("<Q", previous, 16)[0]
        for phase, _, count, _ in author.SOURCE_FRAME_PREDECESSORS.values():
            struct.pack_into("<Q", expected, 256 + (roots + phase) * 384 + 104, count + 4)
        actual = author.source_frame_recipe(author.ROOT, raw, profile=build.SOURCE_FRAME_PROFILE)
        self.assertEqual(actual, bytes(expected))
        self.assertEqual(author.source_frame_recipe_predecessor(actual), previous)
        self.assertEqual(build.original_qualification_recipe(previous),
                         build.original_qualification_recipe(
                             author.source_frame_recipe_predecessor(actual)))
        with self.assertRaisesRegex(ValueError, "original qualification"):
            build.original_qualification_recipe(actual)

    def test_actual_normalizer_is_explicit_and_idempotent_with_old_default_retained(self):
        from tools import generate_hia_cold_toolchain_build as build

        with tempfile.TemporaryDirectory() as directory:
            root = self.fixture_root(directory)
            path = root / build.BUNDLE_RECIPE
            previous = build.qualification_helper_recipe(author.source_frame_recipe_predecessor(path.read_bytes()))
            path.write_bytes(previous)
            self.assertEqual(build.normalize_bundle_recipe(path), previous)
            before = {str(p.relative_to(root)): p.read_bytes()
                      for p in root.rglob("*") if p.is_file()}
            current = build.normalize_bundle_recipe(path, source_phase_profile=build.SOURCE_FRAME_PROFILE)
            self.assertNotEqual(current, previous)
            self.assertEqual(build.normalize_bundle_recipe(path, source_phase_profile=build.SOURCE_FRAME_PROFILE),
                             current)
            self.assertEqual(before, {str(p.relative_to(root)):
                                     previous if p == path else p.read_bytes()
                                     for p in root.rglob("*") if p.is_file()})
            with self.assertRaisesRegex(ValueError, "original qualification"):
                build.normalize_bundle_recipe(path)
            self.assertEqual(path.read_bytes(), current)
            with self.assertRaisesRegex(ValueError, "unknown"):
                build.normalize_bundle_recipe(root / "absent", source_phase_profile="other")

    def test_every_actual_plan_and_the_whole_catalog_are_still_required(self):
        from tools import generate_hia_cold_toolchain_build as build

        with tempfile.TemporaryDirectory() as directory:
            root = self.fixture_root(directory)
            recipe = root / build.BUNDLE_RECIPE
            before = recipe.read_bytes()
            path = root / (author.PLANS + "reference-signed.hiacases")
            original = path.read_bytes()
            changed = bytearray(original);changed[-1] ^= 1
            path.write_bytes(changed)
            with self.assertRaisesRegex(ValueError, "not catalog-bound"):
                build.normalize_bundle_recipe(recipe, source_phase_profile=build.SOURCE_FRAME_PROFILE)
            self.assertEqual(recipe.read_bytes(), before)
            path.write_bytes(original)
            catalog = json.loads((root / author.CATALOG).read_bytes())
            metadata = json.loads((root / author.METADATA).read_bytes())
            row = next(row for row in catalog if row["id"] == "reference-signed")
            changed = bytearray(original)
            struct.pack_into("<Q", changed, 8, row["node_count"] + 1)
            path.write_bytes(changed)
            row.update(author.plan_pin(bytes(changed)))
            metadata["native_cold_qualification"]["phase_plan_catalog"] = catalog
            (root / author.CATALOG).write_text(json.dumps(catalog))
            (root / author.METADATA).write_text(json.dumps(metadata))
            with self.assertRaisesRegex(ValueError, "unrelated plan count"):
                build.normalize_bundle_recipe(recipe, source_phase_profile=build.SOURCE_FRAME_PROFILE)
            self.assertEqual(recipe.read_bytes(), before)

    def test_mixed_recipe_counts_changed_deadline_and_changed_metadata_refuse_without_write(self):
        from tools import generate_hia_cold_toolchain_build as build

        with tempfile.TemporaryDirectory() as directory:
            root = self.fixture_root(directory)
            recipe = root / build.BUNDLE_RECIPE
            previous = author.source_frame_recipe_predecessor(recipe.read_bytes())
            roots = struct.unpack_from("<Q", previous, 16)[0]
            mixed = bytearray(previous)
            struct.pack_into("<Q", mixed, 256 + (roots + 4) * 384 + 104, 8224)
            for raw in (bytes(mixed), previous[:-1], previous[:300] + bytes([previous[300] ^ 1]) + previous[301:]):
                recipe.write_bytes(raw)
                with self.assertRaises(ValueError):
                    build.normalize_bundle_recipe(recipe, source_phase_profile=build.SOURCE_FRAME_PROFILE)
                self.assertEqual(recipe.read_bytes(), raw)
            recipe.write_bytes(previous)
            original = (root / author.METADATA).read_bytes()
            for field, value in (("qualification_wall_limit_seconds", 181),
                                 ("cleanup_wall_limit_seconds", 4),
                                 ("phase_plan_catalog", [])):
                metadata = json.loads(original)
                metadata["native_cold_qualification"][field] = value
                (root / author.METADATA).write_text(json.dumps(metadata))
                with self.subTest(field=field), self.assertRaisesRegex(ValueError, "catalog or original deadlines"):
                    build.normalize_bundle_recipe(recipe, source_phase_profile=build.SOURCE_FRAME_PROFILE)
                self.assertEqual(recipe.read_bytes(), previous)

    def test_both_public_author_entries_reject_unknown_profile_before_source_access(self):
        for script, arguments in (
            ("generate_hia_cold_toolchain_build.py", ["--source", "/absent-source"]),
            ("hia_native_cold_prepare.py", ["--source", "/absent-source", "--base", "absent",
                                           "--preseed", "/absent-preseed", "--output", "/absent-output"]),
        ):
            with self.subTest(script=script):
                path = str(author.ROOT / "tools" / script)
                argv = [path, *arguments, "--source-phase-profile", "unknown-profile"]
                code = ("import sys,runpy;sys.path.insert(0," + repr(str(author.ROOT))
                        + ");sys.argv=" + repr(argv) + ";runpy.run_path("
                        + repr(path) + ",run_name='__main__')")
                result = subprocess.run(
                    [sys.executable, "-I", "-B", "-c", code],
                    capture_output=True, timeout=20)
                self.assertEqual(result.returncode, 2)
                self.assertIn(b"invalid choice", result.stderr)
                self.assertNotIn(b"Traceback", result.stderr)


class ColdExportsSourceLayoutTests(unittest.TestCase):
    """Select current byte extents while preserving all three complete graphs."""

    RETAINED = {
        "reference-exports": (
            1146904, 19310,
            "3b00323bf6a9ce932fd94223f68725f89c28a5a426c2c42f9865a58667a98356"),
        "modified-exports": (
            493540, 3816,
            "c14538188f94a5b6d984eee219359ba6b002543a8a220ab4082ccfb0d279b974"),
        "original-exports": (
            493540, 3816,
            "c14538188f94a5b6d984eee219359ba6b002543a8a220ab4082ccfb0d279b974"),
    }
    # Retained plan fixture values only. Production derives every source extent
    # from complete current helper bytes; it does not import these old lengths.
    RETAINED_SOURCE_BYTES = (
        2638, 2638, 2638, 2638, 2638, 2638, 2638, 2638,
        2656, 2638, 2657, 2638, 2655, 2657,
        2553, 2553, 2553, 2553, 2553, 2553, 2553, 2553,
        2553, 2553, 2553, 2553, 2553, 2572,
    )

    @classmethod
    def setUpClass(cls):
        cls.source = (author.ROOT / author.COMPILER_SOURCE).read_bytes()
        cls.layout, cls.total = author.word_bundle_layout(cls.source)
        cls.current = author.compose_exports(author.ROOT)
        cursor = 48
        cls.retained_layout = []
        if len(cls.layout) != len(cls.RETAINED_SOURCE_BYTES):
            raise AssertionError("complete original 28-case layout required")
        for row, size in zip(cls.layout, cls.RETAINED_SOURCE_BYTES):
            cls.retained_layout.append(
                {**row, "source_bytes": size, "record_offset": cursor})
            cursor += 24 + size + 2 * row["size"]
        cls.retained_total = cursor
        with patch.object(author, "word_bundle_layout",
                          return_value=(cls.retained_layout, cursor)):
            cls.retained = author.compose_exports(author.ROOT)

    def test_complete_original_three_plans_are_reproduced_without_execution(self):
        self.assertEqual(set(self.current), set(self.RETAINED))
        self.assertEqual(self.retained_total, 73854)
        for name, plan in self.retained.items():
            raw = plan.pack()
            with self.subTest(phase=name):
                self.assertEqual((len(raw), len(plan.nodes), sha256(raw).hexdigest()),
                                 self.RETAINED[name])
        self.assertEqual(self.retained["modified-exports"].pack(),
                         self.retained["original-exports"].pack())
        self.assertEqual(self.current["modified-exports"].pack(),
                         self.current["original-exports"].pack())

    def test_all_current_graph_differences_are_only_source_layout_arguments(self):
        for name in self.RETAINED:
            old, current = nodes(self.retained[name]), nodes(self.current[name])
            self.assertEqual(len(old), len(current))
            expected = {}
            if name == "reference-exports":
                by_name = {row["name"]: row for row in self.layout}
                seen = set()
                for row in old:
                    label = row["label"]
                    if label.endswith(":actual-source-bound-bundle-extent"):
                        case = label.split(":")[0]
                        if case not in seen:
                            self.assertEqual(row["operation"], 7)
                            expected[row["index"]] = (
                                *row["args"][:3], by_name[case]["source_bytes"],
                                row["args"][4])
                            seen.add(case)
                self.assertEqual(seen, set(by_name))
            else:
                # Existing import_reference_bundle: full header, digest
                # comparison, then 28 complete records of three words/slices.
                self.assertEqual(old[10]["operation"], 7)
                expected[10] = (*old[10]["args"][:3], self.total, old[10]["args"][4])
                for index, meta in enumerate(self.layout):
                    start = 16 + index * 6
                    at, size, source_bytes = (
                        meta["record_offset"], meta["size"], meta["source_bytes"])
                    for offset, value in enumerate((source_bytes, size, size)):
                        row = old[start + offset]
                        self.assertEqual(row["operation"], 7)
                        expected[start + offset] = (
                            row["args"][0], at + offset * 8, 8, value, row["args"][4])
                    for offset, (position, length) in enumerate((
                            (at + 24, source_bytes),
                            (at + 24 + source_bytes, size),
                            (at + 24 + source_bytes + size, size)), start=3):
                        row = old[start + offset]
                        self.assertEqual(row["operation"], 3)
                        expected[start + offset] = (row["args"][0], position, length)
                self.assertEqual(old[184]["operation"], 11)
                self.assertEqual(old[184]["args"], (7,))
            changed = []
            for index, (before, after) in enumerate(zip(old, current)):
                self.assertEqual({k: v for k, v in before.items() if k != "args"},
                                 {k: v for k, v in after.items() if k != "args"})
                self.assertEqual(after["args"], expected.get(index, before["args"]))
                if before != after:
                    changed.append(index)
            self.assertTrue(changed)
            self.assertEqual(
                [(row["args"], row["data"], row["label"])
                 for row in old if row["operation"] == 5],
                [(row["args"], row["data"], row["label"])
                 for row in current if row["operation"] == 5])
        reference = nodes(self.current["reference-exports"])
        publications = [row["data"] for row in reference if row["operation"] == 12]
        self.assertEqual(publications, [
            b"reference-scalar.bin", b"reference-allocator.bin",
            b"reference-dense.bin", b"reference-reordered.bin", b"word-reference.bin"])
        for name in ("modified-exports", "original-exports"):
            self.assertEqual(sum(row["label"] == "exports:same-round-actual-compiler-source"
                                 for row in nodes(self.current[name])), 1)

    def source_fixture(self, directory):
        root = Path(directory)
        for path in (author.COMPILER_SOURCE, author.EXPORT_INPUTS):
            target = root / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((author.ROOT / path).read_bytes())
        return root

    def test_complete_current_helper_bytes_drive_all_layouts_without_a_cache(self):
        with tempfile.TemporaryDirectory() as directory:
            root = self.source_fixture(directory)
            path = root / author.COMPILER_SOURCE
            first_end = self.source.index(
                b"\nend\n", self.source.index(b"\nfn f36("))
            changed = self.source[:first_end] + b"\n" + self.source[first_end:]
            self.assertEqual(author.compiler_structure(changed),
                             author.compiler_structure(self.source))
            path.write_bytes(changed)
            layout, total = author.word_bundle_layout(changed)
            self.assertEqual(total, self.total + 28)
            for index, (old, current) in enumerate(zip(self.layout, layout)):
                self.assertEqual(current, {
                    **old, "source_bytes": old["source_bytes"] + 1,
                    "record_offset": old["record_offset"] + index})
            produced = author.compose_exports(root)
            for name in self.current:
                self.assertNotEqual(produced[name].pack(), self.current[name].pack())
            path.write_bytes(self.source)
            repeated = author.compose_exports(root)
            self.assertEqual({name: plan.pack() for name, plan in repeated.items()},
                             {name: plan.pack() for name, plan in self.current.items()})

    def test_unreviewed_inputs_and_missing_or_ambiguous_helpers_are_refused(self):
        with tempfile.TemporaryDirectory() as directory:
            root = self.source_fixture(directory)
            inputs = root / author.EXPORT_INPUTS
            raw = inputs.read_bytes()
            for changed in (raw + b"\n", b'{"programs":[],"refusals":[]}'):
                inputs.write_bytes(changed)
                with self.subTest(input_sha256=sha256(changed).hexdigest()), \
                        self.assertRaisesRegex(ValueError, "complete retained exports inputs"):
                    author.compose_exports(root)
                self.assertEqual(inputs.read_bytes(), changed)
            inputs.write_bytes(raw)
            source = root / author.COMPILER_SOURCE
            start = self.source.index(b"\nfn f36(") + 1
            end = self.source.index(b"\nend\n", start) + 5
            for changed in (
                    self.source.replace(b"\nfn f36(", b"\nfn absent36(", 1),
                    self.source + b"\n" + self.source[start:end]):
                source.write_bytes(changed)
                with self.subTest(source_sha256=sha256(changed).hexdigest()), \
                        self.assertRaisesRegex(ValueError, "word helper is not unique"):
                    author.compose_exports(root)
                self.assertEqual(source.read_bytes(), changed)

    def test_normal_check_refuses_stale_plans_without_writes_then_regenerates(self):
        with tempfile.TemporaryDirectory() as directory:
            root = ColdSourcePhasePlanTests.fixture_root(self, directory)
            catalog = json.loads((root / author.CATALOG).read_bytes())
            metadata = json.loads((root / author.METADATA).read_bytes())
            for name, plan in self.retained.items():
                raw = plan.pack()
                (root / (author.PLANS + name + ".hiacases")).write_bytes(raw)
                (root / (author.PLANS + name + ".json")).write_text(
                    json.dumps(plan.describe(), separators=(",", ":")) + "\n")
                next(row for row in catalog if row["id"] == name).update(author.plan_pin(raw))
            metadata["native_cold_qualification"]["phase_plan_catalog"] = catalog
            (root / author.CATALOG).write_text(json.dumps(catalog))
            (root / author.METADATA).write_text(json.dumps(metadata))
            before = {str(path.relative_to(root)): path.read_bytes()
                      for path in root.rglob("*") if path.is_file()}
            with self.assertRaisesRegex(ValueError, "source phase regeneration required.*reference-exports"):
                author.generate(root, check=True)
            self.assertEqual(before, {str(path.relative_to(root)): path.read_bytes()
                                      for path in root.rglob("*") if path.is_file()})
            result = author.generate(root)
            self.assertEqual(set(result["plans"]), {
                author.PLANS + name + ".hiacases" for name in (
                    "base", "reference-names", "reference-core",
                    "reference-exports", "modified-exports", "original-exports")})
            self.assertFalse(result["whole_cold_qualified"])
            self.assertEqual(author.generate(root, check=True)["changed"], [])
            after = json.loads((root / author.CATALOG).read_bytes())
            for old, new in zip(catalog, after):
                if old["id"] not in self.RETAINED:
                    self.assertEqual(old, new)
                else:
                    self.assertEqual({k: v for k, v in old.items()
                                      if k not in ("plan_sha256", "node_count")},
                                     {k: v for k, v in new.items()
                                      if k not in ("plan_sha256", "node_count")})
            for name, plan in self.current.items():
                self.assertEqual((root / (author.PLANS + name + ".hiacases")).read_bytes(),
                                 plan.pack())

    def test_complete_inventory_and_new_development_dependencies_are_declared(self):
        from tools.hia_selfhost_contract import SOURCE_FILES

        inputs = author.exports_inputs(author.ROOT)
        self.assertEqual(set(inputs), {"programs", "refusals"})
        self.assertEqual([row["name"] for row in inputs["programs"]],
                         ["scalar", "allocator", "dense", "reordered"])
        self.assertEqual([len(row["calls"]) for row in inputs["programs"]], [74, 5, 128, 74])
        self.assertEqual(len(inputs["refusals"]), 27)
        self.assertEqual(len(self.layout), 28)
        manifest = (author.ROOT / "MANIFEST.in").read_text().splitlines()
        for name in (
                author.EXPORT_INPUTS,
                "tools/generate_hia_cold_exports_plan.py",
                "tools/generate_hia_cold_export_word_source.py"):
            with self.subTest(path=name):
                self.assertIn(name, SOURCE_FILES)
                self.assertIn("include " + name, manifest)


if __name__ == "__main__":
    unittest.main()

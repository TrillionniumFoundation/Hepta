"""Keep the complete original cold graphs while deriving mutation lengths."""
from hashlib import sha256
from pathlib import Path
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
                 "examples/hia_bootstrap/bytesum.hepta"]
        for name in paths:
            destination = root / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(author.ROOT / name, destination)
        return root

    def test_regeneration_is_idempotent_and_preserves_other_58_catalog_entries(self):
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
                if left["id"] not in self.new:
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


if __name__ == "__main__":
    unittest.main()

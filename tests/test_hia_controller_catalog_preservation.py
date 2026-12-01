"""Source-only custody controls for Controller stage catalog regeneration."""
from pathlib import Path
from hashlib import sha256
import ast
import struct
from copy import deepcopy
import json
import tempfile
import unittest
from unittest import mock
from types import SimpleNamespace

from tools import generate_hia_native_controller_release as author
from tools.generate_hia_release_extension_catalog import generated_table
from tools.hia_native_release_dependencies import read_source_table

ROOT = Path(__file__).resolve().parents[1]
TABLE = "examples/hia_bootstrap/release_stage_sources.tsv"
FIXTURE = "tests/fixtures/hia_controller_catalog_author_original_v1.json"
ORIGINAL_SHA256 = "d30c5a2f129a8e5f4604ac8c1ec4087bad33bbb5bfe55e6efb6d8b51fab7dace"


def original_author():
    value = json.loads((ROOT / FIXTURE).read_bytes())
    raw = value["source"].encode("utf-8")
    if value["sha256"] != ORIGINAL_SHA256 or len(raw) != 18324 or sha256(raw).hexdigest() != ORIGINAL_SHA256:
        raise ValueError("original Controller author whole source differs")
    return raw



MERGE_FIXTURE = "tests/fixtures/hia_controller_catalog_merge_9cd_b7_v1.json"
MERGE_PARENTS = {
    "runtime": ("9cd831f8d79410059ebf5cfe2821fcaa4a1e538b", 19383,
                "34e4d447078787b384f4c0903e1222864fc945205c7452282fcfcd97f0a2cf64"),
    "catalog": ("b7aba0522f926f34d1e1699c136a857c09c2cdbd", 21959,
                "eeeb6f033dc1bb3ed34db151a4d554eb7d07c0a65b855e056ecf47ce5e90287e"),
}


def merge_parent_authors():
    value = json.loads((ROOT / MERGE_FIXTURE).read_bytes())
    if (set(value) != {"schema", "path", "parents"}
            or value["schema"] != "hepta.hia.controller-catalog-merge-parents.v1"
            or value["path"] != "tools/generate_hia_native_controller_release.py"
            or set(value["parents"]) != set(MERGE_PARENTS)):
        raise ValueError("controller merge parent inventory differs")
    result = {}
    for role, (commit, size, digest) in MERGE_PARENTS.items():
        record = value["parents"][role]
        raw = record["source"].encode("utf-8")
        if (set(record) != {"commit", "bytes", "sha256", "source"}
                or record["commit"] != commit or record["bytes"] != size
                or record["sha256"] != digest or len(raw) != size
                or sha256(raw).hexdigest() != digest):
            raise ValueError("complete controller merge parent differs: " + role)
        result[role] = ast.parse(raw)
    return result


def expected_merged_author():
    """The complete catalog parent plus the exact reviewed HTTP parent changes."""
    parents = merge_parent_authors()
    expected = deepcopy(parents["catalog"])
    runtime = {node.name: node for node in parents["runtime"].body
               if isinstance(node, (ast.FunctionDef, ast.ClassDef))}
    catalog = {node.name: node for node in parents["catalog"].body
               if isinstance(node, (ast.FunctionDef, ast.ClassDef))}
    specifications = deepcopy(runtime["specifications"])
    def audit_magic(function):
        matches = [node for node in ast.walk(function)
                   if isinstance(node, ast.Tuple) and len(node.elts) == 9
                   and isinstance(node.elts[0], ast.Constant) and node.elts[0].value == 2
                   and isinstance(node.elts[1], ast.Constant)
                   and node.elts[1].value == "hia-mcp-request-audit"]
        if len(matches) != 1:
            raise ValueError("one exact audit specification required")
        return matches[0]
    runtime_audit = audit_magic(specifications)
    if (not isinstance(runtime_audit.elts[2], ast.Constant)
            or runtime_audit.elts[2].value != b"HIARAU01"
            or ast.dump(audit_magic(catalog["specifications"]).elts[2])
                != ast.dump(ast.parse("audit.PACK_MAGIC", mode="eval").body)):
        raise ValueError("reviewed audit magic transition differs")
    runtime_audit.elts[2] = deepcopy(audit_magic(catalog["specifications"]).elts[2])
    replacements = {"specifications": specifications,
                    "delivery_source": runtime["delivery_source"],
                    "build_recipe": runtime["build_recipe"]}
    expected.body = [deepcopy(replacements[node.name])
                     if isinstance(node, ast.FunctionDef) and node.name in replacements
                     else node for node in expected.body]
    return expected


class ControllerAuthorMergeTests(unittest.TestCase):
    def test_fixed_original_catalog_contract_matches_its_complete_parent(self):
        # This preserves the historical catalog assertion on its original domain.
        original = ast.parse(original_author())
        catalog = merge_parent_authors()["catalog"]
        old = {n.name: ast.dump(n, include_attributes=False) for n in original.body
               if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name != "main"}
        new = {n.name: ast.dump(n, include_attributes=False) for n in catalog.body
               if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name in old}
        self.assertEqual(new, old)

    def test_current_complete_author_is_exact_reviewed_parent_composition(self):
        actual = ast.parse((ROOT / "tools/generate_hia_native_controller_release.py").read_bytes())
        self.assertEqual(ast.dump(actual, include_attributes=False),
                         ast.dump(expected_merged_author(), include_attributes=False))


def subset(raw, maximum):
    rows = [row for row in raw.decode("ascii").splitlines()[1:]
            if int(row.split("\t")[1]) <= maximum]
    count = sum(row.startswith("output\t") for row in rows)
    return ("\n".join([f"stage\t{maximum}\t{count}", *rows]) + "\n").encode("ascii")


class ControllerCatalogPreservationTests(unittest.TestCase):
    def setUp(self):
        self.raw = (ROOT / TABLE).read_bytes()
        self.rows = self.raw.decode("ascii").splitlines()
        self.group = [row for row in self.rows[1:] if row.split("\t")[1] == "11"]

    def test_real_current_catalog_is_exact_registered_native_dags(self):
        expected, record = generated_table(ROOT, source_table=self.raw)
        self.assertEqual(expected, self.raw)
        admitted = author._admit_controller_catalog(self.raw, ROOT)
        self.assertEqual(admitted["stages"], record["stages"])
        self.assertEqual(admitted["publications"], read_source_table(expected)["publications"])

    def test_old_numeric_guard_rejects_this_actual_current_catalog(self):
        tree = ast.parse(original_author())
        candidates = [n for n in ast.walk(tree) if isinstance(n, ast.Assert)
                      and "len(header)" in ast.unparse(n.test)
                      and "int(header[1])" in ast.unparse(n.test)]
        self.assertEqual(len(candidates), 1)
        guard = compile(ast.Expression(candidates[0].test), "<fixed-original-guard>", "eval")
        self.assertGreater(int(self.rows[0].split("\t")[1]), 16)
        self.assertFalse(eval(guard, {"header": self.rows[0].split("\t")}))

    def test_old_row_reassembly_moves_real_registered_extensions(self):
        # This is the exact old row-selection relation, isolated from its
        # already-refusing numeric guard; no old author PASS is claimed.
        old = [row for row in self.rows[1:] if int(row.split("\t")[1]) < 11]
        old += self.group
        old += [row for row in self.rows[1:] if int(row.split("\t")[1]) > 11]
        self.assertNotEqual(old, self.rows[1:])
        first_11 = next(i for i, row in enumerate(self.rows) if row.startswith("stage\t11\t"))
        self.assertTrue(any(row.startswith("stage\t27\t") for row in self.rows[:first_11]))

    def test_current_replacement_preserves_every_other_row_and_position(self):
        changed = list(self.group)
        where = next(i for i, row in enumerate(changed) if row.startswith("framing\t"))
        changed[where] += "-source-control"
        value = author._replace_controller_group(self.raw, changed)
        expected = list(self.rows)
        for i, row in enumerate(expected):
            if row == self.group[where]:
                expected[i] = changed[where]
        self.assertEqual(value, ("\n".join(expected) + "\n").encode("ascii"))
        self.assertEqual(author._replace_controller_group(self.raw, self.group), self.raw)

    def test_original_ten_stage_aggregate_appends_complete_eleven(self):
        before = subset(self.raw, 10)
        self.assertEqual(author._admit_controller_catalog(before, ROOT)["stages"], 10)
        value = author._replace_controller_group(before, self.group)
        self.assertEqual(read_source_table(value)["stages"], 11)
        self.assertEqual(value.decode("ascii").splitlines()[1:],
                         before.decode("ascii").splitlines()[1:] + self.group)

    def test_original_fourteen_stage_aggregate_preserves_whole_rows(self):
        before = subset(self.raw, 14)
        self.assertEqual(author._admit_controller_catalog(before, ROOT)["stages"], 14)
        self.assertEqual(author._replace_controller_group(before, self.group), before)

    def test_unknown_extension_is_rejected_before_any_author_or_product_write(self):
        rows = list(self.rows)
        stages, count = map(int, rows[0].split("\t")[1:])
        rows[0] = f"stage\t{stages + 1}\t{count + 1}"
        rows += [f"stage\t{stages + 1}\tnative-release-dag-unregistered",
                 f"output\t{stages + 1}\tunregistered-output"]
        bad = ("\n".join(rows) + "\n").encode("ascii")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            paths = self._copy_current_inputs(root)
            table = root / TABLE
            table.write_bytes(bad)
            with mock.patch.object(author, "ROOT", root), mock.patch.object(
                    author, "specifications", side_effect=AssertionError("author must not run")):
                with self.assertRaisesRegex(ValueError, "unrecognized stage"):
                    author.main()
            self.assertEqual(table.read_bytes(), bad)
            self.assertEqual({str(p.relative_to(root)) for p in root.rglob("*") if p.is_file()},
                             set(paths))
            for name in paths:
                if name != TABLE:
                    self.assertEqual((root / name).read_bytes(), (ROOT / name).read_bytes())

    def test_declared_count_cannot_omit_registered_current_extension(self):
        maximum = int(self.rows[0].split("\t")[1])
        bad = subset(self.raw, maximum - 1)
        with self.assertRaisesRegex(ValueError, "registered current DAGs"):
            author._admit_controller_catalog(bad, ROOT)

    def test_unknown_marker_and_noncanonical_lines_are_refused(self):
        bad = self.raw.replace(b"native-release-dag-helper_extensions",
                               b"native-release-dag-foreign", 1)
        with self.assertRaisesRegex(ValueError, "unrecognized stage"):
            author._admit_controller_catalog(bad, ROOT)
        with self.assertRaisesRegex(ValueError, "canonical whole lines"):
            author._admit_controller_catalog(self.raw.replace(b"\n", b"\r\n"), ROOT)

    def test_split_controller_group_cannot_discard_or_move_another_stage(self):
        rows = list(self.rows)
        at = next(i for i, row in enumerate(rows) if row == self.group[1])
        rows.insert(at, rows.pop(next(i for i, row in enumerate(rows)
                                     if row.startswith("need\t10\t"))))
        bad = ("\n".join(rows) + "\n").encode("ascii")
        with self.assertRaisesRegex(ValueError, "contiguous"):
            author._replace_controller_group(bad, self.group)

    def test_late_table_change_is_rejected_before_product_publication(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            table = root / TABLE
            table.parent.mkdir(parents=True)
            before = subset(self.raw, 10)
            table.write_bytes(before)
            original_replace = author._replace_controller_group
            def changed(raw, rows):
                result = original_replace(raw, rows)
                table.write_bytes(before + b"\n")
                return result
            recipe = SimpleNamespace(binary=lambda: b"source-only-test-recipe",
                                     published=["hia-source-contract"])
            document = {"functions": []}
            with mock.patch.object(author, "ROOT", root), \
                    mock.patch.object(author, "specifications", return_value=[]), \
                    mock.patch.object(author, "filter_policy", return_value="source-only"), \
                    mock.patch.object(author.filters, "source_program", return_value="source-only"), \
                    mock.patch.object(author, "delivery_source", return_value="source-only"), \
                    mock.patch.object(author, "document", return_value=document), \
                    mock.patch.object(author, "render_assembly", return_value="source-only"), \
                    mock.patch.object(author, "build_recipe", return_value=(recipe, [])), \
                    mock.patch.object(author, "_replace_controller_group", side_effect=changed):
                with self.assertRaisesRegex(ValueError, "changed during authoring"):
                    author.main()
            self.assertEqual({str(p.relative_to(root)) for p in root.rglob("*") if p.is_file()},
                             {TABLE})


    def _copy_current_inputs(self, root):
        from tools.hia_native_release_dependencies import PROGRAMS, registered_dags
        paths = [TABLE, "tools/generate_hia_release_owner.py"]
        paths += [PROGRAMS + "release_stage_" + name + ".hiastd" for name in registered_dags(ROOT)]
        for name in paths:
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((ROOT / name).read_bytes())
        return paths

    def test_current_catalog_parsers_use_exact_captured_bytes(self):
        import tools.generate_hia_release_extension_catalog as catalog
        real = catalog.generated_table
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._copy_current_inputs(root)
            path = root / "examples/hia_bootstrap/release_stage_helper_extensions.hiastd"
            initial = path.read_bytes()
            def changed(view, **kwargs):
                self.assertNotEqual(Path(view), root)
                self.assertEqual((Path(view) / path.relative_to(root)).read_bytes(), initial)
                path.write_bytes(initial + b"\x00")
                return real(view, **kwargs)
            with mock.patch.object(catalog, "generated_table", side_effect=changed):
                with self.assertRaisesRegex(ValueError, "inputs changed during capture"):
                    author._admit_controller_catalog(self.raw, root)

    def test_late_native_graph_change_is_rejected_before_product_publication(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            paths = self._copy_current_inputs(root)
            path = root / "examples/hia_bootstrap/release_stage_helper_extensions.hiastd"
            initial = path.read_bytes()
            def changed():
                path.write_bytes(initial + b"\x00")
                return []
            names = [row.split("\t")[2] for row in self.group if row.startswith("output\t")]
            recipe = SimpleNamespace(binary=lambda: b"source-only-test-recipe", published=names)
            with mock.patch.object(author, "ROOT", root), \
                    mock.patch.object(author, "specifications", side_effect=changed), \
                    mock.patch.object(author, "filter_policy", return_value="source-only"), \
                    mock.patch.object(author.filters, "source_program", return_value="source-only"), \
                    mock.patch.object(author, "delivery_source", return_value="source-only"), \
                    mock.patch.object(author, "document", return_value={"functions": []}), \
                    mock.patch.object(author, "render_assembly", return_value="source-only"), \
                    mock.patch.object(author, "build_recipe", return_value=(recipe, [])):
                with self.assertRaisesRegex(ValueError, "inputs changed during authoring"):
                    author.main()
            self.assertEqual({str(p.relative_to(root)) for p in root.rglob("*") if p.is_file()},
                             set(paths))
            for name in paths:
                if root / name != path:
                    self.assertEqual((root / name).read_bytes(), (ROOT / name).read_bytes())




class ControllerHttpBridgeReferenceTests(unittest.TestCase):
    """Execute generated source policies with their exact byte-buffer intrinsics.

    This is a source-policy regression, independent of native release qualification.
    The HTTP packer constructs the valid output used by the controller verifier.
    """

    @classmethod
    def setUpClass(cls):
        cls.row, = [row for row in author.specifications() if row["mode"] == 5]
        cls.count = len(cls.row["roles"])
        cls.head = 8 + cls.count * 8 + 64
        cls.reference_at = cls.head + cls.count - 2
        cls.pack_policy = cls._policy(author.http.packer_source())
        cls.delivery_policy = cls._policy(author.delivery_source([cls.row]))

    @staticmethod
    def _policy(source):
        def store(buffer, offset, value):
            buffer[offset] = value
        namespace = {"__builtins__": {}, "readbuf": bytes, "mutbuf": bytearray,
                     "u32": int, "u64": int, "bool": bool, "byte": lambda b, i: b[i],
                     "length": len, "store": store, "choose": lambda p, a, b: a if p else b}
        exec(compile(source, "<generated-controller-policy>", "exec"), namespace)
        return namespace

    def _wire(self, bridge_size=4096, *, reference=None, magic=None):
        pin, audit_pin = bytes(range(32)), bytes(reversed(range(32)))
        if reference is None:
            reference = author.http.BRIDGE_REFERENCE_MAGIC + struct.pack("<Q", bridge_size) + pin
        parts = [bytes([i % 251 + 1]) for i in range(self.count - 2)]
        parts += [reference, b"a" * 64]
        return ((author.http.PACKER_MAGIC if magic is None else magic)
                + struct.pack("<" + "Q" * self.count, *(len(p) for p in parts))
                + pin + audit_pin + b"".join(parts))

    def _pack(self, wire):
        output = bytearray(len(self.row["prefix"]) + len(wire))
        size = self.pack_policy["pack"](wire, output, bytearray(65536))
        return size, bytes(output[:size]) if size <= len(output) else b""

    def _deliver(self, wire, executable):
        request = author.DELIVERY_WIRE + struct.pack("<3Q", 5, len(wire), len(executable))
        output = bytearray(b"unchanged")
        result = self.delivery_policy["check"](request + wire + executable, output,
                                                bytearray(65536))
        return result, bytes(output)

    def _valid(self, bridge_size=4096):
        wire = self._wire(bridge_size)
        size, executable = self._pack(wire)
        self.assertLess(size, 4294967294)
        self.assertEqual(size, len(executable))
        result, output = self._deliver(wire, executable)
        self.assertEqual((result, output[:8]), (8, author.DELIVERY_OK))
        hole = self.row["holes"]["bridge_size"]
        self.assertEqual(int.from_bytes(executable[hole:hole + 4], "little"), bridge_size)
        return wire, executable

    def _corrupt_reference(self, wire, executable, relative, raw, *, declared_size=None):
        wire, executable = bytearray(wire), bytearray(executable)
        at = self.reference_at + relative
        wire[at:at + len(raw)] = raw
        offset = len(self.row["prefix"]) + self.reference_at - self.head + relative
        executable[offset:offset + len(raw)] = raw
        if declared_size is not None:
            struct.pack_into("<I", executable, self.row["holes"]["bridge_size"], declared_size)
        return bytes(wire), bytes(executable)

    def _both_refuse(self, wire, executable):
        self.assertEqual(self._pack(wire)[0], 4294967295)
        result, output = self._deliver(wire, executable)
        self.assertEqual(result, 4294967295)
        self.assertEqual(output, b"unchanged")

    def test_current_http_magic_and_48_byte_reference_round_trip(self):
        self.assertEqual(self.row["magic"], b"HIAMHP02")
        self.assertEqual(author.http.PACKER_MAGIC, b"HIAMHP02")
        self.assertEqual(author.http.BRIDGE_REFERENCE_MAGIC, b"HIAMBR01")
        wire, _ = self._valid()
        self.assertEqual(int.from_bytes(wire[8 + (self.count - 2) * 8:
                                             16 + (self.count - 2) * 8], "little"), 48)

    def test_bridge_size_bounds_and_rejected_values_use_embedded_size(self):
        for size in (64, 16777216):
            with self.subTest(accepted=size):
                self._valid(size)
        wire, executable = self._valid()
        for size in (0, 63, 16777217, 4294967295):
            with self.subTest(rejected=size):
                bad = self._corrupt_reference(wire, executable, 8, struct.pack("<Q", size),
                                               declared_size=size)
                self._both_refuse(*bad)

    def test_reference_magic_and_digest_refused_even_when_payloads_agree(self):
        wire, executable = self._valid()
        for relative, value in ((0, b"HIAMBR99"), (16, b"\xff")):
            with self.subTest(reference_offset=relative):
                self._both_refuse(*self._corrupt_reference(wire, executable, relative, value))

    def test_reference_extent_and_old_wire_magic_are_refused(self):
        reference = author.http.BRIDGE_REFERENCE_MAGIC + struct.pack("<Q", 4096) + bytes(range(32))
        for changed in (reference[:-1], reference + b"\0"):
            with self.subTest(reference_bytes=len(changed)):
                wire = self._wire(reference=changed)
                self.assertEqual(self._pack(wire)[0], 4294967295)
                self.assertEqual(self.delivery_policy["embedded_fields_5"](
                    bytes(32) + wire, bytearray(65536)), 1)
        _, executable = self._valid()
        self._both_refuse(self._wire(magic=b"HIAMHP01"), executable)

    def test_delivery_refuses_corrupt_executable_after_valid_packer_output(self):
        wire, executable = self._valid()
        changed = bytearray(executable)
        changed[len(self.row["prefix"])] ^= 1
        self.assertEqual(self._deliver(wire, bytes(changed))[0], 4294967295)


if __name__ == "__main__":
    unittest.main()

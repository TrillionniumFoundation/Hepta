"""The independent CT36 reader admits the entire literal source declaration."""
import ast
import base64
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
import zlib
from tools import read_hia_cold_native_transport_controls as reader

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = "tests/fixtures/hia_cold_transport_source_inventory_history_v1.json"
FIXTURE_SHA256 = "e604ad483ee44793acfe5302a038dca2cb0a53f5c33c5e456e100c59afb5d7d5"

class LiteralCapture:
    def __init__(self, raw):
        self.value = raw
    def raw(self, path, expected=None):
        return self.value

class ColdTransportSourceInventoryTests(unittest.TestCase):
    def inventory(self, declaration):
        with tempfile.TemporaryDirectory() as area:
            root = Path(area)
            source = ("CONTRACT_PATH = 'docs/HIA_SELFHOST_CORE_SUPPORT.json'\n"
                      "SOURCE_FILES = ('tools/hia_selfhost_contract.py', 'a.txt')\n"
                      + declaration)
            contract = {"source_identity": {"files": {"native.hepta": "0" * 64}}}
            return reader.source_inventory(LiteralCapture(source.encode()), contract, root=root)

    def test_original_literal_domain_is_preserved(self):
        actual = self.inventory("")
        self.assertEqual(actual, {"tools/hia_selfhost_contract.py", "a.txt",
                         "native.hepta", "docs/HIA_SELFHOST_CORE_SUPPORT.json"}
                         | set(reader.SOURCE_INPUTS) | set(reader.NEW_INPUTS))

    def test_all_literal_additions_and_named_expansions_are_included(self):
        actual = self.inventory("MORE = ('b.txt', 'c.txt')\n"
                                "SOURCE_FILES += (*MORE, 'd.txt')\n"
                                "SOURCE_FILES += ('e.txt', 'a.txt')\n")
        self.assertEqual(actual - self.inventory(""), {"b.txt", "c.txt", "d.txt", "e.txt"})

    def test_nonliteral_or_nonadditive_extensions_are_refused(self):
        for declaration in ("SOURCE_FILES += list(('b.txt',))\n",
                            "SOURCE_FILES += ['b.txt']\n",
                            "SOURCE_FILES *= ('b.txt',)\n",
                            "SOURCE_FILES += (3,)\n",
                            "SOURCE_FILES += (*unknown(),)\n"):
            with self.subTest(declaration=declaration), self.assertRaises((ValueError, AssertionError)):
                self.inventory(declaration)

    def test_cyclic_missing_and_duplicate_literal_names_are_refused(self):
        for declaration in ("MORE = (*SOURCE_FILES,)\nSOURCE_FILES += (*MORE,)\n",
                            "SOURCE_FILES += (*MISSING,)\n",
                            "MORE = ('b.txt',)\nMORE = ('c.txt',)\nSOURCE_FILES += (*MORE,)\n"):
            with self.subTest(declaration=declaration), self.assertRaises((ValueError, AssertionError)):
                self.inventory(declaration)

    def test_added_paths_keep_the_original_safe_path_boundary(self):
        for name in ("../outside", "/absolute", "x/../outside", ""):
            with self.subTest(name=name), self.assertRaises((ValueError, AssertionError)):
                self.inventory("SOURCE_FILES += (" + repr(name) + ",)\n")

    def test_current_complete_inventory_matches_the_actual_producer(self):
        from tools import hia_selfhost_contract as source
        contract = json.loads((ROOT / "docs/HIA_SELFHOST_CORE_SUPPORT.json").read_bytes())
        actual = reader.source_inventory(reader.Captures(), contract, root=ROOT)
        expected = (set(source.SOURCE_FILES) | set(contract["source_identity"]["files"])
                    | {p.relative_to(ROOT).as_posix() for p in (ROOT / "hepta").rglob("*.py")}
                    | {"docs/HIA_SELFHOST_CORE_SUPPORT.json"}
                    | set(reader.SOURCE_INPUTS) | set(reader.NEW_INPUTS))
        self.assertEqual(actual, expected)
        for name in ("tests/fixtures/hia_cold_direct_profile_history_v1.json",
                     "tests/test_hia_seed_cold_direct_backend.py",
                     "tools/generate_hia_seed_cold_direct_backend.py",
                     "tools/hia_cold_direct_profile_history.py",
                     "tools/qualify_hia_seed_cold_direct_backend.py"):
            self.assertIn(name, actual)

    def test_full_original_reader_and_all_other_definitions_are_recovered(self):
        raw = (ROOT / FIXTURE).read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), FIXTURE_SHA256)
        history = json.loads(raw)
        old = zlib.decompress(base64.b64decode(history["old_zlib_base64"], validate=True))
        new = (ROOT / history["source"]).read_bytes()
        for data, expected in ((old, history["old"]), (new, history["new"])):
            self.assertEqual({"bytes":len(data), "sha256":sha256(data).hexdigest()}, expected)
        self.assertEqual(new.count(history["after"].encode()), 1)
        self.assertEqual(new.replace(history["after"].encode(), history["before"].encode()), old)
        self.assertEqual(old.replace(history["before"].encode(), history["after"].encode()), new)
        def unchanged(data):
            return [ast.dump(node, include_attributes=False) for node in ast.parse(data).body
                    if not isinstance(node, ast.FunctionDef) or node.name != "source_inventory"]
        self.assertEqual(unchanged(old), unchanged(new))
        self.assertIs(history["original_ct36_cases_changed"], False)
        self.assertIs(history["source_capture_dropped"], False)

if __name__ == "__main__":
    unittest.main()

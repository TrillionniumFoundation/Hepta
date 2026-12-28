"""Offline integrity and negative controls for the two recorded studies."""
import copy
from hashlib import sha256
import json
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory
import unittest


HERE = Path(__file__).resolve().parent
ANALYZE = runpy.run_path(str(HERE / "analyze.py"))
BACKEND = runpy.run_path(str(HERE / "backend.py"))


class Study(unittest.TestCase):
    def test_complete_replay(self):
        computed = ANALYZE["verify"]([HERE, HERE])
        self.assertEqual(computed, json.loads((HERE / "summary.json").read_bytes()))
        self.assertEqual(computed["planner_invocations"], 35712)
        self.assertEqual(computed["diagnostic_invocations"], 11904)
        self.assertEqual(computed["combined"]["passes_per_tool"], 48)

    def test_modified_receipts(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            source = ANALYZE["validate_receipt"](HERE, 1, True)
            for key in ("compiler", "swapped", "static", "corpus"):
                data = copy.deepcopy(source)
                if key == "compiler":
                    data["compiler"]["compact"]["generations"][1]["bytes"] += 1
                elif key == "swapped":
                    data["swap_per_compiler"]["rejected"] = 0
                elif key == "static":
                    data["images"]["fused"]["static_exec"] = False
                else:
                    data["frames"][0]["name"] = data["frames"][1]["name"]
                (folder / "receipt-1.json").write_text(json.dumps(data))
                with self.assertRaises(ValueError):
                    ANALYZE["validate_receipt"](folder, 1, False)
                with self.assertRaises(ValueError):
                    ANALYZE["validate_receipt"](folder, 1, True)

    def test_changed_rows_with_matching_digests(self):
        src = (HERE / "plans-1.csv").read_bytes().splitlines(keepends=True)
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.csv"
            r = ANALYZE["validate_receipt"](HERE, 1, True)
            for changed in (src[:-1], src + [src[-1]], src[:1] + src[2:3] + src[1:2] + src[3:],
                            src[:1] + [b"0,57,0,edge,-1,1,0,0,0,0,0\n"] + src[2:]):
                raw = b"".join(changed)
                path.write_bytes(raw)
                r["streams"]["plans"]["sha256"] = sha256(raw).hexdigest()
                with self.assertRaises(ValueError):
                    ANALYZE["read_rows"](path, r, "plans")

    def test_no_ambiguous_authoring_edits(self):
        for transform in ("direct_edges", "forward_register", "compact_encoding", "fold_address"):
            with self.assertRaises(ValueError):
                BACKEND[transform]("unexpected source")
        with self.assertRaises(ValueError):
            BACKEND["once"]("twice twice", "twice", "changed")


if __name__ == "__main__":
    unittest.main()

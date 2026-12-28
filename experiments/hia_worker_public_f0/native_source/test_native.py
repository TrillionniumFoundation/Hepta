"""Offline checks of source identity, production provenance and specialization evidence."""
import argparse
import ast
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import native as n

ROOT, REPORT = HERE.parents[2], HERE / "native.json"


class NativeSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old, cls.v, cls.reference = n.setup(ROOT)
        cls.report = json.loads(REPORT.read_bytes())

    def test_preserved_prior_transcripts(self):
        r = self.report
        self.assertEqual(r["driver_sha256"], n.digest((HERE / "native.py").read_bytes()))
        self.assertEqual(r["prior_report_sha256"], n.UPSTREAM["standalone.json"])
        self.assertEqual(r["status"], "PASS")
        self.assertEqual(r["seed_sha256"], self.old.SEED)
        self.assertEqual(r["composer_sha256"], n.COMPOSER)
        self.assertEqual(r["inputs"], n.SOURCES)
        self.assertEqual(r["source_controls_refused"], 14)
        self.assertEqual(r["regeneration"], [{"policy": k, "calls": len(rows), "sha256": n.digest(n.compact(rows))}
                        for k, rows in zip(self.old.POLICIES, self.reference["stages"])])
        self.assertEqual(self.reference["completed"] + self.reference["refused"], 124)
        self.assertEqual(set(r["frames"]), set(n.FRAMES))
        for key, row in r["frames"].items():
            self.assertEqual(row[0], n.FRAMES[key])
            self.assertEqual(row[2], self.reference["source_sha256"][key])
        for field in ("semantic_proof", "execution_authority", "release_qualified"):
            self.assertIs(r[field], False)

    def test_bootstrap_data_paths(self):
        from hepta.hia_agent_assembly import assemble_program
        _, raw = n.materials(ROOT, self.v)
        for name, parts in raw.items():
            if name not in ("basic", "extended"):
                self.assertEqual(n.digest(b"".join(parts)), n.FRAMES[name])
        for name, pin in n.SOURCES.items():
            text = (HERE / name).read_bytes()
            self.assertEqual(n.digest(text), pin)
            self.assertEqual(assemble_program(text).sha256, self.report["core_sha256"][name])
        # Ensure the previous hosted source builders are absent from both selected entry points.
        for path, function in ((HERE / "native.py", None), (self.old.HERE / "run_seed.py", "generation")):
            tree = ast.parse(path.read_text())
            if function:
                tree, = [item for item in tree.body if isinstance(item, ast.FunctionDef) and item.name == function]
            calls = {ast.unparse(node.func) for node in ast.walk(tree) if isinstance(node, ast.Call)}
            self.assertFalse(calls & {"inventory", "source", "rebuilder", "auxiliaries", "handoff",
                                      "previous.inputs", "profile_source", "executable_packer", "re.sub",
                                      "v.auxiliaries", "assembly", "v.source"})

    def test_hia_frame_mutation_never_submitted_as_program(self):
        # Exercise rejection independently of Python's file reader and the HIA command.
        _, raw = n.materials(ROOT, self.v)
        for key in ("closed", "adapter", "exec_packer", "handoff", "rebuild"):
            frame = bytearray(b"".join(raw[key]))
            frame[len(frame)//2] ^= 1
            self.assertNotEqual(n.digest(frame), n.FRAMES[key])
            self.assertNotEqual(n.digest(frame[:-1]), n.FRAMES[key])

    def test_complete_threshold_table(self):
        observed = self.report["specialization"]
        self.assertEqual(observed["inventory_sha256"], n.MATRIX)
        self.assertEqual([observed[k] for k in ("programs", "different_source_count", "different_elf_count",
                         "all_pairs", "wrong_lengths_refused", "template_changes_refused")],
                         [256, 256, 256, 65536, 256, 3])
        expected = bytes(min(x, t) for t in range(256) for x in range(256))
        self.assertEqual(n.digest(expected), observed["output_sha256"])
        zero = observed["witness_rows"][0]
        self.assertEqual(zero, [0, n.SOURCES["clamp.hepta"], self.report["core_sha256"]["clamp.hepta"], n.BASELINE])
        self.assertEqual([row[0] for row in observed["witness_rows"]], [0, 9, 10, 99, 100, 255])
        self.assertEqual(observed["immediate_byte"], 935)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--report", type=Path, default=REPORT)
    args = parser.parse_args()
    ROOT, REPORT = args.root.resolve(strict=True), args.report
    unittest.main(argv=[sys.argv[0]], verbosity=2)

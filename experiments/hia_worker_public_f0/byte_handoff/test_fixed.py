"""Offline verification of the retained HIA fixed-point transcript."""
import argparse
import ast
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
REPORT = HERE / "qualification.json"
sys.path.insert(0, str(HERE))
import fixed as fx


def review_sources(qfiles, graph, files, new):
    """Produce offline expectations from symbols. This function is never used to build an image."""
    parser = files["assembly_core_frontend"]
    before = qfiles["policy.hepta.inc"]
    extra = graph["graph.hepta.inc"]
    start = parser.index(b"fn f1(")
    original = parser[parser.index(b"fn f0("):start].replace(b"fn f0(", b"fn f38(", 1)
    split = extra.index(b"fn f55(")
    old = (qfiles["entry.hepta.inc"] + parser[start:] + original + extra[:split]
           + before[before.index(b"fn f40("):] + extra[split:])
    index = old.index(b"fn f1(")
    entry = old[old.index(b"fn f0("):index].replace(b"fn f0(", b"fn f66(", 1)
    own = new["entry.hepta.inc"] + old[index:] + entry + new["identity.hepta.inc"]
    sources = {"front": own}
    for key in ("core_admission", "core_json_frontend", "selfhost"):
        header, rest = files[key].split(b"\n", 1)
        sources[key] = header.rsplit(b" ", 1)[0] + b" selfhost_exec\n" + rest
    return old, sources


class FixedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        g, q, model, n, legacy, old, v, _, report = fx.load(ROOT)
        cls.g, cls.q, cls.model, cls.n = g, q, model, n
        cls.old, cls.v, cls.legacy, cls.graph_report = old, v, legacy, report
        cls.r = json.loads(REPORT.read_bytes())
        new, (qfiles, graph, _, (files, _)) = fx.inputs(ROOT, g, q, n, v)
        cls.new, cls.graph, cls.files = new, graph, files
        cls.table = json.loads(new["transforms.json"])
        cls.predecessor, cls.sources = review_sources(qfiles, graph, files, new)

    def test_provenance(self):
        r = self.r
        self.assertEqual(r["schema"], "hia.public-f0.byte-fixed.v1")
        self.assertEqual(r["status"], "PASS")
        self.assertEqual(r["inputs"], fx.SOURCES)
        self.assertEqual(r["driver_sha256"], fx.digest((HERE / "fixed.py").read_bytes()))
        self.assertEqual(r["graph_report_sha256"], fx.GRAPH_REPORT)
        self.assertEqual(r["seed_sha256"], self.old.SEED)
        self.assertEqual(r["compiler_bytes"], 1787794)
        for key, pin in (("compiler", fx.PIPELINE), ("station", fx.STATION),
                         ("probe", fx.PROBE), ("handoff", fx.HANDOFF)):
            self.assertEqual(r[key + "_sha256"], pin)
        self.assertIs(r["host_orchestration"], True)
        for key in ("host_abi_frame_construction", "whole_language", "semantic_proof",
                    "release_qualified", "execution_authority"):
            self.assertIs(r[key], False)

    def test_native_source_transformations(self):
        from hepta.hia_agent_assembly import assemble_program
        self.assertEqual(fx.digest(self.predecessor), self.g.PROGRAM)
        input_data = {"front": (self.new["entry.hepta.inc"] + self.predecessor
                                + self.new["identity.hepta.inc"])}
        for key in self.v.COMPONENTS:
            input_data[key] = self.files[key]
        for key, source in self.sources.items():
            incoming = input_data[key]
            self.assertEqual(self.table[key], [fx.digest(incoming), len(incoming), fx.digest(source), len(source)])
            self.assertEqual(self.r["sources"][key][:3],
                             [fx.digest(source), len(source), assemble_program(source).sha256])
        self.assertEqual(assemble_program(self.new["station.hepta"]).sha256,
                         "572b543540d769edd81f14b3007e464ae82a0a3af0725ff42ff50bb085b832db")
        join = self.graph["join.hepta"]
        request = self.new["handoff.hepta.inc"] + join
        handoff = self.new["handoff.hepta.inc"] + join[join.index(b"fn f1("):]
        self.assertEqual(self.table["source"], [fx.digest(request), len(request), fx.digest(handoff), len(handoff)])
        self.assertEqual(assemble_program(handoff).sha256,
                         "a4f840b44892cb2351c00dd4686955a1391a332fff3d5e1bedcf601b5b72107f")

    def test_complete_self_identity(self):
        self.assertEqual(self.r["self_canonical_sha256"], fx.CANONICAL)
        self.assertEqual(self.r["self_decimal_offsets"], fx.SLOTS)
        source = self.sources["front"]
        fx.check_self(source)
        for i, offset in enumerate(fx.SLOTS):
            self.assertTrue(source[offset-9:offset].endswith(b'"value":'))
            self.assertTrue(source[offset+11:].startswith(b"}\n"))
            altered = fx.mutate(source, offset + 10)
            self.assertEqual(fx.digest(altered), self.r["compiler_refusals"][f"anchor_{i}"])
            with self.assertRaises(ValueError):
                fx.check_self(altered)
            with self.assertRaises(ValueError):
                fx.check_self(fx.mutate(source, offset + 11))
        for index in (0, len(source) // 2, len(source) - 1):
            with self.assertRaises(ValueError):
                fx.check_self(fx.mutate(source, index))

    def test_full_core_wire(self):
        # The native parser emits keys in grammar order. Check all exact wire identities.
        expected = {
            "front": ("686900feb651982643313f128470703771e79333dbeeb29af734e96b63a69c19", 900367),
            "core_admission": ("9ff5eecf8c7cb10735d054d78654c60c569b1e1e7939217ba0fdab9cd14e48e1", 949522),
            "core_json_frontend": ("18ac451ce8f7ed4c9b46ff031c507e584cacdbfe164919f2e780abc04cc0ce56", 423643),
            "selfhost": ("ade91afcb49a39252cef4060a60f5b2f600697ecef924008726f4480e2a4f938", 1170919),
        }
        self.assertEqual({k: tuple(row[3:]) for k, row in self.r["sources"].items()}, expected)

    def test_fixed_point_and_images(self):
        self.assertEqual(self.r["regeneration"], [
            {"generation": i, "issuer_sha256": fx.PIPELINE, "members_sha256": fx.MEMBERS,
             "new_tool_seed_sha256": self.old.SEED, "compiler_sha256": fx.PIPELINE} for i in (1, 2)])
        self.assertEqual(fx.MEMBERS["selfhost"], self.old.SEED)
        source, image_bytes, frame, frame_bytes = self.table["handoff"]
        self.assertEqual((source, frame),
                         ("3614912c8b32b849c8b5e374572e74fe34a3595cfe9f9338547a84927f8a9565",
                          "bd8ec4570480d5851615e641c7649ce8a99d210ad1465f12766003d6f094b567"))
        self.assertEqual(image_bytes - 4 * 542 + 48, frame_bytes)
        self.assertEqual(frame_bytes - 48 + 855, self.r["compiler_bytes"])
        self.assertEqual(self.table["probe"][0], fx.MEMBERS["front"])
        self.assertEqual(self.table["exec_packer"][0], self.old.IMAGES["exec_packer"])

    def test_bound_invocations(self):
        calls = self.r["counts_by_executable_sha256"]
        expected = {self.old.SEED: [22, 0], fx.STATION: [24, 8], self.g.JOINER: [3, 0],
                    self.n.COMPOSER: [6, 0], self.old.PRODUCTS["core_admission_cli_packer"]: [9, 0],
                    fx.HANDOFF: [3, 6], self.old.PROGRAMS["exec_packer"]: [3, 0],
                    fx.PROBE: [32, 0], fx.PIPELINE: [36, 27]}
        for inventory in (self.legacy["qualification"]["matrix"], self.graph_report["qualification"]["new_matrix"]):
            expected.update({r[4]: [1, 0] for r in inventory.values()})
        self.assertEqual(calls, expected)
        self.assertEqual([sum(row[i] for row in calls.values()) for i in (0, 1)], [166, 41])

    def test_preserved_behavior(self):
        formulas = {**self.model.functions(), **self.q.independent_examples()}
        observed = self.r["program_outputs_sha256"]
        self.assertEqual(observed, {k: fx.digest(bytes(map(fn, range(256)))) for k, fn in formulas.items()})
        self.assertEqual(self.r["input_pairs"], len(observed) * 256)
        for previous in (self.legacy, self.graph_report):
            pairs = previous["qualification"]["outputs_forward_reverse_sha256"]
            self.assertEqual({k: observed[k] for k in pairs}, {k: row[0] for k, row in pairs.items()})

    def test_refusals(self):
        self.assertEqual((self.r["station_refusals"], self.r["handoff_refusals"]), (8, 6))
        rows = self.r["compiler_refusals"]
        self.assertEqual(len(rows), 27)
        for key, raw in self.sources.items():
            self.assertEqual(rows[key + "_changed"], fx.digest(fx.mutate(raw, len(raw) // 2)))
            self.assertEqual(rows[key + "_truncated"], fx.digest(raw[:-1]))
            if key != "front":
                self.assertEqual(rows[key + "_raw"], fx.digest(self.files[key]))
        profile, typed = self.model.controls(self.g.examples(self.q))
        self.assertEqual(rows["invalid_typed_call"], fx.digest(typed["call_wrong_type"]))
        for name in ("self_call", "mutual_recursion", "late_cycle", "self_jump", "two_block_cycle"):
            self.assertEqual(rows[name], fx.digest(profile[name]))
        self.assertEqual(rows["graph_joiner"], fx.digest(self.graph["join.hepta"]))
        self.assertEqual(rows["undeclared"], fx.digest(self.files["sha256"]))

    def test_no_host_abi_producer(self):
        tree = ast.parse((HERE / "fixed.py").read_text())
        calls = {ast.unparse(n.func) for n in ast.walk(tree) if isinstance(n, ast.Call)}
        self.assertFalse(calls & {"struct.pack", "struct.pack_into", "pack", "pack_into", "template",
                                  "q.bootstrap", "q.check_layout", "g.build", "render_assembly",
                                  "profile_source", "assemble_tools", "old.generation"})
        for item in tree.body:
            if isinstance(item, ast.FunctionDef) and item.name in ("prepare", "package", "issue"):
                slices = [node for node in ast.walk(item) if isinstance(node, ast.Subscript)
                          and isinstance(node.slice, ast.Slice)]
                for node in slices:
                    if ast.unparse(node) == "joined[:-1]":
                        refused, = [call for call in ast.walk(item) if isinstance(call, ast.Call)
                                    and node in call.args]
                        self.assertEqual(ast.unparse(refused),
                                         "call(handoff, HANDOFF, joined[:-1], refusal=True)")
                    else:
                        self.assertTrue(ast.unparse(node.value).startswith("memoryview("))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--report", type=Path, default=REPORT)
    args = parser.parse_args()
    ROOT, REPORT = args.root.resolve(strict=True), args.report
    unittest.main(argv=[sys.argv[0]], verbosity=2)

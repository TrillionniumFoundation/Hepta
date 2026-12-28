"""Validate the byte-map evidence offline. No retained executable is required."""
import argparse
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
REPORT = HERE / "qualification.json"
CHECK_ONLY = HERE / "check-only.json"
sys.path.insert(0, str(HERE))
import qualify as q


class ByteFunctions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(ROOT))
        cls.r = json.loads(REPORT.read_bytes())
        cls.summary = cls.r["qualification"]
        cls.files = q.inputs()
        cls.examples = q.corpus()
        cls.check = json.loads(CHECK_ONLY.read_bytes())

    def test_provenance(self):
        previous = ROOT / "experiments/hia_worker_public_f0/native_source"
        self.assertEqual(q.digest((previous / "native.py").read_bytes()), q.NATIVE)
        legacy = json.loads((previous / "native.json").read_bytes())
        self.assertEqual(self.r["schema"], "hia.public-f0.byte-functions.v1")
        self.assertEqual(self.check["schema"], "hia.public-f0.byte-map-check.v1")
        self.assertEqual(self.r["bootstrap"], self.check["bootstrap"])
        for result in (self.r, self.check):
            self.assertEqual(result["status"], "PASS")
            self.assertEqual(result["driver_sha256"], q.digest((HERE / "qualify.py").read_bytes()))
            self.assertEqual(result["inputs"], q.SOURCES)
            self.assertEqual(result["native_driver_sha256"], q.NATIVE)
            self.assertIs(result["host_orchestration"], True)
            for key in ("semantic_proof", "whole_language", "release_qualified", "execution_authority"):
                self.assertIs(result[key], False)
        chain = self.r["bootstrap"]
        self.assertEqual(chain["compiler_bytes"], 1727713)
        for field, pin in (("composer", legacy["composer_sha256"]), ("seed", legacy["seed_sha256"]),
                           ("source_frames", q.digest(q.compact(legacy["frames"]))),
                           ("bundle", q.BUNDLE), ("frontend_source", q.PROGRAM),
                           ("frontend_core", q.PROGRAM_CORE), ("frontend", q.FRONT),
                           ("admission", q.ADMISSION), ("probe", q.PROBE), ("compiler", q.COMPILER),
                           ("joiner", q.JOINER)):
            self.assertEqual(chain[field + "_sha256"], pin)

    def test_join_exact_content_and_checked_core(self):
        from hepta.hia_agent_assembly import assemble_program
        old = (ROOT / "examples/hia_bootstrap/assembly_core_frontend.hepta").read_bytes()
        entry, policy = self.files["entry.hepta.inc"], self.files["policy.hepta.inc"]
        self.assertEqual(q.digest(entry + old + policy), q.BUNDLE)
        # Independent structural expectation. The bootstrap itself uses only the HIA joiner.
        body = old[old.index(b"fn f0("):old.index(b"fn f1(")]
        new = entry + old[old.index(b"fn f1("):] + body.replace(b"fn f0(", b"fn f38(", 1) + policy
        self.assertEqual(q.digest(new), q.PROGRAM)
        self.assertEqual(assemble_program(new).sha256, q.PROGRAM_CORE)
        join = assemble_program(self.files["join.hepta"]).as_dict()
        self.assertEqual([fn["name"] for fn in join["functions"]], [f"f{i}" for i in range(7)])
        changed = bytearray(entry + old + policy)
        for i in (0, len(changed) // 2, len(changed) - 1):
            changed[i] ^= 1
            self.assertNotEqual(q.digest(changed), q.BUNDLE)
            changed[i] ^= 1

    def test_wrapper_stores_match_readable_hia(self):
        from hepta.hia_agent_assembly import assemble_program
        policy = b"hia-asm.v1 hepta.hia.program.v9 byte_policy\n" + self.files["policy.hepta.inc"]
        funcs = {f["name"]: f for f in assemble_program(policy).as_dict()["functions"]}
        stores = bytearray()
        for index in range(47, 55):
            block, = funcs[f"f{index}"]["blocks"]
            values = {}
            for op in block["ops"]:
                code = op["op"]
                if code == "const":
                    values[op["out"][0]["name"]] = op["attrs"]["value"]
                elif code == "int.cast":
                    values[op["out"][0]["name"]] = values[op["args"][0]]
                else:
                    self.assertIn(code, {"buffer.store", "buffer.store.u64.le"})
                    dst, offset, data = op["args"]
                    self.assertEqual(dst, "v0")
                    self.assertEqual(values[offset], len(stores))
                    stores.extend(values[data].to_bytes(1 if code == "buffer.store" else 8, "little"))
        graph = self.control(self.examples["identity"])
        self.assertEqual(stores, q.reference_wire(graph.as_dict())[:2554])

    def control(self, raw):
        from hepta.hia_agent_assembly import assemble_program
        return assemble_program(self.files["loop.hepta.inc"] + raw.split(b"\n", 1)[1])

    def test_complete_checked_matrix(self):
        from hepta.hia_agent_assembly import assemble_program
        matrix = self.summary["matrix"]
        self.assertEqual(q.digest(q.compact(matrix)), q.MATRIX)
        self.assertEqual(self.summary["matrix_sha256"], q.MATRIX)
        self.assertEqual(self.summary["corpus_sha256"], q.CORPUS)
        self.assertEqual(matrix.keys(), self.examples.keys())
        for key, raw in self.examples.items():
            combined = self.control(raw)
            wire = q.reference_wire(combined.as_dict())
            self.assertEqual(matrix[key][:4], [q.digest(raw), assemble_program(raw).sha256,
                                               q.digest(wire), combined.sha256])
        self.assertEqual(len({v[4] for v in matrix.values()}), 18)
        self.assertEqual(len({v[5] for v in matrix.values()}), 16)
        self.assertEqual([self.summary[k] for k in ("programs", "distinct_elf_count", "distinct_outputs",
                          "different_elf_sizes", "domain_pairs", "native_values_checked")],
                         [18, 18, 18, 16, 4608, 9216])

    def test_all_vm_outputs_against_mathematical_reference(self):
        from hepta.hia_agent_assembly import assemble_program
        expected = {}
        for key, formula in q.independent_examples().items():
            raw = self.examples[key]
            values = bytes(map(formula, range(256)))
            self.assertEqual(q.interpreter(assemble_program(raw)), values)
            expected[key] = [q.digest(values), q.digest(values[::-1])]
        self.assertEqual(self.summary["outputs_forward_reverse_sha256"], expected)

    def test_refusals(self):
        from hepta.hia_agent_assembly import assemble_program
        from hepta.hia_program import HIAProgramRejected
        profile, typed = q.controls(self.examples)
        self.assertEqual((len(profile), len(typed)), (25, 12))
        for key, group in (("front_end", profile), ("core", typed)):
            self.assertEqual(self.summary["refused"][key], {k: q.digest(v) for k, v in group.items()})
        for raw in typed.values():
            with self.assertRaises(HIAProgramRejected):
                assemble_program(raw)
        self.assertEqual((self.summary["join_refusals"], self.summary["wrong_lengths"]), (5, 36))

    def test_check_only_not_executed(self):
        from hepta.hia_agent_assembly import assemble_program
        raw = (HERE / "check-only.hepta").read_bytes()
        self.assertNotIn(raw, self.examples.values())
        self.assertEqual(self.check["source_sha256"], q.digest(raw))
        checked = assemble_program(raw)
        self.assertEqual(self.check["core_sha256"], checked.sha256)
        combined = self.control(raw)
        self.assertEqual(self.check["wire_sha256"], q.digest(q.reference_wire(combined.as_dict())))
        self.assertEqual(self.check["wrapped_core_sha256"], combined.sha256)
        expected = bytes(min(x ^ 19, ((x ^ 19) * x) % 256) for x in range(256))
        self.assertEqual(q.interpreter(checked), expected)
        self.assertEqual(self.check["vm_domain_sha256"], q.digest(expected))
        self.assertEqual(self.check["elf_bytes"], 1784)
        self.assertEqual(self.check["elf_sha256"],
                         "576402e0c36fd0fcdd878abdcd3bc1e8492bb32d9e198bc2e095f0ed86d343c4")
        self.assertIs(self.check["target_executed"], False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--report", type=Path, default=REPORT)
    parser.add_argument("--check-only", type=Path, default=CHECK_ONLY)
    args = parser.parse_args()
    ROOT, REPORT, CHECK_ONLY = args.root.resolve(strict=True), args.report, args.check_only
    unittest.main(argv=[sys.argv[0]], verbosity=2)

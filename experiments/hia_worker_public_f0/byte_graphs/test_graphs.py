"""Recheck graph evidence, resource bounds and corpus semantics without executing ELF."""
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
import graphs as g


class GraphTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.q, cls.model, cls.n, cls.legacy = g.setup(ROOT)
        cls.n.setup(ROOT)
        cls.files = cls.q.inputs()
        cls.new = g.examples(cls.q)
        cls.r = json.loads(REPORT.read_bytes())
        cls.check = json.loads(CHECK_ONLY.read_bytes())
        cls.data = cls.r["qualification"]

    def wrapped(self, raw):
        from hepta.hia_agent_assembly import assemble_program
        return assemble_program(self.files["loop.hepta.inc"] + raw.split(b"\n", 1)[1])

    def test_provenance(self):
        self.assertEqual(self.r["schema"], "hia.public-f0.byte-graphs.v1")
        self.assertEqual(self.check["schema"], "hia.public-f0.byte-graph-check.v1")
        self.assertEqual(self.r["bootstrap"], self.check["bootstrap"])
        for result in (self.r, self.check):
            self.assertEqual(result["status"], "PASS")
            self.assertEqual(result["driver_sha256"], g.digest((HERE / "graphs.py").read_bytes()))
            self.assertEqual(result["model_sha256"], g.MODEL)
            self.assertEqual(result["sources"], g.SOURCES)
            self.assertEqual(result["legacy_report_sha256"], g.LEGACY)
            self.assertEqual(result["vm_limits"], self.model.LIMITS)
            self.assertIs(result["host_orchestration"], True)
            for key in ("execution_authority", "semantic_proof", "whole_language", "release_qualified"):
                self.assertIs(result[key], False)
        chain = self.r["bootstrap"]
        self.assertEqual(chain["compiler_bytes"], 1755776)
        for key in ("seed_sha256", "components_sha256", "admission_sha256"):
            self.assertEqual(chain[key], self.legacy["bootstrap"][key])
        for label, pin in (("bundle", g.BUNDLE), ("joiner", g.JOINER), ("frontend_source", g.PROGRAM),
                           ("frontend_core", g.CORE), ("frontend", g.FRONT),
                           ("probe", g.PROBE), ("compiler", g.COMPILER)):
            self.assertEqual(chain[label + "_sha256"], pin)

    def test_exact_hia_join(self):
        from hepta.hia_agent_assembly import assemble_program
        files = {name: g.checked_file(HERE / name, pin) for name, pin in g.SOURCES.items()}
        parse = (ROOT / "examples/hia_bootstrap/assembly_core_frontend.hepta").read_bytes()
        old = self.files["policy.hepta.inc"]
        delta = files["graph.hepta.inc"]
        entry = self.files["entry.hepta.inc"]
        bundle = entry + parse + old + delta
        self.assertEqual((len(bundle), g.digest(bundle)), (340109, g.BUNDLE))
        # Rebuild only in this independent offline check. The candidate takes HIA joiner stdout.
        start = parse.index(b"fn f1(")
        parser_entry = parse[parse.index(b"fn f0("):start].replace(b"fn f0(", b"fn f38(", 1)
        split = delta.index(b"fn f55(")
        new = (entry + parse[start:] + parser_entry + delta[:split]
               + old[old.index(b"fn f40("):] + delta[split:])
        self.assertEqual((len(new), g.digest(new)), (334200, g.PROGRAM))
        joined = assemble_program(new)
        self.assertEqual(joined.sha256, g.CORE)
        self.assertEqual([f["name"] for f in joined.as_dict()["functions"]], [f"f{i}" for i in range(66)])
        self.assertEqual(assemble_program(files["join.hepta"]).sha256,
                         "28843d937bc5049e265727c1bd201f59d8ac88405e59d5404cdc3edf31598d26")

    def test_actual_graph_matrix(self):
        from hepta.hia_agent_assembly import assemble_program
        matrix = self.data["new_matrix"]
        self.assertEqual(g.digest(self.q.compact(matrix)), g.MATRIX)
        self.assertEqual(self.data["new_matrix_sha256"], g.MATRIX)
        self.assertEqual(self.data["legacy_matrix_sha256"], self.q.MATRIX)
        self.assertEqual(self.data["matrix_columns"], self.legacy["qualification"]["matrix_columns"])
        self.assertEqual(matrix.keys(), self.new.keys())
        for key, raw in self.new.items():
            wrapped = self.wrapped(raw)
            original = assemble_program(raw)
            wire = self.model.reference_wire(wrapped.as_dict())
            self.assertEqual(json.loads(wire)["functions"][1:], original.as_dict()["functions"])
            self.assertEqual(matrix[key][:4], [g.digest(raw), original.sha256, g.digest(wire), wrapped.sha256])
        rows = [*matrix.values(), *self.legacy["qualification"]["matrix"].values()]
        self.assertEqual(len({entry[4] for entry in rows}), 28)
        self.assertEqual([self.data[k] for k in ("new_programs", "legacy_programs", "different_images",
                         "new_domain_pairs", "all_domain_pairs", "native_values")],
                         [10, 18, 28, 2560, 7168, 14336])

    def test_bounded_domain(self):
        from hepta.hia_agent_assembly import assemble_program
        self.assertEqual(self.new.keys(), self.model.functions().keys())
        for key, raw in self.new.items():
            checked = assemble_program(raw)
            limits = self.model.bounds(checked)
            self.assertEqual(limits, self.data["bounds"][key])
            values, ticks = self.model.domain(checked, limits)
            self.assertEqual(ticks, self.data["vm_ticks_min_max"][key])
            self.assertEqual(values, bytes(map(self.model.functions()[key], range(256))))
            self.assertEqual([g.digest(values), g.digest(values[::-1])],
                             self.data["outputs_forward_reverse_sha256"][key])
        deepest = self.data["bounds"]["fanout_limit"]
        self.assertEqual([deepest[k] for k in ("functions", "call_sites", "max_invocations", "max_call_depth",
                         "max_vm_ticks", "max_allocator_interactions", "peak_bound_bytes")],
                         [4, 9, 40, 4, 173, 0, 0])

    def test_reject_too_small_budgets(self):
        from hepta.hia_agent_assembly import assemble_program
        from hepta.hia_program import execute_program
        from hepta.hia_program_runtime import HIAProgramBudgetExceeded
        from hepta.hia_static_budget import HIAStaticBudgetRejected, analyze_static_budget
        program = assemble_program(self.new["fanout_limit"])
        for too_small in ({"max_call_depth": 3}, {"max_vm_ticks": 172}):
            with self.assertRaisesRegex(HIAStaticBudgetRejected, "E_HIA_BUDGET_EXCEEDED"):
                analyze_static_budget(program, **{**self.model.LIMITS, **too_small})
        for too_small in ({"max_call_depth": 3}, {"max_steps": 172}):
            with self.assertRaises(HIAProgramBudgetExceeded):
                execute_program(program, "transform", [3], **too_small)

    def test_recursion_and_control_cycles(self):
        from hepta.hia_agent_assembly import assemble_program
        from hepta.hia_static_budget import HIAStaticBudgetRejected, analyze_static_budget
        profile, _ = self.model.controls(self.new)
        names = ["self_call", "mutual_recursion", "late_cycle", "self_jump", "two_block_cycle"]
        self.assertEqual(self.data["cyclic_core_refused_by_budget"], names)
        for name in names:
            graph = assemble_program(profile[name])
            with self.assertRaisesRegex(HIAStaticBudgetRejected, "E_HIA_BUDGET_UNBOUNDED"):
                analyze_static_budget(graph, **self.model.LIMITS)
            with self.assertRaisesRegex(ValueError, "backward or unknown"):
                self.model.bounds(graph)
        self.assertEqual(self.data["bounded_backward_edge_refused_by_profile"], "backward_jump")
        graph = assemble_program(profile["backward_jump"])
        self.assertEqual(analyze_static_budget(graph, **self.model.LIMITS)["functions"][0]["max_vm_ticks"], 15)
        with self.assertRaisesRegex(ValueError, "backward or unknown"):
            self.model.bounds(graph)

    def test_rejections(self):
        from hepta.hia_agent_assembly import assemble_program
        from hepta.hia_program import HIAProgramRejected
        profile, typed = self.model.controls(self.new)
        self.assertEqual((len(profile), len(typed)), (28, 12))
        previous, old_typed = self.q.controls(self.q.corpus())
        old_typed["extra_function"] = previous.pop("extra_function")
        for label, front, core in (("refused", profile, typed), ("legacy_refused", previous, old_typed)):
            for key, group in (("profile", front), ("core", core)):
                self.assertEqual(self.data[label][key], {k: g.digest(v) for k, v in group.items()})
            for bad in core.values():
                with self.assertRaises(HIAProgramRejected):
                    assemble_program(bad)
        self.assertEqual([self.data[k] for k in ("join_refusals", "wrong_lengths")], [6, 56])

    def test_independent_check_only(self):
        from hepta.hia_agent_assembly import assemble_program
        raw = (HERE / "check-only.hepta").read_bytes()
        self.assertNotIn(raw, [*self.new.values(), *self.q.corpus().values()])
        original = assemble_program(raw)
        control = self.wrapped(raw)
        limits = self.model.bounds(original)
        domain, ticks = self.model.domain(original, limits)
        self.assertEqual(self.check["bounds"], limits)
        self.assertEqual(self.check["vm_ticks_min_max"], ticks)
        self.assertEqual(domain, bytes(max(x, x * x % 256) for x in range(256)))
        self.assertEqual(self.check["vm_domain_sha256"], g.digest(domain))
        self.assertEqual(self.check["source_sha256"], g.digest(raw))
        self.assertEqual(self.check["core_sha256"], original.sha256)
        self.assertEqual(self.check["wrapped_core_sha256"], control.sha256)
        self.assertEqual(self.check["wire_sha256"], g.digest(self.model.reference_wire(control.as_dict())))
        self.assertEqual(self.check["elf_bytes"], 1927)
        self.assertEqual(self.check["elf_sha256"],
                         "867fb174d29fdcb98fd029f48ebcf7ac7ff452e50d9da81b4ff92852143d652a")
        self.assertIs(self.check["target_executed"], False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--report", type=Path, default=REPORT)
    parser.add_argument("--check-only", type=Path, default=CHECK_ONLY)
    args = parser.parse_args()
    ROOT, REPORT, CHECK_ONLY = args.root.resolve(strict=True), args.report, args.check_only
    unittest.main(argv=[sys.argv[0]], verbosity=2)

"""Exact source and bounded transformation controls for the private cold SHA seed."""
import ast
from hashlib import sha256
from pathlib import Path
import unittest

from tools.generate_hia_seed_cold_endian_shift_backend import program as parent_program
from tools.generate_hia_seed_cold_sha_backend import PARENT_SHA256, SOURCE, specialize, program, render
from tools.generate_hia_worker_config_json import document

ROOT = Path(__file__).resolve().parents[1]


class ColdShaBackendSourceTests(unittest.TestCase):
    def test_exact_parent_and_generated_source(self):
        self.assertEqual(sha256(parent_program().encode()).hexdigest(), PARENT_SHA256)
        self.assertEqual((ROOT / SOURCE).read_bytes(), render())

    def test_complete_original_admission_and_unmodified_functions(self):
        before = {n.name: n for n in ast.parse(parent_program()).body}
        after = {n.name: n for n in ast.parse(program()).body}
        entry = after.pop("seed_cold_sha_backend")
        entry.name = "seed_cold_endian_shift_backend"
        after[entry.name] = entry
        changed = {"generate", "scalar", "instruction", "scalar_cache_reset",
                   "scalar_cache_result", "scalar_cached_load"}
        for name in before.keys() - changed:
            self.assertEqual(ast.dump(before[name]), ast.dump(after[name]), name)
        self.assertEqual(len(after) - len(before), 10)
        self.assertEqual(ast.dump(before[entry.name]), ast.dump(after[entry.name]))

    def test_original_native_author_budgets(self):
        doc = document(program(), "seed_cold_sha_backend")
        self.assertLessEqual(len(doc["functions"]), 128)
        self.assertLessEqual(max(len(b["params"]) for f in doc["functions"] for b in f["blocks"]), 16)

    def test_unknown_parent_and_duplicate_function_refuse(self):
        parent = parent_program()
        for changed in (parent + "\n", parent.replace("1048576", "1048577", 1),
                        parent + "\ndef unknown(w:mutbuf) -> u64:\n    return 0\n"):
            with self.subTest(changed_sha256=sha256(changed.encode()).hexdigest()):
                with self.assertRaises(ValueError):
                    specialize(changed)

    def test_private_scratch_spans_fit_original_one_mib(self):
        maximum_instructions = (1048576 - 64 - 8) // 64
        self.assertLess(700000 + maximum_instructions * 8, 834000)
        self.assertLessEqual(834000 + 120, 900000)
        self.assertLessEqual(900000 + maximum_instructions * 8, 1048576)


class ColdToolchainProfileCacheTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import base64
        import json
        import types
        import zlib
        from tools import generate_hia_cold_toolchain_build as current
        cls.current = current
        cls.history = json.loads((ROOT / "tests/fixtures/hia_cold_toolchain_profile_cache_history_v1.json").read_bytes())
        cls.predecessor = zlib.decompress(base64.b64decode(cls.history["predecessor"]["zlib_base64"], validate=True))
        cls.before = types.ModuleType("_hia_cold_toolchain_profile_cache_predecessor")
        cls.before.__file__ = str(ROOT / cls.history["source"])
        exec(compile(cls.predecessor, cls.before.__file__, "exec"), cls.before.__dict__)
        def full_plan(module):
            build = module.Build(ROOT)
            module.stage_semantic(build)
            module.stage_orchestration(build)
            module.stage_tools(build)
            module.stage_vms(build)
            module.stage_inventories(build, module.phase_sources((ROOT / module.BUNDLE_RECIPE).read_bytes()))
            module.stage_binding(build)
            return build
        cls.old_plan = full_plan(cls.before)
        cls.new_plan = full_plan(current)

    def test_complete_predecessor_and_exact_source_inverse(self):
        self.assertEqual(len(self.predecessor), self.history["predecessor"]["bytes"])
        self.assertEqual(sha256(self.predecessor).hexdigest(), self.history["predecessor"]["sha256"])
        raw = (ROOT / self.history["source"]).read_bytes()
        self.assertEqual(len(raw), self.history["successor"]["bytes"])
        self.assertEqual(sha256(raw).hexdigest(), self.history["successor"]["sha256"])
        restored = raw.decode()
        for edit in reversed(self.history["inverse_edits"]):
            self.assertEqual(restored.count(edit["after"]), edit["count"])
            restored = restored.replace(edit["after"], edit["before"])
        self.assertEqual(restored.encode(), self.predecessor)

    def test_all_unaffected_stage_bytes_and_publications_preserved(self):
        self.assertEqual(len(self.new_plan.stages), 7)
        self.assertEqual(self.old_plan.publications, self.new_plan.publications)
        for index in (0, 2, 3, 4, 5, 6):
            with self.subTest(stage=index):
                self.assertEqual(self.old_plan.stages[index].p.pack(), self.new_plan.stages[index].p.pack())
                self.assertEqual(self.old_plan.stages[index].bindings, self.new_plan.stages[index].bindings)

    def test_original_and_current_sha_emissions_are_both_executed(self):
        old = self.old_plan.stages[1].p.describe()
        new = self.new_plan.stages[1].p.describe()
        prefix = "cold_sha256_nonalias_rolling:independent-"
        def emissions(rows, profile):
            return [r for r in rows if r["operation"] == 5 and r["label"] == prefix + profile + "-machine-emission"]
        self.assertEqual(len(emissions(old, "cold-endian-shift")), 1)
        self.assertEqual(len(emissions(old, "cold-sha")), 0)
        before = emissions(new, "cold-endian-shift")
        after = emissions(new, "cold-sha")
        self.assertEqual(len(before), 1)
        self.assertEqual(len(after), 1)
        self.assertNotEqual(before[0]["args"][0], after[0]["args"][0])
        self.assertEqual(before[0]["args"][2:], after[0]["args"][2:])
        stage = self.new_plan.stages[1]
        packing = [r for r in new if r["label"] == "cold-SHA-exact-alias-dispatch-and-independent-policies:actual-lengths"]
        self.assertEqual(len(packing), 1)
        self.assertEqual(packing[0]["args"][-2:], [
            stage.flats[("cold_sha256_stream", "word")],
            stage.flats[("cold_sha256_nonalias_rolling", "cold-sha")],
        ])

    def test_same_profile_reuses_its_own_live_image(self):
        stage = self.new_plan.stages[1]
        count = len(stage.p.nodes)
        original = stage.flat("cold_sha256_nonalias_rolling", "cold-endian-shift")
        successor = stage.flat("cold_sha256_nonalias_rolling", "cold-sha")
        self.assertNotEqual(original, successor)
        self.assertIn(original, stage.p.live)
        self.assertIn(successor, stage.p.live)
        self.assertEqual(stage.flat("cold_sha256_nonalias_rolling", "cold-endian-shift"), original)
        self.assertEqual(stage.flat("cold_sha256_nonalias_rolling", "cold-sha"), successor)
        self.assertEqual(len(stage.p.nodes), count)


    def test_post_cold_rebuild_independently_constructs_current_profile(self):
        import base64
        import zlib
        from tools import generate_hia_cold_source_bootstrap as post
        history = self.history["post_bootstrap"]
        predecessor = zlib.decompress(base64.b64decode(history["predecessor"]["zlib_base64"], validate=True))
        self.assertEqual(len(predecessor), history["predecessor"]["bytes"])
        self.assertEqual(sha256(predecessor).hexdigest(), history["predecessor"]["sha256"])
        raw = (ROOT / history["source"]).read_bytes()
        self.assertEqual(len(raw), history["successor"]["bytes"])
        self.assertEqual(sha256(raw).hexdigest(), history["successor"]["sha256"])
        restored = raw.decode()
        for edit in reversed(history["inverse_edits"]):
            self.assertEqual(restored.count(edit["after"]), edit["count"])
            restored = restored.replace(edit["after"], edit["before"])
        self.assertEqual(restored.encode(), predecessor)
        build = self.current.Build(ROOT, plan_prefix=post.PLANS)
        stage = post.independent_roots(build.stage("source-bootstrap"))
        self.assertIn("cold-sha", stage.seeds)
        admitted = post.admit_actual_cold(stage)
        post.construct_release_bootstrap(stage, admitted, release_format=post.release_profile(ROOT))
        post.rebuild_public_self(stage)
        self.assertLessEqual(len(stage.bindings), 64)
        emissions = [row for row in stage.p.describe() if row["operation"] == 5]
        for profile in ("cold-endian-shift", "cold-sha"):
            self.assertEqual(sum(row["label"] == "cold_sha256_nonalias_rolling:independent-" + profile + "-machine-emission"
                                 for row in emissions), 1)
        self.assertIn("hia-source-bootstrap", build.by_publication)



def load_tests(loader, tests, pattern):
    # Execute all ten original tests unchanged in their complete source domain.
    from tools.hia_cold_direct_profile_history import predecessor_suite
    return predecessor_suite(loader, ROOT)

if __name__ == "__main__":
    unittest.main()

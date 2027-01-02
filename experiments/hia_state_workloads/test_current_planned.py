"""Plan refusals, complete four-arm accounting and original real native controls."""
import copy
from collections import Counter
from itertools import permutations
from pathlib import Path
import platform
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import current_planned as driver
import plan
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_machine_plan import MachinePlanRejected, preservation_checks, validate_plan


def synthetic_observations():
    """Summary mutation fixture; these values are never benchmark evidence."""
    report = dict(arms=driver.ARMS, fields=driver.current.measure.FIELDS, order=driver.order(),
                  failures=0, post_run_verified=True, runs=[],
                  datasets={task: dict(chunks=3, reference_bytes=24) for task in driver.STRIDES})
    times = {"hia": 2000, "hia_plan": 1000, "rust": 100, "cpp": 125}
    for r, task, arm in driver.schedule():
        report["runs"].append([r, task, arm, [times[arm], 1, 1, 100, 110, 0, 0, 0, 0, 3, 24]])
    return report


class StatefulPlanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = (driver.HERE / "tasks.hepta").read_bytes()
        cls.checked = assemble_program(cls.raw.decode(), source_name="tasks.hepta")

    def test_explicit_plan_is_bound_to_original_source_and_core(self):
        self.assertEqual(driver.digest(self.raw), plan.TASKS_SHA256)
        self.assertEqual(self.checked.sha256, plan.CORE_SHA256)
        selected = plan.plan_for(self.checked)
        self.assertEqual(validate_plan(self.checked, selected), selected)
        checks = preservation_checks(selected, self.checked)
        self.assertEqual(len(checks), 8)
        self.assertTrue(all(row["checked"] for row in checks))
        self.assertEqual(set(selected["value_registers"]["histogram"].values()),
                         {"rbx", "r12", "r13", "r14", "r15"})
        self.assertTrue({"r8", "r9"} <= set(selected["value_registers"]["json_marks"].values()))

    def test_changed_core_and_inclusive_interference_are_refused(self):
        other = assemble_program(self.raw.decode().replace('"value":2048', '"value":2049', 1),
                                 source_name="tasks.hepta")
        with self.assertRaisesRegex(MachinePlanRejected, "unchanged original Core"):
            plan.plan_for(other)
        selected = plan.plan_for(self.checked)
        selected["value_registers"]["histogram"]["width"] = "rbx"
        with self.assertRaisesRegex(MachinePlanRejected, "interfering values"):
            validate_plan(self.checked, selected)

    def test_word_memory_never_bypasses_leaf_register_whitelist(self):
        for register in ("r8", "r9"):
            selected = plan.plan_for(self.checked)
            selected["value_registers"]["histogram"]["at"] = register
            with self.subTest(register=register), self.assertRaisesRegex(MachinePlanRejected, "leaf opcode whitelist"):
                validate_plan(self.checked, selected)

    def test_schedule_has_every_permutation_and_balances_positions_and_neighbours(self):
        rows = driver.order()
        self.assertEqual(Counter(map(tuple, rows)), {row: 1 for row in permutations(driver.ARMS)})
        self.assertEqual(Counter((arm, position) for row in rows for position, arm in enumerate(row)),
                         {(arm, position): 6 for arm in driver.ARMS for position in range(4)})
        self.assertEqual(Counter((a, b) for row in rows for a, b in zip(row, row[1:])),
                         {(a, b): 6 for a in driver.ARMS for b in driver.ARMS if a != b})
        self.assertEqual(len(driver.schedule()), 200)

    def test_summary_retains_all_samples_and_reports_a_slow_plan_without_filtering(self):
        report = synthetic_observations()
        result = driver.summarize(report)
        self.assertEqual(result["histogram"]["plan_effect"]["median_reduction_percent"], 50)
        self.assertEqual(result["histogram"]["rust"]["planned_hia_time_ratio"], 10)
        for row in report["runs"]:
            if row[2] == "hia_plan":
                row[3][0] = 4000
        result = driver.summarize(report)
        self.assertEqual(result["histogram"]["plan_effect"]["median_reduction_percent"], -100)
        self.assertEqual(result["histogram"]["plan_effect"]["paired_plan_faster_rounds"], 0)
        self.assertEqual(result["json_marks"]["hia_plan"]["samples"], 24)

    def test_summary_refuses_missing_failed_reordered_partial_or_nonphysical_samples(self):
        original = synthetic_observations()
        for change in (
            lambda r: r["runs"].pop(),
            lambda r: r["runs"].reverse(),
            lambda r: r["runs"][0].__setitem__(3, {"failure": "timeout"}),
            lambda r: r["runs"][0][3].__setitem__(-1, 0),
            lambda r: r["runs"][0][3].__setitem__(0, 0),
            lambda r: r["order"].__setitem__(0, r["order"][1]),
            lambda r: r.update(post_run_verified=False),
            lambda r: r.update(failures=1),
        ):
            changed = copy.deepcopy(original)
            change(changed)
            with self.assertRaises(ValueError):
                driver.summarize(changed)

    def test_wrong_source_refused_before_output_creation(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            output = root / "output"
            with self.assertRaisesRegex(ValueError, "producer's own checkout"):
                driver.execute(root, output, "a" * 40, 0, "unused")
            self.assertFalse(output.exists())

    @unittest.skipUnless(platform.system() == "Linux" and platform.machine() == "x86_64" and shutil.which("cc"),
                         "real borrowed-byte ABI controls require Linux x86-64 and a C linker driver")
    def test_production_plan_build_runs_all_original_native_abi_controls(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            binary = directory / "hia_plan.so"
            result = driver.planned_build(driver.ROOT, binary)
            direct = result["direct"]
            self.assertEqual(direct["function_frames"], {"histogram": 240, "json_marks": 400})
            self.assertEqual(direct["machine_plan_sha256"],
                             "e1858b4169cad6a1483baa7a38e0eb7dd2c58cd50b79ddf6b72719dae7a997c4")
            code, out, err = driver.current.retained_command(
                [sys.executable, "-IB", driver.HERE / "cases.py", binary],
                directory, directory, "original-native-controls", 45)
            self.assertEqual((code, out, err), (0, b"1068\n", b""))


if __name__ == "__main__":
    unittest.main()

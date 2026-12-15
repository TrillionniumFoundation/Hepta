"""Scalar partition controls and a real connected source larger than one unit."""
import unittest

from hepta.hia_agent_assembly import assemble_program
from tools.hia_scalar_partition import partition


def chain(count=12, size=768):
    lines = ["hia-asm.v1 hepta.hia.program.v8 pipeline", "exports(entry)"]
    for i in range(count):
        name = "entry" if i == 0 else f"step{i}"
        lines += [f"fn {name}() -> (u32) effects() entry(begin)", "block begin()"]
        if i + 1 < count:
            lines.append(f'  a:u32 = call() {{"function":"step{i+1}"}}')
        else:
            lines.append('  a:u32 = const() {"value":37}')
        lines.append('  b:u32 = const() {"value":3}')
        arg = "a"
        for j in range(size - 2):
            lines.append(f"  r{j}:u32 = int.add.wrap({arg},b)")
            arg = f"r{j}"
        lines.extend([f"  ret({arg})", "end"])
    return "\n".join(lines) + "\n"


class PartitionTests(unittest.TestCase):
    def test_connected_modules_retain_every_body_and_typed_boundary(self):
        program = assemble_program(chain())
        parts = partition(program, entry="entry")["modules"]
        self.assertEqual([len(p["core"]["functions"]) for p in parts], [5, 5, 2])
        self.assertEqual([p["exports"] for p in parts], [["entry"], ["step5"], ["step10"]])
        self.assertEqual(parts[0]["imports"], [{"module": "part1", "alias": "step5",
                                               "symbol": "step5"}])
        self.assertEqual(parts[2]["imports"], [])
        bodies = [f for p in parts for f in p["core"]["functions"]]
        self.assertEqual(sum(len(f["blocks"][0]["ops"]) for f in bodies), 9216)
        self.assertEqual(bodies, program.as_dict()["functions"])

    def test_budget_and_visibility_refusals(self):
        program = assemble_program(chain(3, 10))
        for budget in (True, 0, 9, 8193):
            with self.subTest(budget=budget), self.assertRaises(ValueError):
                partition(program, entry="entry", budget=budget)
        with self.assertRaisesRegex(ValueError, "explicit"):
            partition(program, entry="step1")
        with self.assertRaisesRegex(ValueError, "unreachable"):
            partition(assemble_program(chain(3, 10).replace(
                'call() {"function":"step1"}', 'const() {"value":1}')), entry="entry")

    def test_shared_callee_cannot_create_a_module_cycle(self):
        source = chain(3, 5).replace("r0:u32 = int.add.wrap(a,b)",
                                     'r0:u32 = call() {"function":"step2"}', 1)
        p = assemble_program(source)
        parts = partition(p, entry="entry", budget=5)["modules"]
        self.assertEqual([i["module"] for i in parts[0]["imports"]], ["part1", "part2"])
        self.assertEqual(parts[2]["exports"], ["step2"])

"""Source checkout replay of the explicit leaf proposal example."""
from copy import deepcopy
from hashlib import sha256
import itertools
import json
import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from examples.hia_optimized_leaf.propose import propose_leaf_plan
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_core_api import build_optimized_core_leaf
from hepta.hia_program import execute_program
from hepta.hia_scalar_leaf import PLAN_SCHEMA, VALUE_REGISTERS
from tests import test_hia_optimized_selfhost as builds
from tests import test_hia_scalar_leaf_native as native

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples/hia_optimized_leaf"


def example():
    return (assemble_program((EXAMPLE / "candidate.hepta").read_text()),
            json.loads((EXAMPLE / "context.json").read_bytes()))


def v1(context):
    return {"plan_schema": PLAN_SCHEMA, "core_sha256": context["core_sha256"],
            "register_order": context["register_order"]}


class ProposalTests(unittest.TestCase):
    def test_preference_order_inclusive_lifetimes_and_reuse(self):
        candidate, choices = example()
        for order in itertools.permutations(VALUE_REGISTERS):
            for context in (choices, v1(choices)):
                context = dict(context, register_order=list(order))
                prior = deepcopy(context)
                plan = propose_leaf_plan(candidate, context)
                self.assertEqual(context, prior)
                self.assertEqual(plan["value_registers"],
                    dict(x=order[0], mask=order[1], flipped=order[2], delta=order[0], y=order[1]))
                self.assertEqual(plan["core_sha256"], candidate.sha256)
                for field in ("constant_forms", "operation_forms"):
                    if field in context:
                        self.assertEqual(plan[field], context[field])
                        self.assertIsNot(plan[field], context[field])
                    else:
                        self.assertNotIn(field, plan)

    def test_no_spill_or_implicit_register_even_for_embedded_constants(self):
        candidate, choices = example()
        with self.assertRaisesRegex(ValueError, "no free register.*flipped"):
            propose_leaf_plan(candidate, dict(choices, register_order=["r8", "r9"]))
        # The first addition needs four live definitions. The final addition
        # still needs x and the next addition still needs b.
        pressure = assemble_program("""hia-asm.v2 hepta.hia.program.v8 offsets
fn adjust(x:u8) -> (u8) effects() entry(start)
block start(*)
  a:u8 = const 1
  b:u8 = const 2
  t:u8 = int.add.wrap(x,a)
  u:u8 = int.add.wrap(t,b)
  y:u8 = int.add.wrap(x,u)
  ret(y)
end
""")
        with self.assertRaisesRegex(ValueError, "no free register.*t"):
            propose_leaf_plan(pressure, dict(v1(choices), core_sha256=pressure.sha256))

    def test_return_operand_stays_live_during_dead_writes(self):
        program = assemble_program("""hia-asm.v2 hepta.hia.program.v8 offsets
fn adjust(x:u8) -> (u8) effects() entry(start)
block start(*)
  a:u8 = const 1
  b:u8 = const 2
  ret(x)
end
""")
        choices = dict(plan_schema=PLAN_SCHEMA, core_sha256=program.sha256,
                       register_order=["r8", "r9"])
        plan = propose_leaf_plan(program, choices)
        self.assertEqual(plan["value_registers"], {"x": "r8", "a": "r9", "b": "r9"})
        with self.assertRaisesRegex(ValueError, "no free register"):
            propose_leaf_plan(program, dict(choices, register_order=["r8"]))

    def test_no_implicit_forms_stale_context_or_mixed_versions(self):
        candidate, choices = example()
        for change in (dict(register_order=[]), dict(register_order=["r8", "r8"]),
                       dict(register_order=["rax"]), dict(core_sha256="0"*64),
                       dict(operation_forms={}), dict(constant_forms={}),
                       dict(operation_forms={"flipped": "rhs_simm8", "y": "rhs_simm8"}),
                       dict(operation_forms={"flipped": "register", "y": "rhs_simm8"}),
                       dict(plan_schema=PLAN_SCHEMA), dict(plan_schema="auto"), dict(linker="ld")):
            with self.subTest(change=change), self.assertRaises(ValueError):
                propose_leaf_plan(candidate, dict(choices, **change))
        with self.assertRaises(ValueError):
            propose_leaf_plan(candidate, b'{"plan_schema":"v2","plan_schema":"v1"}')

    def test_cli_returns_only_the_replayable_plan(self):
        candidate, choices = example()
        command = [sys.executable, "-B", "-m", "examples.hia_optimized_leaf.propose",
                   "--candidate", str(EXAMPLE / "candidate.hepta"), "--context", str(EXAMPLE / "context.json")]
        result = subprocess.run(command, cwd=ROOT, capture_output=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), propose_leaf_plan(candidate, choices))
        command[5] = str(EXAMPLE / "original.hepta")
        refused = subprocess.run(command, cwd=ROOT, capture_output=True, timeout=15)
        self.assertNotEqual(refused.returncode, 0)
        self.assertEqual(refused.stdout, b"")
        self.assertIn(b"different candidate", refused.stderr)


@unittest.skipUnless(os.environ.get("HEPTA_HIA_SOURCE_BUILD_COLD_REPORT"), "matching cold report required")
class ReplayTests(unittest.TestCase):
    setUpClass = classmethod(builds.PlannedSelfhostTests.setUpClass.__func__)
    setUp = builds.PlannedSelfhostTests.setUp
    loaded = native.NativeScalarLeafConsumerTests.loaded

    def build(self, version, plan, output):
        candidate, _ = example()
        original = assemble_program((EXAMPLE / "original.hepta").read_text())
        manifest = self.manifests[version]
        return build_optimized_core_leaf(original, candidate, output, machine_plan=plan,
            manifest=manifest, manifest_sha256=sha256(manifest.read_bytes()).hexdigest())

    def test_replayed_plans_match_original_on_every_input_and_exact_loaded_bytes(self):
        candidate, context = example()
        original = assemble_program((EXAMPLE / "original.hepta").read_text())
        expected = [execute_program(original, "adjust", [x])["result"] for x in range(256)]
        results = []
        for index, (version, choices) in enumerate(((1, v1(context)), (2, context), (2, context))):
            path = self.area / f"choice-{index}.so"
            plan = propose_leaf_plan(candidate, choices)
            wire = json.dumps(plan, sort_keys=True, separators=(",", ":")).encode()
            with patch("hepta.hia_scalar_leaf.emit_scalar_leaf", side_effect=AssertionError("hosted")), \
                 patch("hepta.hia_program_native.emit_program_machine", side_effect=AssertionError("fallback")):
                receipt = self.build(version, wire, path)
            self.assertEqual(receipt["binding"]["machine_plan_sha256"], sha256(wire).hexdigest())
            self.assertEqual(receipt["verification"]["status"], "verified")
            self.assertFalse(receipt["claims"]["deployment_authority"])
            self.assertFalse(receipt["claims"]["generated_program_executed"])
            built = receipt["native"]
            self.assertEqual(built["validation"]["status"], "smt_validated")
            data = path.read_bytes()
            self.assertEqual(receipt["binding"]["artifact_sha256"], sha256(data).hexdigest())
            image = SimpleNamespace(export="adjust", object_bytes=bytes.fromhex(built["object_bytes_hex"]))
            with self.loaded(path, image, data, built["validation"]) as fn:
                for high in (0, 0xffffffffffffff00):
                    self.assertEqual([fn(high | x) for x in range(256)], expected)
            results.append((built["machine_text_bytes"], image.object_bytes, data))
        self.assertLess(results[1][0], results[0][0])
        self.assertEqual(results[1], results[2])

    def test_changed_complete_plan_cannot_publish(self):
        candidate, context = example()
        plan = propose_leaf_plan(candidate, context)
        plan["value_registers"]["mask"] = plan["value_registers"]["x"]
        path = self.area / "refused.so"
        with self.assertRaisesRegex(ValueError, "interfering"):
            self.build(2, plan, path)
        self.assertFalse(path.exists())

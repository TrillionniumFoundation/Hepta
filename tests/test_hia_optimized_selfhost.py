"""Real compiler and solver checks for proposed rewrites, without implicit selection."""
from hashlib import sha256
from pathlib import Path
import ctypes
import unittest
from unittest.mock import patch

from hepta import hia_optimized_selfhost as route
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_core_api import build_optimized_core_selfhost
from hepta.hia_optimization import DEFAULT_POLICY, OptimizationRejected
from tests import test_hia_program_selfhost as fixtures


def shift(delta=3, *, version=8, split=False):
    ops = ("""a:u8 = const 1
  b:u8 = int.add.wrap(x,a)
  c:u8 = const 2
  y:u8 = int.add.wrap(b,c)""" if split else f"""c:u8 = const {delta}
  y:u8 = int.add.wrap(x,c)""")
    return assemble_program(f"""hia-asm.v2 hepta.hia.program.v{version} offsets
fn adjust(x:u8) -> (u8) effects() entry(start)
block start(*)
  {ops}
  ret(y)
end
""")


class OptimizedSelfhostTests(unittest.TestCase):
    # Reuse the independent executable fixture without inheriting its test cases.
    setUpClass = classmethod(fixtures.SelfhostBuildNativeTests.setUpClass.__func__)
    setUp = fixtures.SelfhostBuildNativeTests.setUp

    def run_build(self, kind="object", version=8, delta=3, **options):
        return build_optimized_core_selfhost(shift(version=version, split=True),
            shift(delta, version=version), self.root / "out", kind=kind,
            manifest=self.manifest, manifest_sha256=self.pin, **options)

    def test_both_versions_compile_without_host_emitter_or_linker(self):
        for version in (8, 9):
            with self.subTest(version=version), patch("hepta.hia_program_native.emit_program_machine",
                    side_effect=AssertionError("host emitter")):
                receipt = self.run_build(version=version)
                path = self.root / "out"
                self.assertEqual(path.read_bytes()[:4], b"\x7fELF")
                binding = receipt["binding"]
                self.assertEqual(binding["compiler_manifest_sha256"], self.pin)
                self.assertEqual(binding["object_sha256"], sha256(path.read_bytes()).hexdigest())
                self.assertNotEqual(binding["base_core_sha256"], binding["candidate_core_sha256"])
                self.assertEqual(binding["candidate_core_sha256"], shift(version=version).sha256)
                self.assertIsNone(binding["machine_validation_sha256"])
                self.assertFalse(receipt["claims"]["independent_final_image_refinement_checked"])
                self.assertFalse(receipt["claims"]["external_linker_used"])
                path.unlink()

    def test_linked_bytes_proved_then_called_on_every_u8(self):
        result = self.run_build(kind="shared")
        native = result["native"]
        self.assertEqual(native["validation"]["status"], "smt_validated")
        self.assertEqual(result["binding"]["artifact_sha256"],
                         sha256((self.root / "out").read_bytes()).hexdigest())
        self.assertEqual(result["binding"]["machine_validation_sha256"],
                         route.opt._digest(native["validation"]))
        self.assertTrue(result["claims"]["independent_final_image_refinement_checked"])
        self.assertFalse(result["claims"]["performance_qualified"])
        fn = ctypes.CDLL(native["output"]).adjust
        fn.argtypes, fn.restype = [ctypes.c_uint64], ctypes.c_uint64
        for high in (0, 0xffffffffffffff00):
            for x in range(256):
                self.assertEqual(fn(x | high), (x + 3) & 255)

    def test_no_codegen_for_wrong_rewrite_policy_or_expired_budget(self):
        with patch.object(route.native, "_Selection", side_effect=AssertionError("compiler selected")):
            for options in ({"delta": 4}, {"timeout_seconds": True}, {"timeout_seconds": 1e-12},
                            {"policy": dict(DEFAULT_POLICY, timeout_ms=0)},
                            {"policy": dict(DEFAULT_POLICY, target="aarch64-unknown-linux-gnu")},
                            {"kind": "auto"}, {"linker": "ld"}):
                with self.subTest(options=options), self.assertRaises(OptimizationRejected):
                    self.run_build(**options)
                self.assertFalse((self.root / "out").exists())

    def test_unsupported_shared_profile_never_falls_back(self):
        with self.assertRaisesRegex(ValueError, "primitive Core v8"):
            self.run_build(kind="shared", version=9)
        self.assertFalse((self.root / "out").exists())

    def test_changed_query_does_not_publish_shared_image(self):
        from hepta import hia_selfhost_scalar_shared as shared
        original = shared.build_verified_selfhost_scalar_shared

        def changed_query(*args, **kwargs):
            built = original(*args, **kwargs)
            row = built["validation"]["obligations"][0]
            (kwargs["query_directory"] / row["query_file"]).write_bytes(b"(check-sat)\n")
            return built

        with patch.object(shared, "build_verified_selfhost_scalar_shared", changed_query):
            with self.assertRaisesRegex(OptimizationRejected, "machine proof query changed"):
                self.run_build(kind="shared")
        self.assertFalse((self.root / "out").exists())

    def test_staged_object_must_match_actual_compiler_output(self):
        original = route.native.build_program_selfhost

        def changed_object(*args, **kwargs):
            result = original(*args, **kwargs)
            path = Path(result["output"])
            path.write_bytes(path.read_bytes() + b"\0")
            return result

        with patch.object(route.native, "build_program_selfhost", changed_object):
            with self.assertRaisesRegex(OptimizationRejected, "final artifact differs"):
                self.run_build()
        self.assertFalse((self.root / "out").exists())

    def test_changed_pin_and_existing_output_refused(self):
        output = self.root / "out"
        self.pin = "0" * 64
        with self.assertRaisesRegex(ValueError, "operator pin"):
            self.run_build()
        self.assertFalse(output.exists())
        output.write_bytes(b"prior")
        with self.assertRaisesRegex(OptimizationRejected, "new output"):
            self.run_build()
        self.assertEqual(output.read_bytes(), b"prior")

    def test_v9_compiler_must_consume_exact_core_wire(self):
        original = route.native.build_program_selfhost

        def wrong_wire(*args, **kwargs):
            result = original(*args, **kwargs)
            result["compiler_wire_sha256"] = "a" * 64
            result["capture"]["stdin_sha256"] = result["compiler_wire_sha256"]
            return result

        with patch.object(route.native, "build_program_selfhost", wrong_wire):
            with self.assertRaisesRegex(OptimizationRejected, "expected bytes"):
                self.run_build(version=9)
        self.assertFalse((self.root / "out").exists())

    def test_post_publish_source_change_withdraws_only_this_link(self):
        publish = route.publish_verified

        def change(*args):
            result = publish(*args)
            self.manifest.write_bytes(self.manifest.read_bytes() + b" ")
            return result

        with patch.object(route, "publish_verified", change):
            with self.assertRaisesRegex(ValueError, "changed"):
                self.run_build()
        self.assertFalse((self.root / "out").exists())


class PlannedSelfhostTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import json
        import os
        import tempfile
        from tools.build_hia_scalar_leaf_native import build as v1
        from tools.build_hia_scalar_leaf_immediates_native import build as v2

        folder = tempfile.TemporaryDirectory(prefix="hia-verified-plans-")
        cls.addClassCleanup(folder.cleanup)
        cls.root = Path(folder.name)
        cold = Path(os.environ["HEPTA_HIA_SOURCE_BUILD_COLD_REPORT"])
        report = json.loads(cold.read_bytes())
        inner = json.loads(Path(report["nested_report"]).read_bytes())
        compiler = Path(inner["generations"][-1]["produced_image"])
        cls.manifests = {i: builder(cls.root / f"plan-{i}", compiler, cold)
                         for i, builder in enumerate((v1, v2), start=1)}

    def setUp(self):
        import tempfile
        self.area = Path(self.enterContext(tempfile.TemporaryDirectory(dir=self.root)))

    @staticmethod
    def plan(version):
        result = {"schema": f"hepta.hia.scalar-leaf-plan.v{version}",
                  "profile": f"hepta.hia.pure-u8-sysv-leaf.x86_64.v{version}",
                  "core_sha256": shift().sha256, "value_registers": {"x":"r8", "c":"r9", "y":"rdx"}}
        if version == 2:
            result.update(constant_forms={"c":"embedded_only"}, operation_forms={"y":"rhs_simm8"})
        return result

    def build(self, version, plan, *, delta=3):
        from hepta.hia_core_api import build_optimized_core_leaf
        manifest = self.manifests[version]
        return build_optimized_core_leaf(shift(split=True), shift(delta), self.area / f"{version}.so",
            machine_plan=plan, manifest=manifest, manifest_sha256=sha256(manifest.read_bytes()).hexdigest())

    def test_both_producers_bind_equivalence_plan_and_independent_elf_proof(self):
        receipts = []
        for version in (1, 2):
            with self.subTest(version=version), patch("hepta.hia_scalar_leaf.emit_scalar_leaf",
                    side_effect=AssertionError("hosted leaf")), patch("hepta.hia_program_native.emit_program_machine",
                    side_effect=AssertionError("direct fallback")):
                plan = self.plan(version)
                receipt = self.build(version, plan)
                receipts.append(receipt)
                binding = receipt["binding"]
                self.assertEqual(binding["machine_plan_sha256"], route.opt._digest(plan))
                self.assertEqual(binding["plan_schema"], plan["schema"])
                self.assertEqual(binding["producer_manifest_sha256"],
                                 sha256(self.manifests[version].read_bytes()).hexdigest())
                self.assertEqual(binding["candidate_core_sha256"], shift().sha256)
                self.assertEqual(receipt["verification"]["status"], "verified")
                self.assertEqual(receipt["native"]["validation"]["status"], "smt_validated")
                self.assertEqual(binding["artifact_sha256"],
                                 sha256((self.area / f"{version}.so").read_bytes()).hexdigest())
                fn = ctypes.CDLL(receipt["native"]["output"]).adjust
                fn.argtypes, fn.restype = [ctypes.c_uint64], ctypes.c_uint64
                self.assertEqual([fn(x) for x in range(256)], [(x+3)&255 for x in range(256)])
        self.assertLess(receipts[1]["native"]["machine_text_bytes"], receipts[0]["native"]["machine_text_bytes"])

    def test_reject_mixed_versions_missing_plan_and_changed_rewrite(self):
        for version, plan in ((1, self.plan(2)), (2, self.plan(1)), (1, None)):
            with self.subTest(version=version), self.assertRaises(ValueError):
                self.build(version, plan)
        with self.assertRaisesRegex(OptimizationRejected, "NOT_VERIFIED"):
            self.build(2, self.plan(2), delta=4)
        self.assertEqual(list(self.area.iterdir()), [])

    def test_refuse_interference_missing_forms_and_unbound_core(self):
        for key, bad in (("value_registers", {"x":"r8","c":"r8","y":"rdx"}),
                         ("operation_forms", {}), ("core_sha256", "0"*64)):
            plan = self.plan(2)
            plan[key] = bad
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.build(2, plan)
        self.assertEqual(list(self.area.iterdir()), [])

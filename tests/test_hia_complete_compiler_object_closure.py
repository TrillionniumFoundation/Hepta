"""Refusal and source controls for the private complete-compiler object fixture."""
from copy import deepcopy
from pathlib import Path
import unittest

from experiments.hia_compiler_object_closure import run
from experiments.hia_compiler_object_closure import generate_packer

ROOT = Path(__file__).resolve().parents[1]


class CompleteCompilerObjectClosureTests(unittest.TestCase):
    def request(self, stage):
        names = [name for name, *_ in run.PLAN]
        return {"schema": run.SCHEMA, "profile": run.PROFILE, "stage": stage,
            "inputs_sha256": "1" * 64,
            "prior": {name: "2" * 64 for name in names[:names.index(stage)]}}

    def test_object_successor_requires_actual_prior_product_and_interruption(self):
        good = self.request("object-2")
        run.validate_request(good, "1" * 64)
        for name in good["prior"]:
            changed = deepcopy(good)
            del changed["prior"][name]
            with self.subTest(name=name), self.assertRaises(ValueError):
                run.validate_request(changed, "1" * 64)

    def test_request_rejects_extra_execution_authority_and_noncanonical_stage(self):
        for name in ("f0", "../object-1", True):
            value = self.request("object-1")
            value["stage"] = name
            with self.subTest(stage=name), self.assertRaises(ValueError):
                run.validate_request(value, "1" * 64)
        for field, value in (("entry_offset", 0), ("skip_cleanup", True), ("source_bytes", b"code")):
            changed = self.request("object-1")
            changed[field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                run.validate_request(changed, "1" * 64)

    def test_changed_pins_and_partial_owner_receipts_cannot_select_a_successor(self):
        good = self.request("pack-successor")
        for pin in ("partial", "", "A" * 64, True):
            changed = deepcopy(good)
            changed["prior"]["object-1"] = pin
            with self.subTest(pin=pin), self.assertRaises(ValueError):
                run.validate_request(changed, "1" * 64)
        with self.assertRaises(ValueError):
            run.validate_request(good, "3" * 64)

    def test_interrupted_owner_has_no_publishable_artifact(self):
        self.assertEqual(run.SPEC["interruption"][1], ())
        self.assertIn("interruption", self.request("object-1")["prior"])
        self.assertEqual(run.SPEC["object-1"][1], ("compiler.o", "compiler.image.bin"))

    def test_native_packer_source_is_generated_and_admitted_exactly(self):
        from hepta.hia_agent_assembly import assemble_program, render_assembly
        raw = (ROOT / run.PACKER_SOURCE).read_bytes()
        generated = render_assembly(generate_packer.document()).encode()
        self.assertEqual(raw, generated)
        checked = assemble_program(raw)
        self.assertEqual([item["type"] for item in checked.as_dict()["functions"][0]["params"]],
                         ["readbuf", "mutbuf", "mutbuf"])
        self.assertNotIn("exports", checked.as_dict())

    def test_complete_compiler_public_resource_export_remains_rejected(self):
        from hepta.hia_agent_assembly import assemble_program
        from hepta.hia_program import HIAProgramRejected, verify_program
        checked = assemble_program((ROOT / "examples/hia_bootstrap/selfhost.hepta").read_bytes())
        value = checked.as_dict()
        self.assertEqual(sorted(checked.scalar_entrypoints), list(run.EXPORTS))
        original = deepcopy(value["functions"])
        value["exports"] = ["f0"]
        with self.assertRaisesRegex(HIAProgramRejected, "public exports cannot carry resource descriptors"):
            verify_program(value)
        self.assertEqual(value["functions"], original)

    def test_truncated_successful_worker_views_are_refused(self):
        whole = {"checks": {name: True for name in run.WORKER_CHECKS},
            "worker_calls": [{"name": name} for name in run.WORKER_SEQUENCE],
            "tool_calls": [{"tool": name} for index, name in enumerate(run.WORKER_SEQUENCE)
                           if index not in run.UNLOGGED_WORKER_INDICES]}
        run.validate_worker_structure(whole)
        variants = []
        changed = deepcopy(whole); changed["checks"] = {run.WORKER_CHECKS[0]: True}
        variants.append(changed)
        changed = deepcopy(whole); changed["worker_calls"] = changed["worker_calls"][:1]
        variants.append(changed)
        changed = deepcopy(whole); changed["tool_calls"] = changed["tool_calls"][:-1]
        variants.append(changed)
        for index, changed in enumerate(variants):
            with self.subTest(case=index), self.assertRaises(ValueError):
                run.validate_worker_structure(changed)

    def test_complete_compiler_calls_cannot_be_replaced_by_unrelated_owners(self):
        value = {"checks": {name: True for name in run.WORKER_CHECKS},
            "worker_calls": [{"name": name} for name in run.WORKER_SEQUENCE],
            "tool_calls": [{"tool": name} for index, name in enumerate(run.WORKER_SEQUENCE)
                           if index not in run.UNLOGGED_WORKER_INDICES]}
        value["worker_calls"][33]["name"] = "hia_read"
        with self.assertRaises(ValueError):
            run.validate_worker_structure(value)

    def test_arbitrary_or_mutable_object_and_changed_classic_prefix_are_refused(self):
        reference = run.CLASSIC_PREFIX + bytes(run.BODY_BYTES)
        for obj in (b"", bytearray(b"ELF"), memoryview(b"ELF"), b"\x7fELF" + bytes(508)):
            with self.subTest(type=type(obj).__name__), self.assertRaises(ValueError):
                run.bind_object(obj, reference)
        with self.assertRaises(ValueError):
            run.bind_object(b"\x7fELF" + bytes(508), b"\0" + reference[1:])


if __name__ == "__main__":
    unittest.main()

"""Source-only controls for actual export/certificate binding.

Synthetic dependency strings below exercise the receipt parser only. They are
not Lean observations and do not establish any theorem or native qualification.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path
import tempfile
import unittest

from tools import hia_selected_certificate as certificate
from tools import qualify_hia_selected_formal as formal


_OLD_TAIL = ("#print axioms HiaSelectedCore.run_append\n"
             "#print axioms HiaSelectedCore.selected_program_correct\n")


def original_export(generated):
    return generated[:generated.index(_OLD_TAIL) + len(_OLD_TAIL)]


def base_mapping(mapping):
    return {name: copy.deepcopy(mapping[name]) for name in
            ("function", "input_registers", "instructions", "result_register")}


def dependency_text(*, negative=False):
    rows = {
        "HiaSelectedCore.run_append": [],
        "HiaSelectedCore.selected_program_correct": ["sorryAx"] if negative else [],
        **{certificate.NAMESPACE + "." + name:
           (["sorryAx"] if negative and name == certificate.THEOREMS[-1] else [])
           for name in certificate.THEOREMS},
    }
    text = "".join("'" + name + "' depends on axioms: [" + ", ".join(used) + "]\n"
                   for name, used in rows.items())
    if negative:
        text = "synthetic.lean:1:1: error: source-only fixed-spec parser control\n" + text
    return text


def synthetic_report(directory):
    """Make an explicitly synthetic validator fixture; never call a checker."""
    source = formal.SELECTED.read_bytes()
    checked, generated, mapping = formal.export_program(source)
    for name, body in (("source.core.hepta", source),
                       ("program.core.hepta", checked.canonical_bytes),
                       ("positive.lean", generated.encode("utf-8"))):
        (directory / name).write_bytes(body)
    formal._json(directory / "instruction-map.json", mapping)
    formal._json(directory / "lean-support-files.json", {})
    log = dependency_text()
    report = {
        "schema": formal.SCHEMA, "ok": True, "status": "passed",
        "source_sha256": formal.digest(source), "core_sha256": checked.sha256,
        "generated_lean_sha256": formal.digest(generated.encode()),
        "instruction_map_sha256": formal.digest((directory / "instruction-map.json").read_bytes()),
        "source_identity": formal._source_identity(),
        "lean_binary_sha256": json.loads((formal.ROOT / "formal/toolchain-lock.json").read_bytes())["lean_binary_sha256"],
        "lean_support_manifest_sha256": formal.digest((directory / "lean-support-files.json").read_bytes()),
        "claims": dict(formal.CLAIMS), "limits": list(formal.LIMITS),
        "external_specification": formal.SPECIFICATION, "input_domain_size": str(2**64),
        "positive": {"returncode": 0, "stdout": log, "stderr": "",
                     "output_sha256": formal.digest(log.encode())},
        "theorems": formal.theorem_dependencies(log),
        "certificate_theorems": certificate.dependencies(log),
        "negative_mutations": [],
        "native": {"performed": False, "passed": False, "refinement_proved": False},
    }
    for name, document in formal.mutation_documents(checked.as_dict()).items():
        mutant, broken, _ = formal.export_program(document)
        (directory / (name + ".core.hepta")).write_bytes(mutant.canonical_bytes)
        (directory / (name + ".lean")).write_text(broken, encoding="utf-8")
        negative = dependency_text(negative=True)
        report["negative_mutations"].append({
            "mutation": name, "status": "rejected_as_expected", "returncode": 1,
            "stdout": negative, "stderr": "", "output_sha256": formal.digest(negative.encode()),
            "core_sha256": mutant.sha256, "generated_lean_sha256": formal.digest(broken.encode()),
            "theorems": formal.theorem_dependencies(negative, broken=True),
            "certificate_theorems": certificate.dependencies(negative, positive=report["certificate_theorems"]),
        })
    return report


class SelectedCertificateExportSourceTests(unittest.TestCase):
    def test_actual_names_operations_and_return_are_not_the_fixed_audit_fixture(self):
        core = json.loads(formal.SELECTED.read_bytes())
        fn = core["functions"][0]
        renamed = {param["name"]: "actual_" + param["name"] for param in fn["params"]}
        renamed.update({op["out"][0]["name"]: "actual_" + op["out"][0]["name"]
                        for op in fn["blocks"][0]["ops"]})
        for param in fn["params"]:
            param["name"] = renamed[param["name"]]
        block = fn["blocks"][0]
        for param in block["params"]:
            param["name"] = renamed[param["name"]]
        for op in block["ops"]:
            op["args"] = [renamed[name] for name in op["args"]]
            op["out"][0]["name"] = renamed[op["out"][0]["name"]]
        block["term"]["values"] = [renamed[name] for name in block["term"]["values"]]
        dead = copy.deepcopy(next(op for op in block["ops"] if op["op"] == "const"))
        dead["out"][0]["name"], dead["attrs"]["value"] = "actual_unused", 23
        block["ops"].append(dead)
        checked, generated, mapping = formal.export_program(core)
        actual_data = generated.split("def actualSsa : SsaProgram :=", 1)[1].split("\ntheorem actual_certificate_checked", 1)[0]
        self.assertIn('parameters := ["actual_left", "actual_right"]', actual_data)
        self.assertIn('output := "actual_unused", operation := .literal (BitVec.ofNat 32 23)', actual_data)
        self.assertIn('result := "actual_restored"', actual_data)
        self.assertEqual(mapping["result_register"], 5)
        self.assertEqual(len(mapping["instructions"]), 5)
        self.assertIn("HiaSsaCertificateSoundness.checked_certificate_soundness", generated)
        self.assertIn("HiaSelectedCore.selectedProgram = registerProgram actualCertificate", generated)
        self.assertEqual(mapping["ssa_certificate"]["combined_lean_sha256"], formal.digest(generated.encode()))
        self.assertFalse(mapping["ssa_certificate"]["python_exporter_refinement_proved"])
        self.assertEqual(checked.as_dict(), core)
        # The existing selected budget stays 128; the certificate does not raise it.
        for index in range(123):
            extra = copy.deepcopy(dead)
            extra["out"][0]["name"] = "unused_" + str(index)
            block["ops"].append(extra)
        self.assertEqual(len(formal.export_program(core)[2]["instructions"]), 128)
        extra = copy.deepcopy(dead)
        extra["out"][0]["name"] = "one_too_many"
        block["ops"].append(extra)
        with self.assertRaisesRegex(ValueError, "instruction budget"):
            formal.export_program(core)

    def test_wrong_mapping_is_preserved_for_kernel_obligations_and_not_repaired(self):
        checked, generated, mapping = formal.export_program(formal.SELECTED.read_bytes())
        original = original_export(generated)
        for name in ("operand", "output", "return", "literal"):
            changed = base_mapping(mapping)
            if name == "operand":
                changed["instructions"][0].update(operand_registers=[1, 0], lean_operation=".add 1 0")
                needle = "operandRegisters := [1, 0]"
            elif name == "output":
                changed["instructions"][0]["result_register"] = 3
                needle = "resultRegister := 3, emitted := .add 0 1"
            elif name == "return":
                changed["result_register"] = 2
                needle = "resultRegister := 2\n}"
            else:
                changed["instructions"][1]["lean_operation"] = ".literal (BitVec.ofNat 32 18)"
                needle = "emitted := .literal (BitVec.ofNat 32 18)"
            with self.subTest(mapping=name):
                rendered, retained = certificate.extend_export(formal.ROOT, checked.as_dict(), original, changed)
                self.assertIn(needle, rendered)
                self.assertEqual(base_mapping(retained), changed)
                self.assertTrue(rendered.startswith(original))
                self.assertIn("checkCertificate actualSsa actualCertificate = true", rendered)
                retained["instructions"][0]["operand_registers"].append(129)
                self.assertEqual(len(changed["instructions"][0]["operand_registers"]), 2)
        for bad in (True, -1, 131, 1.0):
            changed = base_mapping(mapping)
            changed["result_register"] = bad
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                certificate.extend_export(formal.ROOT, checked.as_dict(), original, changed)
        changed = base_mapping(mapping)
        changed["instructions"][0]["lean_operation"] = ".add 0 1\naxiom forged : False"
        with self.assertRaisesRegex(ValueError, "emitted operation"):
            certificate.extend_export(formal.ROOT, checked.as_dict(), original, changed)

    def test_reviewed_proof_source_identity_is_required_before_extension(self):
        checked, generated, mapping = formal.export_program(formal.SELECTED.read_bytes())
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for path in certificate.PROOF_SOURCES:
                target = root / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes((formal.ROOT / path).read_bytes())
            path = next(reversed(certificate.PROOF_SOURCES))
            target = root / path
            target.write_bytes(target.read_bytes() + b"\n")
            with self.assertRaisesRegex(ValueError, "proof source identity differs"):
                certificate.extend_export(root, checked.as_dict(), original_export(generated), base_mapping(mapping))

    def test_dependency_parser_rejects_missing_extra_axioms_and_broad_negative_allowance(self):
        log = dependency_text()
        positive = certificate.dependencies(log)
        self.assertEqual(set(positive), set(certificate.THEOREMS))
        negative = dependency_text(negative=True)
        certificate.dependencies(negative, positive=positive)
        first = certificate.NAMESPACE + "." + certificate.THEOREMS[0]
        for bad in (
            log.replace("'" + first + "' depends on axioms: []\n", ""),
            log + "'" + first + "' depends on axioms: []\n",
            log + "'" + certificate.NAMESPACE + ".unexpected' depends on axioms: []\n",
            log.replace("'" + first + "' depends on axioms: []", "'" + first + "' depends on axioms: [forged]"),
            log + "error: unexpected\n",
        ):
            with self.subTest(kind="positive", text=bad[-100:]), self.assertRaises(ValueError):
                certificate.dependencies(bad)
        for bad in (
            negative.replace("'" + first + "' depends on axioms: []", "'" + first + "' depends on axioms: [sorryAx]"),
            negative.replace("'" + first + "' depends on axioms: []", "'" + first + "' depends on axioms: [propext]"),
            negative.replace("[" + "sorryAx" + "]", "[]"),
        ):
            with self.subTest(kind="negative", text=bad[-100:]), self.assertRaises(ValueError):
                certificate.dependencies(bad, positive=positive)

    def test_validator_requires_new_proofs_and_original_mutations_without_authority_promotion(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            report = synthetic_report(directory)
            formal.validate_report(report, directory)
            self.assertEqual(set(report["theorems"]), formal.THEOREMS)
            self.assertEqual({row["mutation"] for row in report["negative_mutations"]}, set(formal.MUTATIONS))
            mutations = (
                lambda value: value.pop("certificate_theorems"),
                lambda value: value["negative_mutations"][0].pop("certificate_theorems"),
                lambda value: value["negative_mutations"][0]["certificate_theorems"].update(actual_export_matches_ssa=["sorryAx"]),
                lambda value: value["negative_mutations"][0]["theorems"].update(run_append=["sorryAx"]),
                lambda value: value["claims"].update(python_exporter_refinement_proved=True),
            )
            for mutation in mutations:
                changed = copy.deepcopy(report)
                mutation(changed)
                with self.assertRaises(ValueError):
                    formal.validate_report(changed, directory)
            path = directory / "instruction-map.json"
            mapping = json.loads(path.read_bytes())
            mapping["instructions"][0]["result_register"] = 3
            formal._json(path, mapping)
            report["instruction_map_sha256"] = formal.digest(path.read_bytes())
            with self.assertRaisesRegex(ValueError, "instruction mapping"):
                formal.validate_report(report, directory)


if __name__ == "__main__":
    unittest.main()

"""Fail-closed measurement/proof custody controls; no performance conclusions."""
from copy import deepcopy
import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from tools import qualify_hia_direct_scalar_abi as q


class DirectScalarABIControls(unittest.TestCase):
    def measurements(self):
        output = io.StringIO()
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(["round", "variant", "calls", "elapsed_ns", "result"])
        for number in range(31):
            for variant in range(6):
                writer.writerow([number, variant, 2_000_000, 4_000_000 + variant, (number * 7 + 5) & 255])
        return output.getvalue().encode()

    def subject(self, root, *, native=False):
        core = (q.INPUTS / ("hia_mul_native_leaf.core.hepta" if native else "hia_mul_canonical.core.hepta")).read_bytes()
        plan = (q.INPUTS / "hia_mul_native_leaf.plan.json").read_bytes() if native else b"null\n"
        for name, raw in (("core.json", core), ("image.o", b"object"), ("image.so", b"shared"), ("plan.json", plan)):
            (root / name).write_bytes(raw)
        from hepta.hia_program import verify_program
        checked = verify_program(q.document(core))
        return {"label": q.NATIVE_ARM if native else q.ARMS[1], "core": q.file_pin(root, "core.json"),
                "canonical_core_sha256": checked.sha256, "input_sha256": checked.input_sha256,
                "object": q.file_pin(root, "image.o"), "image": q.file_pin(root, "image.so"),
                "plan": q.file_pin(root, "plan.json")}

    def proof(self, root, subject):
        (root / "queries").mkdir()
        obligations = []
        for index, (name, result) in enumerate(q.OBLIGATIONS):
            filename = f"{index:02d}-{name}.smt2"
            raw = b"; synthetic custody-test fixture, not a solver proof\n(check-sat)\n"
            (root / "queries" / filename).write_bytes(raw)
            row = {"name": name, "expected": result, "result": result,
                   "query_file": filename, "query_sha256": q.digest(raw), "elapsed_seconds": 0.0}
            q.put(root / "queries" / (filename + ".result.json"), row, new=True)
            obligations.append(row)
        expected = {"core_sha256": subject["canonical_core_sha256"], "input_sha256": subject["input_sha256"],
                    "object_sha256": subject["object"]["sha256"], "final_image_sha256": subject["image"]["sha256"],
                    "entry_symbol": "affine", "foreign_buffer_exports": []}
        if subject["label"] == q.NATIVE_ARM:
            expected["artifact_layout"] = q.LEAF_LAYOUT
        return {"profile": q.LEAF_PROOF_PROFILE if subject["label"] == q.NATIVE_ARM else "synthetic-test-only",
                "ok": True, "complete": True, "status": "smt_validated", "validation_mode": "independent_supplied_bytes",
                "checker": {"producer_reemission_used": False}, "subject": expected,
                "core_sha256": expected["core_sha256"], "input_sha256": expected["input_sha256"],
                "function": "affine", "foreign_buffer_exports": [],
                "image_binding": {key: expected[key] for key in ("object_sha256", "final_image_sha256", "entry_symbol")},
                "solver": {"name": "Z3", "version": "4.15.4", "binding_sha256": "a" * 64, "library_sha256": "b" * 64},
                "obligations": obligations}

    def test_fixed_protocol_preserves_original_driver_inputs_and_workload(self):
        protocol, _ = q.protocol()
        self.assertEqual(protocol["arms"], list(q.ARMS))
        self.assertEqual(protocol["rounds"] * len(q.ARMS), 186)
        self.assertFalse(protocol["net_kernel_time_identifiable"])
        from tools.hia_selfhost_contract import _source_paths
        required = {"tools/qualify_hia_direct_scalar_abi.py", "tests/test_hia_direct_scalar_abi.py"}
        required.update(path.relative_to(q.ROOT).as_posix() for path in q.INPUTS.iterdir())
        self.assertTrue(required <= set(_source_paths(q.ROOT)))
        self.assertIn("run_hia_unittest_gate.py tests.test_hia_direct_scalar_abi",
                      (q.ROOT / ".github/workflows/hia-core.yml").read_text())
        for name, pin in protocol["files"].items():
            if "copied_unchanged_from" in pin:
                raw = subprocess.run(["git", "show", "HEAD:" + pin["copied_unchanged_from"]], cwd=q.ROOT,
                                     check=True, capture_output=True, timeout=30).stdout
                self.assertEqual(raw, (q.INPUTS / name).read_bytes())

    def test_complete_measurements_and_all_result_values(self):
        rows = q.parse_measurements(self.measurements())
        self.assertEqual(len(rows), 31)
        self.assertTrue(all(len(value) == 6 for value in rows.values()))

    def test_missing_duplicate_out_of_domain_or_changed_work_rejected(self):
        lines = self.measurements().decode().splitlines()
        mutations = [lines[:-1], lines + [lines[-1]], lines[:2] + [lines[1]] + lines[3:]]
        for before, after in (("0,0,", "31,0,"), ("0,0,", "0,6,"), ("2000000", "1000000"),
                              ("4000000,5", "0,5"), ("4000000,5", "4000000,6")):
            mutations.append(("\n".join(lines)).replace(before, after, 1).splitlines())
        for case in mutations:
            with self.subTest(row=case[1]):
                with self.assertRaises(ValueError):
                    q.parse_measurements(("\n".join(case) + "\n").encode())

    def test_raw_core_object_final_and_plan_pins_reject_tampering(self):
        for field in ("core", "object", "image", "plan"):
            with self.subTest(field=field), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                subject = self.subject(root)
                q.check_subject(root, subject)
                target = root / subject[field]["path"]
                target.write_bytes(target.read_bytes() + b" ")
                with self.assertRaisesRegex(ValueError, "pinned bytes changed"):
                    q.check_subject(root, subject)

    def test_canonical_core_binding_cannot_be_replaced_by_matching_raw_pin(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            subject = self.subject(root)
            subject["canonical_core_sha256"] = "0" * 64
            with self.assertRaisesRegex(ValueError, "canonical Core identity"):
                q.check_subject(root, subject)

    def test_complete_proof_custody_shape_accepts_synthetic_control(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            subject = self.subject(root)
            q.check_proof_report(self.proof(root, subject), subject, root, "queries")

    def test_false_unknown_incomplete_reemitted_and_wrong_subject_proofs_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            subject = self.subject(root)
            report = self.proof(root, subject)
            cases = []
            for key, value in (("ok", False), ("complete", False), ("status", "unknown")):
                changed = deepcopy(report); changed[key] = value; cases.append(changed)
            changed = deepcopy(report); changed["checker"]["producer_reemission_used"] = True; cases.append(changed)
            for key in ("core_sha256", "input_sha256", "object_sha256", "final_image_sha256"):
                changed = deepcopy(report); changed["subject"][key] = "0" * 64; cases.append(changed)
            changed = deepcopy(report); changed["solver"]["version"] = "unreviewed"; cases.append(changed)
            for changed in cases:
                with self.subTest(changed=changed):
                    with self.assertRaises(ValueError):
                        q.check_proof_report(changed, subject, root, "queries")

    def test_missing_duplicate_unknown_obligation_and_retained_query_changes_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            subject = self.subject(root)
            report = self.proof(root, subject)
            cases = []
            for rows in (report["obligations"][:-1], report["obligations"] + report["obligations"][:1],
                         report["obligations"][:1] + report["obligations"][:-1]):
                changed = deepcopy(report); changed["obligations"] = rows; cases.append(changed)
            changed = deepcopy(report); changed["obligations"][2]["result"] = "unknown"; cases.append(changed)
            for changed in cases:
                with self.assertRaises(ValueError):
                    q.check_proof_report(changed, subject, root, "queries")
            (root / "queries" / report["obligations"][0]["query_file"]).write_bytes(b"changed query")
            with self.assertRaisesRegex(ValueError, "SMT query changed"):
                q.check_proof_report(report, subject, root, "queries")

    def test_duplicate_json_and_symlink_evidence_rejected(self):
        with self.assertRaisesRegex(ValueError, "duplicate JSON"):
            q.document(b'{"ok":false,"ok":true}')
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "ordinary").write_bytes(b"data")
            (root / "alias").symlink_to(root / "ordinary")
            with self.assertRaisesRegex(ValueError, "symlink"):
                q.read_file(root, "alias")

    def test_existing_campaign_output_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "original").write_bytes(b"retain original failure")
            self.assertEqual(q.main(["run", "--directory", str(root), "--expected-commit", "0" * 40]), 1)
            self.assertEqual((root / "original").read_bytes(), b"retain original failure")
            self.assertEqual(list(root.iterdir()), [root / "original"])

    def test_caught_unknown_proof_returns_nonzero_and_retains_original_failure(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            subject = self.subject(root)
            identity = {"commit": "a" * 40, "tree": "b" * 40, "tracked_files": 1, "manifest_sha256": "c" * 64}
            q.put(root / "REGISTRATION.json", {"source": identity, "protocol_sha256": "d" * 64}, new=True)
            q.put(root / "SUBJECTS.json", {"protocol_sha256": "d" * 64,
                "arms": {arm: subject if arm == subject["label"] else {} for arm in q.ARMS}}, new=True)
            incomplete = {"ok": False, "complete": False, "status": "unknown"}
            with patch.object(q, "snapshot", return_value=(identity, {})), \
                 patch("hepta.hia_safe_core.validate_safe_core_artifact", return_value=incomplete):
                args = ["prove", "--directory", str(root), "--expected-commit", "a" * 40, "--arm", subject["label"]]
                self.assertEqual(q.main(args), 1)
                original = (root / (subject["label"] + ".independent-proof.json")).read_bytes()
                failure = json.loads(original)
                self.assertEqual(failure["status"], "FAIL")
                self.assertEqual(failure["report"], incomplete)
                self.assertEqual(q.main(args), 1)
                self.assertEqual((root / (subject["label"] + ".independent-proof.json")).read_bytes(), original)

    def test_actual_four_current_direct_images_match_all_u8_inputs(self):
        code = r'''
import ctypes,json,pathlib,re,sys,tempfile
sys.path.insert(0,sys.argv[1])
from hepta.hia_program import verify_program
from hepta.hia_program_native import emit_program_machine,compile_program_machine
from hepta.clang_capture import run_bounded
from tools.qualify_hia_direct_scalar_abi import BASELINE_HIA_ARMS,INPUTS,document,disassembly_argv
with tempfile.TemporaryDirectory() as temporary:
    root=pathlib.Path(temporary)
    for index,arm in enumerate(BASELINE_HIA_ARMS):
        core=INPUTS/('hia_add_canonical.core.hepta' if index==0 else 'hia_mul_canonical.core.hepta')
        checked=verify_program(document(core.read_bytes()))
        plan=document((INPUTS/(arm+'.plan.json')).read_bytes()) if index>=2 else None
        image=emit_program_machine(checked,machine_plan=plan)
        output=root/(arm+'.so')
        compile_program_machine(image,program=checked,output=output,kind='shared',linker='ld',machine_plan=plan,timeout_seconds=60)
        function=ctypes.CDLL(str(output)).affine
        function.argtypes=[ctypes.c_uint8];function.restype=ctypes.c_uint8
        for x in range(256):
            if function(x)!=(3*x+1)&255: raise ValueError('actual ABI semantics differ')
        listing=run_bounded(disassembly_argv('objdump',output),timeout=60)
        if listing.returncode!=0: raise ValueError('bounded entry disassembly failed')
        labels=re.findall(r'^[0-9a-f]+ <([^>]+)>:',listing.stdout,re.M)
        if labels!=['affine']: raise ValueError('entry display contains missing or unrelated code')
        if index==0:
            full=run_bounded(['objdump','-d',str(output)],timeout=60)
            full_labels=re.findall(r'^[0-9a-f]+ <([^>]+)>:',full.stdout,re.M)
            if full.returncode!=0 or 'affine' not in full_labels or len(full_labels)<=1:
                raise ValueError('full-library positive control lacks unrelated code')
print(json.dumps({'arms':4,'actual_calls':1024,'entry_disassembly_checks':4,
                  'full_disassembly_positive_control':True,'timing_comparison_performed':False}))
'''
        from hepta.clang_capture import run_bounded
        result = run_bounded([sys.executable, "-I", "-B", "-c", code, str(q.ROOT)], timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"arms": 4, "actual_calls": 1024, "entry_disassembly_checks": 4,
            "full_disassembly_positive_control": True, "timing_comparison_performed": False})


    def abi_measurements(self):
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=q.ABI_FIELDS, lineterminator="\n")
        writer.writeheader()
        for variant in range(6):
            for high in q.ABI_HIGH_WORDS:
                for x in range(256):
                    expected = (3 * x + 1) & 255
                    writer.writerow({"variant": variant, "high_word": high, "input": x,
                        "typed_result": expected, "rax": expected | ((1 << 40) if variant >= 4 else 0),
                        **q.ABI_REGISTERS, "rsp": 4096, "expected_rsp": 4096, "rflags": 2,
                        "mxcsr_before": 8064, "mxcsr_after": 8064, "x87_cw_before": 895, "x87_cw_after": 895})
        return output.getvalue().encode()

    def test_abi_common_u8_contract_does_not_require_cpp_rust_high_bits_zero(self):
        result = q.parse_abi_observations(self.abi_measurements())
        self.assertEqual(result["raw_register_calls"], 6144)
        self.assertTrue(result["hia_full_rax_normalized"])
        self.assertFalse(result["cpp_rust_return_high_bits_required_zero"])
        self.assertEqual(result["observed_nonzero_return_high_bits"][q.ARMS[4]], 1024)
        self.assertEqual(result["observed_nonzero_return_high_bits"][q.ARMS[5]], 1024)

    def test_abi_missing_duplicate_high_bits_register_stack_and_flags_fail_closed(self):
        original = list(csv.DictReader(io.StringIO(self.abi_measurements().decode())))
        cases = [original[:-1], [*original[:-1], original[0]]]
        for field, value in [("rax", 257), ("typed_result", 2), ("rsp", 4104), ("expected_rsp", 4112),
                             ("rflags", 1026), ("mxcsr_after", 8128), ("x87_cw_after", 894),
                             ("variant", 6), ("high_word", 512), ("input", 256), ("rax", 1 << 64),
                             ("input", "00"), *((name, 0) for name in q.ABI_REGISTERS)]:
            changed = list(original)
            changed[0] = dict(original[0])
            changed[0][field] = str(value)
            cases.append(changed)
        changed = list(original); changed[-1] = dict(original[-1]); changed[-1]["rax"] = "0"; cases.append(changed)
        for rows in cases:
            output = io.StringIO()
            writer = csv.DictWriter(output, fieldnames=q.ABI_FIELDS, lineterminator="\n")
            writer.writeheader(); writer.writerows(rows)
            with self.subTest(first=rows[0]), self.assertRaises(ValueError):
                q.parse_abi_observations(output.getvalue().encode())

    def test_new_v8_core_has_separate_identity_and_exact_finite_body_projection(self):
        from hepta.hia_program import verify_program
        from hepta.hia_program_runtime import execute_program
        original = verify_program(q.document((q.INPUTS / "hia_mul_canonical.core.hepta").read_bytes()))
        leaf = verify_program(q.document((q.INPUTS / "hia_mul_native_leaf.core.hepta").read_bytes()))
        self.assertNotEqual(original.sha256, leaf.sha256)
        self.assertEqual(original.as_dict()["functions"], leaf.as_dict()["functions"])
        self.assertEqual(leaf.as_dict()["exports"], ["affine"])
        self.assertEqual(leaf.as_dict()["schema"], "hepta.hia.program.v8")
        plan = q.document((q.INPUTS / "hia_mul_native_leaf.plan.json").read_bytes())
        self.assertEqual(plan["core_sha256"], leaf.sha256)
        self.assertEqual(plan["schema"], "hepta.hia.scalar-leaf-plan.v1")
        self.assertEqual(plan["value_registers"], {"x": "r8", "factor": "r9", "product": "rdx", "one": "r8", "answer": "r9"})
        for x in range(256):
            expected = (3 * x + 1) & 255
            for program in (original, leaf):
                observed = execute_program(program, "affine", [x])
                self.assertEqual(observed["program_sha256"], program.sha256)
                self.assertEqual(observed["status"], "returned")
                self.assertEqual(observed["values"], [expected])
                self.assertEqual(observed["result"], expected)
                self.assertEqual(observed["steps"], 6)
                self.assertTrue(all(value == 0 for value in observed["resources"].values()))

    def test_native_leaf_proof_requires_its_exact_layout_and_profile(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary); subject = self.subject(root, native=True)
            report = self.proof(root, subject)
            q.check_subject(root, subject)
            q.check_proof_report(report, subject, root, "queries")
            for value in ("hia.safe-core.pure-u8-selfhost-scalar.elf.x86_64.v1", None):
                changed = deepcopy(report); changed["subject"]["artifact_layout"] = value
                with self.assertRaises(ValueError):
                    q.check_proof_report(changed, subject, root, "queries")
            changed = deepcopy(report); changed["profile"] = "different-proof-domain"
            with self.assertRaises(ValueError):
                q.check_proof_report(changed, subject, root, "queries")

    def test_native_leaf_cannot_admit_missing_failed_or_modified_cold_inputs(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            with self.assertRaisesRegex(ValueError, "own completed cold"):
                q.admit_registered_cold(root, {})
            (root / "compiler.bin").write_bytes(b"synthetic negative control; not a compiler")
            for cold in ({}, {"status": "COLD_SELFHOST_REPLAY_FAIL"}, {"status": "COLD_SELFHOST_REPLAY_PASS"}):
                q.put(root / "cold.json", cold)
                registration = {"native_leaf_inputs": {"compiler": q.file_pin(root, "compiler.bin"),
                                                       "cold_report": q.file_pin(root, "cold.json")}}
                with self.assertRaisesRegex(ValueError, "completed matching native cold"):
                    q.admit_registered_cold(root, registration)
            (root / "compiler.bin").write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "pinned bytes changed"):
                q.admit_registered_cold(root, registration)

    def test_actual_abi_observer_distinguishes_common_low_u8_and_hia_full_rax(self):
        from hepta.clang_capture import run_bounded
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            observer = root / "observer"
            built = run_bounded(["cc", "-O3", "-std=c11", str(q.INPUTS / "abi_observer.c"),
                                 str(q.INPUTS / "abi_capture.S"), "-ldl", "-o", str(observer)], timeout=60)
            self.assertEqual(built.returncode, 0, built.stderr)
            paths = []
            for name, extra in (("canonical", ""), ("noncanonical", "or $65536,%rax\n")):
                source = root / (name + ".S"); output = root / (name + ".so")
                source.write_text(".text\n.globl affine\n.type affine,@function\naffine:\n"
                                  "lea 1(%rdi,%rdi,2),%eax\nand $255,%rax\n" + extra +
                                  "ret\n.size affine,.-affine\n.section .note.GNU-stack,\"\",@progbits\n")
                compiled = run_bounded(["cc", "-shared", "-nostdlib", str(source), "-o", str(output)], timeout=60)
                self.assertEqual(compiled.returncode, 0, compiled.stderr); paths.append(str(output))
            positive = run_bounded([str(observer), *([paths[0]] * 4), paths[1], paths[1]], timeout=60)
            self.assertEqual(positive.returncode, 0, positive.stderr)
            observation = q.parse_abi_observations(positive.raw_stdout)
            self.assertEqual(observation["observed_nonzero_return_high_bits"][q.ARMS[4]], 1024)
            negative = run_bounded([str(observer), *([paths[0]] * 3), paths[1], paths[1], paths[1]], timeout=60)
            self.assertEqual(negative.returncode, 0, negative.stderr)
            with self.assertRaisesRegex(ValueError, "HIA full-RAX"):
                q.parse_abi_observations(negative.raw_stdout)

    def test_predeclared_leaf_never_relabels_the_historical_v4_plan(self):
        protocol, _ = q.protocol()
        self.assertEqual(q.ARMS[:3], q.BASELINE_HIA_ARMS[:3])
        self.assertEqual(q.ARMS[3], "hia_mul_native_leaf")
        self.assertEqual(protocol["native_leaf"]["predecessor_arm"], "hia_mul_explicit_v4")
        self.assertEqual(protocol["native_leaf"]["slot"], 3)
        self.assertEqual(protocol["native_leaf"]["mandatory_builder_proof_obligations"], 5)
        self.assertEqual(protocol["independent_post_measurement_proof_obligations"], 20)
        for module in ("hepta.hia_scalar_leaf", "hepta.hia_scalar_leaf_native",
                       "hepta.hia_scalar_leaf_native_shared", "hepta.hia_compiler_leaf_producer"):
            self.assertIn(module, q.FORBIDDEN)


if __name__ == "__main__":
    unittest.main()

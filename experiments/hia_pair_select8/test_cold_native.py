"""Admission and framing controls. No native execution or success qualification."""
from copy import deepcopy
from pathlib import Path
from subprocess import CompletedProcess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
import cold_native as n


class PairNativeControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.table = n.literals((n.ROOT / n.MODEL).read_bytes())
        cls.src = (n.ROOT / n.ENCODER).read_bytes()

    def test_report_digest_duplicate_and_alias_refused_before_execution(self):
        with TemporaryDirectory() as temp, patch.object(n, "execute") as execute:
            path = Path(temp) / "report.json"
            data = b'{"checks": false, "checks": true}'
            path.write_bytes(data)
            link = Path(temp) / "link.json"
            link.symlink_to(path.name)
            with self.assertRaisesRegex(ValueError, "pin differs"):
                n._capture(path, "0" * 64)
            with self.assertRaisesRegex(ValueError, "duplicate"):
                n._capture(path, n.digest(data))
            with self.assertRaises((ValueError, OSError)):
                n._capture(link, n.digest(data))
            execute.assert_not_called()

    def test_deadline_cleanup_and_moved_reports_refused(self):
        path = Path("/sample.cold/qualification.json")
        owner = dict(qualification_seconds=180, cleanup_seconds=3, status="OWNED_PROCESS_COMPLETED",
                     timed_out=False, exit_observed_before_deadline=True, returncode=0,
                     cleanup=dict(complete=True, observed_echild=True))
        doc = dict(nested_report=str(path), process_owner=owner, qualification_wall_limit_seconds=180,
                   cleanup_wall_limit_seconds=3)
        n._outer(doc, path)
        with self.assertRaises(ValueError):
            n._outer(doc, Path("/other.cold/qualification.json"))
        for key, value in (("qualification_seconds", 181), ("cleanup_seconds", 4),
                           ("status", "QUALIFICATION_TIMEOUT"), ("timed_out", True),
                           ("exit_observed_before_deadline", False), ("returncode", 1), ("returncode", False),
                           ("cleanup", dict(complete=True, observed_echild=False))):
            with self.subTest(key), self.assertRaises(ValueError):
                n._outer(dict(doc, process_owner={**owner, key: value}), path)

    def test_unnamed_boolean_count_is_insufficient(self):
        with self.assertRaisesRegex(ValueError, "check inventory"):
            n._checks({str(i): True for i in range(5157)})

    def test_phase_inventory(self):
        pairs = [(f, l) for f in n.QUALIFICATION_FAMILIES for l in ("original", "modified")]
        doc = dict(fresh_seed_and_generation_chain_sequential=True,
                   independent_references_completed_before_B0=True, native_child_processes_reused=False,
                   phase_completed_only_after_verified_archive=True,
                   phase_inventory=[f + "-" + l for f, l in pairs],
                   phases=[dict(schema="hepta.hia.selfhost-phase-process.v1", family=f, compiler_label=l,
                                returncode=0, raw_artifacts=dict(every_original_byte_verified_before_retirement=True))
                           for f, l in pairs])
        self.assertEqual(len(n._inventory(doc)), 38)
        for update in (dict(returncode=False), dict(returncode=1), doc["phases"][1],
                       dict(raw_artifacts=dict(every_original_byte_verified_before_retirement=False))):
            other = deepcopy(doc)
            other["phases"][0].update(update)
            with self.subTest(update), self.assertRaises(ValueError):
                n._inventory(other)
        with self.assertRaises(ValueError):
            n._inventory(dict(doc, phases=doc["phases"][:-1]))

    def test_genealogy_refusals(self):
        evidence = Path("/sample.cold/qualification.evidence")
        outer = dict(generation_sha256=[n.COMPILER_SHA] * 3, modified_generation_sha256=[n.M1_SHA, n.M2_SHA, n.M2_SHA])
        doc = dict(generations=[], modified_generations=[])
        for field, prefix, source, first, values in (
                ("generations", "B", n.COMPILER_SOURCE_SHA, n.SEED_SHA, outer["generation_sha256"]),
                ("modified_generations", "M", n.MODIFIED_SOURCE_SHA, n.COMPILER_SHA, outer["modified_generation_sha256"])):
            for i, value in enumerate(values):
                name = prefix + str(i + 1)
                doc[field].append(dict(case=name, status="returned", input_sha256=source, source_unchanged=True,
                    image_sha256=first if i == 0 else values[i - 1], produced_bytes=628108, produced_sha256=value,
                    produced_image=str(evidence / (name + ".image.bin"))))
        self.assertEqual(list(n._genealogy(doc, outer, evidence)), ["B1", "B2", "B3", "M1", "M2", "M3"])
        for field in doc:
            for i, key, value in ((0, "case", "B2"), (1, "image_sha256", "x"), (2, "input_sha256", "y"),
                                  (2, "produced_image", "/external.bin"), (2, "source_unchanged", False),
                                  (1, "produced_sha256", n.M1_SHA)):
                other = deepcopy(doc)
                other[field][i][key] = value
                with self.subTest(field=field, key=key), self.assertRaises(ValueError):
                    n._genealogy(other, outer, evidence)
        with self.assertRaises(ValueError):
            n._genealogy(doc, dict(outer, modified_generation_sha256=[n.M2_SHA] * 3), evidence)

    def test_linked_proof_refusals(self):
        # Exercise proof consumption with a controlled link and verifier response.
        from types import SimpleNamespace
        core = SimpleNamespace(sha256="original", input_sha256="input")
        text = self.table[0, 0]
        subject = dict(core_sha256=core.sha256, entry_symbol="calculate", object_sha256=n.digest(b"obj"),
                       final_image_sha256=n.digest(b"final"))
        previous = dict(subject=subject, body=text.hex())
        proof = dict(profile=n.PAIR8_ARTIFACT_PROFILE, status="smt_validated", complete=True, ok=True,
                     validation_mode="independent_supplied_bytes", checker=dict(producer_reemission_used=False),
                     source_identity="checker", image_binding="binding", solver="solver",
                     subject=dict(subject, input_sha256="input", foreign_buffer_exports=[], artifact_layout=n.PAIR8_LAYOUT),
                     obligations=[dict(name=k, result=v, query_sha256="query") for k, v in n.ARTIFACT_OBLIGATIONS])
        with TemporaryDirectory() as temp, patch.object(n, "_link") as link, \
                patch.object(n, "bind_pair8_artifact") as bind, patch.object(n, "validate_safe_core_artifact") as validate:
            directory = Path(temp)
            (directory / "pair.o").write_bytes(b"obj")
            linked = directory / "final.so"
            linked.write_bytes(b"final")
            link.return_value = b"obj", linked, b"final", "linker"
            bind.return_value = dict(text=text, binding="binding")
            validate.return_value = proof
            args = directory, core, "calculate", text, previous, "checker"
            n._prove(*args)
            for key, altered in (("subject", dict(proof["subject"], final_image_sha256="wrong")),
                                 ("checker", dict(producer_reemission_used=True)),
                                 ("obligations", proof["obligations"][:-1]), ("complete", False),
                                 ("image_binding", "wrong"), ("source_identity", "other")):
                validate.return_value = {**proof, key: altered}
                with self.subTest(key=key), self.assertRaisesRegex(ValueError, "final-image proof"):
                    n._prove(*args)

    def test_pins_fail_before_exec(self):
        observer = n.reference_image()
        n._pin(observer, n.OBSERVER_SHA, 1107, "observer")
        n._pin(self.src, n.PINS[n.ENCODER], 3061, "source")
        with patch.object(n, "execute") as execute:
            with self.assertRaisesRegex(ValueError, "B3"):
                n._build(None, bytes(628108), observer, self.src, 0)
            with self.assertRaisesRegex(ValueError, "encoder ELF"):
                n._encode(None, bytes(2291), b"\0\0", self.table)
            for image, pin in ((self.src, n.PINS[n.ENCODER]), (observer, n.OBSERVER_SHA)):
                for raw in (image[:-1], image + b"x", bytearray(image),
                            image[:-1] + bytes([image[-1] ^ 1])):
                    with self.assertRaises(ValueError):
                        n._pin(raw, pin, len(image), "identity")
            execute.assert_not_called()

    def test_output_extent_source_tail_and_elf_are_independent_gates(self):
        header = b"HIAOBR02" + n.struct.pack("<QQ", 2291, 0)
        raw = header + self.src + bytes(2291) + b"\xa5" * (n.LIMIT - 2291) + bytes(n.LIMIT)
        for offset, message in ((0, "observer"), (24, "observer"), (8, "extent"),
                                (24 + len(self.src) + 2291, "extent"), (24 + len(self.src), "encoder ELF")):
            frame = bytearray(raw)
            frame[offset] ^= 1
            with self.subTest(offset), self.assertRaisesRegex(ValueError, message):
                n._checked_image(CompletedProcess([], 0, bytes(frame), b""), self.src)

    def test_wrong_literal_or_nonempty_refusal(self):
        # Inject a response into a stub transport. No substituted ELF is run.
        with patch.object(n, "_pin"), patch.object(n, "execute") as execute:
            for request, rc, out, err in ((b"\x02\0", 0, self.table[3, 0], b""),
                                          (b"\x02\0", 0, self.table[2, 0], b"unexpected"),
                                          (b"\x02\0", 2, b"", b""),
                                          (b"\xff\xff", 2, b"nonempty", b""),
                                          (b"\xff\xff", 0, b"", b""),
                                          (b"\xff\xff", 2, b"", b"unexpected")):
                execute.return_value = CompletedProcess([], rc, out, err)
                with self.subTest(request), self.assertRaises(ValueError):
                    n._encode(None, None, request, self.table)
            execute.reset_mock()
            for data in (b"\xff\x03", bytearray(2), b"x" * 10):
                with self.assertRaises(ValueError):
                    n._encode(None, None, data, self.table)
            execute.assert_not_called()


if __name__ == "__main__":
    unittest.main()

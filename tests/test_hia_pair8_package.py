"""Operator-only supplied Pair8 packaging, proof replay and publication controls."""
from contextlib import redirect_stderr, redirect_stdout
from hashlib import sha256
from importlib.util import find_spec
import io
import json
import os
from pathlib import Path
import platform
import shutil
import tempfile
import unittest
from unittest.mock import patch

from hepta import cli, hia_pair8 as producer, hia_pair8_package as package
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_producer_scope_state import COMPILER_PRODUCER
from tools import hia_core_reference


ROOT = Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "benchmarks/hia_checked_plan/minimum.hepta").read_text()
BASE = SOURCE.replace("compare.lt(x,y)", "compare.gt(y,x)")
AVAILABLE = (platform.system() == "Linux" and platform.machine() == "x86_64"
             and shutil.which("ld") and find_spec("z3"))


def digest(raw):
    return sha256(raw).hexdigest()


def invoke(*args, reference=False, code=0):
    command = hia_core_reference.main if reference else cli.hia_main
    argv = ([] if reference else ["--bootstrap"]) + list(map(str, args))
    stdout = io.StringIO()
    with redirect_stdout(stdout), patch.dict(os.environ, {"PATH": "/nonexistent"}):
        actual = command(argv)
    if actual != code:
        raise AssertionError((code, actual, stdout.getvalue()[:256]))
    return json.loads(stdout.getvalue())


class EntryTests(unittest.TestCase):
    def test_no_ordinary_agent_action_or_native_bypass(self):
        self.assertTrue(set(package.PACKAGE_ACTIONS).isdisjoint(cli.HIA_AGENT_ACTIONS))
        for name in package.PACKAGE_ACTIONS:
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                cli.hia_main([name])
        args = ["--bootstrap", "recheck-pair8-package", "input", "--expected-sha256", "0"*64]
        with patch.dict(os.environ, {"HEPTA_HIA_CLI_MANIFEST": "selected"}), \
                patch("hepta.hia_cli_native.installed_cli") as selected, \
                patch.object(package, "recheck_pair8_package") as review:
            selected.return_value.run.return_value = 2
            self.assertEqual(cli.hia_main(args), 2)
            selected.assert_called_once_with("selected")
            review.assert_not_called()
        for options in ([], ["--expected", "0"*64], ["--expected-sha256", "0"*64, "--execute"]):
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                cli.hia_main(args[:3] + options)


@unittest.skipUnless(AVAILABLE, "Linux x86-64, GNU ld and Z3 required")
class PackageTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.work = Path(work.name)
        self.base, self.after, self.obj, self.image, self.output = (self.work / name for name in
            ("before.hepta", "after.hepta", "subject.o", "subject.so", "package.json"))
        self.base.write_text(BASE)
        self.after.write_text(SOURCE)
        for p in (self.base, self.after):
            p.chmod(0o600)
        built = producer.build_pair8(assemble_program(SOURCE))
        self.write(self.obj, built.object_bytes)
        self.write(self.image, built.final_bytes)
        self.options = ["package-pair8", self.base, "--candidate", self.after, "--route", "agent-assembly",
                        "--image", self.image, "--object", self.obj, "-o", self.output]

    def write(self, path, data):
        path.write_bytes(data)
        path.chmod(0o600)

    def test_assembly_and_worker_core_roundtrip_without_linker_or_producer(self):
        with patch.object(producer, "build_pair8", side_effect=AssertionError("producer reemission")):
            packed = invoke(*self.options)
            payload = self.output.read_bytes()
            self.assertEqual(digest(payload), packed["package_sha256"])
            self.assertEqual(packed["publication"], {"bytes": len(payload), "sha256": digest(payload)})
            self.assertEqual(self.output.stat().st_mode & 0o777, 0o400)
            for key in ("artifact_executed", "loaded_bytes_bound", "producer_reemission_used", "deployment_authority"):
                self.assertIs(packed["claims"][key], False)
            self.assertIs(packed["execution_authority"], False)
            self.assertNotIn(str(self.work).encode(), payload)
            self.assertNotIn(b'"library_path"', payload)
            output = self.work / "second.json"
            old = self.work / "build.json"
            self.write(old, json.dumps({"native": {"object_bytes_hex": self.obj.read_bytes().hex()},
                                        "claims": {"deployment_authority": True}}).encode())
            self.write(self.base, assemble_program(BASE).canonical_bytes)
            self.write(self.after, assemble_program(SOURCE).canonical_bytes)
            alternate = invoke(*self.options[:5], "standalone-hia", "--image", self.image, "--object-from", old,
                               "-o", output, reference=True)
            self.assertEqual(packed, alternate)
            self.assertEqual(payload, output.read_bytes())
            for reference in (True, False):
                reviewed = invoke("recheck-pair8-package", output, "--expected-sha256", digest(payload),
                                  reference=reference)
                self.assertEqual(reviewed, {k: v for k, v in packed.items() if k != "publication"})

    def test_all_twelve_literal_requests_and_user_export(self):
        for r, relation in enumerate(("eq", "ne", "lt", "le", "gt", "ge")):
            for d in (0, 1):
                with self.subTest(relation=relation, direction=d):
                    text = SOURCE.replace("calculate", "choose_u32").replace("compare.lt", "compare."+relation)
                    if d:
                        text = text.replace("select(lt,x,y)", "select(lt,y,x)")
                    core = assemble_program(text)
                    actual = producer.build_pair8(core)
                    payload, receipt = package.package_pair8(core, core, actual.object_bytes, actual.final_bytes)
                    self.assertEqual(receipt["request"], [r, d])
                    self.assertEqual(receipt["entry_symbol"], "choose_u32")
                    self.assertEqual(receipt["machine_queries"], 5)
                    self.assertEqual(package.recheck_pair8_package(payload, expected_sha256=digest(payload)), receipt)

    def test_wrong_pin_and_rehashed_forgery(self):
        invoke(*self.options)
        raw = self.output.read_bytes()
        for data, pin in ((raw, "0"*64), (bytearray(raw), digest(raw)), (raw+b"\n", digest(raw+b"\n")),
                          (b'{"profile":"other",'+raw[1:], digest(b'{"profile":"other",'+raw[1:]))):
            with self.assertRaises(ValueError):
                package.recheck_pair8_package(data, expected_sha256=pin)
        for choice in ("counterexample", "same_result_wrong_instruction", "extra", "proof", "authority", "result"):
            doc = json.loads(raw)
            if choice in ("counterexample", "same_result_wrong_instruction"):
                replacement = "gt" if choice == "counterexample" else "le"
                other = producer.build_pair8(assemble_program(SOURCE.replace("compare.lt", "compare."+replacement)))
                for k, data in (("object", other.object_bytes), ("image", other.final_bytes)):
                    doc["subjects"][k] = data.hex()
                    doc["subject_sha256"][k] = digest(data)
            elif choice == "authority":
                doc["claims"]["artifact_executed"] = 0
            elif choice == "proof":
                row = doc["proof"]["machine_queries"][-1]
                row["smt2"] = "(assert false)"
                row["query_sha256"] = digest(row["smt2"].encode())
            elif choice == "result":
                doc["proof"]["core_queries"][0]["result"] = "sat"
            else:
                doc["path"] = "untrusted"
            bad = package._wire(doc)
            with self.subTest(choice=choice), self.assertRaises(ValueError):
                package.recheck_pair8_package(bad, expected_sha256=digest(bad))

    def test_closed_inputs_and_no_replace(self):
        self.write(self.output, b"prior")
        invoke(*self.options, code=2)
        self.assertEqual(self.output.read_bytes(), b"prior")
        self.output.unlink()
        alias = self.work / "linked.o"
        alias.symlink_to(self.obj)
        invoke(*self.options[:-3], alias, "-o", self.output, code=2)
        malformed = self.work / "ambiguous.json"
        self.write(malformed, b'{"native":{},"native":{}}')
        invoke(*self.options[:-4], "--object-from", malformed, "-o", self.output, reference=True, code=2)
        invoke(*self.options, "--timeout-ms", "0", code=2)
        self.assertFalse(self.output.exists())

    def test_no_ambient_execution_or_emission_scopes(self):
        with patch.dict(os.environ, {"HEPTA_HIA_ARTIFACT_PUBLICATION_MANIFEST": "/unused"}):
            invoke(*self.options, code=2)
        token = COMPILER_PRODUCER.set(object())
        try:
            invoke(*self.options, reference=True, code=2)
        finally:
            COMPILER_PRODUCER.reset(token)
        self.assertFalse(self.output.exists())

    def test_post_publication_drift_withdraws_only_original_link(self):
        from hepta import artifact_publication
        original = artifact_publication.publish_verified

        def drift(stage, target, payload):
            receipt = original(stage, target, payload)
            self.write(self.base, b"changed")
            return receipt

        with patch.object(artifact_publication, "publish_verified", side_effect=drift):
            invoke(*self.options, code=2)
        self.assertFalse(self.output.exists())
        self.write(self.base, BASE.encode())

        def replace(stage, target, payload):
            receipt = original(stage, target, payload)
            target.unlink()
            self.write(target, b"new owner")
            return receipt

        with patch.object(artifact_publication, "publish_verified", side_effect=replace):
            invoke(*self.options, code=2)
        self.assertEqual(self.output.read_bytes(), b"new owner")


if __name__ == "__main__":
    unittest.main()

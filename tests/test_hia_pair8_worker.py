"""A true one-shot Worker upload and explicit Pair8 review, with no MCP authority changes."""
from hashlib import sha256
from importlib.util import find_spec
import io
import json
from pathlib import Path
import platform
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from hepta import hia_pair8, hia_pair8_package, hia_pair8_worker as review
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_agent_store import digest, wire

ROOT = Path(__file__).resolve().parents[1]
AVAILABLE = (platform.system() == "Linux" and platform.machine() == "x86_64"
             and shutil.which("ld") and find_spec("z3"))


@unittest.skipUnless(AVAILABLE, "Linux x86-64, GNU ld and Z3 required")
class WorkerReview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.work = Path(temp.name).resolve()
        cls.root, cls.inputs = cls.work/"state", cls.work/"inputs"
        cls.inputs.mkdir()
        cls.command = [sys.executable, "-B", "-E", "-s", "-m", "hepta.hia_agent_worker"]
        cls.env = dict(PATH="/nonexistent", LC_ALL="C.UTF-8", HOME=str(cls.work), TMPDIR=str(cls.work))
        cls.installation = json.loads(cls.invoke(["--installation-manifest"]).stdout)
        cls.pins = ["--state-root", str(cls.root), "--artifact-root", str(cls.inputs), "--request-json-stdin"]
        for name, value in cls.installation.items():
            cls.pins += ["--expected-"+name.replace("_", "-"), value]
        discover = cls.ordinary("hia_describe", dict(section="manifest"))
        manifest = cls.ordinary("hia_read", dict(catalog_sha256=cls.installation["catalog_sha256"],
                                 artifact=discover["manifest"], max_bytes=65536))
        cls.profile = json.loads(manifest["content"])["profiles"]["artifact"]
        source = (ROOT/"benchmarks/hia_checked_plan/minimum.hepta").read_text()
        candidate = assemble_program(source)
        base = assemble_program(source.replace("compare.lt(x,y)", "compare.gt(y,x)"))
        built = hia_pair8.build_pair8(candidate)
        cls.payload, cls.expected = hia_pair8_package.package_pair8(base, candidate,
            built.object_bytes, built.final_bytes)
        cls.key = "worker-pair8/issued"
        cls.ref = cls.upload(cls.payload, cls.key)
        cls.request = review.request_bytes(cls.installation, cls.profile, cls.ref, cls.key)
        cls.args = cls.options(cls.ref["sha256"])

    @classmethod
    def invoke(cls, args, data=b"", *, env=None):
        return subprocess.run([*cls.command, *args], input=data, capture_output=True, cwd=ROOT,
                              env=cls.env if env is None else env, timeout=60)

    @classmethod
    def ordinary(cls, tool, arguments):
        request = dict(schema="hia-agent-worker-request-v1", tool=tool, arguments=arguments, profile_sha256="f"*64,
                       catalog_sha256=cls.installation["catalog_sha256"])
        request["request_sha256"] = digest(request)
        result = cls.invoke(cls.pins, wire(request)+b"\n")
        if result.returncode or result.stderr:
            raise AssertionError((tool, result.returncode, result.stderr[:128]))
        report = json.loads(result.stdout)
        if (report["schema"] != "hia-agent-worker-report-v1" or report["response"]["status"] != "completed"
                or report["request_sha256"] != request["request_sha256"]):
            raise AssertionError(tool)
        return report["response"]["result"]

    @classmethod
    def upload(cls, data, key):
        record = cls.ordinary("hia_artifact", dict(catalog_sha256=cls.installation["catalog_sha256"],
            source=dict(kind="utf8", text=data.decode()), artifact_profile=cls.profile, request_key=key))
        ref = record["artifact"]
        if (record["execution_authority_granted"] is not False or record["content_admitted_as_program"] is not False
                or ref["sha256"] != sha256(data).hexdigest()):
            raise AssertionError("unexpected upload authority")
        return ref

    @classmethod
    def options(cls, pin):
        return ["--pair8-package-review-profile", review.PROFILE, *cls.pins, "--expected-package-sha256", pin]

    def checked(self, data, args=None, *, code=0, env=None):
        result = self.invoke(self.args if args is None else args, data, env=env)
        self.assertEqual(result.returncode, code)
        self.assertEqual(result.stderr, b"")
        report = json.loads(result.stdout)
        self.assertEqual(report["schema"], review.REPORT)
        self.assertIs(report["execution_authority"], False)
        self.assertIs(report["deployment_authority"], False)
        self.assertIs(report["release_qualified"], False)
        self.assertNotIn(str(self.work).encode(), result.stdout)
        self.assertEqual(report["status"], "verified" if code == 0 else "rejected")
        return report

    def test_verified_by_worker_after_ordinary_upload(self):
        def records():
            db = sqlite3.connect((self.root/"state.sqlite3").as_uri()+"?mode=ro", uri=True)
            try:
                return tuple(db.iterdump())
            finally:
                db.close()

        before = records()
        observed = self.checked(self.request)
        self.assertEqual(observed["installation"], self.installation)
        self.assertEqual(observed["request_sha256"], json.loads(self.request)["request_sha256"])
        self.assertEqual(observed["artifact"], self.ref)
        self.assertEqual(observed["review"], self.expected)
        self.assertEqual(observed, self.checked(self.request))
        self.assertEqual(records(), before)

    def test_other_valid_pair_and_rehashed_proof_rejected(self):
        source = (ROOT/"benchmarks/hia_checked_plan/minimum.hepta").read_text()
        candidate = assemble_program(source.replace("compare.lt(x,y)", "compare.ge(x,y)"))
        base = assemble_program(source.replace("compare.lt(x,y)", "compare.le(y,x)"))
        built = hia_pair8.build_pair8(candidate)
        valid, expected = hia_pair8_package.package_pair8(base, candidate, built.object_bytes, built.final_bytes)
        self.assertNotEqual(expected["request"], self.expected["request"])
        key = "worker-pair8/other"
        ref = self.upload(valid, key)
        data = review.request_bytes(self.installation, self.profile, ref, key)
        self.assertEqual(self.checked(data, self.options(ref["sha256"]))["review"], expected)
        doc = json.loads(valid)
        doc["proof"]["machine_queries"][-1]["result"] = "sat"
        key = "worker-pair8/changed"
        ref = self.upload(wire(doc)+b"\n", key)
        data = review.request_bytes(self.installation, self.profile, ref, key)
        refusal = self.checked(data, self.options(ref["sha256"]), code=2)
        self.assertEqual(refusal["code"], "E_HIA_PAIR8_PACKAGE")
        self.assertEqual(refusal["reason"], "fresh checked package differs")
        self.assertEqual(refusal["request_sha256"], json.loads(data)["request_sha256"])
        self.assertEqual(refusal["package_sha256"], ref["sha256"])
        self.assertNotIn("review", refusal)

    def test_explicit_mode_and_no_ambient_selection(self):
        self.assertNotEqual(self.invoke(self.pins, self.request).returncode, 0)
        for extra in (["--native-helpers-manifest", "/inert"], ["--installation-manifest"],
                      ["--artifact-root", str(self.inputs)], ["--execute"], ["--request-json-stdin"],
                      ["--pair8-package-review-profile", review.PROFILE]):
            with self.subTest(flag=extra[0]):
                result = self.invoke(self.args+extra, self.request)
                self.assertEqual(result.returncode, 2)
                self.assertNotIn(b'"status":"verified"', result.stdout)
        for key in ("HEPTA_HIA_AGENT_DATA_MANIFEST", "HEPTA_HIA_WORKER_REPORT_MANIFEST",
                    "HIA_TRANSPORT_ARGUMENTS_SHA256"):
            report = self.checked(self.request, code=2, env=dict(self.env, **{key:"/inert"}))
            self.assertNotIn("review", report)
            self.assertNotIn("artifact", report)

    def test_refuse_stale_pins_and_misdirected_originals(self):
        for name in ("worker", "backend", "catalog", "package"):
            args = list(self.args)
            args[args.index("--expected-"+name+"-sha256")+1] = "0"*64
            self.checked(self.request, args, code=2)
        other = self.work/"other"
        other.mkdir()
        for name in ("--state-root", "--artifact-root"):
            args = list(self.args)
            args[args.index(name)+1] = str(other)
            self.checked(self.request, args, code=2)
        self.assertFalse(list(other.iterdir()))
        for ref, key in ((dict(self.ref, id="a-"+"a"*32), self.key),
                         (dict(self.ref, uri="hia://artifacts/"+"a"*32), self.key),
                         (self.ref, self.key+"-missing")):
            report = self.checked(review.request_bytes(self.installation, self.profile, ref, key), code=2)
            self.assertEqual(report["code"], "E_HIA_PAIR8_WORKER_REVIEW")

    def test_excess_authority_and_noncanonical_request(self):
        value = json.loads(self.request)
        value["execute"] = True
        value.pop("request_sha256")
        value["request_sha256"] = digest(value)
        for bad in (wire(value)+b"\n", self.request+b"\n", self.request+b" "*review.MAX_REQUEST,
                    b'{"schema":"one","schema":"two"}', self.request.replace(b'"artifact"', b'"path"')):
            self.checked(bad, code=2)

    def test_no_result_after_change_during_validation(self):
        from types import SimpleNamespace
        args = SimpleNamespace(state_root=self.root, artifact_root=self.inputs,
             pair8_package_review_profile=review.PROFILE, request_json_stdin=True,
             expected_package_sha256=self.ref["sha256"], **{"expected_"+k:v for k,v in self.installation.items()})
        original = review._snapshot(self.root, json.loads(self.request))
        with patch.object(review, "_snapshot", side_effect=[original, (*original[:-1], "replaced")]), \
                self.assertRaises(ValueError):
            review._review(args, io.BytesIO(self.request))
        with patch.object(review, "installation_manifest", side_effect=[self.installation, {}]), \
                self.assertRaises(ValueError):
            review._review(args, io.BytesIO(self.request))


if __name__ == "__main__":
    unittest.main()

"""Contract, ownership, publication and evidence tests. No generated code is loaded."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import f0_contract as c
import worker


def read(name):
    return json.loads((HERE / name).read_bytes())


class PublicCompiler(unittest.TestCase):
    def test_envelope(self):
        from hepta.hia_agent_store import wire
        pin = read("worker-report.json")["manifest_sha256"]
        expected = c.describe(pin)
        self.assertEqual(expected, read("describe.json"))
        request = expected["request"]
        self.assertEqual(c.admit(wire(request), pin), request)
        changes = [("tool", "hia_emit"), ("tool", "hia_adopt"), ("schema", "hia-agent-worker-request-v1"),
                   ("catalog_sha256", "0"*64), ("profile_sha256", "0"*64), ("output", "other.o"),
                   ("arguments.source_sha256", "0"*64), ("arguments.canonical_core_sha256", "0"*64),
                   ("arguments.entry", "f32"), ("arguments.foreign_buffer_exports", ["f0"]),
                   ("arguments.output_kind", "shared"), ("arguments.module", "selfhost_exec"),
                   ("arguments.target", "aarch64-linux"), ("arguments.execute", True)]
        for field, value in changes:
            with self.subTest(field=field, value=value):
                msg = deepcopy(request)
                msg.pop("request_sha256")
                inside, _, key = field.rpartition(".")
                (msg[inside] if inside else msg)[key] = value
                msg["request_sha256"] = c.digest(wire(msg))
                with self.assertRaises(ValueError):
                    c.admit(wire(msg), pin)
        for bad in (b"", b"x"*4097, b'{"tool":"hia_emit_public_f0",' + wire(request)[1:],
                    b"{}", wire(dict(request, request_sha256="0"*64))):
            with self.assertRaises(ValueError):
                c.admit(bad, pin)

    def test_publication(self):
        from hepta.artifact_publication import PublicationRejected
        with TemporaryDirectory() as tmp:
            stage, out = Path(tmp) / "stage", Path(tmp) / "public.o"
            data = b"publication fixture"
            stage.write_bytes(data)
            with self.assertRaises(PublicationRejected):
                worker.publish(stage, out, b"wrong", lambda: None)
            self.assertFalse(out.exists())
            out.write_bytes(b"existing")
            with self.assertRaises(PublicationRejected):
                worker.publish(stage, out, data, lambda: None)
            self.assertEqual(out.read_bytes(), b"existing")
            out.unlink()
            out.symlink_to(stage)
            with self.assertRaises(PublicationRejected):
                worker.publish(stage, out, data, lambda: None)
            self.assertTrue(out.is_symlink())
            out.unlink()

            def changed():
                if out.exists():
                    raise ValueError("fixture changed after link")

            with self.assertRaises(ValueError):
                worker.publish(stage, out, data, changed)
            self.assertFalse(out.exists())
            self.assertEqual(stage.stat().st_nlink, 1)
            receipt = worker.publish(stage, out, data, lambda: None)
            self.assertFalse(stage.exists())
            self.assertEqual(out.stat().st_nlink, 1)
            self.assertEqual(out.read_bytes(), data)
            self.assertEqual(receipt, {"sha256": c.digest(data), "bytes": len(data)})

    def test_ownership(self):
        cleanup = {"complete": True, "observed_echild": True, "leader_reaped": True,
                   "errors": [], "deadline_exceeded": False, "remaining_direct_children": []}
        good = {"cleanup": cleanup, "status": "OWNED_PROCESS_COMPLETED", "returncode": 0,
                "supervisor_returncode": 0, "cleanup_seconds": 3, "qualification_seconds": 45,
                "event_overflow": False, "timed_out": False, "exit_observed_before_deadline": True}
        worker.check_owner(good)
        for key in ("complete", "observed_echild", "leader_reaped", "deadline_exceeded"):
            with self.assertRaises(ValueError):
                worker.check_owner(dict(good, cleanup=dict(cleanup, **{key: not cleanup[key]})))
        for key in ("event_overflow", "timed_out", "exit_observed_before_deadline"):
            with self.assertRaises(ValueError):
                worker.check_owner(dict(good, **{key: not good[key]}))

    def test_product(self):
        original = Path(OPTIONS.object).read_bytes()
        flat = original[64:64 + 628108]
        c.object_evidence(original, flat)
        for index in (0, 24, 64, 141, 142, 628171, -1):
            changed = bytearray(original)
            changed[index] ^= 1
            with self.assertRaises(ValueError):
                c.object_evidence(bytes(changed), flat)

    def test_report(self):
        original, q = read("worker-report.json"), read("qualification.json")
        self.assertEqual(q["worker_response_sha256"], c.digest((HERE / "worker-report.json").read_bytes()))
        self.assertEqual(q["worker_response"], original)
        self.assertEqual(q["driver_sha256"], c.digest((HERE / "qualify.py").read_bytes()))
        self.assertEqual(q["status"], "PASS")
        self.assertEqual(original["publication"], {"bytes": 628688, "sha256": c.OBJECT})
        self.assertEqual(original["worker_target_invocations"], 0)
        self.assertFalse(original["execution_authority"])
        self.assertEqual(original["inventory"]["exports"], ["f0"])
        self.assertEqual(original["native_intake"], {"core_admission_identity": 1,
                         "json_canonical_identity": 1, "json_decode_identity": 3})
        proof = q["qualification"]
        self.assertEqual(len(proof["links"]), 3)
        self.assertEqual(len(proof["f0_calls"]), 6)
        self.assertEqual([x["produced_sha256"] for x in proof["f0_calls"][:4]],
                         [c.OBJECT] * 3 + [c.FLAT])
        self.assertEqual([x["returncode"] for x in proof["standalone_processes"]], [0, 0, 2, 2, 0, 0, 0])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--checkout", type=Path, required=True)
    parser.add_argument("--object", type=Path, required=True)
    OPTIONS = parser.parse_args()
    c.checkout(OPTIONS.checkout)
    sys.path.insert(0, str(OPTIONS.checkout))
    unittest.main(argv=[sys.argv[0], "-v"])

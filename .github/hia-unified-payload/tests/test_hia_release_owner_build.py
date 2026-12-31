"""Protocol and refusal controls for the release-owner byte carrier.

These controls do not construct or qualify a release. The one six-byte native
fixture returns zero without touching the inputs; the ordinary pack validator
must reject that result. Actual HIA construction requires the separate complete
current-source installation path.
"""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

from tools.build_hia_installed_worker_entry import _check_pack_output
from tools.build_hia_release_owner import PACK_MAGIC, SOURCE_ROLES, assemble

ROOT = Path(__file__).resolve().parents[1]
RELEASE_CHILD = ROOT / "tools/hia_release_owner_pack_child.py"
WORKER_CHILD = ROOT / "tools/hia_worker_install_owner_pack_child.py"
CAPACITY = 2 << 20
ZERO_RESULT = b"\xb8\x00\x00\x00\x00\xc3"


def packet(magic=PACK_MAGIC, parts=(b"p", b"d", b"s")):
    return magic + struct.pack("<3Q", *map(len, parts)) + b"".join(parts)


class ReleaseOwnerPackProtocolTests(unittest.TestCase):
    def invoke(self, source, *, child=RELEASE_CHILD, schema="hepta.hia.release-owner-pack-request.v1",
               capacity=CAPACITY):
        with tempfile.TemporaryDirectory(prefix="hia-release-pack-protocol-") as temporary:
            folder = Path(temporary).resolve()
            image, input_path = folder / "image.bin", folder / "input.bin"
            image.write_bytes(ZERO_RESULT)
            input_path.write_bytes(source)
            def reference(path):
                raw = path.read_bytes()
                return {"path": str(path), "bytes": len(raw), "sha256": sha256(raw).hexdigest()}
            request = {
                "schema": schema, "image": reference(image), "input": reference(input_path),
                "output": str(folder / "output.bin"), "workspace": str(folder / "workspace.bin"),
                "capacity": capacity, "workspace_bytes": 4096,
            }
            raw = (json.dumps(request, sort_keys=True, allow_nan=False) + "\n").encode()
            request_path = folder / "REQUEST.json"
            request_path.write_bytes(raw)
            result = subprocess.run(
                [sys.executable, "-I", "-B", str(child), str(request_path), sha256(raw).hexdigest()],
                cwd=folder, env={"PATH": "", "LANG": "C", "LC_ALL": "C"},
                capture_output=True, timeout=20)
            self.assertEqual(image.read_bytes(), ZERO_RESULT)
            self.assertEqual(input_path.read_bytes(), source)
            self.assertEqual(request_path.read_bytes(), raw)
            output = folder / "output.bin"
            workspace = folder / "workspace.bin"
            return result, output.read_bytes() if output.exists() else None, (
                workspace.read_bytes() if workspace.exists() else None)

    def assert_refused(self, source, **options):
        result, output, workspace = self.invoke(source, **options)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, b"")
        self.assertIn(b"ValueError:", result.stderr)
        self.assertIsNone(output)
        self.assertIsNone(workspace)

    def test_release_and_worker_protocols_remain_disjoint(self):
        self.assert_refused(packet(b"HIAWIPK1"))
        self.assert_refused(packet(), child=WORKER_CHILD,
                            schema="hepta.hia.worker-install-owner-pack-request.v1")

    def test_closed_schema_and_original_output_capacity_precede_native_mapping(self):
        for schema in ("hepta.hia.worker-install-owner-pack-request.v1", "", None):
            with self.subTest(schema=schema):
                self.assert_refused(packet(), schema=schema)
        for capacity in (True, CAPACITY - 1, CAPACITY + 1, float(CAPACITY)):
            with self.subTest(capacity=capacity):
                self.assert_refused(packet(), capacity=capacity)

    def test_complete_three_part_extents_are_required_before_native_mapping(self):
        cases = (
            b"", packet()[:31], packet()[:-1], packet() + b"!",
            PACK_MAGIC + struct.pack("<3Q", 0, 1, 2) + b"pds",
            PACK_MAGIC + struct.pack("<3Q", (1 << 20) + 1, 1, 1) + b"pds",
            PACK_MAGIC + struct.pack("<3Q", 1, (1 << 64) - 1, 1) + b"pds",
        )
        for index, source in enumerate(cases):
            with self.subTest(case=index):
                self.assert_refused(source)

    def test_zero_result_native_fixture_retains_full_output_and_is_not_a_product(self):
        source = packet()
        result, output, workspace = self.invoke(source)
        self.assertEqual((result.returncode, result.stderr), (0, b""))
        receipt = json.loads(result.stdout)
        self.assertEqual(receipt["core_u32"], 0)
        self.assertIs(receipt["source_unchanged"], True)
        self.assertEqual(receipt["forbidden_compiler_modules_loaded"], [])
        self.assertEqual(receipt["transport"],
                         "fixed-HIAOWPK1; original per-part-1MiB/total-2MiB")
        self.assertEqual(output, b"\xa5" * CAPACITY)
        self.assertEqual(workspace, bytes(4096))
        with self.assertRaises(ValueError):
            _check_pack_output(receipt, output, artifact=ZERO_RESULT,
                               source=source, capacity=CAPACITY)

    def test_assembly_refuses_incomplete_sources_before_any_capture_or_child(self):
        for sources in ({}, {role:b"x" for role in SOURCE_ROLES[:-1]},
                        {role:b"" for role in SOURCE_ROLES},
                        {role:b"x" * ((1 << 20) + 1) for role in SOURCE_ROLES}):
            with self.subTest(keys=tuple(sources)):
                with self.assertRaisesRegex(ValueError, "complete bounded"):
                    assemble(None, None, sources, None)


if __name__ == "__main__":
    unittest.main()

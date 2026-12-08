"""Portable-publication controls; these fixtures do not execute native products."""
from __future__ import annotations

import copy
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest

from tools import project_hia_native_delivery as projection


class DeliveryFixture:
    def __init__(self, root):
        self.root = root
        self.source = root / "repository"
        self.derivation = root / "derivation"
        self.delivery = root / "original-delivery"
        for path in (self.source, self.derivation, self.delivery):
            path.mkdir()
        self.bootstrap = {
            "schema": "hepta.hia.native-bootstrap-distribution.v1", "target": "linux-x86_64",
            "construction": {"reports": {}, "whole_cold_qualified": False,
                "whole_native_delivery_qualified": False, "retained_integer": 0},
            "current_root_derivation": {"whole_cold_qualification_claimed": False,
                "source_path": "examples/hia_bootstrap/cold_qualification_driver.hepta"},
            "current_owner_root_derivation": {"authoring_inputs": {}, "whole_cold_qualification_claimed": False},
            "executables": {},
        }
        source_names = (
            "tools/generate_hia_cold_replay_owner.py", "tools/hia_cold_owner_source_root.py",
            "tools/hia_cold_replay_owner_syscalls.S", "tools/generate_hia_cold_qualification_driver.py",
        )
        for name in source_names:
            path = self.source / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(("fixture source " + name + "\n").encode())
            path.chmod(0o644)
        for argv in (["init", "-q"], ["add", "--", *source_names],
                     ["-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid", "commit", "-qm", "fixed fixture"]):
            subprocess.run(["/usr/bin/git", *argv], cwd=self.source, check=True, capture_output=True)
        self.identity = projection.identity(self.source)
        self.bootstrap["source"] = {"repository": "TrillionniumFoundation/Hepta", "commit": self.identity["head"], "tree": self.identity["tree"]}
        for name, relative in (("construction", "build/qualification.json"),
                               ("preparation", "preparation/report.json"), ("preseed", "preseed/report.json")):
            self.bootstrap["construction"]["reports"][name] = self.reference(self.derivation, relative)
        for name in source_names[:3]:
            self.bootstrap["current_owner_root_derivation"]["authoring_inputs"][name] = self.reference(self.source, name)
        for section, key, relative in (
            ("current_owner_root_derivation", "native_packer", "preseed/products/cold_replay_owner_packer-v1.tool"),
            ("current_owner_root_derivation", "reference_capsule", "preseed/products/current-process-owner-capsule.bin"),
            ("current_root_derivation", "native_packer", "preseed/products/cold_qualification_driver_packer-v1.tool"),
        ):
            self.bootstrap[section][key] = self.reference(self.derivation, relative)
        self.bootstrap["current_root_derivation"]["independent_reference_author"] = self.reference(self.source, source_names[-1])
        self.frontend = {"schema": "hepta.hia.native-distribution-frontend.v1", "target": "linux-x86_64",
            "bootstrap": {"executables": {}, "manifest": {}}, "executables": {},
            "whole_cold_qualified": False, "whole_native_distribution_qualified": False,
            "construction": {"additional_trust_roots": 0, "native_packer_and_binder_executed": True},
            "entry_binding": {"sha256": [], "table_offset": 832}}
        self.original = {}
        for name in projection.MEMBERS:
            if name not in (projection.BOOTSTRAP, projection.FRONTEND):
                self.original[name] = ("non-executable unit-test fixture: " + name + "\n").encode()
        for name in projection.ROOT_NAMES:
            row = {"path": "bin/" + name,
                   **projection.pin(self.original["native/bootstrap/linux-x86_64/bin/" + name])}
            self.bootstrap["executables"][name] = row
            self.frontend["bootstrap"]["executables"][name] = projection.content_pin(row)
        for name in projection.PRODUCT_NAMES:
            self.frontend["executables"][name] = {"path": "bin/" + name, "mode": 0o500,
                **projection.pin(self.original["native/frontend/linux-x86_64/bin/" + name])}
        self.frontend["source_manifest"] = {"path": "sources.hiasxm",
            **projection.pin(self.original["native/frontend/linux-x86_64/sources.hiasxm"])}
        self.manifest_path = root / "original-delivery-manifest.json"
        self.output = root / "projection"
        self.flush()

    def reference(self, base, name):
        path = base / name
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(("fixture evidence " + name + "\n").encode())
        return {"path": str(path), **projection.pin(path.read_bytes())}

    def flush(self):
        self.original[projection.BOOTSTRAP] = projection.encoded(self.bootstrap)
        self.frontend["bootstrap"]["manifest"] = projection.pin(self.original[projection.BOOTSTRAP])
        self.original[projection.FRONTEND] = projection.encoded(self.frontend)
        self.write_members()

    def write_members(self):
        rows = {}
        for name, raw in self.original.items():
            path = self.delivery / name
            path.parent.mkdir(parents=True, exist_ok=True)
            if path.exists():
                path.chmod(0o600)
            path.write_bytes(raw)
            mode = 0o500 if "/bin/" in name else 0o400
            path.chmod(mode)
            rows[name] = {**projection.pin(raw), "mode": mode, "git_mode": "100755" if "/bin/" in name else "100644",
                          "git_blob": sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}
        self.manifest = {"schema": "hepta.hia.native-source-derivation-delivery.v1", "source": self.identity,
            "passed": True, "source_derivation_only": True, "whole_cold_qualified": False,
            "whole_native_delivery_qualified": False, "historical_qualification_reused": False,
            "production_authority_changed": False, "files": rows}
        self.manifest_path.write_bytes(projection.encoded(self.manifest))

    def run(self):
        return projection.project(self.source, self.derivation, self.delivery, self.manifest_path,
                                  sha256(self.manifest_path.read_bytes()).hexdigest(), self.output)

    def public(self):
        return tuple((self.output / "delivery" / name).read_bytes() for name in (projection.BOOTSTRAP, projection.FRONTEND))


class NativeDeliveryProjectionTests(unittest.TestCase):
    def test_complete_roundtrip_and_all_eleven_product_bytes_modes(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture = DeliveryFixture(Path(directory))
            report = fixture.run()
            self.assertEqual(len(report["references"]), 10)
            self.assertEqual([row["root"] for row in report["references"]].count("repository"), 4)
            self.assertEqual([row["root"] for row in report["references"]].count("derivation"), 6)
            public = fixture.public()
            self.assertEqual(projection.restore_documents(*public, {"repository": fixture.source, "derivation": fixture.derivation}),
                             (fixture.original[projection.BOOTSTRAP], fixture.original[projection.FRONTEND]))
            self.assertEqual(json.loads(public[1])["bootstrap"]["manifest"], projection.pin(public[0]))
            for name in projection.MEMBERS:
                path = fixture.output / "delivery" / name
                self.assertEqual(stat.S_IMODE(path.stat().st_mode), fixture.manifest["files"][name]["mode"])
                if name not in (projection.BOOTSTRAP, projection.FRONTEND):
                    self.assertEqual(path.read_bytes(), fixture.original[name])
            for raw in public:
                self.assertNotIn(str(fixture.root).encode(), raw)
                self.assertFalse(projection.absolute_locations(json.loads(raw)))
            b, f = map(json.loads, public)
            self.assertIs(b["construction"]["whole_cold_qualified"], False)
            self.assertIs(type(b["construction"]["retained_integer"]), int)
            self.assertIs(f["construction"]["native_packer_and_binder_executed"], True)
            self.assertIs(f["whole_native_distribution_qualified"], False)
            self.assertIs(report["qualification_transferred"], False)

    def test_unknown_absolute_path_type_missing_and_conflicting_references_refuse(self):
        mutations = (
            lambda d: d.update(unregistered="/private/unknown-reference"),
            lambda d: d.update(unregistered=[{"path": "C:\\private\\unknown-reference"}]),
            lambda d: d.update(unregistered={"path": "relative/unknown-reference"}),
            lambda d: d["current_root_derivation"]["native_packer"].update(path=7),
            lambda d: d["current_root_derivation"]["native_packer"].update(path="relative-without-declared-root"),
            lambda d: d["current_root_derivation"].pop("native_packer"),
            lambda d: d["current_root_derivation"]["native_packer"].update(
                path=d["current_owner_root_derivation"]["native_packer"]["path"]),
            lambda d: d["current_root_derivation"]["native_packer"].update(bytes=True),
        )
        for index, mutate in enumerate(mutations):
            with self.subTest(index=index), tempfile.TemporaryDirectory() as directory:
                fixture = DeliveryFixture(Path(directory))
                mutate(fixture.bootstrap)
                fixture.flush()
                with self.assertRaises((ValueError, KeyError)):
                    fixture.run()
                self.assertFalse(fixture.output.exists())

    def test_unbound_bytes_modes_and_redirected_evidence_refuse(self):
        for name in ("repository-bytes", "derivation-bytes", "product-bytes", "product-mode", "evidence-symlink"):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as directory:
                fixture = DeliveryFixture(Path(directory))
                if name == "repository-bytes":
                    path = fixture.source / "tools/generate_hia_cold_replay_owner.py"
                    path.write_bytes(path.read_bytes() + b"drift")
                elif name == "derivation-bytes":
                    (fixture.derivation / "preseed/report.json").write_bytes(b"drift")
                elif name == "evidence-symlink":
                    path = fixture.derivation / "preseed/report.json"
                    path.rename(path.with_name("original-report.json"))
                    path.symlink_to(path.with_name("original-report.json"))
                else:
                    path = fixture.delivery / "native/frontend/linux-x86_64/sources.hiasxm"
                    path.chmod(0o600)
                    if name == "product-bytes":
                        path.write_bytes(b"drift")
                        path.chmod(0o400)
                with self.assertRaises(ValueError):
                    fixture.run()
                self.assertFalse(fixture.output.exists())

    def test_frontend_pin_duplicate_json_and_expanded_inventory_refuse(self):
        for name in ("frontend-pin", "duplicate-json", "extra-member", "missing-member", "extra-symlink-directory", "extra-fifo", "extra-directory"):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as directory:
                fixture = DeliveryFixture(Path(directory))
                if name == "frontend-pin":
                    fixture.frontend["bootstrap"]["manifest"]["sha256"] = "0" * 64
                    fixture.original[projection.FRONTEND] = projection.encoded(fixture.frontend)
                    fixture.write_members()
                elif name == "duplicate-json":
                    raw = fixture.original[projection.BOOTSTRAP]
                    fixture.original[projection.BOOTSTRAP] = raw.replace(b'{\n', b'{\n  "schema": "duplicate",\n', 1)
                    fixture.frontend["bootstrap"]["manifest"] = projection.pin(fixture.original[projection.BOOTSTRAP])
                    fixture.original[projection.FRONTEND] = projection.encoded(fixture.frontend)
                    fixture.write_members()
                elif name == "extra-member":
                    (fixture.delivery / "unregistered").write_bytes(b"extra")
                elif name == "extra-symlink-directory":
                    (fixture.delivery / "unregistered").symlink_to(fixture.source, target_is_directory=True)
                elif name == "extra-fifo":
                    os.mkfifo(fixture.delivery / "unregistered")
                elif name == "extra-directory":
                    (fixture.delivery / "unregistered").mkdir()
                else:
                    (fixture.delivery / "native/frontend/linux-x86_64/sources.hiasxm").unlink()
                with self.assertRaises(ValueError):
                    fixture.run()
                self.assertFalse(fixture.output.exists())

    def test_projection_inverse_rejects_unknown_mapping_type_flags_and_new_fields(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture = DeliveryFixture(Path(directory))
            fixture.run()
            braw, fraw = fixture.public()
            mutations = (
                lambda d: d[projection.PROJECTION]["references"].reverse(),
                lambda d: d[projection.PROJECTION]["references"][1].update(root="repository"),
                lambda d: d[projection.PROJECTION]["references"][0].update(path="../outside"),
                lambda d: d[projection.PROJECTION].update(qualification_transferred=0),
                lambda d: d[projection.PROJECTION].update(extra=False),
                lambda d: d["construction"].update(whole_cold_qualified=0),
                lambda d: d["construction"].update(whole_cold_qualified=True),
            )
            for index, mutate in enumerate(mutations):
                with self.subTest(index=index):
                    document = json.loads(braw)
                    mutate(document)
                    altered = projection.encoded(document)
                    f = json.loads(fraw)
                    f["bootstrap"]["manifest"] = projection.pin(altered)
                    f[projection.PROJECTION]["projected_bootstrap_manifest"] = projection.pin(altered)
                    with self.assertRaises(ValueError):
                        projection.restore_documents(altered, projection.encoded(f),
                            {"repository": fixture.source, "derivation": fixture.derivation})

    def test_wrong_original_manifest_pin_and_existing_output_refuse(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture = DeliveryFixture(Path(directory))
            with self.assertRaises(ValueError):
                projection.project(fixture.source, fixture.derivation, fixture.delivery, fixture.manifest_path,
                                   "0" * 64, fixture.output)
            self.assertFalse(fixture.output.exists())
            fixture.output.mkdir()
            with self.assertRaises(ValueError):
                fixture.run()
            self.assertEqual(list(fixture.output.iterdir()), [])

    def test_capture_real_fifo_swap_is_nonblocking_and_refused(self):
        script = r'''
import os, sys
from pathlib import Path
from tools import project_hia_native_delivery as p
target = Path(sys.argv[1])
original_open = os.open
def replace_before_open(path, flags, *args, **kwargs):
    if Path(path) == target:
        target.unlink()
        os.mkfifo(target)
    return original_open(path, flags, *args, **kwargs)
p.os.open = replace_before_open
try:
    p.Capture().read(target, maximum=16)
except ValueError:
    print('actual FIFO replacement refused')
else:
    raise AssertionError('FIFO replacement admitted')
'''
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "input"
            path.write_bytes(b"original")
            result = subprocess.run([sys.executable, "-B", "-c", script, str(path)],
                cwd=Path(__file__).resolve().parents[1], capture_output=True, timeout=3)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, b"actual FIFO replacement refused\n")
            self.assertTrue(stat.S_ISFIFO(path.lstat().st_mode))

    def test_capture_real_growth_respects_read_bound_before_identity_refusal(self):
        script = r'''
import os, resource, sys
from pathlib import Path
from tools import project_hia_native_delivery as p
target = Path(sys.argv[1])
original_fdopen = os.fdopen
def grow_before_read(fd, *args, **kwargs):
    writer = os.open(target, os.O_WRONLY)
    try:
        os.ftruncate(writer, 256 * 1024 * 1024)
    finally:
        os.close(writer)
    return original_fdopen(fd, *args, **kwargs)
resource.setrlimit(resource.RLIMIT_AS, (128 * 1024 * 1024, 128 * 1024 * 1024))
p.os.fdopen = grow_before_read
try:
    p.Capture().read(target, maximum=16)
except ValueError:
    print('actual growth read bounded and refused')
else:
    raise AssertionError('grown input admitted')
'''
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "input"
            path.write_bytes(b"original")
            result = subprocess.run([sys.executable, "-B", "-c", script, str(path)],
                cwd=Path(__file__).resolve().parents[1], capture_output=True, timeout=3)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, b"actual growth read bounded and refused\n")
            self.assertEqual(path.stat().st_size, 256 * 1024 * 1024)


if __name__ == "__main__":
    unittest.main()

"""Release-gate admission controls; these fixtures execute no native code."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from tools import qualify_hia_machine_encoding_release as gate


class MachineEncodingReleaseSourceTests(unittest.TestCase):
    def test_package_has_exact_independently_parsed_members(self):
        from tests.test_hia_release_install import reference_unpack
        files = {"profile.json": b"{}\n", "machine-encoding.image.bin": b"image fixture"}
        self.assertEqual(reference_unpack(gate.package(files)),
                         {name.encode(): (0o400, raw) for name, raw in files.items()})
        for bad in ({}, {"../profile.json": b"x"}, {"profile.json": "x"}, {"a/b": b"x"}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                gate.package(bad)

    def test_encoder_package_author_reproduces_and_reader_checks_all_bytes(self):
        from tools.generate_hia_encoder_package import generate
        from tools.hia_encoder_package import SOURCE, validate_members, verify_payload
        self.assertEqual((gate.ROOT / SOURCE).read_bytes(), generate())
        a = {"profile.json": b"{}"}
        b = dict(a, **{"manifest.json": b"[]", "machine-encoding.image.bin": bytes(range(11))})
        validate_members((a, b))
        for fields in (a, b):
            raw = gate.package(fields)
            verify_payload(raw, fields)
            for i in range(len(raw)):
                with self.subTest(pos=i), self.assertRaises(ValueError):
                    verify_payload(raw[:i] + bytes([raw[i] ^ 1]) + raw[i+1:], fields)
                with self.subTest(length=i), self.assertRaises(ValueError):
                    verify_payload(raw[:i], fields)
            with self.assertRaises(ValueError):
                verify_payload(raw + b"\0", fields)
        validate_members(({"profile.json": bytes(1048516)}, b))
        for invalid in [(b, a), (b, b), (a, a), (a, dict(reversed(b.items()))),
                        ({"profile.json": b""}, b), ({"profile.json": bytes(1048517)}, b)]:
            with self.assertRaises(ValueError):
                validate_members(invalid)

    def test_profile_inputs_and_strict_pins(self):
        from tools.hia_encoder_package import profiles
        x, y = bytes(range(32)), bytes(range(255, 223, -1))
        a, b = profiles(x.hex(), y.hex())
        self.assertEqual((a[0], b[0]), (b"P" + x, b"Q" + x + y))
        for row, encoder in ((a, None), (b, y.hex())):
            self.assertEqual(row[1], gate.wire(dict(schema=gate.PROFILE,
                                                    source_manifest_sha256=x.hex(), encoder=encoder)))
        for bad in (None, b"f"*64, y.hex().upper(), "f"*63, "0"*65, " "*64, "g"*64):
            for pair in ((bad, y.hex()), (x.hex(), bad)):
                with self.subTest(pin=bad), self.assertRaises(ValueError):
                    list(profiles(*pair))

    def test_encoder_writer_scope_and_receipts(self):
        from tools.hia_encoder_package import WRITER, SCHEMA, SOURCE
        from tools.hia_encoder_release_pair import check_writer
        files = {"package-0.hiapack": "A", "package-1.hiapack": "B", "encoder/manifest.json": "ed"*32}
        pins = [gate.digest(gate.wire(dict(schema=gate.PROFILE, source_manifest_sha256="02"*32, encoder=e)))
                for e in (None, "ed"*32)]
        proof = dict(schema=SCHEMA, host_pack_fallback=False, executable_sha256=WRITER,
                     source_sha256=gate.digest((gate.ROOT / SOURCE).read_bytes()),
                     source_builder_manifest_sha256="builder", commands=9,
                     profiles=pins, host_profile_fallback=False,
                     source_envelope_commands=2, packages=["A", "B"])
        chosen = dict(native_package_writer=proof, source_manifest_sha256="02"*32)
        check_writer({}, chosen, "builder", files)
        for first, second in ((chosen, chosen), (chosen, {}), ({}, {})):
            with self.assertRaises(ValueError):
                check_writer(first, second, "builder", files)
        for key, value in (("schema", ""), ("commands", 9.0), ("commands", 7),
                           ("host_profile_fallback", 0), ("profiles", pins[::-1]),
                           ("source_envelope_commands", 3), ("executable_sha256", "other"),
                           ("source_sha256", "other"), ("source_builder_manifest_sha256", "other"),
                           ("host_pack_fallback", 0), ("packages", ["B", "A"])):
            with self.subTest(key=key), self.assertRaises(ValueError):
                check_writer({}, dict(chosen, native_package_writer={**proof, key: value}), "builder", files)

    def test_incomplete_cold_fails_before_creating_release_root(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            compiler, cold, output = root / "compiler", root / "cold", root / "new-release"
            compiler.write_bytes(b"non-executable admission fixture")
            cold.write_text('{"status":"DEVELOPMENT_ONLY"}')
            with self.assertRaisesRegex(ValueError, "completed matching native cold"):
                gate.qualify(output, compiler, cold)
            self.assertFalse(output.exists())
            with self.assertRaisesRegex(ValueError, "selected together"):
                gate.qualify(output, compiler, cold, source_builder_manifest=root / "missing")
            self.assertFalse(output.exists())

    def test_native_verified_profile_requires_source_pin_and_exact_member_bytes(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            pin = "a" * 64
            files = {"profile.json": gate.wire({"schema": gate.PROFILE,
                     "source_manifest_sha256": pin, "encoder": None})}
            path = root / "profile.json"
            path.write_bytes(files[path.name])
            path.chmod(0o400)
            self.assertEqual(gate.worker_selection(root, files, pin), {})
            with self.assertRaisesRegex(ValueError, "admitted source"):
                gate.worker_selection(root, files, "b" * 64)
            path.chmod(0o600)
            with self.assertRaisesRegex(ValueError, "identity differs"):
                gate.worker_selection(root, files, pin)
            path.chmod(0o400)
            path.unlink()
            outside = root.parent / (root.name + "-outside")
            try:
                outside.write_bytes(files["profile.json"])
                outside.chmod(0o400)
                path.symlink_to(outside)
                with self.assertRaisesRegex(ValueError, "identity differs"):
                    gate.worker_selection(root, files, pin)
            finally:
                outside.unlink(missing_ok=True)

    def test_installed_encoder_selection_uses_only_the_profile_manifest_pin(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            manifest = b"manifest fixture\n"
            pin = "a" * 64
            files = {"profile.json": gate.wire({"schema": gate.PROFILE,
                     "source_manifest_sha256": pin, "encoder": gate.digest(manifest)}),
                     "manifest.json": manifest, "machine-encoding.image.bin": b"image fixture"}
            for name, raw in files.items():
                (root / name).write_bytes(raw)
                (root / name).chmod(0o400)
            self.assertEqual(gate.worker_selection(root, files, pin),
                             {"encoding_manifest": str(root / "manifest.json"),
                              "encoding_manifest_sha256": gate.digest(manifest)})
            changed = dict(files)
            value = json.loads(changed["profile.json"])
            value["encoder"] = "b" * 64
            changed["profile.json"] = gate.wire(value)
            (root / "profile.json").chmod(0o600)
            (root / "profile.json").write_bytes(changed["profile.json"])
            (root / "profile.json").chmod(0o400)
            with self.assertRaisesRegex(ValueError, "pin differs"):
                gate.worker_selection(root, changed, pin)

    def test_borrowed_selection_requires_exact_checkout_before_io(self):
        absent = Path("absent-cold-input")
        with self.assertRaisesRegex(ValueError, "pinned checkout"):
            gate.qualify(absent, absent, absent, include_borrowed=True)

    def test_borrowed_pair_rejects_duplicate_or_mixed_subjects_and_lost_queries(self):
        profiles = ("word", "ranges")
        rows = [{"execution_profile": name, "complete": True, "worker_requests": 27,
                 "fresh_solver_replays": 50, "actual_owned_children": 3,
                 "native_artifact_sha256": digit * 64, "target_buffer_sha256": digit * 64,
                 "installation": {"backend_sha256": digit * 64},
                 "acceptance_profile": {"sha256": digit * 64}}
                for digit, name in zip("12", profiles)]
        gate.check_borrowed_pair(rows, profiles, "3" * 64)
        for pair in (rows[:1], rows[::-1], [rows[0], rows[0]]):
            with self.assertRaises(ValueError):
                gate.check_borrowed_pair(pair, profiles, "3" * 64)
        with self.assertRaises(ValueError):
            gate.check_borrowed_pair(rows, profiles, "2" * 64)
        for field, value in (("complete", False), ("fresh_solver_replays", 49),
                             ("worker_requests", 26), ("actual_owned_children", 2),
                             *((key, rows[0][key]) for key in ("native_artifact_sha256", "target_buffer_sha256",
                                                              "installation", "acceptance_profile"))):
            altered = deepcopy(rows)
            altered[1][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                gate.check_borrowed_pair(altered, profiles, "3" * 64)

    def test_claimed_success_without_process_records_cannot_qualify(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            fixture = {"complete": True, "transport": "worker", "case": "repeated",
                       "actual_owned_children": 3, "retained_query_sets": 9,
                       "repeated_emit_proof_evaluate_adopt_replayed": True,
                       "durable_lease_reopened": True, "released_lease_rejected": "E_HIA_LEASE"}
            (root / "tool-records.json").write_text("[]")
            with self.assertRaisesRegex(ValueError, "invocation accounting incomplete"):
                gate.summarize_case(root, fixture, {})
            for name, value in (("complete", False), ("transport", "direct"),
                                ("durable_lease_reopened", False), ("actual_owned_children", 0)):
                changed = deepcopy(fixture)
                changed[name] = value
                with self.subTest(name=name), self.assertRaisesRegex(ValueError, "qualification incomplete"):
                    gate.summarize_case(root, changed, {})

    def test_release_packer_reloads_streams_and_checks_exact_command_identity(self):
        from tools.hia_encoder_release_build import check_command, digest
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp).resolve()
            stage = base / "frame"
            stage.mkdir()
            stdout, stderr = stage / "stdout.bin", stage / "stderr.bin"
            stdout.write_bytes(b"frame data")
            stderr.write_bytes(b"")
            row = dict(label="frame", operation="standalone", kernel_seals=15, wall_limit_seconds=20,
                       returncode=0, executable_sha256="c" * 64, input_sha256=digest(b"input"),
                       output_sha256=digest(b"frame data"), output_bytes=10)

            def read(item):
                return check_command(base, item, "frame", "c" * 64, b"input")

            self.assertEqual(read(row), b"frame data")
            for key, value in (("label", "../frame"), ("operation", "build"), ("returncode", False),
                               ("kernel_seals", 7), ("wall_limit_seconds", 21), ("output_bytes", 0),
                               ("executable_sha256", "a" * 64), ("input_sha256", "b" * 64),
                               ("output_sha256", digest(b"changed")), ("unexpected", 0)):
                with self.subTest(key=key), self.assertRaises(ValueError):
                    read({**row, key: value})
            for path, original in ((stdout, b"frame data"), (stderr, b"")):
                path.write_bytes(b"modified")
                with self.assertRaises(ValueError):
                    read(row)
                path.write_bytes(original)
            stdout.rename(base / "alias")
            stdout.symlink_to(base / "alias")
            with self.assertRaisesRegex(ValueError, "ordinary file"):
                read(row)

    def test_batch_binds_compiler_to_sealed_builder_and_real_output(self):
        from tools.hia_encoder_release_build import batch, digest
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            directory = root / "native-source-builder"
            directory.mkdir()
            selection = dict(manifest=b"manifest", image=b"image")
            files = {"manifest.json": b"manifest", "execution.elf": b"image",
                     "input.hiapack": b"source", "stdout.hiapack": b"result", "stderr.bin": b""}
            for filename, data in files.items():
                (directory / filename).write_bytes(data)
            receipt = dict(kernel_seals=15, returncode=0, wall_limit_seconds=20, environment={"PATH": ""},
                           argv_operation="build", selected_inputs_unchanged=True, python_child_started=False,
                           no_python_compile_fallback=True, transport="sealed-native-source-cli",
                           compiler_sha256="c" * 64, selected_manifest_sha256=digest(b"manifest"),
                           execution_image_sha256=digest(b"image"), input_bytes=6, input_sha256=digest(b"source"),
                           stdout=dict(bytes=6, sha256=digest(b"result")), stderr=dict(bytes=0, sha256=digest(b"")))

            def check(item):
                raw = gate.wire(item)
                (directory / "receipt.json").write_bytes(raw)
                record = {"source_builder_receipt_sha256": digest(raw)}
                return batch(root, record, selection, "c" * 64, b"source")

            self.assertEqual(check(receipt), (receipt, b"result"))
            for key, value in (("selected_manifest_sha256", "a" * 64), ("compiler_sha256", "b" * 64),
                               ("execution_image_sha256", "d" * 64), ("kernel_seals", None),
                               ("python_child_started", 0), ("selected_inputs_unchanged", False),
                               ("no_python_compile_fallback", False), ("environment", {"PATH": "/bin"})):
                with self.subTest(key=key), self.assertRaises(ValueError):
                    check({**receipt, key: value})
            for name, data in files.items():
                (directory / name).write_bytes(data + b"x")
                with self.subTest(name=name), self.assertRaises(ValueError):
                    check(receipt)
                (directory / name).write_bytes(data)

    def test_paired_qualification_compares_queries_and_checkout(self):
        from tools.hia_encoder_release_pair import check_reports
        stages = [dict(operation=op, sequence=n, release_sha256=release, cases=[
            dict(case=name, complete=True, native_image_sha256="image", report_sha256="independent")
            for name in ("repeated", "depth4")])
            for n, (op, release) in enumerate([("activate", "a"), ("activate", "b"), ("rollback", "a")], 1)]
        stages[1]["borrowed"] = [dict(execution_profile=name, complete=True, durable_lease_reopened=True,
            ordered_query_digest_list_sha256="queries", fresh_solver_replays=50, child_wall_ns=21,
            ordered_worker_stdout_digest_list_sha256="per-run") for name in
            ("borrowed-word-loaded-execution-v1", "borrowed-ranges-loaded-execution-v1")]
        first = dict(schema="hepta.hia.machine-encoding-release-qualification.v2", status="PASS",
                     source_stable=True, same_native_images_after_selection_and_rollback=True,
                     worker_source="current-cold-source-checkout", runtime_mcp_qualified=False,
                     whole_toolchain_native=False, system_default_changed=False,
                     source_checkout={"head": "head"}, worker_calls=180, actual_owned_children=24,
                     borrowed_solver_replays=100, stages=stages, compiler_sha256="compiler",
                     cold_report_sha256="cold", source_manifest_sha256="sources", encoding_manifest_sha256="image")
        second = deepcopy(first)
        second["native_build_readback"] = dict(schema="hepta.hia.encoder-release-readback.v1",
            source_builder_manifest_sha256="builder", tools={"installer": {"commands": 7}, "selector": {"commands": 9}})
        second["stages"][1]["borrowed"][0]["child_wall_ns"] = 22
        check_reports(first, second, "head", "builder")
        for keys, value in [
            (("stages", 1, "borrowed", 0, "ordered_query_digest_list_sha256"), "other"),
            (("stages", 2, "cases", 0, "native_image_sha256"), "other"),
            (("native_build_readback", "tools", "installer", "commands"), 6),
            (("source_checkout", "head"), "other"),
            (("worker_calls",), 126),
            (("whole_toolchain_native",), True),
            (("stages", 2, "release_sha256"), "b"),
            (("stages", 1, "borrowed", 1, "durable_lease_reopened"), False),
        ]:
            candidate = deepcopy(second)
            dst = candidate
            for field in keys[:-1]:
                dst = dst[field]
            dst[keys[-1]] = value
            with self.subTest(keys=keys), self.assertRaises(ValueError):
                check_reports(first, candidate, "head", "builder")


if __name__ == "__main__":
    unittest.main()

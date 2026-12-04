"""Default native frontend controls; complete build/install gates are separate."""
from hashlib import sha256
import ast
import base64
import copy
import csv
import io
import json
from pathlib import Path
import struct
import tempfile
import unittest
import zipfile
from unittest.mock import patch

from tools import build_hia_native_distribution as native
from tools import hia_wheel_backend as backend
from tools import hia_native_sdist as source_distribution
from tests import hia_native_default_source_history as successor

ROOT = Path(__file__).resolve().parents[1]


def minimal_elf():
    body = bytearray(120)
    body[:7] = b"\x7fELF\x02\x01\x01"
    struct.pack_into("<HH", body, 16, 2, 62)
    struct.pack_into("<Q", body, 32, 64)
    struct.pack_into("<HHH", body, 52, 64, 56, 1)
    struct.pack_into("<I", body, 64, 1)
    return bytes(body)


def archive_fixture(root, change=None):
    """Independent ZIP reader fixture, not a source-qualified executable."""
    elf = minimal_elf()
    metadata = {
        native.DIST + "/METADATA": native.METADATA,
        native.DIST + "/WHEEL": native.WHEEL_SET,
        native.DIST + "/native-package.json": (json.dumps({
            "schema": "hepta.hia.native-wheel-set-package.v1",
            "package_sha256": "1" * 64, "package_bytes": 512,
            "member_count": 1, "volumes": 1,
            "original_dispatcher_sha256": "2" * 64,
            "wheel_dispatcher_sha256": sha256(elf).hexdigest(),
        }, separators=(",", ":")) + "\n").encode(),
    }
    files = {native.SCRIPTS + "hia": elf, **metadata}
    if change == "python":
        files[native.SCRIPTS + "legacy.py"] = b"print('forbidden')\n"
    if change == "shell":
        files[native.SCRIPTS + "hia"] = b"#!/bin/sh\ntrue\n"
    if change == "interpreter":
        raw = bytearray(elf)
        struct.pack_into("<I", raw, 64, 3)
        files[native.SCRIPTS + "hia"] = bytes(raw)
    record = io.StringIO(newline="")
    writer = csv.writer(record, lineterminator="\n")
    for name, raw in files.items():
        writer.writerow([name, "sha256=" + base64.urlsafe_b64encode(sha256(raw).digest()).rstrip(b"=").decode(), str(len(raw))])
    writer.writerow([native.DIST + "/RECORD", "", ""])
    files[native.DIST + "/RECORD"] = record.getvalue().encode()
    if change == "record":
        files[native.DIST + "/RECORD"] = files[native.DIST + "/RECORD"].replace(b"sha256=", b"sha257=", 1)
    target = root / native.WHEEL_NAME
    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_STORED) as archive:
        for name, raw in files.items():
            info = zipfile.ZipInfo(name)
            info.create_system = 3
            info.external_attr = (0o100500 if name == native.SCRIPTS + "hia" else 0o100400) << 16
            archive.writestr(info, raw)
    return target


class NativeArchiveReaderControls(unittest.TestCase):
    def test_complete_collection_record_and_actual_member_inventory(self):
        with tempfile.TemporaryDirectory() as temporary:
            wheel = archive_fixture(Path(temporary))
            actual = native.verify_native_wheel(wheel, required_profile="collection")
            self.assertEqual(actual["member_count"], 1)
            self.assertEqual(actual["profile"], "collection")
            self.assertTrue(actual["no_hosted_runtime_files"])
            expected = {"hia": {"bytes": len(minimal_elf()), "sha256": sha256(minimal_elf()).hexdigest(), "mode": 0o500}}
            native.verify_native_wheel(wheel, expected, required_profile="collection")
            expected["hia"]["bytes"] += 1
            with self.assertRaises(ValueError):
                native.verify_native_wheel(wheel, expected, required_profile="collection")

    def test_hosted_files_interpreters_and_wrong_record_are_rejected(self):
        for change in ("python", "shell", "interpreter", "record"):
            with self.subTest(change=change), tempfile.TemporaryDirectory() as temporary:
                with self.assertRaises(ValueError):
                    native.verify_native_wheel(archive_fixture(Path(temporary), change))

    def test_source_report_profile_cannot_be_selected_by_filename(self):
        with tempfile.TemporaryDirectory() as temporary:
            wheel = archive_fixture(Path(temporary))
            with self.assertRaises(ValueError):
                native.verify_native_wheel(wheel, required_profile="legacy")

    def test_readback_rejects_redirected_artifact(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            wheel = archive_fixture(root)
            link = root / "redirect.whl"
            link.symlink_to(wheel)
            with self.assertRaises(ValueError):
                native.verify_native_wheel(link)


class NativeFrontendSourceControls(unittest.TestCase):
    def test_historical_qa_callable_is_explicit_reference(self):
        from tests import hia_distribution_fixture as fixture
        self.assertIs(fixture.ordinary_wheel, fixture.reference_wheel)
        self.assertEqual(fixture.reference_build_settings(),
                         ("--config-settings", "hia.reference-wheel=true"))

    def test_native_dependency_and_editable_hooks_do_not_select_hosted_builders(self):
        for settings in (None, {}, {"hia.reference-wheel": "false"}):
            self.assertEqual(backend.get_requires_for_build_wheel(settings), [])
            self.assertEqual(backend.get_requires_for_build_editable(settings), [])
            self.assertEqual(backend.get_requires_for_build_sdist(settings), [])
            with patch.object(backend, "build_wheel", return_value="actual-native-builder-selected") as selected:
                self.assertEqual(backend.build_editable("directory", settings), "actual-native-builder-selected")
                selected.assert_called_once_with("directory", settings, None)

    def test_metadata_cannot_switch_from_collection_to_legacy(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / native.DIST
            root.mkdir()
            (root / "METADATA").write_bytes(native.METADATA)
            (root / "WHEEL").write_bytes(native.WHEEL_SET)
            native.validate_prepared_metadata(root)
            (root / "WHEEL").write_bytes(native.WHEEL)
            with self.assertRaises(ValueError):
                native.validate_prepared_metadata(root)

    def test_all_changed_sources_have_exact_whole_predecessors(self):
        records = json.loads((ROOT / successor.FIXTURE).read_bytes())
        from tests.hia_reference_profile_history import restore
        for name, record in records["files"].items():
            actual = (ROOT / name).read_bytes()
            previous = successor.predecessor(ROOT, name, actual)
            self.assertEqual(successor.pin(previous), record["original"])
            self.assertEqual(restore(actual, record), previous)
            with self.assertRaises(ValueError):
                successor.predecessor(ROOT, name, actual + b"\n")

    def test_predecessor_refuses_changed_authority_at_terminal_readback(self):
        name = "tools/hia_wheel_backend.py"
        actual = (ROOT / name).read_bytes()
        for changed in (name, successor.SOURCE, successor.FIXTURE, successor.HELPER):
            counts = {}
            def take(path):
                relative = path.relative_to(ROOT).as_posix()
                raw = path.read_bytes()
                counts[relative] = counts.get(relative, 0) + 1
                return raw + b"\n" if relative == changed and counts[relative] > 1 else raw
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                successor.predecessor(ROOT, name, actual, take=take)

    def test_portable_source_cannot_accept_an_unbound_marker(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / source_distribution.MARKER).write_text("{}")
            with self.assertRaises(ValueError):
                with source_distribution.materialized_source(root):
                    self.fail("unbound source archive was materialized")

    def test_portable_source_names_cannot_escape(self):
        for name in ("../outside", "/absolute", "a/../outside", ".git/config", "a\\outside", "a\0bad"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                source_distribution._safe(name)



class NativeFrontendContinuationControls(unittest.TestCase):
    def records(self):
        return json.loads((ROOT / successor.FIXTURE).read_bytes())

    def test_complete_original_authority_is_preserved(self):
        records = self.records()
        previous, transition = successor._continuation(records)
        records["files"][successor.CONTINUATION_PATH] = previous
        raw = (json.dumps(records, indent=2, sort_keys=True) + "\n").encode()
        self.assertEqual(sha256(raw).hexdigest(),
                         "ff8981475efd85f0863a032a491831de689dc1c31237ad241fd4f4051b5c0184")
        self.assertEqual(transition["original"], previous["current"])

    def test_direct_and_continued_relations_restore_actual_git_bytes(self):
        from hashlib import sha1
        from tests.hia_reference_profile_history import restore
        record = self.records()["files"][successor.CONTINUATION_PATH]
        step = record["continuation"]
        actual = (ROOT / successor.CONTINUATION_PATH).read_bytes()
        intermediate = restore(actual, step["transition"])
        original = restore(intermediate, step["previous_record"])
        # The complete Git blobs were read from 507e8e30 and 4db6007.
        for raw, length, git_blob in (
            (intermediate, 5955, "05623596ef288779fe6a8bdacdb1e6d120b501d0"),
            (original, 4661, "48e460f37ee58b6ad591e2950a3a03168cf7618b"),
        ):
            self.assertEqual(len(raw), length)
            self.assertEqual(sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest(), git_blob)
        self.assertEqual(restore(actual, record), original)
        self.assertEqual(successor.predecessor(ROOT, successor.CONTINUATION_PATH, actual), original)

    def test_changed_intermediate_authority_and_splice_are_rejected(self):
        from tests.hia_reference_profile_history import restore
        records = self.records()
        for field in ("schema", "predecessor_commit", "successor_commit"):
            changed = copy.deepcopy(records)
            changed["files"][successor.CONTINUATION_PATH]["continuation"][field] += "x"
            with self.subTest(field=field), self.assertRaises(ValueError):
                successor._continuation(changed)
        changed = copy.deepcopy(records)
        step = changed["files"][successor.CONTINUATION_PATH]["continuation"]
        step["previous_record"]["current"]["sha256"] = "0" * 64
        step["transition"]["original"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "original default source authority"):
            successor._continuation(changed)
        record = records["files"][successor.CONTINUATION_PATH]
        step = copy.deepcopy(record["continuation"])
        step["transition"]["splices"][0]["after"] += "x"
        actual = (ROOT / successor.CONTINUATION_PATH).read_bytes()
        with self.assertRaises(ValueError):
            restore(actual, step["transition"])
        for data in (actual + b"\n", b"x" + actual[1:]):
            with self.subTest(bytes=len(data)), self.assertRaises(ValueError):
                restore(data, record)


class NativeRetainedCallerProjectionControls(unittest.TestCase):
    CASES = {
        "tests/test_hia_agent_installed_resources.py": (
            "tests/hia_installed_resource_history.py",
            "tests/fixtures/hia_installed_resource_successors_v2.json"),
        "tests/test_hia_execution_budget_native.py": (
            "tools/hia_caller_view_source_history.py",
            "tests/fixtures/hia_caller_view_source_history_v2.json",
            "tests/fixtures/hia_caller_view_source_history_v1.json"),
    }

    def test_original_reference_authorities_and_exact_predecessors_are_preserved(self):
        from tests import hia_reference_profile_migration as migration
        for path, digest in (
            (migration.FIXTURE, "f75a5fcd86447f03e9dafad18ef2aaee15f0812990ec12d36b331d5e1869f3eb"),
            (migration.ORIGINAL_FIXTURE, "f614d56db2f1ff703ec0e6517b5950dfa24b71093eea4f89c5d7fd770f4a0a61"),
        ):
            self.assertEqual(sha256((ROOT / path).read_bytes()).hexdigest(), digest)
        records = json.loads((ROOT / migration.FIXTURE).read_bytes())["files"]
        for name in self.CASES:
            raw = (ROOT / name).read_bytes()
            prior = successor.predecessor(ROOT, name, raw)
            self.assertEqual(successor.pin(prior), records[name]["current"])
            reference = migration.reference_source(name, raw)
            self.assertEqual(successor.pin(reference), records[name]["original"])

    def test_every_consumed_physical_dependency_is_reread(self):
        for name, dependencies in self.CASES.items():
            raw = (ROOT / name).read_bytes()
            observed = set()
            def observe(path):
                observed.add(path.relative_to(ROOT).as_posix())
                return path.read_bytes()
            successor.predecessor(ROOT, name, raw, take=observe)
            self.assertTrue({name, successor.SOURCE, successor.FIXTURE,
                             successor.HELPER, *dependencies} <= observed)
            for changed in observed:
                counts = {}
                def take(path):
                    relative = path.relative_to(ROOT).as_posix()
                    value = path.read_bytes()
                    counts[relative] = counts.get(relative, 0) + 1
                    return value + b"\n" if relative == changed and counts[relative] > 1 else value
                with self.subTest(name=name, changed=changed), self.assertRaises(ValueError):
                    successor.predecessor(ROOT, name, raw, take=take)

    def test_unknown_caller_bytes_and_changed_imported_reader_are_refused(self):
        for name, dependencies in self.CASES.items():
            raw = (ROOT / name).read_bytes()
            for damaged in (raw + b"\n", b"!" + raw[1:]):
                def changed_caller(path):
                    return damaged if path.relative_to(ROOT).as_posix() == name else path.read_bytes()
                with self.subTest(name=name, size=len(damaged)), self.assertRaises(ValueError):
                    successor.predecessor(ROOT, name, damaged, take=changed_caller)
            helper = dependencies[0]
            def changed_helper(path):
                value = path.read_bytes()
                return value + b"\n" if path.relative_to(ROOT).as_posix() == helper else value
            with self.subTest(name=name, helper=helper), self.assertRaises(ValueError):
                successor.predecessor(ROOT, name, raw, take=changed_helper)


if __name__ == "__main__":
    unittest.main()

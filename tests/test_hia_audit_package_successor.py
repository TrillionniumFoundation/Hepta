"""Current source packaging retains exact old endpoints and physical capture."""
from contextlib import contextmanager
from copy import deepcopy
import json
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest

from tests import hia_current_caller_input_profile as caller
from tools import hia_audit_package_successor as audit
from tools import hia_borrowed_u64_ndu as retained
from tools import hia_f7_package_successor as f7

ROOT = Path(__file__).resolve().parents[1]


class AuditPackageSuccessorTests(unittest.TestCase):
    def read(self, name):
        return f7.retained_v1_reader(lambda path: (ROOT / path).read_bytes())(name)

    def test_complete_manifest_roundtrip_preserves_the_original_fixed_endpoint(self):
        selected = audit.profile(self.read)
        current = self.read(audit.MANIFEST)
        previous = audit.manifest_predecessor(current, self.read)
        self.assertEqual(audit.pin(previous), {
            "bytes": 210345,
            "sha256": "b85bc40fda3d86441c3dccf417be5d4e2ecb9c4743d49ac91cb8969e74762873",
        })
        self.assertEqual(audit.project(previous, selected["manifest_relation"], reverse=False), current)
        self.assertNotEqual(current, previous)
        self.assertEqual(len(selected["source_renames"]), 3)
        self.assertEqual(set(selected["additional_sdist_support"]), {
            "authoring/README.md", "docs/HIA_DIRECT_AARCH64_REFERENCE.md",
            "tests/fixtures/hia_audit_package_successor_v1.json",
            "tests/fixtures/hia_authoring_source_suffix_v1.json",
            "tests/fixtures/hia_cli_discovery_ast_identity_successor.json",
            "tests/fixtures/hia_cli_discovery_generic_word_successor.json",
            "tests/fixtures/hia_cli_discovery_optional_helper_successor.json",
            "tests/test_hia_audit_package_successor.py",
            "tests/test_hia_authoring_source_suffix.py",
            "tests/test_hia_discovery_word_author.py",
            "tests/test_hia_wheel_publication.py", "tools/hia_audit_package_successor.py",
        })

    def test_current_profile_keeps_physical_bytes_and_declares_each_exact_addition(self):
        capture = caller.Capture(ROOT)
        current = capture.read(audit.MANIFEST)
        value = caller.profile(capture, current_package=True)
        self.assertEqual(value["current_manifest"], audit.pin(current))
        self.assertEqual(capture.rows[audit.MANIFEST][0], current)
        review = value["audit_package_input_successor"]
        self.assertTrue(review["complete_inverse_and_forward_replay_verified"])
        self.assertFalse(review["physical_capture_rewritten"])
        self.assertFalse(review["native_execution_claimed"])
        self.assertFalse(review["whole_native_delivery_qualified"])
        from tools.hia_selfhost_contract import SOURCE_FILES
        selected = audit.profile(f7.retained_v1_reader(capture.read))
        for name in selected["additional_sdist_support"]:
            self.assertEqual(value["additional_sdist_support"].count(name), 1)
            self.assertEqual(SOURCE_FILES.count(name), 1)
            self.assertEqual(current.decode().splitlines().count("include " + name), 1)
            capture.read(name)
        for row in selected["source_renames"]:
            self.assertNotIn(row["before"], value["additional_sdist_support"])
            self.assertEqual(value["additional_sdist_support"].count(row["after"]), 1)
            self.assertEqual(audit.pin(capture.read(row["after"])), row["unchanged_bytes"])
        capture.verify()

    def test_old_reader_gets_only_the_complete_manifest_predecessor(self):
        original = caller.profile()
        snapshot = deepcopy(original)
        actual = self.read(audit.MANIFEST)
        previous = audit.manifest_predecessor(actual, self.read)
        observed = []

        def old_reader(value, read):
            self.assertEqual(read(audit.MANIFEST), previous)
            self.assertEqual(read(retained.PROFILE), self.read(retained.PROFILE))
            self.assertEqual(read(retained.SELF), self.read(retained.SELF))
            observed.append(True)
            return retained.extend_caller_profile(value, read)

        value = audit.extend_caller_profile(original, self.read, old_reader)
        self.assertEqual(observed, [True])
        self.assertEqual(original, snapshot)
        self.assertEqual(self.read(audit.MANIFEST), actual)
        self.assertEqual(value["current_manifest"], audit.pin(actual))

    def test_unknown_partial_and_mutable_manifests_remain_rejected(self):
        raw = self.read(audit.MANIFEST)
        for changed in (raw + b"\n", raw[:-1], bytearray(raw),
                        raw.replace(b"HIA_DIRECT_AARCH64_REFERENCE", b"HIA_DIRECT_AARCH64_REFERENCE_X", 1)):
            with self.subTest(kind=type(changed).__name__, length=len(changed)), self.assertRaises(ValueError):
                audit.manifest_predecessor(changed, self.read)

    def test_tampered_relation_cannot_replay_a_complete_endpoint(self):
        raw = self.read(audit.MANIFEST)
        row = deepcopy(audit.profile(self.read)["manifest_relation"])
        row["edits"][0]["new_hex"] += "00"
        with self.assertRaises(ValueError):
            audit.project(raw, row, reverse=True)
        row = deepcopy(audit.profile(self.read)["manifest_relation"])
        row["edits"][0]["new_offset"] = -1
        with self.assertRaises(ValueError):
            audit.project(raw, row, reverse=True)

    def test_retained_ndu_assertions_have_an_exact_full_source_relation(self):
        selected = audit.profile(self.read)
        row = selected["retained_ndu_test_relation"]
        current = self.read(row["path"])
        original = audit.project(current, row, reverse=True)
        self.assertEqual(audit.project(original, row, reverse=False), current)
        self.assertEqual(audit.pin(original), {
            "bytes": 13458,
            "sha256": "0635b54dc866a13dda799a3e25ad2b5685dd9cad047a997bb69c4375f4f3fcab",
        })
        for line in original.splitlines():
            if b"self.assert" in line:
                self.assertIn(line, current.splitlines())

    def test_changed_profile_helper_native_contract_or_template_is_not_admitted(self):
        selected = audit.profile(self.read)
        paths = [audit.PROFILE, audit.SELF, audit.CONTRACT,
                 *[row["after"] for row in selected["source_renames"]]]
        previous = caller.profile()
        for changed_name in paths:
            def changed_read(name):
                raw = self.read(name)
                return raw + b"\n" if name == changed_name else raw
            with self.subTest(path=changed_name), self.assertRaises(ValueError):
                audit.extend_caller_profile(previous, changed_read, retained.extend_caller_profile)


INVENTORY_CAPTURE_CHILD = r'''
import json,os,pathlib,stat,sys
root=pathlib.Path(sys.argv[1])
mode=sys.argv[2]
sys.path.insert(0,str(root))
from tests import hia_current_caller_input_profile as caller
from tests import hia_installed_resource_history as history
from tools import hia_borrowed_u64_ndu as retained
packet=json.load(sys.stdin)
cached={name:(root/name).read_bytes() for name in packet['names']}
changed=False
manifest=root/'MANIFEST.in'
if mode=='callback-only':
    # Load the actual reader modules from this physical root before removing
    # their source inputs. Lazy import failures must not stand in for refusal.
    retained.current_package_inventory(root,set(packet['baseline']))
    # Preserve only the actual file read by the original nominal package hook.
    # All other alleged current inputs must come from the callback cache.
    for name in cached:
        if name!='hepta/hia_nominal_program_native.py':
            (root/name).unlink()
elif mode=='changed-manifest':
    manifest.write_bytes(cached['MANIFEST.in']+b'\n')
elif mode=='changed-helper':
    helper=root/caller.SELF
    helper.write_bytes(cached[caller.SELF]+b'\n')

def take(path):
    global changed
    name=path.relative_to(root).as_posix()
    if name=='setup.py' and not changed and mode in ('late-bytes','late-mode','late-inode'):
        if mode=='late-bytes':
            manifest.write_bytes(cached['MANIFEST.in']+b'\n')
        elif mode=='late-mode':
            manifest.chmod(stat.S_IMODE(manifest.stat().st_mode)^stat.S_IXUSR)
        else:
            replacement=root/'manifest-replacement'
            replacement.write_bytes(cached['MANIFEST.in'])
            replacement.chmod(stat.S_IMODE(manifest.stat().st_mode))
            os.replace(replacement,manifest)
        changed=True
    return cached[name]

try:
    if mode=='relative':
        value=retained.current_package_inventory(pathlib.Path(root.name),set(packet['baseline']))
    elif mode=='changed-helper':
        value=retained.current_package_inventory(root,set(packet['baseline']))
    else:
        value=retained.current_package_inventory(root,set(packet['baseline']),take=take)
except (OSError,ValueError) as error:
    result={'rejected':True,'error_type':type(error).__name__,'message':str(error),'changed':changed}
else:
    result={'rejected':False,'inventory':[list(value[0]),list(value[1]),sorted(value[2])],
            'changed':changed}
print(json.dumps(result,sort_keys=True))
'''


class CurrentPackagePhysicalCaptureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tests import hia_installed_resource_history as history

        frozen = history._current((ROOT / history.CURRENT_FIXTURE).read_bytes())["inventory"]
        cls.baseline = set(frozen["baseline"]["names"]) | {
            "examples/hia_bootstrap/selfhost_aarch64.hepta"}
        cls.rows = {}

        def actual_read(path):
            raw = path.read_bytes()
            cls.rows[path.relative_to(ROOT).as_posix()] = (
                raw, stat.S_IMODE(path.stat().st_mode))
            return raw

        cls.expected = retained.current_package_inventory(ROOT, cls.baseline, take=actual_read)
        # The physical capture implementation must itself be bound after the
        # fix; retain it in the same fixtures when demonstrating the old gap.
        for name in (caller.SELF, 'tests/__init__.py',
                     'tools/hia_agent_proof_source_history.py',
                     'tools/hia_agent_deadline_source_history.py'):
            actual_read(ROOT / name)

    @contextmanager
    def physical_tree(self):
        with tempfile.TemporaryDirectory(prefix="hia-ndu-physical-capture-") as directory:
            root = Path(directory) / "source"
            root.mkdir()
            for name, (raw, mode) in self.rows.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
                path.chmod(mode)
            yield root

    def isolated_inventory(self, root, mode):
        # Fresh imports preserve the original reader's actual-root checks.
        # Reusing this process's reader with a different root is correctly
        # refused before any callback substitution can be exercised.
        result = subprocess.run([sys.executable, '-I', '-B', '-c', INVENTORY_CAPTURE_CHILD,
                                 str(root), mode], cwd=root.parent,
                                input=json.dumps({'names': sorted(self.rows),
                                                  'baseline': sorted(self.baseline)}),
                                text=True, capture_output=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return json.loads(result.stdout)

    def test_default_and_real_delegating_reads_keep_the_complete_inventory(self):
        self.assertEqual(retained.current_package_inventory(ROOT, self.baseline), self.expected)
        calls = []

        def delegated(path):
            calls.append(path)
            return path.read_bytes()

        self.assertEqual(retained.current_package_inventory(ROOT, self.baseline, take=delegated),
                         self.expected)
        sources, images, complete = self.expected
        self.assertEqual((len(self.baseline), len(sources), len(images), len(complete)),
                         (408, 104, 5, 495))
        self.assertIn(ROOT / audit.MANIFEST, calls)

    def test_relative_root_preserves_the_same_physical_inventory(self):
        with self.physical_tree() as root:
            result = self.isolated_inventory(root, 'relative')
            self.assertFalse(result['rejected'], result)
            self.assertEqual(result['inventory'],
                             [list(self.expected[0]), list(self.expected[1]), sorted(self.expected[2])])

    def test_cached_bytes_cannot_supply_a_missing_physical_source_tree(self):
        with self.physical_tree() as root:
            result = self.isolated_inventory(root, 'callback-only')
            self.assertTrue(result['rejected'], result.get('message', 'cached inventory admitted'))

    def test_cached_manifest_cannot_replace_different_current_physical_bytes(self):
        with self.physical_tree() as root:
            result = self.isolated_inventory(root, 'changed-manifest')
            self.assertTrue(result['rejected'], result.get('message', 'cached inventory admitted'))
            self.assertIn('callback differs from physical bytes', result['message'])

    def test_late_callback_cannot_hide_an_earlier_physical_byte_change(self):
        with self.physical_tree() as root:
            result = self.isolated_inventory(root, 'late-bytes')
            self.assertTrue(result['rejected'], result.get('message', 'cached inventory admitted'))
            self.assertTrue(result['changed'])
            self.assertIn('terminal physical source differs', result['message'])

    def test_cached_callbacks_cannot_hide_equal_byte_inode_or_mode_changes(self):
        for change in ("inode", "mode"):
            with self.subTest(change=change), self.physical_tree() as root:
                result = self.isolated_inventory(root, 'late-' + change)
                self.assertTrue(result['rejected'], result.get('message', 'cached inventory admitted'))
                self.assertTrue(result['changed'])
                self.assertIn('terminal physical source differs', result['message'])

    def test_physical_capture_helper_must_match_the_executing_source(self):
        with self.physical_tree() as root:
            result = self.isolated_inventory(root, 'changed-helper')
            self.assertTrue(result['rejected'], result.get('message', 'cached inventory admitted'))
            self.assertIn('executing current inventory capture source differs', result['message'])


if __name__ == "__main__":
    unittest.main()

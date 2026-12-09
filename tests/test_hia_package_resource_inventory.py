"""Exercise the original package-resource admission after removing one duplicate."""
from __future__ import annotations

import ast
from hashlib import sha256
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
PREVIOUS = ROOT / "tests/fixtures/hia_package_resource_inventory_cdc4.py.txt"
PREVIOUS_SHA256 = "073deaf1bf485afedf236a47324df27f48dcdc679648e9391239b9df542447b9"
SETUP_SHA256 = "c665df306dc9c673b566dd12ed639cb3c9fd37d12ecb6ffdb411d08ee58e05ca"
SELFHOST = "examples/hia_bootstrap/selfhost.hepta"
BOOTSTRAP_WORD = "examples/hia_bootstrap/service_bootstrap_word.hepta"
SYMBOLS = (
    "DISCOVERY_FILES", "NATIVE_SOURCE_FILES", "SOURCE_BUILD_FILES",
    "COMPILER_BUILD_FILES", "PUBLICATION_BUILD_FILES", "BACKEND_BUILD_FILES",
    "EMITTER_BUILD_FILES", "BYTE_WRAPPER_BUILD_FILES", "MACHINE_OBJECT_BUILD_FILES",
    "EXECUTION_OBSERVATION_BUILD_FILES", "CONTINUATION_BUILD_FILES",
)


def declarations(raw):
    tree = ast.parse(raw)
    result = {}
    for name in SYMBOLS:
        nodes = [n for n in tree.body if isinstance(n, ast.Assign)
                 and any(isinstance(t, ast.Name) and t.id == name for t in n.targets)]
        if len(nodes) != 1:
            raise AssertionError("expected one actual resource declaration: " + name)
        result[name] = ast.literal_eval(nodes[0].value)
    return result


def inventory_predecessor(raw):
    """Restore only the already-reviewed whole word-resource declaration."""
    from tests.hia_retained_caller_source_fixture import SOURCE_SUCCESSORS
    from tools.hia_frozen_component_sources import history_inverse

    relation = SOURCE_SUCCESSORS['hepta/hia_agent_contract.py']
    return history_inverse(raw, relation, {
        'bytes': relation['old_bytes'], 'sha256': relation['old_sha256']})


def reviewed_setup(raw):
    from tests.hia_retained_caller_source_fixture import (
        SETUP_FRONTEND_SOURCE_SUCCESSOR, SETUP_SOURCE_SUCCESSOR,
    )
    from tools.hia_frozen_component_sources import history_inverse, history_pin

    # Keep the complete original setup authority. The two explicit relations
    # only declare already-packaged source data and remove duplicate copies;
    # execute agent_resources from the actual source after authenticating it.
    reviewed = raw
    # These existing complete-source relations only extend source-distribution
    # staging. Their inverse and forward bytes are checked before the original
    # resource-admission chain below; no new setup endpoint is inferred.
    for relation in (SETUP_FRONTEND_SOURCE_SUCCESSOR, SETUP_SOURCE_SUCCESSOR):
        if history_pin(reviewed) == {
                'bytes': relation['new_bytes'], 'sha256': relation['new_sha256']}:
            reviewed = history_inverse(reviewed, relation, {
                'bytes': relation['old_bytes'], 'sha256': relation['old_sha256']})
    relations = (('9bb5d8bffc705f630de783f7b9e25fd2e82c6597f25f3c456f059a561612370b', 'dc1dad449e43a3e4ae8fbf7c6692ebd459d03a376e791247367ceed9049a9189', b"                             'hia_carrier_cell_abi.json']})", b"                             'hia_carrier_cell_abi.json',\n                             'native/core_exception_mechanical.c',\n                             'native/verified_record_mechanical.c',\n                             'native/CORE_EXCEPTION_CPYTHON_NOTICE.txt',\n                             'native/VERIFIED_RECORD_CPYTHON_NOTICE.txt',\n                             'native/CPYTHON_LICENSE.txt']})"), ('dc1dad449e43a3e4ae8fbf7c6692ebd459d03a376e791247367ceed9049a9189', 'c665df306dc9c673b566dd12ed639cb3c9fd37d12ecb6ffdb411d08ee58e05ca', b'        for name in names + executable_capture_resources(names) + nominal_program_resources(names) + VM_INTEGER_DIVREM_RESOURCES + VM_INTEGER_ARITHMETIC_RESOURCES + VM_INTEGER_SCALAR_RESOURCES + NOMINAL_BYTE_BOUNDARY_RESOURCES + CARRIER_POLICY_RESOURCES:', b'        for name in names + executable_capture_resources(names) + nominal_program_resources(names) + VM_INTEGER_DIVREM_RESOURCES + VM_INTEGER_ARITHMETIC_RESOURCES + VM_INTEGER_SCALAR_RESOURCES + NOMINAL_BYTE_BOUNDARY_RESOURCES:'))
    for current, prior, before, after in relations:
        if sha256(reviewed).hexdigest() == current:
            if reviewed.count(after) != 1:
                raise AssertionError("the actual setup resource declaration changed")
            previous = reviewed.replace(after, before, 1)
            if (sha256(previous).hexdigest() != prior
                    or previous.count(before) != 1
                    or previous.replace(before, after, 1) != reviewed):
                raise AssertionError("the complete setup resource relation changed")
            reviewed = previous
    if sha256(reviewed).hexdigest() != SETUP_SHA256:
        raise AssertionError("the original setup admission changed")
    return reviewed


def resource_admission(root):
    raw = (ROOT / "setup.py").read_bytes()
    reviewed = reviewed_setup(raw)
    tree = ast.parse(raw)
    selected = [n for n in tree.body
                if isinstance(n, ast.FunctionDef) and n.name == "agent_resources"]
    if len(selected) != 1:
        raise AssertionError("expected the original resource admission")
    previous = [node for node in ast.parse(reviewed).body
                if isinstance(node, ast.FunctionDef) and node.name == "agent_resources"]
    if len(previous) != 1 or ast.dump(selected[0]) != ast.dump(previous[0]):
        raise AssertionError("the actual resource admission differs from its complete predecessor")
    namespace = {"ROOT": root, "Path": Path, "ast": ast}
    module = ast.Module(body=selected, type_ignores=[])
    exec(compile(module, str(ROOT / "setup.py"), "exec"), namespace)
    return namespace["agent_resources"]()


def changed_declaration(raw, symbol, entry):
    tree = ast.parse(raw)
    nodes = [n for n in tree.body if isinstance(n, ast.Assign)
             and any(isinstance(t, ast.Name) and t.id == symbol for t in n.targets)]
    if len(nodes) != 1:
        raise AssertionError("expected one changed declaration")
    node = nodes[0]
    lines = raw.decode("utf-8").splitlines(keepends=True)
    replacement = symbol + " = " + repr(ast.literal_eval(node.value) + (entry,)) + "\n"
    return ("".join(lines[:node.lineno - 1]) + replacement
            + "".join(lines[node.end_lineno:])).encode("utf-8")


class PackageResourceInventoryTests(unittest.TestCase):
    def setUp(self):
        from tests.hia_retained_installed_inventory_inputs import bind
        bind(self, globals(), 'word-inventory')

    def previous(self):
        raw = PREVIOUS.read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), PREVIOUS_SHA256)
        return raw

    def admit(self, raw):
        with tempfile.TemporaryDirectory(prefix="hia-package-resource-admission-") as name:
            root = Path(name)
            (root / "hepta").mkdir()
            (root / "hepta/hia_agent_contract.py").write_bytes(raw)
            return resource_admission(root)

    def test_original_complete_resource_inventory_is_rejected_as_duplicate(self):
        with self.assertRaisesRegex(ValueError, "invalid or duplicate Agent resource paths"):
            self.admit(self.previous())

    def test_current_admission_keeps_every_original_resource_once(self):
        before = declarations(self.previous())
        # Run the original assertions on the complete fixed predecessor; the
        # actual word-resource extension is independently checked below.
        current = inventory_predecessor((ROOT / "hepta/hia_agent_contract.py").read_bytes())
        after = declarations(current)
        self.assertEqual(after["SOURCE_BUILD_FILES"], before["SOURCE_BUILD_FILES"])
        for name in SYMBOLS:
            if name != "NATIVE_SOURCE_FILES":
                self.assertEqual(after[name], before[name])
        self.assertEqual(after["NATIVE_SOURCE_FILES"],
                         tuple(n for n in before["NATIVE_SOURCE_FILES"] if n != SELFHOST))
        all_before = tuple("docs/" + n for n in before["DISCOVERY_FILES"]) + tuple(
            n for name in SYMBOLS[1:] for n in before[name])
        actual = self.admit(current)
        self.assertEqual(set(actual), set(all_before))
        self.assertEqual(len(actual), len(set(actual)))
        self.assertEqual(len(all_before), len(actual) + 1)
        self.assertEqual(actual.count(SELFHOST), 1)
        for name in actual:
            self.assertTrue((ROOT / name).is_file(), name)

    def test_duplicate_within_one_group_still_refuses(self):
        raw = (ROOT / "hepta/hia_agent_contract.py").read_bytes()
        first = declarations(raw)["NATIVE_SOURCE_FILES"][0]
        bad = changed_declaration(raw, "NATIVE_SOURCE_FILES", first)
        with self.assertRaisesRegex(ValueError, "invalid or duplicate Agent resource paths"):
            self.admit(bad)

    def test_duplicate_across_groups_still_refuses(self):
        raw = (ROOT / "hepta/hia_agent_contract.py").read_bytes()
        bad = changed_declaration(raw, "NATIVE_SOURCE_FILES", SELFHOST)
        with self.assertRaisesRegex(ValueError, "invalid or duplicate Agent resource paths"):
            self.admit(bad)

    def test_absolute_and_parent_paths_still_refuse(self):
        raw = (ROOT / "hepta/hia_agent_contract.py").read_bytes()
        for entry in ("/unexpected.hepta", "../unexpected.hepta", "examples/../unexpected.hepta"):
            with self.subTest(entry=entry):
                bad = changed_declaration(raw, "NATIVE_SOURCE_FILES", entry)
                with self.assertRaisesRegex(ValueError, "invalid or duplicate Agent resource paths"):
                    self.admit(bad)

    def test_every_actual_setup_resource_is_in_the_explicit_manifest(self):
        setup_tree = ast.parse((ROOT / "setup.py").read_bytes())
        functions = [node for node in setup_tree.body
                     if isinstance(node, ast.FunctionDef)
                     and node.name in ("executable_capture_resources", "nominal_program_resources")]
        namespace = {"ROOT": ROOT, "Path": Path, "ast": ast}
        exec(compile(ast.Module(body=functions, type_ignores=[]),
                     str(ROOT / "setup.py"), "exec"), namespace)
        names = resource_admission(ROOT)
        required = names + namespace["executable_capture_resources"](names)
        required += namespace["nominal_program_resources"](names)
        for symbol in ("VM_INTEGER_DIVREM_RESOURCES", "VM_INTEGER_ARITHMETIC_RESOURCES",
                       "VM_INTEGER_SCALAR_RESOURCES", "NOMINAL_BYTE_BOUNDARY_RESOURCES",
                       "CARRIER_POLICY_RESOURCES"):
            nodes = [node for node in setup_tree.body if isinstance(node, ast.Assign)
                     and any(isinstance(target, ast.Name) and target.id == symbol
                             for target in node.targets)]
            self.assertEqual(len(nodes), 1)
            required += ast.literal_eval(nodes[0].value)
        manifest = (ROOT / "MANIFEST.in").read_text()
        declared = {line.removeprefix("include ") for line in manifest.splitlines()
                    if line.startswith("include ")}
        self.assertEqual(set(required) - declared, set())

    def test_current_word_resource_keeps_the_complete_original_inventory(self):
        raw = (ROOT / "hepta/hia_agent_contract.py").read_bytes()
        previous = inventory_predecessor(raw)
        before, after = declarations(previous), declarations(raw)
        original_names = before['NATIVE_SOURCE_FILES']
        at = original_names.index('examples/hia_bootstrap/service_bootstrap.hepta') + 1
        self.assertEqual(after['NATIVE_SOURCE_FILES'],
                         original_names[:at] + (BOOTSTRAP_WORD,) + original_names[at:])
        for name in SYMBOLS:
            if name != 'NATIVE_SOURCE_FILES':
                self.assertEqual(after[name], before[name])
        original, current = self.admit(previous), self.admit(raw)
        self.assertNotIn(BOOTSTRAP_WORD, original)
        self.assertEqual(set(current), set(original) | {BOOTSTRAP_WORD})
        self.assertEqual(len(current), len(original) + 1)
        self.assertEqual(len(current), len(set(current)))
        self.assertEqual(current.count(SELFHOST), 1)
        self.assertTrue((ROOT / BOOTSTRAP_WORD).is_file())
        self.assertEqual((ROOT / 'hepta/hia_agent_contract.py').read_bytes(), raw)

    def test_unreviewed_word_inventory_does_not_become_original_source(self):
        raw = (ROOT / 'hepta/hia_agent_contract.py').read_bytes()
        for changed in (raw + b'\n', raw.replace(BOOTSTRAP_WORD.encode(), b'unknown.hepta')):
            with self.assertRaises(ValueError):
                inventory_predecessor(changed)

    def test_current_setup_restores_the_complete_original_source(self):
        raw = (ROOT / "setup.py").read_bytes()
        self.assertEqual(len(raw), 8127)
        self.assertEqual(sha256(raw).hexdigest(),
                         "02b0d85ab00ca090a20ba9891b884ffd3b03c1a966b290c6cc8269096ae1b030")
        original = reviewed_setup(raw)
        self.assertEqual(sha256(original).hexdigest(), SETUP_SHA256)
        self.assertEqual((ROOT / "setup.py").read_bytes(), raw)

    def test_unreviewed_setup_bytes_are_rejected_even_with_the_same_function(self):
        raw = (ROOT / "setup.py").read_bytes()
        for changed in (raw + b"\n", b"# unreviewed source\n" + raw):
            with self.subTest(sha256=sha256(changed).hexdigest()):
                with self.assertRaisesRegex(AssertionError, "original setup admission changed"):
                    reviewed_setup(changed)

    def test_inexact_source_relation_cannot_restore_resource_admission(self):
        from copy import deepcopy
        from unittest.mock import patch
        from tests import hia_retained_caller_source_fixture as history

        raw = (ROOT / "setup.py").read_bytes()
        for field, value in (("new_offset", True), ("new_offset", -1),
                             ("new_hex", "00")):
            relation = deepcopy(history.SETUP_FRONTEND_SOURCE_SUCCESSOR)
            relation["hunks"][0][field] = value
            with self.subTest(field=field, value=value), patch.object(
                    history, "SETUP_FRONTEND_SOURCE_SUCCESSOR", relation):
                with self.assertRaises(ValueError):
                    reviewed_setup(raw)


if __name__ == "__main__":
    unittest.main()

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


def resource_admission(root):
    raw = (ROOT / "setup.py").read_bytes()
    # Keep the complete original setup authority. The two explicit relations
    # only declare already-packaged source data and remove duplicate copies;
    # execute agent_resources from the actual source after authenticating it.
    reviewed = raw
    relations = (("02b0d85ab00ca090a20ba9891b884ffd3b03c1a966b290c6cc8269096ae1b030", "9bb5d8bffc705f630de783f7b9e25fd2e82c6597f25f3c456f059a561612370b", "make_release_tree(self, base_dir, files):\n        contract = 'docs/HIA_SELFHOST_CORE_SUPPORT.json'\n        manifest = json.loads((ROOT / contract).read_bytes())['source_identity']['files']\n        super().make_release_tree(base_dir, sorted(set(files) | set(manifest) | {contract}".encode(), "run(self):\n        super().run()\n        helper_spec = spec_from_file_location(\n            '_hepta_native_sdist_build', ROOT / 'tools/hia_native_sdist.py')\n        helper = module_from_spec(helper_spec)\n        helper_spec.loader.exec_module(helper)\n        for archive in self.archive_files:\n            helper.stamp_source_distribution(Path(archive), root=ROOT)\n\n    def make_release_tree(self, base_dir, files):\n        contract = 'docs/HIA_SELFHOST_CORE_SUPPORT.json'\n        manifest = json.loads((ROOT / contract).read_bytes())['source_identity']['files']\n        helper_spec = spec_from_file_location(\n            '_hepta_native_sdist_build', ROOT / 'tools/hia_native_sdist.py')\n        helper = module_from_spec(helper_spec)\n        helper_spec.loader.exec_module(helper)\n        super().make_release_tree(\n            base_dir, sorted(set(files) | set(manifest) | {contract} | set(helper.REQUIRED)".encode()), ('9bb5d8bffc705f630de783f7b9e25fd2e82c6597f25f3c456f059a561612370b', 'dc1dad449e43a3e4ae8fbf7c6692ebd459d03a376e791247367ceed9049a9189', b"                             'hia_carrier_cell_abi.json']})", b"                             'hia_carrier_cell_abi.json',\n                             'native/core_exception_mechanical.c',\n                             'native/verified_record_mechanical.c',\n                             'native/CORE_EXCEPTION_CPYTHON_NOTICE.txt',\n                             'native/VERIFIED_RECORD_CPYTHON_NOTICE.txt',\n                             'native/CPYTHON_LICENSE.txt']})"), ('dc1dad449e43a3e4ae8fbf7c6692ebd459d03a376e791247367ceed9049a9189', 'c665df306dc9c673b566dd12ed639cb3c9fd37d12ecb6ffdb411d08ee58e05ca', b'        for name in names + executable_capture_resources(names) + nominal_program_resources(names) + VM_INTEGER_DIVREM_RESOURCES + VM_INTEGER_ARITHMETIC_RESOURCES + VM_INTEGER_SCALAR_RESOURCES + NOMINAL_BYTE_BOUNDARY_RESOURCES + CARRIER_POLICY_RESOURCES:', b'        for name in names + executable_capture_resources(names) + nominal_program_resources(names) + VM_INTEGER_DIVREM_RESOURCES + VM_INTEGER_ARITHMETIC_RESOURCES + VM_INTEGER_SCALAR_RESOURCES + NOMINAL_BYTE_BOUNDARY_RESOURCES:'))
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
    tree = ast.parse(raw)
    selected = [n for n in tree.body
                if isinstance(n, ast.FunctionDef) and n.name == "agent_resources"]
    if len(selected) != 1:
        raise AssertionError("expected the original resource admission")
    namespace = {"ROOT": root, "Path": Path, "ast": ast}
    module = ast.Module(body=selected, type_ignores=[])
    exec(compile(module, str(ROOT / "setup.py"), "exec"), namespace)
    return namespace["agent_resources"]()


def original_resource_producer(raw):
    """Derive the complete fixed producer for the retained original assertions."""
    current = (36698, "8fd46b95221c8890250127cd89fb24bbdf426eecfd9602a8bdf15dea99596a6a")
    previous = (36639, "dc57d5fd034cc8e76dbb63078f6e4ebfa1180ca6ba751cc56bdce30b9465e20c")
    if type(raw) is not bytes:
        raise AssertionError("resource history needs immutable complete source")
    if (len(raw), sha256(raw).hexdigest()) == previous:
        return raw
    if (len(raw), sha256(raw).hexdigest()) != current:
        raise AssertionError("unreviewed current resource producer")
    offset = 15096
    inserted = "ervice_bootstrap_word.hepta',\n    'examples/hia_bootstrap/s".encode()
    if raw[offset:offset + len(inserted)] != inserted:
        raise AssertionError("resource successor insertion differs")
    restored = raw[:offset] + raw[offset + len(inserted):]
    if ((len(restored), sha256(restored).hexdigest()) != previous
            or restored[:offset] + inserted + restored[offset:] != raw):
        raise AssertionError("complete resource predecessor relation differs")
    return restored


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
        physical = (ROOT / "hepta/hia_agent_contract.py").read_bytes()
        # Keep every original assertion on its exact complete Git predecessor.
        # The separate current-source method below checks the added Word input.
        current = original_resource_producer(physical)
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

    def test_current_inventory_retains_original_and_one_reviewed_word(self):
        current = (ROOT / "hepta/hia_agent_contract.py").read_bytes()
        previous = original_resource_producer(current)
        before, after = declarations(previous), declarations(current)
        resource = "examples/hia_bootstrap/service_bootstrap_word.hepta"
        for symbol in SYMBOLS:
            if symbol != "NATIVE_SOURCE_FILES":
                self.assertEqual(after[symbol], before[symbol])
        self.assertEqual(after["NATIVE_SOURCE_FILES"].count(resource), 1)
        self.assertEqual(tuple(x for x in after["NATIVE_SOURCE_FILES"] if x != resource),
                         before["NATIVE_SOURCE_FILES"])
        old_names, actual = self.admit(previous), self.admit(current)
        self.assertEqual(set(actual), set(old_names) | {resource})
        self.assertEqual(len(actual), len(old_names) + 1)
        self.assertEqual(len(actual), len(set(actual)))
        self.assertEqual(actual.count(SELFHOST), 1)
        self.assertTrue((ROOT / resource).is_file())
        self.assertIn("include " + resource, (ROOT / "MANIFEST.in").read_text().splitlines())

    def test_current_resource_history_refuses_unknown_or_mutable_bytes(self):
        current = (ROOT / "hepta/hia_agent_contract.py").read_bytes()
        for raw in (current + b" ", current[:-1], bytearray(current)):
            with self.subTest(type=type(raw).__name__, size=len(raw)):
                with self.assertRaises(AssertionError):
                    original_resource_producer(raw)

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


if __name__ == "__main__":
    unittest.main()

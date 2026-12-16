from pathlib import Path
import ast
import difflib
import hashlib
import json
import subprocess

ROOT = Path('/workspace/scratch/38b49c2e4241/root-vm-current-profile-001/source')
OUT = Path('/tmp/runtime-current-base-prepare-fix-001')
HEAD = 'd2737841d0439ecd09e35100bcb9aba57dce01cd'
PRODUCTION = 'tools/hia_reference_word_current_cold_profile.py'
TEST = 'tests/test_hia_reference_word_current_cold_profile.py'
CALLER = 'tools/hia_native_cold_prepare.py'


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def original(name):
    return subprocess.check_output(['git', '-C', str(ROOT), 'show', HEAD + ':' + name])


before = {name: original(name) for name in (PRODUCTION, TEST)}
caller = original(CALLER)
assert pin(caller) == {'bytes': 15975, 'sha256': '723961d22a42128f3c796f273ef00fd128f47162bf030a291c98fd50412a8871',
                       'git_blob': '8df445662fb6d9a54282542be5d178b3e234ca57'}
old_choice = b'choices=("current-composition-ndu-v1",)'
new_choice = b'choices=("current-composition-ndu-v1", "current-base-ndu-v1")'
assert caller.count(new_choice) == 1
previous = caller.replace(new_choice, old_choice, 1)
assert pin(previous) == {'bytes': 15953, 'sha256': '0f786522de7622dfaa5c09a99635e431c8e1c8058275b53205aef09339cf73eb',
                        'git_blob': 'a2c07246d8683419ba29facbe65b76a4c93d1099'}
assert previous.count(old_choice) == 1 and previous.replace(old_choice, new_choice, 1) == caller

constants = '''# Only the complete current-base caller has this additional comparison relation.
# The actual caller still executes its own new selection; these bytes are never run.
PREPARE_REFERENCE_PIN = (15953, "0f786522de7622dfaa5c09a99635e431c8e1c8058275b53205aef09339cf73eb")
PREPARE_CURRENT_BASE_PIN = (15975, "723961d22a42128f3c796f273ef00fd128f47162bf030a291c98fd50412a8871")
NDU_PREPARE_CHOICES = (
    b'choices=("current-composition-ndu-v1",)',
    b'choices=("current-composition-ndu-v1", "current-base-ndu-v1")',
)
'''
relation = '''    if pin(restored) == PREPARE_CURRENT_BASE_PIN:
        before, after = NDU_PREPARE_CHOICES
        current = restored
        require(current.count(after) == 1, "current-base preparation selection differs")
        restored = current.replace(after, before, 1)
        require(pin(restored) == PREPARE_REFERENCE_PIN
                and restored.count(before) == 1
                and restored.replace(before, after, 1) == current,
                "complete current-base preparation inverse/forward differs")
'''
text = before[PRODUCTION].decode()
anchor = 'CURRENT_BUNDLE = original.BOOT + "cold_reference_word_current/cold_bundle_recipe.hiadat"\n'
assert text.count(anchor) == 1
text = text.replace(anchor, constants + anchor, 1)
anchor2 = '    restored = bytes(raw)\n    for addition in PREPARE_ADDITIONS:\n'
assert text.count(anchor2) == 1
text = text.replace(anchor2, '    restored = bytes(raw)\n' + relation + '    for addition in PREPARE_ADDITIONS:\n', 1)
assert text.replace(constants, '', 1).replace(relation, '', 1).encode() == before[PRODUCTION]

tests = '''    def test_current_base_caller_retains_both_complete_prior_versions(self):
        current = (ROOT / "tools/hia_native_cold_prepare.py").read_bytes()
        self.assertEqual(profile.pin(current), profile.PREPARE_CURRENT_BASE_PIN)
        before, after = profile.NDU_PREPARE_CHOICES
        self.assertEqual(current.count(after), 1)
        previous = current.replace(after, before, 1)
        self.assertEqual(profile.pin(previous), profile.PREPARE_REFERENCE_PIN)
        self.assertEqual(previous.count(before), 1)
        self.assertEqual(previous.replace(before, after, 1), current)
        retained = profile.inverse_prepare(previous)
        self.assertEqual(profile.pin(retained), profile.PREPARE_PIN)
        self.assertEqual(profile.inverse_prepare(retained), retained)
        self.assertEqual(profile.inverse_prepare(current), retained)

    def test_current_base_caller_rejects_unreviewed_selection_and_body_changes(self):
        current = (ROOT / "tools/hia_native_cold_prepare.py").read_bytes()
        before, after = profile.NDU_PREPARE_CHOICES
        previous = current.replace(after, before, 1)
        retained = profile.inverse_prepare(previous)
        mutations = (
            (b'timeout=120, child_env=None', b'timeout=121, child_env=None'),
            (b'timeout=30, child_env={"PATH": ""}', b'timeout=31, child_env={"PATH": ""}'),
            (b'assert head == args.base', b'assert head != args.base'),
            (b'[*ndu_arguments, "--check"]', b'[*ndu_arguments, "--check", "--other"]'),
        )
        for label, raw in (("retained", retained), ("reference", previous), ("current-base", current)):
            with self.subTest(version=label, mutation="trailing-byte"):
                with self.assertRaises(ValueError):
                    profile.inverse_prepare(raw + b"\\n")
            for old, new in mutations:
                with self.subTest(version=label, mutation=old):
                    self.assertEqual(raw.count(old), 1)
                    with self.assertRaises(ValueError):
                        profile.inverse_prepare(raw.replace(old, new, 1))
        variants = (
            b'choices=("current-base-ndu-v1", "current-composition-ndu-v1")',
            b'choices=("current-composition-ndu-v1", "current-base-ndu-v1", "extra")',
            b'choices=("current-composition-ndu-v1", "current-base-ndu-v1", "current-base-ndu-v1")',
        )
        for variant in variants:
            with self.subTest(selection=variant), self.assertRaises(ValueError):
                profile.inverse_prepare(current.replace(after, variant, 1))
        addition = profile.PREPARE_ADDITIONS[0].encode()
        self.assertEqual(current.count(addition), 1)
        moved = current.replace(addition, b"", 1) + addition
        with self.assertRaises(ValueError):
            profile.inverse_prepare(moved)

'''
test = before[TEST].decode()
anchor3 = '    def test_cli_requires_current_frame_and_factory_profiles(self):\n'
assert test.count(anchor3) == 1
test = test.replace(anchor3, tests + anchor3, 1)
assert test.replace(tests, '', 1).encode() == before[TEST]
after = {PRODUCTION: text.encode(), TEST: test.encode()}
for name in before:
    old_tree, new_tree = ast.parse(before[name]), ast.parse(after[name])
    if name == PRODUCTION:
        old_functions = {node.name: ast.dump(node, include_attributes=False) for node in old_tree.body
                         if isinstance(node, (ast.FunctionDef, ast.ClassDef))}
        new_functions = {node.name: ast.dump(node, include_attributes=False) for node in new_tree.body
                         if isinstance(node, (ast.FunctionDef, ast.ClassDef))}
        assert set(old_functions) == set(new_functions)
        assert [name for name in old_functions if old_functions[name] != new_functions[name]] == ['inverse_prepare']
    else:
        old_class = next(node for node in old_tree.body if isinstance(node, ast.ClassDef))
        new_class = next(node for node in new_tree.body if isinstance(node, ast.ClassDef))
        old_methods = {node.name: ast.dump(node, include_attributes=False) for node in old_class.body if isinstance(node, ast.FunctionDef)}
        new_methods = {node.name: ast.dump(node, include_attributes=False) for node in new_class.body if isinstance(node, ast.FunctionDef)}
        assert all(new_methods[name] == shape for name, shape in old_methods.items())
        assert len([name for name in new_methods if name.startswith('test_')]) == 8
    for directory, value in [('before', before[name]), ('source', after[name])]:
        destination = OUT / directory / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(value)
        assert destination.read_bytes() == value
(OUT / 'inputs').mkdir(exist_ok=True)
(OUT / 'inputs/current-prepare.py').write_bytes(caller)
(OUT / 'inputs/previous-reference-prepare.py').write_bytes(previous)
diff = ''.join(''.join(difflib.unified_diff(before[name].decode().splitlines(True), after[name].decode().splitlines(True),
           fromfile='a/' + name, tofile='b/' + name)) for name in before)
(OUT / 'SOURCE.diff').write_text(diff)
report = {'schema': 'hepta.current-base-prepare-caller-source-review.v1', 'status': 'STATIC_INVERSE_PASS',
          'source_parent': HEAD, 'caller': pin(caller), 'previous_reference_caller': pin(previous),
          'changed_paths': {name: {'before': pin(before[name]), 'after': pin(after[name])} for name in before},
          'whole_source_inverse': True, 'production_only_inverse_prepare_and_three_constants_changed': True,
          'all_six_old_test_methods_unchanged': True, 'new_test_methods': 2,
          'tests_executed': False, 'normal_author_executed': False, 'native_executed': False,
          'historical_bytes_are_comparison_only': True, 'old_15137_preparation_pin_unchanged': True,
          'native_authority_unchanged': True, 'source_diff': pin(diff.encode())}
(OUT / 'STATIC.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
print(json.dumps(report, sort_keys=True))

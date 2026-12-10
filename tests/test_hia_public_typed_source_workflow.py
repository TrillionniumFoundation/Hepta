"""Current workflow bindings and all four unchanged prerequisite controls."""
from __future__ import annotations

import ast
import base64
from copy import deepcopy
import gzip
from hashlib import sha1, sha256
import io
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import tempfile
from types import SimpleNamespace
import unittest

from tools import hia_public_typed_workflow as current

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL_METHODS = (
    'test_source_test_setup_preserves_every_prior_workflow_byte_and_budget',
    'test_source_test_setup_uses_the_complete_observed_pinned_dependency_set',
    'test_missing_unpinned_reordered_or_budget_changed_setup_is_refused',
    'test_source_test_setup_relation_recovers_the_entire_previous_fixture',
)


def original_source(name):
    require = current.require
    packed = (ROOT / current.ORIGINAL_PREREQUISITE_FIXTURE).read_bytes()
    require(current.pin(packed) == current.ORIGINAL_PREREQUISITE_FIXTURE_PIN,
            'complete original prerequisite source fixture differs')
    encoded = gzip.decompress(packed)
    require(current.pin(encoded) == current.ORIGINAL_PREREQUISITE_SOURCES_PIN,
            'complete original prerequisite source document differs')
    value = json.loads(encoded)
    require((json.dumps(value, indent=2, sort_keys=True) + '\n').encode() == encoded
            and value['schema'] == 'hepta.hia.public-typed-ci-original-prerequisites.v1'
            and value['source_head'] == current.ORIGINAL_PREREQUISITE_HEAD
            and value['scope'] == 'complete original source-only controls; no provider or native qualification',
            'complete original prerequisite source scope differs')
    require(set(value['sources']) == {
        'tools/hia_c2_source_history.py',
        'tests/fixtures/hia_c2_source_history/successor_v1.json',
        'tests/test_hia_c2_source_history.py', current.WORKFLOW, 'pyproject.toml',
        '.github/workflows/hia-native-default-install.yml'},
        'all six complete original source inputs are required')
    recovered = {}
    for path, row in value['sources'].items():
        raw = base64.b64decode(row['base64'], validate=True)
        require(current.pin(raw) == (row['bytes'], row['sha256'])
                and sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest() == row['git_blob'],
                'complete original Git blob identity differs: ' + path)
        recovered[path] = raw
    require(name in recovered, 'registered complete original source required')
    return recovered[name]


class OriginalPrerequisiteHistoryTests(unittest.TestCase):
    def test_all_four_original_controls_run_with_every_original_assertion(self):
        names = (
            'tools/hia_c2_source_history.py',
            'tests/fixtures/hia_c2_source_history/successor_v1.json',
            'tests/test_hia_c2_source_history.py',
            current.WORKFLOW, 'pyproject.toml',
            '.github/workflows/hia-native-default-install.yml',
        )
        sources = {name: original_source(name) for name in names}
        old = ast.parse(sources['tests/test_hia_c2_source_history.py'])
        classes = [node for node in old.body if isinstance(node, ast.ClassDef)
                   and node.name == 'C2SourceHistoryTests']
        self.assertEqual(len(classes), 1)
        methods = {node.name: node for node in classes[0].body
                   if isinstance(node, ast.FunctionDef) and node.name in ORIGINAL_METHODS}
        self.assertEqual(set(methods), set(ORIGINAL_METHODS))
        constants = {}
        for node in old.body:
            if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                name = node.targets[0].id
                if name in ('SOURCE_TEST_PREREQUISITES', 'SOURCE_TEST_PREREQUISITES_STEP'):
                    constants[name] = ast.literal_eval(node.value)
        self.assertEqual(constants['SOURCE_TEST_PREREQUISITES'], current.SOURCE_TEST_PREREQUISITES)
        self.assertEqual(constants['SOURCE_TEST_PREREQUISITES_STEP'], current.SOURCE_TEST_PREREQUISITES_STEP)
        with tempfile.TemporaryDirectory(prefix='hia-original-source-prerequisites-') as directory:
            fixture = Path(directory)
            for name, raw in sources.items():
                path = fixture / name
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open('xb') as stream:
                    stream.write(raw)
                self.assertEqual(path.read_bytes(), raw)
            helper_path = fixture / 'tools/hia_c2_source_history.py'
            history = {'__name__': 'tools._original_prerequisite_history',
                       '__file__': str(helper_path), '__package__': 'tools'}
            exec(compile(sources['tools/hia_c2_source_history.py'], str(helper_path), 'exec'), history)
            # Only the four original added methods are selected. Each whole
            # method AST, including all 29 refusal cases, remains unchanged.
            selected = ast.ClassDef(name='C2SourceHistoryTests',
                bases=[ast.Attribute(value=ast.Name(id='unittest', ctx=ast.Load()),
                                     attr='TestCase', ctx=ast.Load())],
                keywords=[], body=[deepcopy(methods[name]) for name in sorted(methods)],
                decorator_list=[])
            self.assertEqual([ast.dump(node, include_attributes=False) for node in selected.body],
                             [ast.dump(methods[name], include_attributes=False) for name in sorted(methods)])
            scope = {'__name__': 'tests.test_hia_c2_source_history',
                     '__file__': str(fixture / 'tests/test_hia_c2_source_history.py'),
                     'ROOT': fixture, 'history': SimpleNamespace(**history),
                     'unittest': unittest, 'json': json, **constants}
            exec(compile(ast.fix_missing_locations(ast.Module(body=[selected], type_ignores=[])),
                         '<four-complete-original-prerequisite-controls>', 'exec'), scope)
            suite = unittest.defaultTestLoader.loadTestsFromTestCase(scope['C2SourceHistoryTests'])
            expected = ['tests.test_hia_c2_source_history.C2SourceHistoryTests.' + name
                        for name in sorted(ORIGINAL_METHODS)]
            self.assertEqual([test.id() for test in suite], expected)
            output = io.StringIO()
            result = unittest.TextTestRunner(stream=output, verbosity=2).run(suite)
            self.assertEqual(result.testsRun, 4, output.getvalue())
            self.assertTrue(result.wasSuccessful(), output.getvalue())
            for field in ('failures', 'errors', 'skipped', 'expectedFailures', 'unexpectedSuccesses'):
                self.assertFalse(getattr(result, field), output.getvalue())
            for name, raw in sources.items():
                self.assertEqual((fixture / name).read_bytes(), raw)


class PublicTypedSourceWorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = (ROOT / current.WORKFLOW).read_bytes()
        cls.before = current.workflow_predecessor(cls.raw)

    def test_complete_current_workflow_forward_inverse_and_frozen_budgets(self):
        self.assertEqual(current.pin(self.before), current.BEFORE)
        self.assertEqual(current.choose_workflow(self.before), self.raw)
        job = current.actual_source_controls_job()
        self.assertTrue(self.raw.endswith(job))
        main = self.raw[:-len(job)]
        self.assertNotIn(b'    needs:', job)
        self.assertEqual(job.count(b'    timeout-minutes: 20\n'), 1)
        for pattern in (rb'timeout-minutes: [0-9]+', rb'--kill-after=[^ ]+',
                        rb'--qualification-seconds [0-9]+'):
            self.assertEqual(re.findall(pattern, main), re.findall(pattern, self.before))
        for marker in (b"len(seeds['sources']) == 16", b"len(seeds['invocations']) == 61",
                       b"prep['phase_count'] == 60", b"prep['qualification_nodes'] == 479890",
                       b'assert len(files) == 13',
                       b'its original 180-second work, 3-second cleanup and 360-second outer limits'):
            self.assertGreater(self.before.count(marker), 0)
            self.assertEqual(self.raw.count(marker), self.before.count(marker))

    def test_all_actual_domain_selectors_and_original_export_profile_agree(self):
        from tools import hia_public_typed_source_profile as profile
        self.assertEqual((profile.PROFILE, profile.OPERATOR_PROFILE, profile.SOURCE_COUNT, profile.AUTHORITY_PIN),
                         (current.PROFILE, current.OPERATOR_PROFILE, current.SOURCE_COUNT, current.AUTHORITY))
        for marker, count in ((b'tools/hia_public_typed_source_derivation.py capture-inputs', 1),
                (b'tools/hia_public_typed_source_derivation.py capture-products', 1),
                (b'tools/hia_public_typed_native_prepare.py ', 1),
                (b'from tools.hia_public_typed_source_derivation import validate_preparation_selection', 2),
                (b'tools/author_hia_public_typed_native_distribution_frontend.py ', 1),
                (b'tools/export_hia_public_typed_bootstrap.py ', 1),
                (b'--source-profile inline-read-guarded-word-c2-service-borrowed-u64-v1', 1),
                (b'--background-bridge-profile background-full-u64-error-length-v1', 1),
                (b'--generation-composite-profile generation-borrowed-composites-v1', 1),
                (b'--frontend-vm-profile inline-read-guarded-word-c2-service-borrowed-u64-v1', 1)):
            self.assertEqual(self.raw.count(marker), count, marker)
        self.assertNotIn(b'--source-profile public-typed', self.raw)

    def test_original_complete_dependency_order_and_single_installation(self):
        step = current.SOURCE_TEST_PREREQUISITES_STEP
        self.assertEqual(self.raw.count(step), 1)
        self.assertNotIn(current.PREVIOUS_DEPENDENCY_STEP, self.raw)
        argv = shlex.split(b' '.join(line.strip() for line in step.split(b'        run: >\n', 1)[1].splitlines()).decode())
        self.assertEqual(argv[:6], ['python', '-B', '-m', 'pip', 'install', '--no-deps'])
        self.assertEqual(argv[6:], list(current.SOURCE_TEST_PREREQUISITES))
        self.assertEqual(len(argv[6:]), 11)
        at = self.raw.index(step)
        self.assertTrue(self.raw[:at].endswith(b"          python-version: '3.12.14'\n"))
        self.assertTrue(self.raw[at + len(step):].startswith(
            b'      - name: Bind the clean exact source and original construction roots\n'))

    def test_29_original_negative_mutations_and_new_domain_refusals(self):
        raw, step = self.raw, current.SOURCE_TEST_PREREQUISITES_STEP
        cases = [raw.replace(step, b'', 1), raw + step,
                 raw.replace(b'timeout-minutes: 20', b'timeout-minutes: 21', 1),
                 raw.replace(b"python-version: '3.12.14'", b"python-version: '3.12.16'", 1),
                 raw.replace(b'pip install --no-deps', b'pip install', 1),
                 raw.replace(b'z3-solver==4.15.4.0', b'z3-solver==4.15.4.1', 1)]
        for value in current.SOURCE_TEST_PREREQUISITES:
            cases.extend((raw.replace(value.encode(), b'', 1),
                          raw.replace(value.encode(), value.split('==')[0].encode(), 1)))
        moved = raw.replace(step, b'', 1)
        cases.append(moved.replace(b'      - name: Observe actual trace support\n',
                                  step + b'      - name: Observe actual trace support\n', 1))
        self.assertEqual(len(cases), 29)
        for old, new in ((b'public-typed-native-source-v1', b'current-package-rank-status-1912-v1'),
                         (b'public-typed-common-operator-source-v1', b'common-operator-source-v1'),
                         (current.AUTHORITY[1].encode(), b'0' * 64),
                         (b"prep['source_count'] == 1934", b"prep['source_count'] == 1924"),
                         (b'--source-profile inline-read-guarded-word-c2-service-borrowed-u64-v1',
                          b'--source-profile public-typed-native-source-v1')):
            self.assertIn(old, raw)
            cases.append(raw.replace(old, new, 1))
        for index, changed in enumerate(cases):
            with self.subTest(mutation=index), self.assertRaises(ValueError):
                current.workflow_predecessor(changed)

    def test_every_original_group_and_entire_inline_frame_are_retained(self):
        from tools import qualify_hia_public_typed_source_controls as controls
        groups = controls.declared_suites(self.before)
        self.assertEqual(tuple(map(len, groups)), (22, 4, 3, 4))
        self.assertEqual(groups[3], (
            'tests.test_hia_worker_release_alias',
            'tests.test_hia_worker_install_owner_generation',
            'tests.test_hia_release_owner_constants',
            'tests.test_hia_job_control_v1_release',
        ))
        program = controls.frame_program(self.before)
        self.assertEqual(program, (
            b'import os, runpy, sys\n'
            b'from pathlib import Path\n'
            b"source = Path(os.environ['GITHUB_WORKSPACE'])\n"
            b"output = Path(os.environ['HIA_DERIVATION'])\n"
            b'sys.path.insert(0, str(source))\n'
            b"sys.argv = ['tools.qualify_hia_cold_driver_frame',\n"
            b"            '--bootstrap', str(output / 'original-roots'),\n"
            b"            '--output', str(output / 'digest-memo-native-frame'),\n"
            b"            '--mode', 'current-source-compiler']\n"
            b"runpy.run_module('tools.qualify_hia_cold_driver_frame', run_name='__main__')\n"
        ))
        self.assertEqual(self.raw.count(b'tools/qualify_hia_public_typed_source_controls.py gate '), 4)
        for mode in (*controls.COMMANDS, 'frame-current'):
            self.assertEqual(self.raw.count(('tools/qualify_hia_public_typed_source_controls.py ' + mode).encode()), 1)
        self.assertEqual(self.raw.count(b'--pin "${{ steps.public_typed_retained_controls.outputs.sha256 }}"'), 8)
        self.assertEqual(self.raw.count(b'python -B tools/run_hia_unittest_gate.py '), 1)
        self.assertIn(b'tests.test_hia_public_typed_source_profile', self.raw)
        for altered in (self.before.replace(b'tests.test_hia_job_control_v1_release', b'', 1),
                        self.before.replace(b"'current-source-compiler'", b"'released-compiler'", 1)):
            with self.assertRaises(ValueError):
                controls.declared_suites(altered)
            with self.assertRaises(ValueError):
                controls.frame_program(altered)


class PublicTypedFinalizationWorkflowTests(unittest.TestCase):
    def test_entire_finalization_inverse_original_group_and_actual_producer_identity(self):
        from tools import hia_public_typed_native_contract_production as producer
        from tools import qualify_hia_public_typed_source_controls as controls
        raw = (ROOT / current.FINALIZATION).read_bytes()
        before = current.finalization_predecessor(raw)
        self.assertEqual(current.pin(before), current.FINALIZATION_BEFORE)
        self.assertEqual(current.choose_finalization_workflow(before), raw)
        self.assertEqual(controls.finalization_suites(before), (
            'tests.test_hia_background_bridge_feedback',
            'tests.test_hia_background_bridge_successor',
            'tests.test_hia_background_bridge_publication'))
        self.assertEqual((producer.SOURCE_HEAD, producer.SOURCE_TREE),
                         (current.PRODUCER_HEAD, current.PRODUCER_TREE))
        self.assertEqual(current.pin((ROOT / 'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes()),
                         current.NATIVE_CONTRACT)
        for pattern in (rb'timeout-minutes: [0-9]+', rb'--depth=[0-9]+',
                        rb'retention-days: [0-9]+'):
            self.assertEqual(re.findall(pattern, raw), re.findall(pattern, before))
        for role, pin in (('manifest', current.NATIVE_MANIFEST), ('contract', current.NATIVE_CONTRACT)):
            self.assertEqual(raw.count(('--native-' + role + '-bytes ' + str(pin[0])).encode()), 1)
            self.assertEqual(raw.count(('--native-' + role + '-sha256 ' + pin[1]).encode()), 1)
        self.assertEqual(raw.count(b'tools/derive_hia_public_typed_publication.py derive '), 1)
        self.assertIn(b'--output "$HIA_FINALIZATION-retained-controls"', raw)
        self.assertIn(b'--output "$HIA_FINALIZATION" \\\n', raw)
        self.assertNotIn(b'--output "$HIA_FINALIZATION/public-typed', raw)
        self.assertEqual(raw.count(b'tools/qualify_hia_public_typed_source_controls.py finalization-gate '), 1)
        self.assertIn(b"arcname='retained-controls'", raw)

    def test_any_changed_finalization_pin_budget_reader_or_original_group_is_refused(self):
        from tools import qualify_hia_public_typed_source_controls as controls
        raw = (ROOT / current.FINALIZATION).read_bytes()
        mutations = (
            (current.NATIVE_MANIFEST[1].encode(), b'0' * 64),
            (current.NATIVE_CONTRACT[1].encode(), b'0' * 64),
            (b'--native-manifest-bytes 193897', b'--native-manifest-bytes 192903'),
            (b'--native-contract-bytes 378932', b'--native-contract-bytes 377718'),
            (b'timeout-minutes: 45', b'timeout-minutes: 46'),
            (b'derive_hia_public_typed_publication.py derive', b'derive_hia_background_bridge_publication.py'),
            (b'--pin "', b'--unbound-pin "'),
        )
        for old, new in mutations:
            self.assertIn(old, raw)
            with self.subTest(before=old), self.assertRaises(ValueError):
                current.finalization_predecessor(raw.replace(old, new, 1))
        before = current.finalization_predecessor(raw)
        with self.assertRaises(ValueError):
            controls.finalization_suites(before.replace(
                b'tests.test_hia_background_bridge_publication', b'', 1))


if __name__ == '__main__':
    unittest.main()

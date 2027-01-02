"""Execute current Core CI shell boundaries using explicit non-native fixtures.

These are workflow failure-propagation controls, not native qualification.
Removed high-level/migration workflow test IDs are recorded as retired, not passed.
"""
import ast
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / '.github/workflows/hia-core.yml'


def step(name):
    source = WORKFLOW.read_text().splitlines()
    start, = (i for i, line in enumerate(source) if line == '      - name: ' + name)
    end = next((i for i in range(start + 1, len(source)) if source[i].startswith('      - ')), len(source))
    return source[start:end]


def script(name):
    lines = step(name)
    begin = lines.index('        run: |') + 1
    end = next((i for i in range(begin, len(lines)) if lines[i] and not lines[i].startswith('          ')), len(lines))
    return '\n'.join(line[10:] for line in lines[begin:end]) + '\n'


class CoreWorkflowContractTests(unittest.TestCase):
    def test_actual_source_generator_shell_refuses_mutation_and_first_failed_generator(self):
        command = script('Regenerate actual HIA sources')
        components = command.split('for component in ', 1)[1].split('; do', 1)[0].split()
        current_components = command.split('for current_source_component in ', 1)[1].split('; do', 1)[0].split()
        all_components = components + current_components
        self.assertEqual(len(current_components), 22)
        self.assertEqual(len(all_components), len(set(all_components)))
        for mode, expected in [('clean', 0), ('mutation', 1), ('failure', 7),
                               ('current-mutation', 1), ('current-failure', 7)]:
            with self.subTest(mode=mode), tempfile.TemporaryDirectory(prefix='hia-ci-shell-') as d:
                root = Path(d)
                (root / 'tools').mkdir()
                (root / 'marker').write_text('committed bytes')
                for i, name in enumerate(all_components):
                    code = ''
                    if i == 0 and mode == 'mutation':
                        code = "from pathlib import Path\nPath('marker').write_text('changed bytes')\n"
                    if i == 0 and mode == 'failure':
                        code = 'raise SystemExit(7)\n'
                    if i == len(components) and mode == 'current-mutation':
                        code = "from pathlib import Path\nPath('marker').write_text('changed bytes')\n"
                    if i == len(components) and mode == 'current-failure':
                        code = 'raise SystemExit(7)\n'
                    code = 'print(' + repr('fixture-generator:' + name) + ', flush=True)\n' + code
                    (root / ('tools/generate_hia_' + name + '.py')).write_text(code)
                def git(*args):
                    subprocess.run(['git', '-C', str(root), *args], check=True, capture_output=True, timeout=10)
                git('init', '--quiet')
                for key, value in [('user.name', 'Core CI fixture'), ('user.email', 'fixture@example.invalid'),
                                   ('commit.gpgsign', 'false'), ('core.hooksPath', '/dev/null')]:
                    git('config', key, value)
                git('add', '.')
                git('commit', '--quiet', '-m', 'explicit workflow fixture')
                env = dict(os.environ, PATH=str(Path(sys.executable).parent) + ':/usr/bin:/bin', PYTHONDONTWRITEBYTECODE='1')
                result = subprocess.run(['bash', '--noprofile', '--norc', '-c', command], cwd=root,
                                        env=env, capture_output=True, timeout=20)
                self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
                observed_components = [line.removeprefix('fixture-generator:')
                                       for line in result.stdout.decode().splitlines()
                                       if line.startswith('fixture-generator:')]
                expected_components = (components[:1] if mode == 'failure'
                                       else components + current_components[:1]
                                       if mode == 'current-failure' else all_components)
                self.assertEqual(observed_components, expected_components,
                                 result.stdout + result.stderr)

    def test_actual_native_ci_requires_complete_nonempty_execution_and_zero_anomalies(self):
        self._assert_complete_native_ci(
            'Native applications and actual Core memory controls', 'PYTEST')

    def test_actual_source_ci_requires_complete_nonempty_execution_and_zero_anomalies(self):
        self._assert_complete_native_ci('Core source and independent reference controls', 'PY')
        self.assertIn(
            '        run: python -B tools/run_hia_unittest_gate.py tests.test_hia_selfhost_native_observer.NativeObserverFrameSourceTests',
            step('Native observer immutable request source controls'))

    def test_native_assembly_v2_ci_binds_current_cold_and_all_eight_methods(self):
        name = 'Current-cold native assembly v2 and exact eight-test gate'
        source = script(name)
        lines = step(name)
        self.assertIn('          HEPTA_HIA_ASSEMBLY_V2_COLD_REPORT: ${{ runner.temp }}/hia-cold.json', lines)
        self.assertIn('          HEPTA_HIA_ASSEMBLY_V2_COLD_COMPILER: ${{ runner.temp }}/hia-cold.cold/qualification.evidence/B3.image.bin', lines)
        self.assertLess(source.index('sources = admit_cold_build(compiler_bytes, cold_bytes)'),
                        source.index('os.environ[fixture] = str(compiler)'))
        self.assertLess(source.index('os.environ[fixture] = str(compiler)'),
                        source.index('passed = run_v2_tests()'))
        self.assertLess(source.index('passed = run_v2_tests()'),
                        source.index('current_sources() != sources'))
        for guard in ('if fixture in os.environ:', 'cold.read_bytes() != cold_bytes',
                      'compiler.read_bytes() != compiler_bytes'):
            self.assertIn(guard, source)
        workflow = WORKFLOW.read_text()
        self.assertLess(workflow.index('tools/replay_hia_selfhost_cold.py --output'),
                        workflow.index('      - name: ' + name))
        components = script('Regenerate actual HIA sources').split('for component in ', 1)[1].split('; do', 1)[0].split()
        self.assertEqual(components.count('assembly_v2_frontend'), 1)

        from hepta.hia_assembly_native_profile import native_assembly_frontend_profile
        from tools.hia_selfhost_contract import support_contract
        profile = native_assembly_frontend_profile()
        contract = support_contract()
        owner = contract['agent_stdio_application']
        self.assertIn(profile['source'], owner['sources'])
        self.assertEqual(owner['assembly_frontend'], profile)
        self.assertEqual(owner['assembly_input_formats'], ['hia-asm.v1', 'hia-asm.v2'])
        self.assertEqual(owner['native_bundle_frame_magic'], 'HIAAGNT2')
        self.assertEqual(owner['native_bundle_image_count'], 4)
        self.assertEqual(owner['required_frontend_test_modules'], ['tests.test_hia_assembly_v2_native'])
        self.assertEqual(owner['required_frontend_test_count'], 8)
        self.assertEqual(contract['syntax']['header'], 'hia-asm.v1')
        def flatten(suite):
            for item in suite:
                if isinstance(item, unittest.TestSuite):
                    yield from flatten(item)
                else:
                    yield item.id()
        loader = unittest.TestLoader()
        loaded = list(flatten(loader.loadTestsFromName('tests.test_hia_assembly_v2_native')))
        self.assertEqual(loader.errors, [])
        prefix = 'tests.test_hia_assembly_v2_native.'
        required = {prefix + 'AssemblyV2NativeSourceTests.test_checked_in_hia_source_and_independent_core_vm'}
        required.update(prefix + 'AssemblyV2NativeTests.' + method for method in (
            'test_all_conveniences_preserve_exact_core_and_native_machine_bytes',
            'test_bounds_and_v1_wire_passthrough',
            'test_four_image_native_agent_accepts_v2_without_host_tools',
            'test_function_formals_and_all_literal_spellings',
            'test_hash_and_escaped_quotes_inside_attribute_strings_are_unchanged',
            'test_lexical_and_convenience_negative_controls',
            'test_native_semantic_checker_still_refuses_undeclared_calls_and_bad_types',
        ))
        self.assertEqual(len(loaded), 8)
        self.assertEqual(set(loaded), required)

    def test_native_assembly_v2_exact_count_gate_rejects_every_incomplete_result(self):
        source = script('Current-cold native assembly v2 and exact eight-test gate')
        code = source.split("<<'PYASSEMBLYV2'\n", 1)[1].rsplit('\nPYASSEMBLYV2', 1)[0]
        function = next(node for node in ast.parse(code).body
                        if isinstance(node, ast.FunctionDef) and node.name == 'run_v2_tests')
        clean = dict(testsRun=8, errors=[], failures=[], skipped=[],
                     expectedFailures=[], unexpectedSuccesses=[])
        cases = [('complete', 8, clean, True, 0),
                 ('empty', 0, dict(clean, testsRun=0), True, 1),
                 ('missing_method', 7, clean, True, 1),
                 ('extra_method', 9, clean, True, 1),
                 ('incomplete', 8, dict(clean, testsRun=7), True, 1),
                 ('unsuccessful', 8, clean, False, 1)]
        cases.extend((field, 8, dict(clean, **{field: ['observed anomaly']}), True, 1)
                     for field in ('errors', 'failures', 'skipped',
                                   'expectedFailures', 'unexpectedSuccesses'))
        for label, count, fields, success, expected in cases:
            with self.subTest(label=label):
                fixture = ('import types\n'
                    'result=types.SimpleNamespace(**' + repr(fields) + ',wasSuccessful=lambda: ' + repr(success) + ')\n'
                    'suite=types.SimpleNamespace(countTestCases=lambda: ' + repr(count) + ')\n'
                    'unittest=types.SimpleNamespace(TextTestRunner=lambda **kw:types.SimpleNamespace(run=lambda s:result),'
                    'defaultTestLoader=types.SimpleNamespace(loadTestsFromName=lambda name:suite))\n')
                result = subprocess.run([sys.executable, '-I', '-S', '-B', '-c',
                    fixture + ast.unparse(function) + '\nraise SystemExit(0 if run_v2_tests() else 1)\n'],
                    capture_output=True, timeout=10)
                self.assertEqual(result.returncode, expected, result.stdout + result.stderr)

    def test_worker_request_ci_requires_complete_nonempty_execution_and_zero_anomalies(self):
        self._assert_complete_native_ci(
            'Native worker request admission and ordinary request continuity', 'PYREQUEST')

    def test_release_install_ci_requires_complete_nonempty_execution_and_zero_anomalies(self):
        self._assert_complete_native_ci(
            'Native immutable release installation and recovery observations', 'PYINSTALL')

    def test_actual_native_ci_retains_original_applications_and_all_core_region_controls(self):
        source = script('Native applications and actual Core memory controls')
        code = source.split("<<'PYTEST'\n", 1)[1].rsplit('\nPYTEST', 1)[0]
        node = next(n for n in ast.parse(code).body if isinstance(n, ast.Assign))
        names = ast.literal_eval(node.value)
        required = {'tests.test_hia_agent_stdio', 'tests.test_hia_core_json_cli', 'tests.test_hia_elf_linker',
                    'tests.test_hia_agent_identity_native', 'tests.test_hia_agent_installed_resources',
                    'tests.test_hia_agent_slice_native',
                    'tests.test_hia_agent_snapshot_native', 'tests.test_hia_agent_snapshot_json_native'}
        required.update('tests.' + p.stem for p in (ROOT / 'tests').glob('test_hia_host_region*.py'))
        required.update('tests.test_hia_native_' + suffix for suffix in (
            'child_limits', 'seccomp', 'side_effects', 'cleanup',
            'mapping_identity', 'startup_isolation', 'elf_loaded'))
        required.add('tests.test_hia_selfhost_emitter_words')
        required.add('tests.test_hia_selfhost_literal_codegen')
        required.add('tests.test_hia_json_preflight_native')
        required.add('tests.test_hia_agent_data_json_native')
        required.add('tests.test_hia_agent_binary64_native')
        required.add('tests.test_hia_agent_binary64_format_native')
        required.add('tests.test_hia_program_selfhost.SelfhostBuildNativeTests')
        required.add('tests.test_hia_core_json_frontend_native.CoreJsonFrontendHiaNativeTests')
        required.add('tests.test_hia_agent_runner_sealed')
        required.add('tests.test_hia_agent_selfhost_producer')
        required.add('tests.test_hia_agent_selfhost_shared')
        self.assertEqual(set(names), required)
        self.assertEqual(len(names), len(required))

    def test_slot_status_ci_uses_the_strict_gate_and_matching_cold_report(self):
        lines = step('Native public slot observations and original receipt replay')
        self.assertIn(
            '        run: python -B tools/run_hia_unittest_gate.py tests.test_hia_agent_slot_status.SlotStatusNativeTests',
            lines)
        self.assertIn(
            '          HEPTA_HIA_SLOT_STATUS_COLD_REPORT: ${{ runner.temp }}/hia-cold.json',
            lines)

    def test_journal_ci_requires_complete_nonempty_execution_and_zero_anomalies(self):
        name = 'Native request journal decisions and actual SQL crash controls'
        self._assert_complete_native_ci(name, 'PYJOURNAL')
        code = script(name).split("<<'PYJOURNAL'\n", 1)[1].rsplit('\nPYJOURNAL', 1)[0]
        tree = ast.parse(code)
        calls = [node for node in ast.walk(tree)
                 if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                 and node.func.attr == 'loadTestsFromName']
        calls.sort(key=lambda node: node.lineno)
        self.assertEqual([ast.literal_eval(node.args[0]) for node in calls], [
            'tests.test_hia_agent_journal_native',
            'tests.test_hia_agent_execution_request_binding.ExecutionRequestBindingNativeTests',
        ])
        additions = [node for node in ast.walk(tree)
                     if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                     and isinstance(node.func.value, ast.Name)
                     and node.func.value.id == 'suite' and node.func.attr == 'addTests']
        self.assertEqual(len(additions), 1)
        self.assertEqual(additions[0].args, [calls[1]])
        self.assertEqual(additions[0].keywords, [])

    def test_arm64_encoding_ci_retains_source_cold_selection_and_zero_anomalies(self):
        name = 'Native HIA A64 encoding and explicit object identity controls'
        self._assert_complete_native_ci(name, 'PYA64ENCODING')
        self.assertIn("loadTestsFromName('tests.test_hia_arm64_encoding_native')", script(name))
        self.assertIn('          HEPTA_HIA_ARM64_ENCODING_COLD_REPORT: ${{ runner.temp }}/hia-cold.json',
                      step(name))
        self.assertIn('          HEPTA_HIA_ARM64_ENCODING_FIXTURE_EVIDENCE: ${{ runner.temp }}/arm64-encoding-fixture',
                      step(name))
        self.assertIn("'tests.test_hia_arm64_encoding_native.Arm64EncodingSourceTests'",
                      script('Core source and independent reference controls'))
        components = script('Regenerate actual HIA sources').split('for component in ', 1)[1].split('; do', 1)[0].split()
        self.assertEqual(components.count('arm64_encoding'), 1)

    def test_arm64_object_container_ci_keeps_exact_cold_and_complete_execution(self):
        name = 'Native HIA A64 object containers and actual installed two-owner controls'
        self._assert_complete_native_ci(name, 'PYA64OBJECT')
        self.assertIn("loadTestsFromName('tests.test_hia_arm64_object_container_native')", script(name))
        self.assertIn('          HEPTA_HIA_ARM64_OBJECT_CONTAINER_COLD_REPORT: ${{ runner.temp }}/hia-cold.json',
                      step(name))
        self.assertIn('          HEPTA_HIA_ARM64_OBJECT_CONTAINER_FIXTURE_EVIDENCE: ${{ runner.temp }}/arm64-object-container-fixture',
                      step(name))
        self.assertIn("'tests.test_hia_arm64_object_container_native.Arm64ObjectContainerSourceTests'",
                      script('Core source and independent reference controls'))
        components = script('Regenerate actual HIA sources').split('for component in ', 1)[1].split('; do', 1)[0].split()
        self.assertEqual(components.count('arm64_object_container'), 1)
        self.assertIn('            ${{ runner.temp }}/arm64-object-container-fixture/',
                      step('Preserve actual cold failure and stage evidence'))

    def test_arm64_scalar_lowering_ci_keeps_exact_cold_and_complete_execution(self):
        name = 'Native HIA whole-function A64 lowering and installed container controls'
        self._assert_complete_native_ci(name, 'PYA64LOWERING')
        self.assertIn("loadTestsFromName('tests.test_hia_arm64_scalar_lowering_native')", script(name))
        self.assertIn('          HEPTA_HIA_ARM64_SCALAR_LOWERING_COLD_REPORT: ${{ runner.temp }}/hia-cold.json',
                      step(name))
        self.assertIn('          HEPTA_HIA_ARM64_SCALAR_LOWERING_FIXTURE_EVIDENCE: ${{ runner.temp }}/arm64-scalar-lowering-fixture',
                      step(name))
        self.assertIn("'tests.test_hia_arm64_scalar_lowering_native.Arm64ScalarLoweringSourceTests'",
                      script('Core source and independent reference controls'))
        self.assertIn('            ${{ runner.temp }}/arm64-scalar-lowering-fixture/',
                      step('Preserve actual cold failure and stage evidence'))

    def test_core_arm64_composition_ci_requires_matching_cold_and_complete_execution(self):
        name = 'Native Core and ARM64 owner composition controls'
        self._assert_complete_native_ci(name, 'PYCOREARM64')
        self.assertIn("loadTestsFromName('tests.test_hia_core_arm64_composition_native')", script(name))
        self.assertIn('          HEPTA_HIA_CORE_ARM64_COMPOSITION_COLD_REPORT: ${{ runner.temp }}/hia-cold.json',
                      step(name))
        self.assertIn('          HEPTA_HIA_CORE_ARM64_COMPOSITION_FIXTURE_EVIDENCE: ${{ runner.temp }}/core-arm64-composition-fixture',
                      step(name))
        self.assertIn("'tests.test_hia_core_arm64_composition.CoreArm64CompositionSourceTests'",
                      script('Core source and independent reference controls'))
        self.assertIn('            ${{ runner.temp }}/core-arm64-composition-fixture/',
                      step('Preserve actual cold failure and stage evidence'))

    def test_core_json_arm64_composition_ci_requires_matching_cold_and_complete_execution(self):
        name = 'Native raw Core JSON and six-owner ARM64 composition controls'
        self._assert_complete_native_ci(name, 'PYCOREJSONARM64')
        self.assertIn("loadTestsFromName('tests.test_hia_core_json_arm64_composition_native.CoreJsonArm64CompositionNativeTests')", script(name))
        self.assertIn('          HEPTA_HIA_CORE_JSON_ARM64_COMPOSITION_COLD_REPORT: ${{ runner.temp }}/hia-cold.json',
                      step(name))
        self.assertIn('          HEPTA_HIA_CORE_JSON_ARM64_COMPOSITION_FIXTURE_EVIDENCE: ${{ runner.temp }}/core-json-arm64-composition-fixture',
                      step(name))
        self.assertIn("'tests.test_hia_core_json_arm64_composition.CoreJsonArm64SourceTests'",
                      script('Core source and independent reference controls'))
        self.assertIn('            ${{ runner.temp }}/core-json-arm64-composition-fixture/',
                      step('Preserve actual cold failure and stage evidence'))


    def test_finite_borrowed_CFG_CI_keeps_v2_and_actual_branch_fault_gate(self):
        name = 'Native finite borrowed CFG modules and ordered branch faults'
        self._assert_complete_native_ci(name, 'PYBORROWEDCFG')
        self.assertIn("loadTestsFromName('tests.test_hia_borrowed_cfg_semantics.BorrowedCfgNativeTests')",
                      script(name))
        self.assertIn('          HEPTA_HIA_BORROWED_CFG_COLD_REPORT: ${{ runner.temp }}/hia-cold.json',
                      step(name))
        self.assertIn('          HEPTA_HIA_BORROWED_CFG_FIXTURE_EVIDENCE: ${{ runner.temp }}/borrowed-cfg-module-fixture',
                      step(name))
        source = script('Core source and independent reference controls')
        self.assertIn("'tests.test_hia_borrowed_cfg_semantics.BorrowedCfgSourceTests'", source)
        self.assertNotIn("'tests.test_hia_borrowed_cfg_semantics.BorrowedCfgNativeTests'", source)
        components = script('Regenerate actual HIA sources').split('for component in ', 1)[1].split('; do', 1)[0].split()
        for component in ('borrowed_cfg_module_object', 'borrowed_cfg_module_frontend',
                          'borrowed_cfg_module_linker', 'borrowed_write_module_object',
                          'borrowed_write_module_frontend', 'borrowed_write_module_linker'):
            self.assertEqual(components.count(component), 1)
        at = components.index('borrowed_write_module_linker')
        self.assertEqual(components[at + 1:at + 4],
                         ['borrowed_cfg_module_object', 'borrowed_cfg_module_frontend',
                          'borrowed_cfg_module_linker'])
        self.assertIn('            ${{ runner.temp }}/borrowed-cfg-module-fixture/',
                      step('Preserve actual cold failure and stage evidence'))
        self._assert_complete_native_ci('Native writable borrowed modules with exclusive owned bytes',
                                        'PYBORROWEDWRITE')
        self._assert_complete_native_ci('Native borrowed resource module objects and owned slot ABI',
                                        'PYBORROWEDMODULES')

    def test_writable_borrowed_CI_retains_readonly_profile_and_owned_failure_gate(self):
        name = 'Native writable borrowed modules with exclusive owned bytes'
        self._assert_complete_native_ci(name, 'PYBORROWEDWRITE')
        self.assertIn("loadTestsFromName('tests.test_hia_mutable_borrowed_semantics.MutableBorrowedNativeTests')",
                      script(name))
        self.assertIn('          HEPTA_HIA_BORROWED_WRITE_COLD_REPORT: ${{ runner.temp }}/hia-cold.json',
                      step(name))
        self.assertIn('          HEPTA_HIA_BORROWED_WRITE_FIXTURE_EVIDENCE: ${{ runner.temp }}/borrowed-write-module-fixture',
                      step(name))
        source = script('Core source and independent reference controls')
        self.assertIn("'tests.test_hia_mutable_borrowed_semantics.MutableBorrowedSourceTests'", source)
        self.assertNotIn("'tests.test_hia_mutable_borrowed_semantics.MutableBorrowedNativeTests'", source)
        components = script('Regenerate actual HIA sources').split('for component in ', 1)[1].split('; do', 1)[0].split()
        for component in ('borrowed_write_module_object', 'borrowed_write_module_frontend',
                          'borrowed_write_module_linker', 'borrowed_module_object',
                          'borrowed_module_frontend', 'borrowed_module_linker'):
            self.assertEqual(components.count(component), 1)
        self.assertIn('            ${{ runner.temp }}/borrowed-write-module-fixture/',
                      step('Preserve actual cold failure and stage evidence'))
        self._assert_complete_native_ci('Native borrowed resource module objects and owned slot ABI',
                                        'PYBORROWEDMODULES')

    def test_borrowed_module_CI_keeps_real_owners_profiles_and_cold(self):
        name = 'Native borrowed resource module objects and owned slot ABI'
        self._assert_complete_native_ci(name, 'PYBORROWEDMODULES')
        self.assertIn("loadTestsFromName('tests.test_hia_borrowed_modules_native.BorrowedModuleNativeTests')",
                      script(name))
        self.assertIn('          HEPTA_HIA_BORROWED_MODULES_COLD_REPORT: ${{ runner.temp }}/hia-cold.json', step(name))
        self.assertIn('          HEPTA_HIA_BORROWED_MODULES_FIXTURE_EVIDENCE: ${{ runner.temp }}/borrowed-module-fixture', step(name))
        self.assertIn("'tests.test_hia_borrowed_modules_native.BorrowedModuleSourceTests'",
                      script('Core source and independent reference controls'))
        components = script('Regenerate actual HIA sources').split('for component in ', 1)[1].split('; do', 1)[0].split()
        for component in ('borrowed_module_object', 'borrowed_module_frontend', 'borrowed_module_linker',
                          'scalar_module_object', 'scalar_helper_module_object', 'scalar_helper_module_frontend',
                          'core_json_frontend', 'elf_linker'):
            self.assertEqual(components.count(component), 1)
        self.assertIn('            ${{ runner.temp }}/borrowed-module-fixture/',
                      step('Preserve actual cold failure and stage evidence'))
        self._assert_complete_native_ci('Native helper packets through the HIA module frontend', 'PYHELPERPACKET')

    def test_native_helper_packet_CI_preserves_legacy_profiles_and_cold(self):
        name = 'Native helper packets through the HIA module frontend'
        self._assert_complete_native_ci(name, 'PYHELPERPACKET')
        self.assertIn("loadTestsFromName('tests.test_hia_scalar_helper_native_packet.ScalarHelperPacketNativeTests')",
                      script(name))
        self.assertIn('          HEPTA_HIA_SCALAR_HELPER_PACKET_COLD_REPORT: ${{ runner.temp }}/hia-cold.json',
                      step(name))
        self.assertIn('          HEPTA_HIA_SCALAR_HELPER_PACKET_FIXTURE_EVIDENCE: ${{ runner.temp }}/scalar-helper-packet-fixture',
                      step(name))
        source = script('Core source and independent reference controls')
        self.assertIn("'tests.test_hia_scalar_helper_native_packet.ScalarHelperPacketSourceTests'", source)
        components = script('Regenerate actual HIA sources').split('for component in ', 1)[1].split('; do', 1)[0].split()
        self.assertEqual(components.count('scalar_helper_module_frontend'), 1)
        self.assertEqual(components.count('scalar_helper_module_object'), 1)
        self.assertEqual(components.count('core_json_frontend'), 1)
        self.assertIn('            ${{ runner.temp }}/scalar-helper-packet-fixture/',
                      step('Preserve actual cold failure and stage evidence'))
        self._assert_complete_native_ci('Native per-module helper text through the HIA frontend',
                                        'PYHELPERFRONTEND')
        self._assert_complete_native_ci(
            'Native real compiler helper objects and declared-effect interfaces', 'PYSCALARHELPERS')

    def test_native_helper_frontend_ci_retains_prior_owners_and_cold(self):
        name = 'Native per-module helper text through the HIA frontend'
        self._assert_complete_native_ci(name, 'PYHELPERFRONTEND')
        self.assertIn("loadTestsFromName('tests.test_hia_scalar_helper_native_frontend.ScalarHelperFrontendNativeTests')",
                      script(name))
        self.assertIn('          HEPTA_HIA_SCALAR_HELPER_FRONTEND_COLD_REPORT: ${{ runner.temp }}/hia-cold.json',
                      step(name))
        self.assertIn('          HEPTA_HIA_SCALAR_HELPER_FRONTEND_FIXTURE_EVIDENCE: ${{ runner.temp }}/scalar-helper-frontend-fixture',
                      step(name))
        source = script('Core source and independent reference controls')
        self.assertIn("'tests.test_hia_scalar_helper_native_frontend.ScalarHelperFrontendSourceTests'", source)
        components = script('Regenerate actual HIA sources').split('for component in ', 1)[1].split('; do', 1)[0].split()
        self.assertEqual(components.count('core_json_frontend'), 1)
        self.assertEqual(components.count('scalar_helper_module_object'), 1)
        self.assertIn('            ${{ runner.temp }}/scalar-helper-frontend-fixture/',
                      step('Preserve actual cold failure and stage evidence'))
        self._assert_complete_native_ci(
            'Native real compiler helper objects and declared-effect interfaces', 'PYSCALARHELPERS')

    def test_real_compiler_helper_modules_ci_keeps_v1_and_matching_cold(self):
        name = 'Native real compiler helper objects and declared-effect interfaces'
        self._assert_complete_native_ci(name, 'PYSCALARHELPERS')
        self.assertIn("loadTestsFromName('tests.test_hia_scalar_helper_modules_native.ScalarHelperModuleNativeTests')",
                      script(name))
        self.assertIn('          HEPTA_HIA_SCALAR_HELPER_MODULES_COLD_REPORT: ${{ runner.temp }}/hia-cold.json',
                      step(name))
        self.assertIn('          HEPTA_HIA_SCALAR_HELPER_MODULES_FIXTURE_EVIDENCE: ${{ runner.temp }}/scalar-helper-module-fixture',
                      step(name))
        source = script('Core source and independent reference controls')
        for selector in ('tests.test_hia_scalar_modules_native.ScalarModuleSourceTests',
                         'tests.test_hia_scalar_helper_modules_native.ScalarHelperModuleSourceTests'):
            self.assertIn(repr(selector), source)
        components = script('Regenerate actual HIA sources').split('for component in ', 1)[1].split('; do', 1)[0].split()
        self.assertEqual(components.count('scalar_module_object'), 1)
        self.assertEqual(components.count('scalar_helper_module_object'), 1)
        self.assertIn('            ${{ runner.temp }}/scalar-helper-module-fixture/',
                      step('Preserve actual cold failure and stage evidence'))
        self._assert_complete_native_ci(
            'Native typed scalar HIA module objects and actual cross-module calls', 'PYSCALARMODULES')

    def test_typed_scalar_modules_ci_retains_generation_cold_and_complete_execution(self):
        name = 'Native typed scalar HIA module objects and actual cross-module calls'
        self._assert_complete_native_ci(name, 'PYSCALARMODULES')
        self.assertIn("loadTestsFromName('tests.test_hia_scalar_modules_native.ScalarModuleNativeTests')",
                      script(name))
        self.assertIn('          HEPTA_HIA_SCALAR_MODULES_COLD_REPORT: ${{ runner.temp }}/hia-cold.json',
                      step(name))
        self.assertIn('          HEPTA_HIA_SCALAR_MODULES_FIXTURE_EVIDENCE: ${{ runner.temp }}/scalar-module-fixture',
                      step(name))
        self.assertIn("'tests.test_hia_scalar_modules_native.ScalarModuleSourceTests'",
                      script('Core source and independent reference controls'))
        components = script('Regenerate actual HIA sources').split('for component in ', 1)[1].split('; do', 1)[0].split()
        self.assertEqual(components.count('scalar_module_object'), 1)
        self.assertIn('            ${{ runner.temp }}/scalar-module-fixture/',
                      step('Preserve actual cold failure and stage evidence'))

    def test_execution_budget_ci_requires_both_journals_and_zero_anomalies(self):
        name = 'Native execution budgets and both request-journal lifecycles'
        self._assert_complete_native_ci(name, 'PYBUDGET')
        self.assertIn("loadTestsFromName('tests.test_hia_execution_budget_native')", script(name))
        self.assertIn('          HEPTA_HIA_EXECUTION_BUDGET_COLD_REPORT: ${{ runner.temp }}/hia-cold.json',
                      step(name))
        self.assertIn('          HEPTA_HIA_EXECUTION_BUDGET_EVIDENCE: ${{ runner.temp }}/hia-execution-budget',
                      step(name))

    def test_retirement_ci_requires_complete_execution_and_zero_anomalies(self):
        name = 'Native retained retirement and real resource release controls'
        self._assert_complete_native_ci(name, 'PYRETIREMENT')
        self.assertIn("loadTestsFromName('tests.test_hia_retirement_state_native')", script(name))
        self.assertIn('          HEPTA_HIA_RETIREMENT_STATE_COLD_REPORT: ${{ runner.temp }}/hia-cold.json',
                      step(name))
        self.assertIn('          HEPTA_HIA_RETIREMENT_STATE_EVIDENCE: ${{ runner.temp }}/hia-retirement-state',
                      step(name))

    def _assert_complete_native_ci(self, name, marker):
        source = script(name)
        code = source.split("<<'" + marker + "'\n", 1)[1].rsplit('\n' + marker, 1)[0]
        load_count = sum(isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                         and node.func.attr in ('loadTestsFromName', 'loadTestsFromNames')
                         for node in ast.walk(ast.parse(code)))
        self.assertGreater(load_count, 0)
        clean = dict(testsRun=2, errors=[], failures=[], skipped=[],
                     expectedFailures=[], unexpectedSuccesses=[])
        cases = [('complete', 2, clean, True, 0),
                 ('empty', 0, dict(clean, testsRun=0), True, 1),
                 ('incomplete', 2, dict(clean, testsRun=1), True, 1),
                 ('unsuccessful', 2, clean, False, 1)]
        cases.extend((field, 2, dict(clean, **{field: ['observed anomaly']}), True, 1)
                     for field in ('errors', 'failures', 'skipped',
                                   'expectedFailures', 'unexpectedSuccesses'))
        for name, expected_count, fields, success, expected_status in cases:
            with self.subTest(name=name):
                load_counts = [expected_count // load_count + (index < expected_count % load_count)
                               for index in range(load_count)]
                fixture = ('import sys,types\n'
                           'result=types.SimpleNamespace(**' + repr(fields) +
                           ',wasSuccessful=lambda: ' + repr(success) + ')\n'
                           'class Suite:\n'
                           ' def __init__(self,count):self.count=count\n'
                           ' def countTestCases(self):return self.count\n'
                           ' def addTests(self,other):self.count+=other.countTestCases()\n'
                           'load_counts=iter(' + repr(load_counts) + ')\n'
                           'load=lambda names:Suite(next(load_counts))\n'
                           'sys.modules["unittest"]=types.SimpleNamespace('
                           'TextTestRunner=lambda **kwargs:types.SimpleNamespace(run=lambda suite:result),'
                           'defaultTestLoader=types.SimpleNamespace(loadTestsFromName=load,'
                           'loadTestsFromNames=load))\n')
                child = subprocess.run([sys.executable, '-I', '-S', '-B', '-c', fixture + code],
                                       capture_output=True, timeout=10)
                self.assertEqual(child.returncode, expected_status, child.stdout + child.stderr)

    def test_complete_nominal_ci_retains_every_native_owner_and_rejects_incomplete_runs(self):
        name = 'Native complete nominal types helpers constructor functions and outer lowering'
        code = script(name).split("<<'PYTYPES'\n", 1)[1].rsplit('\nPYTYPES', 1)[0]
        assignment = next(n for n in ast.parse(code).body if isinstance(n, ast.Assign))
        names = ast.literal_eval(assignment.value.args[0])
        functions = {
            'tests.test_hia_composite_function_tokens',
            'tests.test_hia_composite_function_admission',
            'tests.test_hia_composite_function_protocol_audit',
            'tests.test_hia_composite_function_terms_native',
            'tests.test_hia_composite_functions_native',
            'tests.test_hia_composite_public_lifecycle',
        }
        elaboration = {
            'tests.test_hia_composite_constructor_native',
            'tests.test_hia_composite_constructor_integration',
            'tests.test_hia_composite_outer_native',
            'tests.test_hia_composite_outer_integration',
            'tests.test_hia_composite_nominal_lifecycle',
        }
        required = functions | elaboration | {
            'tests.test_hia_composite_types_native', 'tests.test_hia_composite_origins_native',
            'tests.test_hia_composite_signatures_native', 'tests.test_hia_task_helpers_native',
            'tests.test_hia_composite_native_composition'}
        self.assertEqual(set(names), required)
        self.assertEqual(len(names), len(required))
        from tools.hia_selfhost_contract import validate_contract
        contract = validate_contract()
        owner = contract['composite_function_lowering']
        self.assertEqual(set(owner['required_test_modules']), functions)
        self.assertEqual(set(contract['composite_complete_elaboration']['required_test_modules']), required)
        for component in ('COMPOSITE_TYPES', 'TASK_HELPERS', 'COMPOSITE_FUNCTIONS',
                          'COMPOSITE_CONSTRUCTOR', 'COMPOSITE_OUTER'):
            self.assertIn('          HEPTA_HIA_' + component + '_COLD_REPORT: ${{ runner.temp }}/hia-cold.json',
                          step(name))
        self.assertIn('          HEPTA_HIA_COMPOSITE_FIXTURE_EVIDENCE: ${{ runner.temp }}/hia-nominal-fixture',
                      step(name))
        source = script('Core source and independent reference controls')
        for selected in (
                'tests.test_hia_composite_functions_native.FunctionSourceTests',
                'tests.test_hia_composite_function_tokens.TokenCodecTests',
                'tests.test_hia_composite_function_protocol_audit.FunctionTokenProtocolAuditTests',
                'tests.test_hia_composite_constructor_source.ConstructorSourceTests',
                'tests.test_hia_composite_constructor_native.ConstructorFrameTests',
                'tests.test_hia_composite_outer_source.OuterSourceTests',
                'tests.test_hia_composite_outer_native.OuterFrameTests'):
            self.assertIn(repr(selected), source)
        for selected in functions | elaboration:
            self.assertNotIn(repr(selected), source)
        clean = dict(testsRun=2, errors=[], failures=[], skipped=[],
                     expectedFailures=[], unexpectedSuccesses=[])
        cases = [('complete', 2, clean, True, 0),
                 ('empty', 0, dict(clean, testsRun=0), True, 1),
                 ('incomplete', 2, dict(clean, testsRun=1), True, 1),
                 ('unsuccessful', 2, clean, False, 1)]
        cases.extend((field, 2, dict(clean, **{field: ['observed anomaly']}), True, 1)
                     for field in ('errors', 'failures', 'skipped',
                                   'expectedFailures', 'unexpectedSuccesses'))
        for case, expected_count, fields, successful, status in cases:
            fixture = ('import sys,types\n'
                'result=types.SimpleNamespace(**' + repr(fields) +
                ',wasSuccessful=lambda: ' + repr(successful) + ')\n'
                'suite=types.SimpleNamespace(countTestCases=lambda: ' + repr(expected_count) + ')\n'
                'sys.modules["unittest"]=types.SimpleNamespace('
                'TextTestRunner=lambda **kwargs:types.SimpleNamespace(run=lambda suite:result),'
                'defaultTestLoader=types.SimpleNamespace(loadTestsFromNames=lambda names:suite))\n')
            run = subprocess.run([sys.executable, '-I', '-S', '-B', '-c', fixture + code],
                                 capture_output=True, timeout=10)
            self.assertEqual(run.returncode, status, (case, run.stdout, run.stderr))

    def test_worker_helper_ci_requires_cold_composition_and_zero_anomalies(self):
        name = 'Native worker pinned helper custody and journal composition'
        self._assert_complete_native_ci(name, 'PYHELPERS')
        self.assertIn("loadTestsFromName('tests.test_hia_worker_native_helpers')", script(name))
        for component in ('WORKER_HELPERS', 'WORKER_REQUEST', 'AGENT_JOURNAL', 'EXECUTION_BUDGET'):
            self.assertIn('          HEPTA_HIA_' + component + '_COLD_REPORT: ${{ runner.temp }}/hia-cold.json',
                          step(name))
        self.assertIn('tests.test_hia_worker_native_helpers.WorkerHelperSourceTests',
                      script('Core source and independent reference controls'))

    def test_actual_failure_archive_runs_after_cold_failure_without_continuing_test_steps(self):
        lines = step('Preserve actual cold failure and stage evidence')
        self.assertIn('        if: always()', lines)
        self.assertIn('          include-hidden-files: true', lines)
        self.assertIn('          if-no-files-found: error', lines)
        source = WORKFLOW.read_text()
        self.assertNotIn('continue-on-error', source)
        self.assertIn('--output "$RUNNER_TEMP/hia-cold.json"', source)
        for path in ['hia-cold.json', 'hia-cold.cold/', 'hia-language.json', 'hia-language.assertions.json',
                     'hia-language.evidence/', 'hia-nominal-fixture/',
                     'hia-module-projects/', 'hia-journal-callers.json']:
            self.assertIn('            ${{ runner.temp }}/' + path, lines)
        self.assertLess(source.index('tools/replay_hia_selfhost_cold.py'),
                        source.index('      - name: Preserve actual cold failure and stage evidence'))

    def test_candidate_budget_ci_requires_complete_bundle_composition_and_zero_anomalies(self):
        name = 'Native candidate budgets and pinned state owner composition'
        self._assert_complete_native_ci(name, 'PYCANDIDATE')
        self.assertIn("loadTestsFromName('tests.test_hia_candidate_budget_native')", script(name))
        self.assertIn('          HEPTA_HIA_CANDIDATE_BUDGET_COLD_REPORT: ${{ runner.temp }}/hia-cold.json',
                      step(name))
        self.assertIn('          HEPTA_HIA_CANDIDATE_BUDGET_EVIDENCE: ${{ runner.temp }}/hia-candidate-budget',
                      step(name))
        self.assertIn('tests.test_hia_candidate_budget_native.CandidateBudgetSourceTests',
                      script('Core source and independent reference controls'))


    def test_original_core_caller_inventories_match_complete_loaded_tests(self):
        modules = (
            'tests.test_hia_program_native', 'tests.test_hia_program_native_review',
            'tests.test_hia_machine_lowering_edges', 'tests.test_hia_native_byte_abi',
        )
        # Loading names does not execute setUpClass or any native test body.
        def flatten(suite):
            for item in suite:
                if isinstance(item, unittest.TestSuite):
                    yield from flatten(item)
                else:
                    yield item.id()
        loader = unittest.TestLoader()
        loaded = list(flatten(loader.loadTestsFromNames(modules)))
        self.assertEqual(loader.errors, [])
        self.assertEqual(len(loaded), 60)
        self.assertEqual(len(set(loaded)), 60)
        # The merged deadline and sealed-loader regressions are actual callers,
        # not replacement counts or permission to omit any earlier method.
        required_regressions = (
            'tests.test_hia_program_native.DirectObjectTests.test_actual_cleanup_error_preserves_failure_and_closes_publication_fd',
            'tests.test_hia_program_native.DirectObjectTests.test_actual_post_close_changes_are_not_withdrawn_as_our_output',
            'tests.test_hia_program_native.DirectObjectTests.test_actual_receipt_and_cleanup_deadlines_cover_v8_v9_outputs',
            'tests.test_hia_program_native.DirectObjectTests.test_actual_selected_native_tail_has_no_hosted_withdrawal_fallback',
            'tests.test_hia_program_native.DirectObjectTests.test_actual_staged_withdrawal_refusal_is_not_retried_after_cleanup',
            'tests.test_hia_program_native.DirectObjectTests.test_object_build_within_caller_deadline_preserves_exact_bytes',
            'tests.test_hia_program_native.DirectObjectTests.test_object_deadline_expiry_after_publication_withdraws_own_output',
            'tests.test_hia_program_native.DirectObjectTests.test_object_deadline_expiry_during_inspection_prevents_publication',
            'tests.test_hia_program_native.DirectObjectTests.test_object_deadline_expiry_during_real_reemission_prevents_publication',
            'tests.test_hia_native_byte_abi.ByteABINativeTests.test_byte_runner_executes_checked_bytes_after_same_inode_replacement',
        )
        for identity in required_regressions:
            self.assertIn(identity, loaded)
        expected_group = ast.parse(
            "('original-core', CORE_MODULES, 60, CORE_IDS, True)",
            mode='eval').body
        for family in ('machine_object', 'byte_wrapper', 'core_emitter', 'core_lowering'):
            with self.subTest(family=family):
                path = ROOT / ('tools/qualify_hia_' + family + '_callers.py')
                tree = ast.parse(path.read_text())
                assignments = {
                    node.targets[0].id: ast.literal_eval(node.value)
                    for node in tree.body
                    if isinstance(node, ast.Assign) and len(node.targets) == 1
                    and isinstance(node.targets[0], ast.Name)
                    and node.targets[0].id in ('CORE_MODULES', 'CORE_IDS')
                }
                self.assertEqual(assignments['CORE_MODULES'], modules)
                self.assertEqual(assignments['CORE_IDS'], loaded)
                denominators = [
                    ast.literal_eval(value)
                    for node in ast.walk(tree) if isinstance(node, ast.Dict)
                    for key, value in zip(node.keys, node.values)
                    if isinstance(key, ast.Constant)
                    and key.value == 'original_core_denominator'
                ]
                self.assertEqual(denominators, [60])
                groups = [
                    node for node in ast.walk(tree)
                    if isinstance(node, ast.Tuple) and node.elts
                    and isinstance(node.elts[0], ast.Constant)
                    and node.elts[0].value == 'original-core'
                ]
                self.assertEqual(len(groups), 1)
                self.assertEqual(ast.dump(groups[0]), ast.dump(expected_group))


if __name__ == '__main__':
    unittest.main()

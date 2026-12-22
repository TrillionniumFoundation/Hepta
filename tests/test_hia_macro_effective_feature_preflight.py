"""No-model metadata admission and actual authored-fixture launch controls."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile
import unittest

from tools.hia_agent_codex_transport import run_owned
from tools.hia_macro_exec_adapter import (DISABLED_FEATURES, ENABLED_DEPENDENCIES,
    EFFECTIVE_PROFILE, EFFECTIVE_SCHEMA, EXACT_SKIP_SKILL_WARNING, FROZEN_0172_PROFILE,
    assess_effective_preflight, assess_feature_tables, effective_config_receipt,
    feature_metadata_command, parse_feature_table, requested_feature_states, restrictions)
from tools.hia_macro_multistep_provider import (RESPONSE_SCHEMA, StructuredProvider,
    command, encoded, parse_stream, validate_launch)
from tools.prepare_hia_macro_effective_launcher import prepare, EffectivePreflightRejected

ROOT = Path(__file__).resolve().parents[1]
PROFILES = ROOT / 'benchmarks/hia_macro_multistep/provider_profiles'
MODEL = 'authored-non-provider-fixture-selector'
VERSION = b'codex-cli 9.9.9-authored-fixture\n'


def table(rows):
    return ''.join(name + '\t' + value['stage'] + '\t' + str(value['enabled']).lower() + '\n'
        for name, value in sorted(rows.items())).encode()


def authored_tables():
    before = {name: {'stage': 'stable', 'enabled': not wanted}
        for name, wanted in requested_feature_states().items()}
    before['authored_inventory_entry'] = {'stage': 'stable', 'enabled': False}
    after = deepcopy(before)
    for name, wanted in requested_feature_states().items():
        after[name]['enabled'] = wanted
    return table(before), table(after)


def inputs(root, *, before=None, after=None, version=VERSION, refuse_flags=False):
    default, effective = authored_tables()
    before = default if before is None else before
    after = effective if after is None else after
    cli = root / 'codex'
    # All program paths, stdout and identity are synthetic fixtures. Even the
    # exec branch prints a non-provider object, without a network/model call.
    source = ('#!/usr/bin/python3\nimport json,os,sys\n'
        'args=sys.argv[1:]\n'
        'if args==["--version"]: sys.stdout.buffer.write(' + repr(version) + ')\n'
        'elif args[:2]==["features","list"]:\n'
        ' if ' + repr(refuse_flags) + ': sys.stderr.write("authored fixture: unsupported --ignore-user-config\\n"); sys.exit(2)\n'
        ' if args[2:]==["--ignore-user-config","--color","never"]: sys.stdout.buffer.write(' + repr(before) + ')\n'
        ' elif args[2:]==' + repr(feature_metadata_command(str(cli), 'effective')[3:]) + ': sys.stdout.buffer.write(' + repr(after) + ')\n'
        ' else: sys.stderr.write("authored fixture: unexpected metadata argv\\n"); sys.exit(3)\n'
        'else:\n'
        ' open(' + repr(str(root / 'AUTHORED-FIXTURE-EXECUTED')) + ',"x").write("fixture only")\n'
        ' print(json.dumps({"authored_non_provider_fixture":True,"pid":os.getpid(),"argv":sys.argv}))\n')
    cli.write_text(source)
    cli.chmod(0o700)
    host = root / 'codex-code-mode-host'
    host.write_bytes(b'authored identity fixture; never executed')
    host.chmod(0o700)
    reg, features, observed_version = root / 'REGISTRATION.json', root / 'features.stdout', root / 'version.stdout'
    reg.write_bytes(encoded({'tasks': [{'id': 'task' + str(i), 'purpose': 'heldout'} for i in range(6)]}) + b'\n')
    features.write_bytes(before)
    observed_version.write_bytes(version)
    return reg, features, observed_version, cli


def binding(root, *, baseline_profile='v3', **kwargs):
    reg, features, version, cli = inputs(root, **kwargs)
    return prepare(reg, features, root / 'launcher', real_cli=cli, model=MODEL,
        campaign_root=root / 'campaign', cli_version_path=version, baseline_profile=baseline_profile)


class FeatureTableTests(unittest.TestCase):
    def test_original_0159_observation_refuses_ten_missing_and_enabled_unified_exec(self):
        before = (PROFILES / 'codex_0159_2_default_features.stdout').read_bytes()
        after = (PROFILES / 'codex_0159_2_requested_features.stdout').read_bytes()
        self.assertEqual(sha256(before).hexdigest(), 'b11fdfa3000a4efdc8124041dadb446d584c0c34a42970b6eb26f78b5e622eda')
        self.assertEqual(sha256(after).hexdigest(), '4f0396122255283ccd1b446a621b5cd9619a0d45f675acfaf83bac510c086f90')
        report = assess_feature_tables(before, after)
        self.assertEqual(report['status'], 'REFUSED')
        self.assertEqual(report['registered_feature_count'], 152)
        self.assertEqual(report['effective_feature_count'], 152)
        self.assertEqual(report['missing_required_features'], [
            'agent_message_board_mcp', 'apps_early_resource_discovery', 'browser_annotation_api',
            'code_mode_host_grpc', 'code_mode_tool_search', 'executor_capability_discovery_v2',
            'incremental_exec_tools', 'multi_agent_v2_dynamic_tools', 'plugin_discovery_prefetch', 'runtime_agent_instances'])
        self.assertEqual(report['state_mismatches'], [{'feature': 'unified_exec', 'requested': False,
            'observed': True, 'basis': 'required restriction/dependency'}])
        self.assertEqual(report['unknown_effective_features'], [])
        self.assertEqual(report['model_calls'], 0)
        self.assertFalse(report['provider_compatibility_qualified'])
        self.assertFalse(report['complete_capability_isolation_attested'])

    def test_malformed_duplicate_empty_nonbytes_and_invalid_utf8_refuse(self):
        values = (b'', b'\xff', b'feature stable false\nfeature stable false\n',
            b'feature stable 0\n', b'feature stable false\n\n', b'x' * 65537, 'feature stable false\n',
            b'feature\x00 stable false\n')
        for raw in values:
            with self.subTest(raw=repr(raw[:50])), self.assertRaises((ValueError, UnicodeError)):
                parse_feature_table(raw)

    def test_matching_complete_authored_inventory_admits_metadata_only(self):
        report = assess_feature_tables(*authored_tables())
        self.assertEqual(report['status'], 'ADMITTED_METADATA')
        self.assertTrue(report['metadata_admission_only'])
        self.assertFalse(report['complete_capability_isolation_attested'])

    def test_each_required_absence_is_missing_and_never_false(self):
        before, after = authored_tables()
        for name in requested_feature_states():
            rows = parse_feature_table(after)
            del rows[name]
            with self.subTest(name=name):
                report = assess_feature_tables(before, table(rows))
                self.assertEqual(report['status'], 'REFUSED')
                self.assertIn(name, report['missing_required_features'])

    def test_each_restriction_or_dependency_wrong_state_refuses(self):
        before, after = authored_tables()
        for name, wanted in requested_feature_states().items():
            rows = parse_feature_table(after)
            rows[name]['enabled'] = not wanted
            with self.subTest(name=name):
                report = assess_feature_tables(before, table(rows))
                self.assertEqual(report['status'], 'REFUSED')
                self.assertEqual(report['state_mismatches'][0]['feature'], name)

    def test_unknown_missing_unrequested_stage_and_unrequested_state_are_reported(self):
        before, after = authored_tables()
        for variant in ('unknown', 'missing', 'stage', 'state'):
            rows = parse_feature_table(after)
            if variant == 'unknown': rows['new_unregistered_feature'] = {'stage': 'stable', 'enabled': False}
            elif variant == 'missing': del rows['authored_inventory_entry']
            elif variant == 'stage': rows['authored_inventory_entry']['stage'] = 'experimental'
            else: rows['authored_inventory_entry']['enabled'] = True
            with self.subTest(variant=variant):
                self.assertEqual(assess_feature_tables(before, table(rows))['status'], 'REFUSED')

    def test_v3_does_not_treat_removed_required_feature_as_usable(self):
        before, after = authored_tables()
        b, a = parse_feature_table(before), parse_feature_table(after)
        b['unified_exec']['stage'] = a['unified_exec']['stage'] = 'removed'
        self.assertIn('unified_exec', assess_feature_tables(table(b), table(a))['unavailable_required_features'])


@unittest.skipUnless(sys.platform == 'linux', 'owned metadata custody uses Linux waitid')
class EffectiveAdmissionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = tempfile.TemporaryDirectory()
        cls.root = Path(cls.directory.name)
        cls.binding = binding(cls.root)

    @classmethod
    def tearDownClass(cls):
        cls.directory.cleanup()

    def test_real_metadata_fixture_three_processes_and_all_flags_preserved(self):
        config = self.binding['configuration']
        self.assertEqual(config['schema'], EFFECTIVE_SCHEMA)
        self.assertEqual(self.binding['profile'], EFFECTIVE_PROFILE)
        self.assertEqual(effective_config_receipt(config)['status'], 'ADMITTED_METADATA')
        self.assertEqual(self.binding['model_calls'], 0)
        self.assertFalse((self.root / 'AUTHORED-FIXTURE-EXECUTED').exists())
        self.assertFalse((self.root / 'campaign').exists())
        originals = config['effective_feature_preflight']['observations']
        for kind, original in originals.items():
            self.assertEqual(original['process']['argv'], feature_metadata_command(str(self.root / 'codex'), kind))
            self.assertEqual(original['process']['wall_limit_seconds'], 12)
            self.assertTrue(original['process']['leader_reaped'])
            self.assertTrue(original['process']['cleanup_confirmed'])
        self.assertEqual(originals['effective']['process']['argv'][3:], restrictions(config))
        StructuredProvider(self.binding['launcher']['path'], MODEL,
            warnings=[EXACT_SKIP_SKILL_WARNING], launcher_binding=self.binding)

    def test_forged_pass_does_not_override_failed_process_or_observed_policy(self):
        for field, value in (('returncode', 7), ('returncode', False), ('cleanup_confirmed', False),
                ('streams_complete', False), ('leader_reaped', 1), ('wall_limit_seconds', 13),
                ('wall_ns', 12 * 10**9 + 1), ('status', 'deadline'),
                ('ownership_confirmed', False), ('ownership_uncertain', True)):
            config = deepcopy(self.binding['configuration'])
            config['effective_feature_preflight']['observations']['effective']['process'][field] = value
            config['effective_feature_admission'] = assess_effective_preflight(config)
            with self.subTest(field=field, value=value), self.assertRaisesRegex(ValueError, 'preflight refused'):
                effective_config_receipt(config)

    def test_all_actual_metadata_flags_and_stream_hashes_are_bound(self):
        for variant in ('delete-flag', 'delete-ignore-config', 'stderr', 'hash', 'path', 'version', 'table'):
            config = deepcopy(self.binding['configuration'])
            preflight = config['effective_feature_preflight']
            observed = preflight['observations']['effective']
            if variant == 'delete-flag': del observed['process']['argv'][-2:]
            elif variant == 'delete-ignore-config': observed['process']['argv'].remove('--ignore-user-config')
            elif variant == 'stderr': observed['stderr_utf8'] = 'unexpected metadata warning\n'
            elif variant == 'hash': observed['process']['files']['stdout.raw']['sha256'] = '0' * 64
            elif variant == 'path': observed['process']['files']['stdout.raw']['path'] = '/unrelated/stdout.raw'
            elif variant == 'version': preflight['observations']['version']['stdout_utf8'] = 'codex-cli 9.9.8\n'
            else: preflight['observations']['default']['stdout_utf8'] += 'new stable false\n'
            config['effective_feature_admission'] = assess_effective_preflight(config)
            with self.subTest(variant=variant), self.assertRaises(ValueError):
                restrictions(config)

    def test_identity_originals_removed_or_changed_are_not_admitted(self):
        for phase in ('identities_before', 'identities_after'):
            for label in ('real_cli', 'host_dependency_identity'):
                config = deepcopy(self.binding['configuration'])
                config['effective_feature_preflight'][phase][label]['sha256'] = '0' * 64
                with self.subTest(phase=phase, label=label), self.assertRaises(ValueError):
                    effective_config_receipt(config)
        for field in ('effective_feature_preflight', 'effective_feature_admission', 'model'):
            config = deepcopy(self.binding['configuration'])
            del config[field]
            with self.subTest(field=field), self.assertRaises(ValueError):
                restrictions(config)

    def test_all_old_restrictions_model_round_and_typed_claims_remain_required(self):
        for name in DISABLED_FEATURES:
            config = deepcopy(self.binding['configuration'])
            config['disabled_features'].remove(name)
            with self.subTest(name=name), self.assertRaises(ValueError):
                restrictions(config)
        for field, value in (('model', ''), ('model', '-fallback'), ('max_rounds', True),
                ('max_rounds', 4), ('enabled_dependencies', []), ('registered_startup_warnings', [])):
            config = deepcopy(self.binding['configuration'])
            config[field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                restrictions(config)
        for field, value in (('model_calls', False), ('metadata_admission_only', 1),
                ('provider_compatibility_qualified', True), ('complete_capability_isolation_attested', True)):
            config = deepcopy(self.binding['configuration'])
            config['effective_feature_admission'][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                restrictions(config)


@unittest.skipUnless(sys.platform == 'linux', 'owned metadata/fixture exec uses Linux waitid')
class EffectiveLauncherTests(unittest.TestCase):
    def test_complete_inventory_wrong_effective_state_or_unknown_feature_refuses_real_preparation(self):
        before, after = authored_tables()
        for change in ('unified-exec-true', 'unknown-feature'):
            rows = parse_feature_table(after)
            if change == 'unified-exec-true': rows['unified_exec']['enabled'] = True
            else: rows['new_unregistered_feature'] = {'stage': 'stable', 'enabled': False}
            with self.subTest(change=change), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                with self.assertRaises(EffectivePreflightRejected) as caught:
                    binding(root, before=before, after=table(rows))
                features = caught.exception.report['admission']['features']
                self.assertEqual(features['missing_required_features'], [])
                self.assertEqual(features['status'], 'REFUSED')
                self.assertFalse((root / 'launcher/codex_exec_v5.py').exists())
                self.assertFalse((root / 'launcher/BINDING.json').exists())
                self.assertFalse((root / 'AUTHORED-FIXTURE-EXECUTED').exists())

    def test_v4_baseline_retains_full_frozen_metadata_and_both_removed_false_flags(self):
        before = (PROFILES / 'codex_0172_alpha2_features.stdout').read_bytes()
        rows = parse_feature_table(before)
        for name, wanted in requested_feature_states().items(): rows[name]['enabled'] = wanted
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            registered = binding(root, before=before, after=table(rows),
                version=b'codex-cli 0.172.0-alpha.2\n', baseline_profile=FROZEN_0172_PROFILE)
            config = registered['configuration']
            self.assertEqual(config['effective_feature_preflight']['registered_features_stdout_utf8'].encode(), before)
            self.assertEqual(config['effective_feature_admission']['features']['registered_feature_count'], 226)
            for name in ('plugin_discovery_prefetch', 'code_mode_host_grpc'):
                self.assertIn('features.' + name + '=false', restrictions(config))
            self.assertFalse((root / 'AUTHORED-FIXTURE-EXECUTED').exists())

    def test_recorded_0159_values_replayed_by_fixture_refuse_without_launcher_or_model(self):
        # Only the table bytes are real history. This process is an authored
        # fixture, and is never represented as another real CLI observation.
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            before = (PROFILES / 'codex_0159_2_default_features.stdout').read_bytes()
            after = (PROFILES / 'codex_0159_2_requested_features.stdout').read_bytes()
            with self.assertRaises(EffectivePreflightRejected) as caught:
                binding(root, before=before, after=after, version=b'codex-cli 0.159.2\n')
            self.assertEqual(caught.exception.report['admission']['status'], 'REFUSED')
            self.assertEqual(len(caught.exception.report['admission']['features']['missing_required_features']), 10)
            self.assertFalse((root / 'launcher/BINDING.json').exists())
            self.assertFalse((root / 'launcher/codex_exec_v5.py').exists())
            self.assertFalse((root / 'AUTHORED-FIXTURE-EXECUTED').exists())
            for kind in ('version', 'default', 'effective'):
                self.assertTrue((root / 'launcher' / ('metadata-' + kind) / 'PROCESS.json').exists())

    def test_cli_without_same_policy_view_refuses_without_deleting_flags_or_retry(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaises(EffectivePreflightRejected) as caught:
                binding(root, refuse_flags=True)
            report = caught.exception.report
            self.assertEqual(report['attempted_metadata_commands'], ['version', 'default'])
            self.assertEqual(report['not_started_metadata_commands'], ['effective'])
            process = json.loads((root / 'launcher/metadata-default/PROCESS.json').read_bytes())
            self.assertEqual(process['returncode'], 2)
            self.assertIn('--ignore-user-config', process['argv'])
            self.assertFalse((root / 'launcher/BINDING.json').exists())
            self.assertFalse((root / 'launcher/codex_exec_v5.py').exists())
            self.assertFalse((root / 'AUTHORED-FIXTURE-EXECUTED').exists())

    def test_missing_model_refuses_before_any_metadata_command(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            reg, features, version, cli = inputs(root)
            with self.assertRaisesRegex(ValueError, 'explicit model'):
                prepare(reg, features, root / 'launcher', real_cli=cli, model=None,
                    campaign_root=root / 'campaign', cli_version_path=version)
            self.assertFalse((root / 'launcher').exists())

    def test_actual_fixture_exec_preserves_original_pid_argv_and_metadata_binding(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            registered = binding(root)
            output = root / 'campaign/provider-task0-ordinary-1'
            for name in ('cwd', 'state', 'logs'): (output / name).mkdir(parents=True)
            (output / 'response-schema.json').write_bytes(encoded(RESPONSE_SCHEMA) + b'\n')
            process = run_owned(command(registered['launcher']['path'], MODEL, 'low', output),
                output / 'cwd', output / 'transport', wall_seconds=5)
            self.assertEqual(process['returncode'], 0)
            self.assertTrue(process['cleanup_confirmed'])
            launch = json.loads((output / 'LAUNCH-ADAPTER.json').read_bytes())
            validate_launch(launch, process, registered)
            original = (output / 'transport/stdout.raw').read_bytes()
            observed = json.loads(original)
            self.assertTrue(observed['authored_non_provider_fixture'])
            self.assertEqual(observed['pid'], process['pid'])
            self.assertEqual(observed['argv'], launch['actual_exec_argv'])
            self.assertFalse(parse_stream(original, [EXACT_SKIP_SKILL_WARNING])['stream_valid'])
            for change in ('missing', 'forged'):
                changed = deepcopy(launch)
                if change == 'missing': del changed['registered_effective_feature_preflight']
                else: changed['registered_effective_feature_preflight']['provider_compatibility_qualified'] = True
                with self.subTest(change=change), self.assertRaises(ValueError):
                    validate_launch(changed, process, registered)

    def test_cli_and_host_drift_refuse_before_exec_and_receipt(self):
        for name in ('codex', 'codex-code-mode-host'):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                registered = binding(root)
                with (root / name).open('ab') as stream: stream.write(b'\n# observed drift\n')
                output = root / 'campaign/provider-task0-ordinary-1'
                (output / 'cwd').mkdir(parents=True)
                (output / 'response-schema.json').write_bytes(encoded(RESPONSE_SCHEMA) + b'\n')
                process = run_owned(command(registered['launcher']['path'], MODEL, 'low', output),
                    output / 'cwd', output / 'transport', wall_seconds=5)
                self.assertNotEqual(process['returncode'], 0)
                self.assertTrue(process['cleanup_confirmed'])
                self.assertFalse((output / 'LAUNCH-ADAPTER.json').exists())
                self.assertFalse((root / 'AUTHORED-FIXTURE-EXECUTED').exists())


if __name__ == '__main__':
    unittest.main()

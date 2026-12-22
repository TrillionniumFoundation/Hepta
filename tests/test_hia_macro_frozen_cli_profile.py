"""No-model v4 profile controls; executable fixtures are never real providers."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile
import unittest

from tools.hia_agent_codex_transport import run_owned
from tools.hia_macro_exec_adapter import (
    DISABLED_FEATURES, ENABLED_DEPENDENCIES, EXACT_SKIP_SKILL_WARNING,
    FROZEN_0172_PROFILE, FROZEN_0172_SCHEMA, FROZEN_0172_VERSION,
    FROZEN_0172_FEATURES_SHA256, FROZEN_0172_REMOVED,
    adapt, frozen_cli_profile, frozen_config_receipt, restrictions)
from tools.hia_macro_multistep_provider import (
    RESPONSE_SCHEMA, StructuredProvider, command, encoded, parse_stream, validate_launch)
from tools.prepare_hia_macro_launcher import prepare

ROOT = Path(__file__).resolve().parents[1]
FEATURES = (ROOT/'benchmarks/hia_macro_multistep/provider_profiles/codex_0172_alpha2_features.stdout').read_bytes()
MODEL = 'authored-test-selector-not-a-provider-qualification'


class FrozenMetadataTests(unittest.TestCase):
    def config(self):
        return {'schema':FROZEN_0172_SCHEMA,'model':MODEL,'max_rounds':3,
            'disabled_features':list(DISABLED_FEATURES),
            'enabled_dependencies':list(ENABLED_DEPENDENCIES),
            'registered_startup_warnings':[EXACT_SKIP_SKILL_WARNING],
            'feature_list_sha256':FROZEN_0172_FEATURES_SHA256,
            'frozen_cli_metadata':frozen_cli_profile(FROZEN_0172_VERSION,FEATURES)}

    def test_exact_complete_table_and_two_removed_false_features_admit_only_metadata(self):
        profile=frozen_cli_profile(FROZEN_0172_VERSION,FEATURES)
        self.assertEqual(profile['feature_count'],226)
        self.assertEqual(profile['removed_features_retained_as_false'],list(FROZEN_0172_REMOVED))
        self.assertEqual(profile['features_stdout_utf8'].encode(),FEATURES)
        self.assertTrue(profile['metadata_admission_only'])
        self.assertFalse(profile['provider_compatibility_qualified'])
        self.assertFalse(profile['complete_capability_isolation_attested'])
        self.assertEqual(sha256(FEATURES).hexdigest(),FROZEN_0172_FEATURES_SHA256)

    def test_cli_version_drift_missing_newline_or_type_reject(self):
        for value in (b'codex-cli 0.172.0-alpha.3\n',FROZEN_0172_VERSION.rstrip(),
                      b'',None,FROZEN_0172_VERSION.decode()):
            with self.subTest(value=value),self.assertRaisesRegex(ValueError,'CLI version'):
                frozen_cli_profile(value,FEATURES)

    def test_any_feature_change_duplicate_drop_reorder_or_whitespace_reject(self):
        rows=FEATURES.splitlines(keepends=True)
        variants=(FEATURES+b'new_feature stable false\n',b''.join(rows[:-1]),
            b''.join(reversed(rows)),FEATURES+rows[0],FEATURES.replace(b'  ',b' ',1))
        for value in variants:
            with self.subTest(bytes=len(value)),self.assertRaisesRegex(ValueError,'complete feature table'):
                frozen_cli_profile(FROZEN_0172_VERSION,value)

    def test_each_removed_false_to_true_or_stage_change_reject(self):
        for name in FROZEN_0172_REMOVED:
            rows=FEATURES.splitlines(keepends=True)
            index=next(i for i,row in enumerate(rows) if row.split()[0]==name.encode())
            for original,replacement in ((b'false',b'true'),(b'removed',b'stable ')):
                changed=rows[:]
                changed[index]=changed[index].replace(original,replacement)
                with self.subTest(name=name,replacement=replacement),self.assertRaises(ValueError):
                    frozen_cli_profile(FROZEN_0172_VERSION,b''.join(changed))

    def test_same_v3_argv_retains_every_original_restriction(self):
        config=self.config()
        old={key:value for key,value in config.items() if key!='frozen_cli_metadata'}
        old['schema']='hepta.hia.explicit-codex-launch-config.v3'
        self.assertEqual(restrictions(config),restrictions(old))
        for name in FROZEN_0172_REMOVED:
            self.assertIn('features.'+name+'=false',restrictions(config))
        self.assertIn('features.code_mode_host=true',restrictions(config))

    def test_removing_any_restriction_dependency_or_warning_refuses(self):
        original=self.config()
        for index in range(len(DISABLED_FEATURES)):
            config=deepcopy(original)
            del config['disabled_features'][index]
            with self.subTest(removed=DISABLED_FEATURES[index]),self.assertRaises(ValueError):
                restrictions(config)
        for field,value in (('enabled_dependencies',[]),('registered_startup_warnings',[]),
                ('registered_startup_warnings',[EXACT_SKIP_SKILL_WARNING,'another warning'])):
            with self.subTest(field=field),self.assertRaises(ValueError):
                restrictions({**original,field:value})

    def test_missing_model_or_original_round_bound_refuses(self):
        original=self.config()
        for model in (None,'',' ','-fallback','x'*129):
            with self.subTest(model=model),self.assertRaisesRegex(ValueError,'explicit model'):
                restrictions({**original,'model':model})
        absent={key:value for key,value in original.items() if key!='model'}
        with self.assertRaisesRegex(ValueError,'explicit model'):
            restrictions(absent)
        for rounds in (None,2,4,True,'3'):
            with self.subTest(rounds=rounds),self.assertRaisesRegex(ValueError,'three-round'):
                restrictions({**original,'max_rounds':rounds})

    def test_embedded_metadata_cannot_claim_provider_qualification_or_omit_originals(self):
        for field,value in (('provider_compatibility_qualified',True),
                ('provider_compatibility_qualified',0),('feature_count',225),('feature_count',226.0),
                ('version_stdout_utf8','codex-cli 0.172.0-alpha.1\n'),
                ('features_stdout_utf8',''),('removed_features_retained_as_false',[])):
            config=self.config()
            config['frozen_cli_metadata'][field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):
                restrictions(config)
        with self.assertRaises(ValueError):
            restrictions({**self.config(),'feature_list_sha256':'0'*64})


class FrozenLauncherTests(unittest.TestCase):
    def inputs(self,root):
        # This executable prints an explicit non-provider object. The frozen
        # metadata fixture tests admission and original exec custody only.
        cli=root/'codex'
        cli.write_text('#!/usr/bin/python3\nimport json,os,sys\n'
            'print(json.dumps({"authored_non_provider_fixture":True,"pid":os.getpid(),"argv":sys.argv}))\n')
        cli.chmod(0o700)
        (root/'codex-code-mode-host').write_bytes(b'authored host identity fixture; never invoked')
        (root/'codex-code-mode-host').chmod(0o700)
        reg=root/'REGISTRATION.json'
        reg.write_bytes(encoded({'tasks':[{'id':'task'+str(i),'purpose':'heldout'} for i in range(6)]})+b'\n')
        features=root/'features.stdout'
        features.write_bytes(FEATURES)
        version=root/'version.stdout'
        version.write_bytes(FROZEN_0172_VERSION)
        return reg,features,version,cli

    def binding(self,root):
        reg,features,version,cli=self.inputs(root)
        return prepare(reg,features,root/'launcher',real_cli=cli,model=MODEL,
            campaign_root=root/'campaign',profile=FROZEN_0172_PROFILE,cli_version_path=version)

    def test_default_v3_still_refuses_same_removed_features(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            reg,features,_,cli=self.inputs(root)
            for profile in (None,'v3'):
                kwargs={} if profile is None else {'profile':profile}
                with self.subTest(profile=profile),self.assertRaisesRegex(ValueError,'not a registered usable feature'):
                    prepare(reg,features,root/('out-'+str(profile)),real_cli=cli,model=MODEL,
                        campaign_root=root/'campaign',**kwargs)

    def test_v4_requires_explicit_version_profile_and_model_before_launcher_exists(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            reg,features,version,cli=self.inputs(root)
            variants=({'profile':FROZEN_0172_PROFILE},
                {'profile':'v3','cli_version_path':version},
                {'profile':'automatic','cli_version_path':version},
                {'profile':FROZEN_0172_PROFILE,'cli_version_path':version,'model':None})
            for index,extra in enumerate(variants):
                options={'model':MODEL,**extra}
                output=root/('refused-'+str(index))
                with self.subTest(index=index),self.assertRaises(ValueError):
                    prepare(reg,features,output,real_cli=cli,campaign_root=root/'campaign',**options)
                self.assertFalse((output/'BINDING.json').exists())
                self.assertFalse((output/'codex_exec_v4.py').exists())

    def test_prepared_binding_preserves_full_originals_and_does_not_launch_a_model(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            binding=self.binding(root)
            self.assertEqual(binding['configuration']['schema'],FROZEN_0172_SCHEMA)
            self.assertEqual(binding['model_calls'],0)
            self.assertFalse(binding['authorization_or_provider_compatibility_claim'])
            self.assertEqual((root/'launcher/FEATURES.stdout').read_bytes(),FEATURES)
            self.assertEqual((root/'launcher/CLI-VERSION.stdout').read_bytes(),FROZEN_0172_VERSION)
            provider=StructuredProvider(binding['launcher']['path'],MODEL,
                warnings=[EXACT_SKIP_SKILL_WARNING],launcher_binding=binding)
            self.assertEqual(provider.description()['launcher_binding'],binding)
            self.assertFalse((root/'campaign').exists())
            changed=deepcopy(binding)
            changed['configuration']['frozen_cli_metadata']['feature_count']=225
            with self.assertRaises(ValueError):
                StructuredProvider(binding['launcher']['path'],MODEL,
                    warnings=[EXACT_SKIP_SKILL_WARNING],launcher_binding=changed)

    @unittest.skipUnless(sys.platform=='linux','original owned-process admission uses Linux waitid')
    def test_real_fixture_exec_retains_original_pid_argv_and_no_tools_parser_rejection(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            binding=self.binding(root)
            output=root/'campaign/provider-task0-ordinary-1'
            for name in ('cwd','state','logs'):
                (output/name).mkdir(parents=True)
            (output/'response-schema.json').write_bytes(encoded(RESPONSE_SCHEMA)+b'\n')
            argv=command(binding['launcher']['path'],MODEL,'low',output)
            process=run_owned(argv,output/'cwd',output/'transport',wall_seconds=5)
            self.assertEqual(process['returncode'],0)
            self.assertTrue(process['cleanup_confirmed'])
            self.assertTrue(process['leader_reaped'])
            launch=json.loads((output/'LAUNCH-ADAPTER.json').read_bytes())
            validate_launch(launch,process,binding)
            response=json.loads((output/'transport/stdout.raw').read_bytes())
            self.assertTrue(response['authored_non_provider_fixture'])
            self.assertEqual(response['pid'],process['pid'])
            self.assertEqual(response['argv'],launch['actual_exec_argv'])
            self.assertEqual(launch['registered_frozen_cli_profile'],frozen_config_receipt(binding['configuration']))
            parsed=parse_stream((output/'transport/stdout.raw').read_bytes(),[EXACT_SKIP_SKILL_WARNING])
            self.assertFalse(parsed['stream_valid'])
            self.assertIsNone(parsed['usage'])
            for field in ('registered_frozen_cli_profile','host_dependency_observation'):
                changed=deepcopy(launch)
                del changed[field]
                with self.subTest(removed=field),self.assertRaises(ValueError):
                    validate_launch(changed,process,binding)
            for field,value in (('provider_compatibility_qualified',0),('feature_count',226.0)):
                changed=deepcopy(launch)
                changed['registered_frozen_cli_profile'][field]=value
                with self.subTest(retyped=field),self.assertRaises(ValueError):
                    validate_launch(changed,process,binding)
            changed=deepcopy(launch)
            index=changed['actual_exec_argv'].index('features.code_mode_host_grpc=false')
            del changed['actual_exec_argv'][index-1:index+1]
            with self.assertRaises(ValueError):
                validate_launch(changed,process,binding)

    @unittest.skipUnless(sys.platform=='linux','original owned-process admission uses Linux waitid')
    def test_cli_and_host_byte_drift_refuse_before_exec_receipt(self):
        for changed_name in ('codex','codex-code-mode-host'):
            with self.subTest(changed=changed_name),tempfile.TemporaryDirectory() as directory:
                root=Path(directory)
                binding=self.binding(root)
                with (root/changed_name).open('ab') as stream:
                    stream.write(b'\n# actual identity drift\n')
                output=root/'campaign/provider-task0-ordinary-1'
                (output/'cwd').mkdir(parents=True)
                (output/'response-schema.json').write_bytes(encoded(RESPONSE_SCHEMA)+b'\n')
                argv=command(binding['launcher']['path'],MODEL,'low',output)
                process=run_owned(argv,output/'cwd',output/'transport',wall_seconds=5)
                self.assertNotEqual(process['returncode'],0)
                self.assertTrue(process['cleanup_confirmed'])
                self.assertTrue(process['leader_reaped'])
                self.assertFalse((output/'LAUNCH-ADAPTER.json').exists())
                self.assertEqual((output/'transport/stdout.raw').read_bytes(),b'')


if __name__=='__main__':
    unittest.main()

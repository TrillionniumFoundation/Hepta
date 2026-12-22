"""Prepare an explicit v5 launcher only after bounded effective-feature checks.

The only commands run here are --version and features list. Model invocation
remains a separate, explicitly configured campaign action. Refused preparation
keeps the original processes/streams and never creates an executable launcher.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.hia_agent_codex_transport import identity, run_owned
from tools.hia_macro_exec_adapter import (DISABLED_FEATURES, ENABLED_DEPENDENCIES,
    EXACT_SKIP_SKILL_WARNING, EFFECTIVE_PROFILE, EFFECTIVE_SCHEMA, FEATURE_PREFLIGHT_SECONDS,
    FEATURE_TABLE_MAX_BYTES, FROZEN_0172_PROFILE, assess_effective_preflight,
    checked_bytes, feature_metadata_command, frozen_cli_profile, parse_feature_table, restrictions)
from tools.hia_macro_multistep_provider import RESPONSE_SCHEMA, encoded
from tools.qualify_hia_macro_campaign import _json, _new_file, _read_regular


class EffectivePreflightRejected(ValueError):
    def __init__(self, report):
        super().__init__('E_HIA_EFFECTIVE_FEATURE_PREFLIGHT: ' + report['reason'])
        self.report = report


def prepare(registration_path, feature_list_path, output, *, real_cli, model,
            campaign_root, cli_version_path, baseline_profile='v3'):
    """Run only normal metadata commands, keeping all original restrictions."""
    if baseline_profile not in {'v3', FROZEN_0172_PROFILE}:
        raise ValueError('explicit baseline profile required')
    if (type(model) is not str or not 1 <= len(model) <= 128 or model.strip() != model
            or not model or model.startswith('-')):
        raise ValueError('explicit model selector required before metadata preparation')
    version_raw = _read_regular(Path(cli_version_path), maximum=256)
    features_raw = _read_regular(Path(feature_list_path), maximum=FEATURE_TABLE_MAX_BYTES)
    parse_feature_table(features_raw)
    if baseline_profile == FROZEN_0172_PROFILE:
        frozen_cli_profile(version_raw, features_raw)
    registration_raw = _read_regular(Path(registration_path))
    registration = _json(registration_raw)
    tasks = [task['id'] for task in registration['tasks'] if task.get('purpose') != 'first-use']
    if (len(tasks) != 6 or len(set(tasks)) != 6
            or any(type(task) is not str or not task for task in tasks)):
        raise ValueError('original six distinct campaign tasks required')
    output = Path(output).resolve()
    output.mkdir(mode=0o700, exist_ok=False)
    start = time.monotonic_ns()
    cwd = output / 'metadata-cwd'
    cwd.mkdir(mode=0o700)
    _new_file(output / 'REGISTERED-CLI-VERSION.stdout', version_raw)
    _new_file(output / 'REGISTERED-FEATURES.stdout', features_raw)
    observations, attempted, completed = {}, [], []

    def refuse(reason, *, admission=None, error=None):
        report = {'schema': 'hepta.hia.effective-launcher-preparation.v1',
            'profile': EFFECTIVE_PROFILE, 'status': 'REFUSED', 'reason': reason,
            'admission': admission, 'error': error, 'model_calls': 0,
            'attempted_metadata_commands': list(attempted),
            'completed_metadata_commands': list(completed),
            'not_started_metadata_commands': [name for name in ('version', 'default', 'effective')
                if name not in attempted],
            'preparation_wall_ns': time.monotonic_ns() - start,
            'per_command_wall_seconds': FEATURE_PREFLIGHT_SECONDS,
            'launcher_created': False, 'binding_created': False,
            'configuration_modified': False, 'credential_files_opened_by_preparer': False,
            'provider_compatibility_qualified': False, 'complete_capability_isolation_attested': False}
        _new_file(output / 'PREFLIGHT.json', encoded(report) + b'\n')
        raise EffectivePreflightRejected(report)

    try:
        cli = identity(real_cli)
        host = identity(Path(cli['path']).with_name('codex-code-mode-host'))
        identities_before = {'real_cli': cli, 'host_dependency_identity': host}
        for value in identities_before.values():
            if checked_bytes(value['path'], value['sha256'], maximum=512 * 1024 * 1024) != value['bytes']:
                raise ValueError('metadata executable identity changed')
        for kind in ('version', 'default', 'effective'):
            attempted.append(kind)
            process = run_owned(feature_metadata_command(cli['path'], kind), cwd,
                output / ('metadata-' + kind), wall_seconds=FEATURE_PREFLIGHT_SECONDS,
                transport_limits={'stdout_limit_bytes': FEATURE_TABLE_MAX_BYTES,
                    'stderr_limit_bytes': FEATURE_TABLE_MAX_BYTES,
                    'max_jsonl_line_bytes': FEATURE_TABLE_MAX_BYTES})
            stdout = (output / ('metadata-' + kind) / 'stdout.raw').read_bytes()
            stderr = (output / ('metadata-' + kind) / 'stderr.raw').read_bytes()
            observations[kind] = {'process': process, 'stdout_utf8': stdout.decode('utf-8'),
                'stderr_utf8': stderr.decode('utf-8')}
            if (process.get('status') != 'exited' or type(process.get('returncode')) is not int
                    or process['returncode'] != 0 or process.get('leader_reaped') is not True
                    or process.get('streams_complete') is not True or process.get('cleanup_confirmed') is not True
                    or type(process.get('wall_ns')) is not int
                    or not 0 <= process['wall_ns'] <= FEATURE_PREFLIGHT_SECONDS * 10**9 or stderr):
                refuse('original metadata command did not complete cleanly: ' + kind)
            completed.append(kind)
        identities_after = {'real_cli': identity(cli['path']), 'host_dependency_identity': identity(host['path'])}
        adapter_source = (ROOT / 'tools/hia_macro_exec_adapter.py').read_bytes()
        config = {'schema': EFFECTIVE_SCHEMA, 'real_cli': cli, 'model': model,
            'campaign_root': str(Path(campaign_root).resolve()), 'task_ids': tasks, 'max_rounds': 3,
            'disabled_features': list(DISABLED_FEATURES), 'enabled_dependencies': list(ENABLED_DEPENDENCIES),
            'registered_startup_warnings': [EXACT_SKIP_SKILL_WARNING],
            'host_dependency_identity': host, 'feature_list_sha256': sha256(features_raw).hexdigest(),
            'response_schema_sha256': sha256(encoded(RESPONSE_SCHEMA) + b'\n').hexdigest(),
            'adapter_module_sha256': sha256(adapter_source).hexdigest(),
            'registration_sha256': sha256(registration_raw).hexdigest(),
            'effective_feature_preflight': {'schema': 'hepta.hia.effective-feature-preflight.v1',
                'baseline_profile': baseline_profile, 'cwd': str(cwd),
                'registered_version_stdout_utf8': version_raw.decode('utf-8'),
                'registered_features_stdout_utf8': features_raw.decode('utf-8'),
                'identities_before': identities_before, 'identities_after': identities_after,
                'observations': observations}}
        admission = assess_effective_preflight(config)
        _new_file(output / 'OBSERVATION.json', encoded(config['effective_feature_preflight']) + b'\n')
        if admission['status'] != 'ADMITTED_METADATA':
            refuse('requested/effective metadata did not satisfy the registered policy', admission=admission)
        config['effective_feature_admission'] = admission
        restrictions(config)
    except EffectivePreflightRejected:
        raise
    except (ValueError, OSError, KeyError, TypeError, UnicodeError) as exc:
        refuse('metadata preparation could not be qualified', error={'type': type(exc).__name__, 'message': str(exc)[:512]})
    launcher = output / 'codex_exec_v5.py'
    source = b'#!/usr/bin/python3 -I\n' + adapter_source + (
        '\nif __name__ == "__main__":\n    execute(' + repr(config) + ')\n').encode('utf-8')
    _new_file(launcher, source)
    launcher.chmod(0o700)
    binding = {'schema': 'hepta.hia.explicit-codex-binding.v2', 'profile': EFFECTIVE_PROFILE,
        'launcher': identity(launcher), 'underlying_cli': cli, 'configuration': config,
        'model_calls': 0, 'argv_adaptation_only': True, 'global_configuration_changed': False,
        'authorization_or_provider_compatibility_claim': False,
        'complete_capability_isolation_attested': False,
        'feature_admission_scope': 'preparation-time reported effective table under the unchanged requested policy; no live tool or provider qualification'}
    _new_file(output / 'BINDING.json', encoded(binding) + b'\n')
    _new_file(output / 'PREFLIGHT.json', encoded({'schema': 'hepta.hia.effective-launcher-preparation.v1',
        'profile': EFFECTIVE_PROFILE, 'status': 'ADMITTED_METADATA', 'admission': admission,
        'model_calls': 0, 'preparation_wall_ns': time.monotonic_ns() - start,
        'per_command_wall_seconds': FEATURE_PREFLIGHT_SECONDS,
        'launcher_created': True, 'binding_created': True, 'configuration_modified': False,
        'credential_files_opened_by_preparer': False, 'provider_compatibility_qualified': False,
        'complete_capability_isolation_attested': False}) + b'\n')
    return binding


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('registration', 'feature-list', 'cli-version-output', 'output', 'real-cli', 'model', 'campaign-root'):
        parser.add_argument('--' + name, required=True)
    parser.add_argument('--baseline-profile', choices=('v3', FROZEN_0172_PROFILE), default='v3')
    args = parser.parse_args()
    try:
        binding = prepare(args.registration, args.feature_list, args.output, real_cli=args.real_cli,
            model=args.model, campaign_root=args.campaign_root, cli_version_path=args.cli_version_output,
            baseline_profile=args.baseline_profile)
    except EffectivePreflightRejected as exc:
        print(json.dumps(exc.report, sort_keys=True))
        raise SystemExit(1)
    print(json.dumps({'status': 'ADMITTED_METADATA', 'launcher': binding['launcher'], 'model_calls': 0}, sort_keys=True))


if __name__ == '__main__':
    main()

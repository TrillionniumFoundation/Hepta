"""Pure argv admission plus a pinned, create-only v2 CLI exec adapter.

The generated executable contains this source and its explicit configuration.
Importing this module never invokes a CLI, reads credentials or changes config.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import time

LEGACY_DISABLED_FEATURES = (
    'apps','apps_early_resource_discovery','plugins','plugin_sharing','remote_plugin',
    'plugin_discovery_prefetch','hooks','shell_tool','shell_snapshot','shell_snapshot_v2',
    'unified_exec','unified_exec_tty','incremental_exec_tools','deferred_executor',
    'browser_use','browser_use_external','browser_use_full_cdp_access','browser_annotation_api',
    'computer_use','in_app_browser','in_app_local_automation','image_generation','view_image',
    'multi_agent','multi_agent_v2','multi_agent_v2_dynamic_tools','agent_message_board',
    'agent_message_board_mcp','runtime_agent_instances','memories','external_agent_memory_import',
    'goals','chronicle','skill_mcp_dependency_install','skill_search','tool_suggest',
    'workspace_dependencies','enable_mcp_apps','code_mode','code_mode_only','code_mode_host',
    'code_mode_host_grpc','code_mode_tool_search','artifact','request_permissions_tool',
    'executor_capability_discovery','executor_capability_discovery_v2','standalone_web_search')

# This stable host is a dependency of the selected CLI/model path. Disabling it
# produced an actual pre-turn failure. Keeping it available is not a claim that
# all tools/capabilities are absent; original tool items still fail the parser.
DISABLED_FEATURES = tuple(name for name in LEGACY_DISABLED_FEATURES if name != 'code_mode_host')
ENABLED_DEPENDENCIES = ('code_mode_host',)
EXACT_SKIP_SKILL_WARNING = (
    'Under-development features enabled: skip_host_skill_discovery. Under-development features '
    'are incomplete and may behave unpredictably. To suppress this warning, set '
    '`suppress_unstable_features_warning = true` in /root/.codex/config.toml.')

# A separate admission profile for one observed CLI release. The old v3
# preparer still rejects removed features. This profile retains every original
# false flag, including the two removed names; it never removes restrictions
# to make an unavailable provider path appear usable.
FROZEN_0172_PROFILE = 'codex-0.172.0-alpha.2-frozen-v4'
FROZEN_0172_SCHEMA = 'hepta.hia.explicit-codex-launch-config.v4'
FROZEN_0172_VERSION = b'codex-cli 0.172.0-alpha.2\n'
FROZEN_0172_FEATURES_SHA256 = 'bfa5ab8737d025d41142e6f7e67428a2d5848d3fafdb2e454441549a3acb483e'
FROZEN_0172_FEATURES_BYTES = 14843
FROZEN_0172_FEATURES_COUNT = 226
FROZEN_0172_REMOVED = ('plugin_discovery_prefetch', 'code_mode_host_grpc')


def frozen_cli_profile(version_raw, feature_raw):
    """Admit exact metadata bytes only; this does not invoke/qualify a model."""
    if type(version_raw) is not bytes or version_raw != FROZEN_0172_VERSION:
        raise ValueError('frozen v4 CLI version differs')
    if (type(feature_raw) is not bytes or len(feature_raw) != FROZEN_0172_FEATURES_BYTES
            or hashlib.sha256(feature_raw).hexdigest() != FROZEN_0172_FEATURES_SHA256):
        raise ValueError('frozen v4 complete feature table differs')
    registry = {}
    for line in feature_raw.decode('utf-8').splitlines():
        row = re.fullmatch(r'([a-z][a-z0-9_.]*)\s+(.+?)\s+(true|false)', line.strip())
        if row is None or row[1] in registry:
            raise ValueError('frozen v4 feature registry shape differs')
        registry[row[1]] = {'stage': row[2], 'enabled': row[3] == 'true'}
    if len(registry) != FROZEN_0172_FEATURES_COUNT:
        raise ValueError('frozen v4 complete feature count differs')
    for name in (*DISABLED_FEATURES, *ENABLED_DEPENDENCIES, 'skip_host_skill_discovery'):
        if name not in registry:
            raise ValueError('frozen v4 required feature is absent')
        if name in FROZEN_0172_REMOVED:
            if registry[name] != {'stage': 'removed', 'enabled': False}:
                raise ValueError('frozen v4 removed feature must remain false')
        elif registry[name]['stage'] == 'removed':
            raise ValueError('frozen v4 has another unavailable required feature')
    return {'schema': 'hepta.hia.frozen-cli-metadata.v1', 'profile': FROZEN_0172_PROFILE,
        'version_stdout_utf8': version_raw.decode('utf-8'),
        'features_stdout_utf8': feature_raw.decode('utf-8'),
        'version_stdout_sha256': hashlib.sha256(version_raw).hexdigest(),
        'feature_list_sha256': FROZEN_0172_FEATURES_SHA256,
        'feature_count': FROZEN_0172_FEATURES_COUNT,
        'removed_features_retained_as_false': list(FROZEN_0172_REMOVED),
        'metadata_admission_only': True, 'provider_compatibility_qualified': False,
        'complete_capability_isolation_attested': False}


def frozen_config_receipt(config):
    """Validate the whole embedded profile, returning its compact receipt."""
    metadata = config.get('frozen_cli_metadata')
    if (config.get('schema') != FROZEN_0172_SCHEMA or type(metadata) is not dict
            or type(metadata.get('version_stdout_utf8')) is not str
            or type(metadata.get('features_stdout_utf8')) is not str):
        raise ValueError('complete frozen v4 CLI metadata required')
    expected = frozen_cli_profile(metadata['version_stdout_utf8'].encode('utf-8'),
        metadata['features_stdout_utf8'].encode('utf-8'))
    if (metadata != expected or any(type(metadata[key]) is not type(value)
            for key,value in expected.items())
            or config.get('feature_list_sha256') != FROZEN_0172_FEATURES_SHA256):
        raise ValueError('frozen v4 CLI metadata binding differs')
    model = config.get('model')
    if (type(model) is not str or not 1 <= len(model) <= 128 or model.strip() != model
            or not model.strip() or model.startswith('-')):
        raise ValueError('frozen v4 explicit model selector required')
    if type(config.get('max_rounds')) is not int or config['max_rounds'] != 3:
        raise ValueError('frozen v4 original three-round bound required')
    return {key: value for key, value in expected.items()
        if key not in {'version_stdout_utf8', 'features_stdout_utf8'}}


def restrictions(config):
    legacy = config.get('schema') == 'hepta.hia.explicit-codex-launch-config.v2'
    if not legacy and config.get('schema') not in {
            'hepta.hia.explicit-codex-launch-config.v3', FROZEN_0172_SCHEMA}:
        raise ValueError('explicit launch policy version required')
    expected = LEGACY_DISABLED_FEATURES if legacy else DISABLED_FEATURES
    if config['disabled_features'] != list(expected):
        raise ValueError('registered feature restriction set differs')
    if not legacy and (config.get('enabled_dependencies') != list(ENABLED_DEPENDENCIES)
            or config.get('registered_startup_warnings') != [EXACT_SKIP_SKILL_WARNING]):
        raise ValueError('registered host dependency or exact startup warning differs')
    if config.get('schema') == FROZEN_0172_SCHEMA:
        frozen_config_receipt(config)
    argv = ['--ignore-user-config','--color','never']
    settings = ['approval_policy="never"','mcp_servers={}','plugins={}',
        'web_search="disabled"','project_doc_max_bytes=0','features.skip_host_skill_discovery=true']
    settings += ['features.' + name + '=false' for name in expected]
    if not legacy:
        settings += ['features.' + name + '=true' for name in ENABLED_DEPENDENCIES]
    for setting in settings:
        argv += ['-c',setting]
    return argv


def adapt(arguments, cwd, config):
    if config.get('schema') == FROZEN_0172_SCHEMA:
        frozen_config_receipt(config)
    prefix = ['exec','--json','--ephemeral','--sandbox','read-only','--skip-git-repo-check','--output-schema']
    if (len(arguments) != 17 or arguments[:7] != prefix or arguments[8] != '-c'
            or arguments[10] != '-c' or arguments[12:14] != ['-c','model_reasoning_effort="low"']
            or arguments[14:] != ['-m',config['model'],'-']):
        raise ValueError('only the exact registered v2 provider argv is admitted')
    cwd = Path(cwd)
    root = cwd.parent
    relative = root.relative_to(Path(config['campaign_root']))
    allowed = {'provider-' + task + '-' + arm + '-' + str(index)
        for task in config['task_ids'] for arm in ('fixed','greedy','ordinary','ndu') for index in (1,2,3)}
    if len(relative.parts) != 1 or relative.name not in allowed or cwd.name != 'cwd':
        raise ValueError('provider path is outside the one registered matrix')
    if arguments[7] != str(root / 'response-schema.json'):
        raise ValueError('response schema path differs')
    if arguments[9] != 'sqlite_home=' + json.dumps(str(root / 'state')):
        raise ValueError('provider state path differs')
    if arguments[11] != 'log_dir=' + json.dumps(str(root / 'logs')):
        raise ValueError('provider log path differs')
    return [config['real_cli']['path']] + arguments[:-1] + restrictions(config) + ['-'], root


def checked_bytes(path, expected_sha256, *, maximum):
    descriptor = os.open(path,os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(descriptor,'rb') as stream:
        before = os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode) or before.st_size > maximum:
            raise ValueError('registered input is not a bounded regular file')
        digest = hashlib.sha256()
        length = 0
        for chunk in iter(lambda:stream.read(1024*1024),b''):
            length += len(chunk)
            if length > maximum:
                raise ValueError('registered input grew beyond bound')
            digest.update(chunk)
        after = os.fstat(stream.fileno())
    state = lambda x:(x.st_dev,x.st_ino,x.st_size,x.st_mtime_ns,x.st_ctime_ns)
    if state(before) != state(after) or digest.hexdigest() != expected_sha256:
        raise ValueError('registered input identity drift')
    return before.st_size


def execute(config):
    if config.get('schema') not in {'hepta.hia.explicit-codex-launch-config.v3', FROZEN_0172_SCHEMA}:
        raise ValueError('legacy v2 restriction policy is retained only for original-byte verification')
    start = time.monotonic_ns()
    cwd = Path.cwd().resolve()
    actual,root = adapt(sys.argv[1:],cwd,config)
    if os.getpgrp() != os.getpid():
        raise ValueError('adapter must remain in the original owned new process group')
    cli = config['real_cli']
    size = checked_bytes(cli['path'],cli['sha256'],maximum=512*1024*1024)
    if size != cli['bytes']:
        raise ValueError('underlying CLI byte length changed')
    host = config['host_dependency_identity']
    if checked_bytes(host['path'],host['sha256'],maximum=512*1024*1024) != host['bytes']:
        raise ValueError('registered Code Mode host dependency changed')
    checked_bytes(root/'response-schema.json',config['response_schema_sha256'],maximum=65536)
    receipt = {'schema':'hepta.hia.explicit-codex-exec-adapter.v2',
        'role':'launch adapter, not underlying CLI binary','incoming_argv':sys.argv,
        'actual_exec_argv':actual,'actual_cli':cli,'cwd':str(cwd),
        'adapter_path':str(Path(__file__).resolve()),
        'adapter_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'adapter_module_sha256':config['adapter_module_sha256'],
        'host_dependency_observation':host,
        'host_dependency_scope':'exact existing binary checked before exec; this hash does not attest the CLI resolver or absence of host capabilities',
        'pid_before_exec':os.getpid(),'pgid_before_exec':os.getpgrp(),
        'capability_restrictions':restrictions(config),
        'registered_feature_list_sha256':config['feature_list_sha256'],
        'pre_exec_wall_ns':time.monotonic_ns()-start,
        'network_permissions_or_auth_files_modified':False,
        'new_process_group_created_by_adapter':False,
        'complete_capability_isolation_attested':False,
        'effective_config_scope':'registered names and exact requested per-invocation flags; provider actual tool inventory/config requires independent observation',
        'model_identity_scope':'requested selector; no response identity or weights attestation'}
    if config.get('schema') == FROZEN_0172_SCHEMA:
        receipt['registered_frozen_cli_profile'] = frozen_config_receipt(config)
    descriptor = os.open(root/'LAUNCH-ADAPTER.json',os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(descriptor,'w') as stream:
        json.dump(receipt,stream,sort_keys=True,indent=2)
        stream.write('\n');stream.flush();os.fsync(stream.fileno())
    os.execv(cli['path'],actual)

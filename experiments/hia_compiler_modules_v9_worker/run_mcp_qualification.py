#!/usr/bin/env python3
"""Observe the current v9 module compiler over real Rust MCP and SSH.

This additional experiment does not replace the existing complete pair gate.
It requires a fresh source-bound module installation and one explicit SSH
environment: the original disposable GitHub runner or a separately selected
existing same-user loopback connection, or an explicitly selected private
rootless loopback daemon. No generated object is invoked.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
from hashlib import sha1, sha256
import importlib.util
import inspect
import json
import os
from pathlib import Path
import pwd
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import traceback

FIXTURE_PATH = 'tests/hia_native_helper_mcp_integration.py'
OBSERVER_PATH = 'experiments/hia_compiler_modules_v9_worker/run_mcp_qualification.py'
CATALOG_SCHEMA = 'hepta.hia.agent-native-tool-catalog.v1'
CATALOG_TOOLS = frozenset(('hia_describe', 'hia_artifact', 'hia_read', 'hia_context',
    'hia_inspect', 'hia_candidate', 'hia_verify', 'hia_emit', 'hia_evaluate',
    'hia_adopt', 'hia_rollback', 'hia_slot_status'))
PROFILE = 'module-built-classic-v9-object-development-v1'
NATIVE_CORE_PROFILE = 'module-built-classic-v9-native-core-object-development-v1'
CAPACITY_V96_PROFILE = 'module-built-classic-v9-capacity-v96-object-development-v1'
CAPACITY_V96_NATIVE_CORE_PROFILE = 'module-built-classic-v9-capacity-v96-native-core-object-development-v1'
CAPACITY_V96_NATIVE_CORE_INSTALLATION_PROFILE = 'hia.current-v9-capacity-v96-module-native-core-compiler-linux-x86_64.v1'
CAPACITY_V97_PROFILE = 'module-built-classic-v9-capacity-v97-object-development-v1'
CAPACITY_V97_NATIVE_CORE_PROFILE = 'module-built-classic-v9-capacity-v97-native-core-object-development-v1'
CAPACITY_V97_NATIVE_CORE_INSTALLATION_PROFILE = 'hia.current-v9-capacity-v97-module-native-core-compiler-linux-x86_64.v1'
GENERATION_PROFILE = 'module-built-classic-v9-capacity-v97-generational-object-development-v1'
GENERATION_INSTALLATION_PROFILE = 'hia.current-v9-capacity-v97-generational-module-compiler-linux-x86_64.v1'
GENERATION_NATIVE_CORE_PROFILE = 'module-built-classic-v9-capacity-v97-generational-native-core-object-development-v1'
GENERATION_NATIVE_CORE_INSTALLATION_PROFILE = 'hia.current-v9-capacity-v97-generational-module-native-core-compiler-linux-x86_64.v1'
GENERATION_NATIVE_CORE_SCHEMA = 'hepta.audit.current-v9-capacity-v97-generation-native-core-installation.v1'
GENERATION_NATIVE_JSON_CORE_PROFILE = 'module-built-classic-v9-capacity-v97-generational-native-json-core-object-development-v1'
GENERATION_NATIVE_JSON_CORE_INSTALLATION_PROFILE = 'hia.current-v9-capacity-v97-generational-module-native-json-core-compiler-linux-x86_64.v1'
GENERATION_NATIVE_JSON_CORE_SCHEMA = 'hepta.audit.current-v9-capacity-v97-generation-native-json-core-installation.v1'
COMPLETE_CORE_BYTES = 1170914
COMPLETE_CORE_SHA256 = '9f64aa36469582c5dd8671c5f54d63aee9cd5ce52025a2577914eeeef7b5539e'
# Separate actual f8 capacity-v96 subject; the original five profile pins stay fixed.
CAPACITY_V96_COMPLETE_CORE_BYTES = 1170912
CAPACITY_V96_COMPLETE_CORE_SHA256 = '430ccaf221e6667d67612d7bcdc450b78af83299dda6ad449108a5f8c74ced44'
# New v97 canonical bytes require actual capture; no v96 pin is inherited.
CAPACITY_V97_COMPLETE_CORE_BYTES = 1170912
CAPACITY_V97_COMPLETE_CORE_SHA256 = '5c9153719bad39322172d5cf914edbe7a3a016bbbc308c29ab09cac29d636d0c'
COMPLETE_EXPORTS = ('f32', 'f66', 'f67', 'f92', 'f96', 'f97', 'f98', 'f99')
GITHUB_ENVIRONMENT = 'github-disposable-ssh-v1'
EXISTING_DEV_ENVIRONMENT = 'existing-dev-ssh-v1'
PRIVATE_LOCAL_ENVIRONMENT = 'private-local-ssh-v1'


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


GENERATION_PROFILES = (GENERATION_PROFILE, GENERATION_NATIVE_CORE_PROFILE, GENERATION_NATIVE_JSON_CORE_PROFILE)


def require_frozen_capacity_v97_core_reference():
    require(type(CAPACITY_V97_COMPLETE_CORE_BYTES) is int
            and 0 < CAPACITY_V97_COMPLETE_CORE_BYTES <= 8 << 20
            and type(CAPACITY_V97_COMPLETE_CORE_SHA256) is str
            and re.fullmatch(r'[0-9a-f]{64}', CAPACITY_V97_COMPLETE_CORE_SHA256) is not None,
            'capacity-v97 canonical reference is not frozen')


def publish_report(path, report, write_json, *, final=False):
    """Publish only complete, file-synced snapshots from the selected writer."""
    # close_transport() also checkpoints while final cleanup is pending. A
    # successful domain check alone must never publish a terminal qualification.
    if report['status'] == 'PASS':
        if not final:
            report = {**report, 'status': 'STARTED'}
        else:
            require(report.get('cleanup_errors') == [], 'successful cleanup required before PASS')
    with tempfile.TemporaryDirectory(prefix='.report-', dir=path.parent) as directory:
        staged = Path(directory) / path.name
        # New Runtime fixtures expose a compact encoder that retains all
        # observations and fsync. Keep the original final and older writer bytes.
        if not final and 'compact' in inspect.signature(write_json).parameters:
            write_json(staged, report, compact=True)
        else:
            write_json(staged, report)
        os.replace(staged, path)


def checked_wire_catalog(source_bytes, runtime_bytes, installed_sha256):
    """Bind the selected source catalogs to the actual Worker discovery.

    The caller has already checked both complete source trees against its exact
    commit arguments. A second historical digest here would strand an otherwise
    matching source pair whenever its catalog changes. Keep the byte equality,
    Worker pin and twelve-tool schema family as independent requirements.
    """
    require(type(source_bytes) is bytes and source_bytes
            and type(runtime_bytes) is bytes and source_bytes == runtime_bytes,
            'wire catalogs differ between the selected source trees')
    require(type(installed_sha256) is str and re.fullmatch(r'[0-9a-f]{64}', installed_sha256)
            and sha256(source_bytes).hexdigest() == installed_sha256,
            'wire catalog differs from the actual Worker installation')

    def unique_members(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, 'duplicate wire catalog member: ' + key)
            result[key] = value
        return result

    def invalid_number(value):
        raise RuntimeError('non-JSON wire catalog number: ' + value)

    catalog = json.loads(source_bytes, object_pairs_hook=unique_members,
                         parse_constant=invalid_number)
    require(type(catalog) is dict and catalog.get('schema') == CATALOG_SCHEMA
            and type(catalog.get('tools')) is list and len(catalog['tools']) == len(CATALOG_TOOLS),
            'current twelve-tool wire catalog schema required')
    names = []
    for tool in catalog['tools']:
        require(type(tool) is dict and type(tool.get('name')) is str
                and type(tool.get('description')) is str and tool['description']
                and type(tool.get('inputSchema')) is dict
                and type(tool.get('outputSchema')) is dict,
                'wire catalog tool definitions require complete input and output schemas')
        names.append(tool['name'])
    require(len(set(names)) == len(names) and set(names) == CATALOG_TOOLS,
            'wire catalog tool names differ from the current default family')
    return catalog


def check_published_hia_schemas(catalog, published_tools):
    """Require the live Rust MCP projection to retain every selected schema."""
    require(type(published_tools) is list and all(type(tool) is dict
            and type(tool.get('name')) is str for tool in published_tools),
            'actual Rust tools/list must contain named tool objects')
    hia_tools = [tool for tool in published_tools if tool['name'].startswith('hia_')]
    names = [tool['name'] for tool in hia_tools]
    require(len(names) == len(CATALOG_TOOLS) and set(names) == CATALOG_TOOLS,
            'actual Rust tools/list omitted or duplicated the selected HIA catalog')
    published = {tool['name']: tool for tool in hia_tools}
    for tool in catalog['tools']:
        for field in ('description', 'inputSchema', 'outputSchema'):
            # Canonical JSON also distinguishes bool/int and int/float schema
            # values, which Python container equality alone would conflate.
            expected = json.dumps(tool[field], sort_keys=True, allow_nan=False)
            actual = json.dumps(published[tool['name']].get(field), sort_keys=True, allow_nan=False)
            require(actual == expected,
                    'actual Rust tools/list changed ' + tool['name'] + '.' + field)


def load_fixture(runtime_source, expected):
    require(re.fullmatch(r'[0-9a-f]{40}', expected) is not None, 'full Runtime commit required')
    git = ['git', '--no-replace-objects', '-C', str(runtime_source)]
    require(subprocess.check_output([*git, 'rev-parse', 'HEAD'], text=True, timeout=15).strip() == expected,
            'Runtime checkout differs from the selected commit')
    path = runtime_source / FIXTURE_PATH
    require(path.resolve(strict=True) == path and path.is_file(), 'ordinary selected fixture required')
    raw = path.read_bytes()
    require(raw == subprocess.check_output([*git, 'show', expected + ':' + FIXTURE_PATH], timeout=15),
            'Runtime fixture differs from selected Git bytes')
    spec = importlib.util.spec_from_file_location('module_worker_runtime_fixture', path)
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    return helper, sha256(raw).hexdigest()


def experiment_import_inventory(root):
    """Also bind the namespace-package imports used by this new producer."""
    git = ['git', '--no-replace-objects', '-C', str(root)]
    entries = subprocess.check_output([*git, 'ls-tree', '-r', '-z', 'HEAD', '--', 'experiments'])
    tracked = {}
    for row in entries.split(b'\0'):
        if not row:
            continue
        metadata, name = row.split(b'\t', 1)
        mode, kind, blob = metadata.split(b' ')
        if kind == b'blob' and name.endswith(b'.py'):
            require(mode in (b'100644', b'100755'), 'ordinary tracked experiment source required')
            tracked[name.decode()] = blob.decode()
    directory = root / 'experiments'
    require(directory.is_dir() and not directory.is_symlink(), 'ordinary experiment namespace required')
    actual, pins = {}, {}
    for path in directory.rglob('*'):
        require(not path.is_symlink(), 'experiment import symlink refused')
        if path.is_dir():
            continue
        require(path.suffix.lower() not in ('.pyc', '.pyo', '.so', '.pyd'),
                'compiled experiment import shadow refused')
        if path.suffix == '.py':
            raw = path.read_bytes()
            name = path.relative_to(root).as_posix()
            actual[name] = sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
            pins[name] = sha256(raw).hexdigest()
    require(actual == tracked, 'experiment import source differs from exact Git tree')
    encoded = json.dumps(pins, sort_keys=True, separators=(',', ':')).encode()
    return {'files': len(pins), 'source_sha256': sha256(encoded).hexdigest()}


def checked_json_composition(policy, composition, generation, selected):
    """Check the actual outer JSON selection without granting another helper."""
    keys = {'schema', 'profile', 'manifest_sha256', 'source_map_sha256', 'qualification',
            'scope', 'native_core_installation', 'private_json_owner_descriptor_sha256', 'owner_binding'}
    require(type(selected) is dict and set(selected) == keys
            and selected['schema'] == GENERATION_NATIVE_JSON_CORE_SCHEMA
            and selected['profile'] == GENERATION_NATIVE_JSON_CORE_INSTALLATION_PROFILE
            and selected['qualification'] == 'development'
            and type(composition) is dict and type(generation) is dict
            and policy.same_json(selected['native_core_installation'], composition)
            and all(type(selected[name]) is str and re.fullmatch(r'[0-9a-f]{64}', selected[name])
                    for name in ('manifest_sha256', 'source_map_sha256',
                                 'private_json_owner_descriptor_sha256')),
            'explicit private JSON composition does not bind the selected M3 Core installation')
    scope = selected['scope']
    require(type(scope) is dict
            and all(scope.get(name) is False for name in (
                'default_selected', 'release_qualified', 'execution_authority',
                'json_environment_selectors', 'original_generation_records_rewritten',
                'retained_observation_restores_physical_custody', 'whole_worker_self_hosted',
                'general_refinement_proved', 'full_cold_qualification_inherited'))
            and all(type(scope.get(name)) is int and scope[name] == count for name, count in (
                ('native_json_owners', 2), ('native_core_owners', 1),
                ('baseline_m0_native_build_calls', 38), ('generation_native_calls', 175),
                ('generation_installation_native_calls', 16), ('core_native_compile_calls', 1),
                ('json_native_compile_calls', 2), ('worker_complete_compiler_object_executions', 0),
                ('raw_bytes_limit', 8 << 20), ('raw_nodes_limit', 262144),
                ('edit_depth_limit', 128), ('core_depth_limit', 64)))
            and scope.get('output_kinds') == ['object'] and scope.get('codegen_kinds') == ['canonical']
            and scope.get('primitive_schemas') == ['hepta.hia.program.v8', 'hepta.hia.program.v9']
            and scope.get('raw_artifact_callers') == ['agent_program', 'agent_candidate_import']
            and type(scope.get('hosted_boundaries')) is list
            and all(type(value) is str for value in scope['hosted_boundaries']),
            'private JSON selection changed its original lineage, input limits or object-only authority')
    counts = scope.get('successful_raw_intake_completed_calls')
    require(type(counts) is dict and counts == {'json_decode': 3, 'json_canonical': 1, 'core_admission': 1}
            and all(type(value) is int for value in counts.values()),
            'private JSON intake requires its original 3/1/1 completed owner calls')
    owners = selected['owner_binding']
    roles = {'json_decode_identity': 'hepta.hia.json-decode-native.v1',
             'json_canonical_identity': 'hepta.hia.json-canonical-native.v1',
             'core_admission_identity': 'hepta.hia.core-admission-native.v1'}
    require(type(owners) is dict and set(owners) == {*roles, 'compiler_sha256'}
            and owners['compiler_sha256'] == generation.get('linked_image_sha256')
            and type(owners['compiler_sha256']) is str
            and re.fullmatch(r'[0-9a-f]{64}', owners['compiler_sha256']) is not None,
            'private three-owner binding lost the actual M3 compiler')
    identity_fields = {'schema', 'host', 'manifest_path', 'manifest_sha256', 'source_sha256',
                       'image_path', 'image_sha256', 'compiler_sha256'}
    for role, schema in roles.items():
        identity = owners[role]
        require(type(identity) is dict and set(identity) == identity_fields
                and identity['schema'] == schema and identity['host'] == 'linux-x86_64-lp64'
                and all(type(identity[name]) is str and re.fullmatch(r'[0-9a-f]{64}', identity[name])
                        for name in ('manifest_sha256', 'source_sha256', 'image_sha256', 'compiler_sha256'))
                and identity['compiler_sha256'] == owners['compiler_sha256']
                and all(type(identity[name]) is str and Path(identity[name]).is_absolute()
                        and str(Path(identity[name])) == identity[name]
                        for name in ('manifest_path', 'image_path')),
                'private JSON owner identity is incomplete or belongs to another compiler: ' + role)
    require(policy.same_json({key: owners['core_admission_identity'][key] for key in (
                'schema', 'manifest_sha256', 'source_sha256', 'image_sha256', 'compiler_sha256')},
                composition.get('core_admission')),
            'private JSON intake uses a different Core owner from the single helper composition')
    return owners


def selected_profile(session, policy, manifest_pin, composition=None, generation=None, *,
                     generation_core=False, json_composition=None):
    require(type(generation_core) is bool, 'explicit M3 native Core selection required')
    if json_composition is not None:
        require(generation_core is True, 'private JSON requires its explicit actual M3 Core composition')
        checked_json_composition(policy, composition, generation, json_composition)
    if generation_core:
        require(type(composition) is dict and type(generation) is dict
                and composition.get('schema') == GENERATION_NATIVE_CORE_SCHEMA
                and composition.get('profile') == GENERATION_NATIVE_CORE_INSTALLATION_PROFILE
                and composition.get('qualification') == 'development'
                and policy.same_json(composition.get('module_installation'), generation)
                and type(composition.get('scope')) is dict
                and type(composition.get('core_admission')) is dict
                and type(generation.get('linked_image_sha256')) is str
                and re.fullmatch(r'[0-9a-f]{64}', generation['linked_image_sha256']) is not None
                and composition['core_admission'].get('compiler_sha256') == generation['linked_image_sha256'],
                'explicit native Core composition does not bind its actual M3 compiler')
        scope = composition['scope']
        require(all(scope.get(name) is False for name in ('default_selected', 'release_qualified',
                    'execution_authority', 'full_cold_qualification_inherited',
                    'original_generation_records_rewritten'))
                and all(type(scope.get(name)) is int and scope[name] == count for name, count in (
                    ('native_core_helpers', 1), ('baseline_m0_native_build_calls', 38),
                    ('generation_native_calls', 175), ('generation_installation_native_calls', 16),
                    ('core_native_compile_calls', 1), ('worker_complete_compiler_object_executions', 0)))
                and scope.get('output_kinds') == ['object'] and scope.get('codegen_kinds') == ['canonical'],
                'M3 native Core composition changed its original lineage or object-only authority')
    else:
        require(composition is None or generation is None, 'M3 and native Core are separate selections')
    compiler = session.read_json(session.manifest['profile_manifests']['compiler'])
    backend = session.read_json(session.manifest['profile_manifests']['backend'])
    producer = compiler.get('producer')
    require(type(producer) is dict and policy.same_json(producer, backend.get('producer'))
            and compiler.get('backend') == 'hia-selfhost'
            and producer['module_installation']['manifest_sha256'] == manifest_pin
            and producer['module_installation']['qualification'] == 'development'
            and producer['compiler_cold_report_sha256'] is None
            and backend.get('output_kinds') == ['object']
            and backend.get('core_schemas') == ['hepta.hia.program.v8', 'hepta.hia.program.v9']
            and all(backend.get(name) is False for name in ('evaluate_supported', 'adopt_supported',
                'rollback_supported', 'slot_status_supported', 'slot_invocation_supported')),
            'issued profiles do not bind the selected development object-only installation')
    if json_composition is None:
        require(producer.get('native_json_installation') is None,
                'private JSON installation requires its explicitly selected fifth profile')
    if generation is None:
        require(producer['module_installation']['profile'] == policy.PROFILE
                and producer['module_installation']['scope']['full_cold_qualification_passed'] is False
                and producer['module_installation']['scope']['ordinary_cold_gate_replaced'] is False,
                'issued profiles do not bind the selected development object-only installation')
    else:
        require(type(generation) is dict
                and generation.get('profile') == GENERATION_INSTALLATION_PROFILE
                and policy.same_json(producer['module_installation'], generation)
                and type(generation['scope']['generation']) is int and generation['scope']['generation'] == 3
                and generation['scope']['object_only_runtime'] is True
                and generation['scope']['execution_authority'] is False
                and generation['scope']['full_cold_qualification_inherited'] is False
                and type(generation['scope']['worker_complete_compiler_object_executions']) is int
                and generation['scope']['worker_complete_compiler_object_executions'] == 0
                and (generation_core or producer.get('native_core_installation') is None),
                'issued profiles do not bind the exact selected M3 lineage and object-only installation')
    if composition is not None:
        require(policy.same_json(producer.get('native_core_installation'), composition)
                and policy.same_json(producer['module_installation'], composition['module_installation'])
                and backend.get('native_core_admission') is True
                and backend.get('primitive_core_declaration_and_body_policy_owner') == 'HIA'
                and backend.get('hosted_primitive_core_declaration_and_body_policy') is False
                and backend.get('hosted_boundaries') == (json_composition if json_composition is not None
                    else composition)['scope']['hosted_boundaries'],
                'issued profiles do not bind the selected native Core composition')
    if json_composition is not None:
        require(policy.same_json(producer.get('native_json_installation'), json_composition)
                and backend.get('native_raw_core_json_intake') is True
                and backend.get('json_environment_selectors') is False
                and backend.get('private_json_owner_descriptor_sha256') ==
                    json_composition['private_json_owner_descriptor_sha256'],
                'issued profiles do not bind the exact private three-owner JSON composition')
    return {'compiler': compiler, 'backend': backend, 'producer': producer}


def operator_worker_pins(pins, composition):
    """Translate the actual installed helper identity into the module-only field."""
    fields = {'worker_sha256', 'backend_sha256', 'catalog_sha256'}
    expected = fields | ({'native_helpers_sha256'} if composition is not None else set())
    require(type(pins) is dict and set(pins) == expected
            and all(type(value) is str and re.fullmatch(r'[0-9a-f]{64}', value)
                    for value in pins.values()),
            'installation did not return exact current identities')
    if composition is None:
        return dict(pins)
    require(pins['native_helpers_sha256'] == composition['native_helpers_sha256'],
            'installed Core helper differs from the selected composition')
    return {**{name: pins[name] for name in fields},
            'selfhost_module_native_helpers_sha256': pins['native_helpers_sha256']}


def native_core_observations(session, admitted, built, encoded, program, composition, *,
                             capacity_v96=False, capacity_v97=False):
    """Bind the actual verification, emission and fresh encoding observations."""
    require(type(capacity_v96) is bool, 'explicit capacity-v96 Core observation selection required')
    require(type(capacity_v97) is bool, 'explicit capacity-v97 Core observation selection required')
    require(not (capacity_v96 and capacity_v97), 'capacity observation versions are mutually exclusive')
    if capacity_v97:
        require(type(composition) is dict
                and composition.get('profile') == CAPACITY_V97_NATIVE_CORE_INSTALLATION_PROFILE,
                'capacity-v97 observations require their exact native Core composition')
        from hepta.hia_module_compiler_v9_capacity_v97_core_producer import validate_observation
    elif (not capacity_v96 and type(composition) is dict
          and composition.get('profile') == GENERATION_NATIVE_CORE_INSTALLATION_PROFILE):
        require(composition.get('schema') == GENERATION_NATIVE_CORE_SCHEMA,
                'capacity-v97 M3 observations require their matching generation schema')
        from hepta.hia_module_compiler_v9_generation_core_producer import validate_observation
    elif capacity_v96:
        require(type(composition) is dict
                and composition.get('profile') == CAPACITY_V96_NATIVE_CORE_INSTALLATION_PROFILE,
                'capacity-v96 observations require their exact native Core composition')
        from hepta.hia_module_compiler_v9_capacity_v96_core_producer import validate_observation
    else:
        from hepta.hia_module_compiler_v9_core_producer import validate_observation
    evidence = session.read_json(admitted['checks'][0]['evidence_artifact'])
    require(evidence.get('core_admission_owner') == 'HIA'
            and evidence.get('core_sha256') == program.sha256
            and evidence.get('input_sha256') == program.input_sha256
            and evidence.get('canonical_bytes') == str(len(program.canonical_bytes)),
            'ordinary MCP verification lacks the complete original Core input')
    verified = evidence.get('module_native_core_admission')
    original = built['native_build']['producer_receipt']
    repeated = encoded['native_build']['producer_receipt']
    validate_observation(verified, program, composition)
    for receipt in (original, repeated):
        require(receipt.get('native_core_installation') == composition,
                'ordinary MCP compilation belongs to another native Core composition')
        validate_observation(receipt.get('native_core_admission'), program, composition)
    emitted = original['native_core_admission']
    rederived = repeated['native_core_admission']
    require((emitted['observation_scope'], emitted['invocation'])
            != (rederived['observation_scope'], rederived['invocation']),
            'fresh encoding rederivation reused an old native Core observation')
    return {'verification_evidence': evidence, 'emission': emitted, 'encoding': rederived,
            'retained_replay_is_new_native_execution': False}


def native_json_observations(session, imported, admitted, built, encoded, program,
                             candidate, artifact, composition):
    """Consume retained original raw calls and the fresh encoding producer."""
    from hepta.hia_module_core_json_intake import validate_intake
    owners = composition['owner_binding']
    raw, original_raw = session.read(candidate), session.read(artifact)
    require(raw == program.canonical_bytes and original_raw == program.canonical_bytes,
            'complete MCP subjects lost their original canonical source bytes')
    diagnostics = session.read_json(imported['diagnostics'])
    evidence = session.read_json(admitted['checks'][0]['evidence_artifact'])
    observations = (
        ('import', diagnostics.get('raw_core_intake_observation'), original_raw, artifact, 'agent_candidate_import'),
        ('verification', evidence.get('raw_core_intake_observation'), raw, candidate, 'agent_program'),
        ('emission', built.get('raw_core_intake_observation'), raw, candidate, 'agent_program'),
    )
    result, calls = {}, set()
    for label, observed, source, reference, caller in observations:
        validate_intake(observed, source, program.canonical_bytes, reference, owners)
        require(observed['caller_kind'] == caller,
                'private JSON observation lost its original artifact caller: ' + label)
        key = (observed['observation_scope'], observed['invocation'])
        require(key not in calls, 'distinct MCP calls reused a private JSON intake observation')
        calls.add(key)
        result[label + '_observation'] = observed
    for label, original in (('emission', built), ('encoding', encoded)):
        receipt = original['native_build']['producer_receipt']
        require(receipt.get('native_json_installation') == composition,
                'actual compiler receipt belongs to another private JSON composition: ' + label)
    result.update(private_json_owner_descriptor_sha256=composition['private_json_owner_descriptor_sha256'],
        owner_binding=deepcopy(owners), json_environment_selectors=False,
        encoding_producer_installation=deepcopy(encoded['native_build']['producer_receipt']['native_json_installation']),
        encoding_raw_intake_observation_retained=False,
        retained_replay_is_new_native_execution=False)
    return result


def generation_selection_refusals(selection, manifest, pin, *, hepta, output, environment, run_owned, records,
                                 native_core=False, native_json=False):
    """Exercise the original worker CLI admission; these are not MCP successes."""
    require(type(native_core) is bool and type(native_json) is bool and (not native_json or native_core),
            'explicit generational refusal selection required')
    selection.check()
    changed_pin = ('1' if pin[0] == '0' else '0') + pin[1:]
    if native_json:
        core, original = selection.core_selection, selection.module_selection
        cases = (
            ('m3-json-with-m3-core-manifest', GENERATION_NATIVE_JSON_CORE_PROFILE,
             str(selection.core_path), core.sha256, (), 'E_HIA_MODULE_GENERATION_JSON_INSTALLATION:'),
            ('m3-json-with-m3-manifest', GENERATION_NATIVE_JSON_CORE_PROFILE,
             str(core.module_path), original.sha256, (), 'E_HIA_MODULE_GENERATION_JSON_INSTALLATION:'),
            ('m3-json-with-m0-manifest', GENERATION_NATIVE_JSON_CORE_PROFILE,
             original.value['baseline_module_manifest'], original.value['baseline_module_manifest_sha256'],
             (), 'E_HIA_MODULE_GENERATION_JSON_INSTALLATION:'),
            ('m3-core-with-m3-json-manifest', GENERATION_NATIVE_CORE_PROFILE, str(manifest), pin,
             (), 'E_HIA_MODULE_GENERATION_CORE_INSTALLATION:'),
            ('m3-with-m3-json-manifest', GENERATION_PROFILE, str(manifest), pin,
             (), 'E_HIA_MODULE_GENERATION_INSTALLATION:'),
            ('m0-with-m3-json-manifest', PROFILE, str(manifest), pin, (), 'E_HIA_MODULE_V9_INSTALLATION:'),
            ('core-with-m3-json-manifest', NATIVE_CORE_PROFILE, str(manifest), pin,
             (), 'E_HIA_MODULE_V9_CORE_INSTALLATION:'),
            ('m3-json-with-stale-pin', GENERATION_NATIVE_JSON_CORE_PROFILE, str(manifest), changed_pin,
             (), 'E_HIA_MODULE_GENERATION_JSON_INSTALLATION:'),
            ('m3-json-with-external-helper', GENERATION_NATIVE_JSON_CORE_PROFILE, str(manifest), pin,
             ('--native-helpers-manifest', str(manifest), '--expected-native-helpers-sha256', pin),
             'module compiler selection is exclusive with other producer, helper, delivery and execution selections'),
            ('m3-json-with-execution', GENERATION_NATIVE_JSON_CORE_PROFILE, str(manifest), pin,
             ('--selfhost-execution-profile', 'selfhost-scalar-shared-execution-v1'),
             'module compiler selection is exclusive with other producer, helper, delivery and execution selections'),
            ('m3-json-with-hosted-producer', GENERATION_NATIVE_JSON_CORE_PROFILE, str(manifest), pin,
             ('--hosted-scalar-object-profile', 'hepta.hia.program.macos-arm64-scalar-object-hosted.v1'),
             'hosted scalar object selection is exclusive with native helpers and selfhost selections'),
        )
    elif native_core:
        original = selection.module_selection
        cases = (
            ('m3-core-with-m3-manifest', GENERATION_NATIVE_CORE_PROFILE,
             str(selection.module_path), original.sha256, (), 'E_HIA_MODULE_GENERATION_CORE_INSTALLATION:'),
            ('m3-core-with-m0-manifest', GENERATION_NATIVE_CORE_PROFILE,
             original.value['baseline_module_manifest'], original.value['baseline_module_manifest_sha256'],
             (), 'E_HIA_MODULE_GENERATION_CORE_INSTALLATION:'),
            ('m3-with-m3-core-manifest', GENERATION_PROFILE, str(manifest), pin,
             (), 'E_HIA_MODULE_GENERATION_INSTALLATION:'),
            ('m0-with-m3-core-manifest', PROFILE, str(manifest), pin, (), 'E_HIA_MODULE_V9_INSTALLATION:'),
            ('core-with-m3-core-manifest', NATIVE_CORE_PROFILE, str(manifest), pin,
             (), 'E_HIA_MODULE_V9_CORE_INSTALLATION:'),
            ('m3-core-with-stale-pin', GENERATION_NATIVE_CORE_PROFILE, str(manifest), changed_pin,
             (), 'E_HIA_MODULE_GENERATION_CORE_INSTALLATION:'),
            ('m3-core-with-external-helper', GENERATION_NATIVE_CORE_PROFILE, str(manifest), pin,
             ('--native-helpers-manifest', str(manifest), '--expected-native-helpers-sha256', pin),
             'module compiler selection is exclusive with other producer, helper, delivery and execution selections'),
            ('m3-core-with-execution', GENERATION_NATIVE_CORE_PROFILE, str(manifest), pin,
             ('--selfhost-execution-profile', 'selfhost-scalar-shared-execution-v1'),
             'module compiler selection is exclusive with other producer, helper, delivery and execution selections'),
            ('m3-core-with-hosted-producer', GENERATION_NATIVE_CORE_PROFILE, str(manifest), pin,
             ('--hosted-scalar-object-profile', 'hepta.hia.program.macos-arm64-scalar-object-hosted.v1'),
             'hosted scalar object selection is exclusive with native helpers and selfhost selections'),
        )
    else:
        cases = (
            ('m3-with-m0-manifest', GENERATION_PROFILE,
             selection.value['baseline_module_manifest'], selection.value['baseline_module_manifest_sha256'],
             (), 'E_HIA_MODULE_GENERATION_INSTALLATION:'),
            ('m0-with-m3-manifest', PROFILE, str(manifest), pin, (), 'E_HIA_MODULE_V9_INSTALLATION:'),
            ('core-with-m3-manifest', NATIVE_CORE_PROFILE, str(manifest), pin, (), 'E_HIA_MODULE_V9_CORE_INSTALLATION:'),
            ('m3-with-stale-pin', GENERATION_PROFILE, str(manifest), changed_pin,
             (), 'E_HIA_MODULE_GENERATION_INSTALLATION:'),
            ('m3-with-external-helper', GENERATION_PROFILE, str(manifest), pin,
             ('--native-helpers-manifest', str(manifest), '--expected-native-helpers-sha256', pin),
             'module compiler selection is exclusive with other producer, helper, delivery and execution selections'),
            ('m3-with-execution', GENERATION_PROFILE, str(manifest), pin,
             ('--selfhost-execution-profile', 'selfhost-scalar-shared-execution-v1'),
             'module compiler selection is exclusive with other producer, helper, delivery and execution selections'),
            ('m3-with-hosted-producer', GENERATION_PROFILE, str(manifest), pin,
             ('--hosted-scalar-object-profile', 'hepta.hia.program.macos-arm64-scalar-object-hosted.v1'),
             'hosted scalar object selection is exclusive with native helpers and selfhost selections'),
        )
    # Check the matching-capacity M0 selectors as well as the historical ones.
    cases += (
        ('capacity-v97-m0-with-generation-manifest', CAPACITY_V97_PROFILE, str(manifest), pin,
         (), 'E_HIA_MODULE_V9_CAPACITY_V97_INSTALLATION:'),
        ('capacity-v97-core-with-generation-manifest', CAPACITY_V97_NATIVE_CORE_PROFILE, str(manifest), pin,
         (), 'E_HIA_MODULE_V9_CAPACITY_V97_CORE_INSTALLATION:'),
    )
    for label, profile, path, digest, extras, reason in cases:
        command = [sys.executable, '-B', '-E', '-s', '-m', 'hepta.hia_agent_worker',
            '--selfhost-module-profile', profile, '--selfhost-compiler-manifest', path,
            '--selfhost-compiler-sha256', digest, '--installation-manifest', *extras]
        prefix = output / (('generation-json-core-refusal-' if native_json else
                            'generation-core-refusal-' if native_core else 'generation-refusal-') + label)
        stdout, stderr = prefix.with_suffix('.stdout.raw'), prefix.with_suffix('.stderr.raw')
        observed = run_owned(command, cwd=hepta, env=environment, stdout_path=stdout,
            stderr_path=stderr, receipt_path=prefix.with_suffix('.owner.json'), qualification_seconds=45)
        records[label] = {'owner': observed, 'expected_reason': reason,
            'stdout_sha256': sha256(stdout.read_bytes()).hexdigest(),
            'stderr_sha256': sha256(stderr.read_bytes()).hexdigest(),
            'mcp_call': False, 'admission_succeeded': False}
        require(type(observed.get('returncode')) is int and observed['returncode'] == 2
                and observed['timed_out'] is False and observed['exit_observed_before_deadline'] is True
                and observed['cleanup']['complete'] is True and observed['cleanup']['observed_echild'] is True
                and observed['cleanup']['leader_reaped'] is True
                and observed['cleanup']['remaining_direct_children'] == [] and observed['cleanup']['errors'] == [],
                'M3 negative selection did not finish under its original owned budget: ' + label)
        require(stdout.read_bytes() == b'' and stderr.read_bytes().startswith(reason.encode()),
                'M3 selection was not refused at its original worker admission boundary: ' + label)
    selection.check()


def environment_workspace(args, environment, support):
    """A new v9 scene; reuse existing SSH policy without inheriting its gates."""
    if args.environment_profile == PRIVATE_LOCAL_ENVIRONMENT:
        return support.private_local_workspace(args, environment)
    require(not getattr(args, 'allow_private_local_sshd', False)
            and getattr(args, 'private_local_root', None) is None,
            'private local fields require their explicit environment profile')
    if args.environment_profile == GITHUB_ENVIRONMENT:
        require(args.existing_dev_root is None and args.existing_dev_ssh_target is None,
                'existing dev fields require their explicit environment profile')
        require(args.allow_disposable_sshd and environment.get('GITHUB_ACTIONS') == 'true'
                and environment.get('RUNNER_ENVIRONMENT') == 'github-hosted',
                'only the explicitly authorized disposable GitHub-hosted SSH fixture is admitted')
        return Path(environment['RUNNER_TEMP']).resolve()
    require(args.environment_profile == EXISTING_DEV_ENVIRONMENT
            and not args.allow_disposable_sshd and args.existing_dev_root is not None
            and type(args.existing_dev_ssh_target) is str,
            'existing dev profile requires its own root and SSH target without disposable setup')
    require(not any(key.startswith(('HEPTA_HIA_', 'HIA_TRANSPORT_')) for key in environment),
            'existing dev v9 qualification requires explicit selection without inherited producer overrides')
    root = args.existing_dev_root
    require(root.is_absolute() and root.resolve(strict=True) == root and root.is_dir(),
            'existing dev root must be an existing canonical directory')
    observed = root.stat()
    user = pwd.getpwuid(os.getuid())
    require(user.pw_uid != 0 and observed.st_uid == user.pw_uid
            and stat.S_IMODE(observed.st_mode) & 0o022 == 0,
            'existing dev root must belong to the current non-root user without other writers')
    support.existing_dev_target(args.existing_dev_ssh_target, user.pw_name)
    return root


def word_profile_refusals(subject, client, keep_worker, *, phase):
    """Observe the original refusal group on one independently frozen context."""
    require(phase in ('initial-context', 'fresh-worker'), 'explicit refusal phase required')
    budget = subject['context_budget']
    require(budget['max_total_wall_ms'] == 600000 and budget['max_native_wall_ms'] == 10000,
            'refusal controls must retain the original frozen context budgets')
    started = subject['context_started_ns']
    require(type(started) is int and 0 <= time.monotonic_ns() - started < 600000 * 1000000,
            'refusal controls require their original live context, never renewed expiry')
    owners = []

    def retain(label, call):
        label = label if phase == 'initial-context' else 'fresh-worker-' + label
        keep_worker(label, call)
        owners.append(label)

    session, arguments = subject['session'], subject['arguments']
    emitted, admitted, encoded = subject['emitted'], subject['admitted'], subject['encoded']
    rejected = {}
    shared_args = deepcopy(arguments)
    shared_args.update(request_key=session.key('shared-refusal'), output_kind='shared')
    rejected['shared'] = client.call('hia_emit', shared_args, expected_status='rejected')
    require(rejected['shared']['error']['code'] == 'E_HIA_SELFHOST_PROFILE', 'shared refusal reason differs')
    retain('shared-refusal', deepcopy(client.records[-1]))
    rejected['unissued_backend'] = client.call('hia_describe', {
        'section': 'backend', 'backend_profile': 'hia.unissued-module-backend.v1'}, expected_status='rejected')
    require(rejected['unissued_backend']['error']['code'] == 'E_HIA_PROFILE', 'unissued profile refusal differs')
    retain('unissued-backend-refusal', deepcopy(client.records[-1]))
    wrong = deepcopy(arguments)
    wrong['request_key'] = session.key('stale-backend')
    wrong['backend_profile']['sha256'] = '0' * 64
    rejected['stale_backend'] = client.call('hia_emit', wrong, expected_status='rejected')
    require(rejected['stale_backend']['error']['code'] == 'E_HIA_PROFILE_STALE', 'stale profile refusal differs')
    retain('stale-backend-refusal', deepcopy(client.records[-1]))
    evaluate = session.arguments(baseline_artifact=emitted['native_artifact'],
        candidate_artifact=emitted['native_artifact'], build_receipt=emitted['build_receipt'],
        verification_receipts=[admitted['verification_receipt'], encoded['verification_receipt']])
    rejected['object_execution'] = client.call('hia_evaluate', evaluate, expected_status='rejected')
    require(rejected['object_execution']['error']['code'] == 'E_HIA_MODULE_V9_PROFILE',
            'object-only execution restriction failed for an unrelated reason')
    retain('object-execution-refusal', deepcopy(client.records[-1]))
    effect_controls = {
        'hia_slot_status': session.arguments(context=False, target_slot='v9-object-only'),
        'hia_rollback': session.arguments(target_slot='v9-object-only',
            expected_current={'generation': '0', 'epoch': '0'}, retained_generation='0', reason='object-only control'),
        'hia_adopt': session.arguments(target_slot='v9-object-only',
            expected_current={'generation': '0', 'epoch': '0'},
            candidate_artifact=emitted['native_artifact'], evaluation_receipt=admitted['verification_receipt'],
            verification_receipts=[admitted['verification_receipt']]),
    }
    for tool, control in effect_controls.items():
        refused = client.call(tool, control, expected_status='rejected')
        require(refused['error']['code'] == 'E_HIA_MODULE_V9_PROFILE',
                'current v9 effect restriction failed at a different boundary: ' + tool)
        retain(tool + '-object-only-refusal', deepcopy(client.records[-1]))
        rejected[tool] = refused

    require(set(rejected) == {'shared', 'unissued_backend', 'stale_backend', 'object_execution',
                             'hia_slot_status', 'hia_rollback', 'hia_adopt'}
            and len(owners) == 7
            and all(value.get('status') == 'rejected' and 'result' not in value
                    for value in rejected.values()),
            'the complete original refusal group must reject without successful results')
    elapsed = time.monotonic_ns() - started
    require(0 <= elapsed < 600000 * 1000000,
            'refusal observations exceeded their original context lifetime')
    return {'phase': phase, 'context': deepcopy(subject['session'].context),
            'context_budget': deepcopy(budget), 'context_elapsed_ns': str(elapsed),
            'canonical_core_sha256': subject['checked'].sha256,
            'object_sha256': sha256(subject['object_bytes']).hexdigest(),
            'owner_observation_labels': owners, 'rejections': rejected,
            'old_context_renewed': False, 'generated_object_invocations': 0}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('runtime', 'runtime-source', 'hepta', 'manifest', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    for name in ('runtime-source', 'hepta-source', 'manifest-sha256'):
        parser.add_argument('--expected-' + name, required=True)
    for name in ('word', 'complete'):
        parser.add_argument('--expected-' + name + '-object-sha256', required=True)
        parser.add_argument('--expected-' + name + '-object-bytes', type=int, required=True)
    parser.add_argument('--worker-profile', choices=(PROFILE, NATIVE_CORE_PROFILE, GENERATION_PROFILE,
                        GENERATION_NATIVE_CORE_PROFILE, GENERATION_NATIVE_JSON_CORE_PROFILE,
                        CAPACITY_V96_PROFILE, CAPACITY_V96_NATIVE_CORE_PROFILE,
                        CAPACITY_V97_PROFILE, CAPACITY_V97_NATIVE_CORE_PROFILE), default=PROFILE)
    parser.add_argument('--allow-disposable-sshd', action='store_true')
    parser.add_argument('--environment-profile', choices=(GITHUB_ENVIRONMENT, EXISTING_DEV_ENVIRONMENT, PRIVATE_LOCAL_ENVIRONMENT),
                        default=GITHUB_ENVIRONMENT)
    parser.add_argument('--existing-dev-ssh-target')
    parser.add_argument('--existing-dev-root', type=Path)
    parser.add_argument('--allow-private-local-sshd', action='store_true')
    parser.add_argument('--private-local-root', type=Path)
    args = parser.parse_args(argv)
    if args.worker_profile in (CAPACITY_V97_PROFILE, CAPACITY_V97_NATIVE_CORE_PROFILE, *GENERATION_PROFILES):
        require_frozen_capacity_v97_core_reference()
    require(sys.flags.isolated == 1 and sys.dont_write_bytecode is True and not sys.flags.optimize,
            'unoptimized Python -I -B required')
    expected_objects = {}
    for name in ('word', 'complete'):
        pin = getattr(args, 'expected_' + name + '_object_sha256')
        size = getattr(args, 'expected_' + name + '_object_bytes')
        require(re.fullmatch(r'[0-9a-f]{64}', pin) is not None and 0 < size <= 1 << 20,
                'exact new local-gate object SHA256 and bounded size required: ' + name)
        expected_objects[name] = {'sha256': pin, 'bytes': size}
    require(sys.platform == 'linux' and os.uname().machine == 'x86_64', 'Linux x86_64 required')
    os.umask(0o077)
    runtime, runtime_source, hepta, manifest = (path.resolve(strict=True) for path in
        (args.runtime, args.runtime_source, args.hepta, args.manifest))
    require(Path(__file__).resolve(strict=True) == hepta / OBSERVER_PATH,
            'observer must belong to the exact selected Hepta source checkout')
    helper, fixture_sha = load_fixture(runtime_source, args.expected_runtime_source)
    workspace = environment_workspace(args, os.environ, helper)
    output = args.output.resolve()
    require(output.is_relative_to(workspace), 'explicit selected qualification workspace required')
    output.mkdir(mode=0o700)
    private = output.with_name(output.name + '.private')
    private.mkdir(mode=0o700)
    state_root, inputs = private / 'worker-state', output / 'inputs'
    inputs.mkdir(mode=0o700)
    report = {'schema': 'hepta.runtime.current-v9-module-mcp.v1', 'status': 'STARTED',
        'environment_profile': args.environment_profile,
        'environment_observation': {'GITHUB_ACTIONS': os.environ.get('GITHUB_ACTIONS'),
                                    'RUNNER_ENVIRONMENT': os.environ.get('RUNNER_ENVIRONMENT')},
        'checks': {}, 'transport_sessions': [], 'owner_observations': {},
        'scope': {'additional_to_original_pair_gate': True, 'original_checks_replaced': False,
            'transport': 'actual Rust stdio MCP to SSH-owned installed Python HIA worker',
            'selected_profile': args.worker_profile, 'development_only': True, 'object_only': True,
            'cold_report_sha256': None, 'full_cold_qualification_passed': False,
            'generated_object_invocations': 0, 'independent_refinement_proved': False,
            'fresh_replay_is_new_codegen': False,
            'fresh_replay_reruns_encoding_checker_or_solver': False,
            'fresh_replay_requalifies_foreign_backend_receipts': False,
            'default_profile_changed': False, 'production_deployed': False,
            'copied_state_grants_execution_authority': False,
            'existing_common_or_typed_qualification_inherited': False,
            'existing_ssh_authentication_or_service_changes': (
                False if args.environment_profile in (EXISTING_DEV_ENVIRONMENT, PRIVATE_LOCAL_ENVIRONMENT) else None),
            'original_github_qualification_inherited': False},
        'expected_object_observations': expected_objects,
        'expected_objects_must_come_from_new_local_gate': True,
        'expected_object_pins_are_not_mcp_qualification': True,
        'subjects': {},
        'client_sha256': sha256(Path(__file__).read_bytes()).hexdigest(),
        'reused_runtime_fixture_sha256': fixture_sha}
    (output / 'client.as-executed.py').write_bytes(Path(__file__).read_bytes())
    journal = (output / 'calls.jsonl').open('xb')
    ssh = transport = client = None
    active_config = None
    cleanup_errors = []
    started = time.monotonic_ns()
    if args.environment_profile == EXISTING_DEV_ENVIRONMENT:
        # Reject ambient selections above; do not clear or repair existing SSH
        # or producer environment to manufacture a passing prerequisite.
        env = dict(os.environ)
    else:
        env = helper.clean_environment()
        env['PYTHONDONTWRITEBYTECODE'] = '1'

    def save(*, final=False):
        report['elapsed_ns'] = str(time.monotonic_ns() - started)
        if client is not None:
            report['calls'] = client.records
        publish_report(output / 'report.json', report, helper.write_json, final=final)

    def check_sources():
        require([helper.source_import_inventory(root) for root in (hepta, runtime_source)]
                == report['python_source_imports'], 'selected Python import bytes changed')
        require(experiment_import_inventory(hepta) == report['experiment_imports'],
                'selected experiment import bytes changed')
        if args.environment_profile in (EXISTING_DEV_ENVIRONMENT, PRIVATE_LOCAL_ENVIRONMENT) and ssh is not None:
            ssh.check_selection()

    def close_transport():
        nonlocal transport
        if transport is not None:
            active = transport
            observed = {'initialize': active.initialized, 'protocol': active.protocol_records,
                'stderr': active.stderr(), 'controller_state': active_config['state_dir'],
                'pid': active.process.pid}
            report['transport_sessions'].append(observed)
            try:
                active.close()
            finally:
                observed['returncode'] = active.process.poll()
                transport = None
                save()
            require(observed['returncode'] == 0, 'Rust MCP controller did not exit normally with zero status')

    def open_transport(config, name):
        nonlocal active_config, transport
        check_sources()
        path = output / name
        helper.write_json(path, config)
        active_config = config
        from tools.hia_agent_native_transport import MCPStdio
        transport = MCPStdio([str(runtime), 'mcp', '--path', str(output), '--runtime-config', str(path)],
                             cwd=runtime_source, env=ssh.env, timeout=180)

    def checked_call(tool, arguments):
        check_sources()
        response = transport.call(tool, arguments)
        check_sources()
        return response

    def keep_worker(label, call):
        value = helper.retain_selected_worker_report(transport, active_config, call,
            report['installation'], output, journal, directory_name='owner-' + label)
        report['owner_observations'][label] = value
        save()
        return value

    def capture_source(session, label, core_bytes):
        """Retain real source bytes without granting candidate admission."""
        require(type(core_bytes) is bytes and 0 < len(core_bytes) <= 8 << 20,
                'Core input must remain within the original path artifact bound')
        path = inputs / (label + '.json')
        with path.open('xb') as stream:
            stream.write(core_bytes)
            stream.flush()
            os.fsync(stream.fileno())
        require(policy._read(path, 8 << 20).raw == core_bytes, 'original Core input file changed')
        artifact = client.result('hia_artifact', session.arguments(context=False,
            artifact_profile=session.profiles['artifact'], source={'kind': 'path', 'path': str(path),
                'expected_sha256': sha256(core_bytes).hexdigest(), 'max_bytes': 8 << 20}))['artifact']
        keep_worker(label + '-source-capture', deepcopy(client.records[-1]))
        require(artifact['sha256'] == sha256(core_bytes).hexdigest(),
                'actual path capture differs from the complete original Core')
        require(policy._read(path, 8 << 20).raw == core_bytes, 'captured source file changed')
        return artifact

    def capture_candidate(session, label, core_bytes):
        """Use the original path artifact boundary for both complete subjects."""
        artifact = capture_source(session, label, core_bytes)
        imported = client.result('hia_candidate', session.arguments(change={
            'kind': 'import', 'format': 'core-json', 'source': artifact}))
        keep_worker(label + '-import', deepcopy(client.records[-1]))
        require(imported['core_admitted'] is True and imported['adopted'] is False,
                'ordinary worker import changed its Core-only authority')
        candidate = imported['candidate']
        require(candidate['sha256'] == sha256(core_bytes).hexdigest()
                and session.read(candidate) == core_bytes,
                'ordinary worker did not retain every original Core byte')
        require(policy._read(inputs / (label + '.json'), 8 << 20).raw == core_bytes,
                'captured Core input changed after import')
        if json_composition is not None:
            report['subjects'][label]['import_result'] = imported
        return candidate, artifact

    def complete_resource_export_refusal(subject_session, document):
        """Keep the original type control within the subject's frozen context."""
        borrowed_document = deepcopy(document)
        borrowed_document['exports'] = ['f0']
        require(borrowed_document['functions'] == document['functions'],
                'f0 ABI control changed any complete compiler function body')
        borrowed_bytes = wire(borrowed_document)
        borrowed_artifact = capture_source(subject_session, 'complete-borrowed-export', borrowed_bytes)
        borrowed_arguments = subject_session.arguments(change={
            'kind': 'import', 'format': 'core-json', 'source': borrowed_artifact})
        refused = client.call('hia_candidate', borrowed_arguments, expected_status='rejected')
        require(refused['error']['code'] == 'E_HIA_TYPE'
                and refused['error']['phase'] == 'core_verification'
                and refused['error']['message'] == 'E_HIA_TYPE: public exports cannot carry resource descriptors'
                and 'result' not in refused,
                'complete f0 export was not refused at the original Core import boundary')
        keep_worker('complete-borrowed-export-refusal', deepcopy(client.records[-1]))
        return {
            'source_artifact': borrowed_artifact, 'source_sha256': sha256(borrowed_bytes).hexdigest(),
            'all_original_function_bodies_retained': True, 'candidate_created': False,
            'core_admitted': False, 'emit_attempted': False, 'refusal': refused,
            'compiler_entry_f0_external_abi_qualified': False}

    def emit_subject(label, checked, workload, source_observation, *, original_object_label=None):
        session = Session(client, prefix='current-v9-module-mcp/' + label + '/' + args.expected_hepta_source[:12])
        require(session.manifest['installation'] == pins,
                'actual subject discovery lost the selected worker identities')
        selected = selected_profile(session, policy, module_pin, composition, generation,
                                    generation_core=generation_core, json_composition=json_composition)
        require(policy.same_json(selected, report['selected_profile']),
                'subject discovery changed the selected module producer')
        document = checked.as_dict()
        require(document['schema'] == 'hepta.hia.program.v9' and checked.structured_bytes is None,
                'actual subject must be complete primitive v9 Core')
        exports = document.get('exports', sorted(checked.scalar_entrypoints))
        core_bytes = checked.canonical_bytes
        expected_object = expected_objects[label if original_object_label is None else original_object_label]
        observed = {'source': source_observation, 'canonical_core_sha256': checked.sha256,
            'canonical_core_bytes': len(core_bytes), 'exports': exports,
            'explicit_exports_in_original_input': 'exports' in document,
            'expected_object': expected_object, 'generated_object_invocations': 0}
        report['subjects'][label] = observed
        context_started_ns = time.monotonic_ns()
        frozen = session.freeze(workload)
        context_manifest = session.read_json(frozen['manifest'])
        require(frozen['context'] == session.context
                and frozen['context']['sha256'] == frozen['manifest']['sha256']
                and context_manifest['budget']['max_total_wall_ms'] == 600000
                and context_manifest['budget']['max_native_wall_ms'] == 10000,
                'subject must retain the original default context budget')
        observed['context_creation'] = frozen
        observed['context_budget'] = context_manifest['budget']
        if label == 'complete':
            # This independent type refusal needs the original live context.
            # Full artifact paging below is retained and never renews its budget.
            observed['borrowed_export_control'] = complete_resource_export_refusal(session, document)
            report['checks']['complete_f0_resource_export_refused_by_original_core'] = True
        candidate, artifact = capture_candidate(session, label, core_bytes)
        observed.update(candidate=candidate, source_artifact=artifact,
                        original_core_bytes_retained=True)
        admitted = session.verify(candidate)
        require(len(admitted['checks']) == 1 and admitted['checks'][0]['status'] == 'proved',
                'whole original Core admission failed: ' + label)
        keep_worker(label + '-core-admission', deepcopy(client.records[-1]))
        arguments = session.arguments(candidate=candidate, backend_profile=session.backend,
            output_kind='object', codegen={'kind': 'canonical', 'lowering_profile': session.profiles['lowering']},
            verification_receipts=[admitted['verification_receipt']])
        response = client.call('hia_emit', arguments)
        original_call = deepcopy(client.records[-1])
        emitted = response['result']
        first_owner = keep_worker(label + '-emission-original', original_call)
        build_raw = session.read(emitted['build_receipt'])
        built = json.loads(build_raw)
        object_bytes = session.read(emitted['native_artifact'])
        receipt = built['native_build']['producer_receipt']
        producer = selected['producer']
        compiler_wire = wire({**document, 'exports': exports})
        require(built['output_kind'] == 'object' and emitted['codegen_backend'] == 'hia-selfhost'
                and all(emitted.get(field) is False for field in ('llvm_codegen_used',
                    'external_assembler_used', 'linker_used', 'native_execution_observed', 'adopted'))
                and built['candidate'] == candidate
                and built['core_sha256'] == built['native_build']['core_sha256']
                    == receipt['core_sha256'] == checked.sha256 == sha256(core_bytes).hexdigest()
                and receipt['compiler_wire_sha256'] == sha256(compiler_wire).hexdigest()
                and receipt['exports'] == exports
                and policy.same_json(receipt['module_installation'], producer['module_installation'])
                and receipt['capture']['execution'] == 'sealed-memfd-exec'
                and receipt['capture']['leader_reaped'] is True
                and type(receipt['capture']['returncode']) is int and receipt['capture']['returncode'] == 0
                and len(object_bytes) == receipt['artifact_bytes'] == expected_object['bytes']
                and sha256(object_bytes).hexdigest() == emitted['native_artifact']['sha256']
                    == receipt['artifact_sha256'] == expected_object['sha256'],
                'actual subject lacks its complete source-bound sealed module receipt: ' + label)
        with (output / (label + '.o')).open('xb') as stream:
            stream.write(object_bytes)
        with (output / (label + '-build-receipt.json')).open('xb') as stream:
            stream.write(build_raw)
        observed.update(admission=admitted, emission=emitted, build_receipt=built,
            original_worker_id=first_owner['owner']['id'], object_bytes=len(object_bytes),
            object_sha256=sha256(object_bytes).hexdigest(), compiler_wire_sha256=sha256(compiler_wire).hexdigest())
        encoded = session.encoding(candidate, emitted)
        keep_worker(label + '-encoding', deepcopy(client.records[-1]))
        require(len(encoded['checks']) == 1 and encoded['checks'][0]['status'] == 'proved',
                'complete encoding re-emission failed: ' + label)
        evidence = session.read_json(encoded['checks'][0]['evidence_artifact'])
        repeated = evidence['native_build']['producer_receipt']
        require(evidence['method'] == 'complete_native_rederivation' and evidence['bytes_equal'] is True
                and evidence['object_identity_equal'] is True
                and repeated['core_sha256'] == checked.sha256
                and repeated['compiler_wire_sha256'] == sha256(compiler_wire).hexdigest()
                and repeated['artifact_sha256'] == expected_object['sha256']
                and policy.same_json(repeated['module_installation'], producer['module_installation']),
                'encoding evidence differs from the complete original subject: ' + label)
        observed['encoding'] = {'result': encoded, 'evidence': evidence}
        if composition is not None:
            observed['native_core_observations'] = native_core_observations(
                session, admitted, built, evidence, checked, composition,
                capacity_v96=capacity_v96, capacity_v97=capacity_v97)
            report['checks'][label + '_actual_hia_core_verification_emission_and_encoding'] = True
        if json_composition is not None:
            observed['native_json_observations'] = native_json_observations(session,
                observed['import_result'], admitted, built, evidence, checked, candidate, artifact,
                json_composition)
            report['checks'][label + '_actual_private_json_import_verification_emission_and_encoding_binding'] = True
        report['checks'][label + '_complete_core_and_object_native_reemission'] = True
        save()
        return {'session': session, 'checked': checked, 'core_bytes': core_bytes,
            'candidate': candidate, 'artifact': artifact, 'admitted': admitted, 'arguments': arguments,
            'response': response, 'emitted': emitted, 'first_owner': first_owner,
            'build_raw': build_raw, 'built': built, 'object_bytes': object_bytes, 'encoded': encoded,
            'context_started_ns': context_started_ns, 'context_budget': context_manifest['budget']}

    def replay_subjects(subjects, original_jobs, *, fresh_worker):
        for label, subject in subjects.items():
            response = client.call('hia_emit', subject['arguments'])
            replay_call = deepcopy(client.records[-1])
            require(response == subject['response'], 'replay changed the original tool response: ' + label)
            if not fresh_worker:
                require(helper.job_ids(transport, journal) == original_jobs,
                        'controller restart launched a replacement worker: ' + label)
            phase = 'fresh-worker' if fresh_worker else 'controller-restart'
            replay = keep_worker(label + '-emission-' + phase, replay_call)
            first = subject['first_owner']
            require(replay['worker'] == first['worker']
                    and replay['worker']['request_sha256'] == first['worker']['request_sha256'],
                    'replay changed the complete original worker receipt: ' + label)
            if fresh_worker:
                require(replay['owner']['id'] != first['owner']['id'],
                        'fresh replay lacks a distinct actual SSH worker: ' + label)
            else:
                require(replay['owner']['id'] == first['owner']['id'],
                        'controller restart lost its exact original owner: ' + label)
            report['subjects'][label][phase.replace('-', '_')] = {
                'owner_id': replay['owner']['id'], 'original_owner_id': first['owner']['id'],
                'exact_worker_receipt_equal': True, 'exact_response_equal': True,
                'new_codegen_claimed': False}
            report['checks'][label + '_' + phase.replace('-', '_') + '_original_receipt'] = True
        if not fresh_worker:
            require(helper.job_ids(transport, journal) == original_jobs,
                    'controller restart changed the original owner inventory')
        else:
            for label, subject in subjects.items():
                retained = subject['session'].read(subject['emitted']['build_receipt'])
                require(retained == subject['build_raw'],
                        'fresh worker changed the original retained build receipt bytes: ' + label)
                report['subjects'][label]['fresh_worker']['retained_build_receipt_bytes_equal'] = True
        save()

    def retain_completed_inventory():
        """Settle the original controller before selecting a fresh owner state."""
        rows = []
        for ident in helper.job_ids(transport, journal):
            status = helper.generic_call(transport, 'process_status',
                {'host': 'loopback', 'job_id': ident}, journal)
            require(status.get('job_id') == ident and status.get('state') == 'succeeded'
                    and type(status.get('exit_code')) is int and status['exit_code'] == 0
                    and status.get('terminal_publication_confirmed') is True,
                    'original controller inventory has an unsettled worker: ' + ident)
            rows.append(status)
        report['original_controller_terminal_jobs'] = rows
        save()

    try:
        save()
        report['sources'] = {'runtime': helper.source_identity(runtime_source, args.expected_runtime_source),
                            'hepta': helper.source_identity(hepta, args.expected_hepta_source)}
        report['runtime_binary_sha256'] = helper.digest(runtime)
        report['python_source_imports'] = helper.prepare_source_imports(
            [hepta, runtime_source], private / 'qualification-import-cache')
        report['experiment_imports'] = experiment_import_inventory(hepta)
        sys.path.insert(0, str(hepta))
        capacity_v96 = args.worker_profile in (CAPACITY_V96_PROFILE, CAPACITY_V96_NATIVE_CORE_PROFILE)
        capacity_v97 = args.worker_profile in (CAPACITY_V97_PROFILE, CAPACITY_V97_NATIVE_CORE_PROFILE)
        v97_generation = args.worker_profile in GENERATION_PROFILES
        if capacity_v97 or v97_generation:
            from hepta import hia_module_compiler_v9_capacity_v97_producer as policy
            policy.require_frozen_capacity_v97_artifacts()
        elif capacity_v96:
            from hepta import hia_module_compiler_v9_capacity_v96_producer as policy
        else:
            from hepta import hia_module_compiler_v9_producer as policy
        from tools.hia_agent_native_qualification import ToolClient, Session
        from hepta.hia_agent_assembly import assemble_program
        from hepta.hia_program import execute_program, verify_program
        from hepta.hia_agent_store import wire
        from tools.hia_word_memory_cases import owned_program, expected
        from tools.hia_selfhost_process_owner import run_owned
        composition = generation = json_composition = None
        native_json = args.worker_profile == GENERATION_NATIVE_JSON_CORE_PROFILE
        generation_core = args.worker_profile in (GENERATION_NATIVE_CORE_PROFILE, GENERATION_NATIVE_JSON_CORE_PROFILE)
        if capacity_v97:
            if args.worker_profile == CAPACITY_V97_NATIVE_CORE_PROFILE:
                from hepta import hia_module_compiler_v9_capacity_v97_core_producer as core_policy
                selection = core_policy.ModuleV9CapacityV97CoreSelection(
                    manifest, args.expected_manifest_sha256)
                composition = selection.identity()
                module_selection = selection.module_selection
                report['native_core_selection'] = composition
            else:
                selection = module_selection = policy.ModuleV9CapacityV97Selection(
                    manifest, args.expected_manifest_sha256)
            report['scope'].update(capacity_v97_selected=True, frozen_v5_profile_changed=False,
                                   capacity_v96_qualification_inherited=False,
                                   previous_generation_qualification_inherited=False)
        elif capacity_v96:
            if args.worker_profile == CAPACITY_V96_NATIVE_CORE_PROFILE:
                from hepta import hia_module_compiler_v9_capacity_v96_core_producer as core_policy
                selection = core_policy.ModuleV9CapacityV96CoreSelection(
                    manifest, args.expected_manifest_sha256)
                composition = selection.identity()
                module_selection = selection.module_selection
                report['native_core_selection'] = composition
            else:
                selection = module_selection = policy.ModuleV9CapacityV96Selection(
                    manifest, args.expected_manifest_sha256)
            report['scope'].update(capacity_v96_selected=True, frozen_v5_profile_changed=False,
                                   previous_generation_qualification_inherited=False)
        elif native_json:
            from hepta import hia_module_compiler_v9_generation_json_producer as json_policy
            selection = json_policy.ModuleV9GenerationJsonSelection(manifest, args.expected_manifest_sha256)
            composition = selection.core_selection.identity()
            module_selection = selection.module_selection
            generation = module_selection.identity()
            json_composition = selection.identity()
            checked_json_composition(policy, composition, generation, json_composition)
            report['native_json_selection'] = json_composition
            report['native_core_selection'] = composition
            report['generation_selection'] = generation
            report['scope'].update(generation=3, generational_native_core_composition_selected=True,
                generational_native_json_core_composition_selected=True,
                json_environment_selectors=False, previous_generation_qualification_inherited=False)
        elif generation_core:
            from hepta import hia_module_compiler_v9_generation_core_producer as generation_core_policy
            selection = generation_core_policy.ModuleV9GenerationCoreSelection(
                manifest, args.expected_manifest_sha256)
            composition = selection.identity()
            module_selection = selection.module_selection
            generation = module_selection.identity()
            report['native_core_selection'] = composition
            report['generation_selection'] = generation
            report['scope'].update(generation=3, generational_native_core_composition_selected=True,
                                   previous_generation_qualification_inherited=False)
        elif args.worker_profile == NATIVE_CORE_PROFILE:
            from hepta import hia_module_compiler_v9_core_producer as core_policy
            selection = core_policy.ModuleV9CoreSelection(manifest, args.expected_manifest_sha256)
            composition = selection.identity()
            module_selection = selection.module_selection
            report['native_core_selection'] = composition
        elif args.worker_profile == GENERATION_PROFILE:
            from hepta import hia_module_compiler_v9_generation_producer as generation_policy
            selection = module_selection = generation_policy.ModuleV9GenerationSelection(
                manifest, args.expected_manifest_sha256)
            generation = selection.identity()
            report['generation_selection'] = generation
            report['scope'].update(generation=3, generational_native_core_composition_selected=False,
                                   previous_generation_qualification_inherited=False)
        else:
            selection = module_selection = policy.ModuleV9Selection(manifest, args.expected_manifest_sha256)
        module_pin = module_selection.sha256
        report['module_selection'] = module_selection.identity()
        command = [sys.executable, '-B', '-E', '-s', '-m', 'hepta.hia_agent_worker',
            '--selfhost-module-profile', args.worker_profile, '--selfhost-compiler-manifest', str(manifest),
            '--selfhost-compiler-sha256', args.expected_manifest_sha256, '--installation-manifest']
        # run_owned retains its exact environment in the request capsule. Do
        # not copy the CI runner/controller environment into that artifact.
        installation_env = {'PATH': os.defpath, 'TMPDIR': str(private),
                            'PYTHONDONTWRITEBYTECODE': '1'}
        installed = run_owned(command, cwd=hepta, env=installation_env,
            stdout_path=output / 'installation.stdout.json', stderr_path=output / 'installation.stderr.raw',
            receipt_path=output / 'installation-owner.json', qualification_seconds=45)
        report['installation_owner'] = installed
        require(type(installed.get('returncode')) is int and installed['returncode'] == 0
                and installed['timed_out'] is False and installed['exit_observed_before_deadline'] is True
                and installed['cleanup']['complete'] is True and installed['cleanup']['observed_echild'] is True
                and installed['cleanup']['leader_reaped'] is True
                and installed['cleanup']['remaining_direct_children'] == [] and installed['cleanup']['errors'] == [],
                'installation discovery lacks normal completion under its original owned budget')
        require((output / 'installation.stderr.raw').read_bytes() == b'', 'installation discovery stderr differs')
        pins = json.loads((output / 'installation.stdout.json').read_bytes())
        operator_pins = operator_worker_pins(pins, composition)
        catalog_path = hepta / 'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json'
        catalog_bytes = catalog_path.read_bytes()
        catalog = checked_wire_catalog(catalog_bytes,
            (runtime_source / 'src/mcp/hia_tool_catalog.json').read_bytes(), pins['catalog_sha256'])
        report['wire_catalog'] = {'schema': catalog['schema'], 'bytes': len(catalog_bytes),
            'sha256': pins['catalog_sha256'], 'tool_count': len(catalog['tools']),
            'source': 'exact selected Hepta and Runtime source trees plus actual Worker discovery'}
        report['checks']['exact_current_catalog_and_worker_binding'] = True
        report['installation'] = pins
        if generation is not None:
            report['generation_selection_refusals'] = {}
            generation_selection_refusals(selection, manifest, args.expected_manifest_sha256,
                hepta=hepta, output=output, environment=installation_env, run_owned=run_owned,
                records=report['generation_selection_refusals'], native_core=generation_core, native_json=native_json)
            refusal_check = ('m3_native_json_core_worker_manifest_profile_and_mixed_authority_refusals' if native_json else
                             'm3_native_core_worker_manifest_profile_and_mixed_authority_refusals'
                             if generation_core else 'm3_worker_manifest_profile_and_mixed_authority_refusals')
            report['checks'][refusal_check] = True
        if args.environment_profile == PRIVATE_LOCAL_ENVIRONMENT:
            ssh = helper.private_local_ssh_fixture(runtime_source, args.expected_runtime_source, private, output, env)
            report['private_local_ssh_fixture_sha256'] = ssh.source_sha256
        elif args.environment_profile == EXISTING_DEV_ENVIRONMENT:
            ssh = helper.ExistingDevSSH(private, output, env, target=args.existing_dev_ssh_target)
        else:
            ssh = helper.DisposableSSH(private, output, env)
        ssh.start()
        if args.environment_profile == EXISTING_DEV_ENVIRONMENT:
            report['checks']['existing_same_user_host_and_resource_properties_observed'] = True
        config = {'state_dir': str(private / 'controller-state'),
            'controller_workspace_roots': [str(output)], 'hosts': {'loopback': {
                'execution_mode': 'operator', 'ssh_target': ssh.target, 'platform': 'linux',
                'remote_state_dir': str(private / 'owner-state'), 'allow_execute': True,
                'allow_write': True, 'allow_job_network': True, 'allow_detached_fallback': False,
                'allowed_read_path_prefixes': [str(hepta), str(output), str(private), str(manifest.parent),
                                                str(Path(sys.executable).parent), '/usr/bin'],
                'allowed_write_path_prefixes': [str(private), str(output)]}},
            'hia_worker': {'host': 'loopback', 'python_executable': sys.executable,
                'working_directory': str(hepta), 'state_root': str(state_root),
                'artifact_roots': [str(inputs)], **operator_pins, 'timeout_seconds': 120,
                'memory_max_bytes': 1073741824, 'selfhost_module_profile': args.worker_profile,
                'selfhost_compiler_manifest': str(manifest),
                'selfhost_compiler_sha256': args.expected_manifest_sha256}}
        if args.environment_profile == PRIVATE_LOCAL_ENVIRONMENT:
            config['hosts']['loopback']['ssh_config_file'] = str(ssh.ssh_config_file)
            report['checks']['private_same_user_host_and_resource_properties_observed'] = True
        open_transport(config, 'runtime-config.json')
        report['tools_list'] = transport.list_tools()
        check_published_hia_schemas(catalog, report['tools_list'])
        report['checks']['actual_hia_tools_list_matches_source_schemas'] = True
        client = ToolClient(checked_call, catalog_path=catalog_path,
                            journal=lambda event: helper.record(journal, event))
        session = Session(client, prefix='current-v9-module-mcp/' + args.expected_hepta_source[:12])
        require(session.manifest['installation'] == pins, 'actual discovery lost selected worker identities')
        report['discovery'] = session.discovery
        report['selected_profile'] = selected_profile(session, policy, module_pin, composition, generation,
                                                      generation_core=generation_core, json_composition=json_composition)
        report['checks']['real_mcp_ssh_discovery_binds_development_module'] = True
        if generation is not None:
            report['checks']['real_mcp_ssh_discovery_binds_exact_M3_lineage'] = True
        if composition is not None:
            report['checks']['real_mcp_ssh_discovery_binds_internal_native_core_helper'] = True
        if generation_core:
            report['checks']['real_mcp_ssh_discovery_binds_actual_M3_native_core_compiler'] = True
        if native_json:
            report['checks']['real_mcp_ssh_discovery_binds_private_three_owner_JSON_composition'] = True
        word_checked = verify_program(owned_program())
        word_workload = {'schema': 'hepta.hia.agent.workload.v1', 'warmup_iterations': 0,
            'repetitions': 1, 'cases': [{'function': mode + '_' + order,
                'arguments': [17, 1, 0x12345678, 8],
                'expected': {'status': 'returned',
                    'values': [expected(mode, order, 17, 1, 0x12345678, 8)]}}
                for mode in ('load', 'store') for order in ('le', 'be')]}
        complete_source = policy._read(hepta / 'examples/hia_bootstrap/selfhost.hepta',
                                       policy.SOURCE_FILE_LIMIT).raw
        require(sha256(complete_source).hexdigest() == policy.SOURCE_SHA,
                'current complete selfhost source differs from the selected profile')
        complete_checked = assemble_program(complete_source)
        complete_document = complete_checked.as_dict()
        counts = (len(complete_document['functions']),
            sum(len(function['blocks']) for function in complete_document['functions']),
            sum(len(block['ops']) for function in complete_document['functions'] for block in function['blocks']))
        complete_core_bytes = (CAPACITY_V97_COMPLETE_CORE_BYTES if capacity_v97 or v97_generation else
                               CAPACITY_V96_COMPLETE_CORE_BYTES if capacity_v96 else COMPLETE_CORE_BYTES)
        complete_core_sha256 = (CAPACITY_V97_COMPLETE_CORE_SHA256 if capacity_v97 or v97_generation else
                                CAPACITY_V96_COMPLETE_CORE_SHA256 if capacity_v96 else COMPLETE_CORE_SHA256)
        require(counts == (126, 1520, 8057) and 'exports' not in complete_document
                and len(complete_checked.canonical_bytes) == complete_core_bytes
                and complete_checked.sha256 == complete_core_sha256
                and tuple(sorted(complete_checked.scalar_entrypoints)) == COMPLETE_EXPORTS,
                'complete original compiler bodies, canonical bytes or implicit scalar exports differ')
        context_oracle = execute_program(complete_checked, 'f66', [0])
        require(context_oracle['status'] == 'returned' and context_oracle['values'] == [0]
                and type(context_oracle['steps']) is int and context_oracle['steps'] == 10,
                'the complete compiler context-only VM helper differs')
        complete_workload = {'schema': 'hepta.hia.agent.workload.v1', 'warmup_iterations': 0,
            'repetitions': 1, 'cases': [{'function': 'f66', 'arguments': [0],
                'expected': {'status': 'returned', 'values': context_oracle['values']}}]}
        subjects = {}
        subjects['word'] = emit_subject('word', word_checked, word_workload,
            {'kind': 'complete_owned_word_program', 'author': 'tools/hia_word_memory_cases.py',
             'author_sha256': helper.digest(hepta / 'tools/hia_word_memory_cases.py'),
             'operations': ['buffer.load.u64.le', 'buffer.load.u64.be',
                            'buffer.store.u64.le', 'buffer.store.u64.be'],
             'workload_is_context_only': True, 'generated_object_invocations': 0})
        # Run each subject's original refusal controls while its frozen context
        # is live. Other subjects and restart replay do not extend that budget.
        # Preserve the original shared/profile/execution refusals on the real
        # word-memory subject. The complete compiler has its own f0 ABI control.
        word = subjects['word']
        session, arguments = word['session'], word['arguments']
        initial_refusals = word_profile_refusals(word, client, keep_worker, phase='initial-context')
        report['refusal_phases'] = {'initial_context': initial_refusals}
        rejected = initial_refusals['rejections']
        report['rejections'] = rejected
        report['checks']['shared_unissued_profile_and_object_execution_refused'] = True
        report['checks']['adoption_rollback_and_slot_access_refused_before_effects'] = True

        subjects['complete'] = emit_subject('complete', complete_checked, complete_workload,
            {'kind': 'complete_original_selfhost_core', 'path': 'examples/hia_bootstrap/selfhost.hepta',
             'source_sha256': sha256(complete_source).hexdigest(), 'source_bytes': len(complete_source),
             'functions': counts[0], 'blocks': counts[1], 'operations': counts[2],
             'all_original_function_bodies_retained': True,
             'context_helper': 'f66', 'context_helper_arguments': [0],
             'context_helper_vm_values': context_oracle['values'],
             'context_helper_vm_steps': context_oracle['steps'], 'workload_is_context_only': True,
             'compiler_entry_f0_exported': False, 'full_compiler_target_execution_claimed': False,
             'generated_object_invocations': 0})
        report['checks']['both_complete_original_subjects_use_path_capture'] = True
        original_jobs = helper.job_ids(transport, journal)
        close_transport()
        open_transport(config, 'runtime-config-restart.json')
        replay_subjects(subjects, original_jobs, fresh_worker=False)
        retain_completed_inventory()
        close_transport()
        fresh = deepcopy(config)
        fresh['state_dir'] = str(private / 'fresh-controller-state')
        fresh['hosts']['loopback']['remote_state_dir'] = str(private / 'fresh-owner-state')
        require(fresh['hia_worker'] == config['hia_worker'], 'fresh worker changed selected authority')
        open_transport(fresh, 'runtime-config-fresh-worker.json')
        replay_subjects(subjects, original_jobs, fresh_worker=True)

        # Restart replay above still consumes the exact old requests and receipts.
        # Prepare a distinct same-source word subject for fresh-owner refusals;
        # neither old context is renewed and these new builds are not replay.
        original_contexts = {label: deepcopy(subject['session'].context)
                             for label, subject in subjects.items()}
        fresh_word = emit_subject('word-fresh-refusals', word_checked, word_workload,
            {**deepcopy(report['subjects']['word']['source']),
             'qualification_phase': 'fresh-worker-refusal-preparation',
             'independent_from_retained_replay': True}, original_object_label='word')
        require(fresh_word['session'].context not in original_contexts.values()
                and all(subject['session'].context == original_contexts[label]
                        and subject['arguments']['context'] == original_contexts[label]
                        for label, subject in subjects.items())
                and fresh_word['core_bytes'] == word['core_bytes']
                and fresh_word['object_bytes'] == word['object_bytes'],
                'fresh refusal context must be independent and retain the exact original word subject')
        fresh_refusals = word_profile_refusals(fresh_word, client, keep_worker, phase='fresh-worker')
        require(fresh_refusals['context'] != initial_refusals['context']
                and fresh_refusals['canonical_core_sha256'] == initial_refusals['canonical_core_sha256']
                and fresh_refusals['object_sha256'] == initial_refusals['object_sha256']
                and {key: value['error']['code'] for key, value in fresh_refusals['rejections'].items()}
                    == {key: value['error']['code'] for key, value in initial_refusals['rejections'].items()},
                'fresh worker must preserve every original live-context refusal boundary')
        report['refusal_phases']['fresh_worker'] = fresh_refusals
        report['checks']['fresh_worker_complete_original_refusal_group_observed'] = True
        report['checks']['fresh_worker_refusals_preserve_old_contexts_and_original_limits'] = True
        report['scope']['fresh_refusal_preparation_is_retained_replay'] = False
        report['scope']['fresh_refusal_preparation_performed_new_object_codegen'] = True
        save()
        injected = deepcopy(arguments)
        injected['request_key'] = session.key('public-admin-injection')
        injected['selfhost_module_profile'] = args.worker_profile
        before = helper.job_ids(transport, journal)
        check_sources()
        try:
            result = transport.rpc('tools/call', {'name': 'hia_emit', 'arguments': injected})
        except Exception as exc:
            records = transport.protocol_records
            require(records and records[-1]['request']['params'] == {'name': 'hia_emit', 'arguments': injected}
                    and type(records[-1]['response'].get('error')) is dict,
                    'admin injection ended without an explicit original MCP error response')
            report['admin_field_refusal'] = {'protocol': deepcopy(records[-1]), 'exception': str(exc)}
        else:
            require(result.get('isError') is True, 'public tool arguments selected administrator authority')
            report['admin_field_refusal'] = {'result': result}
        check_sources()
        require(helper.job_ids(transport, journal) == before, 'invalid public admin field launched an SSH job')
        report['checks']['public_tool_cannot_select_admin_profile_or_launch_worker'] = True
        selection.check()
        require(policy.same_json(selection.identity(),
                report['native_json_selection'] if native_json else
                report['native_core_selection'] if composition is not None else report['module_selection']),
                'installation identity changed')
        report['sources_after'] = {'runtime': helper.source_identity(runtime_source, args.expected_runtime_source),
                                  'hepta': helper.source_identity(hepta, args.expected_hepta_source)}
        require(report['sources_after'] == report['sources'], 'product source identities changed')
        report['checks']['exact_sources_and_installation_unchanged'] = True
        report['status'] = 'PASS'
    except BaseException as exc:
        report['status'] = 'HOLD'
        report['error'] = {'type': type(exc).__name__, 'message': str(exc), 'traceback': traceback.format_exc()}
    finally:
        if transport is not None:
            try:
                owned = helper.job_ids(transport, journal)
                report['final_owned_jobs'] = []
                for ident in owned:
                    status = helper.generic_call(transport, 'process_status', {'host': 'loopback', 'job_id': ident}, journal)
                    require(status.get('job_id') == ident, 'owned inventory returned a different job identity')
                    if status.get('terminal_publication_confirmed') is not True:
                        report['status'] = 'HOLD'
                        helper.generic_call(transport, 'process_cancel', {'host': 'loopback', 'job_id': ident}, journal)
                        status = helper.generic_call(transport, 'process_wait',
                            {'host': 'loopback', 'job_id': ident, 'timeout_seconds': 30}, journal)
                        require(status.get('job_id') == ident, 'owned wait returned a different job identity')
                    if status.get('terminal_publication_confirmed') is not True:
                        cleanup_errors.append('original owned job termination unconfirmed: ' + ident)
                    if report['status'] == 'PASS':
                        require(status.get('state') == 'succeeded' and type(status.get('exit_code')) is int
                                and status['exit_code'] == 0,
                                'completed tool inventory includes an unsuccessful original worker')
                    report['final_owned_jobs'].append(status)
                if report['status'] != 'PASS' and client is not None:
                    failed = {row['response']['operation']['job_id'] for row in client.records
                        if row.get('response', {}).get('status') in {'unknown', 'accepted'}
                        and isinstance(row['response'].get('operation'), dict)
                        and row['response']['operation'].get('host') == 'loopback'
                        and isinstance(row['response']['operation'].get('job_id'), str)}
                    report['failed_worker_outputs'] = []
                    for ident in sorted(failed):
                        require(ident in owned, 'failed response refers to a foreign controller job')
                        report['failed_worker_outputs'].append(helper.retain_failed_worker_output(
                            transport, ident, output, journal, directory_name='failed-worker-' + ident))
            except Exception as exc:
                cleanup_errors.append('owned job reconciliation: ' + str(exc))
        try:
            close_transport()
        except Exception as exc:
            cleanup_errors.append('MCP: ' + str(exc))
        if not cleanup_errors and state_root.exists():
            try:
                shutil.copytree(state_root, output / 'closed-worker-state')
            except Exception as exc:
                cleanup_errors.append('closed diagnostic state snapshot: ' + str(exc))
        if ssh is not None:
            try:
                cleanup_errors.extend(ssh.close())
            except Exception as exc:
                cleanup_errors.append('SSH: ' + str(exc))
        report['cleanup_errors'] = cleanup_errors
        if cleanup_errors:
            report['status'] = 'HOLD'
        save(final=True)
        journal.close()
    print(json.dumps({'status': report['status'], 'checks': report['checks'], 'output': str(output / 'report.json')}))
    return 0 if report['status'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())

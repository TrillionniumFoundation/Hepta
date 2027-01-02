#!/usr/bin/env python3
"""Replay the complete source-CI and current MCP author chain, or check without writes.

All authors run in a private source copy. Only after the full replay succeeds can
--write publish generated files. --check never writes in the source checkout.
This is source maintenance, not a native, formal, installation or release gate.
"""
from __future__ import annotations

import argparse
import importlib.metadata
import importlib.machinery
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile
import time

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/refresh_hia_derived.py'
DOC = 'docs/HIA_DERIVED_SOURCE_REFRESH.md'
TEST = 'tests/test_hia_derived_refresh.py'

# The original source CI's explicit author domain is retained. The first check
# refuses any mismatch, so an added CI author cannot silently escape this entry.
CORE_AUTHORS = (
    'agent_schema',
    'core_workspace_pipeline', 'core_workspace_facts', 'core_workspace_facts_cli', 'core_workspace_materialize',
    'core_workspace_cli', 'capability_renaming', 'core_module_graph', 'scalar_module_object',
    'scalar_helper_module_object', 'scalar_helper_module_frontend', 'borrowed_module_object', 'borrowed_module_frontend',
    'borrowed_module_linker', 'borrowed_write_module_object', 'borrowed_write_module_frontend', 'borrowed_write_module_linker',
    'borrowed_cfg_module_object', 'borrowed_cfg_module_frontend', 'borrowed_cfg_module_linker', 'core_loan_module_object',
    'core_loan_module_linker', 'core_workspace_json', 'core_workspace_json_cli', 'agent_identity',
    'agent_slice', 'elf_linker', 'native_filter', 'core_json_cli',
    'agent_stdio', 'agent_snapshot', 'agent_snapshot_json', 'agent_snapshot_json_cli',
    'sha256_stream', 'native_observer', 'sha256', 'json_preflight',
    'json_decode', 'json_source_positions', 'json_canonical', 'core_json_frontend',
    'assembly_v2_frontend', 'assembly_core_frontend', 'assembly_renderer', 'selfhost',
    'selfhost_keyword_modules', 'agent_binary64', 'agent_data_json', 'instruction_policy',
    'program_shape', 'function_shape', 'core_admission_result', 'program_admission_result',
    'core_backend_support_result', 'core_value_result', 'core_call_result', 'artifact_publication', 'core_admission_cli',
    'core_admission', 'agent_binary64_format', 'core_patch', 'core_patch_cli',
    'core_patch_result_cli', 'composite_types', 'task_helpers', 'composite_functions',
    'composite_constructor', 'composite_outer', 'worker_request', 'subprocess',
    'release_install', 'release_selection', 'retirement_state', 'installed_release_ledger',
    'agent_journal', 'execution_budget', 'candidate_budget', 'source_build',
    'nominal_json', 'slot_ledger', 'slot_result', 'cli_control',
    'cli_format', 'json_wire', 'worker_report', 'machine_encoding',
    'owned_scalar_wrappers',
    'arm64_encoding', 'arm64_object_container', 'arm64_scalar_packet', 'machine_state',
    'machine_instructions', 'machine_plan', 'core_lowering', 'core_emitter',
    'byte_wrapper', 'machine_object', 'execution_observation', 'continuation', 'continuation_build',
    'fd_transfer', 'checked_shift_proof',
)

# These current, explicitly consumed sources retain their original authors.
# Keep this domain separate so every previous Core/installation command and
# its historical sequence remains intact. All original Core outputs exist
# before these authors run, including the keyword module packer they consume.
CURRENT_SOURCE_AUTHORS = (
    'source_build_bootstrap',
    'runtime_manifest',
    'candidate_build',
    'machine_build',
    'filter_build',
    'scalar_leaf_native',
    'scalar_leaf_immediates_native',
    'agent_stdio_build',
    'agent_transaction_build',
    'publication_build',
    'installed_release_build',
    'controller_tools_build',
    'core_json_build',
    'core_pair_build',
    'core_loan_module_build',
    'composite_build',
    'worker_build',
    'workspace_build',
    'leaf_build',
    'keyword_build',
    'store_cost_build',
    'source_envelope',
)
CURRENT_SOURCE_INPUTS = frozenset(
    'tools/generate_hia_' + name + '.py' for name in CURRENT_SOURCE_AUTHORS)
CURRENT_SOURCE_OUTPUTS = frozenset((
    'examples/hia_bootstrap/source_build_bootstrap.hepta',
    'examples/hia_bootstrap/runtime_digest.hepta',
    'examples/hia_bootstrap/runtime_manifest.hepta',
    'examples/hia_bootstrap/candidate_build.hepta',
    'examples/hia_bootstrap/backend_build.hepta',
    'examples/hia_bootstrap/machine_build.hepta',
    'examples/hia_bootstrap/filter_build.hepta',
    'examples/hia_bootstrap/scalar_leaf_native.hepta',
    'examples/hia_bootstrap/scalar_leaf_immediates_native.hepta',
    'examples/hia_bootstrap/agent_stdio_build.hepta',
    'examples/hia_bootstrap/agent_transaction_build.hepta',
    'examples/hia_bootstrap/publication_build.hepta',
    'examples/hia_bootstrap/installed_release_build.hepta',
    'examples/hia_bootstrap/controller_tools_build.hepta',
    'examples/hia_bootstrap/core_json_build.hepta',
    'examples/hia_bootstrap/core_pair_bridge.hepta',
    'examples/hia_bootstrap/core_pair_build.hepta',
    'examples/hia_bootstrap/core_loan_module_build.hepta',
    'examples/hia_bootstrap/composite_build.hepta',
    'examples/hia_bootstrap/worker_build.hepta',
    'examples/hia_bootstrap/workspace_bridge.hepta',
    'examples/hia_bootstrap/workspace_build.hepta',
    'examples/hia_bootstrap/leaf_build.hepta',
    'examples/hia_bootstrap/keyword_frame.hepta',
    'examples/hia_bootstrap/keyword_packer_cli.hepta',
    'examples/hia_bootstrap/store_cost_build.hepta',
    'examples/hia_bootstrap/source_envelope.hepta',
))

# Keep the current source-CI commands intact. This independent current domain
# supplies the three tracked inputs consumed by the installation author.
INSTALLATION_AUTHORS = ('worker_install_sources',)
INSTALLATION_OUTPUTS = frozenset((
    'examples/hia_bootstrap/source_worker_install_bind.hepta',
    'examples/hia_bootstrap/installed_worker_entry.hepta',
    'examples/hia_bootstrap/installed_worker_entry_packer.hepta',
))

# Fixed release-owner capture inputs are tracked Core source. The original
# source-CI commands and installed Worker trio keep their own author domains.
CONSTRUCTION_AUTHORS = ('direct_load_plan', 'release_build_entry', 'worker_install_entry', 'worker_config_bind')
PRIMARY_RELEASE_SOURCES = frozenset((
    'examples/hia_bootstrap/source_release_kit.hepta',
    'examples/hia_bootstrap/source_release_member_plan.hepta',
    'examples/hia_bootstrap/source_release_stage_plan.hepta',
    'examples/hia_bootstrap/source_compiler_manifest.hepta',
))
CONSTRUCTION_OUTPUTS = frozenset((
    'examples/hia_bootstrap/direct_load_plan.hepta',
    'examples/hia_bootstrap/direct_call_packer.hepta',
    'examples/hia_bootstrap/release_build_entry.hepta',
    'examples/hia_bootstrap/release_build_entry_bind.hepta',
    'examples/hia_bootstrap/release_build_entry_packer.hepta',
    'examples/hia_bootstrap/worker_install_entry.hepta',
    'examples/hia_bootstrap/worker_install_entry_bind.hepta',
    'examples/hia_bootstrap/worker_install_entry_packer.hepta',
    'examples/hia_bootstrap/worker_config_bind.hepta',
    'examples/hia_bootstrap/worker_config_json.hepta',
    'examples/hia_bootstrap/worker_config_bind_packer.hepta',
))

DERIVED_DOCUMENTS = frozenset((
    'docs/CURRENT.md',
    'docs/HIA_NATIVE_SOURCE_AUTHORITY.json',
    'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json',
    'docs/HIA_AGENT_NATIVE_CONTRACT_SCHEMA_CHECK.json',
    'docs/HIA_AGENT_MACOS_ARM64_SCALAR_TOOL_CATALOG.json',
    'docs/HIA_AGENT_MACOS_ARM64_SCALAR_CONTRACT_SCHEMA_CHECK.json',
    'docs/HIA_AGENT_LINUX_OWNED_TOOL_CATALOG.json',
    'docs/HIA_AGENT_LINUX_OWNED_CONTRACT_SCHEMA_CHECK.json',
    'docs/HIA_MCP_CURRENT_AUTHOR_SOURCES_V1.json',
    'docs/HIA_LANGUAGE_REGISTRY.json',
    'docs/HIA_LANGUAGE_REGISTRY.md',
    'docs/HIA_MCP_SCHEMA_PROJECTION.json',
    'docs/HIA_SELFHOST_LANGUAGE_COVERAGE.json',
    'docs/HIA_SELFHOST_CORE_SUPPORT.json',
    'docs/HIA_BYTE_WRAPPER_ABI.json',
    'docs/HIA_CORE_EMITTER_ABI.json',
    'docs/HIA_CORE_LOWERING_ABI.json',
    'docs/HIA_EXECUTION_OBSERVATION_ABI.json',
    'docs/HIA_MACHINE_OBJECT_ABI.json',
))
DERIVED_INPUT_SECTIONS = {
    'docs/CURRENT.md': (b'<!-- BEGIN GENERATED HIA COMPILER CAPACITY -->',
                        b'<!-- END GENERATED HIA COMPILER CAPACITY -->'),
}
DERIVED_CODE = frozenset((
    'hepta/hia_composite_constructor_errors.py',
    'hepta/hia_composite_functions_errors.py',
    'hepta/hia_selfhost_capacity.py',
    'tools/hia_mcp_request_audit_syscalls.S',
))
AGENT_SCHEMA_OUTPUTS = frozenset((
    'examples/hia_bootstrap/agent_schema.hepta',
    'examples/hia_bootstrap/agent_response_schema.hepta',
    'examples/hia_bootstrap/agent_verify_response_schema.hepta',
    'examples/hia_bootstrap/agent_payload_schema.hepta',
    'examples/hia_bootstrap/agent_plan_schema.hepta',
))
CORE_ADMISSION_RESULT_OUTPUTS = frozenset((
    'examples/hia_bootstrap/core_admission_result.hepta',
))
EXTRA_INPUTS = (SELF, DOC, TEST, 'docs/HIA_AGENT_NATIVE_RUNTIME_CONTRACT.md')

CURRENT_INVENTORY_OUTPUTS = frozenset((
    'examples/hia_bootstrap/source_current_release_inventory.hepta',
))

CURRENT_INVENTORY_REPLAY = '''from pathlib import Path
from tools import generate_hia_current_release_inventory as author
root = str(Path.cwd())
author.main(['--core-root', root])
author.main(['--core-root', root, '--check'])
'''

MCP_REPLAY = '''from pathlib import Path
from tools.hia_mcp_author_closure import current_component_sources, current_supplemental_sources
from tools.qualify_hia_mcp_author_closure import shape
from tools import generate_hia_mcp_request_audit as audit
sources, roles = current_component_sources()
supplement = current_supplemental_sources()
assert len(roles) == 64 and len(sources) == 62 and set(sources) == set(roles.values())
assert set(supplement) == {'examples/hia_bootstrap/mcp_service_http_session.hepta'}
assert not set(sources).intersection(supplement)
for name, raw in sorted({**sources, **supplement}.items()):
    assert type(raw) is bytes
    shape(raw)
    Path(name).write_bytes(raw)
Path('tools/hia_mcp_request_audit_syscalls.S').write_bytes(audit.adapter_source().encode())
print('MCP authors replayed: 64 roles, 62 unique sources, 1 HTTP supplement, 1 syscall adapter')
'''

NATIVE_AUTHORITY_REPLAY = '''from tools import generate_hia_current_native_source_authority as author
raw, _report = author.generated(author.ROOT)
target = author.ROOT / author.SOURCE_PATH
if target.exists():
    author.captured_document(target)
    target.unlink()
author.publish(target, raw)
author.main(['--root', str(author.ROOT), '--check'])
'''


def require(value, message):
    if not value:
        raise ValueError(message)


def generated(name):
    if name in PRIMARY_RELEASE_SOURCES:
        return False
    return name in DERIVED_DOCUMENTS or name in DERIVED_CODE or (
        name.startswith('examples/hia_bootstrap/') and name.endswith('.hepta'))


def document_envelope(name, raw):
    start, end = DERIVED_INPUT_SECTIONS[name]
    require(raw.count(start) == 1 and raw.count(end) == 1
            and raw.index(start) < raw.index(end),
            'required generated-input section differs: ' + name)
    return raw.split(start, 1)[0], raw.split(end, 1)[1]


def check_generated_input(name, captured, raw):
    if name in DERIVED_INPUT_SECTIONS:
        require(captured is not None, 'required author input missing: ' + name)
        require(document_envelope(name, captured[0]) == document_envelope(name, raw),
                'author changed text outside its generated section: ' + name)


def regular_bytes(path):
    # Same nonblocking, no-follow source-read contract used by the MCP author
    # qualifier. No permission changes or aliased input copies are admitted.
    from tools.qualify_hia_mcp_author_closure import read_regular, unaliased
    unaliased(path)
    return read_regular(path)


def stamp(path):
    info = path.lstat()
    return tuple(getattr(info, key) for key in (
        'st_dev', 'st_ino', 'st_mode', 'st_nlink', 'st_size', 'st_mtime_ns', 'st_ctime_ns'))


def input_paths(root):
    from tools.hia_selfhost_contract import bootstrap_source_files, CONTRACT_PATH
    paths = (set(bootstrap_source_files(root)) | set(EXTRA_INPUTS)
             | set(DERIVED_DOCUMENTS) | set(DERIVED_CODE)
             | set(AGENT_SCHEMA_OUTPUTS) | set(CORE_ADMISSION_RESULT_OUTPUTS)
             | set(INSTALLATION_OUTPUTS)
             | set(CONSTRUCTION_OUTPUTS) | {CONTRACT_PATH})
    paths.update(CURRENT_INVENTORY_OUTPUTS)
    paths.update(CURRENT_SOURCE_INPUTS)
    paths.update(CURRENT_SOURCE_OUTPUTS)
    paths.update(path.relative_to(root).as_posix() for path in (root / 'hepta').rglob('*.py'))
    for name in ('tools/__init__.py', 'tests/__init__.py'):
        if (root / name).exists():
            paths.add(name)
    return tuple(sorted(paths))


def capture(root):
    rows = {}
    for name in input_paths(root):
        path = root / name
        if not path.exists():
            require(generated(name) and name not in DERIVED_INPUT_SECTIONS,
                    'required author input missing: ' + name)
            rows[name] = None
            continue
        before = stamp(path)
        raw = regular_bytes(path)
        require(stamp(path) == before, 'source changed during capture: ' + name)
        if name in DERIVED_INPUT_SECTIONS:
            document_envelope(name, raw)
        rows[name] = (raw, before)
    return rows


def recheck(root, rows):
    require(input_paths(root) == tuple(rows), 'author input domain changed during replay')
    for name, captured in rows.items():
        path = root / name
        if captured is None:
            require(not path.exists() and not path.is_symlink(), 'missing output appeared during replay: ' + name)
        else:
            require(stamp(path) == captured[1] and regular_bytes(path) == captured[0],
                    'original source changed during replay: ' + name)
            require(stamp(path) == captured[1], 'original source identity changed during replay: ' + name)


def check_author_domain(root):
    workflow = regular_bytes(root / '.github/workflows/hia-core.yml').decode()
    declarations = re.findall(r'for component in ([a-z0-9_ ]+); do\s+python -B -m "tools\.generate_hia_\$component"\s+done', workflow)
    require(len(declarations) == 1 and tuple(declarations[0].split()) == CORE_AUTHORS,
            'original CI author domain differs; review the complete entry before refreshing')
    require(CORE_AUTHORS and len(set(CORE_AUTHORS)) == len(CORE_AUTHORS),
            'core author domain is empty or contains duplicates')
    installation = re.findall(
        r'for installation_component in ([a-z0-9_ ]+); do\s+'
        r'python -B -m "tools\.generate_hia_\$installation_component"\s+'
        r'python -B -m "tools\.generate_hia_\$installation_component" --check\s+done', workflow)
    require(len(installation) == 1
            and tuple(installation[0].split()) == INSTALLATION_AUTHORS
            and INSTALLATION_AUTHORS
            and len(set(INSTALLATION_AUTHORS)) == len(INSTALLATION_AUTHORS),
            'current installation CI author domain differs')

    construction = re.findall(
        r'for construction_component in ([a-z0-9_ ]+); do\s+'
        r'python -B -m "tools\.generate_hia_\$construction_component"\s+'
        r'python -B -m "tools\.generate_hia_\$construction_component" --check\s+done', workflow)
    require(len(construction) == 1
            and tuple(construction[0].split()) == CONSTRUCTION_AUTHORS
            and CONSTRUCTION_AUTHORS
            and len(set(CONSTRUCTION_AUTHORS)) == len(CONSTRUCTION_AUTHORS)
            and not set(CONSTRUCTION_AUTHORS).intersection(INSTALLATION_AUTHORS),
            'current construction CI author domain differs')
    authority = re.findall(
        r'(?m)^[ \t]*(?:run:[ \t]*)?python -B -m '
        r'tools\.generate_hia_current_native_source_authority --check[ \t]*$', workflow)
    require(len(authority) == 1, 'current native authority CI check differs')
    inventory = re.findall(
        r'(?m)^[ \t]*(?:run:[ \t]*)?python -B -m '
        r'tools\.generate_hia_current_release_inventory --core-root "\$PWD" --check[ \t]*$', workflow)
    require(len(inventory) == 1, 'current Core inventory CI check differs')
    current_source = re.findall(
        r'for current_source_component in ([a-z0-9_ ]+); do\s+'
        r'python -B -m "tools\.generate_hia_\$current_source_component"\s+done', workflow)
    require(len(current_source) == 1
            and tuple(current_source[0].split()) == CURRENT_SOURCE_AUTHORS
            and CURRENT_SOURCE_AUTHORS
            and len(set(CURRENT_SOURCE_AUTHORS)) == len(CURRENT_SOURCE_AUTHORS)
            and not set(CURRENT_SOURCE_AUTHORS).intersection(
                CORE_AUTHORS + INSTALLATION_AUTHORS + CONSTRUCTION_AUTHORS),
            'current source CI author domain differs')
    order = re.findall(
        r'for component in [a-z0-9_ ]+; do\s+'
        r'python -B -m "tools\.generate_hia_\$component"\s+done\s+'
        r'for current_source_component in ([a-z0-9_ ]+); do', workflow)
    require(len(order) == 1 and tuple(order[0].split()) == CURRENT_SOURCE_AUTHORS,
            'current source CI dependency order differs')


def check_ci_dependencies(root):
    workflow = regular_bytes(root / '.github/workflows/hia-core.yml').decode()
    commands = re.findall(
        r'(?m)^\s*(?:-\s+)?(?:run:\s*)?python -m pip install ([^\r\n]+)$', workflow)
    pins = []
    for command in commands:
        for requirement in shlex.split(command, comments=True):
            if re.match(r'(?i)^jsonschema(?:$|[^a-z0-9_-])', requirement):
                pin = re.fullmatch(r'jsonschema==([0-9]+(?:\.[0-9]+)+)', requirement)
                require(pin is not None, 'original CI jsonschema dependency must have an exact version pin')
                pins.append(pin[1])
    require(pins and len(set(pins)) == 1,
            'original CI jsonschema version pin is missing or inconsistent')
    expected = pins[0]
    try:
        actual = importlib.metadata.version('jsonschema')
    except importlib.metadata.PackageNotFoundError as error:
        raise ValueError('source refresh requires CI jsonschema==' + expected + '; distribution is missing') from error
    require(actual == expected,
            'source refresh requires CI jsonschema==' + expected + '; installed version is ' + actual)
    # Authors replace PYTHONPATH with their captured source. Do not accept a
    # dependency supplied only by the ambient path that they will discard.
    environment = dict(os.environ)
    environment.pop('PYTHONPATH', None)
    return dependency_probe(expected, environment)


DEPENDENCY_PROBE = '''import importlib.metadata, json, jsonschema
print(json.dumps({'schema': 'hepta.hia.derived-dependency-probe.v1',
                  'version': importlib.metadata.version('jsonschema'),
                  'module_file': jsonschema.__file__},
                 sort_keys=True, separators=(',', ':')))
'''


def dependency_probe(expected, environment, *, cwd=None):
    try:
        result = subprocess.run([sys.executable, '-P', '-B', '-c', DEPENDENCY_PROBE],
            cwd=cwd, env=environment, stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=10, check=False)
    except subprocess.TimeoutExpired as error:
        raise ValueError('author dependency probe exceeded its 10-second deadline') from error
    require(type(result.returncode) is int and result.returncode == 0
            and type(result.stderr) is bytes and result.stderr == b''
            and type(result.stdout) is bytes and 0 < len(result.stdout) <= 8192,
            'author dependency probe did not complete with a bounded clean response')
    try:
        result_value = json.loads(result.stdout)
    except (ValueError, UnicodeError) as error:
        raise ValueError('author dependency probe returned invalid JSON') from error
    require(type(result_value) is dict
            and set(result_value) == {'schema', 'version', 'module_file'}
            and result_value['schema'] == 'hepta.hia.derived-dependency-probe.v1'
            and type(result_value['version']) is str
            and type(result_value['module_file']) is str
            and len(result_value['module_file']) <= 4096
            and Path(result_value['module_file']).is_absolute()
            and result.stdout == (json.dumps(result_value, sort_keys=True,
                separators=(',', ':')) + '\n').encode(),
            'author dependency probe response differs from its exact protocol')
    require(result_value['version'] == expected,
            'author Python requires CI jsonschema==' + expected
            + '; resolved version is ' + result_value['version'])
    return result_value


def author_environment(stage):
    require(os.pathsep not in str(stage), 'replay stage contains a Python path separator')
    environment = dict(os.environ)
    environment['PYTHONPATH'] = str(stage)
    for key in ('TMPDIR', 'TEMP', 'TMP'):
        environment[key] = str(stage.parent.parent)
    return environment


def check_staged_ci_dependencies(stage, expected):
    # Script-style authors also prepend tools/ or tests/. The dependency must
    # resolve from the admitted Python installation under every author form.
    roots = {stage}
    roots.update((stage / args[0]).parent for _label, args in commands()
                 if args[0].endswith('.py'))
    for root in roots:
        for suffix in ('', *importlib.machinery.all_suffixes()):
            require(not os.path.lexists(root / ('jsonschema' + suffix)),
                    'captured author source shadows the jsonschema dependency')
    actual = dependency_probe(expected['version'], author_environment(stage), cwd=stage)
    require(actual == expected, 'captured author dependency identity differs from the preflight')


def commands():
    yield 'catalog', ('tools/generate_hia_agent_native_contract.py',)
    for component in CORE_AUTHORS:
        yield 'core:' + component, ('-m', 'tools.generate_hia_' + component)
    yield 'mcp:64-roles-and-http', ('-c', MCP_REPLAY)
    yield 'mcp:source-manifest', ('tools/qualify_hia_mcp_author_closure.py', '--update-contract')
    yield 'language:registry', ('tools/generate_hia_language_registry.py',)
    # The inventory binds the semantic support projection. Replay that original
    # author first; the final pass still binds every completed output byte.
    yield 'selfhost:semantic-contract', ('tools/generate_hia_selfhost_contract.py',)
    yield 'language:inventory', ('tests/test_hia_selfhost_language_coverage.py', '--generate-inventory')
    yield 'selfhost:source-contract', ('tools/generate_hia_selfhost_contract.py',)


def current_source_commands():
    for component in CURRENT_SOURCE_AUTHORS:
        yield 'current-source:' + component, ('-m', 'tools.generate_hia_' + component)


def installation_commands():
    for component in INSTALLATION_AUTHORS:
        arguments = ('-m', 'tools.generate_hia_' + component)
        yield 'installation:' + component, arguments
        yield 'installation:' + component + ':check', (*arguments, '--check')


def construction_commands():
    for component in CONSTRUCTION_AUTHORS:
        arguments = ('-m', 'tools.generate_hia_' + component)
        yield 'construction:' + component, arguments
        yield 'construction:' + component + ':check', (*arguments, '--check')


def authority_commands():
    yield 'authority:current-native-source', ('-c', NATIVE_AUTHORITY_REPLAY)


def current_inventory_commands():
    yield 'inventory:current-core-paths', ('-c', CURRENT_INVENTORY_REPLAY)


def maintenance_commands():
    # The final support identity must see the actual new installation bytes.
    # Removing this explicit group recovers every original command in order.
    for label, arguments in commands():
        if label == 'mcp:64-roles-and-http':
            yield from current_source_commands()
        if label == 'selfhost:semantic-contract':
            yield from authority_commands()
        if label == 'selfhost:source-contract':
            yield from construction_commands()
            yield from installation_commands()
            # This separate projector binds the complete current Core path
            # domain. Rebuild it before the final support hashes its bytes.
            yield from current_inventory_commands()
        yield label, arguments


def run_stage(stage, records):
    require(os.pathsep not in str(stage), 'replay stage contains a Python path separator')
    # Normalize the admitted parent before invoking existing authors, including
    # ones which use the stdlib's temporary-directory discovery internally.
    # Script-style authors start with stage/tools or stage/tests on sys.path.
    # Resolve their package imports from this captured source, never an
    # unrelated checkout inherited through the operator's PYTHONPATH.
    environment = author_environment(stage)
    for label, args in maintenance_commands():
        print('Replaying ' + label, file=sys.stderr, flush=True)
        started = time.monotonic()
        result = subprocess.run([sys.executable, '-B', *args], cwd=stage,
            env=environment, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
        record = {'stage': label, 'arguments': list(args), 'returncode': result.returncode,
                  'elapsed_s': time.monotonic() - started,
                  'stdout': result.stdout.decode('utf-8'), 'stderr': result.stderr.decode('utf-8')}
        records.append(record)
        # Preserve completed-stage costs in the existing retained error stream,
        # including when an enclosing owner terminates a later author.
        print('HIA_AUTHOR_COMPLETED ' + json.dumps({
            'schema': 'hepta.hia.derived-author-progress.v1',
            'completed': len(records), 'stage': label, 'arguments': list(args),
            'returncode': record['returncode'], 'elapsed_s': record['elapsed_s'],
        }, sort_keys=True, allow_nan=False), file=sys.stderr, flush=True)
        require(result.returncode == 0, 'original author failed: ' + label + '\n' + record['stderr'])


def expected_outputs(stage, rows, staged_stamps):
    # A source generator cannot quietly change its own implementation or add a
    # new undeclared output to the maintenance transaction.
    found = {path.relative_to(stage).as_posix() for path in stage.rglob('*') if path.is_file()}
    require(found == set(rows), 'staged author changed the declared file domain: ' + repr(sorted(found ^ set(rows))))
    outputs = {}
    for name, captured in rows.items():
        raw = regular_bytes(stage / name)
        check_generated_input(name, captured, raw)
        rewritten = stamp(stage / name) != staged_stamps[name]
        if rewritten and generated(name):
            outputs[name] = raw
        else:
            require(not rewritten and captured is not None and raw == captured[0],
                    'author changed a non-generated input: ' + name)
    require((DERIVED_DOCUMENTS | DERIVED_CODE) <= set(outputs),
            'original author did not replay a declared derived document or adapter')
    required_admission_result = CORE_ADMISSION_RESULT_OUTPUTS.intersection(rows)
    require(required_admission_result <= set(outputs)
            and all(outputs[name] for name in required_admission_result),
            'core admission result author did not replay a complete declared source')
    required_installation = INSTALLATION_OUTPUTS.intersection(rows)
    require(required_installation <= set(outputs)
            and all(outputs[name] for name in required_installation),
            'current installation author did not replay a complete declared source')
    required_construction = CONSTRUCTION_OUTPUTS.intersection(rows)
    require(required_construction <= set(outputs)
            and all(outputs[name] for name in required_construction),
            'current construction author did not replay a complete declared source')
    required_inventory = CURRENT_INVENTORY_OUTPUTS.intersection(rows)
    require(required_inventory <= set(outputs)
            and all(outputs[name] for name in required_inventory),
            'current Core inventory author did not replay its complete declared source')
    required_current = CURRENT_SOURCE_OUTPUTS.intersection(rows)
    require(required_current <= set(outputs)
            and all(outputs[name] for name in required_current),
            'current source authors did not replay every complete declared source')
    return outputs


def publish(root, rows, outputs, *, check):
    recheck(root, rows)
    for name, raw in outputs.items():
        check_generated_input(name, rows[name], raw)
    changed = [name for name, raw in outputs.items() if rows[name] is None or raw != rows[name][0]]
    require(all(generated(name) for name in outputs), 'undeclared derived output')
    if not check:
        published = {}
        for name in changed:
            destination = root / name
            before = rows[name]
            if before is None:
                require(not destination.exists() and not destination.is_symlink(), 'output appeared before publication: ' + name)
            else:
                require(stamp(destination) == before[1] and regular_bytes(destination) == before[0],
                        'output changed before publication: ' + name)
                require(stamp(destination) == before[1], 'output identity changed before publication: ' + name)
            descriptor, temporary = tempfile.mkstemp(prefix='.' + destination.name + '.', dir=destination.parent)
            try:
                with os.fdopen(descriptor, 'wb') as stream:
                    stream.write(outputs[name]); stream.flush(); os.fsync(stream.fileno())
                os.chmod(temporary, 0o644)
                os.replace(temporary, destination)
                published[name] = stamp(destination)
            finally:
                if os.path.lexists(temporary):
                    os.unlink(temporary)
        require(input_paths(root) == tuple(rows), 'author input domain changed during publication')
        for name, captured in rows.items():
            path = root / name
            raw = outputs[name] if name in outputs else captured[0]
            expected_stamp = published[name] if name in published else captured[1]
            require(stamp(path) == expected_stamp and regular_bytes(path) == raw
                    and stamp(path) == expected_stamp,
                    'source changed during publication: ' + name)
    else:
        recheck(root, rows)
    return changed


def refresh(root, *, check, records):
    root = Path(root).resolve(strict=True)
    # gettempdir() itself probes candidates by writing a temporary file. Select
    # and check an explicit parent before any such probe or directory creation.
    temporary_parent = Path(next((os.environ[key] for key in ('TMPDIR', 'TEMP', 'TMP')
                                  if os.environ.get(key)), '/tmp')).resolve(strict=True)
    require(os.pathsep not in str(temporary_parent), 'temporary parent contains a Python path separator')
    require(temporary_parent.is_dir() and not temporary_parent.is_relative_to(root),
            'temporary replay must be outside the source checkout')
    check_author_domain(root)
    dependencies = check_ci_dependencies(root)
    require(not any(key.startswith('HEPTA_HIA_') and key.endswith('_MANIFEST') for key in os.environ),
            'source refresh does not select a native execution profile')
    rows = capture(root)
    with tempfile.TemporaryDirectory(prefix='hia-derived-source-', dir=temporary_parent) as temporary:
        stage = Path(temporary) / 'source'
        require(not Path(temporary).is_relative_to(root), 'temporary replay must be outside the source checkout')
        for name, captured in rows.items():
            path = stage / name
            path.parent.mkdir(parents=True, exist_ok=True)
            if captured is not None:
                path.write_bytes(captured[0]); path.chmod(0o644)
        staged_stamps = {name: stamp(stage / name) if captured is not None else None
                         for name, captured in rows.items()}
        check_staged_ci_dependencies(stage, dependencies)
        run_stage(stage, records)
        outputs = expected_outputs(stage, rows, staged_stamps)
        changed = publish(root, rows, outputs, check=check)
        return {'schema': 'hepta.hia.derived-source-refresh.v1',
            'mode': 'check' if check else 'write', 'status': 'STALE' if check and changed else 'CURRENT',
            'core_authors': len(CORE_AUTHORS), 'mcp_roles': 64, 'mcp_unique_sources': 62, 'mcp_supplemental_sources': 1,
            'original_author_stages': len(tuple(commands())),
            'current_source_author_stages': len(tuple(current_source_commands())),
            'current_source_outputs': len(CURRENT_SOURCE_OUTPUTS),
            'installation_author_stages': len(tuple(installation_commands())),
            'installation_source_outputs': len(INSTALLATION_OUTPUTS),
            'construction_author_stages': len(tuple(construction_commands())),
            'construction_source_outputs': len(CONSTRUCTION_OUTPUTS),
            'native_authority_author_stages': len(tuple(authority_commands())),
            'native_authority_source_outputs': 1,
            'current_inventory_author_stages': len(tuple(current_inventory_commands())),
            'current_inventory_source_outputs': len(CURRENT_INVENTORY_OUTPUTS),
            'mcp_syscall_adapters': 1, 'source_files': len(rows),
            'generated_outputs_replayed': len(outputs), 'changed': changed,
            'native_execution_qualified': False, 'formal_qualified': False, 'release_qualified': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--check', action='store_true')
    action.add_argument('--write', action='store_true')
    parser.add_argument('--report', type=Path, help='new complete author-log path outside the source checkout')
    args = parser.parse_args()
    if args.report is not None:
        require(not args.report.resolve().is_relative_to(ROOT), 'refresh evidence must be outside source')
        require(not os.path.lexists(args.report), 'refresh evidence requires a new report path')
    sys.path.insert(0, str(ROOT))
    records = []
    try:
        result = refresh(ROOT, check=args.check, records=records)
    except Exception as error:
        result = {'schema': 'hepta.hia.derived-source-refresh.v1', 'status': 'FAILED',
            'error': {'type': type(error).__name__, 'message': str(error)}, 'mode': 'check' if args.check else 'write',
            'native_execution_qualified': False, 'formal_qualified': False, 'release_qualified': False}
    if args.report is not None:
        with args.report.open('x', encoding='utf-8') as stream:
            stream.write(json.dumps({**result, 'author_records': records},
                                    sort_keys=True, indent=2, allow_nan=False) + '\n')
    print(json.dumps(result, sort_keys=True, allow_nan=False))
    return 0 if result['status'] == 'CURRENT' else 1


if __name__ == '__main__':
    raise SystemExit(main())


"""Explicit workspace-v6 Agent import through the installed native program.

Only metadata, immutable bytes and the native error envelope are handled here.
Workspace JSON, types, loan identities and Core production stay inside the
same-build native executable. The existing v3 helper pipeline is independent.
"""
from __future__ import annotations

from hashlib import sha256
import os
import struct

from .hia_agent_store import AgentRejected

FORMAT = 'typed-workspace-json.v6'
WORKSPACE_SCHEMA = 'hepta.hia.core-workspace.v6'
INDEX_RESOURCE = 'typed_program_v6'
MAX_BYTES = 8 << 20
ERROR_HEADER = struct.Struct('<8s3Q')
STAGES = ('facts', 'types', 'functions', 'materializer', 'nominal', 'exports', 'primitive')
PYTHON_OWNERS = (
    'hia_agent_typed_program.py', 'hia_typed_program_worker_runner.py',
    'hia_typed_program_worker_bundle.py', 'hia_typed_native_product.py',
    'hia_typed_native_coordinator.py', 'hia_agent_candidate_native.py',
    'hia_agent_service.py', 'hia_service_inspection_native.py',
    'hia_service_discovery_native.py', 'hia_native_helpers.py',
    'hia_agent_typed_workspace.py', 'hia_typed_workspace_worker_bundle.py',
    'hia_nominal_program_native.py',
    'hia_program_selfhost.py',
    'hia_selected_input.py', 'hia_process_ownership.py', 'hia_sealed_execution.py',
    'hia_typed_current_worker_bundle.py', 'hia_worker_store_profile.py',
)


class TypedProgramRefusal(AgentRejected):
    """Retain raw native refusal evidence for the ordinary diagnostic artifact."""

    def __init__(self, code, message, evidence, *, retry_action='correct_input'):
        super().__init__(code, message, retry_action=retry_action)
        if type(evidence) is not bytes or len(evidence) > MAX_BYTES:
            raise ValueError('typed refusal evidence must be complete bounded immutable bytes')
        self.native_evidence = evidence


def language_catalog():
    # This small index is returned by the existing Service discovery ports.
    # It is not appended to the old 72 KiB primitive/v3 decompressed table.
    return {'schema': WORKSPACE_SCHEMA, 'resource': INDEX_RESOURCE}


def _scope(importer):
    from . import hia_native_helpers as helpers
    from .hia_agent_candidate_native import NativeAgentCandidateImport
    from .hia_agent_typed_workspace import _current_importer
    from .hia_nominal_program_native import SELECTOR, PIN_SELECTOR
    from .hia_typed_program_worker_bundle import is_typed_program_worker_binding

    helpers._check_scope_owner()
    active, owner = helpers._ACTIVE, helpers._SCOPE_OWNER
    if (not is_typed_program_worker_binding(active) or owner is None
            or type(importer) is not NativeAgentCandidateImport):
        raise AgentRejected('E_HIA_NATIVE_UNAVAILABLE',
                            'workspace-v6 requires the explicit current native-program Worker')
    active.check()
    if SELECTOR in os.environ or PIN_SELECTOR in os.environ:
        raise AgentRejected('E_HIA_NATIVE_UNAVAILABLE',
                            'workspace-v6 cannot override its complete nominal authority')
    if not _current_importer(active, importer):
        raise AgentRejected('E_HIA_NATIVE_UNAVAILABLE',
                            'workspace-v6 requires this Worker importer and inspection selection')
    return active, owner


def capability(importer):
    from . import hia_native_helpers as helpers
    from .hia_agent_candidate_native import NativeAgentCandidateImport
    from .hia_typed_program_worker_bundle import is_typed_program_worker_binding

    helpers._check_scope_owner()
    selected = (is_typed_program_worker_binding(helpers._ACTIVE)
                and type(importer) is NativeAgentCandidateImport)
    build = None
    if selected:
        active, _owner = _scope(importer)
        product = active.typed_program()
        build = {'manifest_sha256': product.manifest_sha256, **product.expected_build,
                 'executable_sha256': sha256(product.executable).hexdigest()}
    return {
        'schema': 'hepta.hia.agent.typed-program-capability.v1',
        'language_schema': WORKSPACE_SCHEMA, 'source_format': FORMAT,
        'selection': 'explicit_complete_program' if selected else 'unavailable_in_this_selection',
        'current_build': build, 'entry_admission_required': True,
        'user_selected_code_or_paths': False, 'host_semantic_fallback': False,
        'retained_candidate': 'primitive Core bytes; complete native provenance is a diagnostic artifact',
        'v3_helper_contract_changed': False,
        'machine_refinement_proved': False, 'whole_language_qualified': False,
        'external_mcp_qualified': False, 'production_activated': False,
    }


def publish_resources(service):
    from .hia_agent_store import _agent_resource_path, wire

    guide = service.store.put(_agent_resource_path('docs/HIA_AGENT_TYPED_WORKSPACE_V6.md').read_bytes(),
                              'discovery')
    examples = service.store.put(
        _agent_resource_path('docs/HIA_AGENT_TYPED_WORKSPACE_V6_EXAMPLES.json').read_bytes(), 'discovery')
    current = service.store.put(wire(capability(service._native_candidate_import)), 'discovery')
    # Only this small, issued index reference joins the ordinary manifest.
    # Guide/example/capability bodies remain fully paged ordinary artifacts.
    body = wire({'schema': 'hepta.hia.agent.language-resources.v1',
                 'language_schema': WORKSPACE_SCHEMA, 'source_format': FORMAT,
                 'guide': guide, 'examples': examples, 'capability': current,
                 'read_tool': 'hia_read', 'maximum_page_bytes': 65536,
                 'entry_admission_required': True, 'host_semantic_fallback': False})
    service.resources[INDEX_RESOURCE] = service.store.put(body, 'discovery')


def decode_refusal(returncode, stdout, stderr):
    """Check only the exact transport frame; preserve native unsigned bits."""
    if (type(returncode) is not int or returncode not in (2, 3, 4)
            or type(stdout) is not bytes or stdout
            or type(stderr) is not bytes or not ERROR_HEADER.size <= len(stderr) <= 65536 + ERROR_HEADER.size):
        raise ValueError('workspace-v6 returned an invalid failure envelope')
    magic, stage, status, length = ERROR_HEADER.unpack_from(stderr)
    if magic != b'HIATERR1' or not 1 <= stage <= len(STAGES) or length != len(stderr) - ERROR_HEADER.size:
        raise ValueError('workspace-v6 error frame magic, stage or complete extent differs')
    diagnostic = stderr[ERROR_HEADER.size:]
    if returncode == 2:
        if stage == 5:
            if status not in (2, 3) or not diagnostic:
                raise ValueError('workspace-v6 nominal refusal lacks its original diagnostic')
        elif status == 0 or status > 0xffffffff or status == 0xfffffffe or diagnostic:
            raise ValueError('workspace-v6 HIA refusal is not its original uint32 status')
    elif returncode == 3:
        if status != 0xfffffffe or diagnostic:
            raise ValueError('workspace-v6 space refusal differs from its uint32 status')
    elif diagnostic and stage != 5:
        raise ValueError('workspace-v6 non-nominal failure contains an unexpected diagnostic')
    # I/O preserves the exact uint64 two's-complement bit pattern. No signed
    # conversion is applied to a HIA uint32 or a complete nominal exit code.
    return {'stage': stage, 'stage_name': STAGES[stage - 1], 'status_bits': str(status),
            'returncode': returncode, 'diagnostic_bytes': len(diagnostic),
            'diagnostic_sha256': sha256(diagnostic).hexdigest(),
            'diagnostic_hex': diagnostic.hex()}


def _evidence(raw, stdout, stderr, process, error=None):
    from .hia_agent_store import wire
    value = {'schema': 'hepta.hia.agent.typed-program-refusal-evidence.v1',
             'source_format': FORMAT, 'language_schema': WORKSPACE_SCHEMA,
             'input_bytes': len(raw), 'input_sha256': sha256(raw).hexdigest(),
             'stdout_bytes': len(stdout), 'stdout_sha256': sha256(stdout).hexdigest(),
             'stderr_bytes': len(stderr), 'stderr_sha256': sha256(stderr).hexdigest(),
             'stderr_hex': stderr.hex(), 'process': process,
             'native_diagnostic_rewritten': False, 'native_admission_passed': False}
    if error is not None:
        value['framed_refusal'] = error
    return wire(value)


def admit_workspace(importer, raw):
    from . import hia_native_helpers as helpers
    from .hia_agent_store import decode_data, wire
    from .hia_agent_inspection_native import installed_agent_inspection
    from .hia_agent_typed_workspace import _current_importer
    from .hia_loaded_source import loaded_source_identity
    from .hia_typed_program_worker_bundle import _product_identity
    from .hia_typed_program_worker_runner import run_workspace, TypedProgramRunFailure

    if type(raw) is not bytes or not 0 < len(raw) <= MAX_BYTES:
        raise AgentRejected('E_HIA_LIMIT', 'workspace-v6 requires immutable bytes within 8 MiB')
    active, scope_owner = _scope(importer)
    product = active.typed_program()
    nominal = active.nominal_program()
    nominal_bytes, diagnostics_manifest = importer._nominal, importer._diagnostics
    if nominal.executable != nominal_bytes or product.nominal_executable != nominal_bytes:
        raise AgentRejected('E_HIA_NATIVE_UNAVAILABLE', 'workspace-v6 nominal differs from this Worker importer')
    loaded = loaded_source_identity(__name__, PYTHON_OWNERS)
    identity = _product_identity(product)
    try:
        try:
            core, stderr, process = run_workspace(product, raw)
        except TypedProgramRunFailure as error:
            raise TypedProgramRefusal('E_HIA_TYPED_EXECUTION',
                'native workspace process or terminal custody failed; observe the original operation',
                _evidence(raw, error.stdout, error.stderr, error.report),
                retry_action='observe_original') from error
        if process['returncode'] != 0:
            try:
                refusal = decode_refusal(process['returncode'], core, stderr)
            except ValueError as error:
                raise TypedProgramRefusal('E_HIA_TYPED_PROTOCOL',
                    'native workspace failure did not match the exact product protocol',
                    _evidence(raw, core, stderr, process), retry_action='observe_original') from error
            code = 'E_HIA_TYPED_SPACE' if process['returncode'] == 3 else (
                'E_HIA_TYPED_IO' if process['returncode'] == 4 else 'E_HIA_TYPED_REJECTED')
            raise TypedProgramRefusal(code,
                'native workspace refused at ' + refusal['stage_name']
                + '; exact native diagnostic is retained in the details artifact',
                _evidence(raw, core, stderr, process, refusal),
                retry_action='observe_original' if process['returncode'] == 4 else 'correct_input')
        if stderr or not 0 < len(core) <= MAX_BYTES:
            raise TypedProgramRefusal('E_HIA_TYPED_PROTOCOL',
                'native workspace success has invalid complete output streams',
                _evidence(raw, core, stderr, process), retry_action='observe_original')
        workspace_sha, core_sha = sha256(raw).hexdigest(), sha256(core).hexdigest()
        receipt = {
            'schema': 'hepta.hia.typed-program-import.v1', 'status': 'NATIVE_ADMITTED_UNPUBLISHED',
            'workspace_version': 6, 'workspace_bytes': len(raw), 'workspace_sha256': workspace_sha,
            'linked_core_bytes': len(core), 'linked_core_sha256': core_sha,
            'product_manifest_sha256': product.manifest_sha256,
            'current_build': product.expected_build,
            'product_executable_sha256': sha256(product.executable).hexdigest(),
            'native_required_stages': list(STAGES), 'individual_stage_receipts_observed': False,
            'native_source_sha256': product.value['source_sha256'],
            'nominal_owner': {'selection_sha256': nominal.sha256,
                              'executable_sha256': sha256(nominal_bytes).hexdigest(),
                              'source_sha256': nominal.value['source_sha256']},
            'process': process, 'host_semantic_fallback': False,
            'machine_refinement_proved': False, 'whole_language_qualified': False,
        }
        native_diagnostics = installed_agent_inspection(diagnostics_manifest).import_diagnostics(core, core, 0)
        diagnostic = decode_data(native_diagnostics)
        if (type(diagnostic) is not dict
                or diagnostic.get('schema') != 'hepta.hia.agent.candidate-diagnostics.v1'
                or diagnostic.get('core_sha256') != core_sha):
            raise ValueError('native primitive diagnostics differ from the workspace-v6 result')
        diagnostic['input_sha256'] = workspace_sha
        diagnostic['typed_workspace_import'] = {
            'source_format': FORMAT, 'language_schema': WORKSPACE_SCHEMA,
            'native_lowering': receipt, 'python_adapter_sources': loaded,
            'proof_scope': 'admission of these exact source/Core bytes only',
            'machine_refinement_proved': False, 'proof_transfer_after_core_patch': False,
        }
        return core, wire(diagnostic)
    finally:
        active.check()
        helpers._check_scope_owner()
        if helpers._ACTIVE is not active or helpers._SCOPE_OWNER != scope_owner:
            raise ValueError('workspace-v6 import lost its original Worker scope')
        nominal.check()
        product.check()
        if (active.typed_program() is not product or active.nominal_program() is not nominal
                or _product_identity(product) != identity
                or importer._nominal != nominal_bytes or importer._diagnostics != diagnostics_manifest
                or not _current_importer(active, importer)):
            raise ValueError('workspace-v6 lost its exact Worker, product or nominal identity')
        if loaded_source_identity(__name__, PYTHON_OWNERS) != loaded:
            raise ValueError('workspace-v6 executing source changed')


from .hia_loaded_source import register_loaded_module as _register_loaded_source
_register_loaded_source(__name__)

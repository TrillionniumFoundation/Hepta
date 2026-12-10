"""Explicit typed-workspace import through the existing eleven Agent tools.

This module selects already pinned native owners and binds their immutable
input/output bytes. It never decodes the user's JSON, resolves a type or call,
rewrites a declaration, or substitutes a hosted successful result. Discovery
describes this finite profile; it does not qualify a package or a proof.
"""
from __future__ import annotations

from hashlib import sha256
import os

FORMAT = 'typed-workspace-json.v3'
WORKSPACE_SCHEMA = 'hepta.hia.core-workspace.v3'
MAX_BYTES = 8 << 20
HELPER_SELECTORS = (
    'HEPTA_HIA_TYPED_JSON_FACTS_MANIFEST',
    'HEPTA_HIA_TYPED_WORKSPACE_MANIFEST',
    'HEPTA_HIA_CORE_MODULE_GRAPH_MANIFEST',
    'HEPTA_HIA_TYPED_JSON_MATERIALIZER_MANIFEST',
    'HEPTA_HIA_TYPED_JSON_PROJECTOR_MANIFEST',
    'HEPTA_HIA_CORE_ADMISSION_MANIFEST',
)
PYTHON_OWNERS = (
    'hia_agent_typed_workspace.py', 'hia_agent_candidate_native.py',
    'hia_native_helpers.py', 'hia_agent_service.py',
    'hia_service_inspection_native.py', 'hia_service_discovery_native.py',
    'hia_core_module_graph_native.py',
    'hia_typed_workspace_native.py', 'hia_typed_workspace_json_native.py',
    'hia_core_admission_native.py', 'hia_json_preflight_native.py',
    'hia_nominal_program_native.py', 'hia_typed_json_facts_adapter.py',
    'hia_typed_json_materializer_adapter.py', 'hia_typed_json_projector_adapter.py',
    'hia_typed_workspace_worker_bundle.py',
    'hia_typed_current_worker_bundle.py', 'hia_worker_store_profile.py',
)


def language_catalog():
    """Bounded native discovery index; its three complete artifacts are required."""
    return {
        'schema': 'hepta.hia.agent.typed-workspace-language.v1',
        'language_schema': WORKSPACE_SCHEMA, 'source_format': FORMAT,
        'module_schema': 'hepta.hia.composite.v1',
        'required_resources': ['typed_workspace_guide', 'typed_workspace_examples',
                               'typed_workspace_capability'],
        'scope': 'DEVELOPMENT_IMPORT_ADMISSION_ONLY',
        'machine_refinement_proved': False,
        'production_activated': False, 'whole_language_qualified': False,
    }


def _current_importer(active, importer):
    from .hia_agent_inspection_native import SELECTOR

    return (getattr(active, 'native_candidate_import', None) is importer
            and active.selections.get(SELECTOR) == importer._diagnostics)


def capability(importer):
    """Report explicit selection, leaving full entry admission mandatory."""
    from . import hia_native_helpers as helpers
    from .hia_agent_candidate_native import NativeAgentCandidateImport
    from .hia_nominal_program_native import SELECTOR, PIN_SELECTOR
    from .hia_typed_workspace_worker_bundle import is_typed_worker_binding

    helpers._check_scope_owner()
    active = helpers._ACTIVE
    selected = bool(is_typed_worker_binding(active) and helpers._SCOPE_OWNER is not None
                    and type(importer) is NativeAgentCandidateImport)
    required = HELPER_SELECTORS
    if selected:
        active.check()
        selected = (_current_importer(active, importer)
                    and all(key in active.selections for key in required))
        selected = selected and SELECTOR not in os.environ and PIN_SELECTOR not in os.environ
    return {
        'schema': 'hepta.hia.agent.typed-workspace-capability.v1',
        'language_schema': WORKSPACE_SCHEMA, 'source_format': FORMAT,
        'selection': 'explicit_complete_bundle' if selected else 'unavailable_in_this_selection',
        'entry_admission_required': True,
        'required_native_helpers': list(HELPER_SELECTORS),
        'nominal_authority': 'explicit typed Worker profile, captured five groups and complete program',
        'user_selected_code_or_paths': False, 'host_semantic_fallback': False,
        'retained_candidate': 'primitive Core bytes; input and native lowering receipt remain in diagnostics',
        'proof_transfer_after_core_patch': False,
        'machine_refinement_proved': False, 'whole_language_qualified': False,
        'production_activated': False,
    }


def publish_resources(service):
    """Publish complete fixed files through ordinary retained artifact refs."""
    from .hia_agent_store import _agent_resource_path, wire

    for name, filename in (
        ('typed_workspace_guide', 'HIA_AGENT_TYPED_WORKSPACE_V3.md'),
        ('typed_workspace_examples', 'HIA_AGENT_TYPED_WORKSPACE_V3_EXAMPLES.json'),
    ):
        service.resources[name] = service.store.put(
            _agent_resource_path('docs/' + filename).read_bytes(), 'discovery')
    service.resources['typed_workspace_capability'] = service.store.put(
        wire(capability(service._native_candidate_import)), 'discovery')


def publish_selected_resources(service):
    """Extend only an administrator-selected typed Worker, leaving default ABI intact."""
    from . import hia_native_helpers as helpers
    from .hia_typed_workspace_worker_bundle import is_typed_worker_binding
    from .hia_typed_program_worker_bundle import is_typed_program_worker_binding

    helpers._check_scope_owner()
    active = helpers._ACTIVE
    if not is_typed_worker_binding(active):
        return False
    _scope(service._native_candidate_import)
    publish_resources(service)
    if is_typed_program_worker_binding(active):
        from .hia_agent_typed_program import publish_resources as publish_v6_resources
        publish_v6_resources(service)
    return True


def require_discovery_resources(service, language_schema):
    """Refuse unavailable typed discovery before publishing a language profile."""
    from .hia_agent_store import AgentRejected
    from .hia_agent_typed_program import WORKSPACE_SCHEMA as V6_SCHEMA, INDEX_RESOURCE

    required = (('typed_workspace_guide', 'typed_workspace_examples', 'typed_workspace_capability')
                if language_schema == WORKSPACE_SCHEMA else
                (INDEX_RESOURCE,) if language_schema == V6_SCHEMA else ())
    if any(name not in service.resources for name in required):
        raise AgentRejected('E_HIA_NATIVE_UNAVAILABLE',
                            'typed discovery requires its explicitly selected native Worker')


def _scope(importer):
    from . import hia_native_helpers as helpers
    from .hia_agent_candidate_native import NativeAgentCandidateImport
    from .hia_agent_store import AgentRejected
    from .hia_nominal_program_native import SELECTOR, PIN_SELECTOR
    from .hia_typed_workspace_worker_bundle import is_typed_worker_binding

    helpers._check_scope_owner()
    active, owner = helpers._ACTIVE, helpers._SCOPE_OWNER
    if not is_typed_worker_binding(active) or owner is None or type(importer) is not NativeAgentCandidateImport:
        raise AgentRejected('E_HIA_NATIVE_UNAVAILABLE', 'typed workspace import requires the explicit pinned native Worker bundle')
    active.check()
    if not all(key in active.selections for key in HELPER_SELECTORS):
        raise AgentRejected('E_HIA_NATIVE_UNAVAILABLE', 'typed workspace import requires all six native roles')
    # lower_nominal must select the same closed Worker authority. An ambient
    # complete-program override cannot replace the selected five-group owner.
    if SELECTOR in os.environ or PIN_SELECTOR in os.environ:
        raise AgentRejected('E_HIA_NATIVE_UNAVAILABLE', 'typed workspace import cannot override the pinned nominal Worker selection')
    if not _current_importer(active, importer):
        raise AgentRejected('E_HIA_NATIVE_UNAVAILABLE', 'typed workspace requires the current Worker importer and inspection selection')
    return active, owner


def admit_workspace(importer, raw):
    """Return canonical Core and its data-only provenance diagnostics."""
    from . import hia_native_helpers as helpers
    from .hia_agent_store import AgentRejected, decode_data, wire
    from .hia_agent_inspection_native import installed_agent_inspection
    from .hia_core_admission_native import installed_core_admission
    from .hia_core_module_graph_native import installed_module_graph
    from .hia_loaded_source import loaded_source_identity
    from .hia_typed_workspace_native import installed_typed_workspace
    from .hia_typed_workspace_json_native import (
        installed_typed_json_facts, installed_typed_json_materializer,
        installed_typed_json_projector, link_typed_json,
    )

    if type(raw) is not bytes or not 0 < len(raw) <= MAX_BYTES:
        raise AgentRejected('E_HIA_LIMIT', 'typed workspace requires immutable bytes within 8 MiB')
    active, owner = _scope(importer)
    loaded_before = loaded_source_identity(__name__, PYTHON_OWNERS)
    nominal_bytes = importer._nominal
    diagnostics_manifest = importer._diagnostics
    nominal = active.nominal_program()
    if nominal is None or nominal.executable != nominal_bytes:
        raise AgentRejected('E_HIA_NATIVE_UNAVAILABLE', 'typed workspace nominal program differs from the captured Worker importer')
    nominal_pin = sha256(nominal_bytes).hexdigest()
    # Detach the complete authority metadata before any executable stage.
    nominal_identity = wire({'selection_sha256': nominal.sha256,
                             'executable_sha256': nominal_pin,
                             'source_sha256': nominal.value['source_sha256']})
    try:
        selected = active.selections
        core, receipt = link_typed_json(
            raw,
            native_facts=installed_typed_json_facts(selected[HELPER_SELECTORS[0]]),
            native_types=installed_typed_workspace(selected[HELPER_SELECTORS[1]]),
            native_functions=installed_module_graph(selected[HELPER_SELECTORS[2]]),
            native_materializer=installed_typed_json_materializer(selected[HELPER_SELECTORS[3]]),
            native_projector=installed_typed_json_projector(selected[HELPER_SELECTORS[4]]),
            native_admission=installed_core_admission(selected[HELPER_SELECTORS[5]]),
            nominal_timeout_seconds=30, expected_workspace_version=3, native_nominal=nominal,
        )
        if type(core) is not bytes or not 0 < len(core) <= MAX_BYTES:
            raise ValueError('typed workspace result is not bounded immutable Core bytes')
        workspace_pin, core_pin = sha256(raw).hexdigest(), sha256(core).hexdigest()
        if (type(receipt) is not dict
                or receipt.get('schema') != 'hepta.hia.typed-json-link-development.v1'
                or receipt.get('status') != 'NATIVE_ADMITTED_UNPUBLISHED'
                or receipt.get('workspace_sha256') != workspace_pin
                or type(receipt.get('workspace_bytes')) is not int
                or receipt.get('workspace_bytes') != len(raw)
                or receipt.get('linked_core_sha256') != core_pin
                or type(receipt.get('linked_core_bytes')) is not int
                or receipt.get('linked_core_bytes') != len(core)
                or type(receipt.get('workspace_version')) is not int
                or receipt.get('workspace_version') != 3):
            raise ValueError('typed workspace receipt differs from exact input/output bytes')
        observed_nominal = receipt.get('nominal_owner')
        if type(observed_nominal) is not dict or wire({
            key: observed_nominal.get(key) for key in (
                'selection_sha256', 'executable_sha256', 'source_sha256')
        }) != nominal_identity:
            raise ValueError('typed workspace receipt used a different complete nominal authority')
        receipt_seal = wire(receipt)
        native_diagnostics = installed_agent_inspection(diagnostics_manifest).import_diagnostics(core, core, 0)
        diagnostic = decode_data(native_diagnostics)
        if (type(diagnostic) is not dict
                or diagnostic.get('schema') != 'hepta.hia.agent.candidate-diagnostics.v1'
                or diagnostic.get('core_sha256') != core_pin):
            raise ValueError('native primitive diagnostics differ from the typed candidate')
        # These are received metadata and hashes, not a decoded user program.
        diagnostic['input_sha256'] = workspace_pin
        diagnostic['typed_workspace_import'] = {
            'source_format': FORMAT, 'language_schema': WORKSPACE_SCHEMA,
            'native_lowering': decode_data(receipt_seal),
            'python_adapter_sources': loaded_before,
            'proof_scope': 'admission of these exact source/Core bytes only',
            'machine_refinement_proved': False,
            'proof_transfer_after_core_patch': False,
        }
        return core, wire(diagnostic)
    finally:
        # Finish selected-bundle callbacks before the final nominal and
        # executing-source sweep. No selection callback follows that sweep.
        active.check()
        helpers._check_scope_owner()
        if helpers._ACTIVE is not active or helpers._SCOPE_OWNER != owner:
            raise ValueError('typed workspace import lost its original Worker scope')
        nominal.check()
        if wire({'selection_sha256': nominal.sha256,
                 'executable_sha256': sha256(nominal.executable).hexdigest(),
                 'source_sha256': nominal.value['source_sha256']}) != nominal_identity:
            raise ValueError('typed workspace nominal authority metadata changed')
        if importer._nominal != nominal_bytes or importer._diagnostics != diagnostics_manifest:
            raise ValueError('typed workspace importer changed during admission')
        if not _current_importer(active, importer):
            raise ValueError('typed workspace lost its current Worker importer or inspection selection')
        if loaded_source_identity(__name__, PYTHON_OWNERS) != loaded_before:
            raise ValueError('typed workspace executing adapter source changed')


from .hia_loaded_source import register_loaded_module as _register_loaded_source
_register_loaded_source(__name__)

"""Opaque-byte orchestration for the experimental native typed JSON pipeline.

HIA decodes the complete JSON and emits both occurrence-preserving fact wires.
The existing HIA policies decide all identities/visibility/targets. HIA then
materializes a complete composite, the existing nominal owner checks it before
erasure, and HIA restricts primitive exports to the selected entry module.
Python only bounds immutable buffers, validates byte frames and keeps custody.
It never decodes, resolves or rewrites the user's JSON value graph.
"""
from __future__ import annotations

import ctypes
from hashlib import sha256
import struct

from .hia_core_admission_native import NativeCoreAdmission, SOURCE as CORE_SOURCE
from .hia_core_module_graph_native import NativeCoreModuleGraph, SOURCE as GRAPH_SOURCE
from .hia_json_preflight_native import NativeHiaJsonImage, _installed_json_image, _source_resource_path
from .hia_nominal_program_native import lower_nominal
from .hia_typed_workspace_native import NativeTypedWorkspace, SOURCE as TYPE_SOURCE

MAX_BYTES = 8 << 20
STATE_BYTES = 128 << 20
FACTS_OUTPUT_BYTES = (16 << 20) + 4096
TYPE_REPLY_BASE = 126 << 20
GRAPH_REPLY_BASE = 127 << 20
SELECTOR_LIMIT = 32 + 128 * 16 + 128 * 96
HEADER = struct.Struct('<8s7Q')
FACTS_SOURCE = _source_resource_path('examples/hia_bootstrap/core_typed_workspace_json.hepta')
MATERIAL_SOURCE = _source_resource_path('examples/hia_bootstrap/core_typed_workspace_materializer.hepta')
PROJECT_SOURCE = _source_resource_path('examples/hia_bootstrap/core_typed_workspace_projector.hepta')
FACTS_SCHEMA = 'hepta.hia.typed-workspace-json-facts-native.v1'
MATERIAL_SCHEMA = 'hepta.hia.typed-workspace-json-materializer-native.v1'
PROJECT_SCHEMA = 'hepta.hia.typed-workspace-json-projector-native.v1'


class TypedJsonRejected(ValueError):
    def __init__(self, stage, message, status=None):
        self.stage = stage
        self.status = status
        super().__init__('E_HIA_TYPED_JSON[' + stage + ']: ' + message)


def _wire(raw, stage):
    if type(raw) is not bytes or not 0 < len(raw) <= MAX_BYTES:
        raise TypedJsonRejected(stage, 'requires immutable raw bytes within 8 MiB')


def _frame(raw, magic, stage, first_limit, second_limit):
    if type(raw) is not bytes or len(raw) < HEADER.size:
        raise TypedJsonRejected(stage, 'native output omitted its complete frame')
    actual, first, second, *reserved = HEADER.unpack_from(raw)
    if (actual != magic or any(reserved) or not 0 < first <= first_limit
            or not 0 < second <= second_limit or len(raw) != HEADER.size + first + second):
        raise TypedJsonRejected(stage, 'native output frame is inconsistent')
    return raw[HEADER.size:HEADER.size + first], raw[HEADER.size + first:]


def _call(owner, raw, stage, output_bytes, tail=()):
    """Private per-call buffers; tail entries are complete native reply bytes."""
    _wire(raw, stage)
    source = ctypes.create_string_buffer(raw, len(raw))
    output = ctypes.create_string_buffer(output_bytes)
    state = ctypes.create_string_buffer(STATE_BYTES)
    for offset, value in tail:
        if type(value) is not bytes or not 0 <= offset <= STATE_BYTES or len(value) > STATE_BYTES - offset:
            raise TypedJsonRejected(stage, 'invalid private byte transport region')
        ctypes.memmove(ctypes.addressof(state) + offset, value, len(value))
    status = owner._entry(source, len(raw), output, output_bytes, state, STATE_BYTES)
    if not HEADER.size <= status <= output_bytes:
        raise TypedJsonRejected(stage, 'native stage refused or returned an invalid length', status)
    return output.raw[:status]


class NativeTypedJsonFacts(NativeHiaJsonImage):
    def capture(self, raw):
        value = _call(self, raw, 'framing', FACTS_OUTPUT_BYTES)
        return _frame(value, b'HIAJTF01', 'framing', MAX_BYTES, MAX_BYTES)


class NativeTypedJsonMaterializer(NativeHiaJsonImage):
    def materialize(self, raw, type_reply, function_reply):
        # These are bounded byte envelopes, not host interpretations of any
        # declaration, name, type identity, graph target or export decision.
        if (type(type_reply) is not bytes or not 80 <= len(type_reply) <= (1 << 20)
                or type(function_reply) is not bytes or not 64 <= len(function_reply) <= (1 << 20) - 16):
            raise TypedJsonRejected('materializer', 'native replies exceed private transport regions')
        value = _call(self, raw, 'materializer', FACTS_OUTPUT_BYTES,
                      ((TYPE_REPLY_BASE, type_reply), (GRAPH_REPLY_BASE, function_reply),
                       (STATE_BYTES - 16, struct.pack('<2Q', len(type_reply), len(function_reply)))))
        return _frame(value, b'HIAJTM01', 'materializer', MAX_BYTES, SELECTOR_LIMIT)


class NativeTypedJsonProjector(NativeHiaJsonImage):
    def project(self, raw, selector):
        if type(selector) is not bytes or not 32 <= len(selector) <= SELECTOR_LIMIT:
            raise TypedJsonRejected('exports', 'invalid private entry selector bytes')
        # Primitive JSON can be shorter than the 64-byte framed stages, but
        # every valid complete Core document is at least this size. Admission
        # of the exact result is performed by the mandatory next HIA owner.
        # The existing decoder temporarily uses this buffer for its at-most
        # 2^21 eight-byte duplicate-key slots. Final JSON is still capped at
        # 8 MiB by the HIA writer; this is private parser workspace reuse.
        value = _call(self, raw, 'exports', FACTS_OUTPUT_BYTES,
                      ((TYPE_REPLY_BASE, selector), (STATE_BYTES - 8, struct.pack('<Q', len(selector)))))
        if len(value) > MAX_BYTES:
            raise TypedJsonRejected('exports', 'projected JSON exceeds the original 8 MiB wire bound')
        return value


def installed_typed_json_facts(path):
    return _installed_json_image(path, FACTS_SOURCE, FACTS_SCHEMA, NativeTypedJsonFacts)


def installed_typed_json_materializer(path):
    return _installed_json_image(path, MATERIAL_SOURCE, MATERIAL_SCHEMA, NativeTypedJsonMaterializer)


def installed_typed_json_projector(path):
    return _installed_json_image(path, PROJECT_SOURCE, PROJECT_SCHEMA, NativeTypedJsonProjector)


def link_typed_json(raw, *, native_facts, native_types, native_functions,
                    native_materializer, native_projector, native_admission,
                    nominal_timeout_seconds=30, expected_workspace_version=None,
                    native_nominal=None):
    """Return fully native-admitted bytes without publication or host JSON IR.

This development API orchestrates six in-process HIA owners and the existing
complete nominal executable. It does not claim a copied single-ELF pipeline,
fresh-cold qualification, package installation or whole-language coverage.
"""
    _wire(raw, 'framing')
    if (expected_workspace_version is not None
            and (type(expected_workspace_version) is not int or expected_workspace_version not in (2, 3))):
        raise TypedJsonRejected('framing', 'expected typed workspace version must be exactly 2 or 3')
    roles = (
        ('framing', native_facts, NativeTypedJsonFacts, FACTS_SOURCE),
        ('types', native_types, NativeTypedWorkspace, TYPE_SOURCE),
        ('functions', native_functions, NativeCoreModuleGraph, GRAPH_SOURCE),
        ('materializer', native_materializer, NativeTypedJsonMaterializer, MATERIAL_SOURCE),
        ('exports', native_projector, NativeTypedJsonProjector, PROJECT_SOURCE),
        ('primitive', native_admission, NativeCoreAdmission, CORE_SOURCE),
    )
    if any(type(owner) is not expected_class for label, owner, expected_class, path in roles):
        raise TypedJsonRejected('owners', 'all six exact native owner classes are mandatory')
    from .hia_program_selfhost import _read
    read = _read
    saved = []
    # No native stage runs until every role has admitted its actual current
    # source. A non-None first-bind marker by itself is not source freshness.
    for label, owner, expected_class, path in roles:
        source = read(path, 4 << 20)
        expected = sha256(source.raw).hexdigest()
        if owner.admitted_source_sha256 != expected:
            raise TypedJsonRejected('owners', label + ' does not admit the current source bytes')
        saved.append((label, owner, source, expected, owner.image_sha256))
    saved = tuple(saved)
    stage = 'framing'
    observations = []
    try:
        typed_facts, function_facts = native_facts.capture(raw)
        workspace_version = {b'HIATYP02': 2, b'HIATYP03': 3}.get(typed_facts[:8])
        if expected_workspace_version is not None and workspace_version != expected_workspace_version:
            raise TypedJsonRejected('framing', 'native typed facts differ from the explicitly requested workspace version')
        observations.append({'stage': 'framing', 'typed_bytes': len(typed_facts),
                             'typed_sha256': sha256(typed_facts).hexdigest(),
                             'function_bytes': len(function_facts),
                             'function_sha256': sha256(function_facts).hexdigest()})
        stage = 'types'
        type_reply = native_types.run(typed_facts)
        observations.append({'stage': stage, 'bytes': len(type_reply), 'sha256': sha256(type_reply).hexdigest()})
        stage = 'functions'
        function_reply = native_functions.run(function_facts)
        observations.append({'stage': stage, 'bytes': len(function_reply), 'sha256': sha256(function_reply).hexdigest()})
        stage = 'materializer'
        composite, selector = native_materializer.materialize(raw, type_reply, function_reply)
        observations.append({'stage': stage, 'bytes': len(composite), 'sha256': sha256(composite).hexdigest(),
                             'selector_bytes': len(selector), 'selector_sha256': sha256(selector).hexdigest()})
        stage = 'nominal'
        nominal_options = {} if native_nominal is None else {'native_program': native_nominal}
        original, lowered, profile, nominal_receipt = lower_nominal(
            composite, timeout_seconds=nominal_timeout_seconds, **nominal_options)
        if profile != 1 or original != composite:
            raise TypedJsonRejected(stage, 'complete nominal owner did not bind the exact canonical composite bytes')
        observations.append({'stage': stage, 'bytes': len(lowered), 'sha256': sha256(lowered).hexdigest()})
        stage = 'exports'
        core = native_projector.project(lowered, selector)
        observations.append({'stage': stage, 'bytes': len(core), 'sha256': sha256(core).hexdigest()})
        stage = 'primitive'
        native_admission.admit(core)
        observations.append({'stage': stage, 'status': 'NATIVE_ADMITTED'})
        receipt = {
            'schema': 'hepta.hia.typed-json-link-development.v1',
            'status': 'NATIVE_ADMITTED_UNPUBLISHED',
            'workspace_version': workspace_version,
            'workspace_bytes': len(raw), 'workspace_sha256': sha256(raw).hexdigest(),
            'linked_core_bytes': len(core), 'linked_core_sha256': sha256(core).hexdigest(),
            'stages': observations, 'nominal_owner': nominal_receipt,
            'native_owner_source_bindings': {
                label: {'source_path': str(source.path), 'source_bytes': len(source.raw),
                        'source_sha256': expected, 'admitted_source_sha256': expected,
                        'image_sha256': image, 'source_physical': list(source.identity)}
                for label, owner, source, expected, image in saved},
            'source_binding_scope': 'SIX_OWNER_SOURCES_OPENED_AND_TERMINALLY_REREAD; NOMINAL_OWN_CUSTODY',
            'raw_json_decoded_by_hia': True,
            'facts_captured_by_hia': True,
            'materialization_and_entry_exports_by_hia': True,
            'native_type_identity_checked_before_erasure': True,
            'host_json_value_graph': False,
            'host_type_or_function_resolver': False,
            'host_nominal_or_primitive_fallback': False,
            'host_byte_orchestration': True,
            'single_native_executable_pipeline': False,
            'whole_host_code_or_environment_freshness_proved': False,
            'fresh_cold_qualified': False, 'production_activated': False,
        }
        return core, receipt
    except Exception as error:
        # Preserve the original refusal class/message (including exact nominal
        # call/return diagnostics), adding only a mechanical stage capture.
        error.typed_json_capture = {'failed_stage': stage, 'completed_stages': tuple(observations),
                                    'workspace_sha256': sha256(raw).hexdigest()}
        raise
    finally:
        # The initial admission failure path executes no native stages. After
        # all six admissions succeeded, this no-callback sweep is mandatory on
        # success and refusal and includes complete source bytes/physical ID.
        for label, owner, source, expected, image in saved:
            if (owner.admitted_source_sha256 != expected or owner.image_sha256 != image
                    or read(source.path, 4 << 20) != source):
                raise TypedJsonRejected('owners', label + ' native source changed during typed JSON linking')


from .hia_loaded_source import register_loaded_module as _register_loaded_source
_register_loaded_source(__name__)

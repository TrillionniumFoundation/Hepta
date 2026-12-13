"""Separate opaque-byte entry for the experimental v7 record/enum workspace.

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
from .hia_typed_workspace_native import ERRORS as ORIGINAL_TYPE_ERRORS

MAX_BYTES = 8 << 20
STATE_BYTES = 128 << 20
FACTS_OUTPUT_BYTES = (16 << 20) + 4096
TYPE_REPLY_BASE = 126 << 20
GRAPH_REPLY_BASE = 127 << 20
SELECTOR_LIMIT = 32 + 128 * 16 + 128 * 96
HEADER = struct.Struct('<8s7Q')
TYPE_SOURCE = _source_resource_path('examples/hia_bootstrap/core_enum_workspace.hepta')
TYPE_SCHEMA = 'hepta.hia.enum-workspace-native.v1'
FACTS_SOURCE = _source_resource_path('examples/hia_bootstrap/core_enum_workspace_json.hepta')
MATERIAL_SOURCE = _source_resource_path('examples/hia_bootstrap/core_enum_workspace_materializer.hepta')
FACTS_SCHEMA = 'hepta.hia.enum-workspace-json-facts-native.v1'
MATERIAL_SCHEMA = 'hepta.hia.enum-workspace-json-materializer-native.v1'
# Export projection is unchanged and explicitly reuses the original v6 owner.
from .hia_chain_workspace_json_native import (
    PROJECT_SOURCE, PROJECT_SCHEMA, NativeTypedJsonProjector,
    installed_typed_json_projector,
)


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


class NativeEnumWorkspace(NativeHiaJsonImage):
    """Bounded transport to the distinct v7 HIA type policy."""
    def run(self, wire):
        if type(wire) is not bytes or not 128 <= len(wire) <= MAX_BYTES:
            raise TypedJsonRejected('types', 'outside native typed fact byte profile')
        _, nm, nt, ni, nx, nr, nf, ne, nd, nfield, *_ = struct.unpack_from('<16Q', wire)
        if (not 1 <= nm <= 1024 or nt > 128 or ni > 4096 or nx > 128 or nr > 65536
                or not 1 <= nf <= 128 or ne > 128 or nd > 4096 or nfield > 2048):
            raise TypedJsonRejected('types', 'invalid native typed allocation counts')
        size = 80 + 8 * (nm + nt + ni + nr + ne)
        scratch = size + 8 * (nt + nf + nm + nd)
        source = ctypes.create_string_buffer(wire, len(wire))
        output = ctypes.create_string_buffer(size)
        state = ctypes.create_string_buffer(scratch)
        status = self._entry(source, len(wire), output, size, state, scratch)
        errors = dict(ORIGINAL_TYPE_ERRORS)
        errors.update({
            0xffffffea: 'only non-generic record and enum declarations are supported',
            0xffffffe8: 'recursive by-value record or enum declarations',
            0xffffffe7: 'expanded nominal layout or depth exceeds existing limits',
            0xffffffe6: 'exported nominal payload exposes a private declaration',
        })
        if status in errors:
            raise TypedJsonRejected('types', errors[status], status)
        if status != size:
            raise TypedJsonRejected('types', 'invalid native typed result length', status)
        return output.raw


def installed_enum_types(path):
    return _installed_json_image(path, TYPE_SOURCE, TYPE_SCHEMA, NativeEnumWorkspace)


def installed_typed_json_facts(path):
    return _installed_json_image(path, FACTS_SOURCE, FACTS_SCHEMA, NativeTypedJsonFacts)


def installed_typed_json_materializer(path):
    return _installed_json_image(path, MATERIAL_SOURCE, MATERIAL_SCHEMA, NativeTypedJsonMaterializer)


def link_enum_workspace_json(raw, *, native_facts, native_types, native_functions,
                    native_materializer, native_projector, native_admission,
                    nominal_timeout_seconds=30):
    """Return fully native-admitted bytes without publication or host JSON IR.

This development API orchestrates six in-process HIA owners and the existing
complete nominal executable. It does not claim a copied single-ELF pipeline,
fresh-cold qualification, package installation or whole-language coverage.
"""
    _wire(raw, 'framing')
    roles = (
        ('framing', native_facts, NativeTypedJsonFacts, FACTS_SOURCE),
        ('types', native_types, NativeEnumWorkspace, TYPE_SOURCE),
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
        original, lowered, profile, nominal_receipt = lower_nominal(composite, timeout_seconds=nominal_timeout_seconds)
        if profile != 4 or original != composite:
            raise TypedJsonRejected(stage, 'complete nominal owner did not bind the exact canonical composite bytes')
        observations.append({'stage': stage, 'bytes': len(lowered), 'sha256': sha256(lowered).hexdigest()})
        stage = 'exports'
        core = native_projector.project(lowered, selector)
        observations.append({'stage': stage, 'bytes': len(core), 'sha256': sha256(core).hexdigest()})
        stage = 'primitive'
        native_admission.admit(core)
        observations.append({'stage': stage, 'status': 'NATIVE_ADMITTED'})
        receipt = {
            'schema': 'hepta.hia.enum-workspace-link-development.v1',
            'status': 'NATIVE_ADMITTED_UNPUBLISHED',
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
            'nominal_profile': 4,
            'parameter_field_origins_checked_by_native_nominal_owner': True,
            'chain_ownership_and_head_loans_checked_by_existing_native_owner': True,
            'enum_identity_and_payload_rules_checked_by_native_nominal_owner': True,
            'workspace_schema': 'hepta.hia.core-workspace.v7',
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

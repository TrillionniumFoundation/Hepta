"""Mechanical transport for the experimental v2 typed Core workspace.

The new HIA image resolves type names, aliases, visibility and the combined
module dependency graph. The existing HIA module graph resolves functions.
Complete native nominal admission checks identities before layout erasure;
complete native primitive admission checks the final entry-only export list.
This module supplies no reference type resolver or semantic fallback.
"""
from __future__ import annotations

import copy
import ctypes
from dataclasses import dataclass
from hashlib import sha256
import struct

from .hia_core_admission_native import NativeCoreAdmission, SOURCE as CORE_SOURCE
from .hia_core_module_graph_native import NativeCoreModuleGraph, SOURCE as GRAPH_SOURCE
from .hia_json_preflight_native import (
    NativeHiaJsonImage, _installed_json_image, _source_resource_path,
)
from .hia_nominal_program_native import lower_nominal
from .hia_program_tools import bounded_json_wire, decode_json


WORKSPACE_SCHEMA = 'hepta.hia.core-workspace.v2'
SCHEMA = 'hepta.hia.typed-workspace-native.v1'
SOURCE = _source_resource_path('examples/hia_bootstrap/core_typed_workspace.hepta')
MAX_BYTES = 8 << 20
MAGIC = int.from_bytes(b'HIATYP02', 'little')
RESULT = int.from_bytes(b'HIATYR02', 'little')
GRAPH_MAGIC = int.from_bytes(b'HIAMOD01', 'little')
GRAPH_RESULT = int.from_bytes(b'HIAMOR01', 'little')
NONE = (1 << 64) - 1
SCALARS = ('u8', 'u16', 'u32', 'u64', 'usize', 'i8', 'i16', 'i32',
           'i64', 'isize', 'bool', 'unit')
ERRORS = {
    0xffffffff: 'invalid normalized typed facts or identifiers',
    0xfffffffe: 'insufficient result or workspace buffers',
    0xfffffffd: 'duplicate module',
    0xfffffffc: 'duplicate local type declaration',
    0xfffffffb: 'type declaration shadows a primitive type',
    0xfffffffa: 'duplicate record field',
    0xfffffff9: 'record fields must be scalar in this version',
    0xfffffff8: 'type alias collides with a local type, scalar or prior alias',
    0xfffffff7: 'imported module not found',
    0xfffffff6: 'imported type declaration not found',
    0xfffffff5: 'imported type is private',
    0xfffffff4: 'exported local type declaration not found',
    0xfffffff3: 'duplicate exported type',
    0xfffffff2: 'unresolved type reference',
    0xfffffff1: 'combined type/function module dependency cycle',
    0xfffffff0: 'entry module not found',
    0xffffffef: 'exported local function not found',
    0xffffffee: 'duplicate exported function',
    0xffffffed: 'entry export is outside the existing native scalar ABI',
    0xffffffec: 'flattened signature exceeds existing scalar slot limits',
    0xffffffeb: 'duplicate local function',
    0xffffffea: 'only record declarations are supported in this version',
    0xffffffe9: 'exported function signature exposes a private nominal declaration',
    0xffffffe8: 'recursive by-value record declarations',
    0xffffffe7: 'expanded record layout or depth exceeds existing nominal limits',
    0xffffffe6: 'exported record field exposes a private nominal declaration',
}


class TypedWorkspaceRejected(ValueError):
    pass


def _reject(message):
    raise TypedWorkspaceRejected('E_HIA_TYPED_WORKSPACE: ' + message)


def _keys(value, fields):
    if type(value) is not dict or set(value) != set(fields):
        _reject('invalid typed workspace framing')


def _list(value, limit, label):
    if type(value) is not list or len(value) > limit:
        _reject(label + ' is outside the transport inventory bound')
    return value


class _Strings:
    def __init__(self):
        self.bytes = bytearray()

    def add(self, value):
        # No spelling validation, interning or name equality occurs here.
        # HIA receives every original occurrence and owns those decisions.
        if type(value) is not str:
            _reject('names and non-generic type references must be strings')
        try:
            raw = value.encode('utf-8')
        except UnicodeError as error:
            raise TypedWorkspaceRejected('invalid name Unicode') from error
        if len(self.bytes) + len(raw) > MAX_BYTES:
            _reject('name bytes exceed 8 MiB')
        offset = len(self.bytes)
        self.bytes.extend(raw)
        return offset, len(raw)


@dataclass(frozen=True)
class _Capture:
    source: bytes
    document: dict
    type_wire: bytes
    graph_wire: bytes
    definitions: tuple
    declaration_paths: tuple
    reference_paths: tuple
    callsites: tuple


def _pack(header, groups, strings):
    size = 8 * len(header) + sum(len(rows) * width * 8 for rows, width in groups) + len(strings)
    if size > MAX_BYTES:
        _reject('normalized facts exceed 8 MiB')
    wire = bytearray(struct.pack('<' + str(len(header)) + 'Q', *header))
    for rows, width in groups:
        for row in rows:
            wire.extend(struct.pack('<' + str(width) + 'Q', *row))
    wire.extend(strings)
    if len(wire) != size:
        raise RuntimeError('typed workspace transport size mismatch')
    return bytes(wire)


def _capture(value):
    if type(value) in (str, bytes) and len(value) > MAX_BYTES:
        _reject('workspace exceeds 8 MiB')
    raw = value.encode() if type(value) is str else value if type(value) is bytes else bounded_json_wire(value, MAX_BYTES)
    if len(raw) > MAX_BYTES:
        _reject('workspace exceeds 8 MiB')
    doc = decode_json(raw)
    _keys(doc, ('schema', 'entry', 'modules'))
    if doc['schema'] != WORKSPACE_SCHEMA:
        _reject('explicit core-workspace.v2 schema required; v1 is unchanged')
    modules = _list(doc['modules'], 1024, 'modules')
    if not modules:
        _reject('workspace needs a module')

    strings, graph_strings = _Strings(), _Strings()
    entry, graph_entry = strings.add(doc['entry']), graph_strings.add(doc['entry'])
    module_rows, type_rows, type_imports, type_exports = [], [], [], []
    refs, function_rows, exports, dependencies, fields = [], [], [], [], []
    graph_modules, graph_functions, graph_imports, calls, graph_exports = [], [], [], [], []
    definitions, declaration_paths, reference_paths, callsites = [], [], [], []

    def reference(mi, value, path):
        index = len(refs)
        if index >= 65536:
            _reject('type references exceed the transport bound')
        refs.append((mi, *strings.add(value)))
        reference_paths.append(path)
        return index

    # The field references occupy a contiguous prefix, covering even unused
    # declarations. The native owner checks this correspondence independently.
    for mi, module in enumerate(modules):
        _keys(module, ('core', 'imports', 'exports', 'type_imports', 'type_exports'))
        core = module['core']
        _keys(core, ('schema', 'module', 'types', 'functions'))
        if core['schema'] != 'hepta.hia.composite.v1':
            _reject('this typed version requires composite.v1 records')
        module_rows.append(strings.add(core['module']))
        _list(core['functions'], 128, 'functions')
        for ti, item in enumerate(_list(core['types'], 128, 'type declarations')):
            _keys(item, ('name', 'params', 'kind', 'fields'))
            if type(item['params']) is not list or item['params']:
                _reject('generic declaration framing is outside this typed version')
            inventory = _list(item['fields'], 16, 'record fields')
            index = len(type_rows)
            if index >= 128:
                _reject('type declarations exceed the transport bound')
            start = len(fields)
            type_rows.append((mi, *strings.add(item['name']), *strings.add(item['kind']), start, len(inventory)))
            declaration_paths.append(('modules', mi, 'core', 'types', ti))
            for fi, field in enumerate(inventory):
                _keys(field, ('name', 'type'))
                path = ('modules', mi, 'core', 'types', ti, 'fields', fi, 'type')
                fields.append((index, *strings.add(field['name']), reference(mi, field['type'], path)))
        for item in _list(module['type_imports'], 4096, 'type imports'):
            _keys(item, ('alias', 'module', 'symbol'))
            type_imports.append((mi, *strings.add(item['alias']), *strings.add(item['module']), *strings.add(item['symbol'])))
        for symbol in _list(module['type_exports'], 128, 'type exports'):
            type_exports.append((mi, *strings.add(symbol)))

    for mi, module in enumerate(modules):
        core = module['core']
        graph_modules.append((*graph_strings.add(core['module']), len(definitions), len(core['functions'])))
        for local_index, fn in enumerate(core['functions']):
            if type(fn) is not dict or type(fn.get('name')) is not str:
                _reject('invalid function framing')
            fi = len(definitions)
            definitions.append(fn)
            graph_functions.append((mi, *graph_strings.add(fn['name']), 0))
            root = ('modules', mi, 'core', 'functions', local_index)
            params = _list(fn.get('params'), 16, 'function parameters')
            returns = _list(fn.get('returns'), 6, 'function results')
            start = len(refs)
            for pi, param in enumerate(params):
                _keys(param, ('name', 'type'))
                reference(mi, param['type'], (*root, 'params', pi, 'type'))
            result_start = len(refs)
            for ri, result in enumerate(returns):
                reference(mi, result, (*root, 'returns', ri))
            function_rows.append((mi, *strings.add(fn['name']), start, len(params), result_start, len(returns)))
            # Only grammatical type positions are transported. Unknown fields,
            # opcodes and malformed attributes remain for complete native
            # nominal/primitive admission; they never grant a hidden binding.
            for bi, block in enumerate(_list(fn.get('blocks'), 1536, 'function blocks')):
                if type(block) is not dict:
                    _reject('invalid block framing')
                for pi, param in enumerate(_list(block.get('params'), 16, 'block parameters')):
                    _keys(param, ('name', 'type'))
                    reference(mi, param['type'], (*root, 'blocks', bi, 'params', pi, 'type'))
                for oi, operation in enumerate(_list(block.get('ops'), 8192, 'block instructions')):
                    if type(operation) is not dict:
                        _reject('invalid instruction framing')
                    for ri, result in enumerate(_list(operation.get('out'), 16, 'instruction results')):
                        _keys(result, ('name', 'type'))
                        reference(mi, result['type'], (*root, 'blocks', bi, 'ops', oi, 'out', ri, 'type'))
                    if operation.get('op') == 'call':
                        attrs = operation.get('attrs')
                        if type(attrs) is not dict:
                            _reject('invalid call framing')
                        calls.append((fi, *graph_strings.add(attrs.get('function'))))
                        callsites.append((fi, bi, oi))
        for item in _list(module['imports'], 4096, 'function imports'):
            _keys(item, ('alias', 'module', 'symbol'))
            graph_imports.append((mi, *graph_strings.add(item['alias']), *graph_strings.add(item['module']),
                                  *graph_strings.add(item['symbol'])))
            dependencies.append((mi, *strings.add(item['module'])))
        for symbol in _list(module['exports'], 128, 'function exports'):
            exports.append((mi, *strings.add(symbol)))
            graph_exports.append((mi, *graph_strings.add(symbol)))

    counts = (len(module_rows), len(type_rows), len(type_imports), len(type_exports), len(refs),
              len(function_rows), len(exports), len(dependencies), len(fields))
    if (not 1 <= counts[5] <= 128 or counts[2] > 4096 or counts[3] > 128
            or counts[6] > 128 or counts[7] > 4096 or counts[8] > 2048 or len(calls) > 16384):
        _reject('workspace exceeds unchanged scalar compiler or transport bounds')
    typed = _pack((MAGIC, *counts, len(strings.bytes), *entry, 0, 0, 0),
                  ((module_rows, 2), (type_rows, 7), (type_imports, 7), (type_exports, 3),
                   (refs, 3), (function_rows, 7), (exports, 3), (dependencies, 3), (fields, 4)), strings.bytes)
    graph = _pack((GRAPH_MAGIC, len(graph_modules), len(graph_functions), len(graph_imports),
                   len(calls), len(graph_exports), len(graph_strings.bytes), *graph_entry, 0),
                  ((graph_modules, 4), (graph_functions, 4), (graph_imports, 7), (calls, 3),
                   (graph_exports, 3)), graph_strings.bytes)
    return _Capture(raw, doc, typed, graph, tuple(definitions), tuple(declaration_paths),
                    tuple(reference_paths), tuple(callsites))


def encode_typed_workspace(document):
    """Return immutable facts only; this grants no acceptance or type identity."""
    captured = _capture(document)
    return captured.type_wire, captured.graph_wire


class NativeTypedWorkspace(NativeHiaJsonImage):
    def run(self, wire):
        if type(wire) is not bytes or not 128 <= len(wire) <= MAX_BYTES:
            _reject('outside native typed fact byte profile')
        _, nm, nt, ni, nx, nr, nf, ne, nd, nfield, *_ = struct.unpack_from('<16Q', wire)
        if (not 1 <= nm <= 1024 or nt > 128 or ni > 4096 or nx > 128 or nr > 65536
                or not 1 <= nf <= 128 or ne > 128 or nd > 4096 or nfield > 2048):
            _reject('invalid native typed allocation counts')
        size = 80 + 8 * (nm + nt + ni + nr + ne)
        scratch = size + 8 * (nt + nf + nm + nd)
        source = ctypes.create_string_buffer(wire, len(wire))
        output = ctypes.create_string_buffer(size)
        state = ctypes.create_string_buffer(scratch)
        status = self._entry(source, len(wire), output, size, state, scratch)
        if status in ERRORS:
            _reject(ERRORS[status])
        if status != size:
            _reject('invalid native typed result length')
        return output.raw


def installed_typed_workspace(path):
    return _installed_json_image(path, SOURCE, SCHEMA, NativeTypedWorkspace)


def _words(raw, offset, count):
    return struct.unpack_from('<' + str(count) + 'Q', raw, offset) if count else ()


def _type_result(wire, result):
    _, nm, nt, ni, nx, nr, nf, ne, *_ = struct.unpack_from('<16Q', wire)
    size = 80 + 8 * (nm + nt + ni + nr + ne)
    if type(result) is not bytes or len(result) != size:
        _reject('invalid typed result bytes')
    magic, rm, rt, ri, rx, rr, rf, re, entry, reserved = struct.unpack_from('<10Q', result)
    if (magic, rm, rt, ri, rx, rr, rf, re, reserved) != (RESULT, nm, nt, ni, nx, nr, nf, ne, 0) or entry >= nm:
        _reject('invalid typed result header')
    at, arrays = 80, []
    for count in (nm, nt, ni, nr, ne):
        arrays.append(_words(result, at, count));at += count * 8
    order, declarations, imports, refs, public = arrays
    if (sorted(order) != list(range(nm)) or declarations != tuple(range(4096, 4096 + nt))
            or any(not 4096 <= item < 4096 + nt for item in imports)
            or any(not (1 <= item <= len(SCALARS) or 4096 <= item < 4096 + nt) for item in refs)
            or any(item != NONE and item >= nf for item in public)):
        _reject('invalid typed result indexes')
    return entry, order, declarations, imports, refs, public


def _graph_result(wire, result):
    _, nm, nf, ni, nc, nx, *_ = struct.unpack_from('<10Q', wire)
    if type(result) is not bytes or len(result) != 64 + 8 * (nm + ni + nc + nx):
        _reject('invalid module graph result bytes')
    magic, rm, rf, ri, rc, rx, entry, reserved = struct.unpack_from('<8Q', result)
    if (magic, rm, rf, ri, rc, rx, reserved) != (GRAPH_RESULT, nm, nf, ni, nc, nx, 0) or entry >= nm:
        _reject('invalid module graph result header')
    order = _words(result, 64, nm)
    targets = _words(result, 64 + nm * 8, ni + nc)
    public = _words(result, 64 + 8 * (nm + ni + nc), nx)
    if (sorted(order) != list(range(nm)) or any(item >= nf for item in targets)
            or any(item != NONE and item >= nf for item in public)):
        _reject('invalid module graph result indexes')
    return entry, targets[ni:], public


def _at(document, path):
    value = document
    for component in path:
        value = value[component]
    return value


def _set(document, path, value):
    _at(document, path[:-1])[path[-1]] = value


def link_typed_workspace(document, *, native_types, native_graph, native_admission, nominal_timeout_seconds=30):
    """Return native-admitted primitive bytes; emit/publish no machine code.

    All three in-process owners and the selected complete nominal process are
    mandatory. This API has no unselected, hosted or reference semantic path.
    """
    if (type(native_types) is not NativeTypedWorkspace or type(native_graph) is not NativeCoreModuleGraph
            or type(native_admission) is not NativeCoreAdmission):
        _reject('all three exact native owner classes must be supplied')
    # Use the existing descriptor-based no-symlink/no-FIFO source reader. An
    # arbitrary non-None admission marker is not the current source identity.
    from .hia_program_selfhost import _read
    read = _read
    saved = []
    for label, owner, path in (('types', native_types, SOURCE), ('functions', native_graph, GRAPH_SOURCE),
                               ('primitive', native_admission, CORE_SOURCE)):
        source = read(path, 4 << 20)
        expected = sha256(source.raw).hexdigest()
        if owner.admitted_source_sha256 != expected:
            _reject(label + ' native owner does not admit the current source bytes')
        saved.append((label, owner, source, expected, owner.image_sha256))
    saved = tuple(saved)
    try:
        core, receipt = _link_bound_document(document, native_types=native_types, native_graph=native_graph,
                                             native_admission=native_admission,
                                             nominal_timeout_seconds=nominal_timeout_seconds)
        receipt['native_owner_source_bindings'] = {
            label: {'source_path': str(source.path), 'source_bytes': len(source.raw),
                    'source_sha256': expected, 'admitted_source_sha256': expected,
                    'image_sha256': image, 'source_physical': list(source.identity)}
            for label, owner, source, expected, image in saved}
        receipt['source_binding_scope'] = 'THREE_OWNER_SOURCES_OPENED_AND_TERMINALLY_REREAD; NOMINAL_OWNER_OWN_SELECTION_CUSTODY'
        receipt['whole_host_code_or_environment_freshness_proved'] = False
        return core, receipt
    finally:
        # No native-owner or caller callback follows this terminal source pass.
        # Source bytes and physical identity must both match the local captures.
        for label, owner, source, expected, image in saved:
            if (owner.admitted_source_sha256 != expected or owner.image_sha256 != image
                    or read(source.path, 4 << 20) != source):
                _reject(label + ' native owner source changed during typed linking')


def _link_bound_document(document, *, native_types, native_graph, native_admission, nominal_timeout_seconds):
    captured = _capture(document)
    type_reply = native_types.run(captured.type_wire)
    entry, order, declarations, imports, refs, public_targets = _type_result(captured.type_wire, type_reply)
    graph_reply = native_graph.run(captured.graph_wire)
    graph_entry, call_targets, graph_public = _graph_result(captured.graph_wire, graph_reply)
    if graph_entry != entry or graph_public != public_targets:
        _reject('native type and function export selections disagree')

    linked_document = copy.deepcopy(captured.document)
    for path, identity in zip(captured.reference_paths, refs, strict=True):
        _set(linked_document, path, SCALARS[identity - 1] if identity < 4096 else 't' + str(identity - 4096))
    for path, identity in zip(captured.declaration_paths, declarations, strict=True):
        _at(linked_document, path)['name'] = 't' + str(identity - 4096)

    public_indexes = [index for index in public_targets if index != NONE]
    public_names = {index: captured.definitions[index]['name'] for index in public_indexes}
    # Capture-avoiding copy, exactly as in the original v1 materializer. HIA
    # has already selected every target by its original bytes; this does not
    # resolve a function name or compare nominal types.
    used_names, function_names = set(public_names.values()), []
    for index in range(len(captured.definitions)):
        if index in public_names:
            function_names.append(public_names[index]);continue
        suffix = index
        while 'f' + str(suffix) in used_names:
            suffix += 1
        name = 'f' + str(suffix)
        used_names.add(name);function_names.append(name)
    functions = [fn for module in linked_document['modules'] for fn in module['core']['functions']]
    types = [item for module in linked_document['modules'] for item in module['core']['types']]
    for index, fn in enumerate(functions):
        fn['name'] = function_names[index]
    for (fi, bi, oi), target in zip(captured.callsites, call_targets, strict=True):
        functions[fi]['blocks'][bi]['ops'][oi]['attrs']['function'] = function_names[target]
    composite = {'schema': 'hepta.hia.composite.v1', 'module': 'typed_workspace',
                 'types': types, 'functions': functions}
    composite_wire = bounded_json_wire(composite, MAX_BYTES)

    # This is the existing complete HIA nominal owner, not the Python
    # elaborator. In particular equal-layout distinct declarations must be
    # refused here before their identities disappear from primitive Core.
    original, lowered, profile, nominal_receipt = lower_nominal(composite_wire, timeout_seconds=nominal_timeout_seconds)
    if profile != 1 or decode_json(original) != composite:
        _reject('nominal owner did not bind this complete composite input')
    core = decode_json(lowered)
    _keys(core, ('schema', 'module', 'functions', 'exports'))
    if core['schema'] != 'hepta.hia.program.v6' or core['module'] != 'typed_workspace':
        _reject('nominal owner returned an unexpected primitive profile')
    # Existing nominal lowering exports all scalar functions. The workspace
    # visibility decision is stricter: only the native-selected entry exports
    # survive. Re-admit the exact resulting Core after this mechanical change.
    public = [function_names[index] for index in public_indexes]
    core['exports'] = public
    core_wire = bounded_json_wire(core, MAX_BYTES)
    native_admission.admit(core_wire)
    receipt = {
        'schema': 'hepta.hia.typed-workspace-link.v1',
        'status': 'NATIVE_ADMITTED_UNPUBLISHED',
        'workspace_sha256': sha256(captured.source).hexdigest(),
        'typed_facts_sha256': sha256(captured.type_wire).hexdigest(),
        'function_facts_sha256': sha256(captured.graph_wire).hexdigest(),
        'typed_result_sha256': sha256(type_reply).hexdigest(),
        'function_result_sha256': sha256(graph_reply).hexdigest(),
        'materialized_composite_sha256': sha256(composite_wire).hexdigest(),
        'native_composite_canonical_sha256': sha256(original).hexdigest(),
        'lowered_core_before_export_restriction_sha256': sha256(lowered).hexdigest(),
        'linked_core_sha256': sha256(core_wire).hexdigest(),
        'type_owner_image_sha256': native_types.image_sha256,
        'function_owner_image_sha256': native_graph.image_sha256,
        'primitive_owner_image_sha256': native_admission.image_sha256,
        'nominal_owner': nominal_receipt,
        'entry_module_index': entry, 'module_order': list(order),
        'declaration_ids': list(declarations), 'type_import_ids': list(imports),
        'public_export_names': public,
        'native_type_identity_checked_before_erasure': True,
        'original_external_export_names_preserved': True,
        'host_json_fact_transport_and_materialization': True,
        'reference_type_or_function_resolver_fallback': False,
        'reference_nominal_or_primitive_checker_fallback': False,
        'whole_native_workspace_qualified': False,
        'fresh_cold_qualified': False, 'production_activated': False,
    }
    return core_wire, receipt


from .hia_loaded_source import register_loaded_module as _register_loaded_source
_register_loaded_source(__name__)

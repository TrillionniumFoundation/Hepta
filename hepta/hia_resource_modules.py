"""Build an explicit typed resource workspace through the shared HIA kernel.

The native graph resolves real modules; complete private Core is verified before
selection. HIA owns JSON/assembly framing, object admission and instructions,
origin/CFG checks and linking. Python retains admission and file custody. This
API executes no target and grants no storage rights. The external two-pointer
adapter must independently own each region and establish its complete bounds,
read-only/exclusive authority and disjointness. Old profiles remain unchanged.
"""
from __future__ import annotations
import copy
from hashlib import sha256
import os
import re
from pathlib import Path

from .hia_borrowed_modules import _link_borrowed_internal_core
from .hia_program_tools import bounded_json_wire, decode_json
from .hia_native_helpers import native_helpers_scope_active
from .hia_scalar_module_object_native import ModuleImageSelection
from .hia_scalar_modules import (
    _check_module_images, _declared_effect_mask, _publish_scalar_module_payload,
    _write_scalar_module_build_record,
)
from .hia_resource_module_native import (
    BUILD_PROFILE, PROFILE, INPUT_SCHEMA, MEMORY_AUTHORITY, ResourceModuleImageSelection,
    packet_assembly, public_entry_symbol, unpack_linked,
)

SCALAR_TYPES = frozenset(('u64', 'usize', 'u8', 'bool'))
PARAMETER_TYPES = frozenset(('u64', 'readbuf', 'mutbuf'))
BLOCK_TYPES = SCALAR_TYPES | frozenset(('readbuf', 'mutbuf'))
KERNEL_POLICY = 'borrowed-u64-original-cfg-origin-checks.v1'
OPERATIONS = frozenset((
    'const', 'call', 'int.cast', 'buffer.len', 'buffer.load', 'buffer.store',
    'int.shl.checked', 'int.shr.checked',
    'int.add.wrap', 'int.sub.wrap', 'int.mul.wrap',
    'bit.and', 'bit.or', 'bit.xor',
    'compare.eq', 'compare.ne', 'compare.lt', 'compare.le', 'compare.gt', 'compare.ge',
    'bool.and', 'bool.or', 'bool.not', 'select',
))


def _require_resource_authority(value):
    if type(value) is not str or value != MEMORY_AUTHORITY:
        raise ValueError('resource module requires explicit owned-disjoint-resource-slots.v1 intent')


def _resource_profile_source(checked):
    """Apply a closed capability policy after whole Core admission.

    This does not reimplement graph reachability, SSA, effects or resource-origin
    analysis. Core has already admitted the full program; the native object
    independently applies the retained original parser/CFG/origin machinery.
    Intraprocedural loops are allowed. Module/local call cycles remain rejected
    by the graph and native check_calls, respectively.
    """
    document = checked.as_dict()
    if document['schema'] != 'hepta.hia.program.v8' or 'exports' in document:
        raise ValueError('resource modules require verified private Core without scalar exports')
    for fn in document['functions']:
        if (len(fn['params']) > 16
                or any(param['type'] not in PARAMETER_TYPES for param in fn['params'])
                or fn['returns'] != ['u64'] or 'return_loans' in fn
                or _declared_effect_mask(fn['effects']) & ~14):
            raise ValueError('outside complete borrowed parameter/u64 result/no-allocation policy')
        if (not 1 <= len(fn['blocks']) <= 256
                or any(len(block['params']) > 16
                       or any(param['type'] not in BLOCK_TYPES for param in block['params'])
                       for block in fn['blocks'])):
            raise ValueError('resource block types or unchanged per-function capacities differ')
        for block in fn['blocks']:
            for op in block['ops']:
                if op['op'] not in OPERATIONS:
                    raise ValueError('operation outside the explicit resource kernel policy')
                if op['op'] == 'buffer.store':
                    if op['out'] != []:
                        raise ValueError('buffer store cannot manufacture a result')
                elif len(op['out']) != 1 or op['out'][0]['type'] not in SCALAR_TYPES:
                    raise ValueError('resource identities may only flow through actual parameter slots')
            if block['term']['op'] not in ('ret', 'jump', 'branch', 'trap'):
                raise ValueError('terminator outside retained resource CFG policy')
    return document


def _resource_frame_inputs(raw, checked, graph_receipt):
    original = decode_json(raw)
    linked = _resource_profile_source(checked)
    rows, functions = graph_receipt['function_names'], linked['functions']
    if len(rows) != len(functions) or not 1 <= len(original['modules']) <= 64:
        raise ValueError('outside original module object capacity')
    by_linked = {fn['name']: index for index, fn in enumerate(functions)}
    if len(by_linked) != len(functions):
        raise ValueError('native graph resolved duplicate functions')
    for row, fn in zip(rows, functions, strict=True):
        if row['linked_name'] != fn['name']:
            raise ValueError('native graph receipt and admitted Core differ')
    frames = []
    entry_index = graph_receipt['entry_module_index']
    for mi, module in enumerate(original['modules']):
        indexes = [index for index, row in enumerate(rows) if row['module_index'] == mi]
        if not indexes:
            raise ValueError('resource module requires a real local body')
        selected = [copy.deepcopy(functions[index]) for index in indexes]
        imports, targets = [], set()
        for fn in selected:
            for operation in (op for block in fn['blocks'] for op in block['ops']):
                if operation['op'] != 'call':
                    continue
                target = by_linked[operation['attrs']['function']]
                if rows[target]['module_index'] == mi or target in targets:
                    continue
                targets.add(target)
                target_fn, target_row = functions[target], rows[target]
                imports.append({
                    'alias': target_fn['name'],
                    'module': original['modules'][target_row['module_index']]['core']['module'],
                    'symbol': target_row['source_name'],
                    'params': [param['type'] for param in target_fn['params']],
                    'returns': list(target_fn['returns']), 'effects': list(target_fn['effects']),
                })
        if len(indexes) + len(imports) > 128:
            raise ValueError('module bodies plus typed declarations exceed 128 records')
        names = {rows[index]['source_name']: rows[index]['linked_name'] for index in indexes}
        exports = [{'local': names[name], 'symbol': name} for name in module['exports']]
        core = {'schema': linked['schema'], 'module': module['core']['module'], 'functions': selected}
        if mi == entry_index:
            # This is an unadmitted per-module assembly representation. Its
            # export directive belongs only to the new resource object profile,
            # never to the verified internal Core or old public scalar ABI.
            core['exports'] = list(graph_receipt['logical_entry_export_names'])
        wire = bounded_json_wire({
            'schema': INPUT_SCHEMA, 'imports': imports, 'exports': exports, 'core': core,
        }, 8 << 20)
        frames.append({
            'module_index': mi, 'module': core['module'], 'imports': imports, 'exports': exports,
            'packet_json': wire, 'output_profile': 'elf' if 'exports' in core else 'flat',
        })
    return linked, frames


def _pack_resource_frames(inputs, selections, installed_scope=None):
    frames = []
    for row in inputs:
        _check_resource_module_images(selections, installed_scope)
        packet = selections[3].native.pack_module(
            row['packet_json'], output_profile=row['output_profile'])
        _check_resource_module_images(selections, installed_scope)
        frames.append({
            'module_index': row['module_index'], 'module': row['module'],
            'imports': row['imports'], 'exports': row['exports'],
            'source': packet_assembly(packet), 'packet': packet,
            'packet_json': row['packet_json'],
        })
    return frames


def _resource_frames(raw, checked, graph_receipt, selections):
    linked, inputs = _resource_frame_inputs(raw, checked, graph_receipt)
    return linked, _pack_resource_frames(inputs, selections)



def _resource_entry(linked, graph_receipt, logical_entry):
    entry_module = graph_receipt['entry_module_index']
    rows = [row for row in graph_receipt['function_names']
            if row['module_index'] == entry_module and row['source_name'] == logical_entry]
    if len(rows) != 1:
        raise ValueError('resource entry must name one exported function in the original entry module')
    entry = rows[0]['linked_name']
    entry_fn = next((fn for fn in linked['functions'] if fn['name'] == entry), None)
    if entry not in graph_receipt['logical_entry_export_names'] or entry_fn is None:
        raise ValueError('resource entry is not an actual admitted logical export')
    parameter_types = tuple(param['type'] for param in entry_fn['params'])
    effect_mask = _declared_effect_mask(entry_fn['effects'])
    entry_symbol = public_entry_symbol(entry, parameter_types, effect_mask)
    return entry, parameter_types, effect_mask, entry_symbol


def _resource_build_record(raw, checked, graph_receipt, identities, source_snapshot,
                           retained, entry, logical_entry, entry_symbol, abi,
                           image, payload, descriptor, frames, objects):
    return {
        'schema': 'hepta.hia.resource-module-build.v1', 'profile': BUILD_PROFILE,
        'module_object_profile': PROFILE,
        'kernel_policy': KERNEL_POLICY,
        'status': 'NATIVE_RESOURCE_MODULES_LINKED_UNEXECUTED',
        'workspace_sha256': sha256(raw).hexdigest(), 'core_sha256': checked.sha256,
        'native_graph_receipt': graph_receipt, 'native_images': identities,
        'core_scope': 'complete-internal-resource-core-without-scalar-exports',
        'logical_entry_export_names': list(graph_receipt['logical_entry_export_names']),
        'compiler_sha256': identities[0]['compiler_sha256'],
        'source_manifest': source_snapshot, 'modules': retained,
        'entry': entry, 'logical_entry_source_name': logical_entry,
        'entry_symbol': entry_symbol.decode('ascii'),
        'entry_abi': abi,
        'executable_sha256': sha256(image).hexdigest(),
        'linked_payload': {'path': 'linked.resource.bin', 'bytes': len(payload),
                           'sha256': sha256(payload).hexdigest()},
        'entry_descriptor': {'path': 'entry-abi.bin', 'bytes': len(descriptor),
                             'sha256': sha256(descriptor).hexdigest()},
        'native_entries': {'graph': 1, 'module_frontend': len(frames),
                           'module_object': len(objects), 'resource_linker': 1},
        'host_JSON_Core_admission_module_slicing_and_filesystem_custody': True,
        'host_assembly_or_packet_rendering': False,
        'host_instruction_or_relocation_emission': False,
        'frontend_grants_semantic_admission': False,
        'resource_pointer_ownership_established': False,
        'memory_authority_requested': MEMORY_AUTHORITY,
        'memory_authority_established_by_build': False,
        'mutation_semantics': 'ordered-byte-stores-prefix-visible-on-trap',
        'os_entry_is_borrowed_C_ABI': False, 'os_entry_action': 'trap',
        'target_executed': False, 'all_input_refinement_proved': False,
        'intraprocedural_backedges_admitted': True,
        'call_recursion_admitted': False, 'allocation_or_returned_loan_admitted': False,
        'general_Core_or_selfhost_compiler_closed': False,
        'ordinary_SysV_ELF_object_compatibility': False,
        'default_MCP_or_compiler_activated': False,
    }


_INSTALLED_RESOURCE_PROFILE = 'hepta.hia.agent.resource-workspace-elf.v1'
_INSTALLED_RESOURCE_SOURCE_SCOPE = 'installed-worker-and-four-resource-module-owners.v1'


def _current_installed_resource_scope():
    """Resolve the issued fixed composition; callers cannot supply custody objects."""
    from .hia_native_helpers import require_resource_workspace_composition
    from .hia_resource_workspace_producer import selected_resource_workspace_producer
    composition = require_resource_workspace_composition()
    producer = selected_resource_workspace_producer()
    if (producer is None or producer.composition is not composition
            or producer.profile != _INSTALLED_RESOURCE_PROFILE
            or composition.profile != _INSTALLED_RESOURCE_PROFILE):
        raise ValueError('resource installed build requires its selected current worker composition')
    producer.check_selection()
    composition.check()
    selections = composition.selections
    if (type(selections) is not tuple or len(selections) != 4
            or type(selections[0]) is not ModuleImageSelection
            or any(type(selected) is not ResourceModuleImageSelection for selected in selections[1:])):
        raise ValueError('resource installed build requires exactly four fixed module selections')
    identities = tuple(dict(selected.identity) for selected in selections)
    if (tuple(identity['role'] for identity in identities) != (
                'graph', 'resource-object', 'resource-linker', 'resource-module-frontend')
            or type(composition.compiler_sha256) is not str
            or re.fullmatch('[0-9a-f]{64}', composition.compiler_sha256) is None
            or any(identity['compiler_sha256'] != composition.compiler_sha256
                   for identity in identities)):
        raise ValueError('resource installed roles or compiler identity differ')
    return composition, producer


def _capture_installed_resource_scope():
    from .hia_agent_contract import installation_manifest
    composition, producer = _current_installed_resource_scope()
    installation = installation_manifest()
    if (type(installation) is not dict
            or set(installation) != {'worker_sha256', 'backend_sha256', 'catalog_sha256'}
            or any(type(value) is not str or re.fullmatch('[0-9a-f]{64}', value) is None
                   for value in installation.values())):
        raise ValueError('the actual installed worker/catalog/backend identity is required')
    if producer.backend_identity(installation['worker_sha256']) != installation['backend_sha256']:
        raise ValueError('installed backend does not select the current resource producer')
    after_composition, after_producer = _current_installed_resource_scope()
    if after_composition is not composition or after_producer is not producer:
        raise ValueError('resource composition changed while capturing its installed source identity')
    binding = {
        'schema': 'hepta.hia.resource-workspace-installed-source.v1',
        'source_scope': _INSTALLED_RESOURCE_SOURCE_SCOPE,
        'producer_profile': _INSTALLED_RESOURCE_PROFILE,
        'module_object_profile': PROFILE, 'build_profile': BUILD_PROFILE,
        'kernel_policy': KERNEL_POLICY,
        'target_triple': 'x86_64-unknown-linux-gnu', 'object_format': 'elf',
        'memory_authority_required': MEMORY_AUTHORITY,
        'installation': dict(installation),
        'native_images': [dict(selected.identity) for selected in composition.selections],
        'compiler_sha256': composition.compiler_sha256,
    }
    return composition, producer, binding


def _check_resource_module_images(selections, installed_scope=None):
    if installed_scope is not None:
        captured_composition, captured_producer, captured_binding = installed_scope
        composition, producer, current_binding = _capture_installed_resource_scope()
        if (composition is not captured_composition or producer is not captured_producer
                or current_binding != captured_binding
                or len(selections) != 4
                or any(a is not b for a, b in zip(selections, composition.selections, strict=True))
                or [dict(selected.identity) for selected in selections]
                    != captured_binding['native_images']
                or composition.compiler_sha256 != captured_binding['compiler_sha256']):
            raise ValueError('resource installed composition identity changed')
    _check_module_images(selections)


def _check_installed_resource_source(installed_scope):
    composition, _producer, _binding = installed_scope
    _check_resource_module_images(composition.selections, installed_scope)


def _prepare_installed_resource_workspace(raw, entry, installed_scope, *,
                                          expected_canonical_core=None):
    if type(raw) is not bytes or not 0 < len(raw) <= 8 << 20:
        raise ValueError('resource workspace requires retained raw bytes within 8 MiB')
    if type(entry) is not str or not entry:
        raise ValueError('resource workspace requires its explicit logical entry')
    selections = installed_scope[0].selections
    _check_resource_module_images(selections, installed_scope)
    checked, graph_receipt = _link_borrowed_internal_core(raw, native=selections[0].native)
    _check_resource_module_images(selections, installed_scope)
    if expected_canonical_core is not None and checked.canonical_bytes != expected_canonical_core:
        raise ValueError('resource fresh canonical Core differs from its retained admission')
    linked = _resource_profile_source(checked)
    entry_values = _resource_entry(linked, graph_receipt, entry)
    # Pure preparation uses the same verified functions, signatures and limits.
    # It calls no frontend, object, linker, target or reference interpreter.
    _linked, inputs = _resource_frame_inputs(raw, checked, graph_receipt)
    return checked, graph_receipt, inputs, entry_values


def admit_installed_resource_workspace(raw: bytes, *, entry: str):
    """Admit the full private Core under the selected four-owner installation."""
    installed_scope = _capture_installed_resource_scope()
    checked, graph_receipt, _inputs, _entry_values = _prepare_installed_resource_workspace(
        raw, entry, installed_scope)
    _check_installed_resource_source(installed_scope)
    return checked, graph_receipt, installed_scope[2]


def build_installed_resource_workspace(raw: bytes, destination, *, entry: str,
                                       expected_canonical_core: bytes):
    """Build an unexecuted ELF using only the issued installed composition.

    The canonical Core is compared before any frontend/object/linker entry.
    Memory authority here is an ABI requirement, never an ownership grant.
    The separate source-tree API retains its current_sources contract unchanged.
    """
    if type(raw) is not bytes or type(expected_canonical_core) is not bytes or not expected_canonical_core:
        raise ValueError('resource installed build requires retained workspace and canonical Core bytes')
    output = Path(destination)
    if (not output.is_absolute() or output.exists() or output.is_symlink()
            or output.parent.resolve(strict=True) != output.parent):
        raise ValueError('a new absolute output under an existing real parent is required')
    installed_scope = _capture_installed_resource_scope()
    selections = installed_scope[0].selections
    identities = tuple(dict(selected.identity) for selected in selections)
    checked, graph_receipt, inputs, entry_values = _prepare_installed_resource_workspace(
        raw, entry, installed_scope, expected_canonical_core=expected_canonical_core)
    logical_entry = entry
    entry, parameter_types, effect_mask, entry_symbol = entry_values
    frames = _pack_resource_frames(inputs, selections, installed_scope)
    objects = []
    for row in frames:
        _check_resource_module_images(selections, installed_scope)
        objects.append(selections[1].native.emit_module(row['packet']))
    objects = tuple(objects)
    _check_resource_module_images(selections, installed_scope)
    payload = selections[2].native.link(
        objects, entry_symbol, parameter_types=parameter_types, effect_mask=effect_mask)
    _check_resource_module_images(selections, installed_scope)
    image, descriptor, abi = unpack_linked(
        payload, objects, entry_symbol, parameter_types, effect_mask)
    if abi['object_index'] != graph_receipt['entry_module_index']:
        raise ValueError('native entry belongs to a different admitted module')
    _check_installed_resource_source(installed_scope)
    retained, image_path = _publish_scalar_module_payload(
        output, raw, checked, graph_receipt, frames, objects, image)
    for name, value in (('linked.resource.bin', payload), ('entry-abi.bin', descriptor)):
        with (output / name).open('xb') as stream:
            stream.write(value)
    record = _resource_build_record(
        raw, checked, graph_receipt, identities, None, retained,
        entry, logical_entry, entry_symbol, abi, image, payload, descriptor, frames, objects)
    del record['source_manifest']
    record.update(
        schema='hepta.hia.resource-module-installed-build.v1',
        producer_profile=_INSTALLED_RESOURCE_PROFILE,
        installed_binding=installed_scope[2],
        ordinary_mcp_producer_selected=True,
    )
    _check_installed_resource_source(installed_scope)
    _write_scalar_module_build_record(output, record)
    _check_installed_resource_source(installed_scope)
    return image_path


def build_resource_workspace(document, destination, *, entry, memory_authority,
                             graph_manifest, graph_manifest_sha256,
                             object_manifest, object_manifest_sha256,
                             linker_manifest, linker_manifest_sha256,
                             frontend_manifest, frontend_manifest_sha256):
    """Build a logical source export with complete types; execute no produced target."""
    _require_resource_authority(memory_authority)
    if (any(key.startswith('HEPTA_HIA_') and key.endswith('_MANIFEST') for key in os.environ)
            or native_helpers_scope_active()):
        raise ValueError('resource module cannot mix any ambient native selection or scope')
    output = Path(destination)
    if (not output.is_absolute() or output.exists() or output.is_symlink()
            or output.parent.resolve(strict=True) != output.parent):
        raise ValueError('a new absolute output under a real existing parent is required')
    from tools.build_hia_json_preflight import current_sources
    source_snapshot = current_sources()
    selections = (
        ModuleImageSelection('graph', graph_manifest, graph_manifest_sha256),
        ResourceModuleImageSelection('resource-object', object_manifest, object_manifest_sha256),
        ResourceModuleImageSelection('resource-linker', linker_manifest, linker_manifest_sha256),
        ResourceModuleImageSelection('resource-module-frontend', frontend_manifest, frontend_manifest_sha256),
    )
    identities = tuple(dict(selected.identity) for selected in selections)
    if len({item['compiler_sha256'] for item in identities}) != 1:
        raise ValueError('all resource module owners require the same exact compiler SHA256')
    raw = bounded_json_wire(document, 8 << 20) if type(document) is not bytes else document
    if not raw or len(raw) > 8 << 20:
        raise ValueError('workspace exceeds original 8 MiB input')
    _check_module_images(selections)
    checked, graph_receipt = _link_borrowed_internal_core(raw, native=selections[0].native)
    linked = _resource_profile_source(checked)
    logical_entry = entry
    entry, parameter_types, effect_mask, entry_symbol = _resource_entry(
        linked, graph_receipt, logical_entry)
    # This call repeats only the closed capability projection of the same VerifiedProgram;
    # it does not repeat graph or whole-Core admission and never fabricates a body.
    _linked, frames = _resource_frames(raw, checked, graph_receipt, selections)
    objects = []
    for row in frames:
        _check_module_images(selections)
        objects.append(selections[1].native.emit_module(row['packet']))
    objects = tuple(objects)
    _check_module_images(selections)
    payload = selections[2].native.link(objects, entry_symbol,
                                         parameter_types=parameter_types, effect_mask=effect_mask)
    image, descriptor, abi = unpack_linked(payload, objects, entry_symbol,
                                          parameter_types, effect_mask)
    if abi['object_index'] != graph_receipt['entry_module_index']:
        raise ValueError('native entry belongs to a different admitted module')
    if current_sources() != source_snapshot:
        raise ValueError('resource build source authority changed')
    _check_module_images(selections)
    retained, image_path = _publish_scalar_module_payload(
        output, raw, checked, graph_receipt, frames, objects, image)
    for name, value in (('linked.resource.bin', payload), ('entry-abi.bin', descriptor)):
        with (output / name).open('xb') as stream:
            stream.write(value)
    record = _resource_build_record(
        raw, checked, graph_receipt, identities, source_snapshot, retained,
        entry, logical_entry, entry_symbol, abi, image, payload, descriptor, frames, objects)
    _check_module_images(selections)
    if current_sources() != source_snapshot:
        raise ValueError('source authority changed during resource publication')
    _write_scalar_module_build_record(output, record)
    _check_module_images(selections)
    if current_sources() != source_snapshot:
        raise ValueError('source authority changed after resource publication')
    return image_path

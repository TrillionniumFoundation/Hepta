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
from pathlib import Path

from .hia_borrowed_modules import _link_borrowed_internal_core
from .hia_program_tools import bounded_json_wire, decode_json
from .hia_native_helpers import native_helpers_scope_active
from .hia_scalar_module_object_native import ModuleImageSelection
from .hia_scalar_modules import (
    _check_module_images, _declared_effect_mask, _publish_scalar_module_payload,
    _write_scalar_module_build_record,
)
from .hia_resource_module_native_v2 import (
    BUILD_PROFILE, PROFILE, INPUT_SCHEMA, MEMORY_AUTHORITY, ResourceModuleImageSelection,
    packet_assembly, public_entry_symbol, unpack_linked,
)

SCALAR_TYPES = frozenset(('u64', 'usize', 'u32', 'u8', 'bool'))
PARAMETER_TYPES = frozenset(('u64', 'bool', 'readbuf', 'mutbuf'))
BLOCK_TYPES = SCALAR_TYPES | frozenset(('readbuf', 'mutbuf'))
KERNEL_POLICY = 'resource-u32-u64-original-cfg-tail.v2'
OPERATIONS = frozenset((
    'const', 'call', 'int.cast', 'buffer.len', 'buffer.load', 'buffer.store', 'buffer.fill_range',
    'int.shl.checked', 'int.shr.checked',
    'int.add.wrap', 'int.sub.wrap', 'int.mul.wrap',
    'bit.and', 'bit.or', 'bit.xor',
    'compare.eq', 'compare.ne', 'compare.lt', 'compare.le', 'compare.gt', 'compare.ge',
    'bool.and', 'bool.or', 'bool.not', 'select',
))


def _require_resource_authority(value):
    if type(value) is not str or value != MEMORY_AUTHORITY:
        raise ValueError('resource module requires explicit owned-disjoint-resource-slots.v2 intent')


def _resource_profile_document(document):
    """Apply only the retained closed policy, without admitting Core.

    This private helper grants no verified object, image or execution authority.
    Its caller must perform complete Core admission before using its data.
    """
    if document['schema'] != 'hepta.hia.program.v8' or 'exports' in document:
        raise ValueError('resource modules require verified private Core without scalar exports')
    for fn in document['functions']:
        if (len(fn['params']) > 16
                or any(param['type'] not in PARAMETER_TYPES for param in fn['params'])
                or fn['returns'] not in (['u64'], ['u32']) or 'return_loans' in fn
                or _declared_effect_mask(fn['effects']) & ~14):
            raise ValueError('outside complete internal parameter/u64-u32 result/no-allocation policy')
        if (not 1 <= len(fn['blocks']) <= 256
                or any(len(block['params']) > 16
                       or any(param['type'] not in BLOCK_TYPES for param in block['params'])
                       for block in fn['blocks'])):
            raise ValueError('resource block types or unchanged per-function capacities differ')
        for block in fn['blocks']:
            for index, op in enumerate(block['ops']):
                if op['op'] not in OPERATIONS:
                    raise ValueError('operation outside the explicit resource kernel policy')
                if op['op'] in ('buffer.store', 'buffer.fill_range'):
                    if op['out'] != []:
                        raise ValueError('buffer write cannot manufacture a result')
                elif len(op['out']) != 1 or op['out'][0]['type'] not in SCALAR_TYPES:
                    raise ValueError('resource identities may only flow through actual parameter slots')
                if op['op'] == 'call' and op['attrs']['function'] == fn['name']:
                    if (index != len(block['ops']) - 1 or len(op['out']) != 1
                            or block['term'] != {'op': 'ret', 'values': [op['out'][0]['name']]}):
                        raise ValueError('direct self call requires immediate return of its exact SSA result')
            if block['term']['op'] not in ('ret', 'jump', 'branch', 'trap'):
                raise ValueError('terminator outside retained resource CFG policy')
    return document


def _resource_profile_source(checked):
    """Apply a closed capability policy after whole Core admission.

    This does not reimplement graph reachability, SSA, effects or resource-origin
    analysis. Core has already admitted the full program; the native object
    independently applies the retained original parser/CFG/origin machinery.
    Intraprocedural loops and the exact direct-self-tail shape are allowed.
    Non-self cycles remain rejected by the graph/native call checks. This
    host policy does not replace native SSA/origin/type/tail enforcement.
    """
    return _resource_profile_document(checked.as_dict())

def _resource_frames(raw, checked, graph_receipt, selections):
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
        _check_module_images(selections)
        packet = selections[3].native.pack_module(
            wire, output_profile='elf' if 'exports' in core else 'flat')
        _check_module_images(selections)
        frames.append({
            'module_index': mi, 'module': core['module'], 'imports': imports, 'exports': exports,
            'source': packet_assembly(packet), 'packet': packet, 'packet_json': wire,
        })
    return linked, frames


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
    required_v2_sources = {
        'hepta/hia_resource_module_native_v2.py', 'hepta/hia_resource_modules_v2.py',
        'tools/generate_hia_resource_module_object_v2.py',
        'tools/generate_hia_resource_module_frontend_v2.py',
        'tools/generate_hia_resource_module_linker_v2.py',
        'examples/hia_bootstrap/resource_module_object_v2.hepta',
        'examples/hia_bootstrap/resource_module_frontend_v2.hepta',
        'examples/hia_bootstrap/resource_module_linker_v2.hepta',
    }
    if not required_v2_sources <= source_snapshot.keys():
        raise ValueError('resource v2 sources require intentional source-authority registration')
    selections = (
        ModuleImageSelection('graph', graph_manifest, graph_manifest_sha256),
        ResourceModuleImageSelection('resource-object-v2', object_manifest, object_manifest_sha256),
        ResourceModuleImageSelection('resource-linker-v2', linker_manifest, linker_manifest_sha256),
        ResourceModuleImageSelection('resource-module-frontend-v2', frontend_manifest, frontend_manifest_sha256),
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
    return_type = entry_fn['returns'][0]
    entry_symbol = public_entry_symbol(entry, parameter_types, return_type, effect_mask)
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
                                         parameter_types=parameter_types, return_type=return_type,
                                         effect_mask=effect_mask)
    image, descriptor, abi = unpack_linked(payload, objects, entry_symbol,
                                          parameter_types, return_type, effect_mask)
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
    record = {
        'schema': 'hepta.hia.resource-module-build.v2', 'profile': BUILD_PROFILE,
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
        'memory_authority_requested': memory_authority,
        'memory_authority_established_by_build': False,
        'mutation_semantics': 'ordered-byte-stores-prefix-visible-on-trap',
        'os_entry_is_borrowed_C_ABI': False, 'os_entry_action': 'trap',
        'target_executed': False, 'all_input_refinement_proved': False,
        'intraprocedural_backedges_admitted': True,
        'general_call_recursion_admitted': False,
        'checked_direct_self_tail_source_shape_admitted': True,
        'native_recursive_stack_growth_admitted': False,
        'allocation_or_returned_loan_admitted': False,
        'general_Core_or_selfhost_compiler_closed': False,
        'ordinary_SysV_ELF_object_compatibility': False,
        'default_MCP_or_compiler_activated': False,
    }
    _check_module_images(selections)
    if current_sources() != source_snapshot:
        raise ValueError('source authority changed during resource publication')
    _write_scalar_module_build_record(output, record)
    _check_module_images(selections)
    if current_sources() != source_snapshot:
        raise ValueError('source authority changed after resource publication')
    return image_path

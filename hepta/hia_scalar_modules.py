"""Finite source-tree HIA module objects and existing HIA ELF linker.

HIA owns name/dependency resolution, each actual module's scalar type checking,
instruction bytes, signature-coded internal names, ELF objects and linking.
Python retains JSON/Core admission, mechanical framing and file publication.
No fabricated import definitions, host call stubs, ordinary MCP or execution API.
"""
from __future__ import annotations
import copy
from hashlib import sha256
import json
import os
from pathlib import Path
import struct

from .hia_agent_assembly import _render_assembly_document
from .hia_core_module_graph_native import link_workspace
from .hia_program_tools import bounded_json_wire, decode_json
from .hia_scalar_module_object_native import (
    LIMIT, MAGIC, PROFILE, ModuleImageSelection,
)

TYPE_CODES = {'u64': 1, 'usize': 2, 'u32': 3, 'u8': 4, 'bool': 5, 'u16': 10}
OPS = frozenset(('const', 'int.add.wrap', 'int.sub.wrap', 'int.mul.wrap',
                 'bit.and', 'bit.or', 'bit.xor', 'call'))


def _name_bytes(value):
    if type(value) is not str:
        raise ValueError('module identities must be strings')
    try:
        raw = value.encode('ascii')
    except UnicodeError as exc:
        raise ValueError('module identities must be ASCII') from exc
    if not 1 <= len(raw) <= 128:
        raise ValueError('module identities exceed the existing name bound')
    return raw


def module_packet(module, imports, exports, source):
    """Marshal complete declarations; native HIA checks every field and body."""
    module_raw = _name_bytes(module)
    if (type(imports) is not list or len(imports) > 127
            or type(exports) is not list or len(exports) > 128
            or type(source) is not bytes or not 0 < len(source) <= LIMIT):
        raise ValueError('outside finite typed module framing')
    data = bytearray(struct.pack('<8Q', MAGIC, 1, len(module_raw),
                                 len(imports), len(exports), len(source), 0, 0))
    data.extend(module_raw)
    for item in imports:
        if type(item) is not dict or set(item) != {'alias', 'module', 'symbol', 'params', 'returns'}:
            raise ValueError('invalid exact typed import fields')
        alias, target, symbol = (_name_bytes(item[k]) for k in ('alias', 'module', 'symbol'))
        params, returns = item['params'], item['returns']
        if (type(params) is not list or len(params) > 16 or type(returns) is not list
                or len(returns) != 1 or any(type(t) is not str or t not in TYPE_CODES for t in params + returns)):
            raise ValueError('only a complete finite scalar import signature is supported')
        codes = [TYPE_CODES[t] for t in params]
        data.extend(struct.pack('<21Q', len(alias), len(target), len(symbol),
                                len(codes), TYPE_CODES[returns[0]], *codes, *([0] * (16 - len(codes)))))
        data.extend(alias + target + symbol)
    for item in exports:
        if type(item) is not dict or set(item) != {'local', 'symbol'}:
            raise ValueError('invalid exact typed export fields')
        local, symbol = _name_bytes(item['local']), _name_bytes(item['symbol'])
        data.extend(struct.pack('<2Q', len(local), len(symbol)))
        data.extend(local + symbol)
    data.extend(source)
    if len(data) > LIMIT:
        raise OverflowError('module frame exceeds unchanged 1 MiB source capacity')
    return bytes(data)


def _finite_source(checked):
    document = checked.as_dict()
    if document['schema'] != 'hepta.hia.program.v8':
        raise ValueError('typed module v1 requires actual primitive Core v8')
    for fn in document['functions']:
        if (fn['effects'] != [] or 'return_loans' in fn or len(fn['params']) > 16
                or len(fn['returns']) != 1 or fn['returns'][0] not in TYPE_CODES
                or any(p['type'] not in TYPE_CODES for p in fn['params'])
                or len(fn['blocks']) != 1):
            raise ValueError('typed module v1 requires pure one-block scalar functions')
        block = fn['blocks'][0]
        if block['term']['op'] != 'ret' or any(op['op'] not in OPS for op in block['ops']):
            raise ValueError('unsupported typed module instruction or control flow')
        for op in block['ops']:
            if (len(op['out']) != 1 or op['out'][0]['type'] not in TYPE_CODES
                    or (op['op'] == 'call' and op['attrs']['function'] == fn['name'])):
                raise ValueError('typed module v1 rejects resources, multiple results and recursion')
    return document


def _frames(raw, checked, graph_receipt):
    """Copy already resolved definitions; never perform fallback name policy."""
    original = decode_json(raw)
    linked = _finite_source(checked)
    rows = graph_receipt['function_names']
    functions = linked['functions']
    if len(rows) != len(functions) or len(original['modules']) > 64:
        raise ValueError('outside existing linker object capacity')
    # The unique linked names were chosen by the native graph's result through
    # its original materializer. These lookups only copy that admitted mapping.
    by_linked = {fn['name']: i for i, fn in enumerate(functions)}
    if len(by_linked) != len(functions):
        raise ValueError('resolved function identity differs')
    for row, fn in zip(rows, functions, strict=True):
        if row['linked_name'] != fn['name']:
            raise ValueError('native graph receipt and actual Core differ')
    result = []
    entry_index = graph_receipt['entry_module_index']
    for mi, module in enumerate(original['modules']):
        indexes = [i for i, row in enumerate(rows) if row['module_index'] == mi]
        if not indexes:
            raise ValueError('typed module requires a real local body')
        selected = [copy.deepcopy(functions[i]) for i in indexes]
        imports, targets = [], set()
        for fn in selected:
            for operation in fn['blocks'][0]['ops']:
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
                    'params': [p['type'] for p in target_fn['params']],
                    'returns': list(target_fn['returns']),
                })
        if len(indexes) + len(imports) > 128:
            raise ValueError('module definitions plus typed imports exceed 128 records')
        original_to_linked = {rows[i]['source_name']: rows[i]['linked_name'] for i in indexes}
        exports = [{'local': original_to_linked[name], 'symbol': name}
                   for name in module['exports']]
        source_document = {'schema': linked['schema'], 'module': module['core']['module'],
                           'functions': selected}
        if mi == entry_index:
            source_document['exports'] = list(graph_receipt['public_export_names'])
        # This renderer explicitly grants no VerifiedProgram. The exact real
        # whole workspace was admitted above; imports remain declarations and
        # are reparsed/checked by the native module compiler, never stub bodies.
        source = _render_assembly_document(source_document).encode()
        packet = module_packet(module['core']['module'], imports, exports, source)
        result.append({'module_index': mi, 'module': module['core']['module'],
                       'imports': imports, 'exports': exports, 'source': source, 'packet': packet})
    return linked, result


def build_scalar_workspace(document, destination, *, entry,
                           graph_manifest, graph_manifest_sha256,
                           object_manifest, object_manifest_sha256,
                           linker_manifest, linker_manifest_sha256):
    if any(key.startswith('HEPTA_HIA_') and key.endswith('_MANIFEST')
           for key in os.environ):
        raise ValueError('typed scalar module profile cannot mix ambient native helper selections')
    output = Path(destination)
    if (not output.is_absolute() or output.exists() or output.is_symlink()
            or output.parent.resolve(strict=True) != output.parent):
        raise ValueError('a new absolute output under an existing non-symlink parent is required')
    from tools.build_hia_json_preflight import current_sources
    source_snapshot = current_sources()
    selections = (
        ModuleImageSelection('graph', graph_manifest, graph_manifest_sha256),
        ModuleImageSelection('object', object_manifest, object_manifest_sha256),
        ModuleImageSelection('linker', linker_manifest, linker_manifest_sha256),
    )
    identities = tuple(dict(s.identity) for s in selections)
    if len({value['compiler_sha256'] for value in identities}) != 1:
        raise ValueError('all three native module roles require the same compiler SHA256')
    raw = bounded_json_wire(document, 8 << 20) if type(document) is not bytes else document
    if len(raw) > 8 << 20:
        raise ValueError('workspace exceeds original 8 MiB input')
    for selected in selections:
        selected.check()
    checked, graph_receipt = link_workspace(raw, native=selections[0].native)
    linked, frames = _frames(raw, checked, graph_receipt)
    entry_bytes = _name_bytes(entry)
    public = graph_receipt['public_export_names']
    entry_fn = next((fn for fn in linked['functions'] if fn['name'] == entry), None)
    if entry not in public or entry_fn is None or entry_fn['params']:
        raise ValueError('existing native linker entry must be an explicit zero-argument scalar export')
    objects = []
    for row in frames:
        for selected in selections:
            selected.check()
        objects.append(selections[1].native.emit_module(row['packet']))
    for selected in selections:
        selected.check()
    executable = selections[2].native.link(tuple(objects), entry_bytes)
    if current_sources() != source_snapshot:
        raise ValueError('typed module build source authority changed')
    for selected in selections:
        selected.check()
    if output.exists() or output.is_symlink() or output.parent.resolve(strict=True) != output.parent:
        raise ValueError('typed module publication path changed')
    output.mkdir(mode=0o700)
    with (output / 'workspace.json').open('xb') as stream:
        stream.write(raw)
    with (output / 'linked-core.json').open('xb') as stream:
        stream.write(checked.canonical_bytes)
    retained = []
    for row, obj in zip(frames, objects, strict=True):
        base = 'module-' + str(row['module_index'])
        for suffix, value in (('.hepta', row['source']), ('.packet.bin', row['packet']), ('.o', obj)):
            with (output / (base + suffix)).open('xb') as stream:
                stream.write(value)
        retained.append({k: v for k, v in row.items() if k not in ('source', 'packet')} | {
            'source_sha256': sha256(row['source']).hexdigest(),
            'packet_sha256': sha256(row['packet']).hexdigest(),
            'object_path': base + '.o', 'object_bytes': len(obj), 'object_sha256': sha256(obj).hexdigest(),
        })
    executable_path = output / 'linked.elf'
    with executable_path.open('xb') as stream:
        stream.write(executable)
    # Producing an executable object does not authorize running it.
    record = {
        'schema': 'hepta.hia.typed-scalar-module-build.v1', 'profile': PROFILE,
        'status': 'NATIVE_MODULE_OBJECTS_LINKED_UNEXECUTED',
        'workspace_sha256': sha256(raw).hexdigest(), 'core_sha256': checked.sha256,
        'native_graph_receipt': graph_receipt, 'native_images': identities,
        'compiler_sha256': identities[0]['compiler_sha256'], 'source_manifest': source_snapshot,
        'modules': retained, 'entry': entry, 'executable_sha256': sha256(executable).hexdigest(),
        'native_entries': {'graph': 1, 'module_object': len(objects), 'linker': 1},
        'type_interface_match_owner': 'HIA-signature-coded-symbols-and-HIA-linker',
        'host_JSON_Core_admission_framing_filesystem_custody': True,
        'fake_import_bodies': False, 'host_instruction_or_relocation_emission': False,
        'target_executed': False, 'all_input_refinement_proved': False,
        'general_module_ABI': False, 'default_MCP_or_compiler_activated': False,
    }
    for selected in selections:
        selected.check()
    if current_sources() != source_snapshot:
        raise ValueError('source authority changed during publication')
    with (output / 'build.json').open('x') as stream:
        json.dump(record, stream, indent=2, sort_keys=True)
        stream.write('\n')
    return executable_path

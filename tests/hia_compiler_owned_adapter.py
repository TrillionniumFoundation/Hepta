"""Independent original-f0 observer for compiler-owned R/W/W memory.

No address, fd or slot vector is accepted. This child creates every backing
file exclusively in the parent's private directory and owns every mapping.
A readbuf mapping is changed to PROT_READ before entry; at most two distinct
mutbuf regions use MAP_SHARED so the parent can observe exact prefixes after a trap and complete
ECHILD cleanup. This is a bounded test protocol, not a native sandbox or
isolation from privileged/hostile same-UID processes. The old observers and their 2 MiB policy stay
unchanged. This separate protocol requires the full original f0 closure and
owns three payloads at most 1 MiB each, at most 3 MiB combined. The old process owner still supervises every target for two seconds.
"""
from __future__ import annotations
import ctypes
from contextlib import ExitStack
from hashlib import sha256
import json
import mmap
import os
from pathlib import Path
import re
import resource
import stat
import struct
import sys


def _sig(value):
    return (value.st_dev, value.st_ino, value.st_mode, value.st_nlink, value.st_uid,
            value.st_gid, value.st_size, value.st_mtime_ns, value.st_ctime_ns)


def _read(path, maximum, expected_sha256, *, private):
    if (not path.is_absolute() or path.resolve(strict=True) != path
            or type(expected_sha256) is not str
            or re.fullmatch('[0-9a-f]{64}', expected_sha256) is None):
        raise ValueError('exact ordinary fixture path and SHA256 required')
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
    try:
        before = os.fstat(fd)
        allowed_owners = (os.geteuid(),) if private else (0, os.geteuid())
        if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1
                or before.st_uid not in allowed_owners or before.st_mode & 0o022
                or not 0 <= before.st_size <= maximum):
            raise ValueError('fixture/source file custody differs')
        parts, total = [], 0
        while True:
            part = os.read(fd, min(65536, maximum + 1 - total))
            if not part:
                break
            parts.append(part)
            total += len(part)
            if total > maximum:
                raise ValueError('bounded fixture read exceeded')
        raw = b''.join(parts)
        after = os.fstat(fd)
        if (_sig(before) != _sig(after)
                or _sig(os.stat(path, follow_symlinks=False)) != _sig(before)
                or len(raw) != before.st_size or sha256(raw).hexdigest() != expected_sha256):
            raise ValueError('fixture/source bytes or file identity changed')
        return raw
    finally:
        os.close(fd)



def _protect_readonly(region):
    """Protect the actual complete child-owned mapping, including both canaries."""
    libc = ctypes.CDLL(None, use_errno=True)
    protect = libc.mprotect
    protect.argtypes = (ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int)
    protect.restype = ctypes.c_int
    address = ctypes.addressof(region.view)
    if address % mmap.PAGESIZE or protect(address, region.size, mmap.PROT_READ) != 0:
        raise OSError(ctypes.get_errno(), 'could not protect actual owned readbuf mapping')
    region.check()


def _disjoint(regions):
    for i, (base, size) in enumerate(regions):
        if type(base) is not int or not 0 < base <= (1 << 64) - 1 - size or size <= 0:
            raise ValueError('invalid actual allocated extent')
        for earlier, length in regions[:i]:
            if base < earlier + length and earlier < base + size:
                raise ValueError('owned regions, slots, result or image overlap')


def _compiler_owned_region_class():
    """Keep compiler storage names separate while reusing custody and cleanup."""
    from tests.hia_borrowed_cfg_owned_adapter import OwnedMutableRegion as CfgOwnedMutableRegion

    class CompilerOwnedRegion(CfgOwnedMutableRegion):
        def __init__(self, folder, name, raw):
            if (type(name) is not str
                    or re.fullmatch('owned-compiler-resource-[A-Za-z0-9_-]+[.]bin', name) is None
                    or type(raw) is not bytes or len(raw) > 1 << 20):
                raise ValueError('closed compiler-owned storage name and bounded bytes required')
            directory = os.stat(folder, follow_symlinks=False)
            if (not stat.S_ISDIR(directory.st_mode) or directory.st_uid != os.geteuid()
                    or directory.st_mode & 0o077 or folder.resolve(strict=True) != folder):
                raise ValueError('new mutable region requires the private owned build directory')
            self.folder, self.path = folder, folder / name
            self.directory = (directory.st_dev, directory.st_ino, directory.st_mode,
                              directory.st_uid, directory.st_gid)
            self.fd, self.mapping, self.view = None, None, None
            guarded = b'\xa7' * 16 + raw + b'\x7a' * 16
            self.size = len(guarded)
            try:
                self.fd = os.open(self.path, os.O_RDWR | os.O_CREAT | os.O_EXCL
                                  | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
                offset = 0
                while offset < len(guarded):
                    count = os.write(self.fd, guarded[offset:offset + 65536])
                    if count <= 0:
                        raise ValueError('incomplete initial owned region write')
                    offset += count
                st = os.fstat(self.fd)
                if (not stat.S_ISREG(st.st_mode) or stat.S_IMODE(st.st_mode) != 0o600
                        or st.st_uid != os.geteuid() or st.st_nlink != 1 or st.st_size != self.size):
                    raise ValueError('fresh mutable region custody differs')
                self.identity = {'dev': st.st_dev, 'ino': st.st_ino, 'mode': st.st_mode,
                                 'uid': st.st_uid, 'gid': st.st_gid, 'nlink': st.st_nlink,
                                 'size': st.st_size}
                self.mapping = mmap.mmap(self.fd, self.size, flags=mmap.MAP_SHARED,
                                         prot=mmap.PROT_READ | mmap.PROT_WRITE)
                if self.mapping[:] != guarded:
                    raise ValueError('new owned mutable region initialization differs')
                self.view = (ctypes.c_ubyte * self.size).from_buffer(self.mapping)
                self.pointer = ctypes.addressof(self.view) + 16
                self.check()
            except BaseException:
                self.close()
                raise

    return CompilerOwnedRegion


def main():
    if len(sys.argv) != 3 or sys.flags.isolated != 1 or not sys.dont_write_bytecode:
        raise SystemExit('isolated owned borrowed fixture invocation required')
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    request_path = Path(sys.argv[1])
    request_raw = _read(request_path, 65536, sys.argv[2], private=True)
    request = json.loads(request_raw)
    if (type(request) is not dict or set(request) != {
            'schema', 'source_root', 'source_sha256', 'build_root', 'build_sha256',
            'arguments', 'expectation', 'memory_authority', 'policy_sha256'}
            or request['schema'] != 'hepta.audit.compiler-owned-request.v1'):
        raise ValueError('closed owned borrowed request required')
    if request['memory_authority'] != 'owned-compiler-rww-3mib.v1' or type(request['memory_authority']) is not str:
        raise ValueError('explicit exclusive mutable authority is required before any entry')
    root, folder = Path(request['source_root']), Path(request['build_root'])
    if (not root.is_absolute() or root.resolve(strict=True) != root
            or not folder.is_absolute() or folder.resolve(strict=True) != folder
            or request_path.parent != folder):
        raise ValueError('fixture/source directory identity differs')
    source_paths = (
        'hepta/hia_json_preflight_native.py', 'hepta/hia_borrowed_modules.py',
        'hepta/hia_resource_module_native_v2.py', 'hepta/hia_resource_modules_v2.py',
        'tests/hia_borrowed_cfg_owned_adapter.py',
        'hepta/hia_compiler_owned_profile.py', 'hepta/hia_compiler_owned_modules.py',
        'tools/hia_compiler_resource_workspace_v2.py',
        'tests/hia_compiler_owned_adapter.py',
    )
    pins = request['source_sha256']
    if type(pins) is not dict or set(pins) != set(source_paths):
        raise ValueError('exact adapter/ABI/loader source identities required')
    source_bytes = {name: _read(root / name, 1 << 20, pins[name], private=False)
                    for name in source_paths}
    if Path(__file__).resolve() != root / source_paths[-1]:
        raise ValueError('adapter resolved outside frozen source')
    sys.path.insert(0, str(root))
    from hepta.hia_json_preflight_native import NativeHiaJsonImage
    from hepta.hia_program import _verify_program_data
    from hepta.hia_resource_module_native_v2 import (
        public_entry_symbol, unpack_linked, BUILD_PROFILE, MEMORY_AUTHORITY as CODE_AUTHORITY,
    )
    from hepta.hia_resource_modules_v2 import (
        _resource_profile_document, _declared_effect_mask, KERNEL_POLICY,
    )
    from hepta.hia_native_helpers import native_helpers_scope_active
    OwnedMutableRegion = _compiler_owned_region_class()
    from hepta.hia_program_tools import bounded_json_wire
    from hepta.hia_compiler_owned_profile import (
        MEMORY_AUTHORITY, PROFILE, require_authority, require_signature,
        validate_arguments, validate_lengths, require_policy_record,
        PER_REGION_LIMIT, AGGREGATE_LIMIT, COMPILER_SOURCE_SHA256,
    )
    from hepta.hia_compiler_owned_modules import build_compiler_workspace
    from tools.hia_compiler_resource_workspace_v2 import compiler_resource_workspace_wire, COMPILER_SOURCE
    # Importing the builder checks module custody only; this child never calls it.
    del build_compiler_workspace
    for name in source_paths[:-1]:
        module = sys.modules[name[:-3].replace('/', '.')]
        if Path(module.__file__).resolve() != root / name:
            raise ValueError('borrowed adapter dependency resolved outside frozen source')
    if (any(key.startswith('HEPTA_HIA_') and key.endswith('_MANIFEST') for key in os.environ)
            or native_helpers_scope_active()):
        raise ValueError('owned borrowed fixture rejects ambient native scopes')
    require_authority(request['memory_authority'])
    build_raw = _read(folder / 'build.json', 2 << 20, request['build_sha256'], private=True)
    build = json.loads(build_raw)
    if (build.get('schema') != 'hepta.hia.resource-module-build.v2'
            or build.get('profile') != BUILD_PROFILE
            or build.get('kernel_policy') != KERNEL_POLICY
            or build.get('status') != 'NATIVE_RESOURCE_MODULES_LINKED_UNEXECUTED'
            or build.get('target_executed') is not False
            or build.get('resource_pointer_ownership_established') is not False
            or build.get('memory_authority_requested') != CODE_AUTHORITY
            or build.get('memory_authority_established_by_build') is not False):
        raise ValueError('only this test own unexecuted borrowed build is accepted')
    workspace_raw = _read(folder / 'workspace.json', 8 << 20, build['workspace_sha256'], private=True)
    graph = build.get('native_graph_receipt')
    if (build.get('core_scope') != 'complete-internal-resource-core-without-scalar-exports'
            or type(graph) is not dict
            or graph.get('schema') != 'hepta.hia.borrowed-workspace-internal-core.v1'
            or graph.get('status') != 'VERIFIED_INTERNAL_UNPUBLISHED'
            or graph.get('workspace_sha256') != sha256(workspace_raw).hexdigest()
            or graph.get('linked_core_sha256') != build['core_sha256']
            or graph.get('core_scalar_exports') != []
            or graph.get('core_scalar_export_eligibility_claimed') is not False
            or graph.get('external_borrowed_ABI_issued') is not False
            or build.get('logical_entry_export_names') != graph.get('logical_entry_export_names')
            or type(graph.get('logical_entry_export_names')) is not list
            or build['entry'] not in graph['logical_entry_export_names']):
        raise ValueError('borrowed logical entry and complete internal Core binding differ')
    core_raw = _read(folder / 'linked-core.json', 8 << 20, build['core_sha256'], private=True)
    checked, core = _verify_program_data(json.loads(core_raw))
    # Retain the original selected bridge if selection appeared since the
    # initial ambient-scope refusal. This data is never an admission receipt.
    if native_helpers_scope_active() or 'HEPTA_HIA_JSON_DECODE_MANIFEST' in os.environ:
        core = checked.as_dict()
    core = _resource_profile_document(core)
    fn = next((fn for fn in core['functions'] if fn['name'] == build['entry']), None)
    if fn is None:
        raise ValueError('actual admitted borrowed entry is absent')
    names = graph.get('function_names')
    if (type(names) is not list or len(names) != len(core['functions'])
            or any(type(row) is not dict or row.get('linked_name') != function['name']
                   for row, function in zip(names, core['functions'], strict=True))):
        raise ValueError('borrowed graph mapping differs from the actual complete Core')
    entry_rows = [row for row in names if row['linked_name'] == build['entry']]
    workspace = json.loads(workspace_raw)
    module_index = graph.get('entry_module_index')
    if (type(module_index) is not int or not 0 <= module_index < len(workspace['modules'])
            or len(entry_rows) != 1 or entry_rows[0].get('module_index') != module_index
            or entry_rows[0].get('source_name') not in workspace['modules'][module_index]['exports']):
        raise ValueError('borrowed logical entry does not belong to the original entry module')
    parameter_types = tuple(param['type'] for param in fn['params'])
    argc = len(parameter_types)
    effect_mask = _declared_effect_mask(fn['effects'])
    return_type = fn['returns'][0]
    require_signature(parameter_types, return_type, effect_mask)
    if entry_rows[0]['source_name'] != build.get('logical_entry_source_name'):
        raise ValueError('resource logical source name and admitted entry differ')
    symbol = public_entry_symbol(build['entry'], parameter_types, return_type, effect_mask)
    if build['entry_symbol'] != symbol.decode('ascii'):
        raise ValueError('actual Core and resource slot symbol differ')
    modules = build['modules']
    if type(modules) is not list or not 1 <= len(modules) <= 64:
        raise ValueError('retained borrowed object set is absent')
    objects = []
    for index, item in enumerate(modules):
        name = 'module-' + str(index) + '.o'
        if item['module_index'] != index or item['object_path'] != name:
            raise ValueError('retained borrowed object order differs')
        raw = _read(folder / name, 1 << 20, item['object_sha256'], private=True)
        if len(raw) != item['object_bytes']:
            raise ValueError('retained borrowed object size differs')
        objects.append(raw)
    objects = tuple(objects)
    payload_pin = build['linked_payload']
    if payload_pin['path'] != 'linked.resource.bin':
        raise ValueError('retained borrowed payload path differs')
    payload = _read(folder / 'linked.resource.bin', 8 << 20, payload_pin['sha256'], private=True)
    if len(payload) != payload_pin['bytes']:
        raise ValueError('retained borrowed payload size differs')
    image, descriptor, abi = unpack_linked(payload, objects, symbol, parameter_types, return_type, effect_mask)
    if (build['entry_abi'] != abi or abi['object_index'] != module_index
            or abi['parameters'] != [param['type'] for param in fn['params']]
            or abi['returns'] != fn['returns']
            or _declared_effect_mask(abi['effects']) != _declared_effect_mask(fn['effects'])):
        raise ValueError('build metadata and HIA-resolved entry descriptor differ')
    if _read(folder / 'linked.elf', 8 << 20, build['executable_sha256'], private=True) != image:
        raise ValueError('retained ELF and linked payload differ')
    if _read(folder / 'entry-abi.bin', 256, abi['descriptor_sha256'], private=True) != descriptor:
        raise ValueError('retained native entry descriptor differs')
    if checked.canonical_bytes != core_raw or checked.sha256 != build['core_sha256']:
        raise ValueError('retained Core is not the independently read admitted canonical bytes')
    # Recompute the fixed compiler workspace from the pinned original source.
    # A policy sidecar or descriptor cannot substitute another R/W/W program.
    compiler_path = root / 'tests/fixtures/hia_selfhost_original_afe63724.hepta'
    if COMPILER_SOURCE.resolve() != compiler_path:
        raise ValueError('original compiler source resolved outside this frozen tree')
    compiler_raw = _read(compiler_path, 1 << 20, COMPILER_SOURCE_SHA256, private=False)
    fixed_workspace_wire, provenance = compiler_resource_workspace_wire(entry='f0')
    if type(fixed_workspace_wire) is not bytes or workspace_raw != fixed_workspace_wire:
        raise ValueError('owned compiler requires the complete original 125-function workspace')
    policy_raw = _read(folder / 'compiler-owned-policy.json', 2 << 20,
                       request['policy_sha256'], private=True)
    compiler_policy = json.loads(policy_raw)
    provenance_raw = _read(folder / 'compiler-provenance.json', 2 << 20,
                           compiler_policy.get('compiler_provenance_sha256'), private=True)
    if provenance_raw != bounded_json_wire(provenance, 2 << 20):
        raise ValueError('retained compiler provenance differs from the actual original source')
    require_policy_record(compiler_policy, build, request['build_sha256'],
                          provenance, sha256(provenance_raw).hexdigest())
    arguments = request['arguments']
    validate_arguments(arguments)
    if type(arguments) is not list or len(arguments) != argc:
        raise ValueError('complete ordered arguments must match the actual admitted signature')
    inputs, storages, resource_counts = {}, set(), {'readbuf': 0, 'mutbuf': 0}
    for index, (argument, typ) in enumerate(zip(arguments, parameter_types, strict=True)):
        if type(argument) is not dict or argument.get('type') != typ:
            raise ValueError('argument type differs from the exact descriptor slot')
        if typ == 'u64':
            if (set(argument) != {'type', 'value'} or type(argument['value']) is not int
                    or not 0 <= argument['value'] < 1 << 64):
                raise ValueError('full-width u64 argument required')
            continue
        if (set(argument) != {'role', 'type', 'input_name', 'input_sha256', 'storage_name', 'authority'}
                or argument['authority'] != {'readbuf': 'owned-readonly.v1',
                                             'mutbuf': 'owned-exclusive-mutbuf.v1'}[typ]):
            raise ValueError('unknown, read-only/mutable or exclusive storage authority differs')
        name, storage_name = argument['input_name'], argument['storage_name']
        if (type(name) is not str or re.fullmatch('owned-input-[A-Za-z0-9_-]+[.]bin', name) is None
                or type(storage_name) is not str
                or re.fullmatch('owned-compiler-resource-[A-Za-z0-9_-]+[.]bin', storage_name) is None
                or storage_name in storages):
            raise ValueError('bounded input and distinct new child-owned storage names required')
        resource_counts[typ] += 1
        if resource_counts[typ] > {'readbuf': 1, 'mutbuf': 2}[typ]:
            raise ValueError('this compiler profile owns only its fixed one readbuf and two mutbuf regions')
        storages.add(storage_name)
        inputs[index] = _read(folder / name, 1 << 20, argument['input_sha256'], private=True)
    total_payload_bytes = validate_lengths(tuple(len(inputs[index]) for index in range(3)))
    expectation = request['expectation']
    if type(expectation) is not dict or expectation.get('mode') not in ('value', 'SIGILL'):
        raise ValueError('fixed owned observation expectation required')
    if expectation['mode'] == 'value':
        if (set(expectation) != {'mode', 'type', 'value'}
                or expectation['type'] != return_type
                or type(expectation['value']) is not int
                or not 0 <= expectation['value'] < 1 << {'u64': 64, 'u32': 32}[return_type]):
            raise ValueError('exact typed logical-result expectation required')
    elif set(expectation) != {'mode'}:
        raise ValueError('only SIGILL is the supported native refusal observation')

    # Reuse the already reviewed exclusive-file/storage mechanism. This new
    # adapter extends only the typed argument assembly and actual read-only
    # mapping, not the original two-second parent owner or its cleanup policy.
    with ExitStack() as stack:
        regions, region_initial = {}, {}
        for index, data in inputs.items():
            argument = arguments[index]
            owned = stack.enter_context(OwnedMutableRegion(folder, argument['storage_name'], data))
            if argument['type'] == 'readbuf':
                _protect_readonly(owned)
            regions[index] = owned
            region_initial[index] = b'\xa7' * 16 + data + b'\x7a' * 16
        slot_storage = ctypes.create_string_buffer(max(16, argc * 16))
        result_storage = ctypes.create_string_buffer(b'\x93' * 8 + b'\xa5' * 8 + b'\x39' * 8, 24)
        result_pointer = ctypes.addressof(result_storage) + 8
        if ctypes.addressof(slot_storage) % 8 or result_pointer % 8:
            raise ValueError('actual owned scalar allocations are not aligned')
        for index, (argument, typ) in enumerate(zip(arguments, parameter_types, strict=True)):
            if typ == 'u64':
                struct.pack_into('<QQ', slot_storage, index * 16, argument['value'], 0)
            else:
                pointer = regions[index].pointer
                length = len(inputs[index])
                if not 0 < pointer <= (1 << 64) - 1 - length:
                    raise ValueError('actual owned resource payload extent wraps')
                struct.pack_into('<QQ', slot_storage, index * 16, pointer, length)
        slots_before = slot_storage.raw
        loaded = NativeHiaJsonImage(image, abi['image_sha256'])
        base = ctypes.cast(loaded._entry, ctypes.c_void_p).value
        if not base or ctypes.string_at(base, len(image)) != image:
            raise ValueError('actual loaded RX image differs before entry')
        ranges = [(ctypes.addressof(region.view), region.size) for region in regions.values()]
        ranges += [(ctypes.addressof(slot_storage), len(slot_storage)),
                   (ctypes.addressof(result_storage), 24), (base, len(image))]
        _disjoint(ranges)
        for index, owned in regions.items():
            argument = arguments[index]
            before_record = {
                'schema': 'hepta.audit.compiler-owned-region-created.v1',
                'compiler_role': argument['role'], 'policy_sha256': request['policy_sha256'],
                'memory_authority': MEMORY_AUTHORITY, 'logical_slot': index,
                'parameter_type': argument['type'], 'region_authority': argument['authority'],
                'storage_name': argument['storage_name'], 'guarded_bytes': owned.size,
                'guarded_sha256': sha256(region_initial[index]).hexdigest(),
                'payload_bytes': len(inputs[index]), 'input_sha256': argument['input_sha256'],
                'identity': owned.identity, 'new_exclusive_file': True,
                'actual_mapping_read_only': argument['type'] == 'readbuf',
                'all_actual_regions_disjoint': True,
                'parent_observation_after_owned_cleanup_only': True,
            }
            with (folder / (argument['storage_name'] + '.before.json')).open('x', encoding='utf-8') as stream:
                stream.write(json.dumps(before_record, sort_keys=True) + '\n')
        call = ctypes.CFUNCTYPE(ctypes.c_uint32, ctypes.c_void_p, ctypes.c_void_p)(
            base + abi['callable_offset'])
        status = call(ctypes.addressof(slot_storage), result_pointer)
        actual = struct.unpack_from('<Q', result_storage.raw, 8)[0]
        if return_type == 'u32' and actual >> 32:
            raise ValueError('logical u32 result has nonzero high32 in the complete result slot')
        if (status != 0 or slot_storage.raw != slots_before
                or result_storage.raw[:8] != b'\x93' * 8 or result_storage.raw[16:] != b'\x39' * 8
                or ctypes.string_at(base, len(image)) != image):
            raise ValueError('native status, logical slots, result canaries or RX mapping differ')
        region_reports = []
        for index, owned in regions.items():
            argument = arguments[index]
            guarded_after = owned.bytes()
            if (guarded_after[:16] != b'\xa7' * 16 or guarded_after[-16:] != b'\x7a' * 16
                    or (argument['type'] == 'readbuf' and guarded_after != region_initial[index])):
                raise ValueError('resource canaries or read-only payload changed')
            if argument['type'] == 'mutbuf':
                owned.flush()
            owned.check()
            region_reports.append({
                'logical_slot': index, 'parameter_type': argument['type'],
                'storage_name': argument['storage_name'], 'identity': owned.identity,
                'payload_bytes': len(inputs[index]),
                'guarded_after_sha256': sha256(guarded_after).hexdigest(),
                'payload_after_sha256': sha256(guarded_after[16:-16]).hexdigest(),
                'read_only_bytes_equal': guarded_after == region_initial[index]
                    if argument['type'] == 'readbuf' else None,
                'canaries_equal': True, 'new_exclusive_file': True,
            })
        for path, source_raw in source_bytes.items():
            if _read(root / path, 1 << 20, pins[path], private=False) != source_raw:
                raise ValueError('adapter/ABI/loader source changed')
        for index, obj_raw in enumerate(objects):
            if _read(folder / ('module-' + str(index) + '.o'), 1 << 20,
                     modules[index]['object_sha256'], private=True) != obj_raw:
                raise ValueError('retained object changed after entry')
        if _read(compiler_path, 1 << 20, COMPILER_SOURCE_SHA256, private=False) != compiler_raw:
            raise ValueError('complete original compiler source changed after entry')
        for path, retained_raw, digest, bound in (
                ('compiler-owned-policy.json', policy_raw, request['policy_sha256'], 2 << 20),
                ('compiler-provenance.json', provenance_raw, sha256(provenance_raw).hexdigest(), 2 << 20),
                ('build.json', build_raw, request['build_sha256'], 2 << 20),
                ('workspace.json', workspace_raw, build['workspace_sha256'], 8 << 20),
                ('linked-core.json', core_raw, build['core_sha256'], 8 << 20),
                ('linked.resource.bin', payload, payload_pin['sha256'], 8 << 20),
                ('linked.elf', image, abi['image_sha256'], 8 << 20),
                ('entry-abi.bin', descriptor, abi['descriptor_sha256'], 256)):
            if _read(folder / path, bound, digest, private=True) != retained_raw:
                raise ValueError('retained build input changed after resource entry')
        for index, input_raw in inputs.items():
            argument = arguments[index]
            if _read(folder / argument['input_name'], 1 << 20,
                     argument['input_sha256'], private=True) != input_raw:
                raise ValueError('original owned input bytes changed')
        if _read(request_path, 65536, sys.argv[2], private=True) != request_raw:
            raise ValueError('owned request changed after entry')
        for owned in regions.values():
            owned.check()
        report = {
            'schema': 'hepta.audit.compiler-owned-result.v1', 'profile': PROFILE, 'status_u32': status,
            'policy_sha256': request['policy_sha256'],
            'compiler_provenance_sha256': sha256(provenance_raw).hexdigest(),
            'compiler_original_source_sha256': COMPILER_SOURCE_SHA256,
            'original_function_count': 125, 'ordered_argument_roles': [a['role'] for a in arguments],
            'aggregate_resource_bytes': total_payload_bytes,
            'target_compilation_or_bootstrap_qualified': False,
            'logical_result_type': return_type,
            'logical_u32_high_bits_zero': actual >> 32 == 0 if return_type == 'u32' else None,
            'actual_result_u64': actual, 'expected': expectation, 'native_calls': 1,
            'build_sha256': request['build_sha256'], 'request_sha256': sys.argv[2],
            'entry_abi': abi, 'logical_argument_count': argc,
            'ordered_parameter_types': list(parameter_types), 'regions': region_reports,
            'memory_authority': MEMORY_AUTHORITY,
            'result_canaries_equal': True, 'all_actual_regions_disjoint': True,
            'mapping_before_after_identical': True, 'retained_files_before_after_equal': True,
            'source_sha256': pins, 'os_entry_called': False,
            'workspace_sha256': sha256(workspace_raw).hexdigest(),
            'internal_core_sha256': checked.sha256, 'core_scalar_exports': [],
            'logical_entry_export_names': graph['logical_entry_export_names'],
            'logical_entry_source_name': build['logical_entry_source_name'],
            'partial_store_is_atomic': False,
            'scope': 'original f0 with independently owned R/input W/output W/workspace; no general RWW permission',
            'aggregate_resource_limit_bytes': AGGREGATE_LIMIT,
            'per_region_limit_bytes': PER_REGION_LIMIT,
            'retained_v2_build_was_unexecuted_code_evidence': True,
        }
    print(json.dumps(report, sort_keys=True), flush=True)
    if expectation['mode'] == 'SIGILL':
        raise SystemExit('expected native refusal returned instead')
    if actual != expectation['value']:
        raise SystemExit('complete typed logical resource result differs')


if __name__ == '__main__':
    main()

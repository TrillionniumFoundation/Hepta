"""Owned mutable fixture adapter for finite borrowed CFG v3; test entry only.

It accepts bytes and u64 values, never an address or a caller-supplied slot
vector. The parent runs this file in the existing owned two-second child.
The child creates one fresh exclusive 0600 shared backing file in the parent's
0700 fixture directory. No supplied address, fd, mutable alias or slot vector is
accepted. Only this child maps it during native entry; the parent observes it
only after the original owner has reaped the process tree. MAP_SHARED preserves
the actual ordered write prefix on SIGILL. This is a trusted test ownership
protocol, not isolation from a hostile same-UID process or a native sandbox.
The old scalar and read-only borrowed observers are unchanged.
"""
from __future__ import annotations
import ctypes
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



class OwnedMutableRegion:
    """One new shared region, created by this child, never an imported pointer.

    A private 0700 directory and O_EXCL/0600/single-link file establish the
    fixture protocol. The parent retains no mapping and does not inspect it
    until the complete child process tree is reaped. Privileged or hostile
    same-UID processes are outside this trusted test assumption.
    """
    def __init__(self, folder, name, raw):
        if (type(name) is not str
                or re.fullmatch('owned-cfg-[A-Za-z0-9_-]+[.]bin', name) is None
                or type(raw) is not bytes or len(raw) > 1 << 20):
            raise ValueError('closed owned mutable storage name and bounded bytes required')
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

    def check(self):
        st = os.fstat(self.fd)
        current = {'dev': st.st_dev, 'ino': st.st_ino, 'mode': st.st_mode,
                   'uid': st.st_uid, 'gid': st.st_gid, 'nlink': st.st_nlink,
                   'size': st.st_size}
        named = os.stat(self.path, follow_symlinks=False)
        directory = os.stat(self.folder, follow_symlinks=False)
        if (current != self.identity or self.path.resolve(strict=True) != self.path
                or _sig(named) != _sig(st)
                or self.directory != (directory.st_dev, directory.st_ino, directory.st_mode,
                                      directory.st_uid, directory.st_gid)):
            raise ValueError('owned mutable region or private directory identity changed')

    def bytes(self):
        self.check()
        return self.mapping[:]

    def flush(self):
        self.mapping.flush()
        self.check()

    def close(self):
        self.view = None
        if self.mapping is not None:
            self.mapping.close()
            self.mapping = None
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()



def main():
    if len(sys.argv) != 3 or sys.flags.isolated != 1 or not sys.dont_write_bytecode:
        raise SystemExit('isolated owned borrowed fixture invocation required')
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    request_path = Path(sys.argv[1])
    request_raw = _read(request_path, 65536, sys.argv[2], private=True)
    request = json.loads(request_raw)
    if (type(request) is not dict or set(request) != {
            'schema', 'source_root', 'source_sha256', 'build_root', 'build_sha256',
            'buffer_name', 'buffer_sha256', 'scalars_u64', 'expectation',
            'memory_authority', 'storage_name'}
            or request['schema'] != 'hepta.audit.owned-borrowed-cfg-fixture-request.v3'):
        raise ValueError('closed owned borrowed request required')
    if request['memory_authority'] != 'owned-exclusive-mutbuf.v1' or type(request['memory_authority']) is not str:
        raise ValueError('explicit exclusive mutable authority is required before any entry')
    root, folder = Path(request['source_root']), Path(request['build_root'])
    if (not root.is_absolute() or root.resolve(strict=True) != root
            or not folder.is_absolute() or folder.resolve(strict=True) != folder
            or request_path.parent != folder):
        raise ValueError('fixture/source directory identity differs')
    source_paths = (
        'hepta/hia_json_preflight_native.py', 'hepta/hia_borrowed_modules.py',
        'hepta/hia_borrowed_cfg_native.py', 'hepta/hia_borrowed_cfg_modules.py',
        'tests/hia_borrowed_cfg_owned_adapter.py',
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
    from hepta.hia_program import verify_program
    from hepta.hia_borrowed_cfg_native import (
        public_entry_symbol, unpack_linked, BUILD_PROFILE, MEMORY_AUTHORITY,
    )
    from hepta.hia_borrowed_cfg_modules import (
        _finite_borrowed_cfg_source, _declared_effect_mask, _require_write_authority, CFG_PROFILE,
    )
    from hepta.hia_native_helpers import native_helpers_scope_active
    for name in source_paths[:-1]:
        module = sys.modules[name[:-3].replace('/', '.')]
        if Path(module.__file__).resolve() != root / name:
            raise ValueError('borrowed adapter dependency resolved outside frozen source')
    if (any(key.startswith('HEPTA_HIA_') and key.endswith('_MANIFEST') for key in os.environ)
            or native_helpers_scope_active()):
        raise ValueError('owned borrowed fixture rejects ambient native scopes')
    _require_write_authority(request['memory_authority'])
    build_raw = _read(folder / 'build.json', 2 << 20, request['build_sha256'], private=True)
    build = json.loads(build_raw)
    if (build.get('schema') != 'hepta.hia.borrowed-cfg-module-build.v3'
            or build.get('profile') != BUILD_PROFILE
            or build.get('cfg_profile') != CFG_PROFILE
            or build.get('status') != 'NATIVE_BORROWED_CFG_MODULES_LINKED_UNEXECUTED'
            or build.get('target_executed') is not False
            or build.get('borrowed_pointer_ownership_established') is not False
            or build.get('memory_authority_requested') != MEMORY_AUTHORITY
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
    checked = verify_program(json.loads(core_raw))
    core = _finite_borrowed_cfg_source(checked)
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
    argc = len(fn['params'])
    symbol = public_entry_symbol(build['entry'], argc)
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
    if payload_pin['path'] != 'linked.borrowed-cfg.bin':
        raise ValueError('retained borrowed payload path differs')
    payload = _read(folder / 'linked.borrowed-cfg.bin', 8 << 20, payload_pin['sha256'], private=True)
    if len(payload) != payload_pin['bytes']:
        raise ValueError('retained borrowed payload size differs')
    image, descriptor, abi = unpack_linked(payload, objects, symbol, argc)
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
    name = request['buffer_name']
    if type(name) is not str or re.fullmatch('owned-buffer-[A-Za-z0-9_-]+[.]bin', name) is None:
        raise ValueError('owned fixture buffer name required')
    buffer_raw = _read(folder / name, 1 << 20, request['buffer_sha256'], private=True)
    scalars = request['scalars_u64']
    if (type(scalars) is not list or len(scalars) != argc - 1
            or any(type(value) is not int or not 0 <= value < 1 << 64 for value in scalars)):
        raise ValueError('owned fixture scalar values differ from the real entry signature')
    expectation = request['expectation']
    if type(expectation) is not dict or expectation.get('mode') not in ('value', 'SIGILL'):
        raise ValueError('fixed owned observation expectation required')
    if expectation['mode'] == 'value':
        if (set(expectation) != {'mode', 'u64'} or type(expectation['u64']) is not int
                or not 0 <= expectation['u64'] < 1 << 64):
            raise ValueError('full u64 observation expectation required')
    elif set(expectation) != {'mode'}:
        raise ValueError('only SIGILL is the supported native refusal observation')

    # The file is created here with O_EXCL; it is not a caller-owned address,
    # descriptor or pre-existing mapping. The parent does not map/read this file
    # until run_owned reports terminal exit and complete ECHILD cleanup.
    storage_name = request['storage_name']
    with OwnedMutableRegion(folder, storage_name, buffer_raw) as owned:
        input_pointer = owned.pointer
        slot_storage = ctypes.create_string_buffer(argc * 16)
        result_storage = ctypes.create_string_buffer(b'\x93' * 8 + b'\xa5' * 8 + b'\x39' * 8, 24)
        result_pointer = ctypes.addressof(result_storage) + 8
        if (not 0 < input_pointer <= (1 << 64) - 1 - len(buffer_raw)
                or ctypes.addressof(slot_storage) % 8 or result_pointer % 8):
            raise ValueError('actual owned allocation does not satisfy the slot adapter')
        struct.pack_into('<QQ', slot_storage, 0, input_pointer, len(buffer_raw))
        for index, value in enumerate(scalars, 1):
            struct.pack_into('<QQ', slot_storage, index * 16, value, 0)
        slots_before = slot_storage.raw
        before_record = {
            'schema': 'hepta.audit.owned-mutable-region-created.v1',
            'memory_authority': MEMORY_AUTHORITY, 'storage_name': storage_name,
            'guarded_bytes': len(buffer_raw) + 32,
            'guarded_sha256': sha256(b'\xa7' * 16 + buffer_raw + b'\x7a' * 16).hexdigest(),
            'payload_bytes': len(buffer_raw), 'identity': owned.identity,
            'single_mutable_argument_slot': 0, 'new_exclusive_file': True,
            'parent_observation_after_owned_cleanup_only': True,
        }
        with (folder / (storage_name + '.before.json')).open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(before_record, sort_keys=True) + '\n')
        # Keep the shared storage, logical slots, result and RX image alive for
        # the complete synchronous call. No writable object is aliased into
        # another resource slot; this finite ABI has exactly one resource.
        loaded = NativeHiaJsonImage(image, abi['image_sha256'])
        base = ctypes.cast(loaded._entry, ctypes.c_void_p).value
        if not base or ctypes.string_at(base, len(image)) != image:
            raise ValueError('owned borrowed RX image differs before entry')
        call = ctypes.CFUNCTYPE(ctypes.c_uint32, ctypes.c_void_p, ctypes.c_void_p)(
            base + abi['callable_offset'])
        status = call(ctypes.addressof(slot_storage), result_pointer)
        actual = struct.unpack_from('<Q', result_storage.raw, 8)[0]
        guarded_after = owned.bytes()
        if (status != 0 or slot_storage.raw != slots_before
                or guarded_after[:16] != b'\xa7' * 16 or guarded_after[-16:] != b'\x7a' * 16
                or result_storage.raw[:8] != b'\x93' * 8 or result_storage.raw[16:] != b'\x39' * 8
                or ctypes.string_at(base, len(image)) != image):
            raise ValueError('mutable result, slots, guards or RX mapping changed')
        owned.check()
        owned.flush()
        for path, raw in source_bytes.items():
            if _read(root / path, 1 << 20, pins[path], private=False) != raw:
                raise ValueError('adapter/ABI/loader source changed')
        for index, raw in enumerate(objects):
            if _read(folder / ('module-' + str(index) + '.o'), 1 << 20,
                     modules[index]['object_sha256'], private=True) != raw:
                raise ValueError('retained object changed after entry')
        for path, raw, digest, bound in (
                ('build.json', build_raw, request['build_sha256'], 2 << 20),
                ('workspace.json', workspace_raw, build['workspace_sha256'], 8 << 20),
                ('linked-core.json', core_raw, build['core_sha256'], 8 << 20),
                ('linked.borrowed-cfg.bin', payload, payload_pin['sha256'], 8 << 20),
                ('linked.elf', image, abi['image_sha256'], 8 << 20),
                ('entry-abi.bin', descriptor, abi['descriptor_sha256'], 256),
                (name, buffer_raw, request['buffer_sha256'], 1 << 20)):
            if _read(folder / path, bound, digest, private=True) != raw:
                raise ValueError('retained input changed after writable borrowed entry')
        if _read(request_path, 65536, sys.argv[2], private=True) != request_raw:
            raise ValueError('owned request changed after entry')
        owned.check()
        report = {
            'schema': 'hepta.audit.owned-borrowed-cfg-full-u64.v3', 'status_u32': status,
            'actual_result_u64': actual, 'expected': expectation, 'native_calls': 1,
            'build_sha256': request['build_sha256'], 'request_sha256': sys.argv[2],
            'entry_abi': abi, 'buffer_sha256': request['buffer_sha256'],
            'buffer_bytes': len(buffer_raw), 'logical_argument_count': argc,
            'memory_authority': MEMORY_AUTHORITY, 'storage_name': storage_name,
            'guarded_after_sha256': sha256(guarded_after).hexdigest(),
            'payload_after_sha256': sha256(guarded_after[16:-16]).hexdigest(),
            'new_exclusive_file': True, 'single_mutable_argument_slot': 0,
            'result_canaries_equal': True, 'buffer_canaries_equal': True,
            'mapping_before_after_identical': True, 'retained_files_before_after_equal': True,
            'source_sha256': pins, 'os_entry_called': False,
            'workspace_sha256': sha256(workspace_raw).hexdigest(),
            'internal_core_sha256': checked.sha256, 'core_scalar_exports': [],
            'logical_entry_export_names': graph['logical_entry_export_names'],
            'partial_store_is_atomic': False,
            'scope': 'trusted test-owned exclusive bytes and u64 into explicit write slots',
        }
    print(json.dumps(report, sort_keys=True), flush=True)
    if expectation['mode'] == 'SIGILL':
        raise SystemExit('expected native refusal returned instead')
    if actual != expectation['u64']:
        raise SystemExit('full u64 borrowed result differs')


if __name__ == '__main__':
    main()

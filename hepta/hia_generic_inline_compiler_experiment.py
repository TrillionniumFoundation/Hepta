"""Explicit experimental slot compiler built from the complete 8724-operation source.

Only the actual isolated inline-compiler construction schema is accepted.
This selector grants neither normal component production nor cold qualification.
The retained carrier allocates three disjoint buffers and retains all bytes.
The OS entry remains a trap; the described f0 slot wrapper is the sole API.
Ordinary observations use complete valid 8183/8187-operation HIA inputs.
The produced monolithic input parser retains its separate 8192-operation limit.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import ctypes
import json
import mmap
from pathlib import Path
import platform
import re
import struct
import threading

from .hia_generic_budgeted_core_contract import (
    PROFILE as CURRENT_PROFILE, MAX_BYTES,
    check_generic_budgeted_core_requests, project_generic_budgeted_core,
)
from .hia_current_budgeted_core_contract import CALL_BUDGET, PROFILE as OBJECT_PROFILE
from .hia_current_budgeted_core_native import public_entry_symbol, unpack_linked
from .hia_json_preflight_native import _mapping_mprotect, _source_resource_path
from .hia_native_helpers import _decode, _path, _read

PROFILE = 'hia.audit-generic-inline-compiler.v1-linux-x86_64'
SCHEMA = 'hepta.hia.audit-generic-inline-compiler-selection.v1'
SOURCE = _source_resource_path('examples/hia_bootstrap/selfhost_private_header_inline.hepta')
PARTITION = _source_resource_path('examples/hia_bootstrap/selfhost_private_header_inline.partition.json')
MAX_MANIFEST_BYTES = 16384
INPUT_LIMIT = OUTPUT_LIMIT = WORKSPACE_BYTES = MAX_COMPILER_IMAGE_BYTES = 1 << 20
SLOT_BYTES = RESULT_SLOT_BYTES = 16
RESULT_WRITE_BYTES = 8
PARAMETERS = ('readbuf', 'mutbuf', 'mutbuf')
OUTPUT_FILL = 165
RESULT_FILL = 165

# Exact normal producer output names. No manifest-selected factory, entry or
# function address is accepted. Historical physical stamps remain historical;
# every selection takes and checks its own current file observations.
FILES = {
    'projection': ('00-prepare/projection/projection.json', MAX_BYTES),
    'requests': ('00-prepare/requests.json', MAX_BYTES),
    'object0': ('03-object0/output.bin', 1 << 20),
    'object1': ('04-object1/output.bin', 1 << 20),
    'payload': ('05-link/output.bin', 8 << 20),
    'build_result': ('RESULT.json', MAX_BYTES),
    'output_inventory': ('OUTPUT_MANIFEST.json', MAX_BYTES),
}
PHASES = ('prepare', 'frontend0', 'frontend1', 'object0', 'object1', 'link', 'inspect')
for _index, _phase in enumerate(PHASES):
    FILES['phase_' + _phase] = (format(_index, '02d') + '-' + _phase + '/CHILD_RESULT.json', MAX_BYTES)


def _pin(raw):
    from hashlib import sha1
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
            'git_blob': sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def _wire(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'),
                      ensure_ascii=False, allow_nan=False).encode()


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def frame_bytes_from_maximum_index(maximum_allocated_ssa_index):
    """Describe the unchanged emitter's dense, zero-based fb+40 input.

    A source spelling such as v17 is not an allocated slot index. Likewise a
    count of 17 distinct slots means maximum index 16, not maximum index 17.
    This corrects the host description without changing an emitter or budget.
    """
    _require(type(maximum_allocated_ssa_index) is int
             and 0 <= maximum_allocated_ssa_index < 2048,
             'maximum allocated SSA index is outside the retained 2048-slot bound')
    return (maximum_allocated_ssa_index + 2) * 16 + 640


def _full_signature(requests):
    signature = requests['actual_signatures']['f0']
    _require(signature['params'] == list(PARAMETERS)
             and signature['returns'] == ['u32']
             and signature['effects'] == ['read', 'write', 'trap']
             and signature['param_names'] == ['v0', 'v1', 'v2'],
             'inline compiler f0 full interface differs')
    return signature


def _validate_original_build(raws, partition_source_pin, actual_source_pin):
    """Check the retained normal producer record relationships as data only."""
    report = _decode(raws['build_result'])
    inventory = _decode(raws['output_inventory'])
    _require(report.get('schema') == 'hepta.audit.generic-inline-compiler-build.v1'
             and report.get('observation_domain') == 'explicit-whole-program-8724-operation-inline-compiler'
             and report.get('normal_component_production_created') is False
             and report.get('normal_generic_program_publication_created') is False
             and report.get('cold_qualification_inherited') is False
             and report.get('target_executed') is False
             and report.get('success') is True
             and report.get('completed_native_component_calls') == 5
             and report.get('source_unchanged') is True
             and report.get('frozen_inputs_unchanged') is True
             and report.get('finally_errors') == {}
             and report.get('complete_output_read_errors') == {},
             'isolated experimental component construction was not completely observed')
    phases = report.get('phases')
    _require(type(phases) is list and [p.get('phase') for p in phases] == list(PHASES),
             'normal construction phase sequence differs')
    _require(type(inventory) is dict and inventory.get('errors') == {}
             and type(inventory.get('files')) is dict, 'original output inventory is incomplete')
    for label, (relative, _) in FILES.items():
        if label in ('build_result', 'output_inventory'):
            continue
        recorded = inventory['files'].get(relative, {})
        _require({k: recorded.get(k) for k in ('bytes', 'sha256', 'git_blob')} == _pin(raws[label]),
                 'actual producer output differs from its full original inventory: ' + label)
    children = {}
    for phase, row in zip(PHASES, phases):
        child_raw = raws['phase_' + phase]
        expected = row.get('CHILD_RESULT.json', {})
        _require({k: expected.get(k) for k in ('bytes', 'sha256', 'git_blob')} == _pin(child_raw),
                 'original phase record is not the construction receipt member')
        _require(row.get('success') is True and row.get('child_success') is True
                 and row.get('returncode') == 0 and row.get('timed_out') is False
                 and row.get('root_reaped') is True and row.get('echild_after_reap') is True
                 and row.get('group_present_after_wait') is False
                 and row.get('group_absent_after_cleanup') is True
                 and row.get('finally_errors') == {} and row.get('output_read_errors') == {},
                 'original phase owner did not complete its retained boundary')
        child = _decode(child_raw)
        _require(child.get('schema') == 'hepta.audit.generic-budgeted-module-phase.v1'
                 and child.get('phase') == phase and child.get('success') is True
                 and child.get('finally_errors') == {}, 'original child phase failed')
        children[phase] = child
    prepared = children['prepare']
    _require(prepared.get('source_profile') == CURRENT_PROFILE
             and prepared.get('partition_pin') == partition_source_pin
             and prepared.get('complete_input_pin') == actual_source_pin
             and prepared.get('public_entry') == 'f0',
             'original preparation source profile, full input, or partition differs')
    for index in (0, 1):
        child = children['object' + str(index)]
        _require(child.get('output_pin') == _pin(raws['object' + str(index)])
                 and child.get('whole_packet_passed_without_repacking') is True
                 and child.get('selected_identity', {}).get('role') == 'current-budgeted-core-object',
                 'actual object and normal object producer differ')
    linked = children['link']
    _require(linked.get('output_pin') == _pin(raws['payload'])
             and linked.get('object_pins') == [_pin(raws['object0']), _pin(raws['object1'])]
             and linked.get('argument_count') == 3
             and linked.get('selected_identity', {}).get('role') == 'current-budgeted-core-linker',
             'actual payload is not the original two-object link output')
    _require(children['inspect'].get('payload_pin') == _pin(raws['payload']),
             'original data inspector did not consume this payload')


def _admit(source, partition_source, raws):
    projection = project_generic_budgeted_core(source, partition_source, 'f0', input_kind='hia-source')
    _require(projection.projection_bytes == raws['projection'],
             'selected projection is not the complete current source projection')
    requests = check_generic_budgeted_core_requests(source, partition_source, 'f0', raws['projection'], raws['requests'], input_kind='hia-source')
    _require(requests['all_source_functions_projected_once'] is True
             and len(requests['actual_signatures']) == 128
             and len(requests['module_requests']) == 2
             and [m['public_roots'] for m in requests['module_requests']] == [['f0'], []],
             'selected compiler must retain all 128 functions and the sole f0 root')
    modules = requests['module_requests']
    _require([len(m['json_input']['core']['functions']) for m in modules] == [64, 64]
             and [len(m['json_input']['imports']) for m in modules] == [52, 0]
             and [sum(len(b['ops']) for f in m['json_input']['core']['functions'] for b in f['blocks'])
                  for m in modules] == [4917, 3807],
             'complete inline compiler partition or per-module shape differs')
    signature = _full_signature(requests)
    _validate_original_build(raws, _pin(partition_source), _pin(source))
    image, descriptor, entry = unpack_linked(raws['payload'], (raws['object0'], raws['object1']),
                                            public_entry_symbol('f0', 3), 3)
    _require(0 < len(image) <= MAX_COMPILER_IMAGE_BYTES,
             'compiler mapping exceeds the unchanged 1 MiB image bound')
    _require(entry['parameters'] == list(PARAMETERS) and entry['returns'] == ['u32']
             and entry['effects'] == signature['effects'] and entry['root_initial_budget'] == CALL_BUDGET,
             'actual descriptor does not carry the admitted compiler interface')
    inspected = _decode(raws['phase_inspect'])
    _require(inspected.get('image_pin') == _pin(image)
             and inspected.get('descriptor_pin') == _pin(descriptor),
             'actual image or descriptor differs from the original complete inspector')
    return image, descriptor, entry, signature


def prepare_compiler_manifest(build_root):
    """Capture an existing successful normal build; never compile or map code."""
    root = _path(str(build_root))
    source = _read(SOURCE, INPUT_LIMIT)
    partition_source = _read(PARTITION, INPUT_LIMIT)
    snapshots = {'source': (source, INPUT_LIMIT), 'partition_source': (partition_source, INPUT_LIMIT)}
    raws = {}
    for label, (relative, maximum) in FILES.items():
        snapshot = _read(root / relative, maximum)
        snapshots[label] = (snapshot, maximum)
        raws[label] = snapshot.raw
    image, descriptor, entry, signature = _admit(source.raw, partition_source.raw, raws)
    for snapshot, maximum in snapshots.values():
        _require(_read(snapshot.path, maximum) == snapshot, 'normal manifest input changed')
    value = {'schema': SCHEMA, 'profile': PROFILE, 'object_profile': OBJECT_PROFILE,
             'build_root': str(root), 'source': _pin(source.raw),
             'partition_source': _pin(partition_source.raw), 'source_profile': CURRENT_PROFILE, 'input_kind': 'hia-source',
             'files': {label: _pin(raws[label]) for label in FILES},
             'image': _pin(image), 'descriptor': _pin(descriptor),
             'entry': 'f0', 'signature': signature,
             'physical_result_slot_bytes': RESULT_SLOT_BYTES, 'physical_result_write_bytes': RESULT_WRITE_BYTES,
             'frame_formula': '(maximum_allocated_ssa_index + 2) * 16 + 640',
             'maximum_allocated_ssa_index_is_zero_based': True,
             'source_name_numeric_suffix_is_not_a_slot_index': True,
             'manifest_establishes_compiler_correctness': False,
             'machine_code_refinement_proved': False, 'full_language_self_bootstrap_qualified': False,
             'experimental_build_only': True, 'normal_component_production_created': False,
             'cold_qualification_inherited': False}
    return _wire(value)


class CurrentCoreCompilerSelection:
    """Read-only selection. Construction alone never creates executable pages."""
    def __init__(self, manifest_path, expected_sha256):
        _require(type(expected_sha256) is str and re.fullmatch('[0-9a-f]{64}', expected_sha256) is not None,
                 'a complete externally selected manifest SHA256 is required')
        manifest = _read(_path(str(manifest_path)), MAX_MANIFEST_BYTES)
        _require(sha256(manifest.raw).hexdigest() == expected_sha256, 'compiler manifest identity mismatch')
        value = _decode(manifest.raw)
        _require(type(value) is dict and type(value.get('build_root')) is str,
                 'compiler manifest must name its original normal build')
        expected = prepare_compiler_manifest(value['build_root'])
        _require(manifest.raw == expected, 'compiler manifest differs from complete actual source and build')
        selected_source = _read(SOURCE, INPUT_LIMIT)
        _require(_pin(selected_source.raw) == value['source'], 'selected compiler source changed')
        selected_partition_data = _read(PARTITION, INPUT_LIMIT)
        _require(_pin(selected_partition_data.raw) == value['partition_source'], 'selected partition changed')
        self._snapshots = [(manifest, MAX_MANIFEST_BYTES), (selected_source, INPUT_LIMIT),
                           (selected_partition_data, INPUT_LIMIT)]
        raws = {}
        root = _path(value['build_root'])
        for label, (relative, maximum) in FILES.items():
            snapshot = _read(root / relative, maximum)
            _require(_pin(snapshot.raw) == value['files'][label], 'compiler selected file changed')
            self._snapshots.append((snapshot, maximum))
            raws[label] = snapshot.raw
        self._image, self._descriptor, self._binding = unpack_linked(
            raws['payload'], (raws['object0'], raws['object1']), public_entry_symbol('f0', 3), 3)
        _require(_pin(self._image) == value['image'] and _pin(self._descriptor) == value['descriptor'],
                 'compiler selected image or descriptor changed')
        self.identity = {'schema': SCHEMA, 'profile': PROFILE, 'manifest_sha256': expected_sha256,
                         'source': value['source'], 'partition_source': value['partition_source'],
                         'source_profile': CURRENT_PROFILE, 'image': value['image'], 'descriptor': value['descriptor'],
                         'signature': value['signature'], 'entry': self._binding,
                         'executed_python_code_attested': False,
                         'manifest_establishes_compiler_correctness': False}
        self.check()

    def check(self):
        for snapshot, maximum in self._snapshots:
            _require(_read(snapshot.path, maximum) == snapshot, 'selected compiler input changed')


@dataclass(frozen=True)
class CurrentCoreCompilation:
    """Complete returned byte observations; a refusal retains the same fields."""
    abi_status: int
    result_slot: bytes
    source_before: bytes
    source_after: bytes
    output: bytes
    workspace: bytes
    slots_before: bytes
    slots_after: bytes

    @property
    def slots_unchanged(self):
        return (type(self.slots_before) is bytes and type(self.slots_after) is bytes
                and len(self.slots_before) == SLOT_BYTES * 3 and self.slots_before == self.slots_after)

    @property
    def source_unchanged(self):
        return type(self.source_before) is bytes and self.source_before == self.source_after

    @property
    def core_status(self):
        _require(type(self.result_slot) is bytes and len(self.result_slot) == RESULT_SLOT_BYTES,
                 'compiler result must retain the complete 16-byte slot')
        value = struct.unpack_from('<Q', self.result_slot)[0]
        _require(value <= 0xffffffff and self.result_slot[RESULT_WRITE_BYTES:] == bytes([RESULT_FILL]) * 8,
                 'compiler physical result exceeds u32 or changed the reserved result word')
        return value

    def compiled_bytes(self):
        _require(type(self.abi_status) is int and self.abi_status == 0 and self.slots_unchanged and self.source_unchanged,
                 'compiler ABI or retained input observation differs')
        value = self.core_status
        _require(len(self.output) == OUTPUT_LIMIT and len(self.workspace) == WORKSPACE_BYTES,
                 'compiler mutable buffer extents differ')
        if value == 0xffffffff:
            _require(self.output == bytes([OUTPUT_FILL]) * OUTPUT_LIMIT,
                     'compiler source refusal changed output')
            raise ValueError('source is outside the current compiler acceptance domain')
        if value == 0xfffffffe:
            _require(self.output == bytes([OUTPUT_FILL]) * OUTPUT_LIMIT,
                     'compiler capacity refusal changed output')
            raise OverflowError('compiler input or result exceeds the unchanged capacity')
        _require(0 < value <= OUTPUT_LIMIT, 'compiler returned an invalid full-width result length')
        _require(self.output[value:] == bytes([OUTPUT_FILL]) * (OUTPUT_LIMIT - value),
                 'compiler wrote beyond its reported output')
        return self.output[:value]


class NativeCurrentCoreCompiler:
    """Trusted compiler component, for the existing bounded child owner.

    Each call allocates its own three disjoint buffers and 16-byte result slot.
    That ownership comes from this allocation, not from symbolic Core origins.
    RDX is initialized only by the existing native public wrapper. This class
    neither replaces the OS entry nor promises a loop-iteration fuel bound.
    """
    def __init__(self, selection):
        _require(type(selection) is CurrentCoreCompilerSelection, 'an exact current compiler selection is required')
        _require(platform.system() == 'Linux' and platform.machine() == 'x86_64'
                 and ctypes.sizeof(ctypes.c_void_p) == 8, 'current compiler requires Linux x86-64 LP64')
        selection.check()
        image = selection._image
        _require(_pin(image) == selection.identity['image'], 'selected compiler bytes changed before mapping')
        mapped = mmap.mmap(-1, len(image), prot=mmap.PROT_READ | mmap.PROT_WRITE)
        try:
            mapped.write(image)
            address = ctypes.addressof(ctypes.c_char.from_buffer(mapped))
            if _mapping_mprotect()(address, len(image), mmap.PROT_READ | mmap.PROT_EXEC):
                raise OSError(ctypes.get_errno(), 'mprotect current Core compiler')
            self._entry = ctypes.CFUNCTYPE(ctypes.c_uint64, ctypes.c_void_p, ctypes.c_void_p)(
                address + selection._binding['callable_offset'])
            self._mapping, self._selection, self._active = mapped, selection, False
            self._call_lock = threading.Lock()
            self.last_observation = None
            self.last_after_error = None
            selection.check()
        except BaseException as error:
            self._entry = None
            try:
                mapped.close()
            except BaseException as cleanup_error:
                error.add_note('compiler mapping cleanup also failed: ' + repr(cleanup_error))
            raise

    def observe_compile(self, source):
        _require(type(source) is bytes and 0 < len(source) <= INPUT_LIMIT,
                 'compiler input must be bounded HIA source bytes')
        _require(self._call_lock.acquire(blocking=False), 'compiler is already active')
        primary = None
        self.last_observation = None
        self.last_after_error = None
        try:
            _require(self._mapping is not None and not self._active, 'compiler is closed or already active')
            self._selection.check()
            source_copy = ctypes.create_string_buffer(source, len(source))
            output = ctypes.create_string_buffer(bytes([OUTPUT_FILL]) * OUTPUT_LIMIT, OUTPUT_LIMIT)
            workspace = ctypes.create_string_buffer(WORKSPACE_BYTES)
            slots = ctypes.create_string_buffer(SLOT_BYTES * 3)
            for index, (buffer, size) in enumerate(((source_copy, len(source)), (output, OUTPUT_LIMIT), (workspace, WORKSPACE_BYTES))):
                struct.pack_into('<QQ', slots, index * SLOT_BYTES, ctypes.addressof(buffer), size)
            original_slots = slots.raw
            result = ctypes.create_string_buffer(bytes([RESULT_FILL]) * RESULT_SLOT_BYTES, RESULT_SLOT_BYTES)
            self._active = True
            status = self._entry(slots, result)
            observed = CurrentCoreCompilation(status, result.raw, source, source_copy.raw, output.raw, workspace.raw,
                                              original_slots, slots.raw)
            self.last_observation = observed
        except BaseException as error:
            primary = error
            raise
        finally:
            self._active = False
            try:
                self._selection.check()
            except BaseException as error:
                self.last_after_error = repr(error)
                if primary is None:
                    raise
                primary.add_note('compiler after-observation also failed: ' + repr(error))
            finally:
                self._call_lock.release()
        return observed

    def close(self):
        _require(self._call_lock.acquire(blocking=False), 'cannot close an active compiler component')
        try:
            if self._mapping is not None:
                self._entry = None
                self._mapping.close()
                self._mapping = None
        finally:
            self._call_lock.release()


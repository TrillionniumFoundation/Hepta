#!/usr/bin/env python3
"""Strict static-Linux receipt reader adapted from the public f643 reader.

This is a separate profile. The original Android reader is unchanged. Native
owner limits, exact fields, input results, counters, map/file/entry relations
and every payload byte before/after are retained. ET_EXEC and zero load bias
are additionally required. No device or native call is made here.
"""
from hashlib import sha256
import json
import re

PARENT_READER_SHA256 = '80e16dceda0f35e1234540d2f2f7f3bb69020c0ce046adcc378ca13337d2f028'

FINITE_SCENARIO = {'bytes': 238784,
    'sha256': '00341804d12124dd8778e1ce3cdccd8fff7c5876780738673202f3c70dc22fd0'}

FINITE_PREFIX = {'bytes': 1728,
    'sha256': '041afe4a6a3caf6268b44ae4108f0cde4f8b5563fbd4fb75e3c27a97f6247d6f'}

def need(ok, why):
    if not ok:
        raise ValueError('Android device readback: ' + why)

def integer(value, low=0, high=(1 << 63) - 1):
    need(type(value) is int and low <= value <= high, 'exact bounded integer')
    return value

def pin(raw):
    need(type(raw) is bytes, 'immutable full bytes')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}

def document(raw, limit=4 << 20):
    need(type(raw) is bytes and 0 < len(raw) <= limit, 'bounded complete JSON')
    def pairs(items):
        value = {}
        for k, v in items:
            need(k not in value, 'duplicate JSON member')
            value[k] = v
        return value
    def constant(_):
        raise ValueError('nonfinite JSON')
    value = json.loads(raw, object_pairs_hook=pairs, parse_constant=constant)
    need(type(value) is dict, 'JSON object')
    return value

CHILD_INTS = ('elf_type pid ppid byte size page_size parent_death_signal payload_bytes payload_address entry_address '
              'load_bias payload_vaddr payload_file_offset mapping_start mapping_end mapping_file_offset device '
              'inode file_bytes mapped_address_space_bytes_before_readback').split()

CHILD_BOOLS = ('finite readback_before_entry readback_after_entry').split()

CHILD_LISTS = ('resource_before resource_after cpu_limit_seconds address_space_limit_bytes core_limit_bytes').split()

CHILD_STRINGS = ('kind machine protection payload_before_hex payload_after_hex digest').split()

OWNER_INTS = ('pid child_pid returncode wall_limit_ns work_limit_ns cleanup_reserve_ns started_ns work_deadline_ns '
              'overall_deadline_ns wall_ns wait_errno user_cpu_us system_cpu_us peak_rss_bytes').split()

OWNER_SIGNED = ('group_kill_result pid_kill_result group_probe_result').split()

OWNER_BOOLS = ('timed_out child_reaped observed_echild process_group_empty cleanup_complete '
               'cleanup_within_deadline kill_attempted pid_kill_attempted').split()

def native_records_linux(raw, image, *, byte_value, size, finite=False):
    need(type(finite) is bool, 'explicit finite scope')
    need(type(image) is dict and image['elf_type'] == 2 and image['machine'] == 183, 'explicit static Linux AArch64 image')
    integer(byte_value, 0, 255); integer(size, 0, 1024)
    need(type(raw) is bytes and 0 < len(raw) <= 1 << 20 and raw.endswith(b'\n'), 'complete native stdout')
    lines = raw[:-1].split(b'\n')
    if finite:
        need(len(lines) == 39 and pin(b'\n'.join(lines[:37]) + b'\n') == FINITE_PREFIX,
             'exact original 36 case lines and resource line before child and owner')
        lines = lines[37:]
    need(len(lines) == 2, 'exact child and owner records')
    child, owner = map(document, lines)
    need(set(child) == set(CHILD_INTS + CHILD_BOOLS + CHILD_LISTS + CHILD_STRINGS), 'closed child fields')
    need(set(owner) == set(OWNER_INTS + OWNER_SIGNED + OWNER_BOOLS + ['kind', 'status']), 'closed owner fields')
    for k in CHILD_INTS:
        integer(child[k])
    for k in OWNER_INTS:
        integer(owner[k])
    for k in OWNER_SIGNED:
        integer(owner[k], -(1 << 63))
    for k in CHILD_BOOLS:
        need(type(child[k]) is bool, 'child boolean type')
    for k in OWNER_BOOLS:
        need(type(owner[k]) is bool, 'owner boolean type')
    for k in CHILD_LISTS:
        need(type(child[k]) is list, 'complete limit/counter list')
        for value in child[k]:
            integer(value)
    need(child['elf_type'] == 2 and child['load_bias'] == 0, 'ET_EXEC and exact zero loaded bias')
    need(child['kind'] == 'child' and child['machine'] == 'aarch64' and owner['kind'] == 'owner'
         and owner['status'] == 'PASS_CHILD' and child['pid'] > 0 and owner['pid'] > 0
         and child['pid'] == owner['child_pid'] and child['ppid'] == owner['pid']
         and child['pid'] != owner['pid'] and child['parent_death_signal'] == 9, 'actual owner/child identity')
    need(child['finite'] is finite and child['byte'] == byte_value and child['size'] == size,
         'exact selected input and finite domain')
    need(not finite or (byte_value, size) == (0, 0), 'finite invocation input')
    need(child['cpu_limit_seconds'] == [2, 2] and child['address_space_limit_bytes'] == [268435456] * 2
         and child['core_limit_bytes'] == [0, 0], 'original hard and soft limits')
    need(owner['returncode'] == 0 and owner['timed_out'] is False and owner['wait_errno'] == 0
         and owner['wall_limit_ns'] == 3000000000 and owner['work_limit_ns'] == 2750000000
         and owner['cleanup_reserve_ns'] == 250000000
         and owner['work_deadline_ns'] - owner['started_ns'] == 2750000000
         and owner['overall_deadline_ns'] - owner['started_ns'] == 3000000000
         and owner['wall_ns'] <= 3000000000 and owner['group_probe_result'] == -3,
         'original absolute native deadline and process-group closure')
    need(all(owner[k] is True for k in ['child_reaped', 'observed_echild', 'process_group_empty',
                                       'cleanup_complete', 'cleanup_within_deadline']), 'actual terminal cleanup')
    need(owner['kill_attempted'] is False and owner['pid_kill_attempted'] is False
         and owner['group_kill_result'] == owner['pid_kill_result'] == 0, 'ordinary completed native call')
    page = child['page_size']
    need(4096 <= page <= 65536 and page & (page - 1) == 0, 'actual native page size')
    need(child['readback_before_entry'] is True and child['readback_after_entry'] is True
         and child['protection'] == 'r-xp' and child['payload_bytes'] == image['payload_bytes']
         and child['payload_vaddr'] == image['payload_vaddr']
         and child['payload_file_offset'] == image['payload_file_offset']
         and child['payload_address'] == child['load_bias'] + image['payload_vaddr']
         and child['entry_address'] == child['load_bias'] + image['public_entry_vaddrs']['digest']
         and child['file_bytes'] == image['final_elf']['bytes'] and child['inode'] > 0
         and child['payload_file_offset'] == child['mapping_file_offset'] + child['payload_address'] - child['mapping_start']
         and child['mapped_address_space_bytes_before_readback'] <= 268435456
         and child['mapping_start'] <= child['payload_address']
         and child['payload_address'] + image['payload_bytes'] <= child['mapping_end'], 'complete original loaded ELF range')
    for k in ('payload_before_hex', 'payload_after_hex'):
        need(type(child[k]) is str and re.fullmatch('[0-9a-f]{' + str(image['payload_bytes'] * 2) + '}', child[k]),
             'whole canonical payload hex')
    before, after = bytes.fromhex(child['payload_before_hex']), bytes.fromhex(child['payload_after_hex'])
    need(before == after and sha256(before).hexdigest() == image['payload_sha256'], 'whole loaded bytes before/after')
    rb, ra = child['resource_before'], child['resource_after']
    need(rb == [0] * 5 and len(ra) == 5 and ra[:4] == [104 if finite else (12 if size else 8)] * 2 + [0, 0]
         and 1 <= ra[4] <= 8, 'original counters; no reset or leak compensation')
    expected = '0' * 64 if finite else sha256(bytes([byte_value]) * size).hexdigest()
    need(child['digest'] == expected, 'all finite cases or complete independent SHA')
    checked = {'native_stdout': pin(raw), 'child': child, 'owner': owner,
            'business_word_calls': 36 if finite else 4, 'finite': finite,
            'complete_loaded_bytes': pin(before), 'whole_original_deadline': True}
    if finite:
        checked['original_finite_observations'] = {'prefix': dict(FINITE_PREFIX),
            'scenario': dict(FINITE_SCENARIO), 'cases': 36, 'counters': [104, 104, 0, 0],
            'all_original_lines_retained': True}
    return checked

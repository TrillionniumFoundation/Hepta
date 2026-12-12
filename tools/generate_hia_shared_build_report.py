"""Author the standalone direct shared-library build receipt in HIA.

The input receipt was produced by the admitted direct-object compiler. The
linker and independent inventory owner provide the final extent, digests and
import set. They are never inferred from the earlier relocatable artifact.
"""
from __future__ import annotations

import ast
from hashlib import sha256
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import compact_authoring_cfg, total_scalar_functions
from tools import generate_hia_verified_register_report as register
from tools.generate_hia_worker_request import WorkerRequestBuilder

SOURCE_PATH = 'examples/hia_bootstrap/core_cli/shared_build_report.hepta'
MAGIC = b'HIASBR01'
VERIFIED_MAGIC = b'HIASBR02'
CHECKED_MAGIC = b'HIASBR03'
INPUT_ERROR_MAGIC = b'HIAIOER1'
PROOF_MAGIC = b'HIAPRR01'
EXPORT_MAGIC = b'HIASEX01'
EXPORT_NAMES_MAGIC = b'HIASEN01'
PLAN_QUALIFIED_MAGIC = b'HIAEVQ01'
PLAN_NORMALIZED_MAGIC = b'HIAEVQ02'
PLAN_REGISTER_MAGIC = b'HIAEVQ03'
SYMBOL_MAGIC = b'HIAELFA2'
ELF_MAGIC = b'\x7fELF\x02\x01\x01\x00'
SYMBOL_WORK = 16 + 65536 * 24
SYMBOL_HEAD = 64 + 128 * 16
EXPECTED_WORK = SYMBOL_WORK + 8 + 128 * 520
# Stable bit positions for the finite ABI allowlist in its public sort order.
IMPORTS = ('_ITM_deregisterTMCloneTable', '_ITM_registerTMCloneTable',
           '__cxa_finalize', '__gmon_start__', 'abort', 'calloc', 'free',
           'malloc', 'memcpy', 'memmove', 'memset')
MEMBERS = ('artifact_bytes', 'artifact_sha256', 'binary_inventory', 'exports', 'kind', 'toolchain')

SOURCE = r'''
def shared_report(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    n = length(s)
    if n < 8:
        return 4294967293
    magic = word_load(s, 0)
    if magic == DESCRIPTOR_INPUT_MAGIC:
        if n != 16:
            return 4294967293
        fd = 0
        i = 8
        while i < n:
            digit = byte(s, i)
            if digit >= 48 and digit <= 57:
                digit = digit - 48
            elif digit >= 97 and digit <= 102:
                digit = digit - 87
            else:
                return 4294967293
            fd = (fd << 4) | digit
            i = i + 1
        if fd < 3 or fd > 2147483647:
            return 4294967293
        return fd
    if magic == SOURCE_IO_MAGIC:
        if n != 24 or length(o) < 256:
            return 4294967293
        observation = word_load(s, 8)
        mode = word_load(s, 16)
        at = input_error_start(o, 0)
        if observation == 2:
            if (mode & 61440) == 16384:
                at = input_read_error(o, at)
            else:
                at = input_file_limit(o, at)
        else:
            if mode != 0:
                return 4294967293
            if observation == 1:
                at = input_read_error(o, at)
            else:
                if observation != 3:
                    return 4294967293
                at = input_stream_limit(o, at)
        return input_error_end(o, at)
    if magic == PLAN_QUALIFIED_INPUT_MAGIC or magic == PLAN_NORMALIZED_INPUT_MAGIC or magic == PLAN_REGISTER_INPUT_MAGIC:
        return planned_report(s, o, choose(magic == PLAN_QUALIFIED_INPUT_MAGIC, 80, 144))
    if magic == REGISTER_BUILD_INPUT:
        return register_build_report(s, o, w)
    if magic == ELF_INPUT_MAGIC:
        if length(w) == 8 and word_load(w, 0) == REGISTER_OBJECT_INPUT:
            return register_object(s, o)
        return linked_import_mask(s, w)
    if magic == SIMD_PROOF_INPUT_MAGIC:
        return simd_build_report(s, o, w)
    if magic == PROOF_INPUT_MAGIC:
        return admit_proof(s, w)
    if magic == EXPORT_NAMES_INPUT_MAGIC:
        # Use the same ELF inventory request for exports admitted directly
        # from the verified Core when there is no object-build report.
        if n < 10 or n > 65930 or byte(s, 8) != 91 or byte(s, n - 1) != 93:
            return 4294967293
        extent = expected_exports(s, o, 9, n - 1)
        if extent == EXPECTED_WORK_BYTES:
            sort_export_names(o)
        return extent
    checked = magic == CHECKED_INPUT_MAGIC
    proven = checked or magic == VERIFIED_INPUT_MAGIC
    if proven:
        extra = choose(checked, 160, 40)
        if n < 92 + extra:
            return 4294967293
        n = n - extra
        if checked:
            selection = word_load(s, n + 40)
            shape = selection & 255
            if (shape != 0 and shape != 1 and shape != 3) or (selection >> 8) > 12:
                return 4294967293
            if word_load(s, n + 48) > 6 or word_load(s, n + 56) == 0 or word_load(s, n + 56) > 1024:
                return 4294967293
        if word_load(s, n + 32) < 1 or word_load(s, n + 32) > 6:
            return 4294967293
    if n < 92 or n > 262232 or length(w) < 96:
        return 4294967293
    if not proven and magic != REPORT_MAGIC and magic != EXPORT_INPUT_MAGIC:
        return 4294967293
    if byte(s, 88) != 123 or byte(s, 89) != 10 or byte(s, n - 2) != 125 or byte(s, n - 1) != 10:
        return 4294967293
    if magic != EXPORT_INPUT_MAGIC and (word_load(s, 8) < 64 or word_load(s, 8) > 67108864 or word_load(s, 16) > 2047):
        return 4294967293
    # Each exact member must occur once. Record its original span before
    # emitting any bytes so a malformed receipt cannot produce partial JSON.
    slot = 0
    while slot < 96:
        word_store(w, slot, 0)
        slot = slot + 8
    cursor = 90
    while cursor < n - 2:
        if n - cursor < 5 or byte(s, cursor) != 32 or byte(s, cursor + 1) != 32 or byte(s, cursor + 2) != 34:
            return 4294967293
        end = member_end(s, cursor, n)
        if end == 0:
            return 4294967293
        field = member(s, cursor)
        if field != 0:
            slot = (field - 1) * 16
            if word_load(w, slot) != 0:
                return 4294967293
            word_store(w, slot, cursor)
            word_store(w, slot + 8, end)
        cursor = end
    slot = 0
    while slot < 96:
        if word_load(w, slot) == 0:
            return 4294967293
        slot = slot + 16
    if word_load(w, 72) - word_load(w, 64) != OBJECT_LINE_SIZE:
        return 4294967293
    if object_line(s, word_load(w, 64)) == 0 or toolchain_line(s, word_load(w, 80)) == 0:
        return 4294967293
    if word_load(w, 88) - word_load(w, 80) != TOOLCHAIN_LINE_SIZE:
        return 4294967293
    start = word_load(w, 48) + EXPORT_PREFIX_SIZE
    end = word_load(w, 56)
    if end - start < 4 or byte(s, start) != 91 or byte(s, end - 3) != 93 or byte(s, end - 2) != 44:
        return 4294967293
    if magic == EXPORT_INPUT_MAGIC:
        return expected_exports(s, o, start + 1, end - 3)
    if length(o) < n - 88 + 2 * (end - start) + 4096:
        return 4294967294

    if checked and length(o) < 2 * (n + 2 * (end - start)) + 8192:
        return 4294967294
    at = copy(s, o, 88, 90, 0)
    if checked:
        at = checked_metadata(s, o, at, n)
        at = checked_compilation_start(o, at)
        at = shared_fields(s, o, w, at, n, proven, False)
        at = checked_compilation_end(o, at)
    at = shared_fields(s, o, w, at, n, proven, checked)
    return copy(s, o, n - 2, n, at)

def shared_fields(s:readbuf, o:mutbuf, w:mutbuf, at:u64, n:u64, proven:bool, outer:bool) -> u64:
    cursor = 90
    while cursor < n - 2:
        end = member_end(s, cursor, n)
        field = member(s, cursor)
        if field == 1:
            at = bytes_prefix(o, at)
            at = decimal(o, at, word_load(s, 8))
            at = comma_line(o, at)
        elif field == 2:
            at = artifact_hash_prefix(o, at)
            at = digest(s, o, at, 24)
            at = quoted_comma_line(o, at)
        elif field == 3:
            at = inventory(s, o, w, at, proven)
        elif field == 5:
            at = shared_kind(o, at)
        elif field == 6:
            if proven:
                at = proof_prefix(o, at)
                at = decimal(o, at, word_load(s, n + 32))
                at = proof_hash_prefix(o, at)
                at = digest(s, o, at, n)
                at = proof_suffix(o, at)
            at = linker_prefix(o, at)
            at = digest(s, o, at, 56)
            if proven:
                at = verified_linker_suffix(o, at)
            else:
                at = linker_suffix(o, at)
        elif outer and has_checked_schema(s, cursor) != 0:
            at = checked_schema(o, at)
        elif outer and has_checked_status(s, cursor) != 0:
            at = checked_status(o, at)
        elif outer and has_checked_claims(s, cursor) != 0:
            at = checked_claims(o, at)
        else:
            at = copy(s, o, cursor, end, at)
        cursor = end
    return at

# The plan authorization is independent of the emitted object and belongs
# to the same sealed descriptor the build adapter used for block selection.
@SIMD_REPORT@

@CHECKED_REPORT@

@REGISTER_REPORT@

def planned_report(s:readbuf, o:mutbuf, prefix:u64) -> u64:
    n = length(s)
    if n < prefix + 4 or n - prefix > 1048576 or word_load(s, 8) != 0:
        return 4294967293
    if byte(s, prefix) != 123 or byte(s, prefix + 1) != 10 or byte(s, n - 2) != 125 or byte(s, n - 1) != 10:
        return 4294967293
    digit_at = 16
    while digit_at < prefix:
        digit = byte(s, digit_at)
        if (digit < 48 or digit > 57) and (digit < 97 or digit > 102):
            return 4294967293
        digit_at = digit_at + 1
    if checked_wrapper_prefix(s, prefix + 2) != 0:
        return bind_checked_plan(s, o, prefix)
    if length(o) < n - prefix + 62:
        return 4294967294
    at = prefix + 2
    location = 0
    while at < n - 2:
        end = member_end(s, at, n)
        if end == 0:
            return 4294967293
        if end - at >= PLAN_MEMBER_PREFIX and plan_member(s, at) != 0:
            if location != 0 or end - at != PLAN_NULL_SIZE or plan_null(s, at + PLAN_MEMBER_PREFIX) == 0:
                return 4294967293
            location = at + PLAN_MEMBER_PREFIX
        at = end
    if location == 0:
        return 4294967293
    cursor = copy(s, o, prefix, location, 0)
    store(o, cursor, 34)
    cursor = copy(s, o, prefix - 64, prefix, cursor + 1)
    store(o, cursor, 34)
    return copy(s, o, location + 4, n, cursor + 1)


def bind_checked_plan(s:readbuf, o:mutbuf, prefix:u64) -> u64:
    n = length(s)
    if length(o) < n - prefix + 124:
        return 4294967294
    # Track the two authenticated fields independently. Quotes and escaped
    # characters in an output path cannot introduce a member or end an object.
    depth = 0
    quoted = False
    escaped = False
    compilation = False
    found_compilation = False
    inner = 0
    outer = 0
    cursor = prefix
    while cursor < n:
        ch = byte(s, cursor)
        if quoted:
            if escaped:
                escaped = False
            elif ch == 92:
                escaped = True
            elif ch == 34:
                quoted = False
        elif ch == 34:
            quoted = True
        elif ch == 123 or ch == 91:
            depth = depth + 1
        elif ch == 125 or ch == 93:
            if depth == 0:
                return 4294967293
            if compilation and depth == 2:
                compilation = False
            depth = depth - 1
        elif ch == 10 and cursor + 1 < n:
            field = cursor + 1
            if depth == 1 and has_compilation_object(s, field) != 0:
                if found_compilation:
                    return 4294967293
                found_compilation = True
                compilation = True
            elif (depth == 1 or (compilation and depth == 2)) and plan_member(s, field) != 0:
                slot = field + PLAN_MEMBER_PREFIX
                if plan_null(s, slot) == 0:
                    return 4294967293
                if depth == 1:
                    if outer != 0:
                        return 4294967293
                    outer = slot
                else:
                    if inner != 0:
                        return 4294967293
                    inner = slot
        cursor = cursor + 1
    if depth != 0 or quoted or inner == 0 or outer <= inner + 4:
        return 4294967293
    at = copy(s, o, prefix, inner, 0)
    at = quoted_plan_hash(s, o, prefix, at)
    at = copy(s, o, inner + 4, outer, at)
    at = quoted_plan_hash(s, o, prefix, at)
    return copy(s, o, outer + 4, n, at)

def quoted_plan_hash(s:readbuf, o:mutbuf, prefix:u64, at:u64) -> u64:
    store(o, at, 34)
    at = copy(s, o, prefix - 64, prefix, at + 1)
    store(o, at, 34)
    return at + 1

def admit_proof(s:readbuf, w:mutbuf) -> u64:
    if length(s) < 464 or length(s) > 2097152 or length(w) != 32:
        return 0
    profile = word_load(s, 16)
    if word_load(s, 8) != 1 or profile < 1 or profile > 6 or word_load(s, 40) != 5:
        return 0
    offset = 0
    while offset < 32:
        if word_load(s, 144 + offset) != word_load(w, offset):
            return 0
        offset = offset + 8
    return profile

def expected_exports(s:readbuf, o:mutbuf, start:u64, end:u64) -> u64:
    # Output is the independently defined ELF inventory work request.
    if length(o) != EXPECTED_WORK_BYTES:
        return 4294967294
    at = skip_space(s, start, end)
    count = 0
    while at < end:
        if count == 128 or byte(s, at) != 34:
            return 4294967293
        begin = at + 1
        at = begin
        while at < end and byte(s, at) != 34:
            value = byte(s, at)
            letter = value == 95 or (value >= 65 and value <= 90) or (value >= 97 and value <= 122)
            digit = value >= 48 and value <= 57
            if not letter and (at == begin or not digit):
                return 4294967293
            at = at + 1
        size = at - begin
        if at == end or size == 0 or size > 512:
            return 4294967293
        slot = SYMBOL_WORK_BYTES + 8 + count * 520
        word_store(o, slot, size)
        copy(s, o, begin, at, slot + 8)
        count = count + 1
        at = skip_space(s, at + 1, end)
        if at < end:
            if byte(s, at) != 44:
                return 4294967293
            at = skip_space(s, at + 1, end)
            if at == end:
                return 4294967293
    word_store(o, 0, SYMBOL_MODE_MAGIC)
    word_store(o, SYMBOL_WORK_BYTES, count)
    return EXPECTED_WORK_BYTES

def sort_export_names(o:mutbuf) -> u64:
    # The inventory expects strictly ordered names. Move entire fixed-size
    # records without dropping or merging any entry: duplicates still refuse.
    first = SYMBOL_WORK_BYTES + 8
    end = first + 520 * word_load(o, SYMBOL_WORK_BYTES)
    at = first + 520
    while at < end:
        current = at
        while current > first and name_before(o, current, current - 520):
            index = 0
            previous = current - 520
            while index < 520:
                value = word_load(o, previous + index)
                word_store(o, previous + index, word_load(o, current + index))
                word_store(o, current + index, value)
                index = index + 8
            current = previous
        at = at + 520
    return 0

def name_before(o:mutbuf, left:u64, right:u64) -> bool:
    first = word_load(o, left)
    second = word_load(o, right)
    index = 0
    while index < first and index < second:
        a = byte(o, left + 8 + index)
        b = byte(o, right + 8 + index)
        if a != b:
            return a < b
        index = index + 1
    return first < second

def skip_space(s:readbuf, at:u64, end:u64) -> u64:
    while at < end:
        value = byte(s, at)
        if value != 32 and value != 10:
            return at
        at = at + 1
    return at

def linked_import_mask(s:readbuf, w:mutbuf) -> u64:
    extent = length(w)
    if extent < SYMBOL_HEADER_BYTES or word_load(w, 0) != 0 or word_load(w, 16) != 1:
        return 4294967293
    count = word_load(w, 8)
    if count > 65536 or extent != SYMBOL_HEADER_BYTES + 24 * count:
        return 4294967293
    mask = 0
    row = SYMBOL_HEADER_BYTES
    while row < extent:
        kind = word_load(w, row + 16)
        if kind == 0:
            start = word_load(w, row)
            size = word_load(w, row + 8)
            if size == 0 or start >= length(s) or size >= length(s) - start:
                return 4294967293
            if byte(s, start + size) != 0:
                return 4294967293
            bit = import_bit(s, start, size)
            if bit == 0 or mask & bit != 0:
                return 4294967293
            mask = mask | bit
        elif kind != 1:
            return 4294967293
        row = row + 24
    return mask + 1

def member_end(s:readbuf, start:u64, n:u64) -> u64:
    cursor = start
    while cursor < n - 2:
        if byte(s, cursor) == 10:
            next = cursor + 1
            if next == n - 2:
                return next
            if n - next >= 3 and byte(s, next) == 32 and byte(s, next + 1) == 32 and byte(s, next + 2) == 34:
                return next
        cursor = cursor + 1
    return 0

def inventory(s:readbuf, o:mutbuf, w:mutbuf, at:u64, proven:bool) -> u64:
    at = inventory_prefix(o, at)
    if proven:
        at = claim_true(o, at)
    else:
        at = claim_false(o, at)
    at = inventory_claims_suffix(o, at)
    start = word_load(w, 48) + EXPORT_PREFIX_SIZE
    end = word_load(w, 56) - 2
    while start < end:
        value = byte(s, start)
        store(o, at, value)
        at = at + 1
        if value == 10:
            store(o, at, 32)
            store(o, at + 1, 32)
            at = at + 2
        start = start + 1
    at = inventory_middle(o, at)
    mask = word_load(s, 16)
    if mask != 0:
        at = import_list(o, at, mask)
    return inventory_suffix(o, at)

def copy(s:readbuf, o:mutbuf, start:u64, end:u64, at:u64) -> u64:
    while start < end:
        store(o, at, byte(s, start))
        at = at + 1
        start = start + 1
    return at

def decimal(o:mutbuf, at:u64, value:u64) -> u64:
    place = 1
    while place <= value // 10:
        place = place * 10
    while place != 0:
        store(o, at, 48 + value // place)
        at = at + 1
        value = value % place
        place = place // 10
    return at

def digest(s:readbuf, o:mutbuf, at:u64, offset:u64) -> u64:
    i = 0
    while i < 32:
        value = byte(s, offset + i)
        store(o, at, hex_digit(value >> 4))
        store(o, at + 1, hex_digit(value & 15))
        at = at + 2
        i = i + 1
    return at

def hex_digit(digit:u64) -> u64:
    return choose(digit < 10, digit + 48, digit + 87)

def append_word(o:mutbuf, at:u64, word:u64, size:u64) -> u64:
    index = 0
    while index < size:
        store(o, at + index, word >> (8 * index) & 255)
        index = index + 1
    return at + size
'''

INPUT_ERROR_LITERALS = {
    'input_error_start': '{\n  "diagnostics": [\n    {\n      "code": "E_DRIVER",\n      "message": "E_HIA_EDIT: ',
    'input_error_end': '",\n      "phase": "driver"\n    }\n  ],\n  "ok": false,\n  "status": "error"\n}\n',
    'input_read_error': 'cannot read ordinary input',
    'input_file_limit': 'input must be a bounded ordinary file',
    'input_stream_limit': 'input exceeds byte limit',
}

LITERALS = {
    'checked_schema': '  "schema": "hepta.hia.safe-core-build.v1",\n',
    'checked_status': '  "status": "smt_validated_not_executed",\n',
    'checked_compilation_start': '  "compilation": {\n',
    'checked_compilation_end': '  },\n',
    'checked_claims': '  "claims": {"acyclic_model_termination_checked":true,"all_input_refinement_in_independent_model":true,"core_abort_and_foreign_memory_effects_preserved":true,"exact_final_image_and_relocations_bound":true,"foreign_memory_access_bounds_checked":true,"foreign_pointer_provenance_or_liveness_proved":false,"machine_checked_isa_refinement_proved":false,"python_checker_soundness_proved":false,"serialized_receipt_authorizes_execution":false,"sysv_saved_registers_and_stack_checked":true,"timing_or_side_channels_proved":false,"whole_language_soundness_proved":false},\n',
    'bytes_prefix': '  "artifact_bytes": ',
    'artifact_hash_prefix': '  "artifact_sha256": "',
    'comma_line': ',\n',
    'quoted_comma_line': '",\n',
    'shared_kind': '  "kind": "shared",\n',
    'linker_prefix': ('  "toolchain": {\n    "default_target": "elf_x86_64",\n'
                      '    "mode": "hia",\n    "path": null,\n'
                      '    "role": "link_generated_object_only",\n    "sha256": "'),
    'linker_suffix': '",\n    "version": "hia-elf-shared-linker.v1"\n  }\n',
    'verified_linker_suffix': '",\n    "version": "hia-direct-scalar-linkage.v1"\n  }\n',
    'proof_prefix': ('  "machine_proof": {\n    "obligations_proven": 5,\n'
                     '    "profile": '),
    'proof_hash_prefix': ',\n    "receipt_sha256": "',
    'proof_suffix': ('",\n    "schema": "hepta.hia.supplied-safe-core-proof.v1"\n  },\n'),
    'inventory_prefix': ('  "binary_inventory": {\n'
                         '    "claims": {\n      "backend_refinement_proven": '),
    'claim_false': 'false,\n',
    'claim_true': 'true,\n',
    'inventory_claims_suffix': ('      "binary_abi_observed": true,\n      "native_execution_proven": false,\n'
                         '      "whole_language_memory_safety_proven": false\n    },\n'
                         '    "dynamic_exports": '),
    'inventory_middle': (',\n    "format": "ELF64",\n    "kind": "ET_DYN",\n'
                         '    "machine": 62,\n    "schema": "hepta.elf-shared-abi.v1",\n'
                         '    "source_exports_rechecked": true,\n    "unresolved_imports": ['),
    'inventory_suffix': ']\n  },\n',
    'import_first': '\n      ',
    'import_rest': ',\n      ',
    'import_end': '\n    ',
}

OBJECT_LINE = '  "kind": "object",\n'
TOOLCHAIN_LINE = '  "toolchain": null\n'
PLAN_MEMBER = '  "machine_plan_sha256": '
PLAN_NULL = 'null,\n'


def literal_appends(raw, *, indent='    ', compact_literals=True):
    """Share fixed HIA call sequences without changing byte-store semantics."""
    lines = []
    start = 0
    if compact_literals:
        for count in (8, 4, 2):
            extent = count * 8
            while len(raw) - start >= extent:
                words = [str(int.from_bytes(raw[offset:offset + 8], 'little'))
                         for offset in range(start, start + extent, 8)]
                lines.append(f'{indent}at = append_words_{count}(o, at, ' + ', '.join(words) + ')')
                start += extent
        if 8 < len(raw) - start < 16:
            first = int.from_bytes(raw[start:start + 8], 'little')
            tail = raw[start + 8:]
            lines.append(f'{indent}at = append_word_tail(o, at, {first}, '
                         f"{int.from_bytes(tail, 'little')}, {len(tail)})")
            start = len(raw)
    for offset in range(start, len(raw), 8):
        part = raw[offset:offset + 8]
        lines.append(f"{indent}at = append_word(o, at, {int.from_bytes(part, 'little')}, {len(part)})")
    return lines


def append_function(name, literal, *, compact_literals=True):
    source = f'\ndef {name}(o:mutbuf, at:u64) -> u64:\n'
    raw = literal.encode('ascii')
    source += ''.join(line + '\n' for line in literal_appends(raw, compact_literals=compact_literals))
    return source + '    return at\n'


def match_function(name, literal):
    raw = literal.encode('ascii')
    source = f'\ndef {name}(s:readbuf, at:u64) -> u64:\n'
    source += f'    if length(s) - at < {len(raw)}:\n        return 0\n'
    # Bounds were checked once. Compare each complete word and then its tail.
    words_end = len(raw) - len(raw) % 8
    for offset in range(0, words_end, 8):
        word = int.from_bytes(raw[offset:offset + 8], 'little')
        source += f'    if word_load(s, at + {offset}) != {word}:\n        return 0\n'
    for offset in range(words_end, len(raw)):
        source += f'    if byte(s, at + {offset}) != {raw[offset]}:\n        return 0\n'
    return source + '    return 1\n'


SIMD_REPORT = r'''
def simd_build_report(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) != 464 or length(w) != 65536 or length(o) < 32768:
        return 0
    isa = word_load(s, 16)
    kind = word_load(s, 24)
    n = word_load(s, 64)
    path = word_load(w, 120)
    size = word_load(w, 64)
    offset = word_load(s, 48)
    span = word_load(s, 56)
    if word_load(s, 8) != 1 or isa < 1 or isa > 3 or kind < 1 or kind > 3 or n < 1 or n > 128 or path > 4095:
        return 0
    if word_load(w, 72) != kind or word_load(w, 80) != isa or word_load(s, 32) != (8 << isa) or word_load(s, 40) != 4:
        return 0
    if word_load(s, 72) != 0 or span == 0 or offset > size or span > size - offset:
        return 0
    i = 0
    while i < 32:
        if byte(s, 144 + i) != byte(w, i):
            return 0
        i = i + 1
    at = simd_observed_fields(w, o, 0, kind, isa)
    if at == 0:
        return 0
    at = decimal(o, at, size)
    LIT(',"artifact_sha256":"')
    at = digest(s, o, at, 144)
    LIT('","object_sha256":"')
    at = digest(s, o, at, 112)
    LIT('","text_sha256":"')
    at = digest(s, o, at, 176)
    LIT('","ok":true,"output":"')
    i = 0
    while i < path:
        ch = byte(w, 128 + i)
        if ch == 34 or ch == 92:
            store(o, at, 92)
            at = at + 1
        if ch < 32:
            LIT('\\u00')
            store(o, at, hex_digit(ch >> 4))
            store(o, at + 1, hex_digit(ch & 15))
            at = at + 2
        else:
            store(o, at, ch)
            at = at + 1
        i = i + 1
    LIT('","schema":"hepta.hia.verified-simd-build.v1","selected_strategy":"simd","simd_isa":"')
    at = simd_isa(o, at, isa)
    LIT('","simd_unroll":4,')
    if kind == 3:
        if isa == 1:
            LIT('"simd_copy_tail":"byte","simd_reduce_tail":null,')
        else:
            LIT('"simd_copy_tail":"endpoints-fast","simd_reduce_tail":null,')
    else:
        if isa == 1:
            LIT('"simd_copy_tail":null,"simd_reduce_tail":"byte",')
        else:
            LIT('"simd_copy_tail":null,"simd_reduce_tail":"bounded",')
    LIT('"runtime_solver_calls":0,"status":"validated_not_executed","exports":["')
    at = copy(s, o, 208, 208 + n, at)
    LIT('"],"source_identity":{"core_sha256":"')
    at = digest(s, o, at, 80)
    LIT('","verifier_sha256":"')
    at = simd_mut_digest(o, w, at, 88)
    LIT('"},"toolchain":{"mode":"hia","sha256":"')
    at = simd_mut_digest(o, w, at, 32)
    LIT('","role":"link_generated_object_only"},"validation":{"ok":true,"complete":true,"target_isa":"')
    at = simd_isa(o, at, isa)
    LIT('","required_cpu_features":[')
    if isa == 1:
        LIT('"sse2"')
    else:
        LIT('"avx"')
        if kind != 3:
            LIT(',"avx2"')
        if isa == 3:
            if kind == 1:
                LIT(',"avx512bw"')
            LIT(',"avx512f"')
    LIT('],"required_xcr0_mask":')
    at = decimal(o, at, choose(isa == 1, 0, choose(isa == 2, 6, 230)))
    LIT(',"kind":"')
    if kind == 1:
        LIT('sum_u8')
    elif kind == 2:
        LIT('all_zero_u8')
    else:
        LIT('copy_u8')
    LIT('","validation_mode":"closed_instruction_and_control_flow","native_execution_observed":false,"image_binding":{"function_text_offset":')
    at = decimal(o, at, offset)
    LIT(',"function_text_bytes":')
    at = decimal(o, at, span)
    LIT('}}}\n')
    return at

def simd_observed_fields(w:mutbuf, o:mutbuf, at:u64, kind:u64, isa:u64) -> u64:
    count = word_load(w, 4224)
    duration = word_load(w, 4232)
    reason = word_load(w, 4240)
    if count < 1 or count > 1024 or duration == 0 or reason < 1 or reason > 12:
        return 0
    if length(o) < 32768 + count * 200:
        return 0
    common = 127
    xcr0 = 18446744073709551615
    previous = 0
    i = 0
    while i < count:
        row = 4352 + i * 40
        cpu = word_load(w, row)
        if cpu >= 8192 or (i != 0 and cpu <= previous):
            return 0
        features = simd_cpu_features(w, row)
        if features == 0:
            return 0
        common = common & features
        xcr0 = xcr0 & word_load(w, row + 24)
        previous = cpu
        i = i + 1
    if isa >= 2 and ((common & 1) == 0 or (kind != 3 and (common & 2) == 0)):
        return 0
    if isa == 3 and ((common & 16) == 0 or (kind == 1 and (common & 4) == 0)):
        return 0
    LIT('{"cpu_admission":')
    at = simd_cpu_admission(w, o, at, count, common, xcr0)
    LIT(',"elapsed_seconds":')
    at = simd_seconds(o, at, duration)
    LIT(',"selection_refusals":[{"strategy":"scalar","reason":"E_HIA_VERIFIED_SCALAR: E_HIA_SAFE_CORE: borrowed range requires an exact extent and the u32 packed-result ABI"}],"artifact_bytes":')
    return at

def simd_cpu_features(w:mutbuf, row:u64) -> u64:
    maximum = word_load(w, row + 8)
    ecx = word_load(w, row + 16)
    xcr0 = word_load(w, row + 24)
    ebx = word_load(w, row + 32)
    if (maximum | ecx | ebx) > 4294967295:
        return 0
    features = 64
    if maximum >= 1 and (ecx & 469762048) == 469762048 and (xcr0 & 6) == 6:
        features = 65
        if maximum >= 7:
            features = features | (((ebx >> 5) & 1) << 1)
            if (xcr0 & 230) == 230 and (ebx & 65536) != 0:
                features = features | 16 | (((ebx >> 30) & 1) << 2) | (((ebx >> 17) & 1) << 3) | (((ebx >> 31) & 1) << 5)
    return features

def simd_seconds(o:mutbuf, at:u64, ns:u64) -> u64:
    at = decimal(o, at, ns // 1000000000)
    store(o, at, 46)
    at = at + 1
    frac = ns % 1000000000
    divisor = 100000000
    while divisor != 0:
        store(o, at, 48 + frac // divisor)
        at = at + 1
        frac = frac % divisor
        divisor = divisor // 10
    return at

def simd_cpu_admission(w:mutbuf, o:mutbuf, at:u64, n:u64, common:u64, xcr0:u64) -> u64:
    LIT('{"schema":"hepta.hia.fresh-x86-probe.v1","scope":"fresh observations for every CPU in the calling thread\\u0027s current affinity","probe_sha256":"')
    at = simd_mut_digest(o, w, at, 4248)
    LIT('","source_sha256":"SIMD_CAPTURE_SOURCE_SHA","affinity":[')
    i = 0
    while i < n:
        if i != 0:
            LIT(',')
        at = decimal(o, at, word_load(w, 4352 + i * 40))
        i = i + 1
    LIT('],"common_features":[')
    if (common & 1) != 0:
        LIT('"avx",')
    if (common & 2) != 0:
        LIT('"avx2",')
    if (common & 4) != 0:
        LIT('"avx512bw",')
    if (common & 8) != 0:
        LIT('"avx512dq",')
    if (common & 16) != 0:
        LIT('"avx512f",')
    if (common & 32) != 0:
        LIT('"avx512vl",')
    LIT('"sse2"],"common_xcr0":')
    at = decimal(o, at, xcr0)
    LIT(',"cpus":[')
    i = 0
    while i < n:
        if i != 0:
            LIT(',')
        row = 4352 + i * 40
        LIT('{"cpu":')
        at = decimal(o, at, word_load(w, row))
        LIT(',"raw":{"max_basic":')
        at = decimal(o, at, word_load(w, row + 8))
        LIT(',"leaf1_ecx":')
        at = decimal(o, at, word_load(w, row + 16))
        LIT(',"leaf7_ebx":')
        at = decimal(o, at, word_load(w, row + 32))
        LIT(',"xcr0_hi":')
        at = decimal(o, at, word_load(w, row + 24) >> 32)
        LIT(',"xcr0_lo":')
        at = decimal(o, at, word_load(w, row + 24) & 4294967295)
        LIT('}}')
        i = i + 1
    LIT(']}')
    return at

def simd_isa(o:mutbuf, at:u64, isa:u64) -> u64:
    if isa == 1:
        LIT('sse2')
    elif isa == 2:
        LIT('avx2')
    else:
        LIT('avx512')
    return at

def simd_mut_digest(o:mutbuf, w:mutbuf, at:u64, offset:u64) -> u64:
    i = 0
    while i < 32:
        value = byte(w, offset + i)
        store(o, at, hex_digit(value >> 4))
        store(o, at + 1, hex_digit(value & 15))
        at = at + 2
        i = i + 1
    return at
'''


CHECKED_REPORT = r'''
def checked_metadata(s:readbuf, o:mutbuf, at:u64, n:u64) -> u64:
    LIT('  "runtime_solver_calls":0,\n  "selected_strategy":"checked",\n  "selection_refusals":[')
    selection = word_load(s, n + 40)
    shape = selection & 255
    reason = selection >> 8
    if reason == 0 and shape == 3:
        reason = 3
    if reason != 0:
        at = scalar_selection_reason(o, at, reason)
    if shape == 1 or shape == 3:
        LIT('{"strategy":"simd","reason":"E_HIA_VERIFIED_SIMD: one primitive v8 Core function required"}')
    else:
        LIT('{"strategy":"simd","reason":"E_HIA_VERIFIED_SIMD: no matching verified byte kernel"}')
    LIT('],\n  "validation":')
    at = append_checked_validation(s, o, at, n)
    LIT(',\n')
    return at


def scalar_selection_reason(o:mutbuf, at:u64, reason:u64) -> u64:
    LIT('{"strategy":"scalar","reason":"E_HIA_VERIFIED_SCALAR: ')
    if reason == 1:
        LIT('operation requires the ordinary checked lowering')
    elif reason == 2:
        LIT('live values exceed the caller-saved register budget')
    elif reason == 3:
        LIT('only one straight-line block is supported')
    elif reason == 4:
        LIT('borrowed memory uses a separate kernel profile')
    elif reason == 5:
        LIT('loader and imported symbol names cannot be exported')
    elif reason == 6:
        LIT('a scalar return is required')
    elif reason == 7:
        LIT('CL shift needs a free caller-saved register budget')
    elif reason == 8:
        LIT('DIV divisor needs a free caller-saved register budget')
    elif reason == 9:
        LIT('DIV needs a free caller-saved register budget')
    elif reason == 10:
        LIT('MUL needs a free caller-saved register budget')
    elif reason == 11:
        LIT('checked range needs a free caller-saved register budget')
    elif reason == 12:
        LIT('checked cast needs a free caller-saved register budget')
    LIT('"},')
    return at

def append_checked_validation(s:readbuf, o:mutbuf, at:u64, n:u64) -> u64:
    LIT('{"schema":"hepta.hia.safe-core-machine-validation.v1","status":"smt_validated","ok":true,"complete":true,')
    LIT('"validation_mode":"independent_supplied_bytes","checker":{"implementation":"hia","receipt_sha256":"')
    at = digest(s, o, at, n)
    LIT('"},"source_identity":{"supplied_core_sha256":"')
    at = digest(s, o, at, n + 64)
    LIT('"},"image_binding":{"supplied_object_sha256":"')
    at = digest(s, o, at, n + 96)
    LIT('","final_image_sha256":"')
    at = digest(s, o, at, 24)
    LIT('","function_text_sha256":"')
    at = digest(s, o, at, n + 128)
    LIT('"},"model_counts":{"arguments":')
    at = decimal(o, at, word_load(s, n + 48))
    LIT(',"paths":')
    at = decimal(o, at, word_load(s, n + 56))
    LIT('},"obligations":[{"name":"caller_contract_nonvacuous","result":"sat"},')
    LIT('{"name":"machine_memory_access_bounds","result":"unsat"},')
    LIT('{"name":"sysv_stack_alignment_and_preservation","result":"unsat"},')
    LIT('{"name":"all_inputs_reach_a_terminal_model_outcome","result":"unsat"},')
    LIT('{"name":"core_to_final_image_return_abort_and_caller_bytes","result":"unsat"}],"unproved_obligations":[]}')
    return at
'''


def report_literals(template, *, compact_literals=True):
    lines = []
    for line in template.splitlines():
        expression = line.strip()
        if not expression.startswith('LIT('):
            lines.append(line)
            continue
        raw = ast.literal_eval(expression[4:-1]).encode('ascii')
        indent = line[:-len(line.lstrip())]
        lines.extend(literal_appends(raw, indent=indent, compact_literals=compact_literals))
    return '\n'.join(lines)


def source_program(*, compact_literals=True):
    capture = Path(__file__).with_name('hia_core_edit_build_object.S').read_bytes()
    hardware_report = SIMD_REPORT.replace('SIMD_CAPTURE_SOURCE_SHA', sha256(capture).hexdigest())
    source = (SOURCE.replace('@SIMD_REPORT@', report_literals(hardware_report, compact_literals=compact_literals))
              .replace('@CHECKED_REPORT@', report_literals(CHECKED_REPORT, compact_literals=compact_literals))
              .replace('@REGISTER_REPORT@', report_literals(register.source_program(), compact_literals=compact_literals))
              .replace('REGISTER_BUILD_INPUT', str(int.from_bytes(register.REPORT_MAGIC, 'little')))
              .replace('REGISTER_OBJECT_INPUT', str(int.from_bytes(register.OBJECT_REQUEST, 'little')))
              .replace('CHECKED_INPUT_MAGIC', str(int.from_bytes(CHECKED_MAGIC, 'little')))
              .replace('SIMD_PROOF_INPUT_MAGIC', str(int.from_bytes(b'HIASIMR1', 'little')))
              .replace('REPORT_MAGIC', str(int.from_bytes(MAGIC, 'little')))
              .replace('DESCRIPTOR_INPUT_MAGIC', str(int.from_bytes(b'HIAFD001', 'little')))
              .replace('SOURCE_IO_MAGIC', str(int.from_bytes(INPUT_ERROR_MAGIC, 'little')))
              .replace('VERIFIED_INPUT_MAGIC', str(int.from_bytes(VERIFIED_MAGIC, 'little')))
              .replace('PROOF_INPUT_MAGIC', str(int.from_bytes(PROOF_MAGIC, 'little')))
              .replace('PLAN_QUALIFIED_INPUT_MAGIC', str(int.from_bytes(PLAN_QUALIFIED_MAGIC, 'little')))
              .replace('PLAN_NORMALIZED_INPUT_MAGIC', str(int.from_bytes(PLAN_NORMALIZED_MAGIC, 'little')))
              .replace('PLAN_REGISTER_INPUT_MAGIC', str(int.from_bytes(PLAN_REGISTER_MAGIC, 'little')))
              .replace('EXPORT_INPUT_MAGIC', str(int.from_bytes(EXPORT_MAGIC, 'little')))
              .replace('EXPORT_NAMES_INPUT_MAGIC', str(int.from_bytes(EXPORT_NAMES_MAGIC, 'little')))
              .replace('ELF_INPUT_MAGIC', str(int.from_bytes(ELF_MAGIC, 'little')))
              .replace('SYMBOL_MODE_MAGIC', str(int.from_bytes(SYMBOL_MAGIC, 'little')))
              .replace('SYMBOL_WORK_BYTES', str(SYMBOL_WORK))
              .replace('SYMBOL_HEADER_BYTES', str(SYMBOL_HEAD))
              .replace('EXPECTED_WORK_BYTES', str(EXPECTED_WORK))
              .replace('OBJECT_LINE_SIZE', str(len(OBJECT_LINE)))
              .replace('PLAN_MEMBER_PREFIX', str(len(PLAN_MEMBER)))
              .replace('PLAN_NULL_SIZE', str(len(PLAN_MEMBER) + len(PLAN_NULL)))
              .replace('TOOLCHAIN_LINE_SIZE', str(len(TOOLCHAIN_LINE)))
              .replace('EXPORT_PREFIX_SIZE', str(len('  "exports": '))))
    for name, literal in LITERALS.items():
        source += append_function(name, literal, compact_literals=compact_literals)
    source += match_function('object_line', OBJECT_LINE)
    source += match_function('toolchain_line', TOOLCHAIN_LINE)
    for key in ('schema', 'status', 'claims'):
        source += match_function('has_checked_' + key, f'  "{key}": ')
    source += match_function('checked_wrapper_prefix', '  "runtime_solver_calls":0,\n  "selected_strategy":"checked",\n')
    source += match_function('has_compilation_object', LITERALS['checked_compilation_start'])
    source += match_function('plan_member', PLAN_MEMBER)
    source += match_function('plan_null', PLAN_NULL)
    for name in MEMBERS:
        source += match_function('has_' + name, f'  "{name}": ')
    source += '\ndef member(s:readbuf, at:u64) -> u64:\n'
    for index, name in enumerate(MEMBERS, 1):
        source += f'    if has_{name}(s, at) != 0:\n        return {index}\n'
    source += '    return 0\n'
    for index, symbol in enumerate(IMPORTS):
        source += append_function(f'import_{index}', f'"{symbol}"', compact_literals=compact_literals)
        source += match_function(f'has_import_{index}', symbol)
    source += '\ndef import_bit(s:readbuf, at:u64, size:u64) -> u64:\n'
    for index, symbol in enumerate(IMPORTS):
        source += (f'    if size == {len(symbol)} and has_import_{index}(s, at) != 0:\n'
                   f'        return {1 << index}\n')
    source += '    return 0\n'
    source += '\ndef import_list(o:mutbuf, at:u64, mask:u64) -> u64:\n    written = 0\n'
    for index, _ in enumerate(IMPORTS):
        source += (f'    if mask & {1 << index} != 0:\n'
                   '        if written == 0:\n            at = import_first(o, at)\n'
                   '        else:\n            at = import_rest(o, at)\n'
                   f'        at = import_{index}(o, at)\n        written = 1\n')
    source += '    return import_end(o, at)\n'
    for name, literal in INPUT_ERROR_LITERALS.items():
        source += append_function(name, literal, compact_literals=compact_literals)
    if compact_literals:
        # Keep every original call and its order, including the exact partial
        # write before a bounds trap. Ten parameters fit the existing sixteen-
        # parameter HIA envelope. Only repeated caller code is shared.
        for count in (8, 4, 2):
            parameters = ', '.join(f'word{i}:u64' for i in range(count))
            source += f'\n\ndef append_words_{count}(o:mutbuf, at:u64, {parameters}) -> u64:\n'
            for i in range(count):
                source += f'    at = append_word(o, at, word{i}, 8)\n'
            source += '    return at\n'
        source += '''\n\ndef append_word_tail(o:mutbuf, at:u64, first:u64, last:u64, size:u64) -> u64:
    at = append_word(o, at, first, 8)
    return append_word(o, at, last, size)
'''
    return source


class ReportBuilder(WorkerRequestBuilder):
    def expr(self, expression):
        if isinstance(expression, ast.UnaryOp) and isinstance(expression.op, ast.Not):
            return self.op('bool.not', [self.expr(expression.operand)], 'bool')
        if isinstance(expression, ast.BinOp) and isinstance(expression.op, (ast.FloorDiv, ast.Mod)):
            left, right = self.expr(expression.left), self.expr(expression.right)
            op = 'int.div.checked' if isinstance(expression.op, ast.FloorDiv) else 'int.rem.checked'
            return self.op(op, [left, right], 'u64')
        return super().expr(expression)


def document(*, compact_literals=True):
    nodes = ast.parse(source_program(compact_literals=compact_literals)).body
    names = {node.name: f'f{index}' for index, node in enumerate(nodes)}
    signatures = {node.name: ([arg.annotation.id for arg in node.args.args], node.returns.id)
                  for node in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = ReportBuilder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({'name': names[node.name], 'params': [builder.param(value) for value in builder.params],
                          'returns': [builder.returns], 'effects': ['read', 'write', 'trap'],
                          'entry': 'b0', 'blocks': builder.blocks})
    return compact_authoring_cfg({'schema': 'hepta.hia.program.v9',
                                 'module': 'shared_build_report', 'functions': functions})


if __name__ == '__main__':
    (Path(__file__).resolve().parents[1] / SOURCE_PATH).write_text(render_assembly(document()))

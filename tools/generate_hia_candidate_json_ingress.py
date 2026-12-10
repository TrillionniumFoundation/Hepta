"""Retain the Agent importer's byte, Unicode, and JSON-grammar refusals."""
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_artifact_publication import document
from tools.generate_hia_json_preflight import SOURCE as JSON_PREFLIGHT

SOURCE = Path("examples/hia_bootstrap/worker_candidate_json_ingress.hepta")
POLICY = """
# Private result word: 0 accepted, 1 encoding, 2 extent, 3 depth/nodes,
# 4 duplicate field, 32 + the established HIA JSON preflight reason.
def candidate_json(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(o) < 4194304 or length(w) < 4256:
        return 4294967293
    if length(s) > 8388608:
        put(o, 0, 2)
        return 8
    if utf8(s) == False:
        put(o, 0, 1)
        return 8
    put(w, 48, 262144)
    put(w, 56, 128)
    status = widen(preflight(s, o, w))
    if status == 3:
        return 4294967293
    if status == 1:
        status = 32 + get(w, 32)
    elif status == 2:
        status = 3
    put(o, 0, status)
    return 8

def utf8(s:readbuf) -> bool:
    # The previous bytes API checked the entire UTF-8 encoding before
    # examining any JSON token. Invalid bytes after a syntax error still win.
    index = 0
    while index < length(s):
        if byte(s, index) < 128:
            index = index + 1
        else:
            unit = decoded(s, index)
            if unit & 4294967295 == 1114113:
                return False
            index = unit >> 32
    return True

def widen(value:u32) -> u64:
    return value
"""


TYPED_SOURCE = SOURCE.with_name("worker_candidate_typed.hepta")

# This separate native owner preserves the raw JSON ingress owner's contract.
TYPED_POLICY = r'''
def candidate_typed(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 2 or length(s) > 196608 or length(o) < 4194304 or length(w) < 1048576:
        return INVALID
    init_literals(o)
    if length(s) >= 8:
        tag = word(s, 0)
        if tag == LIMIT_TAG and length(s) == 16:
            return error_frame(o, emit(o, 16, @limit_error))
        if tag == RESULT_TAG:
            return typed_result(s, o)
        if tag == EVIDENCE_TAG or tag == SUCCESS_TAG:
            return typed_observation(s, o)
    put(o, 48, 4096)
    put(o, 56, 32)
    if widen(decode_json(s, w, o)) >= 4294967292 or get(w, 64) != 5 or get(w, 96) != 2:
        return INVALID
    init_literals(o)
    product = 64 + get(w, 88) * 72
    nominal = 64 + get(w, product + 16) * 72
    return typed_authority(s, w, o, product, nominal)

def word(s:readbuf, at:u64) -> u64:
    value = 0
    index = 0
    while index < 8:
        value = value | (byte(s, at + index) << (index * 8))
        index = index + 1
    return value

def named(w:mutbuf, start:u64, size:u64, o:mutbuf, ref:u64) -> bool:
    if size != (ref & 4294967295):
        return False
    at = ref >> 32
    index = 0
    while index < size:
        if byte(w, start + index) != byte(o, at + index):
            return False
        index = index + 1
    return True

def text_is(w:mutbuf, node:u64, o:mutbuf, ref:u64) -> bool:
    return node != NONE and get(w, node) == 4 and named(w, get(w, node + 24), get(w, node + 32), o, ref)

def field(w:mutbuf, parent:u64, o:mutbuf, ref:u64) -> u64:
    if parent == NONE or get(w, parent) != 6:
        return NONE
    child = get(w, parent + 24)
    while child != NONE:
        node = 64 + child * 72
        if named(w, get(w, node + 40), get(w, node + 48), o, ref):
            return node
        child = get(w, node + 16)
    return NONE

def object_size(w:mutbuf, node:u64, count:u64) -> bool:
    return node != NONE and get(w, node) == 6 and get(w, node + 32) == count

def same_text(w:mutbuf, left:u64, right:u64) -> bool:
    if digest_text(w, left, False) == False or digest_text(w, right, False) == False:
        return False
    index = 0
    while index < 64:
        if byte(w, get(w, left + 24) + index) != byte(w, get(w, right + 24) + index):
            return False
        index = index + 1
    return True

def native_number(s:readbuf, w:mutbuf, node:u64, low:u64, high:u64) -> u64:
    if node == NONE or get(w, node) != 3:
        return NONE
    start = get(w, node + 24)
    size = get(w, node + 32)
    if size == 0 or size > 9:
        return NONE
    value = 0
    index = 0
    while index < size:
        unit = byte(s, start + index)
        if unit < 48 or unit > 57:
            return NONE
        value = value * 10 + unit - 48
        index = index + 1
    if value < low or value > high:
        return NONE
    return value

def typed_authority(s:readbuf, w:mutbuf, o:mutbuf, product:u64, nominal:u64) -> u64:
    if object_size(w, product, 16) == False or object_size(w, nominal, 8) == False:
        return INVALID
    if text_is(w, field(w, product, o, @schema), o, @product_schema) == False:
        return INVALID
    if text_is(w, field(w, product, o, @profile), o, @product_profile) == False:
        return INVALID
    if text_is(w, field(w, product, o, @workspace_schema), o, @workspace) == False:
        return INVALID
    if text_is(w, field(w, product, o, @executable_path), o, @product_name) == False:
        return INVALID
    if text_is(w, field(w, product, o, @nominal_manifest_path), o, @nominal_manifest_name) == False:
        return INVALID
    if text_is(w, field(w, nominal, o, @schema), o, @nominal_schema) == False:
        return INVALID
    if text_is(w, field(w, nominal, o, @profile), o, @nominal_profile_name) == False:
        return INVALID
    if text_is(w, field(w, nominal, o, @executable_path), o, @nominal_name) == False:
        return INVALID
    if native_number(s, w, field(w, product, o, @nominal_profile), 4, 4) != 4:
        return INVALID
    total = native_number(s, w, field(w, product, o, @executable_bytes), 177, PRODUCT_LIMIT)
    tail = native_number(s, w, field(w, nominal, o, @executable_bytes), 177, 8388608)
    if total == NONE or tail == NONE or tail >= total:
        return INVALID
    compiler = field(w, product, o, @compiler_sha256)
    cold = field(w, product, o, @cold_report_sha256)
    if same_text(w, compiler, field(w, nominal, o, @compiler_sha256)) == False:
        return INVALID
    if same_text(w, cold, field(w, nominal, o, @cold_report_sha256)) == False:
        return INVALID
    sources = field(w, product, o, @source_sha256)
    nominal_sources = field(w, nominal, o, @source_sha256)
    if source_inventory(w, o, sources, nominal_sources) == False:
        return INVALID
    authority = field(w, product, o, @source_authority_sha256)
    contract = field(w, product, o, @source_contract_sha256)
    if same_text(w, authority, field(w, sources, o, @authority_path)) == False:
        return INVALID
    if same_text(w, contract, field(w, sources, o, @contract_path)) == False:
        return INVALID
    if digest_text(w, field(w, product, o, @packer_image_sha256), False) == False:
        return INVALID
    if role_inventory(s, w, o, field(w, product, o, @roles), sources, total - tail) == False:
        return INVALID
    put(o, 0, BIND_TAG)
    put(o, 8, total)
    put(o, 16, tail)
    if decode_digest(w, o, compiler, 24) == False or decode_digest(w, o, cold, 56) == False:
        return INVALID
    if decode_digest(w, o, authority, 88) == False or decode_digest(w, o, contract, 120) == False:
        return INVALID
    if decode_digest(w, o, field(w, product, o, @executable_sha256), 152) == False:
        return INVALID
    if decode_digest(w, o, field(w, nominal, o, @executable_sha256), 184) == False:
        return INVALID
    if decode_digest(w, o, field(w, product, o, @nominal_manifest_sha256), 216) == False:
        return INVALID
    return 248

def source_inventory(w:mutbuf, o:mutbuf, sources:u64, nominal:u64) -> bool:
    if object_size(w, sources, PRODUCT_SOURCES) == False or object_size(w, nominal, NOMINAL_SOURCES) == False:
        return False
    index = 0
    while index < PRODUCT_SOURCES:
        ref = get(o, SOURCE_TABLE + 16 * index)
        value = field(w, sources, o, ref)
        if digest_text(w, value, False) == False:
            return False
        if get(o, SOURCE_TABLE + 16 * index + 8) == 1:
            if same_text(w, value, field(w, nominal, o, ref)) == False:
                return False
        index = index + 1
    return True

def role_inventory(s:readbuf, w:mutbuf, o:mutbuf, roles:u64, sources:u64, end:u64) -> bool:
    if object_size(w, roles, 6) == False:
        return False
    cursor = 0
    index = 0
    while index < 6:
        record = ROLE_TABLE + 24 * index
        row = field(w, roles, o, get(o, record))
        if object_size(w, row, 6) == False:
            return False
        if text_is(w, field(w, row, o, @schema), o, get(o, record + 16)) == False:
            return False
        source = get(o, record + 8)
        if text_is(w, field(w, row, o, @source_path), o, source) == False:
            return False
        if same_text(w, field(w, row, o, @source_sha256), field(w, sources, o, source)) == False:
            return False
        if digest_text(w, field(w, row, o, @image_sha256), False) == False:
            return False
        size = native_number(s, w, field(w, row, o, @image_bytes), 1, 1048576)
        offset = native_number(s, w, field(w, row, o, @offset), 177, 8388608)
        if size == NONE or offset == NONE or offset >= end or size > end - offset:
            return False
        if index == 0:
            if offset > 65536:
                return False
        elif offset != cursor:
            return False
        cursor = offset + size
        index = index + 1
    return cursor == end

def decode_digest(w:mutbuf, o:mutbuf, node:u64, at:u64) -> bool:
    if digest_text(w, node, False) == False:
        return False
    start = get(w, node + 24)
    index = 0
    while index < 32:
        high = unhex(byte(w, start + index * 2))
        low = unhex(byte(w, start + index * 2 + 1))
        store(o, at + index, high * 16 + low)
        index = index + 1
    return True

def unhex(value:u64) -> u64:
    if value <= 57:
        return value - 48
    return value - 87

def emit(o:mutbuf, at:u64, ref:u64) -> u64:
    count = ref & 4294967295
    start = ref >> 32
    index = 0
    while index < count:
        store(o, at + index, byte(o, start + index))
        index = index + 1
    return at + count

def copy(s:readbuf, o:mutbuf, start:u64, at:u64, count:u64) -> u64:
    index = 0
    while index < count:
        store(o, at + index, byte(s, start + index))
        index = index + 1
    return at + count

def hex_digit(value:u64) -> u64:
    if value < 10:
        return value + 48
    return value + 87

def hex_bytes(s:readbuf, o:mutbuf, start:u64, at:u64, count:u64) -> u64:
    index = 0
    while index < count:
        value = byte(s, start + index)
        store(o, at + 2 * index, hex_digit(value >> 4))
        store(o, at + 2 * index + 1, hex_digit(value & 15))
        index = index + 1
    return at + 2 * count

def hash_receipt(s:readbuf, at:u64, size:u64, expected:u64) -> bool:
    if size < 88 or size > 100 or at > length(s) or size > length(s) - at:
        return False
    if word(s, at) != HASH_HEAD or byte(s, at + 8) != 34 or byte(s, at + 9) != 58 or byte(s, at + 10) != 34:
        return False
    index = 0
    while index < 64:
        ch = byte(s, at + 11 + index)
        if (ch < 48 or ch > 57) and (ch < 97 or ch > 102):
            return False
        index = index + 1
    if word(s, at + 75) != HASH_TAIL or byte(s, at + 83) != 34 or byte(s, at + 84) != 58:
        return False
    cursor = at + 85
    value = 0
    while cursor < at + size - 2:
        ch = byte(s, cursor)
        if ch < 48 or ch > 57:
            return False
        value = value * 10 + ch - 48
        cursor = cursor + 1
    return value == expected and byte(s, at + size - 2) == 125 and byte(s, at + size - 1) == 10

def build_identity(s:readbuf, o:mutbuf, bind:u64, pin:u64, at:u64) -> u64:
    at = emit(o, at, @identity_open)
    at = hex_bytes(s, o, bind + 56, at, 32)
    at = emit(o, at, @identity_compiler)
    at = hex_bytes(s, o, bind + 24, at, 32)
    at = emit(o, at, @identity_coordinator)
    at = hex_bytes(s, o, bind + 152, at, 32)
    at = emit(o, at, @identity_nominal)
    at = hex_bytes(s, o, bind + 184, at, 32)
    at = emit(o, at, @identity_nominal_manifest)
    at = hex_bytes(s, o, bind + 216, at, 32)
    at = emit(o, at, @identity_product)
    at = hex_bytes(s, o, pin, at, 32)
    at = emit(o, at, @identity_authority)
    at = hex_bytes(s, o, bind + 88, at, 32)
    at = emit(o, at, @identity_contract)
    at = hex_bytes(s, o, bind + 120, at, 32)
    return emit(o, at, @identity_close)

def typed_observation(s:readbuf, o:mutbuf) -> u64:
    if length(s) < 80 + 248 or word(s, 40) != 248 or word(s, 80) != BIND_TAG:
        return INVALID
    source_size = word(s, 16)
    first_size = word(s, 24)
    second_size = word(s, 32)
    first = 328
    second = first + first_size
    if source_size == 0 or source_size > 8388608 or first_size > length(s) - first or second_size != length(s) - second:
        return INVALID
    if word(s, 0) == SUCCESS_TAG:
        core_size = word(s, 8)
        if core_size < 2 or core_size > 8388608:
            return INVALID
        if hash_receipt(s, first, first_size, core_size) == False or hash_receipt(s, second, second_size, source_size) == False:
            return INVALID
        at = emit(o, 0, @success_open)
        at = copy(s, o, first + 11, at, 64)
        at = emit(o, at, @success_input)
        at = copy(s, o, second + 11, at, 64)
        at = emit(o, at, @success_typed)
        at = build_identity(s, o, 80, 48, at)
        return emit(o, at, @success_end)
    if hash_receipt(s, first, first_size, source_size) == False or second_size < 32 or second_size > 65568:
        return INVALID
    rc = word(s, 8)
    if word(s, second) != ERROR_TAG:
        return INVALID
    stage = word(s, second + 8)
    status = word(s, second + 16)
    diagnostic = word(s, second + 24)
    if stage < 1 or stage > 7 or diagnostic != second_size - 32 or valid_refusal(rc, stage, status, diagnostic) == False:
        return INVALID
    at = emit(o, 0, @evidence_open)
    at = decimal(o, at, rc)
    at = emit(o, at, @evidence_input)
    at = copy(s, o, first + 11, at, 64)
    at = emit(o, at, @evidence_nominal)
    at = hex_bytes(s, o, second + 32, at, diagnostic)
    at = emit(o, at, @evidence_raw)
    at = hex_bytes(s, o, second, at, second_size)
    at = emit(o, at, @evidence_stage)
    at = decimal(o, at, stage)
    at = emit(o, at, @evidence_status)
    at = decimal(o, at, status)
    at = emit(o, at, @evidence_binding)
    at = build_identity(s, o, 80, 48, at)
    return emit(o, at, @evidence_end)

def valid_refusal(rc:u64, stage:u64, status:u64, diagnostic:u64) -> bool:
    if rc == 2:
        if stage == 5:
            return (status == 2 or status == 3) and diagnostic > 0
        return status >= 1 and status <= 4294967295 and status != 4294967294 and diagnostic == 0
    if rc == 3:
        return status == 4294967294 and diagnostic == 0
    return rc == 4 and (stage == 5 or diagnostic == 0)

def typed_result(s:readbuf, o:mutbuf) -> u64:
    if length(s) != 232 or word(s, 24) != 0 or word(s, 32) != DOCUMENT_TAG or word(s, 40) != 176 or word(s, 48) != 0:
        return INVALID
    rc = word(s, 8)
    stage = word(s, 16)
    if rc < 2 or rc > 4 or stage < 1 or stage > 7:
        return INVALID
    if byte(s, 56) != 123 or byte(s, 231) != 125:
        return INVALID
    at = emit(o, 16, @error_open)
    if rc == 2:
        at = emit(o, at, @error_rejected)
    elif rc == 3:
        at = emit(o, at, @error_space)
    else:
        at = emit(o, at, @error_io)
    at = emit(o, at, @error_details)
    at = copy(s, o, 56, at, 176)
    at = emit(o, at, @error_message)
    at = decimal(o, at, stage)
    if rc == 4:
        at = emit(o, at, @error_observe)
    else:
        at = emit(o, at, @error_correct)
    return error_frame(o, at)

def error_frame(o:mutbuf, end:u64) -> u64:
    put(o, 0, DIAGNOSTIC_TAG)
    put(o, 8, end - 16)
    return end
'''


def typed_program():
    import json
    import re
    from hepta.hia_nominal_program_native import PROFILE as NP, SCHEMA as NS, SOURCE_FILES as NAMES
    from hepta.hia_typed_native_coordinator import PROFILE, ROLES, ROLE_SOURCES, WORKSPACE_SCHEMA, EXECUTABLE_LIMIT
    from hepta.hia_typed_native_product import NATIVE_SOURCE_FILES, SCHEMA
    from tools.generate_hia_exec_release import POLICY_SOURCE
    from tools.generate_hia_json_decode import source_program
    from tools.generate_hia_worker_context_request import POLICY as CONTEXT
    from tools.generate_hia_worker_inspection_effect import function

    literals = {name: name for name in (
        'schema', 'profile', 'workspace_schema', 'executable_path', 'nominal_manifest_path',
        'nominal_profile', 'executable_bytes', 'compiler_sha256', 'cold_report_sha256',
        'source_sha256', 'source_authority_sha256', 'source_contract_sha256',
        'packer_image_sha256', 'roles', 'executable_sha256', 'nominal_manifest_sha256',
        'source_path', 'image_sha256', 'image_bytes', 'offset')}
    literals.update(product_schema=SCHEMA, product_profile=PROFILE, workspace=WORKSPACE_SCHEMA,
                    product_name='hia-typed-workspace', nominal_manifest_name='hia-typed-workspace-nominal.json',
                    nominal_schema=NS, nominal_profile_name=NP, nominal_name='hia-nominal-constructor',
                    authority_path='docs/HIA_NATIVE_SOURCE_AUTHORITY.json',
                    contract_path='docs/HIA_SELFHOST_CORE_SUPPORT.json')
    literals.update(
        limit_error=json.dumps({'code': 'E_HIA_LIMIT', 'details_artifact': None,
            'message': 'typed workspace input must contain 1..8388608 bytes',
            'phase': 'admission', 'retry_action': 'correct_input'}, sort_keys=True, separators=(',', ':')),
        identity_open='{"cold_report_sha256":"', identity_compiler='","compiler_sha256":"',
        identity_coordinator='","coordinator_executable_sha256":"',
        identity_nominal='","nominal_executable_sha256":"',
        identity_nominal_manifest='","nominal_manifest_sha256":"',
        identity_product='","product_manifest_sha256":"',
        identity_authority='","source_authority_sha256":"',
        identity_contract='","source_contract_sha256":"', identity_close='"}',
        success_open='{"core_sha256":"', success_input='","input_sha256":"',
        success_typed='","schema":"hepta.hia.agent.candidate-diagnostics.v1","typed_workspace_import":{"current_build":',
        success_end=',"host_semantic_fallback":false,"language_schema":"hepta.hia.core-workspace.v6","machine_refinement_proved":false,"native_process_returncode":0,"native_required_stages":["facts","types","functions","materializer","nominal","exports","primitive"],"proof_scope":"native admission of these exact source/Core bytes only","proof_transfer_after_core_patch":false,"source_format":"typed-workspace-json.v6","whole_language_qualified":false},"whole_program_checked":true}',
        evidence_open='{"coordinator_returncode":', evidence_input=',"input_sha256":"',
        evidence_nominal='","nominal_diagnostic_hex":"', evidence_raw='","raw_stderr_hex":"',
        evidence_stage='","schema":"hepta.hia.typed-native-refusal.v1","stage_index":',
        evidence_status=',"status_bits":"', evidence_binding='","typed_native_build":',
        evidence_end=',"host_semantic_fallback":false,"whole_language_qualified":false}',
        error_open='{"code":"', error_rejected='E_HIA_TYPED_REJECTED', error_space='E_HIA_TYPED_SPACE',
        error_io='E_HIA_TYPED_IO', error_details='","details_artifact":',
        error_message=',"message":"native typed workspace stage ',
        error_observe=' did not complete","phase":"admission","retry_action":"observe_original"}',
        error_correct=' refused the source","phase":"admission","retry_action":"correct_input"}',
    )
    pool = bytearray()
    refs = {}
    def reference(text):
        raw = text.encode('utf-8')
        if raw not in refs:
            refs[raw] = ((2097152 + len(pool)) << 32) | len(raw)
            pool.extend(raw)
        return refs[raw]
    names = {name: reference(value) for name, value in literals.items()}
    source_rows = [(reference(name), int(name in NAMES)) for name in NATIVE_SOURCE_FILES]
    role_rows = [(reference(role), reference(ROLE_SOURCES[role]), reference(schema)) for role, _, schema in ROLES]
    init = ['def init_literals(o:mutbuf) -> u64:']
    for offset in range(0, len(pool), 8):
        value = pool[offset:offset + 8]
        init.append(f'    put(o, {2097152 + offset}, {int.from_bytes(value, "little")})')
    for index, row in enumerate(source_rows):
        for column, value in enumerate(row):
            init.append(f'    put(o, {3145728 + 16 * index + 8 * column}, {value})')
    for index, row in enumerate(role_rows):
        for column, value in enumerate(row):
            init.append(f'    put(o, {3147776 + 24 * index + 8 * column}, {value})')
    init.append('    return 0')
    code = re.sub(r'@([a-z_0-9]+)', lambda m: str(names[m[1]]), TYPED_POLICY)
    constants = {'INVALID': 4294967293, 'NONE': 18446744073709551615, 'PRODUCT_LIMIT': EXECUTABLE_LIMIT,
                 'PRODUCT_SOURCES': len(NATIVE_SOURCE_FILES), 'NOMINAL_SOURCES': len(NAMES),
                 'SOURCE_TABLE': 3145728, 'ROLE_TABLE': 3147776}
    constants.update({name: int.from_bytes(raw, 'little') for name, raw in {
        'LIMIT_TAG': b'HIATLI01', 'RESULT_TAG': b'HIATRS01', 'EVIDENCE_TAG': b'HIATEV01',
        'SUCCESS_TAG': b'HIATOK01', 'BIND_TAG': b'HIATBD01', 'ERROR_TAG': b'HIATERR1',
        'DOCUMENT_TAG': b'HIADOC01', 'DIAGNOSTIC_TAG': b'HIACDJ01',
        'HASH_HEAD': b'{"sha256', 'HASH_TAIL': b'","bytes',
    }.items()})
    code += '\n' + function(CONTEXT, 'digest_text')
    code += POLICY_SOURCE[POLICY_SOURCE.index('\ndef decimal('):POLICY_SOURCE.index('\ndef hex(')]
    code = re.sub(r'\b(' + '|'.join(constants) + r')\b', lambda m: str(constants[m[0]]), code)
    return code + '\n' + '\n'.join(init) + '\n' + source_program(wire_spans=True)


if __name__ == "__main__":
    SOURCE.write_text(render_assembly(document(POLICY + JSON_PREFLIGHT, SOURCE.stem)), encoding="utf-8")
    TYPED_SOURCE.write_text(render_assembly(document(typed_program(), TYPED_SOURCE.stem)), encoding="utf-8")

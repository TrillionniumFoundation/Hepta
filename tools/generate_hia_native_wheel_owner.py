"""Author the native wheel owner and its private checked HIASTD01 interpreter.

This is a development author. The resulting policy coordinates only native
owners: complete collection admission, the original cold positive and two
negative executions, seed/compiler and ordinary-dispatch byte comparisons,
both wheel-layout modes, the HIA writer, and final source/package fences.
"""
from pathlib import Path
import argparse
import ast
import re

from tools import generate_hia_release_owner as original
from tools.generate_hia_native_wheel_collection_reader import SOURCE as COLLECTION
from tools.generate_hia_native_wheel_zip_reader import SOURCE as ZIP_SOURCE
from tools.generate_hia_native_wheel_zip_reader import SLOTS as ZIP_SLOTS, TEXT as ZIP_TEXT

ROOT = Path(__file__).resolve().parents[1]
POLICY_PATH = 'examples/hia_bootstrap/native_wheel_owner.hepta'
DAG_PATH = 'examples/hia_bootstrap/native_wheel_dag.hepta'
PACKER_PATH = 'examples/hia_bootstrap/native_wheel_owner_packer.hepta'

REQUIRED = tuple(sorted((
    'hia-apply-edit', 'hia-apply-edit-batch', 'hia-build-object',
    'hia-capabilities', 'hia-catalog', 'hia-impact-core-json',
    'hia-import-assembly', 'hia-nominal-constructor', 'hia-patch-core-json',
    'hia-prepare-edit-batch', 'hia-prepare-edit-query', 'hia-publish-batch',
    'hia-publish-batch-query', 'hia-publish-edit', 'hia-publish-patch',
    'hia-publish-query', 'hia-selfhost-component', 'hia-source-build',
    'hia', 'hia-release-cold-admit',
)))

_SLOTS = (
    'PACKAGE', 'SIZE', 'ORIGINAL', 'VOLUMES', 'COUNT', 'MANIFEST_SIZE',
    'DECLARED_PAYLOAD', 'VOLUME', 'VOLUME_OFFSET', 'VOLUME_SIZE',
    'VOLUME_FIRST', 'VOLUME_MEMBERS', 'VOLUME_SEEN', 'CURSOR', 'GLOBAL',
    'META', 'TOTAL_PAYLOAD', 'ROLE_MASK', 'CURRENT_ROW', 'NAME_SIZE',
    'MEMBER_SIZE', 'MEMBER_MODE', 'MEMBER_OFFSET', 'SELECTED',
    'EXTRACTED', 'WHEEL_FD', 'WHEEL_SIZE', 'WRITER', 'WRITER_REQUEST',
    'PREVIOUS', 'COLD_VARIANT', 'COLD_CONTROLS', 'PUBLICATION',
    'RECEIPT_SIZE', 'ORDINARY_FD', 'ORDINARY_SIZE', 'DISPATCH_FD',
    'DISPATCH_SIZE', 'COMPILER_GATE', 'RECIPE_GATE',
)
SLOTS = {'W_' + name: 1750000 + index * 8 for index, name in enumerate(_SLOTS)}
SLOTS.update({
    'W_EXPECTED_EXIT': 1750512, 'W_OUTPUT_LIMIT': 1750520,
    'W_CHILD_BUDGET': 1750528, 'W_CHILD_DEADLINE': 1750536,
    'W_CLOCK': 1750544, 'W_COMPARE_A': 1750560, 'W_COMPARE_B': 1750568,
    'W_COMPARE_SIZE': 1750576, 'W_COMPARE_AT': 1750584,
    'W_COMPARE_COUNT': 1750592, 'W_COMPARE_AFTER': 1750600,
    'W_PACKAGE_DIGEST': 1750640, 'W_ORDINARY_DIGEST': 1750672,
    'W_DISPATCH_DIGEST': 1750704, 'W_WHEEL_DIGEST': 1750736,
    'W_INVENTORY_DIGEST': 1750768,
    'W_STAT': 1752048, 'W_RECORD': 1800000, 'W_MANIFEST': 1900000,
    'W_JSON': 2097152, 'W_SET_LIMIT': 1073872896,
    'W_REQUEST_LIMIT': 1078067328, 'W_ZIP_LIMIT': 1079115776,
    'W_REQUIRED_MASK': (1 << len(REQUIRED)) - 1,
    'N_REQUIRED': len(REQUIRED),
})
SLOTS.update(ZIP_SLOTS)

BUSINESS = r'''def business(s:readbuf, o:mutbuf, w:mutbuf, phase:u64, r:u64) -> u32:
    if failed(r):
        return finish(o, w, 74)
    if phase == 1090:
        return launch(o, w, get(w, 224), get(w, 144), 0, 1, get(w, 1064))
    if phase >= 5000 and phase < 6000:
        return 5
    if phase >= 7600 and phase < 7800:
        return 5
    if phase >= 4500 and phase < 4600:
        return source_audit(s, o, w, phase, r)
    if phase >= 4300 and phase < 4400:
        return cold_admission(s, o, w, phase, r)
    if phase >= 1400 and phase < 1500:
        return materialize(s, o, w, phase, r)
    if phase >= 1600 and phase < 1700:
        return frame_step(s, o, w, phase, r)
    if phase >= 7000 and phase < 7100:
        return wheel_package(s, o, w, phase, r)
    if phase >= 7500 and phase < 7510:
        return wheel_compare_step(s, o, w, phase, r)
    if phase >= 7300 and phase < 7400:
        return wheel_cold(s, o, w, phase, r)
    if phase >= 7200 and phase < 7300:
        return wheel_write(s, o, w, phase, r)
    if phase >= 7400 and phase < 7500:
        return wheel_final(s, o, w, phase, r)
    if phase == 1000:
        return call(o, w, 1001, 319, C_MEMFD, 2, 0, 0, 0, 0, 3)
    if phase == 1001:
        if r < 3:
            return finish(o, w, 74)
        put(w, 200, r)
        put(w, 256, 24)
        put(w, 6144, MAGIC_INVENTORY)
        put(w, 6152, 0)
        put(w, 6160, 0)
        return writing(o, w, r, 6144, 24, 1002)
    if phase == 1002:
        return capture_request(o, w, capture_kit(s, w, C_POLICY_ROLE, L_POLICY_ROLE, C_PACKER_ROLE, L_PACKER_ROLE, MAGIC_NAMED), 1003)
    if phase == 1003:
        return launch(o, w, get(w, 216), get(w, 144), 1, 0, 1004)
    if phase == 1004:
        return launch(o, w, get(w, 216), get(w, 144), 2, 0, 1005)
    if phase == 1005:
        return hash_view(o, w, get(w, 144), 0, get(w, 152), 1006)
    if phase == 1006:
        if same_input(s, w, 160, 4096, 32) == 0:
            return finish(o, w, 65)
        put(w, 216, get(w, 144))
        return call(o, w, 1010, 91, get(w, 216), 320, 0, 0, 0, 0, 0)
    if phase == 1010:
        return capture_request(o, w, capture_kit(s, w, C_COMPOSER_POLICY, L_COMPOSER_POLICY, C_PACKER_ROLE, L_PACKER_ROLE, MAGIC_NAMED), 1011)
    if phase == 1011:
        return launch(o, w, get(w, 216), get(w, 144), 1, 0, 1012)
    if phase == 1012:
        return launch(o, w, get(w, 216), get(w, 144), 2, 0, 1013)
    if phase == 1013:
        put(w, 120, get(w, 144))
        return call(o, w, 7000, 91, get(w, 120), 320, 0, 0, 0, 0, 0)
    if phase == 7110:
        row = find_collection_product(w, C_SEED_NAME, L_SEED_NAME)
        if row == 0:
            return finish(o, w, 65)
        return wheel_compare(o, w, get(w, row), get(w, row + 8), get(w, 216), get(w, 3008), 7111)
    if phase == 7111:
        row = find_collection_product(w, C_SEED_NAME, L_SEED_NAME)
        put(w, 216, get(w, row))
        return resume(s, o, w, 4300)
    if phase == 1014:
        return capture_request(o, w, capture_kit(s, w, C_STAGE_POLICY, L_STAGE_POLICY, C_PACKER_ROLE, L_PACKER_ROLE, MAGIC_KIT), 1024)
    if phase == 1024:
        return launch(o, w, get(w, 120), get(w, 144), 3, 0, 1025)
    if phase == 1025:
        put(w, 321000, get(w, 144))
        return call(o, w, 5000, 91, get(w, 144), 320, 0, 0, 0, 0, 0)
    return finish(o, w, 65)

def wheel_compare(o:mutbuf, w:mutbuf, a:u64, an:u64, b:u64, bn:u64, after:u64) -> u32:
    if a < 3 or b < 3 or an != bn or an == 0 or an > 67108864:
        return finish(o, w, 65)
    put(w, W_COMPARE_A, a)
    put(w, W_COMPARE_B, b)
    put(w, W_COMPARE_SIZE, an)
    put(w, W_COMPARE_AT, 0)
    put(w, W_COMPARE_AFTER, after)
    put(w, 0, 7500)
    put(w, 8, 0)
    return 4

def wheel_compare_step(s:readbuf, o:mutbuf, w:mutbuf, phase:u64, r:u64) -> u32:
    if phase == 7500:
        if get(w, W_COMPARE_AT) == get(w, W_COMPARE_SIZE):
            return resume(s, o, w, get(w, W_COMPARE_AFTER))
        put(w, W_COMPARE_COUNT, minimum(65536, get(w, W_COMPARE_SIZE) - get(w, W_COMPARE_AT)))
        return reading(o, w, get(w, W_COMPARE_A), 700000, get(w, W_COMPARE_COUNT), get(w, W_COMPARE_AT), 7501)
    if phase == 7501:
        return reading(o, w, get(w, W_COMPARE_B), 800000, get(w, W_COMPARE_COUNT), get(w, W_COMPARE_AT), 7502)
    if phase == 7502:
        if same(w, 700000, 800000, get(w, W_COMPARE_COUNT)) == 0:
            return finish(o, w, 65)
        put(w, W_COMPARE_AT, get(w, W_COMPARE_AT) + get(w, W_COMPARE_COUNT))
        return resume(s, o, w, 7500)
    return finish(o, w, 65)

def wheel_cold(s:readbuf, o:mutbuf, w:mutbuf, phase:u64, r:u64) -> u32:
    if phase == 7390:
        row = find_collection_product(w, C_COLD_NAME, L_COLD_NAME)
        if row == 0:
            return finish(o, w, 65)
        return wheel_compare(o, w, get(w, 1531024), get(w, 1531032), get(w, row), get(w, row + 8), 7391)
    if phase == 7391:
        return call(o, w, 7392, 3, get(w, 1531024), 0, 0, 0, 0, 0, 0)
    if phase == 7392:
        row = find_collection_product(w, C_COLD_NAME, L_COLD_NAME)
        put(w, 1531024, get(w, row))
        put(w, 1531032, get(w, row + 8))
        return resume(s, o, w, 4303)
    if phase == 7300:
        put(w, W_COLD_CONTROLS, 1)
        put(w, W_COLD_VARIANT, 1)
        return resume(s, o, w, 7301)
    if phase == 7301:
        if get(w, W_COLD_VARIANT) == 3:
            return hash_view(o, w, get(w, 1531016), 0, uint(s, 112), 7310)
        put(w, 6144, MAGIC_COLD)
        put(w, 6152, get(w, 3032))
        put(w, 6160, uint(s, 112))
        put(w, 6168, get(w, 1531008))
        copy(s, w, 6176, 224, 32)
        view(w, 0, uint(s, 80), 0, get(w, 3032))
        view(w, 1, get(w, 1531016), 0, uint(s, 112))
        view(w, 2, get(w, 1531000), 0, get(w, 1531008))
        if get(w, W_COLD_VARIANT) == 1:
            store(w, 6176, byte(w, 6176) ^ 1)
            return frame(o, w, 6144, 64, 330000, 3, 7304)
        copy(s, w, 3145728, get(w, 88), uint(s, 112))
        store(w, 3145752, byte(w, 3145752) ^ 1)
        return seal_buffer(o, w, 3145728, uint(s, 112), 7302)
    if phase == 7302:
        put(w, W_EXTRACTED, get(w, 144))
        view(w, 1, get(w, 144), 0, uint(s, 112))
        return frame(o, w, 6144, 64, 330000, 3, 7303)
    if phase == 7303:
        return call(o, w, 7304, 3, get(w, W_EXTRACTED), 0, 0, 0, 0, 0, 0)
    if phase == 7304:
        action = launch(o, w, get(w, 1531024), get(w, 144), 3, 0, 7305)
        put(w, W_EXPECTED_EXIT, 16)
        return action
    if phase == 7305:
        if get(w, 152) != 0:
            return finish(o, w, 65)
        put(w, W_COLD_CONTROLS, get(w, W_COLD_CONTROLS) + 1)
        return call(o, w, 7306, 3, get(w, 144), 0, 0, 0, 0, 0, 0)
    if phase == 7306:
        put(w, W_COLD_VARIANT, get(w, W_COLD_VARIANT) + 1)
        return resume(s, o, w, 7301)
    if phase == 7310:
        copyw(w, W_INVENTORY_DIGEST, 4096, 32)
        return call(o, w, 4310, 3, get(w, 1531000), 0, 0, 0, 0, 0, 0)
    return finish(o, w, 65)
'''

WRITER = r'''def wheel_write(s:readbuf, o:mutbuf, w:mutbuf, phase:u64, r:u64) -> u32:
    if phase == 7200:
        if get(w, W_COLD_CONTROLS) != 3 or get(w, 1519984) != 1 or get(w, 1599904) != N_REQUIRED + 3:
            return finish(o, w, 65)
        ordinary = find_collection_product(w, C_CORE_NAME, L_CORE_NAME)
        dispatch = find_collection_product(w, C_WHEEL_DISPATCH, L_WHEEL_DISPATCH)
        writer = find_collection_product(w, C_WHEEL_WRITER, L_WHEEL_WRITER)
        if ordinary == 0 or dispatch == 0 or writer == 0:
            return finish(o, w, 65)
        if get(w, dispatch + 8) > 4194304:
            return finish(o, w, 65)
        put(w, W_ORDINARY_FD, get(w, ordinary))
        put(w, W_ORDINARY_SIZE, get(w, ordinary + 8))
        put(w, W_DISPATCH_FD, get(w, dispatch))
        put(w, W_DISPATCH_SIZE, get(w, dispatch + 8))
        put(w, W_WRITER, get(w, writer))
        put(w, W_RECIPE_GATE, 1)
        return hash_view(o, w, get(w, ordinary), 0, get(w, ordinary + 8), 7201)
    if phase == 7201:
        copyw(w, W_ORDINARY_DIGEST, 4096, 32)
        return hash_view(o, w, get(w, W_DISPATCH_FD), 0, get(w, W_DISPATCH_SIZE), 7202)
    if phase == 7202:
        copyw(w, W_DISPATCH_DIGEST, 4096, 32)
        put(w, 6144, MAGIC_WHEEL_REQUEST)
        put(w, 6152, 1)
        put(w, 6160, get(w, W_SIZE))
        put(w, 6168, get(w, W_DISPATCH_SIZE))
        copy(s, w, 6176, length(s) - 48, 32)
        copyw(w, 6208, W_ORDINARY_DIGEST, 32)
        copyw(w, 6240, W_DISPATCH_DIGEST, 32)
        if 128 + get(w, W_SIZE) + get(w, W_DISPATCH_SIZE) > W_REQUEST_LIMIT:
            return finish(o, w, 65)
        return call(o, w, 7203, 319, C_MEMFD, 2, 0, 0, 0, 0, 3)
    if phase == 7203:
        if r < 3:
            return finish(o, w, 74)
        put(w, W_WRITER_REQUEST, r)
        return writing(o, w, r, 6144, 128, 7204)
    if phase == 7204:
        return call(o, w, 7205, 8, get(w, W_WRITER_REQUEST), 128, 0, 0, 0, 0, 0)
    if phase == 7205:
        if r != 128:
            return finish(o, w, 74)
        return copying(o, w, get(w, W_PACKAGE), get(w, W_WRITER_REQUEST), 0, get(w, W_SIZE), 7206)
    if phase == 7206:
        return copying(o, w, get(w, W_DISPATCH_FD), get(w, W_WRITER_REQUEST), 0, get(w, W_DISPATCH_SIZE), 7207)
    if phase == 7207:
        return call(o, w, 7208, 5, get(w, W_WRITER_REQUEST), 1200, 0, 0, 0, 0, 12)
    if phase == 7208:
        if get(w, 1248) != 128 + get(w, W_SIZE) + get(w, W_DISPATCH_SIZE):
            return finish(o, w, 65)
        return call(o, w, 7209, 72, get(w, W_WRITER_REQUEST), 1033, 15, 0, 0, 0, 0)
    if phase == 7209:
        action = launch(o, w, get(w, W_WRITER), get(w, W_WRITER_REQUEST), 0, 0, 7210)
        put(w, W_CHILD_BUDGET, 1800000000000)
        put(w, W_OUTPUT_LIMIT, W_ZIP_LIMIT)
        return action
    if phase == 7210:
        if get(w, 152) == 0 or get(w, 152) > W_ZIP_LIMIT:
            return finish(o, w, 65)
        put(w, W_WHEEL_FD, get(w, 144))
        put(w, W_WHEEL_SIZE, get(w, 152))
        return hash_view(o, w, get(w, W_WHEEL_FD), 0, get(w, W_WHEEL_SIZE), 7211)
    if phase == 7211:
        copyw(w, W_WHEEL_DIGEST, 4096, 32)
        return resume(s, o, w, 7600)
    if phase == 7217:
        if get(w, Z_VERIFIED) != 1:
            return finish(o, w, 65)
        return call(o, w, 7212, 257, uint(s, 96), C_DOT, 4259842, 384, 0, 0, 12)
    if phase == 7212:
        if r < 3:
            return finish(o, w, 74)
        put(w, W_PUBLICATION, r)
        return copying(o, w, get(w, W_WHEEL_FD), r, 0, get(w, W_WHEEL_SIZE), 7213)
    if phase == 7213:
        return call(o, w, 7214, 91, get(w, W_PUBLICATION), 256, 0, 0, 0, 0, 0)
    if phase == 7214:
        return call(o, w, 7215, 74, get(w, W_PUBLICATION), 0, 0, 0, 0, 0, 0)
    if phase == 7215:
        return hash_view(o, w, get(w, W_PUBLICATION), 0, get(w, W_WHEEL_SIZE), 7216)
    if phase == 7216:
        if same(w, W_WHEEL_DIGEST, 4096, 32) == 0:
            return finish(o, w, 65)
        return audit_start(s, o, w, 7400)
    return finish(o, w, 65)

def wheel_final(s:readbuf, o:mutbuf, w:mutbuf, phase:u64, r:u64) -> u32:
    if phase == 7400:
        return call(o, w, 7401, 5, get(w, W_ORIGINAL), 1200, 0, 0, 0, 0, 12)
    if phase == 7401:
        if wheel_same_stat(w, W_STAT, 1200) == 0:
            return finish(o, w, 65)
        return hash_view(o, w, get(w, W_ORIGINAL), 0, get(w, W_SIZE), 7402)
    if phase == 7402:
        if same_input(s, w, length(s) - 48, 4096, 32) == 0:
            return finish(o, w, 65)
        return call(o, w, 7403, 5, get(w, W_ORIGINAL), 1200, 0, 0, 0, 0, 12)
    if phase == 7403:
        if wheel_same_stat(w, W_STAT, 1200) == 0:
            return finish(o, w, 65)
        copyw(w, 8000, C_PROC, 14)
        at = decimal(w, 8014, get(w, W_PUBLICATION))
        store(w, at, 0)
        return call(o, w, 7404, 265, 18446744073709551516, 8000, uint(s, 96), C_WHEEL_FILENAME, 1024, 0, 204)
    if phase == 7404:
        return call(o, w, 7405, 74, uint(s, 96), 0, 0, 0, 0, 0, 0)
    if phase == 7405:
        if get(w, W_COLD_CONTROLS) != 3 or get(w, W_RECIPE_GATE) != 1 or get(w, Z_VERIFIED) != 1:
            return finish(o, w, 65)
        size = wheel_receipt(s, w)
        if size == 0 or size > 131072:
            return finish(o, w, 65)
        put(w, W_RECEIPT_SIZE, size)
        return seal_buffer(o, w, W_JSON, size, 7406)
    if phase == 7406:
        return copying(o, w, get(w, 144), 1, 0, get(w, W_RECEIPT_SIZE), 7407)
    if phase == 7407:
        return finish(o, w, 0)
    return finish(o, w, 65)
'''


def _functions(source):
    return {node.name: ast.get_source_segment(source, node)
            for node in ast.parse(source).body if isinstance(node, ast.FunctionDef)}


def _replace_once(source, before, after):
    if source.count(before) != 1:
        raise ValueError('retained owner declaration changed: ' + before)
    return source.replace(before, after)


def functions():
    result = _functions(original.POLICY)
    result.update(_functions(BUSINESS + '\n' + COLLECTION + '\n' + WRITER + '\n' + RECEIPT + '\n' + ZIP_SOURCE))
    admit = result['admit_request']
    admit = _replace_once(admit, 'length(s) < 305', 'length(s) < 369')
    admit = _replace_once(admit, '288 + n + uint(s, 112) != length(s)',
                          '352 + n + uint(s, 112) != length(s)')
    admit = _replace_once(admit, 'while i < 10:', 'while i < 12:')
    admit = _replace_once(admit, 'fd = uint(s, 24 + i * 8)', 'fd = wheel_input_fd(s, i)')
    admit = _replace_once(admit, 'fd == uint(s, 24 + j * 8)', 'fd == wheel_input_fd(s, j)')
    admit = _replace_once(admit, 'return choose(at == length(s), 1, 0)', '''if at != length(s) - 64 or uint(s, length(s) - 8) != 0:
        return 0
    size = uint(s, length(s) - 56)
    if size < 64 or size > W_SET_LIMIT:
        return 0
    put(w, W_PACKAGE, uint(s, length(s) - 64))
    put(w, W_SIZE, size)
    put(w, W_ORIGINAL, uint(s, length(s) - 16))
    return 1''')
    result['admit_request'] = admit
    result['wheel_input_fd'] = '''def wheel_input_fd(s:readbuf, index:u64) -> u64:
    if index < 10:
        return uint(s, 24 + index * 8)
    if index == 10:
        return uint(s, length(s) - 64)
    return uint(s, length(s) - 16)'''
    result['launch'] = _replace_once(result['launch'], '    put(w, 512, resume)', '''    put(w, W_EXPECTED_EXIT, 0)
    put(w, W_OUTPUT_LIMIT, 67108864)
    put(w, W_CHILD_BUDGET, 120000000000)
    put(w, 512, resume)''')
    invocation = result['invocation']
    invocation = _replace_once(invocation, '''            job_request(s, w)
            return writing(o, w, get(w, 584), 458752, get(w, 608), 104)''',
                                 '            return call(o, w, 118, 228, 1, W_CLOCK, 0, 0, 0, 0, 12)')
    invocation = _replace_once(invocation, '    if phase == 104:', '''    if phase == 118:
        if get(w, W_CLOCK + 8) >= 1000000000:
            return finish(o, w, 74)
        now = get(w, W_CLOCK) * 1000000000 + get(w, W_CLOCK + 8)
        if now >= uint(s, 16) or now > 9223372036854775807 - get(w, W_CHILD_BUDGET):
            return finish(o, w, 124)
        put(w, W_CHILD_DEADLINE, minimum(uint(s, 16), now + get(w, W_CHILD_BUDGET)))
        job_request(s, w)
        return writing(o, w, get(w, 584), 458752, get(w, 608), 104)
    if phase == 104:''')
    result['invocation'] = invocation
    job = _replace_once(result['job_request'], 'put(w, at + 16, uint(s, 16))',
                         'put(w, at + 16, get(w, W_CHILD_DEADLINE))')
    job = _replace_once(job, 'put(w, at + 88, 67108864)', 'put(w, at + 88, get(w, W_OUTPUT_LIMIT))')
    result['job_request'] = job
    result['receipt'] = '''def receipt(w:mutbuf) -> u64:
    expected = get(w, W_EXPECTED_EXIT)
    if expected != 0 and expected != 16:
        return 0
    if get(w, 5376) != MAGIC_SUBRECEIPT or get(w, 5384) != expected or get(w, 5392) != 0 or get(w, 5400) != expected * 256:
        return 0
    if get(w, 5408) < 2 or get(w, 5416) != get(w, 5424) or get(w, 5424) > get(w, W_OUTPUT_LIMIT):
        return 0
    if expected == 16 and get(w, 5416) != 0:
        return 0
    if expected == 0 and get(w, 5416) == 0:
        return 0
    if get(w, 5432) != 0 or get(w, 5440) != 0 or get(w, 5448) != 0 or get(w, 5456) != 0 or get(w, 5464) != 0:
        return 0
    return choose(get(w, 5472) == 1 and get(w, 5480) == 1 and get(w, 5496) == 1, 1, 0)'''
    cold = result['cold_admission']
    cold = _replace_once(cold, 'return call(o, w, 4303, 91, get(w, 144), 320, 0, 0, 0, 0, 0)',
                          'return call(o, w, 7390, 91, get(w, 144), 320, 0, 0, 0, 0, 0)')
    cold = _replace_once(cold, 'return publish(o, w, get(w, 1531024), get(w, 1531032), C_COLD_NAME, L_COLD_NAME, 320, 4313)',
                          'return resume(s, o, w, 7300)')
    # phase 7310 has already closed the contract; preserve original inventory
    # cleanup, but never close the admitted collection's retained cold owner.
    cold = _replace_once(cold, '''    if phase == 4310:
        return call(o, w, 4311, 3, get(w, 1531000), 0, 0, 0, 0, 0, 0)''',
                          '''    if phase == 4310:
        return resume(s, o, w, 4311)''')
    result['cold_admission'] = cold
    return result


RECEIPT = r'''def wheel_json_text(w:mutbuf, at:u64, source:u64, size:u64) -> u64:
    copyw(w, at, source, size)
    return at + size

def wheel_json_pin(w:mutbuf, at:u64, size:u64, digest:u64) -> u64:
    at = wheel_json_text(w, at, C_JSON_PIN, L_JSON_PIN)
    at = decimal(w, at, size)
    at = wheel_json_text(w, at, C_JSON_SHA, L_JSON_SHA)
    i = 0
    while i < 32:
        value = byte(w, digest + i)
        store(w, at, hex_digit(value >> 4))
        store(w, at + 1, hex_digit(value & 15))
        at = at + 2
        i = i + 1
    store(w, at, 34)
    store(w, at + 1, 125)
    return at + 2

def wheel_receipt(s:readbuf, w:mutbuf) -> u64:
    if get(w, Z_VERIFIED) != 1 or get(w, W_COUNT) == 0 or get(w, W_COUNT) > 384:
        return 0
    at = wheel_json_text(w, W_JSON, C_JSON_START, L_JSON_START)
    copy(s, w, W_PACKAGE_DIGEST, length(s) - 48, 32)
    at = wheel_json_pin(w, at, get(w, W_SIZE), W_PACKAGE_DIGEST)
    at = wheel_json_text(w, at, C_JSON_COMPILER, L_JSON_COMPILER)
    copy(s, w, W_PACKAGE_DIGEST, 224, 32)
    at = wheel_json_pin(w, at, get(w, 3024), W_PACKAGE_DIGEST)
    at = wheel_json_text(w, at, C_JSON_COLD, L_JSON_COLD)
    copy(s, w, W_PACKAGE_DIGEST, 256, 32)
    at = wheel_json_pin(w, at, get(w, 3032), W_PACKAGE_DIGEST)
    at = wheel_json_text(w, at, C_JSON_ORDINARY, L_JSON_ORDINARY)
    at = wheel_json_pin(w, at, get(w, W_ORDINARY_SIZE), W_ORDINARY_DIGEST)
    at = wheel_json_text(w, at, C_JSON_DISPATCH, L_JSON_DISPATCH)
    at = wheel_json_pin(w, at, get(w, W_DISPATCH_SIZE), W_DISPATCH_DIGEST)
    at = wheel_json_text(w, at, C_JSON_WHEEL, L_JSON_WHEEL)
    at = wheel_json_pin(w, at, get(w, W_WHEEL_SIZE), W_WHEEL_DIGEST)
    at = wheel_json_text(w, at, C_JSON_SOURCE_COUNT, L_JSON_SOURCE_COUNT)
    at = decimal(w, at, get(w, 80))
    at = wheel_json_text(w, at, C_JSON_MEMBERS, L_JSON_MEMBERS)
    at = decimal(w, at, get(w, W_COUNT))
    at = wheel_json_text(w, at, C_JSON_VOLUMES, L_JSON_VOLUMES)
    at = decimal(w, at, get(w, W_VOLUMES))
    at = wheel_json_members(w, at)
    if at == 0 or at > W_JSON + 131072 - L_JSON_END:
        return 0
    at = wheel_json_text(w, at, C_JSON_END, L_JSON_END)
    return at - W_JSON

def wheel_json_members(w:mutbuf, at:u64) -> u64:
    at = wheel_json_text(w, at, C_JSON_WHEEL_MEMBERS, L_JSON_WHEEL_MEMBERS)
    index = 0
    while index < get(w, W_COUNT) + 4:
        row = Z_ROWS + index * Z_ROW_BYTES
        n = get(w, row + 16)
        if n == 0 or n > L_Z_PREFIX + 127 or at > W_JSON + 131072 or n + 160 > W_JSON + 131072 - at:
            return 0
        if index != 0:
            store(w, at, 44)
            at = at + 1
        at = wheel_json_text(w, at, C_JSON_MEMBER_NAME, L_JSON_MEMBER_NAME)
        at = wheel_json_text(w, at, row + 104, n)
        at = wheel_json_text(w, at, C_JSON_MEMBER_MODE, L_JSON_MEMBER_MODE)
        at = decimal(w, at, get(w, row + 8))
        at = wheel_json_text(w, at, C_JSON_MEMBER_BYTES, L_JSON_MEMBER_BYTES)
        at = decimal(w, at, get(w, row))
        at = wheel_json_text(w, at, C_JSON_SHA, L_JSON_SHA)
        at = zip_digest_hex(w, at, row + 64)
        store(w, at, 34)
        store(w, at + 1, 125)
        at = at + 2
        index = index + 1
    store(w, at, 93)
    return at + 1
'''

TEXT = {
    **original.TEXT,
    **ZIP_TEXT,
    'CORE_NAME': b'hia',
    'RUNNER': b'hia-subprocess-wheel',
    'MEMFD': b'hia-wheel-owner',
    'WHEEL_DISPATCH': b'hia-wheel',
    'WHEEL_WRITER': b'hia-wheel-pack-set',
    'WHEEL_FILENAME': b'hia_core-0.3.0-py3-none-linux_x86_64.whl',
    'WHEEL_RECIPE': b'examples/hia_bootstrap/native_wheel_build.hiastd',
    'JSON_START': b'{"schema":"hepta.hia.native-wheel-build.v1","passed":true,"release_format":"collection","package":',
    'JSON_PIN': b'{"bytes":', 'JSON_SHA': b',"sha256":"',
    'JSON_COMPILER': b',"compiler":', 'JSON_COLD': b',"cold":',
    'JSON_ORDINARY': b',"ordinary_dispatch":', 'JSON_DISPATCH': b',"wheel_dispatch":',
    'JSON_WHEEL': b',"wheel":', 'JSON_SOURCE_COUNT': b',"source_count":',
    'JSON_MEMBERS': b',"members":', 'JSON_VOLUMES': b',"volumes":',
    'JSON_WHEEL_MEMBERS': b',"wheel_members":[',
    'JSON_MEMBER_NAME': b'{"name":"', 'JSON_MEMBER_MODE': b'","mode":',
    'JSON_MEMBER_BYTES': b',"bytes":',
    'JSON_END': (b',"zip_readback_verified":true,"dispatch_qualification":{"passed":true,"exact_native_v2_cold_admitted":true,'
                 b'"negative_admission_controls":2,"source_seed_reproduces_current_B3":true,'
                 b'"ordinary_reproduced_equal":true,"layout_modes":[1,2]},'
                 b'"source_and_package_fenced":true,"published":true}\n'),
}
MAGICS = {**original.MAGICS, 'OWNER': b'HIAWOWN1', 'SUB': b'HIASUB03',
          'SET': b'HIASET01', 'REL01': b'HIAREL01', 'REL02': b'HIAREL02',
          'WHEEL_REQUEST': b'HIAWSC01'}


def _closure(names, available):
    needed, queue = set(), list(names)
    while queue:
        name = queue.pop()
        if name in needed:
            continue
        if name not in available:
            raise ValueError('missing HIA owner function: ' + name)
        needed.add(name)
        for item in ast.walk(ast.parse(available[name])):
            if isinstance(item, ast.Call) and isinstance(item.func, ast.Name) and item.func.id in available:
                queue.append(item.func.id)
    return '\n\n'.join(available[name] for name in names) + '\n\n' + '\n\n'.join(
        source for name, source in available.items() if name in needed and name not in names) + '\n'


def policy_source(*, stage=False):
    available = functions()
    words = dict(SLOTS)
    constants = []
    cursor = 600000

    def data(name, raw):
        nonlocal cursor
        position = cursor
        words['C_' + name], words['L_' + name] = position, len(raw)
        constants.extend(original._constant_data_writes(position, raw))
        cursor = (position + len(raw) + 16) & ~7
        return position

    for name, raw in TEXT.items():
        data(name, raw)
    rows = [(data('REQUIRED_' + str(i), name.encode()), len(name))
            for i, name in enumerate(REQUIRED)]
    words['C_REQUIRED'] = cursor
    for row in rows:
        for value in row:
            constants.append(f'    put(w, {cursor}, {value})')
            cursor += 8
    words['C_DAG_PATHS'], words['N_DAGS'] = cursor, 1
    for value in (words['C_WHEEL_RECIPE'], words['L_WHEEL_RECIPE']):
        constants.append(f'    put(w, {cursor}, {value})')
        cursor += 8
    if cursor >= 700000:
        raise ValueError('wheel constants overlap original comparison scratch')
    words.update({'MAGIC_' + key: int.from_bytes(raw, 'little') for key, raw in MAGICS.items()})
    if stage:
        dag = _replace_once(original.DAG_POLICY, 'return resume(s, o, w, 6000)',
                             'return resume(s, o, w, 7200)')
        available.update(_functions(dag))
        available['stage'] = '''def stage(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(o) != 128 or length(w) != 4194304:
        return 0
    if get(w, 0) >= 7600 and get(w, 0) < 7800:
        return wheel_zip(s, o, w, get(w, 0), get(w, 8))
    return dag(s, o, w, get(w, 0), get(w, 8))'''
        source = _closure(('stage',), available)
    else:
        available['constants'] = 'def constants(w:mutbuf) -> u64:\n' + '\n'.join(constants) + '\n    return 0\n'
        available.update(_functions(original._CONSTANT_ZERO_WORDS))
        source = _closure(('advance',), available)
    for name, value in words.items():
        source = re.sub(r'\b' + name + r'\b', str(value), source)
    unresolved = sorted(set(re.findall(r'\b(?:C|L|N|MAGIC|W|Z)_[A-Z_]+\b', source)))
    if unresolved:
        raise ValueError('unresolved native wheel constants: ' + repr(unresolved))
    return source


def outputs():
    result = {}
    for path, source, module in (
        (POLICY_PATH, policy_source(), 'native_wheel_owner'),
        (DAG_PATH, policy_source(stage=True), 'native_wheel_dag'),
        (PACKER_PATH, original.packer_source(), 'native_wheel_owner_packer'),
    ):
        result[path] = original.render_assembly(original.document(source, module)).encode()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    for name, raw in outputs().items():
        path = ROOT / name
        if args.check:
            if path.read_bytes() != raw:
                raise ValueError('native wheel owner source is stale: ' + name)
        else:
            path.write_bytes(raw)
        print(name, len(raw))


if __name__ == '__main__':
    main()

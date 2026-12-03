"""Author the native command wheel byte owner for HIAREL01/HIAREL02.

The Python generator is authoring only. The emitted HIA admits the complete
package, checks its independently supplied SHA256, sorts/validates members,
computes SHA256/CRC32/RECORD, and emits every ZIP and metadata byte. No retained
Python library, import hook, script stub, zlib, hashlib or ZIP implementation is
part of the produced archive or its native execution path.

The three buffer views must not overlap. The fixed syscall carrier enforces
this precondition and makes the complete input read-only before entry. This
owner preserves the release package's 384-member/256-MiB envelope, including
empty data members; its native command boundary additionally rejects Python
module names and requires executable members to have the ELF64 LE signature.
That signature is not a replacement for source-bound executable qualification.
"""
from __future__ import annotations

import argparse
import ast
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_cold_sha256_stream import source_program as cold_sha_source
from tools.generate_hia_sha256 import INITIAL, ROUND
from tools.generate_hia_system_jobctl_request import document

ROOT = Path(__file__).resolve().parents[1]
WORK_BYTES = 256 << 10
MAX_RELEASE_MEMBERS = 384
V1_WIRE_LIMIT = 128 << 20
RELEASE_WIRE_LIMIT = 256 << 20
TABLE = 8192
ROW_BYTES = 96
RECORD = 64 << 10
NAME = 4096
META = 4608
DIGEST = 1280
CRC_TABLE = 2048
PREFIX = b'hia_core-0.3.0.data/scripts/'
DIST = b'hia_core-0.3.0.dist-info/'
LITERALS = (
    PREFIX,
    DIST + b'METADATA',
    DIST + b'WHEEL',
    DIST + b'native-package.json',
    DIST + b'RECORD',
    b'Metadata-Version: 2.1\nName: hia-core\nVersion: 0.3.0\nSummary: HIA Core\nRequires-Python: >=3.11\n\n',
    b'Wheel-Version: 1.0\nGenerator: hepta.hia.native-wheel.v1\nRoot-Is-Purelib: false\nTag: py3-none-linux_x86_64\n',
    b'{"schema":"hepta.hia.native-wheel-package.v1","package_sha256":"',
    b'","package_bytes":',
    b',"member_count":',
    b'}\n',
    b',sha256=',
    b',,\n',
)

POLICY = r'''
def archive(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(w) < WORK_BYTES:
        return 4294967294
    if length(s) < 88 or length(s) - 64 > RELEASE_WIRE_LIMIT:
        return 4294967295
    if word_load(s, 0) != REQUEST_MAGIC or word_load(s, 8) > 1:
        return 4294967295
    if word_load(s, 16) != length(s) - 64 or word_load(s, 56) != 0:
        return 4294967295
    magic = word_load(s, 64)
    if (magic != PACKAGE_MAGIC and magic != EXTENDED_PACKAGE_MAGIC) or word_load(s, 80) != 0:
        return 4294967295
    count = word_load(s, 72)
    extended = count > 256 or length(s) - 64 > V1_WIRE_LIMIT
    if count == 0 or count > MAX_RELEASE_MEMBERS or (magic == EXTENDED_PACKAGE_MAGIC) != extended:
        return 4294967295
    at = 88
    i = 0
    while i < count:
        if at > length(s) or length(s) - at < 24:
            return 4294967295
        n = word_load(s, at)
        mode = word_load(s, at + 8)
        size = word_load(s, at + 16)
        at = at + 24
        if n == 0 or n > 127 or n > length(s) - at:
            return 4294967295
        if mode != 256 and mode != 320:
            return 4294967295
        if name_ok(s, at, n) == 0:
            return 4294967295
        data = at + n
        if size > length(s) - data:
            return 4294967295
        if mode == 320:
            if size < 7 or word4(s, data) != 1179403647:
                return 4294967295
            if byte(s, data + 4) != 2 or byte(s, data + 5) != 1 or byte(s, data + 6) != 1:
                return 4294967295
        row = TABLE + i * ROW_BYTES
        word_store(w, row, at)
        word_store(w, row + 8, n)
        word_store(w, row + 16, data)
        word_store(w, row + 24, size)
        word_store(w, row + 32, mode)
        at = data + size
        i = i + 1
    if at != length(s):
        return 4294967295
    sort(s, w, count)
    i = 1
    while i < count:
        if compare_names(s, w, i - 1, i) == 0:
            return 4294967295
        i = i + 1
    sha_read(s, 64, length(s) - 64, w)
    i = 0
    while i < 32:
        if byte(w, DIGEST + i) != byte(s, 24 + i):
            return 4294967293
        i = i + 1
    crc_init(w)
    record_n = 0
    local_n = 0
    central_n = 0
    i = 0
    while i < count + 3:
        name_n = member_name(s, w, count, i)
        row = TABLE + i * ROW_BYTES
        if i < count:
            size = word_load(w, row + 24)
            base = word_load(w, row + 16)
            sha_read(s, base, size, w)
            crc = crc_read(s, base, size, w)
        else:
            size = metadata(s, w, count, i - count)
            word_store(w, row + 24, size)
            word_store(w, row + 32, 256)
            sha_work(w, META, size)
            crc = crc_work(w, META, size)
        word_store(w, row + 40, local_n)
        word_store(w, row + 48, crc)
        word_store(w, row + 56, name_n)
        record_n = record_row(w, record_n, name_n, size)
        local_n = local_n + 30 + name_n + size
        central_n = central_n + 46 + name_n
        i = i + 1
    name_n = member_name(s, w, count, count + 3)
    move_work(w, NAME, RECORD + record_n, name_n)
    record_n = record_n + name_n
    record_n = literal_12(w, RECORD + record_n) - RECORD
    if RECORD + record_n > length(w):
        return 4294967294
    row = TABLE + (count + 3) * ROW_BYTES
    word_store(w, row + 24, record_n)
    word_store(w, row + 32, 256)
    word_store(w, row + 40, local_n)
    word_store(w, row + 48, crc_work(w, RECORD, record_n))
    word_store(w, row + 56, name_n)
    local_n = local_n + 30 + name_n + record_n
    central_n = central_n + 46 + name_n
    total = local_n + central_n + 22
    if total > 4294967292 or local_n > 4294967295 or central_n > 4294967295:
        return 4294967295
    if word_load(s, 8) == 0:
        if length(o) < 32:
            return 4294967294
        word_store(o, 0, REPLY_MAGIC)
        word_store(o, 8, total)
        word_store(o, 16, count + 4)
        word_store(o, 24, record_n)
        return 32
    if length(o) < total:
        return 4294967294
    i = 0
    central = local_n
    while i < count + 4:
        row = TABLE + i * ROW_BYTES
        name_n = member_name(s, w, count, i)
        offset = word_load(w, row + 40)
        size = word_load(w, row + 24)
        crc = word_load(w, row + 48)
        zip_local(o, offset, name_n, size, crc)
        copy_work(w, NAME, o, offset + 30, name_n)
        data = offset + 30 + name_n
        if i < count:
            copy_read(s, word_load(w, row + 16), o, data, size)
        else:
            if i < count + 3:
                metadata(s, w, count, i - count)
                copy_work(w, META, o, data, size)
            else:
                copy_work(w, RECORD, o, data, size)
        zip_central(o, central, name_n, size, crc, offset, word_load(w, row + 32))
        copy_work(w, NAME, o, central + 46, name_n)
        central = central + 46 + name_n
        i = i + 1
    zip_end(o, central, count + 4, central_n, local_n)
    return total

def name_ok(s:readbuf, at:u64, n:u64) -> u64:
    i = 0
    while i < n:
        ch = byte(s, at + i)
        allowed = 0
        if (ch >= 48 and ch <= 57) or (ch >= 65 and ch <= 90) or (ch >= 97 and ch <= 122):
            allowed = 1
        if allowed == 0 and (i == 0 or (ch != 46 and ch != 95 and ch != 45)):
            return 0
        i = i + 1
    if n >= 3:
        if byte(s, at + n - 3) == 46 and byte(s, at + n - 2) == 112 and byte(s, at + n - 1) == 121:
            return 0
    if n >= 4:
        if byte(s, at + n - 4) == 46 and byte(s, at + n - 3) == 112 and byte(s, at + n - 2) == 121:
            if byte(s, at + n - 1) == 99 or byte(s, at + n - 1) == 111:
                return 0
        if byte(s, at + n - 4) == 46 and byte(s, at + n - 3) == 112 and byte(s, at + n - 2) == 116 and byte(s, at + n - 1) == 104:
            return 0
    return 1

def compare_names(s:readbuf, w:mutbuf, a:u64, b:u64) -> u64:
    aa = word_load(w, TABLE + a * ROW_BYTES)
    an = word_load(w, TABLE + a * ROW_BYTES + 8)
    bb = word_load(w, TABLE + b * ROW_BYTES)
    bn = word_load(w, TABLE + b * ROW_BYTES + 8)
    i = 0
    while i < an and i < bn:
        av = byte(s, aa + i)
        bv = byte(s, bb + i)
        if av < bv:
            return 1
        if av > bv:
            return 2
        i = i + 1
    if an < bn:
        return 1
    if an > bn:
        return 2
    return 0

def swap(w:mutbuf, a:u64, b:u64) -> u64:
    aa = TABLE + a * ROW_BYTES
    bb = TABLE + b * ROW_BYTES
    i = 0
    while i < 5:
        av = word_load(w, aa + i * 8)
        word_store(w, aa + i * 8, word_load(w, bb + i * 8))
        word_store(w, bb + i * 8, av)
        i = i + 1
    return 0

def sift(s:readbuf, w:mutbuf, root:u64, end:u64) -> u64:
    while root * 2 + 1 < end:
        child = root * 2 + 1
        if child + 1 < end:
            if compare_names(s, w, child, child + 1) == 1:
                child = child + 1
        if compare_names(s, w, root, child) != 1:
            return 0
        swap(w, root, child)
        root = child
    return 0

def sort(s:readbuf, w:mutbuf, count:u64) -> u64:
    start = count // 2
    while start > 0:
        start = start - 1
        sift(s, w, start, count)
    end = count
    while end > 1:
        end = end - 1
        swap(w, 0, end)
        sift(s, w, 0, end)
    return 0

def member_name(s:readbuf, w:mutbuf, count:u64, index:u64) -> u64:
    if index < count:
        at = literal_0(w, NAME)
        n = word_load(w, TABLE + index * ROW_BYTES + 8)
        copy_read(s, word_load(w, TABLE + index * ROW_BYTES), w, at, n)
        return at + n - NAME
    if index == count:
        return literal_1(w, NAME) - NAME
    if index == count + 1:
        return literal_2(w, NAME) - NAME
    if index == count + 2:
        return literal_3(w, NAME) - NAME
    return literal_4(w, NAME) - NAME

def metadata(s:readbuf, w:mutbuf, count:u64, kind:u64) -> u64:
    if kind == 0:
        return literal_5(w, META) - META
    if kind == 1:
        return literal_6(w, META) - META
    at = literal_7(w, META)
    i = 0
    while i < 32:
        v = byte(s, 24 + i)
        store(w, at + i * 2, hex_digit(v >> 4))
        store(w, at + i * 2 + 1, hex_digit(v & 15))
        i = i + 1
    at = literal_8(w, at + 64)
    at = decimal(w, at, length(s) - 64)
    at = literal_9(w, at)
    at = decimal(w, at, count)
    return literal_10(w, at) - META

def record_row(w:mutbuf, used:u64, name_n:u64, size:u64) -> u64:
    at = RECORD + used
    move_work(w, NAME, at, name_n)
    at = literal_11(w, at + name_n)
    i = 0
    while i < 43:
        bit = i * 6
        byte_at = bit // 8
        shift = bit & 7
        value = byte(w, DIGEST + byte_at) << 8
        if byte_at < 31:
            value = value | byte(w, DIGEST + byte_at + 1)
        store(w, at + i, base64_digit((value >> (10 - shift)) & 63))
        i = i + 1
    store(w, at + 43, 44)
    at = decimal(w, at + 44, size)
    store(w, at, 10)
    return at + 1 - RECORD

def decimal(o:mutbuf, at:u64, value:u64) -> u64:
    scale = 1
    while value // scale >= 10:
        scale = scale * 10
    while scale > 0:
        store(o, at, 48 + (value // scale) % 10)
        at = at + 1
        scale = scale // 10
    return at

def hex_digit(v:u64) -> u64:
    if v < 10:
        return v + 48
    return v + 87

def base64_digit(v:u64) -> u64:
    if v < 26:
        return v + 65
    if v < 52:
        return v + 71
    if v < 62:
        return v - 4
    if v == 62:
        return 45
    return 95

def word4(s:readbuf, at:u64) -> u64:
    return byte(s, at) | (byte(s, at + 1) << 8) | (byte(s, at + 2) << 16) | (byte(s, at + 3) << 24)

def copy_read(s:readbuf, src:u64, o:mutbuf, dst:u64, size:u64) -> u64:
    i = 0
    while size - i >= 8:
        word_store(o, dst + i, word_load(s, src + i))
        i = i + 8
    while i < size:
        store(o, dst + i, byte(s, src + i))
        i = i + 1
    return 0

def putn(o:mutbuf, at:u64, value:u64, size:u64) -> u64:
    i = 0
    while i < size:
        store(o, at + i, (value >> (i * 8)) & 255)
        i = i + 1
    return 0

def zip_local(o:mutbuf, at:u64, name_n:u64, size:u64, crc:u64) -> u64:
    putn(o, at, 67324752, 4)
    putn(o, at + 4, 20, 2)
    putn(o, at + 6, 2048, 2)
    putn(o, at + 8, 0, 4)
    putn(o, at + 12, 33, 2)
    putn(o, at + 14, crc, 4)
    putn(o, at + 18, size, 4)
    putn(o, at + 22, size, 4)
    putn(o, at + 26, name_n, 2)
    putn(o, at + 28, 0, 2)
    return 0

def zip_central(o:mutbuf, at:u64, name_n:u64, size:u64, crc:u64, offset:u64, mode:u64) -> u64:
    putn(o, at, 33639248, 4)
    putn(o, at + 4, 788, 2)
    putn(o, at + 6, 20, 2)
    putn(o, at + 8, 2048, 2)
    putn(o, at + 10, 0, 4)
    putn(o, at + 14, 33, 2)
    putn(o, at + 16, crc, 4)
    putn(o, at + 20, size, 4)
    putn(o, at + 24, size, 4)
    putn(o, at + 28, name_n, 2)
    word_store(o, at + 30, 0)
    putn(o, at + 38, (32768 | mode) << 16, 4)
    putn(o, at + 42, offset, 4)
    return 0

def zip_end(o:mutbuf, at:u64, count:u64, size:u64, offset:u64) -> u64:
    putn(o, at, 101010256, 4)
    putn(o, at + 4, 0, 4)
    putn(o, at + 8, count, 2)
    putn(o, at + 10, count, 2)
    putn(o, at + 12, size, 4)
    putn(o, at + 16, offset, 4)
    putn(o, at + 20, 0, 2)
    return 0

def crc_init(w:mutbuf) -> u64:
    i = 0
    while i < 256:
        value = i
        j = 0
        while j < 8:
            if value & 1 != 0:
                value = (value >> 1) ^ 3988292384
            else:
                value = value >> 1
            j = j + 1
        word_store(w, CRC_TABLE + i * 8, value)
        i = i + 1
    return 0

def crc_read(s:readbuf, at:u64, size:u64, w:mutbuf) -> u64:
    crc = 4294967295
    i = 0
    while i < size:
        crc = (crc >> 8) ^ word_load(w, CRC_TABLE + ((crc ^ byte(s, at + i)) & 255) * 8)
        i = i + 1
    return crc ^ 4294967295

def sha_read(s:readbuf, at:u64, size:u64, w:mutbuf) -> u64:
    sha_init(w)
    padded = (size + 72) & 18446744073709551552
    block = 0
    while block < padded:
        if block < size and size - block >= 64:
            i = 0
            while i < 64:
                word_store(w, 1112 + i, word_load(s, at + block + i))
                i = i + 8
        else:
            i = 0
            while i < 64:
                index = block + i
                value = 0
                if index < size:
                    value = byte(s, at + index)
                else:
                    if index == size:
                        value = 128
                    else:
                        if index >= padded - 8:
                            value = ((size << 3) >> ((padded - 1 - index) * 8)) & 255
                store(w, 1112 + i, value)
                i = i + 1
        sha_compress(w)
        block = block + 64
    i = 0
    while i < 8:
        value = word_load(w, 1024 + i * 8)
        j = 0
        while j < 4:
            store(w, DIGEST + i * 4 + j, (value >> ((3 - j) * 8)) & 255)
            j = j + 1
        i = i + 1
    return 0
'''


def source_program():
    source = POLICY
    for old, new in [('copy_read', 'copy_work'), ('copy_read', 'move_work'), ('crc_read', 'crc_work'), ('sha_read', 'sha_work')]:
        node = next(n for n in ast.parse(POLICY).body if isinstance(n, ast.FunctionDef) and n.name == old)
        node.name = new
        node.args.args[0].annotation = ast.Name(id='mutbuf')
        if new != 'copy_work':
            aliases = {'s': 'w', 'o': 'w'} if new == 'move_work' else {'s': 'w'}
            node.args.args[0].arg = 'w'
            node.args.args = [a for i, a in enumerate(node.args.args) if i == 0 or a.arg not in ('o', 'w')]
            class Rename(ast.NodeTransformer):
                def visit_Name(self, value):
                    if value.id in aliases:
                        value.id = aliases[value.id]
                    return value
            node = Rename().visit(node)
        source += '\n' + ast.unparse(ast.fix_missing_locations(node)) + '\n'
    source += '\ndef sha_init(w:mutbuf) -> u64:\n'
    for i, value in enumerate(ROUND):
        source += f'    word_store(w, {i * 8}, {value})\n'
    for i, value in enumerate(INITIAL):
        source += f'    word_store(w, {1024 + i * 8}, {value})\n'
    source += '    return 0\n'
    compress = next(n for n in ast.parse(cold_sha_source()).body if isinstance(n, ast.FunctionDef) and n.name == 'compress')
    compress.name = 'sha_compress'
    source += '\n' + ast.unparse(ast.fix_missing_locations(compress)) + '\n'
    for index, raw in enumerate(LITERALS):
        source += f'\ndef literal_{index}(o:mutbuf, at:u64) -> u64:\n'
        for at in range(0, len(raw), 8):
            part = raw[at:at + 8]
            if len(part) == 8:
                source += f'    word_store(o, at + {at}, {int.from_bytes(part, "little")})\n'
            else:
                for j, byte in enumerate(part):
                    source += f'    store(o, at + {at + j}, {byte})\n'
        source += f'    return at + {len(raw)}\n'
    constants = dict(WORK_BYTES=WORK_BYTES, TABLE=TABLE, ROW_BYTES=ROW_BYTES, RECORD=RECORD,
                     MAX_RELEASE_MEMBERS=MAX_RELEASE_MEMBERS, V1_WIRE_LIMIT=V1_WIRE_LIMIT,
                     RELEASE_WIRE_LIMIT=RELEASE_WIRE_LIMIT,
                     NAME=NAME, META=META, DIGEST=DIGEST, CRC_TABLE=CRC_TABLE,
                     REQUEST_MAGIC=int.from_bytes(b'HIANWQ01', 'little'),
                     REPLY_MAGIC=int.from_bytes(b'HIANWR01', 'little'),
                     PACKAGE_MAGIC=int.from_bytes(b'HIAREL01', 'little'),
                     EXTENDED_PACKAGE_MAGIC=int.from_bytes(b'HIAREL02', 'little'))
    class Constants(ast.NodeTransformer):
        def visit_Name(self, node):
            if node.id in constants:
                return ast.copy_location(ast.Constant(constants[node.id]), node)
            return node
    return ast.unparse(ast.fix_missing_locations(Constants().visit(ast.parse(source)))) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'examples/hia_bootstrap/native_wheel_archive.hepta')
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    doc = document(source_program(), 'native_wheel_archive')
    raw = render_assembly(doc).encode()
    if args.check:
        assert args.output.read_bytes() == raw
    else:
        args.output.write_bytes(raw)
    print(args.output, len(raw), len(doc['functions']),
          sum(len(f['blocks']) for f in doc['functions']),
          sum(len(b['ops']) for f in doc['functions'] for b in f['blocks']), flush=True)


if __name__ == '__main__':
    main()

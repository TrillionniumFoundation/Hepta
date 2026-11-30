"""Independent bounded ZIP readback in the native wheel owner's DAG capsule.

This reader consumes the actual writer result through pread and the retained
native streaming SHA capsule. Expected members come from the admitted complete
collection, with only the already qualified dispatcher replaced. It does not
reuse the ZIP writer's planning or framing functions. CRC, every local and
central record, exact metadata, and the complete RECORD are checked before the
owner creates or links its final publication. The largest read is 64 KiB;
neither the package nor the wheel is copied into this workspace.
"""

SLOTS = {
    'Z_INDEX': 1760000, 'Z_AT': 1760008, 'Z_MANIFEST_AT': 1760016,
    'Z_RECORD_SIZE': 1760024, 'Z_CONTENT_BASE': 1760032,
    'Z_PAYLOAD_AT': 1760040, 'Z_READ': 1760048, 'Z_READ_SIZE': 1760056,
    'Z_CRC': 1760064, 'Z_CENTRAL_AT': 1760072,
    'Z_CENTRAL_SIZE': 1760080, 'Z_VERIFIED': 1760088,
    'Z_HEADER': 1770000, 'Z_CRC_TABLE': 1774096,
    'Z_ROWS': 2300000, 'Z_ROW_BYTES': 272,
    'Z_META': 2450000, 'Z_RECORD': 2500000,
    'Z_RECORD_LIMIT': 131072,
}

TEXT = {
    'Z_PREFIX': b'hia_core-0.3.0.data/scripts/',
    'Z_METADATA_NAME': b'hia_core-0.3.0.dist-info/METADATA',
    'Z_WHEEL_NAME': b'hia_core-0.3.0.dist-info/WHEEL',
    'Z_PACKAGE_NAME': b'hia_core-0.3.0.dist-info/native-package.json',
    'Z_RECORD_NAME': b'hia_core-0.3.0.dist-info/RECORD',
    'Z_METADATA': (b'Metadata-Version: 2.1\nName: hia-core\nVersion: 0.3.0\n'
                   b'Summary: HIA Core\nRequires-Python: >=3.11\n\n'),
    'Z_WHEEL': (b'Wheel-Version: 1.0\nGenerator: hepta.hia.native-wheel-set.v1\n'
                b'Root-Is-Purelib: false\nTag: py3-none-linux_x86_64\n'),
    'Z_PACKAGE_START': b'{"schema":"hepta.hia.native-wheel-set-package.v1","package_sha256":"',
    'Z_PACKAGE_BYTES': b'","package_bytes":',
    'Z_PACKAGE_COUNT': b',"member_count":',
    'Z_PACKAGE_VOLUMES': b',"volumes":',
    'Z_PACKAGE_ORDINARY': b',"original_dispatcher_sha256":"',
    'Z_PACKAGE_DISPATCH': b'","wheel_dispatcher_sha256":"',
    'Z_PACKAGE_END': b'"}\n',
    'Z_RECORD_HASH': b',sha256=',
    'Z_RECORD_SELF': b',,\n',
}

SOURCE = r'''def wheel_zip(s:readbuf, o:mutbuf, w:mutbuf, phase:u64, r:u64) -> u32:
    if phase >= 7700 and phase < 7710:
        return zip_payload(s, o, w, phase, r)
    if failed(r):
        return finish(o, w, 74)
    if phase == 7600:
        if get(w, W_COUNT) == 0 or get(w, W_COUNT) > 384 or get(w, W_VOLUMES) == 0 or get(w, W_VOLUMES) > 4:
            return finish(o, w, 65)
        if get(w, W_WHEEL_SIZE) < 22 or get(w, W_WHEEL_SIZE) > W_ZIP_LIMIT or get(w, W_WHEEL_FD) < 3:
            return finish(o, w, 65)
        if get(w, W_COLD_CONTROLS) != 3 or get(w, W_RECIPE_GATE) != 1:
            return finish(o, w, 65)
        copy(s, w, W_PACKAGE_DIGEST, length(s) - 48, 32)
        put(w, Z_VERIFIED, 0)
        put(w, Z_INDEX, 0)
        put(w, Z_AT, 0)
        put(w, Z_RECORD_SIZE, 0)
        put(w, Z_MANIFEST_AT, W_MANIFEST + 64 + get(w, W_VOLUMES) * 64)
        zip_crc_table(w)
        return resume(s, o, w, 7601)
    if phase == 7601:
        if get(w, Z_INDEX) == get(w, W_COUNT) + 4:
            if get(w, Z_MANIFEST_AT) != W_MANIFEST + get(w, W_MANIFEST_SIZE):
                return finish(o, w, 65)
            put(w, Z_CENTRAL_AT, get(w, Z_AT))
            put(w, Z_INDEX, 0)
            return resume(s, o, w, 7630)
        if zip_expected(w) == 0:
            return finish(o, w, 65)
        row = Z_ROWS + get(w, Z_INDEX) * Z_ROW_BYTES
        at = get(w, Z_AT)
        n = get(w, row + 16)
        size = get(w, row)
        if at > get(w, W_WHEEL_SIZE) or 30 + n > get(w, W_WHEEL_SIZE) - at:
            return finish(o, w, 65)
        if size > get(w, W_WHEEL_SIZE) - at - 30 - n:
            return finish(o, w, 65)
        put(w, row + 24, at)
        return reading(o, w, get(w, W_WHEEL_FD), Z_HEADER, 30 + n, at, 7602)
    if phase == 7602:
        row = Z_ROWS + get(w, Z_INDEX) * Z_ROW_BYTES
        if zip_local_valid(w, row) == 0:
            return finish(o, w, 65)
        put(w, row + 96, getn(w, Z_HEADER + 14, 4))
        put(w, Z_PAYLOAD_AT, get(w, Z_AT) + 30 + get(w, row + 16))
        put(w, Z_READ, 0)
        put(w, Z_CRC, 4294967295)
        return sha(o, w, 7700, 0, 1)
    if phase == 7630:
        if get(w, Z_INDEX) == get(w, W_COUNT) + 4:
            if get(w, Z_AT) > get(w, W_WHEEL_SIZE) or get(w, W_WHEEL_SIZE) - get(w, Z_AT) != 22:
                return finish(o, w, 65)
            put(w, Z_CENTRAL_SIZE, get(w, Z_AT) - get(w, Z_CENTRAL_AT))
            return reading(o, w, get(w, W_WHEEL_FD), Z_HEADER, 22, get(w, Z_AT), 7632)
        row = Z_ROWS + get(w, Z_INDEX) * Z_ROW_BYTES
        n = get(w, row + 16)
        if get(w, Z_AT) > get(w, W_WHEEL_SIZE) or 46 + n > get(w, W_WHEEL_SIZE) - get(w, Z_AT):
            return finish(o, w, 65)
        return reading(o, w, get(w, W_WHEEL_FD), Z_HEADER, 46 + n, get(w, Z_AT), 7631)
    if phase == 7631:
        row = Z_ROWS + get(w, Z_INDEX) * Z_ROW_BYTES
        if zip_central_valid(w, row) == 0:
            return finish(o, w, 65)
        put(w, Z_AT, get(w, Z_AT) + 46 + get(w, row + 16))
        put(w, Z_INDEX, get(w, Z_INDEX) + 1)
        return resume(s, o, w, 7630)
    if phase == 7632:
        if getn(w, Z_HEADER, 4) != 101010256 or getn(w, Z_HEADER + 4, 4) != 0 or getn(w, Z_HEADER + 20, 2) != 0:
            return finish(o, w, 65)
        if getn(w, Z_HEADER + 8, 2) != get(w, W_COUNT) + 4 or getn(w, Z_HEADER + 10, 2) != get(w, W_COUNT) + 4:
            return finish(o, w, 65)
        if getn(w, Z_HEADER + 12, 4) != get(w, Z_CENTRAL_SIZE) or getn(w, Z_HEADER + 16, 4) != get(w, Z_CENTRAL_AT):
            return finish(o, w, 65)
        put(w, Z_VERIFIED, 1)
        return resume(s, o, w, 7217)
    return finish(o, w, 65)

def zip_payload(s:readbuf, o:mutbuf, w:mutbuf, phase:u64, r:u64) -> u32:
    row = Z_ROWS + get(w, Z_INDEX) * Z_ROW_BYTES
    if phase == 7700 or phase == 7702:
        if r != 0:
            return finish(o, w, 74)
        if get(w, Z_READ) == get(w, row):
            return sha(o, w, 7703, 2, 1)
        if get(w, Z_READ) > get(w, row):
            return finish(o, w, 65)
        count = minimum(65536, get(w, row) - get(w, Z_READ))
        put(w, Z_READ_SIZE, count)
        return reading(o, w, get(w, W_WHEEL_FD), 65537, count, get(w, Z_PAYLOAD_AT) + get(w, Z_READ), 7701)
    if phase == 7701:
        if get(w, Z_CONTENT_BASE) != 0:
            if same(w, get(w, Z_CONTENT_BASE) + get(w, Z_READ), 65537, get(w, Z_READ_SIZE)) == 0:
                return finish(o, w, 65)
        put(w, Z_CRC, zip_crc(w, get(w, Z_CRC), 65537, get(w, Z_READ_SIZE)))
        put(w, Z_READ, get(w, Z_READ) + get(w, Z_READ_SIZE))
        return sha(o, w, 7702, 1, get(w, Z_READ_SIZE) + 1)
    if phase == 7703:
        if r != 32:
            return finish(o, w, 74)
        if (get(w, Z_CRC) ^ 4294967295) != get(w, row + 96):
            return finish(o, w, 65)
        if get(w, Z_INDEX) < get(w, W_COUNT) and same(w, row + 32, 4096, 32) == 0:
            return finish(o, w, 65)
        copyw(w, row + 64, 4096, 32)
        if get(w, Z_INDEX) < get(w, W_COUNT) + 3:
            if zip_record_row(w, row) == 0:
                return finish(o, w, 65)
        put(w, Z_AT, get(w, Z_PAYLOAD_AT) + get(w, row))
        put(w, Z_INDEX, get(w, Z_INDEX) + 1)
        return resume(s, o, w, 7601)
    return finish(o, w, 65)

def zip_expected(w:mutbuf) -> u64:
    index = get(w, Z_INDEX)
    if index >= get(w, W_COUNT) + 4 or index >= 388:
        return 0
    row = Z_ROWS + index * Z_ROW_BYTES
    put(w, Z_CONTENT_BASE, 0)
    if index < get(w, W_COUNT):
        meta = get(w, Z_MANIFEST_AT)
        end = W_MANIFEST + get(w, W_MANIFEST_SIZE)
        if meta > end or end - meta < 73:
            return 0
        n = get(w, meta)
        mode = get(w, meta + 8)
        size = get(w, meta + 16)
        if n == 0 or n > 127 or n > end - meta - 72 or size > W_SET_LIMIT:
            return 0
        if mode != 256 and mode != 320:
            return 0
        copyw(w, row + 104, C_Z_PREFIX, L_Z_PREFIX)
        copyw(w, row + 104 + L_Z_PREFIX, meta + 72, n)
        put(w, row + 16, L_Z_PREFIX + n)
        put(w, row + 8, mode)
        put(w, row, size)
        copyw(w, row + 32, meta + 40, 32)
        if n == L_CORE_NAME and same(w, meta + 72, C_CORE_NAME, L_CORE_NAME) == 1:
            if mode != 320:
                return 0
            put(w, row, get(w, W_DISPATCH_SIZE))
            copyw(w, row + 32, W_DISPATCH_DIGEST, 32)
        put(w, Z_MANIFEST_AT, meta + 72 + n)
        return 1
    put(w, row + 8, 256)
    kind = index - get(w, W_COUNT)
    if kind == 0:
        copyw(w, row + 104, C_Z_METADATA_NAME, L_Z_METADATA_NAME)
        put(w, row + 16, L_Z_METADATA_NAME)
        copyw(w, Z_META, C_Z_METADATA, L_Z_METADATA)
        put(w, row, L_Z_METADATA)
    if kind == 1:
        copyw(w, row + 104, C_Z_WHEEL_NAME, L_Z_WHEEL_NAME)
        put(w, row + 16, L_Z_WHEEL_NAME)
        copyw(w, Z_META, C_Z_WHEEL, L_Z_WHEEL)
        put(w, row, L_Z_WHEEL)
    if kind == 2:
        copyw(w, row + 104, C_Z_PACKAGE_NAME, L_Z_PACKAGE_NAME)
        put(w, row + 16, L_Z_PACKAGE_NAME)
        put(w, row, zip_metadata(w))
    if kind < 3:
        put(w, Z_CONTENT_BASE, Z_META)
        return 1
    copyw(w, row + 104, C_Z_RECORD_NAME, L_Z_RECORD_NAME)
    put(w, row + 16, L_Z_RECORD_NAME)
    used = get(w, Z_RECORD_SIZE)
    if used > Z_RECORD_LIMIT or L_Z_RECORD_NAME + L_Z_RECORD_SELF > Z_RECORD_LIMIT - used:
        return 0
    copyw(w, Z_RECORD + used, C_Z_RECORD_NAME, L_Z_RECORD_NAME)
    copyw(w, Z_RECORD + used + L_Z_RECORD_NAME, C_Z_RECORD_SELF, L_Z_RECORD_SELF)
    used = used + L_Z_RECORD_NAME + L_Z_RECORD_SELF
    put(w, Z_RECORD_SIZE, used)
    put(w, row, used)
    put(w, Z_CONTENT_BASE, Z_RECORD)
    return 1

def zip_metadata(w:mutbuf) -> u64:
    at = zip_text(w, Z_META, C_Z_PACKAGE_START, L_Z_PACKAGE_START)
    at = zip_digest_hex(w, at, W_PACKAGE_DIGEST)
    at = zip_text(w, at, C_Z_PACKAGE_BYTES, L_Z_PACKAGE_BYTES)
    at = decimal(w, at, get(w, W_SIZE))
    at = zip_text(w, at, C_Z_PACKAGE_COUNT, L_Z_PACKAGE_COUNT)
    at = decimal(w, at, get(w, W_COUNT))
    at = zip_text(w, at, C_Z_PACKAGE_VOLUMES, L_Z_PACKAGE_VOLUMES)
    at = decimal(w, at, get(w, W_VOLUMES))
    at = zip_text(w, at, C_Z_PACKAGE_ORDINARY, L_Z_PACKAGE_ORDINARY)
    at = zip_digest_hex(w, at, W_ORDINARY_DIGEST)
    at = zip_text(w, at, C_Z_PACKAGE_DISPATCH, L_Z_PACKAGE_DISPATCH)
    at = zip_digest_hex(w, at, W_DISPATCH_DIGEST)
    at = zip_text(w, at, C_Z_PACKAGE_END, L_Z_PACKAGE_END)
    return at - Z_META

def zip_text(w:mutbuf, at:u64, source:u64, count:u64) -> u64:
    copyw(w, at, source, count)
    return at + count

def zip_digest_hex(w:mutbuf, at:u64, digest:u64) -> u64:
    i = 0
    while i < 32:
        value = byte(w, digest + i)
        store(w, at + i * 2, hex_digit(value >> 4))
        store(w, at + i * 2 + 1, hex_digit(value & 15))
        i = i + 1
    return at + 64

def zip_record_row(w:mutbuf, row:u64) -> u64:
    used = get(w, Z_RECORD_SIZE)
    n = get(w, row + 16)
    if n == 0 or n > L_Z_PREFIX + 127 or used > Z_RECORD_LIMIT or n + 80 > Z_RECORD_LIMIT - used:
        return 0
    at = zip_text(w, Z_RECORD + used, row + 104, n)
    at = zip_text(w, at, C_Z_RECORD_HASH, L_Z_RECORD_HASH)
    i = 0
    while i < 43:
        bit = i * 6
        first = bit >> 3
        value = byte(w, row + 64 + first) << 8
        if first < 31:
            value = value | byte(w, row + 65 + first)
        store(w, at + i, zip_base64((value >> (10 - (bit & 7))) & 63))
        i = i + 1
    store(w, at + 43, 44)
    at = decimal(w, at + 44, get(w, row))
    store(w, at, 10)
    put(w, Z_RECORD_SIZE, at + 1 - Z_RECORD)
    return 1

def zip_base64(value:u64) -> u64:
    if value < 26:
        return value + 65
    if value < 52:
        return value + 71
    if value < 62:
        return value - 4
    return choose(value == 62, 45, 95)

def zip_local_valid(w:mutbuf, row:u64) -> u64:
    if getn(w, Z_HEADER, 4) != 67324752 or getn(w, Z_HEADER + 4, 2) != 20 or getn(w, Z_HEADER + 6, 2) != 2048:
        return 0
    if getn(w, Z_HEADER + 8, 4) != 0 or getn(w, Z_HEADER + 12, 2) != 33 or getn(w, Z_HEADER + 28, 2) != 0:
        return 0
    size = get(w, row)
    n = get(w, row + 16)
    if getn(w, Z_HEADER + 18, 4) != size or getn(w, Z_HEADER + 22, 4) != size or getn(w, Z_HEADER + 26, 2) != n:
        return 0
    return same(w, Z_HEADER + 30, row + 104, n)

def zip_central_valid(w:mutbuf, row:u64) -> u64:
    if getn(w, Z_HEADER, 4) != 33639248 or getn(w, Z_HEADER + 4, 2) != 788 or getn(w, Z_HEADER + 6, 2) != 20:
        return 0
    if getn(w, Z_HEADER + 8, 2) != 2048 or getn(w, Z_HEADER + 10, 4) != 0 or getn(w, Z_HEADER + 14, 2) != 33:
        return 0
    if getn(w, Z_HEADER + 16, 4) != get(w, row + 96) or getn(w, Z_HEADER + 20, 4) != get(w, row) or getn(w, Z_HEADER + 24, 4) != get(w, row):
        return 0
    n = get(w, row + 16)
    if getn(w, Z_HEADER + 28, 2) != n or get(w, Z_HEADER + 30) != 0:
        return 0
    if getn(w, Z_HEADER + 38, 4) != (32768 | get(w, row + 8)) << 16 or getn(w, Z_HEADER + 42, 4) != get(w, row + 24):
        return 0
    return same(w, Z_HEADER + 46, row + 104, n)

def zip_crc_table(w:mutbuf) -> u64:
    index = 0
    while index < 256:
        value = index
        bit = 0
        while bit < 8:
            if value & 1 != 0:
                value = (value >> 1) ^ 3988292384
            else:
                value = value >> 1
            bit = bit + 1
        put(w, Z_CRC_TABLE + index * 8, value)
        index = index + 1
    return 0

def zip_crc(w:mutbuf, crc:u64, at:u64, count:u64) -> u64:
    index = 0
    while index < count:
        crc = (crc >> 8) ^ get(w, Z_CRC_TABLE + ((crc ^ byte(w, at + index)) & 255) * 8)
        index = index + 1
    return crc
'''

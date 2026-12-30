"""Independent byte-level readback for the specific text-only static links here."""
import struct


def check(ok, why):
    if not ok:
        raise ValueError(why)


def parts(raw):
    check(raw[:7] == b'\x7fELF\x02\x01\x01' and raw[16:20] == b'\x01\0>\0',
          'expected x86-64 ET_REL')
    table, = struct.unpack_from('<Q', raw, 40)
    entsize, nsects = struct.unpack_from('<HH', raw, 58)
    check(entsize == 64 and nsects in (6, 7), 'unexpected section table')
    sections = [struct.unpack_from('<II4QIIQQ', raw, table + 64*i) for i in range(nsects)]
    check([i for i, s in enumerate(sections) if s[2] & 2] == [1], 'extra loaded sections')
    text = sections[1]
    check(text[1:3] == (1, 6) and text[8] == 16, 'expected RX text with 16-byte alignment')
    symbols, = (s for s in sections if s[1] == 2)
    relocations, = (s for s in sections if s[1] == 4)
    check(relocations[7] == 1 and relocations[9] == symbols[9] == 24, 'unexpected ELF record type')

    def contents(section):
        start, size = section[4:6]
        check(start + size <= len(raw), 'short section')
        return raw[start:start + size]

    body = contents(text)
    strings = contents(sections[symbols[6]])
    names, definitions, imports, calls = [], {}, set(), []
    for offset, info, other, section, value, size in struct.iter_unpack('<IBBHQQ', contents(symbols)):
        name = strings[offset:strings.index(b'\0', offset)].decode('ascii')
        names.append(name)
        if not info >> 4:
            continue
        check(info == 18 and not other and name and name not in definitions and name not in imports,
              'unexpected or repeated symbol')
        if section == 0:
            imports.add(name)
        else:
            check(section == 1 and size > 0 and value + size <= len(body), 'bad global function')
            definitions[name] = value
    for offset, info, addend in struct.iter_unpack('<QQq', contents(relocations)):
        check(info & 0xffffffff == 4 and addend == -4 and offset > 0 and
              body[offset-1:offset+4] == b'\xe8\0\0\0\0', 'bad PLT32 call')
        name = names[info >> 32]
        check(name in imports, 'unexpected call relocation')
        calls.append((offset, name))
    check({name for _, name in calls} == imports, 'unused or missing import')
    return body, definitions, calls


def verify(objects, executable):
    # Rebuild the restricted ET_EXEC header, 16-byte aligned text and rel32 calls.
    result = bytearray(256)
    symbols, calls = {}, []
    for raw in objects:
        body, named, fixes = parts(raw)
        result.extend(bytes(-len(result) % 16))
        check(not set(named).intersection(symbols), 'symbol collision')
        symbols.update({k: len(result) + v for k, v in named.items()})
        calls.extend((len(result) + offset, name) for offset, name in fixes)
        result.extend(body)
    check(symbols['hia_probe'] == 256, 'unexpected entry point')
    for position, target in calls:
        check(result[position:position + 4] == bytes(4), 'overlapping relocation')
        struct.pack_into('<i', result, position, symbols[target] - position - 4)

    length = len(result)
    result.extend(bytes(-length % 4096))
    base = 0x400000
    result[:7] = b'\x7fELF\x02\x01\x01'
    struct.pack_into('<HHIQQQIHHHHHH', result, 16, 2, 62, 1, base + 232, 64, 0, 0,
                     64, 56, 3, 0, 0, 0)
    struct.pack_into('<II6Q', result, 64, 1, 5, 0, base, base, length, length, 4096)
    struct.pack_into('<II6Q', result, 120, 1, 6, len(result), base + len(result), base + len(result), 0, 0, 4096)
    struct.pack_into('<II6Q', result, 176, 0x6474e551, 6, 0, 0, 0, 0, 0, 16)
    # clear rbp; align rsp; call the first entry; exit(result); ud2
    result[232:255] = bytes.fromhex('31ed 4883e4f0 e8 0d000000 4889c7 b83c000000 0f05 0f0b')
    check(result == executable, 'complete text/relocation/ELF readback mismatch')
    return len(calls)

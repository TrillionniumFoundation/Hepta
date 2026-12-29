"""Read a restricted constant-only function directly from the end of an AArch64 ELF."""
from __future__ import annotations

from struct import unpack_from


def need(ok, message):
    if not ok:
        raise ValueError(message)


def unpack(image, start):
    need(len(image) >= 8192 and image[:7] == b"\x7fELF\x02\x01\x01", "ELF64 little-endian")
    need(unpack_from("<HH", image,16) == (2,183), "AArch64 executable")
    need(unpack_from("<Q", image,32)[0] == 64 and unpack_from("<IIQ",image,64) == (1,5,0), "RX header")
    length, extent = unpack_from("<QQ", image,96)
    need(length == extent and 8192 <= start < length <= len(image) and
         length % 4 == start % 4 == 0 and not any(image[length:]), "text boundary")
    pc = start

    def read():
        nonlocal pc
        need(pc+4 <= length, "truncated binding")
        word = unpack_from("<I", image,pc)[0]
        pc += 4
        return word

    need([read(),read(),read()] == [0xa9bf7bfd, 0x910003fd, 0xd14023ff], "private frame")
    values = []
    while pc < length-12:
        need(len(values) < 64, "binding capacity")
        word = read()
        need(word & 0xff80001f == 0xd2800009, "MOVZ X9")
        shift = ((word >> 21) & 3)*16
        value = ((word >> 5) & 65535) << shift
        word = read()
        while word & 0xff80001f == 0xf2800009:
            shift = ((word >> 21) & 3)*16
            value = (value & ~(65535 << shift)) | (((word >> 5) & 65535) << shift)
            word = read()
        slot = (len(values)+64)*2
        for actual, expected_reg, expected_slot in ((word,9,slot),(read(),31,slot+1)):
            need(actual & 0xffc003e0 == 0xf90003e0 and actual & 31 == expected_reg and
                 ((actual >> 10) & 4095) == expected_slot, "STR into local slot")
        values.append(value)
    need([read(),read(),read()] == [0x910003bf, 0xa8c17bfd, 0xd65f03c0] and pc == length,
         "bare void epilogue")
    return values

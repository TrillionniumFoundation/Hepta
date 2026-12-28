"""Malformed link requests and capacity cases. Their outputs are never executable inputs."""
from struct import pack_into, unpack_from
from reference import Relocatable, request
from device import Case
from packet import need


def cases(start, runtime, obj):
    boot, host, program = map(Relocatable, (start, runtime, obj))
    original = request(start, runtime, obj)
    a, b, c = 32, 32+len(start), 32+len(start)+len(runtime)
    neg = {}

    def changed(key, off, fmt, value):
        buf = bytearray(original)
        pack_into("<"+fmt, buf, off, value)
        need(buf != original, "distinct control "+key)
        neg[key] = bytes(buf)

    changed("old-wire", 0, "Q", 0)
    changed("truncated-extent", 24, "Q", len(obj)-1)
    changed("wrong-machine", c+18, "H", 62)
    changed("executable-input", c+16, "H", 2)
    changed("overflow-sections", c+40, "Q", (1 << 64)-1)
    section_table = unpack_from("<Q", obj, 40)[0]
    changed("writable-text", c+section_table+64+8, "Q", 7)
    changed("unaligned-text", c+section_table+64+48, "Q", 7)
    changed("section-overrun", c+section_table+64+32, "Q", len(obj))
    changed("incompatible-symbol", c+obj.index(b"f0\0", program.table[".strtab"][4]), "B", ord("g"))
    changed("missing-definition", b+runtime.index(b"observer_main\0", host.table[".strtab"][4]), "B", ord("q"))
    rel = a+boot.table[".rela.text.start"][4]
    changed("unsupported-relocation", rel+8, "I", 0)
    changed("unaligned-relocation", rel, "Q", 1)
    changed("outside-relocation", rel, "Q", boot.table[".text.start"][5])
    changed("unknown-symbol", rel+12, "I", 1024)
    changed("unapproved-addend", rel+16, "Q", 1)
    changed("non-call-opcode", a+boot.table[".text.start"][4]+8, "I", 0xd503201f)
    changed("duplicate-relocation", a+boot.table[".rela.text.observe_leaf"][4]+24,
            "Q", unpack_from("<Q", start, boot.table[".rela.text.observe_leaf"][4])[0])
    neg["scalar-abi-mismatch"] = request(start, runtime, obj, "scalar")
    neg["truncated"] = original[:-1]
    neg["extra"] = original+b"\0"
    return [Case("link-"+k, data, rc=0xffffffff) for k, data in neg.items()]+[
        Case("link-capacity", original, cap=65535, rc=0xfffffffe),
        Case("link-workspace", original, area=4095, rc=0xfffffffe)]

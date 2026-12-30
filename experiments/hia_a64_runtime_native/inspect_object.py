"""Independently encode every observer instruction and inspect output metadata."""

from struct import pack
from program import need, statements, BSS_SIZE


def verify(data, profile, extra=0):
    import layout
    import reference
    obj = reference.Relocatable(data)
    rows = statements(profile)
    pc, labels = 0, {}
    for op, d, a, b in rows:
        if op == "label":
            need(d not in labels, "duplicate label")
            labels[d] = pc
        else:
            pc += 4
    body, reloc = bytearray(), bytearray()
    for op, d, a, b in rows:
        if op == "label":
            continue
        if op in ("page", "low", "external"):
            tag, word = {"page": (275, 0x90000000 + d), "low": (277, 0x91000000 + 33*d),
                         "external": (283, 0x94000000)}[op]
            reloc.extend(pack("<QIIq", len(body), tag, a, b))
        else:
            word = layout.statement(op, d, a, b, len(body), labels)
        body.extend(pack("<I", word))

    def section(name):
        offset, size = obj.table[name][4:6]
        return data[offset:offset + size]

    need(section(".text") == body and section(".rela.text") == reloc, "instruction and relocation coverage")
    need(section(".text.unlikely.") == pack("<4I", 0xd2800ac0, 0xd2800bc8, 0xd4000001, 0xd4200000),
         "abort exits with 86")
    need(section(".rodata.str1.1") == b"/proc/self/maps\0", "mapping pathname")
    need(obj.table[".bss"][5] == BSS_SIZE + extra*65536, "BSS size")
    need(obj.symbols == [
        ("", 0, 0, 0, 0), ("mapping_file", 1, 6, 0, 16),
        ("observer_main", 18, 2, 0, labels["memset"]), ("observer_context", 17, 5, 0, 8),
        ("abort", 18, 4, 0, 16), ("memset", 18, 2, labels["memset"], len(body)-labels["memset"]),
        ("observe_leaf", 16, 0, 0, 0), ("f0", 16, 0, 0, 0),
        ("__hia_begin", 16, 0, 0, 0), ("__hia_end", 16, 0, 0, 0),
    ], "symbol/section bindings")
    return {"text_instructions": len(body)//4, "abort_instructions": 4, "labels": len(labels),
            "relocations": len(reloc)//24, "bss_bytes": obj.table[".bss"][5]}

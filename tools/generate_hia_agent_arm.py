"""Author a bounded HIA Core-to-HIALOW01 stage for the native MCP session.

The existing lowering packet contains operand and result names, but does not
carry the export name. Retain that name next to the packet for HIA wrapping.
The ordinary scalar packet entry remains byte-identical.
"""
from hepta.hia_arm64_scalar import _RESERVED_EXPORTS
from tools.generate_hia_arm64_scalar_packet import KEYS, packed, source_program as packet_source


def source_program():
    body = packet_source()
    changes = {
        "if length(o) < 30432 or length(w) < 128:":
            "if length(o) < 65536 or length(w) < 1048576 or length(s) > 262144:",
        "put(o, 48, 262144)": "put(o, 48, 4096)",
    }
    def field(key):
        return 1 << KEYS.index(key)

    checks = [
        f"    fn = pk_child(w, pk_field(w, 0, {field('functions')}))",
        f"    symbol = pk_field(w, fn, {field('name')})",
        "    start = get(w, 64 + symbol * 56 + 24)",
        "    if pk_count(w, symbol) >= 2:",
        "        if byte(w, start) == 95 and byte(w, start + 1) == 95:",
        "            return 4294967291",
    ]
    for name in sorted(_RESERVED_EXPORTS):
        numbers = ", ".join(map(str, packed(name)))
        checks.extend([f"    if pk_text(w, symbol, {numbers}) == 1:", "        return 4294967291"])
    changes["    return pk_emit(s, o, w)"] = "\n".join(checks + [
        "    put(o, 30432, pk_copy_name(o, w, 30440, symbol))",
        "    return pk_emit(s, o, w)",
    ])
    for old, new in changes.items():
        if body.count(old) != 1:
            raise ValueError("scalar representation boundary changed")
        body = body.replace(old, new)
    return body

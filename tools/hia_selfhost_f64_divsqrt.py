"""HIA-authored finite binary64 v11 div/sqrt checks and SSE2 emission.

The nine out-of-line keywords retain every original keyword token and the
immutable 103-record / 5536-byte table. No workspace region or caller ABI grows.
No floating arithmetic runs in this authoring module.
"""
from __future__ import annotations

EXTRA_KEYWORDS = {
    "f64": 403,
    "f64.from_bits.checked": 404,
    "f64.to_bits": 405,
    "f64.add.rne.checked": 406,
    "f64.mul.rne.checked": 407,
    "hepta.hia.program.v10": 408,
    "f64.div.rne.checked": 409,
    "f64.sqrt.rne.checked": 410,
    "hepta.hia.program.v11": 411,
}


def keyword_checks() -> str:
    """Nine exact matches after packing; one branch, no extra table records."""
    lines = ["    finite_keyword = 0"]
    for word, token in EXTRA_KEYWORDS.items():
        raw = word.encode("ascii")
        occupied = (len(raw) + 7) // 8
        values = [int.from_bytes(raw[i:i + 8], "little") for i in range(0, len(raw), 8)]
        checks = ["size == " + str(len(raw))]
        checks += [name + " == " + str(value) for name, value in zip("abcd"[:occupied], values)]
        lines.append("    finite_keyword = choose(" + " and ".join(checks)
                     + ", " + str(token) + ", finite_keyword)")
    lines += ["    if finite_keyword != 0:", "        return finite_keyword"]
    return "\n".join(lines) + "\n"


SOURCE = r'''
def f64_operation(o:mutbuf, w:mutbuf, op:u64, n:u64, a:u64, b:u64, at:u64, bt:u64, t:u64) -> u64:
    schema = get(w, SCHEMA_STATE)
    if schema < 10:
        return fail(w, 68)
    if op == @f64.from_bits.checked@ or op == @f64.to_bits@:
        incoming = choose(op == @f64.from_bits.checked@, 1, 17)
        outgoing = choose(op == @f64.from_bits.checked@, 17, 1)
        if n != 1 or at != incoming or t != outgoing:
            return fail(w, 26)
        load_var(o, w, 0, a, 0)
        if op == @f64.from_bits.checked@:
            f64_finite(o, w)
        return 0
    unary = op == @f64.sqrt.rne.checked@
    # This total scalar select has no reads, writes or traps. Keep it outside
    # the refusal expression so the original lowerer uses pure boolean ops.
    operand_count = choose(unary, 1, 2)
    if (op != @f64.add.rne.checked@ and op != @f64.mul.rne.checked@ and op != @f64.div.rne.checked@ and op != @f64.sqrt.rne.checked@) or n != operand_count or at != 17 or (unary == False and bt != 17) or t != 17 or (op >= @f64.div.rne.checked@ and schema != 11):
        return fail(w, 34)
    load_var(o, w, 0, a, 0)
    load_var(o, w, 1, choose(unary, a, b), 0)
    # Identical 16-byte private stack/MXCSR frame for all four operations.
    emit8(o, w, 2602146064444982088)
    emit8(o, w, 71988198122984587)
    emit8(o, w, 8358681043707527424)
    emit_bytes(o, w, 724738, 3)
    # movq xmm0,rax; movq xmm1,rcx. For sqrt both words are the same input.
    emit8(o, w, 1101243085558335590)
    emit_bytes(o, w, 51566, 2)
    # Scalar SSE2 add/mul/div/sqrt, one RNE rounding and no FMA.
    opcode = choose(op == @f64.add.rne.checked@, 88, choose(op == @f64.mul.rne.checked@, 89, choose(op == @f64.div.rne.checked@, 94, 81)))
    emit_bytes(o, w, 3238006770 | (opcode << 16), 4)
    # Return bits and restore every original MXCSR flag before finite refusal.
    emit8(o, w, 1490145846129281126)
    emit_bytes(o, w, 72016414756, 5)
    f64_finite(o, w)
    return 0

def f64_finite(o:mutbuf, w:mutbuf) -> u64:
    # RAX unchanged. Exponent 2047 refuses before result publication.
    # mov rdx,rax; shr rdx,52; and edx,2047; cmp edx,2047; jne +2; ud2.
    emit8(o, w, 9310324445551954248)
    emit8(o, w, 18445197060849795042)
    emit_bytes(o, w, 3112727971102727, 7)
    return 0
'''

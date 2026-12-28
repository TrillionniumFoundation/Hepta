"""Reuse the previous header, pair decoder, capacity gate and overflow check."""
from location import HERE,require
from verify_words import stream_text


def source(repo):
    original=stream_text(repo)
    head=original[:original.index(b"block row(")]
    tail=original[original.index(b"block tail("):original.index(b"block bad(")]
    reject=original[original.index(b"block invalid("):]
    require(head.endswith(b"\n") and tail.endswith(b"\n"),"unexpected bootstrap shape")
    return head+(HERE/"cursor.hepta.inc").read_bytes()+tail+reject


def program(repo):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import verify_program
    return verify_program(assemble_program(source(repo)))

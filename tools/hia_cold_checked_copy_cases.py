"""Additional deterministic inputs for the private decoder differential.

These are test bytes only.  They confer no native or whole-cold qualification.
The existing differential must compare the entire 4 MiB workspace and retain
the nonzero initial padding when exercising them.
"""
import struct


def short_literal_boundaries():
    def chunk(body, size):
        return struct.pack("<8sQQQ", b"HIAQAZ02", size, len(body), 2) + body

    def literal(raw):
        return struct.pack("<BH", 0, len(raw)) + raw

    cases = []
    for amount in range(1, 8):
        tail = bytes((amount * 31 + index * 17) & 255 for index in range(amount))

        # A short successful output must preserve every other workspace byte.
        cases.append((f"short-only-{amount}", chunk(literal(tail), amount), amount))

        # End the final literal at decoded offset 65,504.  The masked word
        # store consequently touches, but must preserve, up to seven bytes
        # outside the logical decoded buffer inside the admitted workspace.
        body = literal(b"x")
        body += struct.pack("<BHH", 1, 65503 - amount, 1)
        body += literal(tail)
        cases.append((f"decoded-tail-{amount}", chunk(body, 65504), 65504))

        # End the literal at the maximum encoded endpoint, 865,536.  A word
        # load reads the original checked low bytes and ignores nonzero bytes
        # after that endpoint, which remain within the full workspace.
        prefix = bytes((index * 73 + 9) & 255 for index in range(65498 - amount))
        raw = chunk(literal(prefix) + literal(tail), 65498)
        assert len(raw) == 65536
        cases.append((f"encoded-tail-{amount}", raw, 65498))

        # The first token writes successfully, then a short token header
        # causes refusal.  Partial writes and untouched padding must still
        # match the original decoder byte for byte on the rejection path.
        for suffix in (b"\x00", b"\x00\x05"):
            raw = chunk(literal(tail) + suffix, amount)
            cases.append((f"rejected-after-short-{amount}-{len(suffix)}", raw, 0))

    return cases

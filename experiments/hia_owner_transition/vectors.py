"""Example transitions and bounded negative checks for the HIA command."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gate import MAGIC, NAMES, TOOL, packed, pair, run, words

ID = (1, 0, 0, b"lease-a", b"")
OWNER = (1, 0, 0, b"owner-a:binding", b"")
LEASE = (1, 1, 1, b"acquire-a", b"")
CALL = (1, 1, 0, b"call-a", b"")
DONE = (2, 1, 0, b"call-a", b"confirmed")
RELEASED = (2, 1, 1, b"acquire-a", b"released")
CLOSING = (2, *OWNER[1:])
CLOSED = (3, *OWNER[1:])


def frame(owners=(OWNER,), leases=(), calls=(), ids=None, schema=1):
    if ids is None:
        ids = (ID,) if leases else ()
    return packed((ids, owners, leases, calls), schema)


def cases():
    empty = frame((), schema=0)
    opened = frame()
    acquired = frame(leases=(LEASE,))
    waiting = frame(leases=(LEASE,), calls=(CALL,))
    completed = frame(leases=(LEASE,), calls=(DONE,))
    returned = frame(leases=(RELEASED,), calls=(DONE,))
    closing = frame((CLOSING,), (RELEASED,), (DONE,))
    closed = frame((CLOSED,), (RELEASED,), (DONE,))
    second = (1, 0, 0, b"owner-b:binding", b"")
    for code, old, new in [
        (1, empty, opened), (2, opened, frame((OWNER, second))),
        (3, empty, frame((), ids=(ID,), schema=0)), (3, opened, frame(ids=(ID,))),
        (4, opened, acquired), (5, acquired, waiting), (6, waiting, completed),
        (7, completed, returned), (8, returned, closing), (9, closing, closed),
        (8, waiting, frame((CLOSING,), (LEASE,), (CALL,))),
        (6, frame((CLOSING,), (LEASE,), (CALL,)), frame((CLOSING,), (LEASE,), (DONE,))),
        (7, frame((CLOSING,), (LEASE,)), frame((CLOSING,), (RELEASED,))),
    ]:
        yield NAMES[code - 1], code, pair(old, new)
    for old, new in [
        (opened, empty), (opened, frame(())), (acquired, opened), (waiting, acquired),
        (completed, waiting), (closed, closing), (returned, completed), (closing, returned),
        (completed, completed), (opened, frame((CLOSED,))),
        (returned, frame((CLOSING,), (RELEASED,), ((2, 1, 0, b"call-a", b"replaced!"),))),
        (opened, frame(((2, 0, 0, b"owner-b:binding", b""),))),
        (acquired, frame((CLOSING,), (LEASE,), ids=((1, 0, 0, b"lease-b", b""),))),
        (waiting, frame(leases=(RELEASED,), calls=(CALL,))),
        (waiting, frame(leases=(RELEASED,), calls=(DONE,))),
        (opened, frame(leases=(LEASE,), calls=(CALL,))),
        (acquired, frame(leases=(LEASE,), calls=(DONE,))),
        (acquired, frame((CLOSED,), (LEASE,))),
        (frame((CLOSING,)), frame((CLOSING,), (LEASE,))),
        (frame((CLOSING,), (LEASE,)), frame((CLOSING,), (LEASE,), (CALL,))),
        (waiting, frame(leases=(LEASE,), calls=(CALL, (1, 1, 0, b"another-call", b"")))),
        (opened, frame(leases=((1, 2, 1, b"orphan", b""),))),
        (opened, frame(leases=((1, 1, 0, b"orphan", b""),))),
        (opened, frame(leases=(LEASE,), ids=())),
        (waiting, frame(leases=(LEASE,), calls=((2, 1, 0, b"call-a", b""),))),
        (waiting, frame(leases=(LEASE,), calls=((2, 1, 0, b"call-b", b"confirmed"),))),
        (waiting, frame(leases=(LEASE,), calls=((1, 1, 0, b"call-a", b"premature"),))),
    ]:
        yield "forbidden", 0, pair(old, new)
    for n in (255, 256, 257):
        owners = tuple((1, 0, 0, words(i), b"") for i in range(n))
        yield "capacity", 2 if n <= 256 else 0, pair(frame(owners[:-1]), frame(owners))
    raw = pair(waiting, completed)
    for n in range(len(raw)):
        yield "truncated", 0, raw[:n]
    for n in (0, 1, 8, 15, 55, len(raw), 2**64 - 1):
        yield "extent", 0, MAGIC + words(n) + raw[16:]
    for pos in range(0, 56 + 4 * 40, 8):
        yield "word_overflow", 0, raw[:pos] + words(2**64 - 1) + raw[pos+8:]
    for tail in (b"X", b"\0" * 40, b"\0" * 65536):
        yield "trailing", 0, raw + tail


def main():
    counts = Counter()
    digest = sha256()
    accepted = 0
    for i, (label, expected, payload) in enumerate(cases()):
        actual = run(payload)
        if actual != expected:
            raise AssertionError((i, label, expected, actual))
        counts[label] += 1
        digest.update(words(len(payload), expected, actual) + payload)
        accepted += int(bool(actual))
    print(json.dumps({"cases": dict(counts), "accepted": accepted, "refused": sum(counts.values()) - accepted,
                      "sha256": digest.hexdigest(), "image": TOOL}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

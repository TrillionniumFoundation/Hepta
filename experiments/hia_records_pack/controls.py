"""Extra record checks for fast paths and transitions to the unmodified grammar."""
from hashlib import sha256
import json
import random


def frame(obj):
    return json.dumps(obj, separators=(",", ":")).encode()


def extra(base):
    token = dict(name="v0", type="u64")
    dest = dict(target="b3", args=["v5", "v6"])
    terms = (dict(op="branch", cond="v5", then=dest, **{"else": dest}), dict(op="jump", **dest),
             dict(op="ret", values=["v0"]))
    attrs = ({}, {"value": 123}, {"function": "f0"}, {"mode": "wrap"})
    ops = [dict(out=[token], op="op0", args=["x", "y"], attrs=x) for x in attrs]
    blocks = [dict(id="b0", params=[token], ops=ops, term=t) for t in terms]

    def fn(items):
        return dict(name="f0", params=[token], returns=["u64"], effects=["read"], entry="b0", blocks=items)

    def valid(raw):
        return raw, base["expected"](raw)

    def wrap(items):
        return base["sample"](b",".join(items))

    short = frame(fn([]))
    long = frame(fn(blocks))
    for items in ([short], [long], [short] * 256, [long] * 256, [short, long] * 128,
                  [frame(fn(blocks * 100))], [long, b'{"z":2,"a":3}'], [short, long, b'{"b":true}']):
        yield valid(wrap(items))
    # A valid compact record followed by malformed material must publish nothing.
    for tail in (b"", b"null", b"1", b"[]", b'{"bad":1,}', b'{"a":1,"a":2}', long[:-1], short[:-10]):
        yield wrap([long, tail]), None
    yield wrap([long] * 257), None
    for length in (899999, 900000, 900001):
        size = length - len(wrap([short]))
        raw = wrap([short.replace(b'"f0"', b'"f0' + b"k" * size + b'"', 1)])
        yield valid(raw) if length <= 900000 else (raw, None)
    # Vary ordering, record counts, lengths, term kind, empty lists and fallback positions.
    rng = random.Random(20261228)
    for i in range(72):
        docs = []
        for j in range(1 + i % 9):
            sub = []
            for k in range((i + j) % 7):
                instructions = [rng.choice(ops) for _ in range(rng.randrange(9))]
                sub.append(dict(id="b" + str(k), params=[token] * (k % 3), ops=instructions, term=rng.choice(terms)))
            record = fn(sub)
            record["name"] = "a" * (1 + (i * j) % 87)
            if i % 4 == 0 and j == i % len(record):
                keys = list(record)
                rng.shuffle(keys)
                record = {key: record[key] for key in keys}
            docs.append(frame(record))
        yield valid(wrap(docs))
    # Truncations and one-byte grammar corruptions near the beginning and end.
    wire = wrap([long, short, long])
    for i in range(1, 17):
        yield wire[:-i], None
    for j in (0, 1, 2, 5, 7, 10, 14, 24, 61, 100, len(wire) - 9, len(wire) - 3):
        yield wire[:j] + b"\x00" + wire[j + 1:], None


def verify(base, m, tools):
    cases = list(extra(base))
    transcript = sha256()
    for raw, expected in cases:
        for path in tools:
            m["invoke"](path, raw, expected)
        transcript.update(sha256(raw).digest() + sha256(expected or b"").digest() + bytes([2 if expected is None else 0]))
    return dict(accepted=sum(y is not None for _, y in cases), rejected=sum(y is None for _, y in cases),
                sha256=transcript.hexdigest())

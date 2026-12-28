"""Independent frame and size checks for the pinned companion CLI."""
from hashlib import sha256
from pathlib import Path
import json
import struct
import subprocess
import sys


def test(d):
    def b(name):
        return (d / name).read_bytes()

    def adapter(role, source):
        data = b(str(role) + ".reply")
        expected, actual, size = struct.unpack_from("<32s32sQ", data)
        obj = data[72:]
        if (sha256(b("src/" + source)).digest() != expected or len(obj) != size or
                sha256(obj).digest() != actual or not obj.startswith(b"\x7fELF")):
            raise ValueError("adapter binding")
        return obj

    q = lambda n: struct.pack("<Q", n)
    ns = b("namespace_init.flat")
    batch = [b("agent_transaction_" + n + ".flat") for n in ("writer", "stager", "producer")]
    cost = b("sqlite_agent_cost_sequence.flat")
    embedded = b("cost.o")
    if embedded[64:64 + len(cost)] != cost:
        raise ValueError("embedded cost image")
    objects = [adapter(0, "hia_sqlite_component_start.S"),
               adapter(1, "hia_sqlite_component_input.S"), embedded]
    rows = {
        "0": (b"", q(0)),
        "1": (b"", q(1)),
        "I": (ns, b"HIALPK01" + q(len(ns)) + ns),
        "B": (b"".join(batch), b"HIA3PK01" + b"".join(q(len(x)) for x in batch) + b"".join(batch)),
        "E": (cost, b"HIAEMB01" + q(15) + q(len(cost)) + q(0) + b"component_image" + cost),
        "L": (b("0.reply") + b("1.reply") + embedded,
              b"HIALNK01" + q(3) + q(6) + q(0) + b"_start" + b"".join(q(len(x)) + x for x in objects)),
    }
    cases = []
    def trial(label, data, expected=None, *, refusal=2):
        p = subprocess.run([str(d / "companion_frame")], input=data, capture_output=True, timeout=20)
        if p.stderr or (p.returncode, p.stdout) != ((refusal, b"") if expected is None else (0, expected)):
            raise ValueError((label, p.returncode, len(p.stdout)))
        cases.append([label, sha256(data).hexdigest(), p.returncode, sha256(p.stdout).hexdigest()])

    for key, (body, wire) in rows.items():
        if wire != b(key + ".wire"):
            raise ValueError("wire " + key)
        request = key.encode() + body
        trial(key, request, wire)
        trial(key + "-short", request[:-1])
        trial(key + "-long", request + b"!")
        trial(key + "-tag", b"?" + body)
    request = b"L" + rows["L"][0]
    for index in (65, 72, 2113, 2120, 73, 80, 2121, 2128, 3113, 3120):
        data = bytearray(request)
        data[index] ^= 1
        trial("field-" + str(index), data)
    trial("order", b"L" + b("1.reply") + b("0.reply") + embedded)
    trial("at-limit", b"L" + bytes((1 << 20)-1))
    trial("over-limit", b"L" + bytes(1 << 20), refusal=3)
    return dict(valid=len(rows), refused=len(cases)-len(rows),
                transcript=sha256(json.dumps(cases, separators=(",", ":")).encode()).hexdigest())


if __name__ == "__main__":
    print(json.dumps(test(Path(sys.argv[1]).resolve(strict=True)), sort_keys=True))

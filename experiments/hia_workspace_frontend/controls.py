"""Bounded record framing, ordering, size and empty refusal checks."""
from hashlib import sha256
from itertools import permutations
import json
from pathlib import Path
import struct
import subprocess
import sys

BATCH = "918a9ce4b2201fa618a305a0c7bb58620e78b4fa5c8a549a2c6b1f22da54e135"
HEAD = b'{"schema":"hepta.hia.program.v9","module":"test_records","functions":['
END = b']}'


def wire(data):
    return json.dumps(data, separators=(",", ":"), sort_keys=True).encode()


def sample(body, head=HEAD):
    return head + body + END


def expected(raw):
    rows = [wire(row) for row in json.loads(raw)["functions"]]
    return b"".join(struct.pack("<Q", len(row)) + row for row in rows)


def check(path):
    def identify():
        if sha256(path.read_bytes()).hexdigest() != BATCH:
            raise ValueError("unexpected producer")
    identify()
    normal = b'{"name":"f0","op":"call","out":[],"attrs":{"function":"f1"}}'
    positive = [sample(normal), sample(normal, HEAD.replace(b".v9", b".v8")),
                sample(b",".join([normal]*256)), sample(b'{"b":false,"a":[true,{},[],0,471]}'),
                sample(b'{"z":0,"aa":1,"a":2,"A":3,"B":4,"b":5,"k":6,"c":7}'),
                sample(b'{"v":'+b'['*31+b'0'+b']'*31+b'}')]
    fields = normal[1:-1].split(b",")
    positive += [sample(b"{"+b",".join(group)+b"}") for group in permutations(fields)]
    limit = b'{"q":"' + b"v"*(900000-len(sample(b'{"q":""}'))) + b'"}'
    positive.append(sample(limit))
    bad = [b"", HEAD, sample(b""), sample(normal)+b" ", sample(normal)[:-1], sample(limit+b" "),
           sample(normal, HEAD.replace(b".v9", b".v7")),
           sample(normal, HEAD.replace(b"test_records", b"")),
           sample(normal, HEAD.replace(b"test_records", b"BadName")),
           sample(normal, HEAD.replace(b"test_records", b"x"*65)),
           sample(b",".join([normal]*257)), sample(b'{"v":'+b'['*32+b'0'+b']'*32+b'}'),
           sample(b'{"a":1,"a":2}'), sample(b'{"k":1,"a":0,"k":2}'),
           sample(b'{"x":{"a":1,"a":2}}'), sample(wire({str(i):i for i in range(9)})),
           sample(wire({"a"*33:0})), sample(b'{"k":"a\\tb"}'), sample(b'{"k":"bad space"}'),
           sample(b'{"k":00}'), sample(b'{"k":-1}'), sample(b'{"k":truee}'), sample(b'{"k":false,}'),
           sample(b'{"k":[1,]}'), sample(b'{"k":1]'), sample(b'{"k":{]}}'), sample(b'{"k"0}'),
           sample(b'{"x":null}'), sample(b'[]'), sample(normal+b","), sample(normal+b",1")]
    bad += [sample(normal)[:i] for i in (1, 42, 58, 64, 70, 79, 81, 87, 91, 105, 118, 123, 125)]
    h = sha256()
    for n, raw in enumerate(positive + bad):
        ref = expected(raw) if n < len(positive) else b""
        p = subprocess.run([path], input=raw, timeout=20, capture_output=True, env={"PATH": ""})
        if p.returncode != (0 if ref else 2) or p.stderr or p.stdout != ref:
            raise ValueError((n, len(raw), p.returncode, len(p.stdout), len(ref)))
        h.update(sha256(raw).digest() + sha256(p.stdout).digest() + bytes([p.returncode]))
    identify()
    print(json.dumps(dict(accepted=len(positive), refused=len(bad), transcript=h.hexdigest(),
                          source=sha256(Path(__file__).read_bytes()).hexdigest()), sort_keys=True))


if __name__ == "__main__":
    check(Path(sys.argv[1]).resolve(strict=True))

"""Cross-check the release frame on the tested, freshly rebuilt binaries."""
from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess
import sys

here = Path(__file__).resolve().parent
where = Path(sys.argv[1]).resolve(strict=True) / "g3"
tool = where / "rframe"
if sha256(tool.read_bytes()).hexdigest() != "bc237e64a45a34be8eb7e44443f23fd5ca53cadf037ed8cc8d16c3a28a9af00e":
    raise ValueError("unreviewed release framing image")


def frame(data, expected=None):
    p = subprocess.run([tool], input=data, capture_output=True, env={"PATH": "", "LANG": "C"}, timeout=20)
    if expected is None:
        if p.returncode <= 0 or p.stdout:
            raise ValueError("invalid record published or caused a signal")
    elif p.returncode or p.stderr or p.stdout != expected:
        raise ValueError("release framing mismatch")


for tag, magic, count in [(b"R", b"HIAINS01", 2), (b"T", b"HIASPK01", 3)]:
    records = [b"a", b"\x01\x00\xff", bytes(range(32))][:count]
    encoded = b"".join(struct.pack("<Q", len(v)) + v for v in records)
    sizes = b"".join(struct.pack("<Q", len(v)) for v in records)
    frame(tag + encoded, magic + sizes + b"".join(records))
    for data in (encoded[:-1], encoded + b"x", b"\0" * 8 + encoded, b"\xff" * 8 + encoded, encoded[:3]):
        frame(tag + data)
for name in ("flat", "exec"):
    raw = (where / name).read_bytes()
    package = struct.pack("<8s5Q", b"HIAREL01", 1, 0, 10, 0o500, len(raw)) + b"hia-native" + raw
    frame(b"B" + raw, package)
    if package != (where / (name + ".pack")).read_bytes():
        raise ValueError("recorded package differs")
    frame(b"B" + raw[:16] + b"\x03" + raw[17:])
    frame(b"B" + raw[:18] + b"\xb7" + raw[19:])
frame(b"B")
frame(b"B" + bytes(1048519))
frame(b"Iinvalid")
frame(b"Sinvalid")
frame(b"X" + bytes(63))
print(json.dumps({"positive": 4, "negative": 19, "status": "PASS"}))

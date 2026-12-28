"""Verify lane classification and retained comparison without the builders."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
q = runpy.run_path(str(HERE/"verify.py"))
pin = q["pin"]


def check(test, label):
    if not test:
        raise ValueError(label)


def lanes():
    one = int.from_bytes(b"\1"*8, "little")
    high = 128*one
    mask = (1 << 64)-1
    for lane in range(8):
        for byte in range(256):
            sample = b"a"*lane+bytes([byte])+b"b"*(7-lane)
            x = int.from_bytes(sample, "little")
            low = x & (127*one)
            bits = ((low+95*one) ^ high) | x | (low+one)
            for c in (92, 34):
                bits |= ((low ^ (c*one))+127*one) ^ high
            flags = bits & high
            stop = not 33 <= byte <= 126 or byte in (34, 92)
            check(flags == (128 << (lane*8) if stop else 0), (lane, byte))
    for markers in range(1, 256):
        bits = sum(128 << (i*8) for i in range(8) if markers & (1 << i))
        first = (bits & -bits) >> 7
        idx = ((first*0x0001020304050607) & mask) >> 56
        check(idx == (markers & -markers).bit_length()-1, "first byte")


def audit():
    path = HERE/"result.json"
    check(pin(path) == "9bcd85c64811c50c23838262e12a2cb68f1e9d2478e37bf760103cd37689af08", "result")
    a = json.loads(path.read_bytes())
    b = runpy.run_path(str(HERE.parent/"hia_record_bulk/check.py"))
    m = runpy.run_path(str(HERE.parent/"hia_record_compare/measure_records.py"))
    ref = json.loads((HERE.parent/"hia_record_compare/receipt.json").read_bytes())
    check(a["images"] == q["IMAGES"] and a["strict"] == q["STRICT"]
          and a["script"] == q["SRC"] == pin(HERE/"words.hepta")
          and pin(HERE/"generate.py") == a["generator"] and pin(HERE/"verify.py") == a["checker"]
          and pin(HERE.parent/"hia_record_bulk/check.py") == q["ORIGINAL"]
          and pin(HERE.parent/"hia_record_compare/measure_records.py") == b["MEASURE"], "tools")
    check(a["inventory"] == sha256(m["wire"](ref["inventory"])).hexdigest()
          and a["source"] == m["HEAD_ID"] and a["original"] == ref["binaries"]["hia"]["sha256"]
          and a["frames"] == len(ref["inventory"]) == 71, "source and product")
    counts, h = Counter(), sha256()
    for kind, frame, out in q["samples"](m, b):
        counts[kind] += 1
        h.update(sha256(frame).digest()+sha256(out or b"").digest()+bytes([0 if out else 2]))
    check(a["controls"] == counts and sum(counts.values()) == 4043
          and a["transcript"] == h.hexdigest(), "controls")
    lanes()
    print("Verified 2,048 single-byte lane cases, 255 nonempty masks and 4,043 comparison controls.")


if __name__ == "__main__":
    audit()

"""Rebuild the pinned ad61c55 replay drivers without changing historical evidence."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "worker_8476"
FILES = {
    "compose.sh": "b94527ba43acfef3e875ad66d0bd146f63e3dfa3f72e570aed46b5b1e0644ef2",
    "replay.py": "1e4e456d5c3e3f233d424e5fce49db16ecf1a0f9c5d6da47b86566b358cdb79b",
    "gate.py": "02e3ad0a05297d7fb7f7f9b19cf65b1d90c0bd526749d8da5ec31de512b34076",
    "public_profiles.py": "faf796138bdea2b8e9ff4d2dc30628aca65064a06191854ccbf2f2d7eccf6d1a",
    "scalar_probe.py": "74a8b41873e38b7ae6dac2179958dd530ab3e125106c8f5b997a219cf5b3fa9e",
    "test_replay.py": "07eaf0107e486260b5390fa824c5d1f3ac2b66e0b8eeaf07e09781d9c66c37c6",
}
REPLACE = {
    "8476a26e6890ff57d5525af0154adc89d94c57b6": "ad61c55263e033cf19234b91b07d6ec60f0ba11a",
    "e22fa1bc816a03d817e5d3ff9d3548d7d77523dc": "8a535d91ed90214bcdfa5ef6a46772e73423077c",
    "8476a26": "ad61c55",
    "e4d05abc9ad751b8845454f3d62b7386f7a22b15f619fb342d438b144ea0fd28":
        "ea47e4cf6e5b2b34a0542d0f97f3fccf02a1310181cef96edc07410e24ccff0d",
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    out = parser.parse_args().output.resolve()
    out.mkdir(mode=0o700)
    expected = json.loads((HERE / "replay.json").read_bytes())["driver_sha256"]
    for name, pin in FILES.items():
        data = (BASE / name).read_bytes()
        if sha256(data).hexdigest() != pin:
            raise ValueError(name)
        text = data.decode()
        for old, new in REPLACE.items():
            text = text.replace(old, new)
        if name == "gate.py":
            text = text.replace('["git", "-C"', '["git", "-c", "core.preloadIndex=false", "-c", "index.threads=1", "-C"')
        if name != "test_replay.py" and sha256(text.encode()).hexdigest() != expected[name]:
            raise ValueError("driver digest differs for " + name)
        (out / name).write_bytes(text.encode())
    for name in ("replay.json", "pairs.json", "b3-static.json", "b3-front.json"):
        (out / name).write_bytes((HERE / name).read_bytes())
    subprocess.run([sys.executable, "-I", "-S", "-B", str(out / "test_replay.py"), "-v"], check=True)


if __name__ == "__main__":
    main()

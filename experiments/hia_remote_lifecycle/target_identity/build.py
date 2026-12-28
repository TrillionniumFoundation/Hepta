"""Link only the two fixed, already checked SSH Worker returns."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import tempfile

PINS = {"android": "f48a7c80222754062bab29214f614c0752a54dfc532f452b80918b9076a1c681",
        "macos": "b71df7cdfd9602226379ec715fc5cefef01fc05ca578ed381cbc5b4ceae0e703"}
TEXT = bytes.fromhex("fd7bbfa9fd030091ff4300d1e90300aa291d48d329fd78d3b02300d1090200f9"
                     "b02300d1000240f9001c48d300fc78d3bf030091fd7bc1a8c0035fd6")
CALLER = Path(__file__).with_name("caller.c")


def require(flag):
    if not flag:
        raise ValueError("target identity mismatch")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def expected():
    acc = 0xcbf29ce484222325
    for _ in range(4):
        for x in range(256):
            acc = ((acc ^ x) * 0x100000001b3) % (1 << 64)
    return f"identity cases=1024 checksum={acc:016x}\n"


def build(original, output, ndk=None):
    name = "android" if ndk else "macos"
    position = 64 if ndk else 320
    require(sha(original) == PINS[name] and original[position:position+60] == TEXT)
    caller = CALLER.read_bytes()
    require(sha(caller) == "69e68f7a73f1d6630c3e21e2c893576a5fe24e2da50e9eea284e94c3d105e72a")
    if ndk:
        compiler = ndk / "toolchains/llvm/prebuilt/linux-x86_64/bin/aarch64-linux-android26-clang"
        args = [compiler, "-fPIE", "-pie", "-Wl,-z,max-page-size=16384"]
    else:
        require(platform.system() == "Darwin" and platform.machine() == "arm64")
        args = ["/usr/bin/xcrun", "--sdk", "macosx", "clang", "-arch", "arm64"]
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)
        (root/"identity.o").write_bytes(original)
        (root/"caller.c").write_bytes(caller)
        subprocess.run([*args, "-O2", "caller.c", "identity.o", "-o", "probe"], cwd=root,
                       check=True, timeout=120)
        image = (root/"probe").read_bytes()
    require(image.count(TEXT) == 1 and output.parent.is_dir())
    with output.open("xb") as stream:
        stream.write(image)
    require(output.read_bytes() == image)
    return {"target":name, "object_sha256":sha(original), "caller_sha256":sha(caller),
            "bytes":len(image), "linked_sha256":sha(image), "text_sha256":sha(TEXT),
            "file_offset":image.index(TEXT), "expected":expected(), "target_executed":False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("object", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--ndk", type=Path)
    args = parser.parse_args()
    print(json.dumps(build(args.object.read_bytes(), args.output, args.ndk), sort_keys=True))

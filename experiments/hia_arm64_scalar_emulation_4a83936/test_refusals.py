"""Check that every fixture input type is pinned before emulation. See README.md."""
import argparse
import json
from pathlib import Path
from shutil import copyfile
from subprocess import run
import sys
from tempfile import TemporaryDirectory

TOOL = Path(__file__).with_name("check_hia_arm64_emulation.py")
COMMAND = [sys.executable, "-I", "-B", str(TOOL)]


def refused(arguments, code, expected):
    response = run(COMMAND + arguments, capture_output=True, text=True, timeout=10)
    if response.returncode != code or response.stdout or expected not in response.stderr:
        raise RuntimeError(f"unexpected outcome: {response.returncode}, {response.stderr[:100]}")


def controls(cross):
    refused(["--input", "other"], 2, "required: --cross")
    with TemporaryDirectory(dir=Path(__file__).parent) as tmp:
        root = Path(tmp)
        args = ["--cross", str(root)]
        refused(args, 1, "expected regular file SUMMARY.json")
        for f in cross.iterdir():
            if f.name == "SUMMARY.json" or f.suffix in (".o", ".dylib", ".so", ".hepta"):
                copyfile(f, root / f.name)
        samples = ["SUMMARY.json", "hia_portable_constant_u64.core.hepta",
                   "ios-hia_portable_u8_added.o", "macos-hia_portable_u32_multiplied.dylib",
                   "android-hia_portable_six_u64.o", "android-hia_portable_constant_u64.so"]
        for name in samples:
            path = root / name
            valid = path.read_bytes()
            path.write_bytes(valid + b"\0")
            refused(args, 1, "unaudited bytes refused in " + name)
            path.write_bytes(valid)
        name = samples[-1]
        (root / name).unlink()
        (root / name).symlink_to((cross / name).resolve())
        refused(args, 1, "expected regular file " + name)
        return {"status": "PASS", "refusals": 3 + len(samples),
                "controls": ["missing required option", "empty directory", "symlink"],
                "changed_file_controls": samples}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--cross", type=Path, required=True)
    print(json.dumps(controls(parser.parse_args().cross), sort_keys=True, indent=2))

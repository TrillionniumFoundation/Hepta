"""Compile the local C observer with Apple's SDK, then run the eight fixtures."""
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess
import sys


def require(ok, message):
    if not ok:
        raise ValueError(message)


def hash_path(path):
    return sha256(path.read_bytes()).hexdigest()


def main(pin):
    require(platform.system() == "Darwin" and platform.machine() == "arm64", "Apple silicon")
    require(sys.flags.isolated and sys.dont_write_bytecode, "isolated observer")
    path = Path("index.json")
    require(hash_path(path) == pin, "incorrect index")
    idx = json.loads(path.read_bytes())
    files = {f"word{i}.o" for i in range(8)} | {"apple_word_runner.c", "word_data.h", "run_apple_word.py"}
    require(set(idx["files"]) == files and set(x.name for x in Path.cwd().iterdir()) == files | {"index.json"},
            "isolated test files only")
    def check():
        require(hash_path(path) == pin and all(hash_path(Path(k)) == idx["files"][k] for k in files), "input drift")
    check()
    command = ["xcrun", "--sdk", "macosx", "clang", "-arch", "arm64", "-std=c11", "-O2",
               "-mmacosx-version-min=13.0", "-Wall", "-Wextra", "-Werror", "apple_word_runner.c",
               *[f"word{i}.o" for i in range(8)], "-o", "observe"]
    subprocess.run(command, timeout=90, check=True)
    image = Path("observe")
    product = hash_path(image)
    check()
    result = subprocess.run(["./observe"], timeout=90, capture_output=True)
    require(result.returncode == 0 and not result.stderr, "native execution failed %s %s" %
            (result.returncode, result.stderr[:120]))
    check()
    require(hash_path(image) == product, "binary changed")
    rows = result.stdout.decode("ascii").splitlines()
    require(len(rows) == len(idx["records"]) == 8, "cases")
    total = 0
    labels = ["returned", "extent_refusal", "initial_trap", "read_trap_after_store"]
    for i, (line, row) in enumerate(zip(rows, idx["records"])):
        numbers = [int(x) for x in line.split()]
        require(len(numbers) == 5 and numbers[0] == i == row["index"], "program identifier")
        counts = {label: n for label, n in zip(labels, numbers[1:]) if n}
        require(counts == row["expected"] and hash_path(Path(f"word{i}.o")) == row["mach_o"], "behavior")
        total += sum(counts.values())
        row["observed"] = counts
    require(total == 16368, "expected denominator")
    report = {"hepta": idx["hepta"], "index_sha256": pin, "artifact_sha256": product,
              "driver_sha256": hash_path(Path(__file__)), "harness_sha256": idx["files"]["apple_word_runner.c"],
              "pack_sha256": idx["driver_sha256"], "system": platform.system(), "machine": platform.machine(),
              "system_version": platform.mac_ver()[0],
              "sdk": subprocess.check_output(["xcrun", "--sdk", "macosx", "--show-sdk-version"], text=True).strip(),
              "compiler": subprocess.check_output(["xcrun", "clang", "--version"], text=True).splitlines()[0],
              "cases": total, "rows": idx["records"], "loaded_compare_before_and_after": True,
              "linux_loader": False, "abort_replaced_with_test_observer": True, "macos_backend_qualified": False,
              "memory_access_trace_captured": False}
    dst = Path("apple-hardware.json")
    with dst.open("x") as stream:
        json.dump(report, stream, sort_keys=True, indent=2)
        stream.write("\n")
    print("native", total, hash_path(dst))


if __name__ == "__main__":
    main(sys.argv[1])

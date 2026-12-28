"""Requalify the complete selector matrix with an independently pinned Rust 1.95 linker."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check_pairs as pairs

TOOLS = {
    "libLLVM.so.19.1": "3523f50f635d2a1ea47518a392451f2854b92823ceaf1345fb806099dd1a3b8a",
    "rust-lld": "60f305b55da767671e895b231e0c78e87f4ccbf790d7181842039c53bb60281c",
    "libLLVM.so.22.1-rust-1.95.0-stable": "f6a654c837c51bc2fc00f83d58318607b6f30fec364a00f09b6172129e591fb5",
}


def run(args):
    pairs.require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,
                  "use python -IB")
    driver = Path(__file__).resolve()
    pin = pairs.digest(driver.read_bytes())
    historical = pairs.cross.PINS
    try:
        # stage_tools hashes all three copied binaries before use.
        pairs.cross.PINS = dict(TOOLS)
        result = pairs.run(args)
    finally:
        pairs.cross.PINS = historical
    pairs.require(result["cross_tools"] == TOOLS and pairs.digest(driver.read_bytes()) == pin,
                  "tool or matrix driver drift")
    result["source_files"][driver.relative_to(pairs.ROOT).as_posix()] = pin
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(allow_abbrev=False, description=__doc__)
    for option in ("llvm", "lld", "output"):
        parser.add_argument("--" + option, type=Path, required=True)
    args = parser.parse_args()
    report = run(args)
    with args.output.open("x", encoding="ascii") as out:
        json.dump(report, out, sort_keys=True, indent=2)
        out.write("\n")
    print(report["status"], report["arm_edge_executions"])

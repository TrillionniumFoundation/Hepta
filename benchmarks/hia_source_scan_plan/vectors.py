"""Record static vector-register references in the actual timed binaries."""
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys


def main(work):
    results = json.loads((work / "results.json").read_bytes())
    vector_info = {}
    for arm, build in results["builds"].items():
        shared = work / (arm + ".so")
        if sha256(shared.read_bytes()).hexdigest() != build["sha256"]:
            raise ValueError("changed library")
        # Include local HIA functions behind the public ABI wrappers. These
        # small HIA images link no other application code. Limit C++ and Rust
        # shared-library disassembly to their two local scan entry points.
        hia = arm.startswith(("plan", "batch"))
        symbols = ["all_text"] if hia else ["count_lf", "count_starts"]
        vector_info[arm] = {}
        for symbol in symbols:
            option = "-d" if hia else "--disassemble=" + symbol
            text = subprocess.check_output(["objdump", option, shared], timeout=30).decode()
            if not hia and f"<{symbol}>:" not in text:
                raise ValueError("symbol not found")
            vector_info[arm][symbol] = {reg: len(re.findall(r"\b" + reg + r"\d+\b", text))
                                        for reg in ("xmm", "ymm", "zmm")}
    report = {"tool": subprocess.check_output(["objdump", "--version"]).decode().splitlines()[0],
              "results_sha256": sha256((work / "results.json").read_bytes()).hexdigest(),
              "static_operand_references": vector_info}
    print(json.dumps(report, sort_keys=True, indent=2))


if __name__ == "__main__":
    main(Path(sys.argv[1]))

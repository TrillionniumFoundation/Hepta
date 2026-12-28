"""Rebuild and check the recorded judgments without repeating the timings."""
import argparse
import json
import os
from pathlib import Path
import re
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import run


def direct_calls(tmp):
    """Static inventory in the pinned linked runner. No dynamic cost attribution."""
    symbols = {}
    for line in run.command("nm", "-S", "runner", cwd=tmp).decode().splitlines():
        parts = line.split()
        if len(parts) == 4 and parts[2] in ("t", "T"):
            symbols[parts[3]] = int(parts[0], 16), int(parts[1], 16)
    report = {}
    for entry in ("count_tokens", "rust_count_tokens", "cpp_count_tokens"):
        pending, reached = [entry], {}
        while pending:
            symbol = pending.pop()
            if symbol in reached:
                continue
            start, size = symbols[symbol]
            asm = run.command("objdump", "-d", "--no-show-raw-insn", "--start-address=" + str(start),
                              "--stop-address=" + str(start + size), "runner", cwd=tmp).decode()
            lines = [s for s in asm.splitlines() if re.match(r"^\s*[0-9a-f]+:", s)]
            calls = [s for s in lines if re.search(r"\bcallq?\s+", s)]
            targets = [re.search(r"<([^>]+)>", s).group(1) for s in calls]
            pending.extend(target for target in targets if target in symbols)
            reached[symbol] = {"bytes": size, "instructions": len(lines), "calls": targets,
                               "rbp_memory": sum("(%rbp)" in s for s in lines)}
        report[entry] = {"symbols": reached, "total_bytes": sum(x["bytes"] for x in reached.values())}
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rustc", default="rustc")
    parser.add_argument("--results", type=Path, default=HERE / "results")
    args = parser.parse_args()
    report = json.loads((args.results / "measurements.json").read_bytes())
    run.require(report["revision"] == run.REV, "wrong reference revision")
    run.require(run.summarize(report) == report["summary"], "recorded summary mismatch")
    run.require(not any(name.startswith("HEPTA_") for name in os.environ), "unset HEPTA selectors")
    with tempfile.TemporaryDirectory(dir=HERE, prefix=".token-replay-") as scratch:
        tmp = Path(scratch)
        tree, paths = run.snapshot(tmp)
        build = run.build(tree, tmp, args.rustc)
        run.require(json.loads(run.json_bytes(build)) == report["build"], "build identity changed")
        files, _, population = run.prepare(tree, paths, tmp, max(os.sched_getaffinity(0)))
        run.require(population == report["population"], "input or outputs changed")
        run.require(files == (args.results / "files.jsonl").read_bytes(), "per-file results changed")
        from hepta.hia_agent_assembly import assemble_program
        rejected = {}
        for line in files.splitlines():
            row = json.loads(line)
            if row["oracle"] == run.INVALID:
                raw = (tree / row["path"]).read_bytes()
                run.require(raw[row["invalid_token_start"]] == ord("*"), "different lexical gap")
                rejected[row["path"]] = assemble_program(raw.decode("ascii")).sha256
        run.require(len(rejected) == 2, "changed rejected population")
        print(json.dumps({"checked": population["tracked_files"], "controls": population["control_cases"],
                          "guards": len(population["abi_guard_outputs"]),
                          "static_direct_calls": direct_calls(tmp),
                          "accepted_by_assembler_only_core_sha256": rejected}, indent=2))


if __name__ == "__main__":
    main()

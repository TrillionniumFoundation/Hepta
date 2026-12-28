"""Measure the frozen MCP role inventory through two native producer entries."""
from hashlib import sha256
import argparse
import json
import os
from pathlib import Path
import subprocess
import time

PINS = {"compiler": "763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60",
        "flat": "c0741c1214d58e4af2bcb2dbb51027585c329ae61f0689162f8a89982cca20f0"}


def digest(raw):
    return sha256(raw).hexdigest()


def check(condition, msg):
    if not condition:
        raise ValueError(msg)


def snapshot(root, head):
    def git(*args):
        return subprocess.check_output(["git", "--no-replace-objects", "-C", root, *args], text=True).strip()
    check(git("rev-parse", "HEAD") == head and not git("status", "--porcelain=v1"), "unfrozen source")
    return git("rev-parse", "HEAD^{tree}")


def observe(root, folder, head, output):
    tree = snapshot(root, head)
    contract = root / "docs/HIA_MCP_CURRENT_AUTHOR_SOURCES_V1.json"
    frozen = contract.read_bytes()
    content = json.loads(frozen)
    inventory = content["author_closure"]
    roles = inventory["roles"]
    names = sorted(set(roles.values()))
    check(len(roles) == inventory["canonical_role_count"] == 64 and
          len(names) == inventory["canonical_unique_sources"] == 62, "changed role domain")
    check(output.resolve() == output and root not in output.parents, "external output required")
    output.mkdir(mode=0o700)
    rows = []
    report = {"schema": "hepta.audit.mcp-role-image-comparison.v1", "head": head, "tree": tree,
              "contract_sha256": digest(frozen), "compiler_images": PINS, "roles": len(roles),
              "unique_sources": len(names), "status": "HOLD", "cases": rows,
              "generated_service_executions": 0}
    try:
        for name in names:
            source = root / name
            raw = source.read_bytes()
            pin = content["files"][name]
            check(source.resolve() == source and digest(raw) == pin["sha256"] and len(raw) == pin["bytes"],
                  "original role source changed")
            row = {"path": name, "roles": sorted(k for k, v in roles.items() if v == name),
                   "source_sha256": digest(raw), "source_bytes": len(raw),
                   "functions": raw.count(b"\nfn "), "blocks": raw.count(b"\nblock ")}
            rows.append(row)
            outputs = []
            for tool, expected in PINS.items():
                binary = folder / tool
                check(binary.resolve() == binary and digest(binary.read_bytes()) == expected, "binary changed")
                argv = [binary] + (["assemble"] if tool == "flat" else [])
                start = time.monotonic_ns()
                child = subprocess.run(argv, input=raw, capture_output=True, env={"PATH": "", "LANG": "C"},
                                       cwd=output, timeout=20)
                row[tool] = {"returncode": child.returncode, "stderr_bytes": len(child.stderr),
                             "bytes": len(child.stdout), "sha256": digest(child.stdout),
                             "elapsed_ns": time.monotonic_ns() - start}
                outputs.append(child.stdout)
            check(source.read_bytes() == raw, "role source changed during build")
            row["match"] = bool(outputs[0]) and outputs[0] == outputs[1] and all(
                row[k]["returncode"] == 0 and not row[k]["stderr_bytes"] for k in PINS)
            if row["match"]:
                with (output / (source.stem + ".bin")).open("xb") as stream:
                    stream.write(outputs[0])
            else:
                print(name, row["compiler"], row["flat"], flush=True)
        check(snapshot(root, head) == tree and contract.read_bytes() == frozen, "checkout drift")
        for row in rows:
            check(digest((root / row["path"]).read_bytes()) == row["source_sha256"], "source drift")
        report["matched_sources"] = sum(r["match"] for r in rows)
        report["matched_roles"] = sum(len(r["roles"]) for r in rows if r["match"])
        report["status"] = "MATCH" if report["matched_sources"] == len(names) else "PARTIAL"
    finally:
        with (output / "report.json").open("x") as stream:
            json.dump(report, stream, sort_keys=True, indent=2)
            stream.write("\n")
        print({k: v for k, v in report.items() if k != "cases"})
    return 0 if report["status"] == "MATCH" else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--generation", required=True, type=Path)
    parser.add_argument("--expected-head", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    raise SystemExit(observe(args.root, args.generation, args.expected_head, args.output))

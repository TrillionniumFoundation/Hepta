"""Check cold evidence and require all three original builders to refuse bad inputs."""
from __future__ import annotations

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys


def check(ok, name):
    if not ok:
        raise ValueError(name)


def main():
    p = ArgumentParser(description=__doc__)
    for name in ("source", "compiler", "cold-report", "output"):
        p.add_argument("--" + name, type=Path, required=True)
    p.add_argument("--refused-report", type=Path, action="append", default=[])
    args = p.parse_args()
    out = args.output.absolute()
    out.mkdir(mode=0o700, exist_ok=False)
    good = json.loads(args.cold_report.read_bytes())
    reports = list(args.refused_report)
    for name in ("wrong-generation", "stale-source", "failed-condition"):
        data = json.loads(args.cold_report.read_bytes())
        if name == "wrong-generation":
            data["generation_sha256"][1] = "0" * 64
        elif name == "stale-source":
            data["source_manifest"]["examples/hia_bootstrap/machine_encoding.hepta"] = "0" * 64
        else:
            data["checks"]["source_export_hashes_preserved"] = False
        file = out / (name + ".json")
        file.write_text(json.dumps(data, sort_keys=True, indent=2) + "\n")
        reports.append(file)
    compiler = args.compiler.resolve(strict=True)
    rows = []
    for i, path in enumerate(reports):
        raw = path.read_bytes()
        item = json.loads(raw)
        checks = item["checks"]
        row = {"status": item["status"], "cold_sha256": sha256(raw).hexdigest(),
               "passed": sum(checks.values()), "checks": len(checks), "exits": {},
               "observed_report": i < len(args.refused_report)}
        if row["observed_report"]:
            check(item["status"] != good["status"] or item["source_manifest"] != good["source_manifest"],
                  "supply rejected cold evidence")
            row.update(wall_ns=item["wall_elapsed_ns"], completion=item["process_owner"]["status"],
                       limit=item["qualification_wall_limit_seconds"])
        else:
            row["mutation"] = path.stem
        for tool in ("machine_encoding", "release_install", "release_selection"):
            script = (args.source / ("tools/build_hia_" + tool + ".py")).resolve(strict=True)
            target = out / f"{i}-{tool}"
            command = [sys.executable, "-I", "-B", str(script), "--compiler", compiler,
                       "--cold-report", path.resolve(strict=True), "--output", target]
            proc = subprocess.run(command, stdin=subprocess.DEVNULL, capture_output=True, cwd=out, timeout=30)
            target.with_suffix(".stderr").write_bytes(proc.stderr)
            check(proc.returncode == 1 and not target.exists() and not proc.stdout
                  and any(msg in proc.stderr for msg in (
                      b"a completed matching native cold qualification is required",
                      b"cold qualification source identity does not match current source")), "unexpected builder result")
            row["exits"][tool] = proc.returncode
        rows.append(row)
    (out / "report.json").write_text(json.dumps(rows, sort_keys=True, indent=2) + "\n")


if __name__ == "__main__":
    main()

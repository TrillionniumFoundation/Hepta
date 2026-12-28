"""Recheck retained Worker envelopes and installed manifest refusal paths."""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys


def check(value, error):
    if not value:
        raise ValueError(error)


def load(path):
    return json.loads(path.read_bytes())


def sha(raw):
    return sha256(raw).hexdigest()


def audit(folder, report, command):
    from hepta.hia_agent_store import wire

    ids = report["installation"]
    args = command + ["--state-root", str(folder / "state"), "--request-json-stdin"]
    for field in ("worker", "backend", "catalog"):
        args += ["--expected-" + field + "-sha256", ids[field + "_sha256"]]
    records = load(folder / "records.json")
    workers = sorted(folder.glob("worker-*"))
    check(len(workers) == len(records) == report["worker_calls"], "incomplete Worker records")
    refusals = Counter()
    seen = Counter()
    for seq, (record, directory) in enumerate(zip(records, workers), 1):
        proc = load(directory / "process.json")
        check(proc["command"] == args and not proc["timed_out"] and proc["returncode"] == 0,
              "Worker launch mismatch")
        check(proc["stderr_sha256"] == sha((directory / "stderr.bin").read_bytes()) == sha(b"")
              and proc["stdout_sha256"] == sha((directory / "stdout.bin").read_bytes()), "stream mismatch")
        request = load(directory / "stdin.json")
        response = load(directory / "stdout.bin")
        check(wire(request) == (directory / "stdin.json").read_bytes()
              and request["request_sha256"] == sha(wire({k: v for k, v in request.items() if k != "request_sha256"})),
              "request digest mismatch")
        check(response["complete"] and all(response[k] == v for k, v in ids.items())
              and all(response[k] == request[k] for k in ("tool", "request_sha256", "profile_sha256", "catalog_sha256")),
              "terminal response mismatch")
        check(directory.name == "worker-%04d-%s" % (seq, request["tool"]) and record["tool"] == request["tool"]
              and record["arguments"] == request["arguments"] and record["response"] == response["response"],
              "client record mismatch")
        if response["response"]["status"] == "rejected":
            refusals[response["response"]["error"]["code"]] += 1
        else:
            check(response["response"]["status"] == "completed", "unexpected response status")
        seen[request["tool"]] += 1
    check(refusals == Counter(E_HIA_CLAIM_REQUIRED=6, E_HIA_RECEIPT_BINDING=1, E_HIA_BASELINE=1),
          "negative controls omitted")
    return {"calls": dict(seen), "rejections": dict(refusals)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    check(sys.flags.isolated and sys.prefix != sys.base_prefix, "use isolated venv python -I")
    check(not any(k.startswith("HEPTA_HIA_") for k in os.environ), "clear ambient HIA selectors")
    os.environ.pop("PYTHONPATH", None)
    os.environ.pop("PYTHONHOME", None)
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    root = args.run.absolute()
    out = args.output.absolute()
    manifest = args.manifest.absolute()
    check(sha(manifest.read_bytes()) == args.sha256, "unexpected manifest pin")
    report = load(root / "report.json")
    check(report["status"] == "PASS" and set(report["results"]) == {"depth4", "repeated"}, "incomplete experiment")
    out.mkdir(mode=0o700, parents=True, exist_ok=False)
    os.chdir(out)
    worker = [sys.executable, "-B", "-E", "-s", "-m", "hepta.hia_agent_worker"]
    profile = ["--scalar-call-execution-profile", "scalar-call-loaded-execution-v1"]
    owner = ["--scalar-call-encoding-manifest", str(manifest)]
    pin = ["--scalar-call-encoding-manifest-sha256", args.sha256]
    controls = {"default": profile, "hia": profile + owner + pin,
                "wrong-pin": profile + owner + [pin[0], "0" * 64],
                "missing-pin": profile + owner, "missing-manifest": profile + pin, "missing-profile": owner + pin}
    statuses, audits = {}, {}
    for key, flags in controls.items():
        process = subprocess.run(worker + flags + ["--installation-manifest"], input=b"",
                                 capture_output=True, timeout=60)
        (out / (key + ".stdout")).write_bytes(process.stdout)
        (out / (key + ".stderr")).write_bytes(process.stderr)
        statuses[key] = process.returncode
        if key in ("default", "hia"):
            check(process.returncode == 0 and not process.stderr, "installed Worker selection failed")
            for case, runs in report["results"].items():
                check(json.loads(process.stdout) == runs[key]["installation"], "installation drift")
                name = case + "-" + key
                audits[name] = audit(root / name, runs[key], worker + flags)
        else:
            check(process.returncode == 2 and not process.stdout, "invalid selector was admitted")
    source = root / "client/examples/hia_safe_core/scalar_calls_repeated.core.hepta"
    cli = Path(sys.executable).with_name("hia")
    fail = subprocess.run([cli, "build", source, "--output", "refused.o"], timeout=60, capture_output=True,
        env=dict(os.environ, HEPTA_HIA_MACHINE_ENCODING_MANIFEST=str(out / "absent.json")))
    (out / "cli.stdout").write_bytes(fail.stdout)
    (out / "cli.stderr").write_bytes(fail.stderr)
    check(fail.returncode == 2 and json.loads(fail.stdout)["ok"] is False and not (out / "refused.o").exists(),
          "installed CLI did not fail closed")
    result = {"status": "PASS", "cli_missing_manifest_exit": fail.returncode, "worker_exits": statuses,
              "report_sha256": sha((root / "report.json").read_bytes()),
              "script_sha256": sha(Path(__file__).read_bytes()), "audit": audits}
    (out / "controls.json").write_text(json.dumps(result, sort_keys=True, indent=2) + "\n")
    print("PASS")


if __name__ == "__main__":
    main()

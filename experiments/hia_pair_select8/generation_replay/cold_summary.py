"""Summarize an existing qualification. The original evidence directory remains necessary."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def summarize(path, source):
    cold = json.loads(path.read_bytes())
    root = path.with_suffix(".cold")
    raw = (root / "qualification.json").read_bytes()
    require(digest(raw) == cold["nested_report_sha256"], "nested evidence")
    inner = json.loads(raw)
    request = json.loads((root / "request.json").read_bytes())
    files = cold["source_manifest"]
    require(files == inner["source_manifest"] == request["source_manifest"], "manifest disagreement")
    for name, expected in files.items():
        rel = Path(name)
        require(not rel.is_absolute() and ".." not in rel.parts, "bad manifest member")
        require(digest((source / rel).read_bytes()) == expected ==
                digest((root / "source" / rel).read_bytes()), name)
    owner = cold["process_owner"]
    require(owner["status"] == "OWNED_PROCESS_COMPLETED" and owner["returncode"] == 0
            and owner["exit_observed_before_deadline"] and not owner["timed_out"]
            and owner["cleanup"]["complete"] and cold["qualification_wall_limit_seconds"] == 180,
            "process ownership or deadline")
    require(inner["status"] == "SELF_HOSTED_FIXED_CORE_PASS"
            and cold["status"] == "COLD_SELFHOST_REPLAY_PASS", "cold verdict")
    for record in (cold, inner):
        require(record["checks"] and all(v is True for v in record["checks"].values()), "failed checks")
    base, changed = cold["generation_sha256"], cold["modified_generation_sha256"]
    for key, values in (("generations", base), ("modified_generations", changed)):
        require([g["produced_sha256"] for g in inner[key]] == values, key)
    require(len(base) == len(changed) == 3 and len(set(base)) == 1 and
            changed[0] != changed[1] == changed[2] != base[2], "fixed point")
    def git(*args):
        return subprocess.check_output(["git", "-C", str(source), *args]).decode().strip()
    require(not git("status", "--porcelain", "--untracked-files=no"), "tracked source changed")
    return dict(schema="hia.experiment.cold-summary.v1", commit=git("rev-parse", "HEAD"),
                tree=git("rev-parse", "HEAD^{tree}"), profile=cold["profile"],
                cold_sha256=digest(path.read_bytes()), qualification_sha256=digest(raw),
                support_sha256=files["docs/HIA_SELFHOST_CORE_SUPPORT.json"],
                checks=len(cold["checks"]), nested_checks=len(inner["checks"]),
                phases=len(inner["qualification_scheduling"]["phases"]),
                source_count=len(files), time_limit_seconds=180, elapsed_ns=cold["wall_elapsed_ns"],
                generation_sha256=base, modified_generation_sha256=changed,
                deployment_authority=False, summary_is_qualification_input=False)


if __name__ == "__main__":
    record = summarize(Path(sys.argv[1]), Path(sys.argv[2]))
    print(json.dumps(record, sort_keys=True, indent=2))

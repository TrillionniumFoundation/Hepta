"""Check internal consistency and optional clean Git identity. Never run the service."""
from pathlib import Path
import hashlib
import json
import re
import subprocess
import sys

if not __debug__:
    raise SystemExit("enable assertions")
d = json.loads(Path(__file__).with_name("observed.json").read_bytes())
assert d["head"] == "4e06bbf87b0c0e60774dc7000ac718d7de921458"
assert d["tree"] == "6d0fdea88033f3a8abf9a4fc5d15d96ee19179ee"
assert d["overall_exit"] == 0 and len(d["logs"]) == 7
assert "0.9.137" in d["logs"]["nx-version"]["version"]
for feat, expected, skipped in [("all", 3016, 46), ("nodefault", 2971, 34)]:
    for step in ("check-", "clippy-", "nx-full-"):
        row = d["logs"][step + feat]
        assert row["exit_code"] == 0 and row["bytes"] > 0 and row["wall_seconds"] > 0
        assert re.fullmatch("[a-f0-9]{64}", row["sha256"])
    assert row["summary"].startswith("Summary [") and re.fullmatch(rf"{expected} tests run: {expected} passed( [(][0-9]+ slow[)])?, {skipped} skipped", row["summary"].split("] ")[1])
    assert row["passes"] == expected and row["failures"] == 0
assert len(sys.argv) in (1, 2)
if len(sys.argv) == 2:
    root = Path(sys.argv[1]).resolve(strict=True)
    def git(*args):
        return subprocess.check_output(["git","--no-replace-objects","-C",str(root),*args],text=True).strip()
    assert git("rev-parse","HEAD") == d["head"] and git("rev-parse","HEAD^{tree}") == d["tree"]
    assert not git("status", "--porcelain")
    assert hashlib.sha256((root/"Cargo.lock").read_bytes()).hexdigest() == d["cargo_lock"]
print(json.dumps(dict(all_pass=3016, nodefault_pass=2971, checkout_checked=len(sys.argv)==2, rerun=False)))

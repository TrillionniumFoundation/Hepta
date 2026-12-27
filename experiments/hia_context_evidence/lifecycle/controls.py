"""Replay the two summaries and exercise edited records in temporary copies."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
if len(sys.argv) != 2:
    raise SystemExit("controls.py CLEAN_HEPTA")
prefix = [sys.executable, "-I", "-B", str(HERE/"audit.py"), sys.argv[1]]
cases = [
    ("fresh", "raw", "selection_sha256", "selection link changed"),
    ("fresh", "raw", "checksum_each", "unexpected method or checksum"),
    ("fresh", "raw", "invoke_ns", "bad invocation measurements"),
    ("fresh", "raw", "total_ns", "lifecycle totals changed"),
    ("fresh", "raw", "policy", "wrong arm order"),
    ("cache", "raw", "method", "unexpected method or checksum"),
    ("cache", "raw", "built", "unaccounted build"),
    ("cache", "raw", "released", "unaccounted release"),
]
for mode in ("fresh", "cache"):
    folder = HERE / "cache" if mode == "cache" else HERE
    actual = subprocess.check_output([*prefix, mode])
    if actual != (folder / "summary.json").read_bytes():
        raise ValueError("summary mismatch")
    print(mode, "summary reproduced")
    with TemporaryDirectory() as tmp:
        target = Path(tmp)
        for f in (folder / "observations").glob("*.json"):
            (target / f.name).write_bytes(f.read_bytes())
        for which, name, key, expected in cases:
            if mode != which:
                continue
            source = folder / "observations" / (name + ".json")
            data = json.loads(source.read_bytes())
            row = data["groups"][0][0]
            if key == "selection_sha256":
                data[key] = "0"*64
            elif key == "built":
                row[key] = not row[key]
            elif key == "released":
                row[key] = ["leaf_v2"]
            elif key in ("policy","method"):
                row[key] = "unknown"
            else:
                row[key] = 0
            (target/source.name).write_text(json.dumps(data))
            proc = subprocess.run([*prefix, mode, str(target)], capture_output=True, text=True)
            if proc.returncode == 0 or expected not in proc.stderr.splitlines()[-1]:
                raise ValueError("wrong refusal for " + key)
            print(mode, key, "refused")

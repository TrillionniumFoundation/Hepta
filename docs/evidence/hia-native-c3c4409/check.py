"""Reject an observed late aggregate receipt both before M0 and in the independent audit."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from tools.qualify_hia_m3_chain import Chain


def check():
    path = HERE / "over-budget.json"
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != "f924632ba086a12dae796fb3f745f43769834b8fe95210f9e81fb6b35e5dbd47":
        raise ValueError("unexpected receipt")
    receipt = json.loads(raw)
    cold = receipt["steps"][0]
    if (cold["wall_elapsed_ns"] != 190_396_096_378 or cold["status"] != "COLD_SELFHOST_REPLAY_PASS"
            or len(cold["checks"]) != 11 or not all(cold["checks"].values())):
        raise ValueError("cold observation changed")
    runner = Chain(ROOT, HERE, receipt["head"])
    with patch.object(runner, "call", return_value=cold) as call:
        try:
            runner.build()
        except ValueError as exc:
            if "cold replay must finish" not in str(exc) or call.call_count != 1:
                raise
        else:
            raise AssertionError("late installation started")
    audit = runpy.run_path(str(HERE.parent / "hia-native-f94386a/check.py"))
    try:
        audit["check_chain"](path, receipt["head"])
    except ValueError as exc:
        if str(exc) != "M3 cold inputs":
            raise
    else:
        raise AssertionError("late receipt accepted")
    print("PASS 190.396 second aggregate refused before M0 and by independent audit")


if __name__ == "__main__":
    check()

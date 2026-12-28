"""Exercise public consistency checks, including mutations with recomputed links."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from module_ssh_check import STAGES, check_bindings, validate
from module_ssh_receipts import digest, wire


def exercise(stage):
    summary = (ROOT / ("module_" + stage + ".json")).read_bytes()
    ledger = (ROOT / ("module_" + stage + "_receipts.json")).read_bytes()
    original = json.loads(ledger)
    bindings = json.loads((ROOT / ("module_" + stage + "_bindings.json")).read_bytes())
    trial = validate(stage, summary, original)
    check_bindings(trial, ledger, bindings)
    counts = {}

    def test(name, mutate):
        t, r, b = deepcopy((trial, original, bindings))
        mutate(t, r, b)
        s = wire(t)
        b["trial_sha256"] = r["trial_sha256"] = digest(s)
        l = wire(r)
        b["receipts_sha256"] = digest(l)
        try:
            checked = validate(stage, s, r)
            check_bindings(checked, l, b)
        except ValueError:
            counts[name] = counts.get(name, 0) + 1
            return
        raise AssertionError("mutated evidence accepted: " + name)

    for index in range(len(original["original_reports"])):
        test("missing_call", lambda t, r, b: r["original_reports"].pop(index))
    for name, value in (("object_invocations", 1), ("production", True), ("restart_equal", 1),
                        ("generation", 2), ("controller_sha256", "0" * 64), ("compiler_sha256", "0" * 64)):
        test("scope_or_identity", lambda t, r, b: t.update({name: value}))
    test("duplicate_owner", lambda t, r, b: r["original_reports"][11].update(
        report_sha256=r["original_reports"][12]["report_sha256"]))
    test("false_replay", lambda t, r, b: r.update(unchanged_inventory=False))
    for label in ("word", "complete"):
        for name, new in (("object_sha256", "0" * 64), ("core_sha256", "0" * 64),
                          ("object_bytes", 0), ("encoding_rederived", False)):
            test("subject", lambda t, r, b: t["subjects"][label].update({name: new}))
        for level in ("core", "json"):
            value = not trial["subjects"][label]["native_" + level]
            test("native_selection", lambda t, r, b: t["subjects"][label].update({"native_" + level: value}))
            test("native_count", lambda t, r, b: b["subjects"][label].update({level + "_observations": 1}))
    return counts


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--stage", action="append", choices=STAGES)
    result = {name: exercise(name) for name in (p.parse_args().stage or STAGES)}
    print(json.dumps(dict(rejected=sum(sum(c.values()) for c in result.values()), profiles=result,
                          status="PASS"), indent=2, sort_keys=True))

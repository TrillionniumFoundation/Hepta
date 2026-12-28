"""Check M3 cross-host summaries and optionally compare retained private bytes."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from module_ssh_receipts import check, digest, match_rows


STAGES = ("m3", "core", "json")
SUBJECTS = {
    "word": (12092, "6396cbe396a6bb0207e00a2dd53d83306cb184387aa33ad843ddf665a52ed0e4",
             7496, "6af2c2c76e9db504a7545068e84e25592cd984ecfae55b0e587cd79c00503b99"),
    "complete": (1170914, "9f64aa36469582c5dd8671c5f54d63aee9cd5ce52025a2577914eeeef7b5539e",
                 629272, "f84ed62f275337a0aad8d69a4216116efb6791147b468d9f04f69d2f11f344f6"),
}


def validate(stage, summary, receipts):
    trial = json.loads(summary)
    check(trial["stage"] == receipts["stage"] == stage and trial["status"] == receipts["status"] == "PASS"
          and trial["generation"] == 3 and trial["production"] is False and trial["object_invocations"] == 0
          and trial["restart_equal"] == 2 and receipts["unchanged_inventory"] is True
          and receipts["trial_sha256"] == digest(summary), "scope or trial digest")
    check(trial["controller_sha256"] == "1ca7e5b8deb30d0883dc4529caf9fa18c8249e443150cb841deff90cad1f753c"
          and trial["compiler_sha256"] == "e556fdf9a6829de204e92b91863025a78cc1918e294a037a04150ca8dc90b0ce"
          and trial["module_manifest_sha256"] == "871bfad53e27246d0485690a3e247ec8b8f9d0ee6a8297796efaaa734b336b0e"
          and (trial["manifest_sha256"] == trial["module_manifest_sha256"]) == (stage == "m3"),
          "controller or compiler lineage")
    index = STAGES.index(stage)
    check(set(trial["subjects"]) == set(SUBJECTS), "missing subjects")
    expected = []
    for label, (size, pin, object_size, object_pin) in SUBJECTS.items():
        source = trial["subjects"][label]
        check(source["native_core"] is (index > 0) and source["native_json"] is (index == 2)
              and source["encoding_rederived"] is True and source["core_bytes"] == size
              and source["core_sha256"] == pin and source["object_bytes"] == object_size
              and source["object_sha256"] == object_pin, "object or native composition evidence")
        expected += ("describe read read read artifact artifact artifact context read artifact "
                     "candidate verify emit read").split()
        expected += ["read"] * ((object_size + 65535) // 65536)
        expected += ["verify", "read"] + ["read"] * index
    rows = receipts["original_reports"]
    check(len(rows) == trial["original_calls"] and [r["tool"] for r in rows] == ["hia_" + t for t in expected]
          and receipts["calls"] == dict(Counter(r["tool"] for r in rows)), "incomplete sequence")
    check(rows[:4] == rows[17 + index:21 + index], "shared discovery owners")
    distinct = {r["report_sha256"] for r in rows}
    check(len(distinct) == receipts["retained_jobs"] == trial["retained_jobs"] == len(rows) - 4
          and all(len(h) == 64 and len(bytes.fromhex(h)) == 32 for h in distinct), "owner count")
    return trial


def check_private(root, trial, receipts):
    stage = trial["stage"]
    result = root / ("result4-" + stage)
    raw = (result / "config.json").read_bytes()
    journal = (result / "calls.jsonl").read_bytes()
    check(digest((root / "fast-target/debug/hepta-runtime").read_bytes()) == trial["controller_sha256"]
          and digest(raw) == trial["configuration_sha256"]
          and digest((root / ("packet4-" + stage + ".json")).read_bytes()) == trial["packet_sha256"]
          and digest(journal) == receipts["journal_sha256"]
          and digest((result / "summary.json").read_bytes()) == receipts["trial_sha256"], "private pins")
    profile = json.loads(raw)["hia_worker"]
    check(profile["selfhost_compiler_sha256"] == trial["manifest_sha256"], "private selection")
    calls = [json.loads(line) for line in journal.splitlines()]
    original = [p.read_bytes() for p in sorted((result / "worker-reports").glob("*.json"))]
    check(len(original) == trial["retained_jobs"]
          and match_rows(calls[1::2], original, profile) == receipts["original_reports"], "private receipts")
    for name, subject in trial["subjects"].items():
        check(digest((result / (name + ".o")).read_bytes()) == subject["object_sha256"], name)


def check_bindings(trial, ledger, bindings):
    stage = trial["stage"]
    check(bindings["stage"] == stage and bindings["status"] == "PASS"
          and bindings["hepta"] == "4a937257d1763cead7844c905743bd5203fd2ba9"
          and bindings["trial_sha256"] == json.loads(ledger)["trial_sha256"]
          and bindings["receipts_sha256"] == digest(ledger)
          and bindings["retained_jobs"] == trial["retained_jobs"] and bindings["object_invocations"] == 0,
          "Worker-side ledger mismatch")
    check(set(bindings["subjects"]) == set(SUBJECTS), "Worker-side subjects")
    for name, row in bindings["subjects"].items():
        check(row["object_sha256"] == trial["subjects"][name]["object_sha256"]
              and row["build_sha256"] != row["encoding_sha256"], "independent derivation identity")
        for level in ("core", "json"):
            enabled = trial["subjects"][name]["native_" + level]
            check(row[level + "_observations"] == (3 if enabled else 0)
                  and (level + "_binding_sha256" in row) == enabled, "native observations")
        for key, value in row.items():
            if key.endswith("_sha256"):
                check(len(value) == 64 and len(bytes.fromhex(value)) == 32, key)


def check_worker_reference(reference, trial):
    check(reference["status"] == "PASS" and reference["generated_object_invocations"] == 0
          and reference["rust_mcp_exercised"] is False and reference["ssh_exercised"] is False
          and reference["hepta"] == "4a937257d1763cead7844c905743bd5203fd2ba9"
          and reference["chain_sha256"] == "17b850a62ca4ae4bd35672031a49265cb1909b63549c5eff18132ec876ff78e1",
          "original Linux chain")
    rows = reference["profiles"]
    check({k: (row["checks"], row["worker_processes"]) for k, row in rows.items()}
          == {"m0": (15, 49), "m0core": (17, 51), "m3": (16, 49), "core": (18, 51), "json": (19, 73)},
          "five Worker profiles")
    check(rows[trial["stage"]]["manifest_sha256"] == trial["manifest_sha256"], "Worker manifest")
    for name, subject in trial["subjects"].items():
        check(reference["objects"][name] == dict(bytes=subject["object_bytes"], sha256=subject["object_sha256"]),
              "Worker reference bytes")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--stage", choices=STAGES, action="append")
    p.add_argument("--private-root", type=Path)
    args = p.parse_args()
    stages = args.stage or STAGES
    manifests = set()
    reference = json.loads((ROOT / "module_workers.json").read_bytes())
    for stage in stages:
        summary = (ROOT / ("module_" + stage + ".json")).read_bytes()
        ledger = (ROOT / ("module_" + stage + "_receipts.json")).read_bytes()
        receipts = json.loads(ledger)
        trial = validate(stage, summary, receipts)
        check_worker_reference(reference, trial)
        check_bindings(trial, ledger, json.loads((ROOT / ("module_" + stage + "_bindings.json")).read_bytes()))
        manifests.add(trial["manifest_sha256"])
        if args.private_root:
            check_private(args.private_root, trial, receipts)
    check(len(manifests) == len(stages), "shared outer selection")
    print(json.dumps(dict(stages=stages, private_checked=args.private_root is not None, status="PASS")))


if __name__ == "__main__":
    main()

"""Audit the isolated compiler export and compare stock and experimental filter bytes."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess


HERE = Path(__file__).resolve().parent
R = runpy.run_path(str(HERE / "measure_borrow.py"))
BASE = "399323c908b81c55857b08ed94bba332d7121a73"
TREE = "97163d03d6655d5e2c5cedf0e2743370c97f1c7f"
CHANGES = {
    "tools/generate_hia_selfhost.py": "27675d52f165f1fc0a7706882aad0a11cff6b7fa881d75f553534999d7d3f0f5",
    "tools/hia_selfhost_word_memory.py": "6fc849ae6f071903ce7fbce2ccf19f63e8e90591beaeb9871359616cd2303d1a",
    "examples/hia_bootstrap/selfhost.hepta": R["SOURCE"],
    "docs/HIA_SELFHOST_CORE_SUPPORT.json": "382c82febef75f09e28665526b031450aca39a27e0a8fef2e66e2a7058bfdd0d",
}
STOCK = "b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"
CONTROLS = ["cfg-worklist-queued-owner-and-local-loan", "cfg-worklist-reject-queued-use-ended-loan",
            "multi-reject-loan-cfg-join-swaps-formal-origins", "multi-reject-loan-null-origin",
            "multi-reject-loan-out-of-range-origin", "entry-last-loan-mut-tail-0-elf",
            "entry-last-loan-mut-tail-0-flat", "cli-output-capacity-reference", "cli-output-overflow"]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def load(path):
    raw = path.read_bytes()
    return json.loads(raw), digest(raw)


def check_cold(root):
    checkout = root / "isolated"
    git = ["git", "--no-replace-objects", "-C", checkout]
    require(subprocess.check_output([*git, "rev-parse", "HEAD", "HEAD^{tree}"],
                                    text=True).split() == [BASE, TREE], "base")
    require(set(subprocess.check_output([*git, "diff", "--name-only", "HEAD"],
                                         text=True).splitlines()) == set(CHANGES), "authoring scope")
    report, cold_sha = load(root / "cold.json")
    require(report["status"] == "COLD_SELFHOST_REPLAY_PASS" and report["returncode"] == 0
            and report["qualification_wall_limit_seconds"] == 180 and 0 < report["wall_elapsed_ns"] <= 180 * 10**9
            and len(report["checks"]) == 11 and all(v is True for v in report["checks"].values()), "cold replay")
    manifest = report["source_manifest"]
    require(len(manifest) == 2101 and all(manifest[k] == v for k, v in CHANGES.items()), "source identity")
    for path, pin in manifest.items():
        require(digest((checkout / path).read_bytes()) == pin, "source drift")
    q, q_sha = load(root / "cold.cold/qualification.json")
    checks = q["checks"]
    require(q_sha == report["nested_report_sha256"] and q["source_manifest"] == manifest
            and q["checkout"]["kind"] == "source_export" and q["status"] == "SELF_HOSTED_FIXED_CORE_PASS"
            and len(checks) == 5157 and all(v is True for v in checks.values()), "fixed Core")
    labels = [prefix + "-" + k for prefix in ("original", "modified") for k in CONTROLS]
    require(all(checks.get(k) is True for k in labels), "focused controls")
    normal = report["generation_sha256"]
    other = report["modified_generation_sha256"]
    require(normal == [R["FLAT"]] * 3 and other[0] != other[1] == other[2] and other[2] != normal[-1],
            "compiler generations")
    for key, values in (("generations", normal), ("modified_generations", other)):
        require([r["produced_sha256"] for r in q[key]] == values
                and all(r["source_unchanged"] is True and not r["forbidden_compiler_modules_loaded"]
                        for r in q[key]), "compiler provenance")
    return dict(cold_sha256=cold_sha, nested_sha256=q_sha, elapsed_ns=report["wall_elapsed_ns"],
                cold_checks=len(report["checks"]), checks=len(checks), selected=labels, sources=len(manifest),
                generations=normal, modified_generations=other, flat_bytes=q["generations"][-1]["produced_bytes"])


def controller(folder, identity):
    report, pin = load(folder / "REPORT.json")
    require(report["complete"] is True and report["whole_controller_qualified"] is False
            and report["tests"] == 26 and report["native_calls"] == len(report["calls"]) == 681
            and report["uri_private_buffer_native_calls"] == 525 and len(report["products"]) == 7
            and all(not report[k] for k in ("skipped", "failures", "errors", "unexpected_successes",
                                            "expected_failures")), "controller")
    require([item["produced_sha256"] for item in report["compiler_generations"][1:]] == [identity] * 2,
            "controller compiler")
    calls = []
    for row in report["calls"]:
        for kind in ("input", "output"):
            raw = (folder / "cases" / (row["case"] + "." + kind + ".bin")).read_bytes()
            require(digest(raw) == row[kind]["sha256"] and len(raw) == row[kind]["bytes"], "case binding")
        calls.append({k: v for k, v in row.items() if k != "seconds"})
    products = {k: {"command": v["sha256"], "flat": v["flat_image_pin"]["sha256"]}
                for k, v in report["products"].items()}
    return calls, dict(report_sha256=pin, products=products, tests=26, pending=report["pending_complete_schema_filters"])


def qualify(root, stock):
    require(digest((HERE / "borrow.patch").read_bytes()) == R["PATCH"], "patch")
    cold = check_cold(root)
    candidate = root / "stdio"
    a, left = controller(stock, STOCK)
    b, right = controller(candidate, R["FLAT"])
    require(a == b and left["pending"] == right["pending"] and len({r["case"] for r in a}) == 681,
            "controller records")
    results = {}
    for kind in ("input", "output"):
        paths = [sorted(str(p.relative_to(d / "cases")) for p in (d / "cases").rglob("*." + kind + ".bin"))
                 for d in (stock, candidate)]
        require(paths[0] == paths[1] and len(paths[0]) == 1206, "case inventory")
        rows = []
        for path in paths[0]:
            data = (stock / "cases" / path).read_bytes()
            require(data == (candidate / "cases" / path).read_bytes(), "controller byte mismatch")
            rows.append((path, digest(data)))
        results[kind] = dict(pairs=len(rows), inventory_sha256=digest(json.dumps(rows).encode()))
    return dict(schema="hia.records.borrow-qualification.v1", base=BASE, tree=TREE, patch=R["PATCH"],
                changes=CHANGES, cold=cold, stock=left, candidate=right, compared=results,
                counts=Counter(r["role"] for r in a), verifier=digest(Path(__file__).read_bytes()))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--stock", type=Path, required=True)
    print(json.dumps(qualify(**vars(p.parse_args())), sort_keys=True, indent=2))

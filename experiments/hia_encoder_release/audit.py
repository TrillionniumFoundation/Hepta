"""Verify published counts and identities. Optionally inspect private raw receipts."""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import struct

REFUSALS = {
    "wrong-package-digest": 11, "no-overwrite": 14, "changed-installed-image": 11,
    "deny-corrupt-activation": 11, "reject-noop": 19, "reject-unknown-previous": 20,
    "busy-selection": 18, "stale-sequence": 19, "swapped-package": 11,
    "rollback-to-current": 19, "pre-rollback-sequence": 19,
}
EXPECTED = {
    "worker_calls": 240, "worker_rejections": 48, "loaded_checks": 36,
    "execution_queries": 270, "distinct_execution_children": 18, "publication_refusals": 13,
}


def check(ok, name):
    if not ok:
        raise ValueError("inconsistent " + name)


def digest(raw):
    return sha256(raw).hexdigest()


def package(where, pin, files):
    raw = (where / (pin + ".hiapack")).read_bytes()
    directory = where / "releases" / pin
    check(digest(raw) == pin and raw[:24] == struct.pack("<8sQQ", b"HIAREL01", len(files), 0),
          "package identity")
    check(set(p.name for p in directory.iterdir()) == set(files) and directory.stat().st_mode & 0o7777 == 0o500,
          "installed inventory")
    at = 24
    for name, expected in files.items():
        n, mode, size = struct.unpack_from("<3Q", raw, at)
        at += 24
        check(mode == 0o400 and n == len(name) and raw[at:at+n] == name.encode(), "member descriptor")
        at += n
        data = raw[at:at+size]
        path = directory / name
        check(len(data) == size and digest(data) == expected and path.read_bytes() == data
              and path.stat().st_mode & 0o7777 == mode and path.stat().st_nlink == 1, "member payload")
        at += size
    check(at == len(raw), "package length")


def native(data, where):
    a, b = data["release_ids"]
    check(a != b, "distinct package identities")
    if where:
        one = {"hia_core-0.3.0-py3-none-any.whl": data["inputs"]["wheel_sha256"]}
        package(where, a, one)
        package(where, b, {**one,
                           "manifest.json": data["build_pins"]["encoder/manifest.json"],
                           "machine-encoding.image.bin": data["build_pins"]["encoder/machine-encoding.image.bin"]})
        raw = (where / "releases/.hia-selection.current").read_bytes()
        body = struct.pack("<8sQQQ64s64s", b"HIASEL01", 3, 2, 0, a.encode(), b.encode())
        check(raw == body + sha256(body).digest(), "rollback record")
    refusals = Counter()
    history = [(0, None, None), (1, a, None), (2, b, a), (3, a, b)]
    index = 0
    verified = Counter()
    for n, row in enumerate(data["native_calls"]):
        label, code, op = row["case"], row["exit"], row["operation"]
        if where:
            log = where / f"{n:03d}-{label}"
            raw = log.with_suffix(".stdout").read_bytes()
            check(digest(raw) == row["stdout_sha256"] and not log.with_suffix(".stderr").read_bytes(),
                  "native streams")
            check(raw == b"" if code else json.loads(raw) == row["receipt"], "native receipt")
        if code:
            check(code == REFUSALS.get(label) and "receipt" not in row
                  and row["stdout_sha256"] == digest(b""), "native refusal")
            refusals[label] += 1
            continue
        receipt = row["receipt"]
        if row["tool"] == "hia-release":
            check(receipt["sha256"] == row["input_sha256"] in (a, b)
                  and receipt["files"] == (1 if receipt["sha256"] == a else 3)
                  and receipt["published"] is (op == "install"), "immutable readback")
        else:
            check(row["tool"] == "hia-select" and op == receipt["operation"], "selector operation")
            if op in ("activate", "rollback"):
                index += 1
                check(index <= 3 and op == ("rollback" if index == 3 else "activate"), "state transition")
            check(history[index] == tuple(receipt[k] for k in ("sequence", "current", "previous"))
                  and receipt["release_verified"] is (op != "status"), "selection receipt")
            if op == "verify":
                verified[index] += 1
            if op != "status":
                check(row["input_sha256"] == receipt["current"], "selection package")
    check(index == 3 and verified == Counter({1: 2, 2: 2, 3: 2}), "verified transitions")
    check(refusals == Counter({key: 3 if key == "busy-selection" else 1 for key in REFUSALS}),
          "denial inventory")


def observed(data, where):
    before, active, after = data["observations"]
    check(before["installation"] == after["installation"] and
          before["installation"]["backend_sha256"] != active["installation"]["backend_sha256"], "backend")
    for field in ("worker_sha256", "catalog_sha256"):
        check(before["installation"][field] == active["installation"][field], "stable " + field)
    for i, (run, stage) in enumerate(zip((before, active, after), ("initial", "selected", "restored"))):
        label = "hia" if i == 1 else "default"
        check(run["status"] == "PASS" and run["operator"] == label and run["sequence"] == i + 1 and
              run["release_sha256"] == data["release_ids"][i % 2], stage)
        if where:
            output = where / stage
            check(digest((output / "report.json").read_bytes()) == run["observer_report_sha256"],
                  "private observer digest")
            check(not (output / "stale-pin-state").exists(), "refusal created state")
        if i:
            check(run["stale_backend_exit"] == 2, "stale backend")
        for case, lease in (("depth4", [32]), ("repeated", [37])):
            item = run["results"][case]
            check(item["installation"] == run["installation"] and item["profile"]["id"] == "hia-checked-release-v1",
                  "installation binding")
            check(item["owner"]["manifest_sha256"] == data["build_pins"]["encoder/manifest.json"]
                  if i == 1 else item["owner"] is None, "encoder")
            check(item["inputs"] == 256 and item["worker_calls"] == sum(item["audit"]["calls"].values()) == 40
                  and sum(item["audit"]["rejections"].values()) == 8 and item["lease_result"] == lease
                  and item["execution_queries"] == 45 and item["distinct_execution_children"] == 3
                  and item["loaded_checks"] == 6 and item["proof"] == ["sat", "unsat", "unsat"]
                  and item["refutation"] == ["sat", "unsat", "sat"] and
                  item["counterexample"]["baseline"] != item["counterexample"]["divergent"], "execution receipts")
            for key in ("builds", "workload_sha256", "oracle_output_sha256", "rejections", "outcome"):
                check(item[key] == before["results"][case][key], case + " " + key)
            if where:
                folder = output / (case + "-" + label)
                check(json.loads((folder / "result.json").read_bytes()) ==
                      {k: v for k, v in item.items() if k != "audit"}, "case projection")
                workers = sorted(folder.glob("worker-*"))
                check(len(workers) == 40, "retained Worker count")
                for child in workers:
                    proc = json.loads((child / "process.json").read_bytes())
                    for name in ("stdout", "stderr"):
                        check(digest((child / (name + ".bin")).read_bytes()) == proc[name + "_sha256"],
                              "Worker stream")
                    flags = proc["command"]
                    flag = "--scalar-call-encoding-manifest"
                    check((flag in flags) == (i == 1), "Worker owner")
                    if i == 1:
                        check(flags[flags.index(flag) + 1] == str(where / "releases" / run["release_sha256"]
                                                                 / "manifest.json"), "deployed path")


def cold(data, path):
    summary = json.loads(path.read_bytes())
    actual = summary["accepted"]["build"]
    refs = list(summary["accepted"].values())
    denied = summary["refusals"]
    check(actual["cold_sha256"] == data["inputs"]["cold_sha256"], "build report")
    check(len(refs) == 2 and all(r["passed"] == r["checks"] == 11 and r["limit"] == 180
          and r["compiler_sha256"] == data["inputs"]["compiler_sha256"]
          and r["source_count"] == 2075 and r["sources_sha256"] == actual["sources_sha256"]
          and r["status"] == "COLD_SELFHOST_REPLAY_PASS" for r in refs), "cold report bindings")
    check(len(denied) == 6 and len(set(r["cold_sha256"] for r in denied)) == 6 and all(
          r["exits"] == {"machine_encoding": 1, "release_install": 1, "release_selection": 1}
          for r in denied), "builder denials")
    check({r["mutation"] for r in denied if "mutation" in r} ==
          {"wrong-generation", "stale-source", "failed-condition"}, "mutated controls")
    failed = summary["extra_attempts"]
    check(len(failed) == 2 and all(r["completion"] == "QUALIFICATION_TIMEOUT" and r["limit"] == 180
          and r["passed"] == 6 and r["status"] == "FAIL" and r["sources_sha256"] == actual["sources_sha256"]
          and r["cold_sha256"] in {s["cold_sha256"] for s in denied} for r in failed), "time limits")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    args = parser.parse_args()
    here = Path(__file__).resolve().parent
    where = args.private.resolve(strict=True) if args.private else None
    raw = ((where or here) / "report.json").read_bytes()
    data = json.loads(raw)
    check(data["status"] == "PASS" and data["totals"] == EXPECTED and data["inputs"]["cold_checks"] == 11,
          "coverage")
    for name in ("qualify.py", "run_installed.py"):
        check(digest((here / name).read_bytes()) == data["inputs"]["scripts"][name], name)
    if not where:
        cold(data, here / 'cold_controls.json')
    native(data, where)
    observed(data, where)
    print(json.dumps({"report_sha256": digest(raw), "private_files_checked": bool(where), **EXPECTED}, sort_keys=True))


if __name__ == "__main__":
    main()

"""Check the public disclosures and bind the three earlier reports to the original publication."""
import argparse
from hashlib import sha256
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
PINS = {
    "historical.json": "cc80aedcd1b8fc35473574ce4b0a0b2d76c40b0b1c60f39efce7d7e82590b0c5",
    "live.json": "c5909eba12a7bda9e95c030672f5f8962301f7b6af7ed4ae8ef80bf2afd6225b",
    "patched.json": "8724d4111e98c36c0eac819a56b9258f6dfed7df4120d0ae02f0ddb958b54388",
    "holds.json": "f0b4e92b009cfd9861daee968007e9642b7430ab3269e04ecc8cc859f741d325",
    "observed.json": "faadbd30223aaded8f65d364f43634f36e784b6e1f1ad87321f9695feb736e19",
    "stress-baseline.json": "1d9c4bf9c7a5c5850c6dfc3c7ccbd49267a3c049d9afee66eadfcb240a70a876",
    "stress-patched.json": "815f14bab867213cd325f16cc4e7642f41b5c79deb2a51aa18911d3a278bdb28",
}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def read(path):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == PINS[path.name], "wrong published input " + path.name)
    return json.loads(raw)


def check(parallel):
    prior = read(parallel / "observed.json")["runs"]
    old, live, patched, held = [read(HERE / name) for name in
                               ("historical.json", "live.json", "patched.json", "holds.json")]
    require(len(prior) == len(old) == len(live) == len(patched) == len(held) == 3, "missing trials")
    for run, row in zip(prior, old):
        require(row["original_report_sha256"] == run["report_sha256"]
                and row["corroborated_unknowns"] == run["race_unknown"]
                and row["completed_owners"] == run["race_completed"], "old identity or outcome changed")
    require([r["corroborated_unknowns"] for r in old] == [3, 2, 3], "eight archived observations")
    rows = old + live + patched
    require(len({r["original_report_sha256"] for r in rows + held}) == 12, "reused report")
    require(len({r["request_sha256"] for r in rows + held[:2]}) == 11, "reused request digest")
    for name in ("profile_sha256", "peer_response_sha256", "peer_manifest_sha256"):
        require(len({r[name] for r in rows}) == 9, "mixed result groups")
    owners = set()
    for row in rows:
        witnesses = row["observations"]
        winners = [w for w in witnesses if w["controller_status"] == w["worker_status"] == "completed"]
        original = [w for w in witnesses if w["controller_status"] == "unknown" and w["worker_status"] == "rejected"]
        require(row["execution_authority"] is False and row["unknowns_changed"] == 0, "changed authority")
        require(len(witnesses) == len(original) + len(winners) == 4
                and 0 < len(winners) == row["completed_owners"]
                and len(original) == row["corroborated_unknowns"], "changed owner outcomes")
        require(len({w["worker_stdout_sha256"] for w in winners}) == 1, "inconsistent completed peers")
        for w in witnesses:
            require(w["original_job_sha256"] not in owners and len(w["terminal_record_sha256"]) == 64,
                    "owner reused or terminal record missing")
            owners.add(w["original_job_sha256"])
    observer = sha256((HERE / "qualify.py").read_bytes()).hexdigest()
    for row in live + patched:
        d = row["live"]
        require(row["corroborated_unknowns"] == 3 and d["new_workers"] == 0 and d["controller_restarts"] == 4
                and d["read_only_calls"] == 16 and d["inventories_unchanged"] is True, "readback changed")
        require(d["observer_sha256"] == observer and d["sources"]["runtime"] == prior[0]["sources"]["runtime"]
                and d["runtime_binary_sha256"] == prior[0]["runtime_binary_sha256"]
                and d["ssh_fixture_sha256"] == prior[0]["ssh_fixture_sha256"], "different observer or runtime")
        if row in live:
            require(d["sources"] == prior[0]["sources"] and d["worker_sha256"] == prior[0]["worker_sha256"]
                    and d["cold_report_sha256"] == prior[0]["cold_report_sha256"], "different baseline")
        else:
            require(d["sources"]["hepta"]["tree"] == "22b6f2e5acc0b9cdeab02d6b50a56ecad90d6f8e"
                    and d["worker_sha256"] != prior[0]["worker_sha256"]
                    and d["cold_report_sha256"] != prior[0]["cold_report_sha256"], "stale patch identity")
    require(all(r["status"] == "HOLD" for r in held) and held[2]["reason"] == "STALE_SOURCE_CONTRACT"
            and held[2]["ssh_started"] is False, "missing refused trial")
    for r in held[:2]:
        require(r["original_job_sha256"] not in owners and r["reason"] == "HIA_WORKER_TERMINATED"
                and r["initialization"] == "PRAGMA journal_mode=WAL" and r["corroborated_unknowns"] == 0,
                "startup failure counted as a request observation")
    baseline, fixed = (read(HERE / name) for name in ("stress-baseline.json", "stress-patched.json"))
    for result, sample in ((baseline, live), (fixed, patched)):
        require(result["tree"] == sample[0]["live"]["sources"]["hepta"]["tree"]
                and result["directories"] == 500 and result["threads"] == 4
                and result["outcomes"]["reopen"] == {"wal": 2000}, "different stress conditions")
    require(baseline["sqlite"] == fixed["sqlite"] and fixed["outcomes"]["fresh"] == {"wal": 2000}
            and baseline["outcomes"]["fresh"] == {"wal": 1868, "SQLITE_BUSY": 132}, "changed startup evidence")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parallel", type=Path, default=HERE.parent / "hia_mcp_parallel")
    check(parser.parse_args().parallel)
    print("Verified 8 historical and 18 new uncertain observations, 96 read-only calls and 3 retained holds.")

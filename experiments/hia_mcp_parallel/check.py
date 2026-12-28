"""Verify the published summary and its relationship to the experiment source."""
from hashlib import sha256
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def verify():
    data = (HERE / "observed.json").read_bytes()
    require(sha256(data).hexdigest() == "faadbd30223aaded8f65d364f43634f36e784b6e1f1ad87321f9695feb736e19",
            "summary digest")
    runs = json.loads(data)["runs"]
    require(len(runs) == len({x["report_sha256"] for x in runs}) == len({x["cleanup_sha256"] for x in runs}) == 3,
            "three independent runs required")
    script = sha256((HERE / "qualify.py").read_bytes()).hexdigest()
    for row in runs:
        require(row["script_sha256"] == script and row["profile"] == "private-local-ssh-v1"
                and row["sources"]["hepta"]["commit"] == "0833b58fbced0cbeac2c45b3349ad9474f9aa81d"
                and row["sources"]["runtime"]["commit"] == "ea03612e3814a02c0121e68dab66cd26e2eca0d1",
                "source selection")
        require(row["controllers"] == 4 and row["controller_sessions"] == 8 and row["barrier_rounds"] == 9
                and row["minimum_overlap_ns"] > 0 and row["distinct_jobs"] == 14
                and row["terminal_receipts"] == 27 and row["unread_original_recovered"] is True, "recovery")
        require(row["exclusive_lock_refused"] is True and row["admissions"] == 2
                and row["budget_rejections"] == row["bound_conflicts"] == 4, "admission controls")
        require(row["pipelined_rpcs"] == row["pipelined_pending"] == 4 and row["pipelined_owners"] == 1
                and sorted(row["pipeline_reply_order"]) == [7001, 7002, 7003, 7004], "pipeline binding")
        require(0 < row["race_completed"] <= 4 and row["race_completed"] + row["race_unknown"] == 4,
                "race accounting")
    require(sum(x["race_completed"] for x in runs) == 4 and sum(x["race_unknown"] for x in runs) == 8,
            "recorded contention outcomes")
    for key in ("sources", "runtime_binary_sha256", "cold_report_sha256", "worker_sha256",
                "helper_manifest_sha256", "helper_image_sha256", "ssh_fixture_sha256"):
        require(all(x[key] == runs[0][key] for x in runs), key)


if __name__ == "__main__":
    verify()
    print("Verified three summaries, 42 original jobs, 81 receipts and eight uncertain observations.")

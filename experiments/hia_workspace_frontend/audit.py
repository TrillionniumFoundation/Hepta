"""Offline verification of the assembly and record-production experiment."""
import json
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent


def need(ok, why):
    if not ok:
        raise ValueError(why)


def pin(path):
    return sha256(path.read_bytes()).hexdigest()


def audit():
    result = HERE / "results.json"
    control = HERE / "controls.json"
    old = BASE / "hia_workspace_writer/results.json"
    need(pin(result) == "886545e581e276974b43d3d5130baf9a75bc9bfc7072e6ae250de14c408b9695"
         and pin(control) == "a02ba9898bc813b1dc862d0c8b39fa6beb08f18482fae035c74a953ad5238488",
         "observations")
    doc = json.loads(result.read_bytes())
    cases = json.loads(control.read_bytes())
    need(pin(old) == doc["reference"] and all(pin(HERE / k) == v for k, v in doc["files"].items())
         and (cases["accepted"], cases["refused"]) == (31, 44) and pin(HERE / "controls.py") == cases["source"],
         "source and tests")
    ref = json.loads(old.read_bytes())
    rows = doc["rows"]
    need(doc["compiler"] == ref["compiler"] and doc["agent"] == ref["agent"]
         and len(rows) == 62 and rows.keys() == ref["rows"].keys(), "roster and compilers")
    for k, row in rows.items():
        prior = ref["rows"][k]
        need(row["workspace"] == prior["workspace"] and row["frames"] == prior["stream"]
             and 1 <= row["batches"] <= row["functions"] <= 256 and len(bytes.fromhex(row["batch_sha256"])) == 32
             and 0 < row["bytes"] < prior["size"] + row["functions"]*8, "stream " + k)
    need([sum(x[k] for x in rows.values()) for k in ("functions", "batches", "bytes")] ==
         [2112, 71, 20427125], "totals")
    need(pin(BASE / "hia_word64_consumers/run_word64_consumer.py") ==
         "e83520b33dfffa89cf71c63e4e35146618b84ed2ae9b49717c9a6b70b8ca9119"
         and pin(BASE / "hia_workspace_writer/package.py") ==
         "bc0f21ceadb447565f3eb0a5230b222068bac9a375aa674c507442c3b37426d5", "compiler handoff")
    print("62 sources, 2112 functions, 71 batches and 256 existing segments verified with 75 controls.")


if __name__ == "__main__":
    audit()

"""Join original local M3 observations to independent Agent bootstraps."""
from hashlib import sha256
import json
import runpy
from pathlib import Path

HERE = Path(__file__).resolve().parent
DOCS = HERE.parents[1] / "docs/evidence"
PINS = {"0833b58": "70824391bf41d581cd1f8abc1a0cad1a76c146ec0c4fcacba1d6c718c3f0d4a9",
        "c462f37": "23ad777b0b60fdf37f3df1adea7bdf811787b7f054a0755a885b0c745946a0e4",
        "c415ccc": "33dee3bbcdd16cd286e332b6c90f568636414e0dfca32a08e2f1ecf6b3dfb204"}


def need(value, label):
    if not value:
        raise ValueError(label)


def pin(path):
    return sha256(path.read_bytes()).hexdigest()


def verify():
    records = []
    for name, expected in PINS.items():
        path = HERE / (name + ".json")
        need(pin(path) == expected, "changed observation")
        report = json.loads(path.read_bytes())
        chain = json.loads((DOCS / ("hia-native-" + name) / "m3.json").read_bytes())
        chain_file = DOCS / ("hia-native-" + name) / "m3.json"
        need(report["head"][:7] == name, "wrong source")
        runpy.run_path(str(DOCS / "hia-native-f94386a/check.py"))["check_chain"](chain_file, report["head"])
        steps = chain["steps"]
        need(report["head"] == chain["head"] and report["chain_sha256"] == chain["private_chain_sha256"]
             and report["m3_manifest_sha256"] == steps[4]["manifest_sha256"]
             and report["driver_sha256"] == pin(HERE / "qualify.py") and report["shell_sha256"] ==
             pin(HERE / "standalone.sh"), "input pins")
        need(report["status"] == "M3_TO_PRIVATE_AGENT_PASS" and not report["worker_objects_executed"]
             and not report["active_service_changed"] and report["connections"] == 0
             and report["release_controls"] == {"positive": 4, "negative": 19, "status": "PASS"}
             and sum(report["child_exec_attempts"].values()) == 389, "observation scope")
        elf, files = report["private_f0"], report["files"]
        need(elf["text_sha256"] == report["flat_sha256"] == steps[0]["generation_sha256"][2]
             and elf["exports"] == ["f0"] and report["modified"] == steps[0]["modified_generation_sha256"]
             and all(files["compiler-" + str(i)] == files["seed"] and
                     files["flat-" + str(i)] == elf["text_sha256"] for i in (1, 2, 3))
             and files["private/g3/capabilities-1.json"] == files["private/g3/capabilities-3.json"],
             "compiler or rollback drift")
        for row in steps[-3:]:
            comp = row["compiler"]
            body = report["worker_text"][row["step"]]
            need(comp["object_sha256"] == report["worker_object_sha256"]
                 and comp["source_sha256"] == report["compiler_source_sha256"]
                 and body["wrapper_bytes"] == elf["entry_wrapper_bytes"] == 78
                 and body["body_bytes"] + 78 == elf["text_bytes"] == 628108
                 and len(body["scalar_exports"]) == 8 and "f0" not in body["scalar_exports"], "object")
        records.append(report)
    for key in ("head", "chain_sha256", "m3_manifest_sha256"):
        need(len({r[key] for r in records}) == len(records), "reused observation")
    x = records[0]
    for y in records[1:]:
        need({k for k in x.keys() | y.keys() if x.get(k) != y.get(k)} ==
             {"head", "chain_sha256", "m3_manifest_sha256"}, "unexpected cross-run difference")
    print(len(records), "M3 installations with Worker bodies, private f0, executable successors and releases verified.")


if __name__ == "__main__":
    verify()

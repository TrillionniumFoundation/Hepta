"""Bind the archived stream writer trials to independently retained workspace records."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
PLAN = HERE.parent / "hia_native_partition"
PIN = "9b439c24196da23c26345862f08dfd267b7ec5e0b75da52d232f264569dbee5a"
CONTROL = "848bab5981ac57d44e5afa8aae5010345a7d9507ee9fb6674f2cabb3d1bb5b68"
WRITER = "f50a33c484fe5aaf5580334900dbb5da45da70ef8618a8f78c5cbc29e34fbef9"


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def need(ok, label):
    if not ok:
        raise ValueError(label)


def verify(doc, trial):
    need(doc["head"] == "135c62a1adedf3b6f5305546c867b4cdfa9aacbf"
         and doc["planner"] == "9724ebb67c30cbc21bd5b34f647cfd654fdc2d4377fcc04edaea6d462328070f"
         and doc["writer"] == trial["writer"] == WRITER, "producer pins")
    need(doc["sources"] == {k: digest(HERE / k) for k in ("writer.hepta", "writer.py", "generate.py", "qualify.py")}
         and trial["driver"] == digest(HERE / "controls.py"), "observer drift")
    old = json.loads((PLAN / "records.json").read_bytes())
    rows = doc["rows"]
    need(len(rows) == 62 and set(old) == set(rows), "roster")
    for name, row in rows.items():
        need(all(old[name][f] == row[f] for f in ("source", "workspace", "facts"))
             and old[name]["native"] == row["plan"] and 0 < row["size"] <= 8 << 20
             and row["empty"] == 0 and len(bytes.fromhex(row["stream"])) == 32, "workspace or plan " + name)
        multi = name in ("agent_response_schema", "mcp_input_diagnostic")
        need((row["size"] > 900000) == multi and row["segments"] == (8 if multi else 4), "segmentation")
    need(sum(r["segments"] for r in rows.values()) == 256 and
         sum(r["size"] for r in rows.values()) == 20580952, "stream totals")
    need([trial[k] for k in ("cases", "segments", "accepted_frame", "refusals")] == [16, 646, 1, 27],
         "control matrix")


def owners(rows):
    area = HERE.parents[1] / "docs/evidence/hia-native-f94386a"
    previous = json.loads((area / "package.json").read_bytes())["sources"]
    need(digest(HERE / "owners.json") ==
         "af3ed8ec07f1a7bee584328fee4ea57a8d0d16303f09e853a1ac1c6846c62499", "pilot observations")
    pilot = json.loads((HERE / "owners.json").read_bytes())
    # The pilot used the pre-reader owner retained at 7fe6c72. The successor
    # adds a separately selected HIA record path and keeps the same child.
    need(pilot["driver"] == "15ad6d41c5c81d6e12b93dae158b33651989df0f24fe9bb2125ed3477faabbd1",
         "historical pilot owner")
    need(digest(HERE.parent / "hia_word64_consumers/run_word64_consumer.py") ==
         "e83520b33dfffa89cf71c63e4e35146618b84ed2ae9b49717c9a6b70b8ca9119", "current owner")
    records = json.loads((PLAN / "records.json").read_bytes())
    need(set(pilot["reports"]) == {k for k, r in records.items() if r["prior_scalar_refused"]}, "pilot inputs")
    for name, proof in pilot["reports"].items():
        row = rows[name]
        first = previous["examples/hia_bootstrap/" + name + ".hepta"]
        evidence = proof["native_workspace"]
        need(proof["source"] == first["source_sha256"] and proof["linked"] == first["compiler_image_sha256"]
             and proof["classic"] == first["classic_sha256"] and proof["calls"] == [10, 25]
             and proof["target_executed"] is False and evidence["writer"] == WRITER
             and evidence["segment_sha256"] == row["stream"] and evidence["reference_equal"] is True
             and evidence["graph_sha256"] == row["plan"] and evidence["bytes"] == row["size"]
             and evidence["segments"] == row["segments"], "owner binding " + name)
    print("Four original source refusals compiled and bridged in 140 verified native calls.")


if __name__ == "__main__":
    runpy.run_path(str(PLAN / "audit.py"))["verify"]()
    need(digest(HERE / "results.json") == PIN and digest(HERE / "controls.json") == CONTROL, "receipt pins")
    records = json.loads((HERE / "results.json").read_bytes())
    tests = json.loads((HERE / "controls.json").read_bytes())
    verify(records, tests)
    owners(records["rows"])
    for k in ("segments", "workspace", "facts", "size", "plan", "empty"):
        bad = deepcopy(records)
        bad["rows"]["agent_response_schema"][k] = 1
        try:
            verify(bad, tests)
        except ValueError:
            continue
        raise ValueError("accepted altered " + k)
    print("256 segments and 20,580,952 bytes agree across all 62 workspaces. 27 native refusals.")

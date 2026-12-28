"""Verify the two release observations without executing any payload."""
from pathlib import Path
import json
import runpy

HERE = Path(__file__).resolve().parent
q = runpy.run_path(str(HERE / "qualify.py"))
need, digest, a, b = (q[k] for k in ("need", "digest", "A", "B"))


def audit():
    report, controls = HERE / "report.json", HERE / "controls.json"
    need(digest(report) == "ecb18d94a12699d733e6441a4a2238c9b27a1fc92ae0d59a270e52f376f9af98"
         and digest(controls) == "0a0962a173a53616acf7436b57144a8320529c9a87965a1a7c99af6b0bc88472", "records")
    x, c = json.loads(report.read_bytes()), json.loads(controls.read_bytes())
    need(c["source"] == digest(HERE / "controls.py") and c["overhead"] == 303
         and (c["positive"], c["refused"]) == (97, 51), "frame checks")
    need(all(digest(HERE / k) == v for k, v in x["scripts"].items()) and
         tuple(map(digest, q["SOURCES"].values())) == q["PINS"], "writers or assembly")
    old = json.loads(q["REFERENCE"].read_bytes())
    need(digest(q["REFERENCE"]) == x["reference"] and old["driver"] == digest(q["DRIVER"])
         and old["service"] == x["installed_service"] and len(old["tools"]) == 15, "reference")
    need(x["default_changed"] is False and x["worker_exercised"] is False and
         x["refusals"] == [["package", 11], ["stale", 19], ["wrong-rollback", 11]], "transition scope")
    m = x["members"]
    need({n for n in q["ROLES"] if m[a][n] != m[b][n]} == {"hia-native"}, "agent change")
    for key in (a, b):
        need(set(m[key]) == set(q["ROLES"]) and sum(v["size"] for v in m[key].values())+303 == 12873038
             and m[key]["hia-mcp-service"]["sha256"] == old["service"], "package")
    last = None
    for i, (row, key) in enumerate(zip(x["history"], (a, b, a), strict=True), 1):
        need(row["chunks"] == 30 and row["verified"] == dict(schema="hepta.hia.release-selection.v1",
             operation="verify", sequence=i, current=key, previous=last, release_verified=True), "selection")
        need(set(row["assembled"]) == set(q["SOURCES"]), "rebuild roles")
        for role, result in row["assembled"].items():
            need(result["refused_exec"] == (key == a) and result["profile"] == ("flat" if key == a else "exec")
                 and result["bytes"] == m[key][role]["size"] - (542 if key == a else 0)
                 and (key == a or result["sha256"] == m[key][role]["sha256"]), role)
        for case, observed in zip(old["observations"], row["replay"], strict=True):
            need(observed == dict(case=case["case"], response=case["sha256"], code=case["returncode"],
                                  audit=case["native_audit"], connects=0), "service replay")
        last = key
    first, middle, final = x["history"]
    need(first["capabilities"] == final["capabilities"] != middle["capabilities"]
         and first["assembled"] == final["assembled"], "rollback drift")
    print("2 eight-role releases, 3 selected runs, 21 service starts, 148 frame checks")


if __name__ == "__main__":
    audit()

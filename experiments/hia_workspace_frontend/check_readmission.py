"""Cross-check two separate MCP package admissions and the release identities."""
import json
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
H = runpy.run_path(str(HERE/"readmit.py"))
pin, read, require = (H[x] for x in ("pin", "read", "require"))
OBS = {"segments": "79e039aed722767a75b328063f101a9ab6938c0f01079812b2bb8e3e994a8e50",
       "records": "21f90b822b9037031d1815baa690dd8ac6179ddeaac2a470808ac67afe5b97ea"}
RELEASE = "ecb18d94a12699d733e6441a4a2238c9b27a1fc92ae0d59a270e52f376f9af98"


def audit():
    origin = read(ROOT/"docs/evidence/hia-native-f94386a/package.json", H["BASE"])
    records = read(HERE/"results.json", H["RECORDS"])
    frames = read(HERE.parent/"hia_workspace_writer/results.json", H["FRAMES"])
    service = read(HERE.parent/"hia_mcp_release/report.json", RELEASE)
    names = {Path(p).stem for p in origin["sources"]}
    require(names == set(records["rows"]) == set(frames["rows"]) and len(names) == 62, "roster")
    require(tuple(pin(HERE.parent/path) for path in ("hia_workspace_writer/package.py",
            "hia_word64_consumers/run_word64_consumer.py")) == H["PROFILES"]["records"], "current driver")
    observations = []
    for route, expected in OBS.items():
        log = read(HERE/(route+".json"), expected)
        require(log["profile"] == route and log["base"] == H["BASE"] and log["frames"] == H["FRAMES"]
                and log["records"] == (H["RECORDS"] if route == "records" else None)
                and log["script"] == pin(HERE/"readmit.py") and log["calls"] == [620, 1550, 35]
                and (log["driver"], log["consumer"]) == H["PROFILES"][route], route)
        require(set(log["rows"]) == names and all(len(row) == 2 and all(len(bytes.fromhex(x)) == 32
                for x in row) for row in log["rows"].values()), "observations")
        admitted = log["admission"]
        require(admitted["products"] == origin["admission"]["products"]
                and admitted["complete_native_call_count"] == 35
                and admitted["all_62_complete_sources_admitted"] is True
                and all(admitted[k] is False for k in ("target_services_executed",
                        "whole_product_native_complete", "full_cold_qualification_passed")), "scope")
        observations.append(log)
    first, second = observations
    require(first["build"] != second["build"] and first["admission"]["lineage_sha256"]
            != second["admission"]["lineage_sha256"] and all(first["rows"][n] != second["rows"][n]
            for n in names), "independent receipts")
    service_sha = origin["admission"]["products"]["service"]["sha256"]
    require(len(service["history"]) == 3 and len(service["members"]) == 2
            and all(x["hia-mcp-service"]["sha256"] == service_sha for x in service["members"].values())
            and service["worker_exercised"] is False and service["default_changed"] is False,
            "separate private activation")
    print("Verified two independent 62-source admissions, 2,205 calls each and three matching ELF identities.")


if __name__ == "__main__":
    audit()

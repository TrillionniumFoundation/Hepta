"""Audit the candidate compiler receipts and compute paired record timings."""
import argparse
from datetime import datetime
import json
from pathlib import Path
import runpy


HERE = Path(__file__).resolve().parent
Q = runpy.run_path(str(HERE / "qualification.py"))
R, require, digest = (Q[k] for k in ("R", "require", "digest"))
SERIES = "eeeb1b1844adcba41cb8cb0472aa7d6dd2f893867b1cb08819934d530da2c0dc"
VERIFY = "ceff5966dff6e75b038b4a659747167d75ce1a7bffd6790e30f9cc9f87528432"
BATCH = "504f68a13c80459b601d25f1fa9bd6265efe75cfebab485d690bb0feb8c53192"
LIMITED = {"agent_response_schema", "mcp_input_diagnostic", "mcp_sdk_request", "mcp_service_setup"}


def read(path, pin=None):
    d, sha = Q["load"](path)
    require(pin is None or sha == pin, "receipt " + path.name)
    return d


def qualification(report):
    c = report["cold"]
    normal, changed = c["generations"], c["modified_generations"]
    require(report["base"] == Q["BASE"] and report["tree"] == Q["TREE"] and report["patch"] == R["PATCH"]
            and report["changes"] == Q["CHANGES"] and report["verifier"] == digest((HERE / "qualification.py").read_bytes())
            and normal == [R["FLAT"]] * 3 and changed[0] != changed[1] == changed[2] and changed[2] != normal[2]
            and c["checks"] == 5157 and c["cold_checks"] == 11 and c["sources"] == 2101
            and c["selected"] == [x + "-" + k for x in ("original", "modified") for k in Q["CONTROLS"]]
            and 0 < c["elapsed_ns"] <= 180 * 10**9, "qualification")
    require(sum(report["counts"].values()) == 681 and len(report["counts"]) == 7
            and all(report["compared"][key]["pairs"] == 1206 for key in ("input", "output"))
            and all(report[tag]["tests"] == 26 and len(report[tag]["products"]) == 7
                    and report[tag]["pending"] == ["agent_schema", "agent_response_schema",
                                                    "agent_verify_response_schema"]
                    for tag in ("stock", "candidate")), "controller")


def owner_summary(data, q, previous):
    pairs = data["products"]
    require(len(pairs) == 62 and sum(r["roles"] for r in pairs) == 64 and data["catalog"] == previous["catalog"]
            and data["flat"] == R["FLAT"] and data["cli"] == R["CLI"] and data["stock"] == Q["STOCK"]
            and data["runner"] == digest((HERE / "owners_borrow.py").read_bytes()), "owner coverage")
    for curr, old in zip(pairs, previous["products"], strict=True):
        require(curr["name"] == old["name"] and curr["source"] == old["source_sha256"]
                and curr["stock"] == old["stock"] and curr["candidate"]["admitted"] == old["full"]["admitted"],
                "owner binding")
    require({r["name"] for r in pairs if not r["candidate"]["admitted"]} == LIMITED, "refusals")
    catalog, = [r for r in pairs if r["name"] == "mcp_catalog_wire"]
    for key in ("stock", "candidate"):
        require(q[key]["products"]["mcp-catalog"]["flat"] == catalog[key]["flat_sha256"], "controller product")
    return {key: {k: sum(v[key][k] for v in rows if v[key]["admitted"]) for k in ("flat_bytes", "object_bytes")}
            for key, rows in (("stock", pairs), ("full", previous["products"]), ("candidate", pairs))}


def bindings(report, reference):
    require(report["schema"] == "hia.records.borrow.v1" and report["candidate"] == R["SOURCE"]
            and report["patch"] == R["PATCH"] == digest((HERE / "borrow.patch").read_bytes())
            and report["record_sha256"] == digest((HERE / "measure_borrow.py").read_bytes())
            and report["flat_image"] == R["FLAT"] and report["swap_per_compiler"] == {"accepted": 4, "refused": 1},
            "record controls")
    for k in ("source", "tree", "files", "runner_sha256", "bulk_runner_sha256", "bulk", "batch", "seed",
              "author", "full_source", "flags", "controls", "reference", "inventory", "generations"):
        require(report[k] == reference[k], "comparison " + k)
    first, second, third = report["new_generations"]
    require(first != second == third and third["sha256"] == R["CLI"] and third["static_exec"], "CLI fixed point")
    expected = dict(reference["binaries"], borrow_batch=dict(bytes=29398, static_exec=True, sha256=BATCH),
                    borrow_bulk=dict(bytes=76031, static_exec=True, sha256=R["BULK_IMAGE"]))
    for k, v in expected.items():
        if k not in ("rust", "cpp"):
            require(report["binaries"][k] == v, "HIA product")
    require(set(report["binaries"]) == set(expected)
            and all(v["static_exec"] is True for v in report["binaries"].values()), "static products")
    a, b, c, d = report["blocks"]
    require(a["logical_cpus"] == d["logical_cpus"] and b["logical_cpus"] == c["logical_cpus"]
            and len(b["logical_cpus"]) == len(set(report["siblings"])) == 2
            and set(b["logical_cpus"]) < set(a["logical_cpus"]), "CPU selection")
    last = None
    for i, item in enumerate(report["blocks"]):
        start, finish = (datetime.fromisoformat(item[k]) for k in ("start", "finish"))
        require(i == item["block"] and start < finish and (last is None or last <= start), "trial order")
        last = finish


def analyze(folder, full):
    b = R["base"](full)
    b["pinned"](full / "analyze.py", "890be377d1df5868067d1d0b4eb28a09df6a2ae13e28aeb6c53943a40c5546f3")
    a = runpy.run_path(str(full / "analyze.py"))
    reference = read(full / "bulk/report.json", "a4e9f27b71893c0a2fa93e6b141ac90590e72338c443eef9ac2209d5f5663916")
    a["verify"](reference, True)
    report = read(folder / "report.json", SERIES if folder.resolve() == HERE else None)
    bindings(report, reference)
    runner = {"TOOLS": R["TOOLS"], "schedule": lambda i: R["schedule"](b, i)}
    blocks = [a["rows"](folder, block, runner) for block in report["blocks"]]

    def summary(data):
        result = a["aggregate"](data, "borrow_bulk")
        result["paired"]["borrow_batch/full"] = a["aggregate"](data, "borrow_batch")["paired"]["borrow_batch/full"]
        return result

    return dict(blocks=[summary(d) for d in blocks], unrestricted=summary(blocks[0] + blocks[3]),
                bound=summary(blocks[1] + blocks[2]), pooled=summary(sum(blocks, [])))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--full", type=Path, default=HERE.parent / "hia_records_full")
    p.add_argument("--prior", type=Path, default=HERE.parent / "hia_partition_qualify")
    p.add_argument("--records", type=Path, default=HERE)
    args = p.parse_args()
    result = analyze(args.records, args.full)
    q = read(HERE / "qualification.json", VERIFY)
    qualification(q)
    previous = read(args.prior / "owners.json", "2d2b989a5b9065d30d013bb261a15ca616ed40d7d0f5a78adda0870f4c3cab6e")
    result["owner_bytes"] = owner_summary(read(HERE / "owners.json"), q, previous)
    print(json.dumps(result, indent=2, sort_keys=True))

"""Check private receipts and reproduce the public summary for the isolated full backend."""
import argparse
from collections import Counter
import json
from pathlib import Path
import runpy


HERE = Path(__file__).resolve().parent
OWNERS = runpy.run_path(str(HERE / "owners.py"))
FAMILY = OWNERS["FAMILY"]
require, digest, pinned = (FAMILY[k] for k in ("require", "digest", "pinned"))
PREIMAGES = {
    "tools/generate_hia_selfhost.py": "5563993d758e72f4b648580320819e5d4a76cbbe3b0b5724c62ca3f93092dc13",
    "tools/hia_selfhost_word_memory.py": "6fc849ae6f071903ce7fbce2ccf19f63e8e90591beaeb9871359616cd2303d1a",
    "examples/hia_bootstrap/selfhost.hepta": "e8b359027bb68e25e094fdc2a5a27556474d7d1f4fd883bdbf8571b8bf2e3fd6",
    "docs/HIA_SELFHOST_CORE_SUPPORT.json": "2013ad187801b71dfcc5d22b31d8b2b2453fd322ea8ac9b9fd32f8d06d3fffe4",
}
PATCH_SHA = "e7d9c77acbf78597a712dd5592a7d5e4ad1ad147af29760c3a9ee1d3c663ac29"
HELD = {"modified-alpha-R1", "modified-alpha-R2", "modified-alpha-executable-fixed-point",
        "modified-module-R1", "modified-module-R2", "modified-cli-output-capacity-reference",
        "modified-cli-output-overflow"}
LIMITED = {"agent_response_schema", "mcp_input_diagnostic", "mcp_sdk_request", "mcp_service_setup"}


def load(path):
    raw = path.read_bytes()
    return json.loads(raw), digest(raw)


def precheck(old, owners):
    pinned(HERE / "full.patch", PATCH_SHA)
    require(old["script_sha256"] == digest((HERE / "families.py").read_bytes())
            and old["status"] == "HOLD" and old["checks"] == 5076 and old["failed"] == 7
            and len(old["families"]) == 38 and set(k for row in old["families"] for k in row["failed"]) == HELD,
            "compact control")
    require(owners["script_sha256"] == digest((HERE / "owners.py").read_bytes())
            and owners["status"] == "PASS" and owners["planner_image"] == OWNERS["PROGRAM"]
            and owners["full"] == OWNERS["CANDIDATE"] and owners["stock"] == OWNERS["STOCK"]
            and owners["workspaces"] == 62 and owners["modules"] == 248, "owner inventory")
    rows = owners["products"]
    require(len(rows) == len({row["name"] for row in rows}) == 62
            and sum(row["roles"] for row in rows) == 64, "owner role count")
    for name in ("stock", "full"):
        require({row["name"] for row in rows if not row[name]["admitted"]} == LIMITED, "direct refusals")
    admitted = [r for r in rows if r["name"] not in LIMITED]
    require(len(admitted) == 58 and len(owners["catalog"]) == 8, "owner products")
    return {name: {kind: sum(row[name][kind] for row in admitted) for kind in ("flat_bytes", "object_bytes")}
            for name in ("stock", "full")}


def check_chain(work, source="latest", pins=PREIMAGES, count=2089, name="full-cold"):
    cold, cold_sha = load(work / (name + ".json"))
    require(cold["status"] == "COLD_SELFHOST_REPLAY_PASS" and cold["returncode"] == 0
            and len(cold["checks"]) == 11 and all(v is True for v in cold["checks"].values())
            and cold["qualification_wall_limit_seconds"] == 180
            and 0 < int(cold["wall_elapsed_ns"]) <= 180 * 10**9, "cold")
    manifest = cold["source_manifest"]
    require(len(manifest) == count and all(manifest[k] == v for k, v in pins.items()), "authoring pins")
    for path, sha in manifest.items():
        pinned(work / source / path, sha)
    expected = cold["generation_sha256"]
    changed = cold["modified_generation_sha256"]
    require(expected == [OWNERS["CANDIDATE"]] * 3 and changed[0] != changed[1] == changed[2]
            and changed[2] != expected[-1], "fixed points")
    evidence = []
    for label, path in (("direct", work / "full-chain.json"),
                        ("export", work / (name + ".cold") / "qualification.json")):
        r, sha = load(path)
        if label == "export":
            require(sha == cold["nested_report_sha256"] and r["checkout"]["kind"] == "source_export", "nested")
        require(r["status"] == "SELF_HOSTED_FIXED_CORE_PASS" and r["source_manifest"] == manifest
                and len(r["checks"]) == 5157 and all(v is True for v in r["checks"].values())
                and HELD.issubset(r["checks"]), "qualification " + label)
        for field, pins in (("generations", expected), ("modified_generations", changed)):
            require([row["produced_sha256"] for row in r[field]] == pins and
                    all(not row["forbidden_compiler_modules_loaded"] and row["source_unchanged"] is True
                        for row in r[field]), "generations")
        evidence.append(dict(kind=label, report_sha256=sha, checks=len(r["checks"]), elapsed_ns=r["elapsed_ns"]))
    return dict(cold_sha256=cold_sha, cold_elapsed_ns=cold["wall_elapsed_ns"], qualification=evidence,
                generation_sha256=expected, modified_generation_sha256=changed, checked_source_files=len(manifest))


def read_stdio(folder, key, catalog):
    r, sha = load(folder / "REPORT.json")
    require(r["complete"] is True and r["whole_controller_qualified"] is False
            and r["native_calls"] == len(r["calls"]) == 681 and r["uri_private_buffer_native_calls"] == 525
            and r["tests"] == 26 and all(not r[k] for k in ("skipped", "errors", "failures",
                                                             "expected_failures", "unexpected_successes")),
            "controller status")
    require([x["produced_sha256"] for x in r["compiler_generations"][1:]] ==
            [OWNERS["CANDIDATE" if key == "full" else "STOCK"]] * 2, "controller compiler")
    require(r["products"]["mcp-catalog"]["flat_image_pin"]["sha256"] == catalog[key]["flat_sha256"], "catalog pin")
    rows = []
    for row in r["calls"]:
        for field in ("input", "output"):
            data = pinned(folder / "cases" / (row["case"] + "." + field + ".bin"), row[field]["sha256"])
            require(len(data) == row[field]["bytes"], "stdio size")
        rows.append({k: v for k, v in row.items() if k != "seconds"})
    roles = {name: dict(command_sha256=v["sha256"], flat_sha256=v["flat_image_pin"]["sha256"])
             for name, v in r["products"].items()}
    require(len(roles) == 7, "controller filters")
    return rows, dict(tests=r["tests"], products=roles, sha256=sha, pending_schemas=r["pending_complete_schema_filters"])


def compare_stdio(work, owners):
    original_catalog = next(r for r in owners["products"] if r["name"] == "mcp_catalog_wire")
    stock = work / "stdio-stock"
    full = work / "stdio-full"
    a, left = read_stdio(stock, "stock", original_catalog)
    b, right = read_stdio(full, "full", original_catalog)
    require(a == b and len({row["case"] for row in a}) == len(a), "controller comparison")
    def files(folder):
        return {str(p.relative_to(folder)): p for p in folder.rglob("*.bin") if p.is_file()}

    paths = [files(k / "cases") for k in (stock, full)]
    require(paths[0].keys() == paths[1].keys(), "stdio inventory")
    results = {}
    for kind in ("input", "output"):
        checks = []
        for name in sorted(paths[0]):
            if name.endswith("." + kind + ".bin"):
                data = paths[0][name].read_bytes()
                require(data == paths[1][name].read_bytes(), "changed " + name)
                checks.append((name, digest(data)))
        require(len(checks) == 1206, "stdio cases")
        results[kind] = dict(pairs=len(checks), inventory_sha256=digest(json.dumps(checks).encode()))
    registered_hash = owners["catalog"][0]["input_sha256"]
    registered, = [r for r in a if r["role"] == "mcp-catalog" and r["input"]["sha256"] == registered_hash]
    require(registered["status"] == 155883 and registered["exit_code"] == 0
            and registered["output"]["bytes"] == 8 + registered["status"]
            and owners["catalog"][0]["core_u32"] == 0xfffffffd, "catalog profile boundary")
    return dict(stdio={"stock": left, "full": right}, compared=results, packed_catalog=registered,
                counts=Counter(r["role"] for r in a))


def review(work):
    old, old_sha = load(work / "family-1/families.json")
    owners, owners_sha = load(work / "tasks-2/owners.json")
    totals = precheck(old, owners)
    return dict(schema="hia.partition.backend-validation.v1", base=FAMILY["COMMIT"], tree=FAMILY["TREE"],
                patch_sha256=PATCH_SHA, sources=PREIMAGES, full=check_chain(work), compact_hold_sha256=old_sha,
                owners_sha256=owners_sha, bytes=totals, **compare_stdio(work, owners))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path)
    args = parser.parse_args()
    if args.work:
        print(json.dumps(review(args.work), sort_keys=True, indent=2))
        return
    summary, _ = load(HERE / "verification.json")
    old, old_sha = load(HERE / "families.json")
    owners, owners_sha = load(HERE / "owners.json")
    require(summary["compact_hold_sha256"] == old_sha and summary["owners_sha256"] == owners_sha
            and summary["patch_sha256"] == PATCH_SHA and summary["sources"] == PREIMAGES
            and summary["bytes"] == precheck(old, owners), "receipt bindings")
    require(sum(summary["counts"].values()) == 681 and len(summary["counts"]) == 7
            and all(r["pairs"] == 1206 for r in summary["compared"].values())
            and all(r["tests"] == 26 for r in summary["stdio"].values()), "stdio counters")
    require([r["checks"] for r in summary["full"]["qualification"]] == [5157, 5157]
            and summary["full"]["generation_sha256"] == [OWNERS["CANDIDATE"]] * 3, "fixed Core")
    print("Verified the compact HOLD, both full qualifications, 62 workspaces and seven controller filters.")


if __name__ == "__main__":
    main()

"""Recheck evidence identity, inventory, decisions and explicit scope boundaries."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
REPLAY = HERE.parent / "hia_replay_v2"
PIN = "8fe14b8a3b27d7c304fea0ba8533b61c44a50f12"
RUNTIME = "09a1ec15001c5caf8fa30eefa3f2f305df301736"
SOURCES = {"runtime4": "91fcc461eacb78ee3fb7e5ca42b770186d962ed9",
           "runtime6": "8ebc0db8fc1f89b524b6f070c88f0a3582bbd04e",
           "runtime7": PIN}
OBJECTS = {"word": (7496, "6af2c2c76e9db504a7545068e84e25592cd984ecfae55b0e587cd79c00503b99"),
           "complete": (632144, "ea25798de3ca510197e146dc7a6ab857a4f51fdf9078c6c36fe0cfb34c75eff0")}


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def check_runtime(row, head, catalog):
    require(row["status"] == "PASS" and row["hepta"] == head and row["runtime"] == RUNTIME
            and row["environment_profile"] == "private-local-ssh-v1"
            and row["reducer_sha256"] == digest(HERE / "runtime_summary.py")
            and row["catalog_sha256"] == catalog and row["session_exit_codes"] == [0, 0, 0]
            and row["final_tracked_successes"] == 32 and row["cleanup_errors"] == 0
            and row["calls"] == sum(row["by_tool"].values()) == 155 and len(row["by_tool"]) == 11
            and len(row["checks"]) == 30 and all(x is True for x in row["checks"].values()), "runtime")
    require(row["scope"]["object_only"] and not row["scope"]["production_deployed"]
            and row["scope"]["generated_object_invocations"] == 0, "scope")
    require(set(row["subjects"]) == {"complete", "word", "word-fresh-refusals"}, "subjects")
    for name, subject in row["subjects"].items():
        require(subject["actual_file_matches_receipt"] and subject["backend"] == "hia-selfhost"
                and subject["generated_object_invocations"] == 0
                and (subject["object_bytes"], subject["object_sha256"]) ==
                OBJECTS["complete" if name == "complete" else "word"], name)
        if name in OBJECTS:
            for stage in ("controller_restart", "fresh_worker"):
                require(subject[stage] == dict(exact_response_equal=True, exact_worker_receipt_equal=True,
                        new_codegen_claimed=False, same_owner=stage == "controller_restart"), stage)


def check(folder, *, published):
    def read(name, driver=None, key="driver"):
        value = json.loads((folder / (name + ".json")).read_bytes())
        if driver:
            require(digest(HERE / (driver + ".py")) == value[key], "observer " + name)
        return value

    inventory = read("inventory", "inventory")
    rows = inventory["rows"]
    require(inventory["commit"] == PIN and len(rows) == len({r["path"] for r in rows}) == 395
            and inventory["without_host_semantic_lowering"] == 390
            and Counter(r["route"] for r in rows) == inventory["counts"] ==
            {"ordinary": 353, "large-raw": 6, "new-bootstrap": 1, "new-direct": 3, "wide-raw": 1,
             "primitive-json": 18, "primitive-assembly": 6, "host-nominal": 5, "borrowed": 2},
            "inventory")
    for name, h in inventory["references"].items():
        require(Path(name).name == name, "filename")
        parent = REPLAY / "evidence" if name == "replay394.json" else folder
        require(digest(parent / name) == h, "reference " + name)
    read("entries", "../hia_replay_v2/entries")
    read("selector_bundle", "nominal_build")
    lower = read("lowering", "nominal_run")
    trial = read("widecheck", "../hia_replay_v2/compare_five")
    require(lower["host_object_bridge"] and not lower["standalone_raw_nominal_entry"]
            and (trial["normal"], trial["trap"]) == (455, 51)
            and not trial["whole_machine_proof"], "bounded oracle")
    large = read("large")
    modules = read("modules", "module_summary")
    direct = read("direct", "assemble")
    require(modules["commit"] == direct["hepta"] == PIN and modules["cold_check_count"] == 5173
            and modules["manifest_members"] == 2121 and large["reproduces_executable"]
            and large["reproduces_flat"] and large["private_stack_metered"]
            and large["cold"] == direct["cold"] == modules["cold"] == inventory["cold"]
            and large["compiler"] == modules["compiler"] == direct["seed"] == inventory["compiler"]
            and large["images"]["G2"] == large["images"]["G3"] == large["images"]["G4"] == direct["flat"]
            and large["executable"]["sha256"] == direct["exe"]
            and digest(folder / "large.json") == direct["large"], "cold and direct")
    require(len(direct["roles"]) == 64 and len(direct["inputs"]) == 62 and direct["partitioned_sources"] == 0
            and not direct["python_semantic_lowering_used"] and direct["physical_calls"] == 35
            and not direct["original_g3_admission_inherited"] and not direct["production_activated"],
            "direct scope")
    require({k["path"] for k in modules["rows"]} == {k["path"] for k in rows if k["route"] == "large-raw"}
            and {k["path"] for k in rows if "direct_package" in k} == set(direct["inputs"]), "coverage")
    for name, count in (("bridge", 4), ("audit", 27), ("service", 4)):
        product = direct["products"][name]
        cases = product["cases"]
        require(product["prefix_and_all_bodies_agree"] and len(cases) == count
                and cases[0]["code"] == cases[0]["bytes"] == product["bytes"]
                and all(c["code"] == 4294967295 and c["bytes"] == 0 for c in cases[1:]), name)

    a = read("controller", "controller", "driver_sha256")
    b = read("modular-controller", "controller_check", "driver_sha256")
    require(a["hepta"] == b["hepta"] == PIN and a["records_sha256"] == b["records_sha256"]
            and a["large_manifest_sha256"] == direct["large"] and a["tests"] == b["tests"]
            and a["tools"] == b["tools"] and len(a["tools"]) == 12, "controller comparison")
    for item in (a, b):
        require(item["schema_calls"] == 192 and item["accepted"] == item["rejected"] == 96
                and not item["system_installed"] and not item["whole_controller_qualified"]
                and len(item["images"]) == 19, "controller cases")
    require(set(a["images"]) == set(b["images"]) and
            {k for k in a["images"] if a["images"][k] != b["images"][k]} ==
            {"hia-agent-mcp-input-schema", "hia-agent-mcp-response-schema",
             "hia-agent-mcp-proof-schema"}, "only three schema binaries differ")

    discovery = read("discovery", "discover", "driver_sha256")
    cases = discovery["cases"]
    require(discovery["hepta"] == discovery["controller_source"] == PIN and discovery["same_revision"]
            and discovery["assembly_sha256"] == digest(folder / "direct.json")
            and discovery["controller_fixture_sha256"] == digest(folder / "controller.json")
            and discovery["service_sha256"] == direct["products"]["service"]["sha256"]
            and discovery["catalog_sha256"] == a["images"]["HIA_AGENT_NATIVE_TOOL_CATALOG.json"]
            and not discovery["ssh_exercised"] and discovery["valid_hia_tool_calls"] == 0
            and discovery["jobs_dispatched"] == 0 and discovery["hia_refusal_calls"] == 12
            and discovery["local_tool_calls"] == 6 and not discovery["production_activated"], "discovery")
    require([r["exit"] for r in cases] == [65, 0, 0, 0] and not any(r["external_connections"] for r in cases)
            and cases[1]["stdout_sha256"] == cases[2]["stdout_sha256"]
            and cases[1]["matching_hia_schemas"] == 12 and len(cases[3]["refusals"]) == 12, "restart")
    if published:
        mixed = read("mixed-discovery", "discover", "driver_sha256")
        require(not mixed["same_revision"] and mixed["controller_source"] == SOURCES["runtime6"]
                and mixed["assembly_sha256"] == discovery["assembly_sha256"], "mixed revision control")
        prior = []
        for name, head in SOURCES.items():
            trial = read(name)
            check_runtime(trial, head, discovery["catalog_sha256"])
            prior.append(trial)
        require(len({x["runtime_binary_sha256"] for x in prior}) == 1
                and len({x["raw_report_sha256"] for x in prior}) == 3, "independent runs")
    print("395 inputs, 390 without host semantic lowering, 62 package inputs, 192 schema controls")
    if published:
        print("3 Rust Runtime runs with 155 tool calls each, 0 generated-object invocations")


if __name__ == "__main__":
    supplied = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE / "evidence"
    check(supplied, published=len(sys.argv) == 1)

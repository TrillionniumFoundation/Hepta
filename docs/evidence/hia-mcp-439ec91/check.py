"""Check the published 439ec91 evidence. No Worker is launched by this check."""
import argparse
from hashlib import sha256
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
HEPTA = "439ec91e217a13deec50d91043088c2dd1ffaeb1"
RUNTIME = "ea03612e3814a02c0121e68dab66cd26e2eca0d1"
DIGESTS = {
    "contracts": "3167891e47890b69c8abd51227888bb8c48279675f97ed163bea3cf1e97259ef",
    "controls": "cfbe86e48d538dd3c7e4a4bde6af3bcee77de2a1c37b435b858a22ebc2454ce9",
    "first": "fbe6e4fc44fef024649276b7513e8d203f8a0606d9eec4d3742aaf80f472e1ff",
    "inventory": "1e29d30f7ab72a882704099bfe2e5f3df5028abee04dbfa12afe810a234b2ecb",
    "journal": "ef2ff1dd0ea9baed60b17e0ceaaa3caf290d90e6e70a22c879061442c4e388a7",
    "matrix": "80ef1c455ee5bc6bcf650f1be5b14fc3c2e59f0c0230892cc54dfd0871d87487",
    "mutations": "ba3df4b9548347985cd741c501d52f2506b91a56e98a1ec8982e8b457210de09",
    "registered": "51c8ffa2ed954838f17cd50149eaba52c1ee7445bcf9a2b8a4a55cf5d2da71b9"
}


def require(ok, label):
    if not ok:
        raise ValueError(label)


def read(name):
    raw = (HERE / (name + ".json")).read_bytes()
    require(sha256(raw).hexdigest() == DIGESTS[name], name)
    return json.loads(raw)


def check_sources(source, controls):
    m0 = controls["m0"]
    files = {
        "hepta/hia_module_compiler_v9_producer.py": m0["production_policy"],
        "examples/hia_bootstrap/selfhost.hepta": m0["source_sha256"],
    }
    for owner in m0["owners"].values():
        files[owner["source"]] = owner["sha256"]
    require(len(files) == 6, "expected six production files")
    files["hepta/hia_agent_store.py"] = "3b009fff3c6dda6884ced18ad7fb090dd664d01d909ecb73e693749077c55d83"
    for filename, expected in files.items():
        require(sha256((source / filename).read_bytes()).hexdigest() == expected, filename)


def verify(source=None):
    matrix, controls, mutations = map(read, ("matrix", "controls", "mutations"))
    require(controls["matrix_sha256"] == mutations["matrix_sha256"] == DIGESTS["matrix"], "matrix binding")
    require(all(matrix[k] == controls[k] for k in
                ("sources", "runtime_binary_sha256", "chain_sha256", "cold_report_sha256"))
            and matrix["sources"]["hepta"]["commit"] == controls["m0"]["head"] == HEPTA
            and matrix["sources"]["hepta"]["tree"] == controls["m0"]["tree"] == "09fcacc9a08b6f51678bfe22a67bcd1b526547ab"
            and matrix["sources"]["runtime"]["commit"] == RUNTIME
            and matrix["sources"]["runtime"]["tree"] == "c0bfe32124a30e38a9cbb4c72066a2f0774e5f41"
            and matrix["runtime_binary_sha256"] == "93e3a2b93181f7ecfbb97867c9b47abeca1bbce42bd510198e44e829a5a2bd95"
            and matrix["cold_report_sha256"] == "b61a46c86095060c5404d3dd935dcafe66a5731337a7bfc98ff83ff05143b762"
            and matrix["environment_profile"] == "private-local-ssh-v1", "source pair")
    require(controls["chain_steps"] == 14 and controls["cold_report_sha256"] == controls["m0"]["cold_report_sha256"]
            and 0 < int(controls["cold_elapsed_ns"]) <= 180_000_000_000
            and controls["m0"]["native_calls"] == 38
            and set(controls["m0"]["owners"]) == {"graph", "frontend", "object", "linker"}
            and controls["generations"]["completed_native_calls"] == 175
            and controls["generations"]["completed_transitions"] == 3, "cold and generations")
    modules = matrix["modules"]
    require({k: row["worker_processes"] for k, row in modules.items()}
            == {"m0": 49, "m0core": 51, "m3": 49, "core": 51, "json": 73}, "module selections")
    for name, calls in (("m3", 16), ("core", 1), ("json", 2)):
        item = controls["installations"][name]
        require(item["native_calls"] == calls and item["installation_sha256"] == modules[name]["installation_report_sha256"]
                and item["interruption_sha256"] != item["installation_sha256"], name)
    observations = controls["observations"]
    profiles = [matrix[k] for k in ("default", "execution", "typed", "arm64")]
    require([row["checks"] for row in profiles] == [16, 44, 18, 90]
            and sum(row["calls"] for row in modules.values()) == observations["module_calls"] == 585
            and sum(row["fresh_jobs"] + row["original_jobs"] for row in modules.values())
            == observations["unique_terminal_jobs"] == 512, "module observations")
    profiles.extend(modules.values())
    require(sum(row["transport_sessions"] for row in profiles) == observations["ssh_sessions"] == 56
            and sum(row["checks"] for row in profiles) == observations["checks"] == 287
            and len({row["report_sha256"] for row in profiles}) == 9
            and len({row["cleanup_sha256"] for row in profiles}) == 9, "SSH reports")
    first = read("first")
    held = first["first_attempt"]
    prior = held["excluded_positive_reports"]
    require(first["sources"] == matrix["sources"]
            and held["status"] == "incomplete" and held["quota_errno"] == 122
            and held["empty_receipts"] == ["chain", "core-worker", "json-worker"]
            and held["worker_exitcodes"] == {"core":120, "json":120}
            and int(held["elapsed_ns"]) == 75_397_214_378
            and held["cold_sha256"] != matrix["cold_report_sha256"]
            and held["fixed_point"] == controls["cold_fixed_point_sha256"], "first cold replay")
    require(set(prior) == {"default","extended","arm64","typed"}
            and sum(r["checks"] for r in prior.values()) == 168
            and sum(r["sessions"] for r in prior.values()) == 41, "separate first profiles")
    for key in ("report_sha256","cleanup_sha256"):
        require(len({r[key] for r in profiles + list(prior.values())}) == 13,"distinct attempts")
    preflight = first["preflight"]
    require(preflight["report_sha256"]=="972f1a0eeb2ee65d477c2fa65c5751429f085932df7dbc5f1d616dcafe80cfe0"
            and preflight["tests"]==24 and preflight["skipped"]==0
            and preflight["production_qualification"] is False, "local role controls")
    service = read("registered")
    policy = service["policy"]["profiles"]
    require(service["schema"] == "hia.worker.registered-readback.v1"
            and service["describe"] == ["manifest","language","backend"]
            and service["same_registered_host"] is True and service["service_revision_verified"] is False
            and service["module_lifecycle_qualified"] is False
            and policy["native_helpers"] is True and all(policy[k] is False for k in
                ("selfhost_compiler","selfhost_delivery","selfhost_execution")), "registration")
    manifest = service["manifest"]
    require(manifest["owner"]=="hosted-python" and manifest["producer"] is None
            and manifest["compiler"]["id"]=="hia-compiler-v1"
            and all(manifest[k] is False for k in ("whole_worker_self_hosted","execution_authority_granted",
                   "discovery_executed_target","whole_native_delivery_qualified")),"service selection")
    require(service["language"]["id"]=="hepta.hia.program.v8" and service["language"]["instructions"]==50
            and service["backend"]["id"]=="hia-backend-v1" and service["backend"]["opcodes"]==54
            and service["backend"]["self_hosted"] is False and len(set(service["catalog"]["tools"]))==12,
            "service catalogs")
    for name,size,pages in (("manifest",17930,1),("catalog",451950,8),("language",13977,1),("backend",2637,1)):
        receipt=service[name]
        require(receipt["bytes"]==size and receipt["pages"]==pages and
                len(bytes.fromhex(receipt["sha256"]))==32, "readback")
    supplemental=read("contracts")
    require(supplemental["schema"]=="hia.mcp.contract-consumer.v1" and
            supplemental["hepta"]==HEPTA and supplemental["tree"]==matrix["sources"]["hepta"]["tree"]
            and supplemental["catalog_sha256"]==service["catalog"]["sha256"]
            and supplemental["manifest_sha256"]==manifest["sha256"]
            and supplemental["source_sha256"]==sha256((HERE/"contracts.py").read_bytes()).hexdigest(),
            "contract checks")
    require(supplemental["example"]=="hepta.hia.program.v6" and supplemental["assembly_round_trip"] is True
            and supplemental["undefined_reference_refused"] is True and supplemental["invalid_plans_rejected"]==2
            and len(supplemental["plan_versions"])==5 and supplemental["diagnostic_codes"]==12
            and supplemental["remote_program_submitted"] is False and supplemental["target_executed"] is False,
            "local consumer")
    observed=supplemental["artifacts"]
    require(set(observed)=={"compiler","target","lowering","diagnostics","plans","examples"}
            and observed["compiler"]["sha256"]==manifest["compiler"]["sha256"]
            and sum(r["bytes"] for r in observed.values())==11253 and all(r["pages"]==1 for r in observed.values()),
            "registered contracts")
    inventory=read("inventory")
    require(inventory["schema"]=="hia.mcp.registered-inventory.v1" and
            inventory["code"]==sha256((HERE/"inventory.py").read_bytes()).hexdigest()
            and inventory["capture"]=="360e041de891d9d40cda35683767e43032cfe26eb891ca07313c67bef5c77a57"
            and inventory["hepta"]==HEPTA and inventory["tree"]==matrix["sources"]["hepta"]["tree"]
            and inventory["selected"]==40 and inventory["compared"]==41 and inventory["exact"]==29
            and inventory["fresh_local_states"]==2 and all(inventory[k] is False for k in
                ("remote_program_submitted","target_executed","controller_source_join","service_revision_verified")),
            "registered readback")
    items=inventory["details"]
    require(len(items)==42 and sum(v["bytes"] for v in items.values())==inventory["total_bytes"]==1268475
            and sum(v["pages"] for v in items.values())==inventory["total_pages"]==55
            and all(v["pages"]==len(v["page_sha256"])>=1 for v in items.values()),"registered page counts")
    for key in ("manifest","catalog","language","backend"):
        row=items["tool_catalog" if key=="catalog" else key]
        require((row["bytes"],row["sha256"])==(service[key]["bytes"],service[key]["sha256"]),key)
    for key,receipt in observed.items():
        row=items["plan" if key=="plans" else key]
        require((row["bytes"],row["sha256"])==(receipt["bytes"],receipt["sha256"]),key)
    volatile=inventory["local_variation"]
    require(set(volatile)=={"verification_examples","scalar_call_validation"} and
            set(volatile)=={k for k,v in items.items() if k!="manifest" and v["local_sha256"] is None}
            and set(inventory["differences"])=={k for k,v in items.items()
                if k!="manifest" and v["local_sha256"]!=v["sha256"]} and len(inventory["differences"])==12,
            "local comparison")
    journal=read("journal")
    require(journal["schema"]=="hia.mcp.journal-replay.v1" and
            journal["source_sha256"]==sha256((HERE/"journal.py").read_bytes()).hexdigest(),"journal source")
    table={"default":matrix["default"],"extended":matrix["execution"],"typed":matrix["typed"],
           "arm64":matrix["arm64"],**{k+"-mcp":v for k,v in modules.items()}}
    require(set(journal["reports"])==set(table),"journal profile coverage")
    for name,r in journal["reports"].items():
        require(r["report_sha256"]==table[name]["report_sha256"] and r["report_calls"]==table[name]["calls"]
                and r["mutations_refused"]==5 and r["rows"]==2*sum(r["pairs"].values())
                and r["pairs"]["tool"]>=r["report_calls"] and r["peak_pending"]>=1
                and (not name.endswith("-mcp") or r["pairs"]["tool"]==r["report_calls"]),"journal correspondence")
    totals={k:sum(r["pairs"].get(k,0) for r in journal["reports"].values()) for k in
            ("tool","consumer","owner","native_slot_conflict")}
    require(totals==journal["totals"] and sum(totals.values())==journal["pairs"],"journal summary")
    require(int(controls["cold_elapsed_ns"]) == 129_760_504_089
            and controls["worker_sha256"]=="b23b47994c2eb6ffa31dc50dcc177db6f6122ecdf32b7d44e1d51009d5c1f530"
            and controls["chain_sha256"]=="3bbd2ddde4d9e0270b2a2174489cee7752078ce6ae86fdcbd3d10721de1d1ce5", "worker and chain digests")
    require(mutations["original_replays_verified"] == len(mutations["changes_rejected"]) == 9
            and set(mutations["changes_rejected"].values()) == {7}, "mutation controls")
    if source is not None:
        check_sources(source, controls)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="Also check seven source files from the measured Hepta revision")
    args = parser.parse_args()
    verify(args.source)
    print("Verified 14 steps, 287 checks, 512 module jobs and 108 mutation refusals.")

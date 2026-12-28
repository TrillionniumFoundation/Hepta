"""Join two SSH qualifications to byte-level proofs on the original compiler artifacts."""
from hashlib import sha256
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
SSH = HERE.parents[1]/"docs/evidence/hia-mcp-e61e613/compiler"


def digest(data):
    return sha256(data).hexdigest()


def check(ok, why):
    if not ok:
        raise ValueError(why)


def verify(reports, ssh):
    previous = json.loads((HERE.parent/"hia_compiler_ssh_proof/reports.json").read_bytes())
    proof = reports["first"]
    check(proof["head"] == "78d890106a7561b9e05050144b2415d98880ac5e" and proof["tree"] == "e0c4cf8c54368bfceabc8528cea16d66c1ca0328", "source revision")
    check(proof["encoding"]["identity"] == previous["first"]["encoding"]["identity"], "encoder")
    expected = ["f15","f26","f35","f36","f37","f38","f39","f44","f55","f91"]
    check(list(proof["entries"]) == expected and
          proof["entries"]["f55"]["source_closure"] == ["f55","f37","f36"] and
          proof["entries"]["f91"]["source_closure"] == ["f91","f37","f35","f39","f38"], "closure")
    inventory = proof["inventory"]
    check(sum(inventory["call_sites_targeting_selection_by_function"].values()) == 801 and
          sum(inventory["f0_direct_calls_targeting_selection"].values()) == 26 and
          not inventory["caller_contracts_established_at_those_sites"], "caller obligations")
    check(len(inventory["functions_with_cfg_cycles"]) == 46 and
          inventory["selected_unique_source_operations"] == 175 and
          inventory["recursive_function_components"] == [["f45"]], "scope")
    for selector in ("cross", "local"):
        original = previous[selector]
        worker = json.loads((ssh/(selector+"_worker.json")).read_bytes())
        ctl = json.loads((ssh/(selector+"_controller.json")).read_bytes())
        check(worker["commit"] == "e61e6136b1751c7b596dfb9021fe8b3c0c75f43e" and
              worker["qualification_sha256"] == ctl["qualification_sha256"] == original["original_report_sha256"]
              and worker["worker_calls"] == original["worker_requests"] == 29 and worker["terminal_jobs"] == 28,
              "SSH origin")
        check(not original["execution_authority_transferred"] and
              original["status"] == "PASS_SCOPED_NONPRODUCTION_LIFECYCLE" and
              original["original_refinement"] == worker["claims"]["lowering_refinement"] == "unsupported",
              "earlier result")
        check(original["image_bytes"] == 719784 and original["object_bytes"] == 753968 and
              original["original_image_sha256"] == worker["compiler_native_sha256"] == proof["final_image_sha256"]
              and original["original_object_sha256"] == proof["object_sha256"] and
              original["source_sha256"] == worker["compiler_source_sha256"] == proof["source_sha256"]
              and original["core_sha256"] == worker["compiler_core_sha256"] == proof["core_sha256"], "compiler")
    for key in ("original_build_receipt_sha256","original_report_sha256"):
        check(previous["cross"][key] != previous["local"][key], key)
    queries = []
    for name in ("first","checked-first","checked-cross","checked-local"):
        current = reports[name]
        check(current["schema"] == "hepta.hia.selfhost-buffer-fragments.qualification.v1" and
              current["artifact_layout"] == "hia.selfhost-compiler.buffer-fragment.elf.v1" and
              not current["public_wrapper_checked"], "profile")
        check(current["complete"] and not current["compiler_executed"] and not current["execution_authority_granted"]
              and not current["whole_compiler_semantics_proved"] and not current["f0_refinement_proved"], "scope")
        check(current["supplied_originals"] == (name != "first") == (current["encoding"] is None), "import")
        check(all(current[key] == proof[key] for key in ("head","tree","source_inventory_sha256","source_sha256",
                                                        "core_sha256","object_sha256","final_image_sha256","inventory")),
              "inventory")
        check(current["entries"].keys() == proof["entries"].keys(), "entry inventory")
        for k, item in current["entries"].items():
            base = proof["entries"][k]
            check(set(item) == set(base) and all(item[p] == base[p] for p in base if p != "validation_sha256")
                  and re.fullmatch("[0-9a-f]{64}", item["validation_sha256"]), "entry report")
        hashes = []
        for k, row in current["entries"].items():
            count = 10 if k in ("f26","f35","f36","f38","f55") else 9
            check(row["model_counts"]["maximum_machine_backedges"] == {"f26":4,"f36":8,"f55":24}.get(k,0), "loops")
            check(row["status"] == "smt_validated" and row["obligation_count"] == row["fresh_replays"] == count,
                  "query count")
            check(len(row["query_sha256"]) == count and all(re.fullmatch("[0-9a-f]{64}",q)
                                                        for q in row["query_sha256"]), "query identity")
            hashes.extend(row["query_sha256"])
        check(len(hashes) == 95, name)
        queries.append(hashes)
    check(all(q == queries[0] for q in queries), "query drift")
    observed = reports["fields"]
    check(observed["validation_records"] == 40 and observed["checked_query_files"] == 380 and
          set(observed["normalized_sha256"]) == set(expected), "reconciliation")
    fill = reports["prefix"]
    check(fill["script_sha256"] == digest((HERE/"fill.py").read_bytes()) and fill["identical_runs"] == 4,
          "scoped script")
    check(fill["core_sha256"] == proof["core_sha256"] and fill["image_sha256"] == proof["final_image_sha256"]
          and fill["object_sha256"] == proof["object_sha256"], "original inputs")
    check(not fill["whole_f0_proved"] and not fill["compiler_executed"] and not fill["execution_authority_granted"],
          "block scope")
    parts = fill["slices"]
    check(set(parts) == {"b6","b8"} and parts["b6"]["fills"] == [[858368,17408,0],[924928,1536,0]] and
          parts["b8"]["fills"] == [[0,256,0]] and sum(r["instructions"] for r in parts.values()) == 66, "fills")
    for key, row in parts.items():
        positive = {"normal_reachable","abort_reachable"}
        if key == "b6":
            positive.add("changed_bytes_before_second_abort")
        negative = {"complete_paths","memset_and_stack_bounds","abort_count_and_arbitrary_caller_byte"}
        check(set(row["checks"]) == positive | negative, "block obligations")
        for name, answer in row["checks"].items():
            check(answer["result"] == answer["replay"] == ("sat" if name in positive else "unsat"), "block query")
    return dict(obligations_per_run=95, fresh_solver_replays=380, same_ordered_query_digests=True,
                separate_fill_replays=44, whole_compiler_semantics_proved=False,
                ordered_query_digest_list_sha256=digest(json.dumps(queries[0],separators=(",",":")).encode()))


if __name__ == "__main__":
    data = (HERE/"combined.json").read_bytes()
    check(digest(data) == "e0066c6a01ccdd82250b6f4672593612402496960c97b300c52397119be798ed", "summary")
    print(json.dumps(verify(json.loads(data), SSH), sort_keys=True))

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
    proof = reports["first"]
    check(proof["head"] == "b7ffc7be7a83a0d45746ddc1e66b8e8360f009ad" and
          proof["tree"] == "8983947c3390833e94511eb53a6fd5b700ed6814", "source revision")
    check(proof["encoding"]["identity"]["manifest_sha256"] ==
          "ec55118879eceafc9889238ab9b7c4f43c334559b72df27afcdcf17ee578f81e" and
          proof["encoding"]["identity"]["image_sha256"] ==
          "b684aaa4de74f6f2661b2454807f1601fb6156a1880c86d5d35e5220512c0445", "encoder")
    check(list(proof["entries"]) == ["f32","f66","f67","f92","f96","f97","f98","f99"] and
          proof["entries"]["f98"]["source_closure"] == ["f96","f98"], "closure")
    check(len(proof["inventory"]["functions_with_cfg_cycles"]) == 46 and
          proof["inventory"]["selected_unique_source_operations"] == 151 and
          proof["inventory"]["recursive_function_components"] == [["f45"]], "scope")
    for selector in ("cross", "local"):
        original = reports[selector]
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
        check(reports["cross"][key] != reports["local"][key], key)
    queries = []
    for name in ("first","checked-first","checked-cross","checked-local"):
        current = reports[name]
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
            check(row["status"] == "smt_validated" and row["obligation_count"] == row["fresh_replays"] == 6,
                  "query count")
            check(len(row["query_sha256"]) == 6 and all(re.fullmatch("[0-9a-f]{64}",q)
                                                        for q in row["query_sha256"]), "query identity")
            hashes.extend(row["query_sha256"])
        check(len(hashes) == 48, name)
        queries.append(hashes)
    check(all(q == queries[0] for q in queries), "query drift")
    return dict(obligations_per_run=48, fresh_solver_replays=192, same_ordered_query_digests=True,
                compiler_executed_during_proof=False, whole_compiler_semantics_proved=False,
                ordered_query_digest_list_sha256=digest(json.dumps(queries[0],separators=(",",":")).encode()))


if __name__ == "__main__":
    data = (HERE/"reports.json").read_bytes()
    check(digest(data) == "93083ca04f2aaf770c3310b612d6d3a2d6cabf8ce5977db37df4270c6541357a", "summary")
    fields = (HERE/"fields.json").read_bytes()
    check(digest(fields) == "dd907cc7df73b1b054aa44e1b2e2ff8950d79a84e958a1635f65d0b026726ce9", "fields")
    observed = json.loads(fields)
    check(observed["validation_records"] == 32 and observed["checked_query_files"] == 192 and
          set(observed["normalized_sha256"]) == set(json.loads(data)["first"]["entries"]), "profile count")
    print(json.dumps(verify(json.loads(data), SSH), sort_keys=True))

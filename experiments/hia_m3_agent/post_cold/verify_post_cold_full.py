from pathlib import Path
from hashlib import sha256
import json
import subprocess

def check(cond):
    if not cond: raise ValueError("continuation evidence mismatch")

def hashfile(path):
    return sha256(path.read_bytes()).hexdigest()

def load(path):
    return json.loads(path.read_bytes())

root = Path.cwd()
d = root / "continuation"
r = load(d / "continuation.json")
head = subprocess.check_output(["git", "-C", "bswap", "rev-parse", "HEAD"], text=True).strip()
tree = subprocess.check_output(["git", "-C", "bswap", "rev-parse", "HEAD^{tree}"], text=True).strip()
check(r["status"] == "POST_COLD_CONTINUATION_PASS" and r["head"] == head)
check(not subprocess.check_output(["git", "-C", "bswap", "status", "--porcelain"]))
check(r["driver_sha256"] == hashfile(root / "bswap/tools/qualify_hia_m3_chain.py"))
check(r["continuation_sha256"] == hashfile(root / "continue_m3.py"))
cold_path = Path(r["original_cold_path"])
check(hashfile(cold_path) == r["input_cold_sha256"])
cold = load(cold_path)
check(cold["status"] == "COLD_SELFHOST_REPLAY_PASS" and all(cold["checks"].values()))
check(hashfile(Path(cold["nested_report"])) == cold["nested_report_sha256"])
result = {k:v for k,v in r.items() if k not in ("steps","original_cold_path")}
result.update(candidate_tree=tree, original_cold_status=cold["status"], original_cold_checks=len(cold["checks"]),
              local_evidence_sha256=hashfile(d/"continuation.json"), generated_object_invocations=0, steps=[])
expected = ['m0','generations','m3-interrupted','m3','core-interrupted','core','json-interrupted','json',
            'core-controls','json-controls','m3-worker','core-worker','json-worker']
check([row["step"] for row in r["steps"]]==expected)
objects=set()
check(head=="c87f718fffc33818563d73082de05927e81a8c89" and tree=="59245e20b4b0c0a709bd9719355ca316bfa743ea")
check(r["input_cold_sha256"]=="9115e4d1c352a92f2f700d93ff6df9aeacbcde9ba620c4c968926f6081e4ebcf")
check(hashfile(root/"original-cold-records/cold.json")==r["input_cold_sha256"])
check(hashfile(root/"original-cold-records/cold.cold/qualification.json")==cold["nested_report_sha256"])
pins={}
check(r['fresh_cold_replay_in_this_process'] is False and not any(r[k] for k in ("rust_mcp_exercised","ssh_exercised","active_service_changed")))
check(load(d/"m0/report.json")["cold_report_sha256"] == r["input_cold_sha256"])
gen=load(d/"generations/report.json")
check(gen["completed_transitions"]==3 and gen["completed_native_calls"]==175)
check(hashfile(d/"generations/report.json")==load(d/"generations/result.json")["report_sha256"])
check(hashfile(d/"generations/inputs.json")==gen["inputs_sha256"])
for row in r["steps"]:
    name=row["step"]
    p=d/row["receipt"]
    text=load(p)
    check(row["sha256"]==hashfile(p) and row["status"]==text["status"])
    item={k:v for k,v in row.items() if k in ("step","sha256","status","returncode","elapsed_ns")}
    check(row["returncode"]==int(name.endswith("-interrupted")))
    for k in ("native_calls","completed_native_calls","completed_transitions","manifest_sha256","manifest_published",
              "original_generation_native_calls_reconciled","installation_native_calls_reconciled",
              "core_native_calls_reconciled","json_native_calls_reconciled","reason"):
        if k in text and type(text[k]) in (int, bool, str): item[k]=text[k]
    if name.endswith("-interrupted"):
        check(text["manifest_published"] is False and text["reason"]=="CONTROLLED_INTERRUPTION_OBSERVED_NOT_ADMITTED")
        check(not any((d/name/sub).exists() for sub in ("installation-files",".installation-files-staging")))
    if name in ("m0","m3","core","json"):
        check(hashfile(Path(text["manifest"])) == text["manifest_sha256"])
        pins[name]=text["manifest_sha256"]
    if name in ("m3", "core", "json","m3-interrupted","core-interrupted","json-interrupted"):
        previous={"m3":"m0","core":"m3","json":"core"}[name.split("-")[0]]
        check(pins[previous] in row["command"])
    if name.endswith("-worker") or name.endswith("-controls"):
        check(pins[name.split("-")[0]] in row["command"])
    if name.endswith("-worker"):
        compiler=text["complete_compiler"]
        scope = text["scope"]
        check(scope["actual_installed_worker"] is True and scope["rust_mcp_exercised"] is False
              and scope["ssh_exercised"] is False and scope["generated_object_invocations"] == 0)
        obj = d / name / "complete-compiler.o"
        check(hashfile(obj) == compiler["object_sha256"] and obj.stat().st_size == compiler["object_bytes"])
        check((compiler["functions"],compiler["blocks"],compiler["operations"])==(126,1520,8057))
        check(compiler["native_target_executions"] == 0 and compiler["full_compiler_execution_claimed"] is False)
        check(compiler["borrowed_export_refusal"]["error"]["code"]=="E_HIA_TYPE")
        check(compiler["all_original_function_bodies_retained"] is True)
        item["compiler_core_sha256"]=compiler["canonical_core_sha256"]
        item["compiler_counts"]=[compiler[k] for k in ("functions","blocks","operations")]
        item["native_target_executions"]=compiler["native_target_executions"]
        item["borrowed_export_refusal"]=compiler["borrowed_export_refusal"]["error"]["code"]
        check(set(text["execution_refusals"])=={"hia_slot_status","hia_rollback","hia_evaluate","hia_adopt"})
        check(all(x["error"]["code"]=="E_HIA_MODULE_V9_PROFILE" for x in text["execution_refusals"].values()))
        check(compiler["complete_compiler_object_emitted"] is True and compiler["fresh_worker_request_replay_equal"] is True)
        item.update(worker_processes=len(text["worker_calls"]),checks=len(text["checks"]),
                    complete_compiler_bytes=compiler["object_bytes"],complete_compiler_sha256=compiler["object_sha256"],
                    fresh_worker_request_replay_equal=True,object_only_refusals=sorted(text["execution_refusals"]))
        objects.add(compiler["object_sha256"])
    if name.endswith("-controls"):
        check(text["manifest_sha256"]==pins[name.split("-")[0]] and text["source_unchanged"] is True)
        item["native_cases"]=[x["case"] for x in text["native_cases"]]
        item["package_positives"]=len(text["package_positives"])
        item["package_rejections"]=[x["name"] for x in text["package_rejections"]]
    result["steps"].append(item)
result["matching_complete_compiler_objects"] = len(objects)==1
result["total_worker_processes"] = sum(row.get('worker_processes', 0) for row in result["steps"])
result["elapsed_child_ns"] = sum(row["elapsed_ns"] for row in result["steps"])
result["recheck_sha256"] = hashfile(Path(__file__))
result["generation_linked_compilers"] = {path.name:hashfile(path) for path in sorted((d/"m3"/"installation-files").glob("*.compiled.linked"))}
check(len(result["generation_linked_compilers"]) == 4)
print(json.dumps(result,sort_keys=True))

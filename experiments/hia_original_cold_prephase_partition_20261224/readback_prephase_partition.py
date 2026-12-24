"""Read-only exact original cold receipt partition and current failed-attempt evidence."""
import argparse,hashlib,json,pathlib,collections
from pathlib import Path
from math import ceil
RUNS=("1844-cold","1888-cold","1888-cold2")
GEN=("B1","B2","B3","M1","M2","M3")
NATIVE_FIELDS={"status","core_u32","result_u64","abi_status","input_sha256","output_sha256","source_sha256","source_unchanged","output_unchanged","workspace_header","produced_sha256","produced_bytes","format","limits","return_encoding","forbidden_compiler_modules_loaded","fresh_native_exec","successor_process_reuse"}
def sha(raw):return hashlib.sha256(raw).hexdigest()
def file_sha(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda:f.read(1<<20),b""):h.update(chunk)
    return h.hexdigest()
def enc(x):return json.dumps(x,sort_keys=True,separators=(",",":")).encode()
def load(p):return json.loads(p.read_bytes())
def need(v,m):
    if not v:raise ValueError(m)
def intervals_union(rows):
    if not rows:return 0
    rows=sorted(rows);start,end=rows[0];total=0
    for a,b in rows[1:]:
        if a>end:total+=end-start;start,end=a,b
        else:end=max(end,b)
    return total+end-start
def phase_native_intervals(value):
    rows=[];owners=[]
    def scan(x):
        if isinstance(x,dict):
            if {"input_sha256","output_sha256","native_elapsed_ns"}<=x.keys() and type(x["native_elapsed_ns"]) is int:
                rows.append(x["native_elapsed_ns"])
            if x.get("schema")=="hepta.hia.selfhost-process-owner.v1" and "native_execution" in x and type(x.get("events")) is list:
                s=[t for t in x["events"] if t["kind"]=="qualification_started"];e=[t for t in x["events"] if t["kind"]=="qualification_exit_observed"]
                if len(s)==len(e)==1 and s[0]["pid"]==e[0]["pid"]:
                    owners.append(e[0]["monotonic_ns"]-s[0]["monotonic_ns"])
            for v in x.values():scan(v)
        elif isinstance(x,list):
            for v in x:scan(v)
    scan(value)
    return {"native_receipt_count":len(rows),"native_elapsed_sum_ns":sum(rows),
            "owned_generated_executable_interval_count":len(owners),"owned_generated_executable_interval_sum_ns":sum(owners)}
def one(base,n):
    outer=base/(n+".json");d=base/(n+".cold");e=d/"qualification.evidence";raw=outer.read_bytes();cold=json.loads(raw)
    owner=load(d/"process-owner.json");start=next(x["monotonic_ns"] for x in owner["events"] if x["kind"]=="qualification_started")
    need(cold["qualification_wall_limit_seconds"]==180 and cold["cleanup_wall_limit_seconds"]==3,"original gates unchanged")
    need((cold["status"],cold["returncode"])==(("COLD_SELFHOST_REPLAY_PASS",0) if n=="1844-cold" else ("FAIL",-9)),"actual original cold truth")
    source_digest=sha(enc(cold["source_manifest"]))
    source_roles={}
    for name in ("examples/hia_bootstrap/selfhost.hepta","tools/generate_hia_selfhost.py","tools/qualify_hia_selfhost.py","tools/hia_selfhost_references.py","tools/hia_selfhost_names.py","tools/hia_selfhost_process_owner.py"):
        actual=file_sha(d/"source"/name);need(actual==cold["source_manifest"][name],("actual source role",n,name));source_roles[name]=actual
    reference=[]
    ref_filenames={"cfg":"independent-cfg-worklist-reference.json","scalar-casts":"independent-scalar-cast-reference.json","explicit-traps":"independent-explicit-traps-reference.json","effects":"independent-effect-reference.json","multi":"independent-multi-result-reference.json"}
    for f in sorted(e.glob("reference-*.worker.json")):
        x=load(f);fam=x["family"];need(x["before_B0"] is True and x["source_manifest_sha256"]==source_digest and sha(enc(x["reference"]))==x["reference_sha256"],("actual reference receipt",n,fam))
        independent=load(e/ref_filenames.get(fam,"independent-"+fam+"-reference.json"));need(independent==x["reference"],("actual independent reference payload",n,fam))
        reference.append({"family":fam,"worker_wall_elapsed_ns":x["wall_elapsed_ns"],"raw_worker_report_sha256":file_sha(f),"reference_payload_sha256":x["reference_sha256"]})
    need(len(reference)==17,"all original independent fresh reference workers")
    calls=[]
    for f in sorted(e.glob("*.receipt.json")):
        x=load(f)
        if type(x.get("native_elapsed_ns")) is not int:continue
        stem=f.name.removesuffix(".receipt.json");req=e/(stem+".request.json");actual_in=e/(stem+".input.bin");actual_out=e/(stem+".output.bin")
        y=load(req);inp=file_sha(actual_in);out=file_sha(actual_out)
        need(inp==x["input_sha256"] and out==x["output_sha256"],("actual prephase raw input/output hash",n,stem))
        need(x["wall_elapsed_ns"]>=x["native_elapsed_ns"],("prephase timing order",n,stem))
        calls.append({"case":stem,"native_elapsed_ns":x["native_elapsed_ns"],"wall_elapsed_ns":x["wall_elapsed_ns"],
                      "raw_receipt_sha256":file_sha(f),"raw_request_sha256":file_sha(req),"input_bytes":actual_in.stat().st_size,"output_bytes":actual_out.stat().st_size,
                      "raw_input_sha256":inp,"raw_output_sha256":out,"semantic":{k:x[k] for k in sorted(x.keys()&NATIVE_FIELDS)}})
    need(len(calls)==83,"exact all top-level original prephase native receipt inventory")
    seed=load(e/"B0.receipt.json");need(file_sha(e/"B0.so")==seed["artifact_sha256"],"actual B0 artifact identity")
    # Current failed original owners retain raw completed phase receipts but
    # never a complete aggregate. Do not promote raw worker exit to sealed index.
    idx=load(e/"phase-index.json");phases=[]
    indexed={(x["family"],x["compiler_label"]):x for x in idx["phases"]}
    for f in sorted(e.glob("phase-*.process.json")):
        x=load(f);stem=f.name.removesuffix(".process.json");rpath=e/(stem+".json");r=load(rpath)
        need(file_sha(rpath)==x["report_sha256"] and x["returncode"]==0,"completed original phase worker receipt")
        need(r["status"]=="PASS" and all(r["checks"].values()),"actual completed worker checks")
        state=indexed[x["family"],x["compiler_label"]]["state"]
        t=phase_native_intervals(r["observations"]);startp=x["started_monotonic_ns"];end=x["completed_monotonic_ns"]
        phases.append({"family":x["family"],"compiler_label":x["compiler_label"],"index_state":state,
            "started_monotonic_ns":startp,"completed_monotonic_ns":end,"worker_wall_elapsed_ns":x["wall_elapsed_ns"],
            "family_elapsed_ns":r["elapsed_ns"],"archive_completed_monotonic_ns":x.get("archive_completed_monotonic_ns"),
            "archive_wall_or_queue_ns":x["archive_completed_monotonic_ns"]-end if x.get("archive_completed_monotonic_ns") is not None else None,
            "receipt_sha256":file_sha(f),"report_sha256":x["report_sha256"],"checks":len(r["checks"]),**t})
    first=min(x["started_monotonic_ns"] for x in phases);last=max(x["completed_monotonic_ns"] for x in phases)
    pre=first-start;native=sum(x["native_elapsed_ns"] for x in calls);wall=sum(x["wall_elapsed_ns"] for x in calls)
    g=[x for x in calls if x["case"] in GEN];need(len(g)==6,"original six strictly sequential generations")
    rt=[x["worker_wall_elapsed_ns"] for x in reference]
    reference_lower=max(max(rt),ceil(sum(rt)/2))
    observed_phases=[(x["started_monotonic_ns"],x["completed_monotonic_ns"]) for x in phases]
    raw_archive_count=sum(x["archive_completed_monotonic_ns"] is not None for x in phases)
    summary={"original_outer_status":cold["status"],"original_outer_returncode":cold["returncode"],"outer_wall_elapsed_ns":cold["wall_elapsed_ns"],
        "outer_report_sha256":sha(raw),"source_manifest_sha256":source_digest,"source_manifest_members":len(cold["source_manifest"]),"source_roles":source_roles,
        "leader_started_monotonic_ns":start,"first_observed_phase_started_monotonic_ns":first,"prephase_elapsed_ns":pre,
        "reference_worker_count":len(reference),"reference_worker_wall_sum_ns":sum(rt),"reference_worker_max_ns":max(rt),
        "reference_2_worker_wall_lower_bound_ns":reference_lower,"prephase_native_receipt_count":len(calls),"prephase_native_elapsed_sum_ns":native,
        "prephase_native_invocation_wall_sum_ns":wall,"prephase_non_native_arithmetic_remainder_ns":pre-native,
        "prephase_not_in_invocation_wall_sum_ns":pre-wall,"generation_native_elapsed_sum_ns":sum(x["native_elapsed_ns"] for x in g),
        "generation_invocation_wall_sum_ns":sum(x["wall_elapsed_ns"] for x in g),"prephase_native_elapsed_share":native/pre,
        "original_B0_image_sha256":seed["artifact_sha256"],"original_B0_object_sha256":seed["object_sha256"],
        "phase_index_completed":sum(x["state"]=="completed" for x in idx["phases"]),"phase_raw_worker_receipts":len(phases),
        "phase_raw_archive_completed_receipts":raw_archive_count,
        "observed_phase_worker_interval_union_ns":intervals_union(observed_phases),"observed_phase_worker_wall_sum_ns":sum(x["worker_wall_elapsed_ns"] for x in phases),
        "observed_phase_window_ns":last-first,"observed_phase_native_elapsed_sum_ns":sum(x["native_elapsed_sum_ns"] for x in phases),
        "observed_phase_owner_interval_sum_ns":sum(x["owned_generated_executable_interval_sum_ns"] for x in phases)}
    # Only successful #1844 original aggregate has parent-observed reference
    # worker process starts/ends and exact before-seed timestamp.
    if cold["status"]=="COLD_SELFHOST_REPLAY_PASS":
        nested=Path(cold["nested_report"]);need(file_sha(nested)==cold["nested_report_sha256"],"exact completed original aggregate")
        x=load(nested)["qualification_scheduling"];refs=x["reference_processes"]
        need(len(refs)==17 and all(t["returncode"]==0 for t in refs),"original reference process receipts")
        ref_by_family={r["family"]:r for r in reference}
        for t in refs:need(t["report_sha256"]==ref_by_family[t["family"]]["raw_worker_report_sha256"],"actual original reference process worker digest")
        rf=min(t["started_monotonic_ns"] for t in refs);rl=max(t["completed_monotonic_ns"] for t in refs);seedstart=x["seed_started_monotonic_ns"]
        need(start<=rf<=rl<=seedstart<=first,"captured original reference/seed/phase order")
        summary["actual_parent_reference_partition"]={"leader_to_first_reference_ns":rf-start,"reference_wall_window_ns":rl-rf,
             "reference_process_wall_sum_ns":sum(t["completed_monotonic_ns"]-t["started_monotonic_ns"] for t in refs),
             "reference_window_to_seed_ns":seedstart-rl,"seed_start_to_first_phase_ns":first-seedstart,
             "seed_to_phase_minus_all_prephase_native_invocation_wall_ns":first-seedstart-wall}
    else:summary["actual_parent_reference_partition"]=None
    return summary,reference,calls,phases
def main(a):
    all_rows={};refs={};native={};phase={}
    for n in RUNS:all_rows[n],refs[n],native[n],phase[n]=one(a.base,n)
    orig=native[RUNS[0]];cmp={}
    for n in RUNS[1:]:
        alt=native[n];left={x["case"]:x for x in orig};right={x["case"]:x for x in alt};need(set(left)==set(right),"identical prephase native case inventory")
        differences=[]
        for case in sorted(left):
            for field in ("raw_input_sha256","raw_output_sha256","semantic"):
                if left[case][field]!=right[case][field]:differences.append({"case":case,"field":field,"old":left[case][field],"current":right[case][field]})
        ref_equal={x["family"]:x["reference_payload_sha256"] for x in refs[n]}=={x["family"]:x["reference_payload_sha256"] for x in refs[RUNS[0]]}
        need(ref_equal,"exact independent reference payload identity old/current")
        old,current=all_rows[RUNS[0]],all_rows[n];delta=current["prephase_elapsed_ns"]-old["prephase_elapsed_ns"];nd=current["prephase_native_elapsed_sum_ns"]-old["prephase_native_elapsed_sum_ns"]
        cmp[n]={"prephase_delta_ns":delta,"native_receipt_elapsed_delta_ns":nd,"native_delta_share_of_prephase_delta":nd/delta,
                "original_current_prephase_raw_or_semantic_differences":differences,"exact_17_reference_payloads_equal":ref_equal,
                "reference_worker_wall_sum_delta_ns":current["reference_worker_wall_sum_ns"]-old["reference_worker_wall_sum_ns"],
                "optimistic_4_49pct_saving_on_all_prephase_native_elapsed_ns":int(current["prephase_native_elapsed_sum_ns"]*.0449)}
    family={}
    for n in RUNS:
        grouped=collections.defaultdict(list)
        for x in phase[n]:grouped[x["family"]].append(x)
        family[n]=[]
        for k,v in grouped.items():
            family[n].append({"family":k,"observed_worker_count":len(v),"worker_wall_sum_ns":sum(x["worker_wall_elapsed_ns"] for x in v),
                    "family_elapsed_sum_ns":sum(x["family_elapsed_ns"] for x in v),"native_elapsed_sum_ns":sum(x["native_elapsed_sum_ns"] for x in v),
                    "owner_interval_sum_ns":sum(x["owned_generated_executable_interval_sum_ns"] for x in v),
                    "archive_wall_or_queue_sum_ns":sum(x["archive_wall_or_queue_ns"] or 0 for x in v),
                    "arithmetic_family_remainder_ns":sum(x["family_elapsed_ns"]-x["native_elapsed_sum_ns"]-x["owned_generated_executable_interval_sum_ns"] for x in v)})
        family[n].sort(key=lambda x:x["worker_wall_sum_ns"],reverse=True)
    a.output.write_text(json.dumps({"status":"EXACT_ORIGINAL_PREPHASE_AND_PHASE_PARTITION_NOT_QUALIFICATION","runs":all_rows,"comparison":cmp,
         "reference_workers":refs,"native_calls":native,"phase_receipts":phase,"phase_family_wall_accounting":family,
         "scope":"actual retained original raw receipt walls, not CPU or causal attribution; duplicate nested receipt sums are observation-path sums; original failure raw workers beyond index are not phase admission; failed original parent reference critical-path timestamps absent, only valid lower bound",
         "source_microoptimization_falsification":"Measured native prephase sum represents only a small fraction of elapsed; measured delta explains only a small portion of historical prephase delta. Optimistic application of prior component point gain to every native receipt is not actual predicted cold closure.",
         "authority":"DENY_ALL","default_changed":False,"current_matching_cold_qualified":False},indent=2,sort_keys=True)+"\n")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--base",type=Path,required=True);p.add_argument("--output",type=Path,required=True);main(p.parse_args())

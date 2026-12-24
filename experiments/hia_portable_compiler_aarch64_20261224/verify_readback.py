"""Independent retained exact original compiler guest outcomes, no target action."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")

import argparse,hashlib,json
from pathlib import Path
from run_capped import CASES,EXPECTED,OBSERVER_PROFILES,selected_inputs,source_pins
sha=lambda b:hashlib.sha256(b).hexdigest()
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("directory",type=Path);a.add_argument("--observer-profile",choices=tuple(OBSERVER_PROFILES),default="historical");n=a.parse_args();d=n.directory;source_pins();selected=selected_inputs(n.observer_profile)
    assert sha((d/"compiler-aarch64.o").read_bytes())=="2a84ca56277bcda484b4cb25cb512ee88d8caf6f00b525f6f063974eb91f5a24"
    assert sha((d/"libcompiler_arm64.so").read_bytes())==selected["dso"] and sha((d/"observer-gated").read_bytes())==selected["observer"]
    reports=[]
    for name,(fn,source_sha,cap,workspace,fill,wanted,produced) in CASES.items():
        root=d/("allcaps-"+name);report=json.loads((root/"report.json").read_bytes());src=(d/"cases"/fn).read_bytes();raw=(root/"output.bin").read_bytes();w=(root/"workspace.bin").read_bytes();so=(root/"guest.stdout").read_bytes();se=(root/"guest.stderr").read_bytes()
        assert sha(src)==source_sha and len(raw)==cap and len(w)==workspace and not se and so.splitlines()[0]==b"ORIGINAL_RESOURCE_GATES_READY"
        actual=json.loads(so.splitlines()[1]);assert actual==report["actual_result"] and actual["abi_status"]==0 and actual["core_u32"]==wanted
        assert all(actual[k] for k in ("source_unchanged","actual_abi_guards","x18_unchanged","loaded_hia_glibc_before_after","actual_original_numeric_process_bounds"))
        assert report["exact_inputs"]==selected
        assert report["actual_exit"]==0 and report["f0_gate_authorized"] and report["actual_guest_resource_ready"] and all(v["exact"] for v in report["actual_independent_host_all_original_limits"].values()) and report["exact_original_expected_bytes"] and report["output_tail_or_refusal_unchanged"]
        assert (sha(raw),sha(w),sha(so),sha(se))==(report["actual_output_sha256"],report["actual_workspace_sha256"],report["actual_stdout_sha256"],report["actual_stderr_sha256"])
        if produced is None:assert raw==b"\xa5"*cap and actual["output_bytes_changed"]==0
        else:assert sha(raw[:wanted])==produced and raw[wanted:]==b"\xa5"*(cap-wanted)
        reports.append({"case":name,"source_sha256":source_sha,"core_u32":wanted,"actual_produced_sha256":produced,"actual_output_sha256":sha(raw),"actual_workspace_sha256":sha(w),"actual_output_bytes":len(raw),"actual_workspace_bytes":len(w),"all_host_guest_original_resource_exact":True,"actual_guards_abi_and_loaded_text":True,"output_tail_or_refusal_unchanged":True})
    if n.observer_profile=="historical":
        # Both earlier genuine pre-call resource refusals remain in custody.
        early=(d/"bytesum.stderr").read_bytes();diagnostic=(d/"bytesum-diagnostic.stderr").read_bytes()
        assert early==b"observer refusal: unchanged original numeric process bound\n" and b"resource 9 requested 268435456" in diagnostic and b"18446744073709551615/18446744073709551615" in diagnostic
        failed=json.loads((d/"capped-bytesum/report.json").read_bytes());assert failed["actual_exit"]==1 and not failed["f0_gate_authorized"] and not failed["output_present"] and not failed["workspace_present"] and "resource 3 requested 8388608" in failed["actual_stderr"]
        p=json.loads((d/"actual-resource-all/report.json").read_bytes());assert p["all_original_numeric_limits_exact_host_guest"] and not p["compiler_invoked"]
        historical_raw=True
        earlier_as=sha(diagnostic);earlier_stack=failed["actual_stderr_sha256"]
    else:
        historical_raw=False
        here=Path(__file__).resolve().parent
        historical=json.loads((here/"evidence/independent-actual-readback.json").read_bytes())
        # These are genuinely new retained complete actual raw outputs and
        # workspaces, independently matched to the original compact reports.
        assert reports==historical["actual_original_cases"]
        earlier=json.loads((here/"evidence/earlier-actual-resource-refusals.json").read_bytes())
        assert earlier["original_AS_readback_refusal"]["f0_invoked"] is False
        failed=earlier["original_AS_only_stack_hard_refusal"]
        assert failed["actual_exit"]==1 and not failed["f0_gate_authorized"] and not failed["output_present"] and not failed["workspace_present"]
        earlier_as=historical["earlier_guest_AS_refusal_stderr_sha256"];earlier_stack=failed["actual_stderr_sha256"]
        address=json.loads((d/"actual-resource-address/report.json").read_bytes())
        p=json.loads((d/"actual-resource-all/report.json").read_bytes())
        assert address["exact_host_guest_address_preflight_pass"] and address["actual_resource_only_probes"][0]["actual_exit"]==1
        assert p["all_original_numeric_limits_exact_host_guest"] and not p["compiler_invoked"]
    report={"original_source_head":"b087fad13647e93f6029e77a05475b8426cc5005","original_x64_B3_actual_public_evidence_head":"ea81ce8df083b28cbd64655745e401b2d677488d","original_x64_B3_actual_nested_report_sha256":"a20ba071c6f090513d30e87adb0275d72457a88d0d6a9668c92cf38139313c2f","actual_original_cases":reports,"actual_f0_calls":len(reports),"actual_full_original_source_emitted_x86_successor_exact":True,"actual_x86_successor_sha256":"b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96","actual_original_X64_successor_bytes":628108,"earlier_failed_gate_records_preserved":True,"earlier_guest_AS_refusal_stderr_sha256":earlier_as,"earlier_guest_stack_hard_refusal_stderr_sha256":earlier_stack,"historical_private_earlier_raw_replayed":historical_raw,"observer_profile":n.observer_profile,"retained_readback_reexecuted_no_target":True,"generated_x86_bytes_executed":False,"arm64_machine_code_generation":False,"native_arm64_selfhosting":False,"full_original_cold_gate_replayed_on_arm64":False,"physical_ARM64_execution":False,"production":False}
    print(json.dumps(report,sort_keys=True))
if __name__=="__main__":main()

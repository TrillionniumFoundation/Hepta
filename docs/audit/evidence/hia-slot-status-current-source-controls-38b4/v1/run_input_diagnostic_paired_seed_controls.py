"""Run the additional legacy byte and finite role-consumer controls with original owners."""
from __future__ import annotations
import gzip
import json
import os
from pathlib import Path
import sys
import time
from materialize_role_source_v3 import snapshot,pin,git_state

HERE=Path(__file__).resolve().parent
BASE=Path('/tmp/runtime-slot-role-closure-v3/source')
SOURCE=HERE/'mcp-role-consumers-v3/checkout/source'
OUT=HERE/'input-diagnostic-paired-seed-v1/controls-v1'
ROOTS=[(SOURCE,'513a2524843f36d54d5e64debf06258583b5a12c','8905d00026bfae179f48dadc16b0cfce4d17b8db',722090168)]

def input_map():
    files=[HERE/'input_diagnostic_paired_seed_controls.py',Path(__file__).resolve(),HERE/'materialize_role_source_v3.py',
           HERE/'input-diagnostic-paired-seed-v1/REVIEW.json',HERE/'input-diagnostic-paired-seed-v1/PUBLIC_SOURCE.json',
           HERE/'input-diagnostic-paired-seed-v1/before/tools/generate_hia_mcp_input_diagnostic.py',
           HERE/'input-diagnostic-slot-v1/before/tools/generate_hia_mcp_input_diagnostic.py',
           HERE/'mcp-role-closure-v1/inputs/retained_native.json',
           HERE/'mcp-role-closure-v1/inputs/retained_extended.json',
           HERE/'artifacts/generation-v4-extended/members/original/outputs/docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json',
           HERE/'normal-catalog-derivatives-v1/PREIMAGES.json']
    prior=json.loads(files[-1].read_bytes())
    row,=(r for r in prior if r['path']=='examples/hia_bootstrap/mcp_input_diagnostic.hepta')
    files.append(HERE/'normal-catalog-derivatives-v1'/row['retained'])
    return [dict(path=str(p),**pin(p.read_bytes())) for p in files]

def maps(label):
    results=[]
    for i,(root,head,tree,total) in enumerate(ROOTS):
        rows=snapshot(root,head,tree,total)
        raw=(json.dumps(rows,sort_keys=True,separators=(',',':'))+'\n').encode()
        (OUT/(label+'-'+str(i)+'.json.gz')).write_bytes(gzip.compress(raw,mtime=0))
        results.append(dict(root=str(root),head=head,tree=tree,files=len(rows),bytes=total,map=pin(raw)))
    return results

def main():
    os.environ['GIT_OPTIONAL_LOCKS']='0'
    OUT.mkdir(exist_ok=False); started=time.monotonic_ns()
    before=maps('BEFORE'); inputs=input_map(); states=[git_state(x[0]) for x in ROOTS]
    sys.path.insert(0,str(SOURCE))
    from tools.hia_selfhost_process_owner import run_owned
    calls=[]; error=None
    plans=[('finite-vm',SOURCE,['test_complete_legacy_bytes_and_closed_ordered_domains','test_both_current_complete_documents_keep_original_capacity','test_actual_slot_diagnostic_and_original_selector_refusals'])]
    try:
        for mode,root,methods in plans:
            target=OUT/mode;target.mkdir()
            env={k:v for k,v in os.environ.items() if k in ('PATH','HOME','LANG','LC_ALL','TMPDIR','SYSTEMROOT')}
            env.update(PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1',PYTHONHASHSEED='0',PYTHONPATH=str(HERE),
                       ROLE_SOURCE=str(root),ROLE_OUTPUT=str(target),ROLE_MODE=mode)
            argv=[sys.executable,'-B','tools/run_hia_unittest_gate.py',*['input_diagnostic_paired_seed_controls.InputDiagnosticSlotControls.'+m for m in methods]]
            owner=run_owned(argv,cwd=root,env=env,stdout_path=target/'stdout',stderr_path=target/'stderr',
                            receipt_path=target/'OWNER.json',qualification_seconds=180,cleanup_seconds=3)
            (target/'OWNER_RETURNED.json').write_text(json.dumps(owner,indent=2,sort_keys=True)+'\n')
            calls.append(dict(mode=mode,source=str(root),argv=argv,owner=owner))
            print(json.dumps(dict(mode=mode,owner=owner),sort_keys=True),flush=True)
            if owner.get('returncode')!=0 or owner.get('status')!='OWNED_PROCESS_COMPLETED' or owner.get('cleanup',{}).get('complete') is not True:
                break
    except BaseException as failure:
        error=repr(failure);raise
    finally:
        after=maps('AFTER');input_after=input_map();states_after=[git_state(x[0]) for x in ROOTS]
        equal=before==after and states==states_after;stable=inputs==input_after
        passed=len(calls)==1 and all(x['owner'].get('returncode')==0 and x['owner'].get('status')=='OWNED_PROCESS_COMPLETED'
          and x['owner'].get('cleanup',{}).get('complete') is True for x in calls) and error is None and equal and stable
        result=dict(status='INPUT_DIAGNOSTIC_PAIRED_SEED_CONTROLS_PASS' if passed else 'INPUT_DIAGNOSTIC_PAIRED_SEED_CONTROLS_FAILED',
                    source_head=ROOTS[0][1],source_tree=ROOTS[0][2],inputs=inputs,before=before,after=after,
                    source_byte_physical_and_git_before_after_equal=equal,input_bytes_before_after_equal=stable,
                    calls=calls,error=error,duration_ns=time.monotonic_ns()-started,python=sys.version,
                    native_execution=False,installed_worker_qualification=False)
        (OUT/'RESULT.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
        print(json.dumps({k:v for k,v in result.items() if k not in ('inputs','calls','before','after')},sort_keys=True),flush=True)
    raise SystemExit(0 if passed else 1)

if __name__=='__main__':main()

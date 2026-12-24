"""Regenerate exact detached source evidence in a fresh caller-selected directory."""
import argparse,hashlib,json,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser();p.add_argument('--toolroot',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve()
    subprocess.run([sys.executable,'-B',str(HERE/'qualify_static.py'),'--toolroot',str(a.toolroot.resolve()),'--out',str(out)],check=True)
    prior=HERE/'evidence'
    names=['actual.json','actual-source-VM-text.bin','GNU_STATIC_REFERENCE.o','GNU_STATIC_DISASSEMBLY.txt','rank-leaf-static.o','planner-static.o','planner.core.json','original.core.json']
    for n in names:assert (out/n).read_bytes()==(prior/n).read_bytes(),n
    r=json.loads((out/'actual.json').read_text());assert len(r['proofs'])==7 and all(q['result']=='UNSAT' for q in r['proofs']);assert r['actual_ordinary_VM_observation_count']==384 and r['actual_planner_VM_calls']==38
    result={'fresh_exact_artifact_sha256':{n:sha(out/n) for n in names},'fresh_all_input_proof_precheck_hashes':[q['precheck_query_sha256'] for q in r['proofs']],'fresh_source_VM_observations':384,'fresh_source_VM_planner_calls':38,'fresh_native_target_runs':0}
    print(json.dumps(result,sort_keys=True,indent=2))
if __name__=='__main__':main()

"""Actual unchanged independent exports reference, exact current or explicit empty-container structure candidate."""
import argparse,hashlib,json,sys,time
from pathlib import Path
def sha(x):return hashlib.sha256(x).hexdigest()
def enc(x):return json.dumps(x,sort_keys=True,separators=(",",":")).encode()
def need(x,m):
    if not x:raise ValueError(m)
def main(a):
    sys.path.insert(0,str(a.root));sys.path.insert(0,str(a.package))
    from hepta import hia_program,hia_program_runtime
    from tools import qualify_hia_selfhost_exports as exports
    need(Path(hia_program.__file__).resolve()==a.package/"hepta/hia_program.py" and Path(hia_program_runtime.__file__).resolve()==a.package/"hepta/hia_program_runtime.py","actual selected private package modules")
    need(Path(exports.__file__).resolve()==a.root/"tools/qualify_hia_selfhost_exports.py","exact original current reference builder source")
    cold=json.loads(a.cold.read_bytes())
    need(cold['status']=='COLD_SELFHOST_REPLAY_PASS' and cold['returncode']==0,"original exact current cold admission")
    need(sha(Path(exports.__file__).read_bytes())==cold["source_manifest"]["tools/qualify_hia_selfhost_exports.py"],"actual reference builder source binding")
    expected=json.loads(a.expected.read_bytes());expected_worker=json.loads(a.worker.read_bytes())
    need(sha(enc(expected))==expected_worker["reference_sha256"] and expected_worker["reference"]==expected,"original current exact independent reference payload")
    shape={'successful_structure_calls':0,'nodes':0,'containers':0,'empty_containers':0,'empty_dicts':0,'empty_lists':0}
    profile=None
    if a.profile:
        import cProfile
        profile=cProfile.Profile()
        original_structure=hia_program._structure
        def observe_structure(value):
            result=original_structure(value)
            # Independent diagnostic shape readback after each actual gate.
            # This is profile-only and never used in performance runs or admission.
            shape['successful_structure_calls']+=1
            stack=[value]
            while stack:
                x=stack.pop();shape['nodes']+=1
                if type(x) in (dict,list):
                    shape['containers']+=1
                    if not x:
                        shape['empty_containers']+=1
                        shape['empty_dicts' if type(x) is dict else 'empty_lists']+=1
                    stack.extend(x.values() if type(x) is dict else x)
            return result
        hia_program._structure=observe_structure
    t=time.monotonic_ns();cpu=time.process_time_ns()
    if profile is not None:profile.enable()
    result=exports.independent_reference()
    if profile is not None:profile.disable()
    elapsed=time.monotonic_ns()-t;cost=time.process_time_ns()-cpu
    result_raw=enc(result);need(result==expected and sha(result_raw)==expected_worker["reference_sha256"],"complete actual independent reference payload differs")
    calls=sum(len(x["calls"]) for x in result["programs"]);need(calls==281,"original exact scalar export VM call count")
    a.output.mkdir(mode=0o700);(a.output/"reference.json").write_bytes(result_raw)
    r={"status":"EXACT_ORIGINAL_CURRENT_EXPORTS_REFERENCE_PAYLOAD_PASS","reference_sha256":sha(result_raw),"reference_calls":calls,
       "programs":len(result["programs"]),"refusals":len(result["refusals"]),"compiler_word_cases":len(result["compiler_words"]),
       "source_commit":"2e196114784f2b0f0a89e4c175ebc035e25975d4","original_current_cold_status":"COLD_SELFHOST_REPLAY_PASS",
       "builder_source_sha256":sha(Path(exports.__file__).read_bytes()),
       "program_sha256":sha(Path(hia_program.__file__).read_bytes()),"runtime_sha256":sha(Path(hia_program_runtime.__file__).read_bytes()),
       "profile_instrumented":a.profile,"builder_wall_elapsed_ns":elapsed,"builder_process_CPU_ns":cost,
       "same_exact_reference_payload":True,"fresh_process":True,"isolated_python":bool(sys.flags.isolated),"no_site":bool(sys.flags.no_site),
       "python":sys.version,"matching_current_cold_qualified":False,"authority":"DENY_ALL"}
    if profile is not None:
        import pstats
        stats=pstats.Stats(profile).stats
        selected=[];top=[]
        for (f,line,name),(primitive,calls,self_time,cumulative,_) in stats.items():
            if f.startswith(str(a.package)):f="package/"+str(Path(f).relative_to(a.package))
            if f.startswith(str(a.root)):f="source/"+str(Path(f).relative_to(a.root))
            row={"path":f,"line":line,"function":name,"primitive_calls":primitive,"total_calls":calls,"self_seconds":self_time,"cumulative_seconds":cumulative}
            top.append(row)
            if f in ("package/hepta/hia_program.py","package/hepta/hia_program_runtime.py") and name in ("verify_program","execute_program","_decode","as_dict","scalar_entrypoints","_scalar_entrypoints","_primitive_structure","_structure","_verify_function","__init__"):
                selected.append(row)
        r["shape_diagnostic"]=shape;r["profile_selected"]=selected;r["profile_top_35_cumulative"]=sorted(top,key=lambda x:x["cumulative_seconds"],reverse=True)[:35]
    (a.output/"receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("root","package","cold","expected","worker","output"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--profile",action="store_true");a=p.parse_args()
    for k in ("root","package","cold","expected","worker","output"):setattr(a,k,getattr(a,k).resolve())
    main(a)

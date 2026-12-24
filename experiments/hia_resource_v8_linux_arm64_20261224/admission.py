"""Read exact unchanged source through both existing narrow physical ARM64 routes."""
from pathlib import Path
import argparse,json,sys,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_arm64_scalar_module import emit_arm64_scalar_module_object,Arm64ScalarModuleRejected
from hepta.hia_arm64_call_module import emit_arm64_call_module_object
from hepta.hia_arm64_call_module_validation import CallModuleRejected
def main():
    a=argparse.ArgumentParser();a.add_argument("source",type=Path);n=a.parse_args()
    s=n.source.read_bytes();assert hashlib.sha256(s).hexdigest()=="c66b6bb83bdfe6dea50c5e7499e0f7eb437aa56a84b80367ac0e070f6e721143";p=assemble_program(s);rows=[]
    for t in ("arm64-apple-macos13","aarch64-linux-android"):
        for name,f,arg,kind in (("scalar-leaf",emit_arm64_scalar_module_object,p,Arm64ScalarModuleRejected),("scalar-internal-call",emit_arm64_call_module_object,s,CallModuleRejected)):
            try:f(arg,target=t)
            except kind as ex:rows.append({"target":t,"profile":name,"exact_refusal":str(ex),"object_emitted":False})
            else:raise ValueError("unexpected admission")
    print(json.dumps({"actual_refusals":rows,"physical_devices_accessed":False,"caps_widened":False},sort_keys=True))
if __name__=="__main__":main()

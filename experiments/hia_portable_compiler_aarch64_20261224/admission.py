"""Actual stock full-compiler source admission/refusals on other targets only."""
from pathlib import Path
import argparse,json,sys,hashlib
def main():
    a=argparse.ArgumentParser();a.add_argument("checkout",type=Path);n=a.parse_args();r=n.checkout.resolve();sys.path.insert(0,str(r))
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct,HIAProgramAArch64DirectRejected
    from hepta.hia_arm64_scalar_module import emit_arm64_scalar_module_object,Arm64ScalarModuleRejected
    from hepta.hia_arm64_call_module import emit_arm64_call_module_object
    from hepta.hia_arm64_call_module_validation import CallModuleRejected
    s=(r/"examples/hia_bootstrap/selfhost.hepta").read_bytes();assert hashlib.sha256(s).hexdigest()=="30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35";p=assemble_program(s);rows=[]
    for target in ("arm64-apple-macos13","aarch64-linux-android"):
        for name,fn,exc in (("stock-general-aarch64",lambda:emit_program_aarch64_direct(p,target=target,foreign_buffer_exports=(("f0",1<<20),)),HIAProgramAArch64DirectRejected),("stock-scalar-leaf-module",lambda:emit_arm64_scalar_module_object(p,target=target),Arm64ScalarModuleRejected),("stock-scalar-internal-call",lambda:emit_arm64_call_module_object(s,target=target),CallModuleRejected)):
            try:fn()
            except exc as e:rows.append({"target":target,"profile":name,"type":type(e).__name__,"exact_refusal":str(e),"emitted":False})
            else:raise ValueError("unexpected admission")
    print(json.dumps({"stock_actual_admission":rows,"physical_devices_accessed":False},sort_keys=True))
if __name__=="__main__":main()

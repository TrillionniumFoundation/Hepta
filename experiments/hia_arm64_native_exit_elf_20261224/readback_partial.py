"""Persisted static native images + exact initial malformed-control prefix."""
from pathlib import Path
import argparse,json,struct
from run_static import sha,READY,REFUSAL,HELPERS,PIN_TOOL,packet,source,exact_image,geometry_proof,cases,controls,static_controls,audit_link
def gates(raw,err,g):
    want={'Max address space':'268435456','Max core file size':'0','Max cpu time':'10','Max file size':'16777216','Max open files':'32','Max stack size':'8388608'}
    assert raw.startswith(READY) and not err and g['stdout_sha256']==sha(raw) and g['stderr_sha256']==sha(err)
    assert g['actual_exit']==0 and g['actual_guest_ready'] and g['released'] and g['actual_host_limits']=={k:{'exact':True,'soft':v,'hard':v} for k,v in want.items()}
    return json.loads(raw[len(READY):])
def helper(folder,body,cap=4104,w=8):
    i,b,ws=[(folder/k).read_bytes() for k in ('input.bin','output.bin','workspace.bin')];assert i==body and len(b)==cap and len(ws)==w
    gt=json.loads((folder/'gate.json').read_bytes());q=gates((folder/'guest.stdout').read_bytes(),(folder/'guest.stderr').read_bytes(),gt)
    assert q['abi_status']==0 and q['actual_abi_guards'] and q['source_unchanged'] and q['loaded_hia_glibc_before_after'] and q['actual_original_numeric_process_bounds']
    return b,ws,{'status':q['core_u32'],'input_sha256':sha(i),'output_sha256':sha(b),'workspace_sha256':sha(ws),'actual_gate':gt,'output_cap':cap,'workspace_cap':w}
def main():
    p=argparse.ArgumentParser()
    for k in ('actual','build','output'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args();d=a.actual;h=a.build
    obj=(h/'lowerer.o').read_bytes();dso=(h/'lowerer.so').read_bytes();assert sha(obj)==HELPERS['object'] and sha(dso)==HELPERS['container'];br=json.loads((h/'build.json').read_bytes());audit_link.INVENTORIES['native_exit_elf']=(5,37,4);assert audit_link.audit(obj,dso,'native_exit_elf')==br['actual_independent_link_audit']
    proof=geometry_proof();rows=[]
    for op,x,y in cases():
        name=f'op{op}-{x}-{y}';folder=d/name;b,w,r=helper(folder/'serialize',packet(op,x,y));assert r['status']==0 and struct.unpack_from('<Q',b)[0]==200 and w==struct.pack('<Q',208) and b[208:]==b'\xa5'*(4104-208)
        img=b[8:208];m=exact_image(img,op,x,y);assert img==(folder/'actual-static-only.elf').read_bytes() and not((folder/'actual-static-only.elf').stat().st_mode&0o111) and source(op,x,y).canonical_bytes==(folder/'canonical-source.core').read_bytes()
        rows.append({'name':name,'op':op,'a':x,'b':y,'actual_static':m,'serializer':r})
    assert len(rows)==18;mut=static_controls((d/rows[0]['name']/'actual-static-only.elf').read_bytes());assert len(mut)==8
    refuses=[]
    for name,body,cap,w in controls()[:3]:
        b,ws,r=helper(d/('refusal-'+name),body,cap,w);assert r['status']==REFUSAL and b==b'\xa5'*cap and ws==b'\x5a'*w;refuses.append({'control':name,'actual_no_write':True,**r})
    name,body,cap,w=controls()[3];assert name=='op7';folder=d/('refusal-'+name);assert (folder/'input.bin').read_bytes()==body
    gt=json.loads((folder/'gate.json').read_bytes());er=(folder/'guest.stderr').read_bytes();so=(folder/'guest.stdout').read_bytes()
    assert gt=={'actual_exit':1,'actual_guest_ready':False,'actual_host_limits':None,'released':False,'stderr_sha256':sha(er),'stdout_sha256':sha(so)} and so==b'' and er==b'qemu-aarch64: allocate 134217728 bytes for jit buffer: Cannot allocate memory\n'
    assert not (folder/'output.bin').exists() and not(folder/'workspace.bin').exists() and len(list(d.rglob('gate.json')))==22
    v={'schema':'hepta.audit.hia-arm64-native-exit-elf.static-only-partial.v1','build':br,'actual_helper_pins':HELPERS,'actual_tool_pins':PIN_TOOL,'actual_native_static_images_readback':18,'actual_native_serializer_invocations_readback':21,'actual_completed_raw_atomic_refusals_readback':3,'actual_static_mutant_refusals':mut,'actual_static_all_input_queries':proof,'actual_source_rows':rows,'actual_native_refusals':refuses,'first_unreleased_helper':{'control':name,'actual_gate':gt,'stdout_empty':True,'actual_stderr':er.decode(),'actual_helper_invocation':False,'actual_input_sha256':sha(body)},'unattempted_raw_controls':len(controls())-4,'actual_target_ET_EXEC_executions':0,'original_READY_Y_guest_resource_gate_supported_by_exit_only_program':False,'original_gate_replaced_or_weakened':False,'new_target_execution':False,'physical_execution':False,'production':False}
    a.output.write_text(json.dumps(v,sort_keys=True,indent=2)+'\n');print({k:x for k,x in v.items() if type(x) in (int,bool)})
if __name__=='__main__':main()

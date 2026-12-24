#!/usr/bin/env python3
"""Reproduce the exact 13 bounded original Agent format-vs-serde differential."""
import argparse,hashlib,json,struct,subprocess,sys
from pathlib import Path
CORE='50fa70272c8f5528172b644b21d3d5630890e451'
def main():
    p=argparse.ArgumentParser();p.add_argument('--hepta',type=Path,required=True);p.add_argument('--reference',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();core=a.hepta.resolve(strict=True);assert not a.output.exists() and not a.output.absolute().is_relative_to(core)
    git=lambda *args:subprocess.check_output(['git','-C',str(core),*args]);assert git('rev-parse','HEAD').decode().strip()==CORE and not git('status','--short')
    sys.path.insert(0,str(core));from hepta.hia_agent_assembly import assemble_program
    from tests.test_hia_agent_binary64_format_native import vm_render
    from tools.check_hia_agent_schema_sources import _require_source_scope
    _require_source_scope();rel='examples/hia_bootstrap/agent_binary64_format.hepta';source=(core/rel).read_bytes();assert source==git('show',CORE+':'+rel);checked=assemble_program(source)
    values=[0.0,-0.0,1.25,1e-4,1e-5,1e-6,1e-9,1e-10,1e15,1e16,1e20,1e23,5e-324]
    bits=[struct.unpack('<Q',struct.pack('<d',x))[0] for x in values];r=subprocess.run([str(a.reference.resolve(strict=True))],input=b''.join(struct.pack('<Q',x) for x in bits),capture_output=True,timeout=20);assert r.returncode==0
    at=0;rows=[]
    for b in bits:
        sig,e,digit,has,n,nb=struct.unpack_from('<QqQBIB',r.stdout,at);at+=30;rs=r.stdout[at:at+nb];at+=nb
        count,data=vm_render(struct.pack('<Q',b),checked);assert data[count:]==b'\xa5'*(32-count);actual=data[:count];row={'bits':b,'original_agent_formatter_source_VM_bytes':actual.decode(),'original_agent_formatter_source_VM_count':count,'exact_Rust_Value_compact_bytes':rs.decode(),'exact_Rust_Value_compact_count':n,'equal_bytes':actual==rs,'equal_length':count==n};rows.append(row);print(row,flush=True)
    assert at==len(r.stdout)
    result={'source_sha256':hashlib.sha256(source).hexdigest(),'verified_core_sha256':checked.sha256,'scope':'existing original stock source test private VM, disposable original fixed buffers only; no native install or owner authority','rows':rows,'exact_same_length':sum(x['equal_length'] for x in rows),'different_length':sum(not x['equal_length'] for x in rows),'different_bytes':sum(not x['equal_bytes'] for x in rows)}
    _require_source_scope();assert not git('status','--short');a.output.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
if __name__=='__main__':main()

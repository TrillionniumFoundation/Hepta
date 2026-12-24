"""Independent direct helper object unchanged machine-body/CALL26 audit."""
import argparse,io,json,zipfile
from pathlib import Path
from static_minimal import sha,HERE,OLD,PINS,PIN_OBJ,assemble_program,exact_core,Elf
def main():
    p=argparse.ArgumentParser();p.add_argument('--actual',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    oldsrc=assemble_program((OLD/'stream_literal_a64.hepta').read_bytes()).as_dict();newcore,identity=exact_core();newsrc=newcore.as_dict()
    archive=(OLD/'evidence/ACTUAL_STATIC_ONLY_EVIDENCE.zip').read_bytes();assert sha(archive)==PINS['ACTUAL_STATIC_ONLY_EVIDENCE.zip']
    with zipfile.ZipFile(io.BytesIO(archive)) as z:oldraw=z.read('planner-static.o')
    newraw=(a.actual/'planner-static.o').read_bytes();assert sha(oldraw)=='09534c7fd9db2a2346013ecb82d59b5d28a0fdca85c837a22330eda82aeef910' and sha(newraw)==PIN_OBJ
    old=Elf(oldraw,1);new=Elf(newraw,1);oi={f['name']:i for i,f in enumerate(oldsrc['functions'])};ni={f['name']:i for i,f in enumerate(newsrc['functions'])}
    def normalized(e,s,d):
        at,size,*_=e.defs[s];r=e.relocs('.rela.text',e.symbols);ret={}
        for off,(kind,target,addend) in r.items():
            if at<=off<at+size:
                if target.startswith('__hia_aarch64_fn_'):target=d['functions'][int(target.split('_')[-1])]['name']
                ret[str(off-at)]=[kind,target,addend]
        return ret
    rows=[]
    for name in sorted(identity['exact_unchanged_canonical_functions']):
        o='__hia_aarch64_fn_'+str(oi[name]);n='__hia_aarch64_fn_'+str(ni[name])
        assert old.body(o)==new.body(n) and normalized(old,o,oldsrc)==normalized(new,n,newsrc)
        rows.append({'core_function':name,'old_elf_body_symbol':o,'new_elf_body_symbol':n,'actual_exact_body_sha256':sha(old.body(o)),'actual_body_bytes':len(old.body(o)),'actual_normalized_calls':normalized(old,o,oldsrc)})
    wrappers=[]
    for name in oldsrc['exports']:
        assert old.body(name)==new.body(name) and normalized(old,name,oldsrc)==normalized(new,name,newsrc)
        wrappers.append({'export_wrapper':name,'actual_exact_body_sha256':sha(old.body(name)),'actual_body_bytes':len(old.body(name)),'actual_normalized_calls':normalized(old,name,oldsrc),'callee_implementation_changed':name in identity['changed']})
    assert len(rows)==9 and len(wrappers)==6
    v={'actual_unchanged_Core_machine_body_bytes_equal':rows,'actual_export_wrapper_body_bytes_equal':wrappers,'actual_unchanged_body_count':9,'actual_wrapper_count':6,'old_object_sha256':sha(oldraw),'new_object_sha256':sha(newraw),'normalization':'same source callee name, exact relative CALL26 site/type/addend; no emitted code patched','native_runtime_execution':False}
    a.output.write_text(json.dumps(v,sort_keys=True,indent=2)+'\n');print('actual direct object unchanged body and wrapper bytes',len(rows),len(wrappers))
if __name__=='__main__':main()

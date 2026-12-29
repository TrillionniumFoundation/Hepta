"""Independent complete resolved ELF binder, using actual original pair objects."""
import hashlib,struct,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from experiments.hia_android_ndu_word_object_20261224.audit_link import Elf,signed
from experiments.hia_arm64_authored_modular_pure_20261224.validate import bind as bind_input
sha=lambda b:hashlib.sha256(b).hexdigest()
def bind(output,a,b,root,callee,site):
    p,q=Elf(a,1),Elf(b,1);texts=[p.body(root),q.body(callee)];source=bind_input(a,b,root,callee,site,texts)
    n,m=len(root),len(callee);h=(760+n+m+6+60+7)&~7
    hd=struct.unpack_from('<16sHHIQQQIHHHHHH',output);assert hd==(b'\x7fELF\x02\x01\x01'+b'\0'*9,1,183,1,0,0,h,0,64,0,0,64,7,5) and len(output)==h+448
    x=Elf(output,1);sn=760+n+m+6;note=sn+60
    assert set(x.by_name)=={'','.text','.rela.text','.symtab','.strtab','.shstrtab','.note.GNU-stack'} and x.sections==[(0,)*10,(1,1,6,0,64,576,0,0,16,0),(7,4,0,0,640,0,3,1,8,24),(18,2,0,0,640,120,4,3,8,24),(26,3,0,0,760,n+m+6,0,0,1,0),(34,3,0,0,sn,60,0,0,1,0),(44,1,0,0,note,0,0,0,1,0)] and not x.phdrs
    assert output[sn:note]==p.raw[p.by_name['.shstrtab'][1][4]:p.by_name['.shstrtab'][1][4]+60] and output[760:sn]==b'\0$x\0'+root.encode()+b'\0'+callee.encode()+b'\0' and output[note:h]==b'\0'*(h-note)
    assert list(struct.iter_unpack('<IBBHQQ',output[640:760]))==[(0,0,0,0,0,0),(0,3,0,1,0,0),(1,0,0,1,0,0),(4,0x12,0,1,0,288),(n+5,0x12,0,1,288,288)]
    assert set(x.defs)=={root,callee} and not x.relocs('.rela.text',x.symbols);l,r=x.body(root),x.body(callee)
    assert r==texts[1] and l[:site]==texts[0][:site] and l[site+4:]==texts[0][site+4:]
    w=struct.unpack_from('<I',l,site)[0];assert w>>26==37 and site+4*signed(w&0x3ffffff,26)==288
    return [l,r],{'caller':root,'callee':callee,'input_objects':source,'actual_resolved_object_sha256':sha(output),'actual_resolved_object_bytes':len(output),'actual_resolved_text_sha256':sha(l+r),'actual_CALL26_site':site,'actual_CALL26_displacement':288-site,'actual_nonrelocation_bytes_unchanged':572,'no_remaining_relocations_or_undefined_symbols':True}

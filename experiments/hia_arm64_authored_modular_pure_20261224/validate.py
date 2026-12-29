"""Independent actual ELF supplied-byte object and final static relocation binder."""
import hashlib,struct,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from experiments.hia_android_ndu_word_object_20261224.audit_link import Elf,signed
from tools.qualify_hia_android_arm64_scalar import elf_function
from hepta.hia_arm64_object_format import _elf as bind_closed_elf_geometry
sha=lambda b:hashlib.sha256(b).hexdigest()
def bind(a,b,root,callee,site,texts):
    p=Elf(a,1);q=Elf(b,1);assert set(p.by_name)=={'','.text','.rela.text','.symtab','.strtab','.shstrtab','.note.GNU-stack'} and not p.phdrs
    hd=struct.unpack_from('<16sHHIQQQIHHHHHH',a);sh=hd[6];assert hd==(b'\x7fELF\x02\x01\x01'+b'\0'*9,1,183,1,0,0,sh,0,64,0,0,64,7,5) and sh+448==len(a)
    n,m=len(root),len(callee);ss=496+n+m+6;nt=ss+60;assert sh==(nt+7)&~7 and p.sections==[(0,)*10,(1,1,6,0,64,288,0,0,16,0),(7,4,0,0,352,24,3,1,8,24),(18,2,0,0,376,120,4,3,8,24),(26,3,0,0,496,n+m+6,0,0,1,0),(34,3,0,0,ss,60,0,0,1,0),(44,1,0,0,nt,0,0,0,1,0)]
    assert a[nt:sh]==b'\0'*(sh-nt) and a[ss:nt]==b'\0.text\0.rela.text\0.symtab\0.strtab\0.shstrtab\0.note.GNU-stack\0' and a[496:ss]==b'\0$x\0'+root.encode()+b'\0'+callee.encode()+b'\0'
    syms=list(struct.iter_unpack('<IBBHQQ',a[376:496]));assert syms==[(0,0,0,0,0,0),(0,3,0,1,0,0),(1,0,0,1,0,0),(4,0x12,0,1,0,288),(n+5,0x12,0,0,0,0)]
    assert p.relocs('.rela.text',p.symbols)=={site:(283,callee,0)} and set(p.defs)=={root} and p.body(root)==texts[0] and struct.unpack_from('<I',texts[0],site)[0]==0x94000000
    assert [i for i in range(0,288,4) if struct.unpack_from('<I',texts[0],i)[0]>>26==37]==[site]
    assert set(q.defs)=={callee} and not q.relocs('.rela.text',q.symbols) and elf_function(b,callee,288)==texts[1] and bind_closed_elf_geometry(b,callee)[0]==texts[1]
    assert not any(struct.unpack_from('<I',texts[1],i)[0]>>26==37 for i in range(0,288,4))
    return [{'name':root,'sha256':sha(a),'size':len(a),'text_sha256':sha(texts[0]),'relocation':{'site':site,'type':283,'addend':0,'target':callee}}, {'name':callee,'sha256':sha(b),'size':len(b),'text_sha256':sha(texts[1]),'relocation':None}]
def link_bind(image,a,b,root,callee,site):
    p=Elf(image,2);u,v=Elf(a,1),Elf(b,1);x,y=u.body(root),v.body(callee);s,t=p.defs[root][0],p.defs[callee][0]
    z1=elf_function(image,root,288,executable=True);z2=elf_function(image,callee,288,executable=True)
    assert z2==y and z1[:site]==x[:site] and z1[site+4:]==x[site+4:] and t==s+288
    w=struct.unpack_from('<I',z1,site)[0];assert w>>26==37 and s+site+4*signed(w&0x3ffffff,26)==t
    return [z1,z2],{'caller':root,'callee':callee,'actual_call_site':site,'actual_call_displacement':t-s-site,'actual_relocation_type':283,'actual_nonrelocation_bytes_equal':572,'actual_callee_text_equal':True}

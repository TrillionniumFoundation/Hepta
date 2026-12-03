"""Fixed native scalar representation pack; three actual HIA algorithm leaves."""
from pathlib import Path
import struct
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_artifact_publication import document
from tools import generate_hia_background_optimizer_business_managed_packer as base
from tools import generate_hia_multiversion_image_packer as image
ROOT=Path(__file__).resolve().parents[1]
BRIDGE=bytes.fromhex('535541544155415641574883ec084989fc4989f74989d54889cd4d89c64c89cb4881fb004000000f82f20000004d85e40f84e90000004d85ed0f84e00000004d85f60f84d70000004c89e04c01f80f82cb0000004c89ea4801ea0f82bf0000004c89f14801d90f82b30000004939d473094939c50f82a50000004939cc73094939c60f82970000004939cd73094939d60f828900000049c7060000000049c74608000000004c89e74c89fe4c89ea4889e94d89f04989d9e80000000085c0745983f801742983f8027555498d7c2420be080000004c89ea4889e94d8b46184989d94d29c14d01f0e800000000eb23498dbe00010000498b76104c89ea4889e94d8b46184989d94d29c14d01f0e80000000089c049894608eb8c418b4608eb05b8fdffffff4883c408415f415e415d415c5d5bc3')
HOLES={'policy':184,'unicode':269,'binary64':232}
RELOCATIONS=()
EXPORT_SIZE=len(BRIDGE)
ROLES=('policy','unicode','binary64')
MAGIC=int.from_bytes(b'HIASRPK1','little')
def fixed_parts():
    strings=b'\0hia_native_scalar_repr\0'
    symbols=b''.join([bytes(24),struct.pack('<IBBHQQ',0,3,0,1,0,0),struct.pack('<IBBHQQ',1,18,0,1,0,EXPORT_SIZE)])
    relas=b''
    header=struct.pack('<16sHHIQQQIHHHHHH',b'\x7fELF\x02\x01\x01'+bytes(9),1,62,1,0,0,0,0,64,0,0,64,7,5)
    rows=[bytes(64)]
    for name,kind,flags,size,link,info,align,extent in [
        ('.text',1,6,0,0,0,16,0),('.rela.text',4,0,0,3,1,8,24),
        ('.symtab',2,0,len(symbols),4,2,8,24),('.strtab',3,0,len(strings),0,0,1,0),
        ('.shstrtab',3,0,len(image.SECTIONS),0,0,1,0),('.note.GNU-stack',1,0,0,0,0,1,0)]:
        rows.append(struct.pack('<IIQQQQIIQQ',image.SECTIONS.index(name.encode()+b'\0'),kind,flags,0,0,size,link,info,align,extent))
    return header+BRIDGE,relas,symbols,strings,b''.join(rows)
def apply(function,*args):
    changes={'BRIDGE':BRIDGE,'HOLES':HOLES,'RELOCATIONS':RELOCATIONS,'EXPORT_SIZE':EXPORT_SIZE,'ROLES':ROLES,'MAGIC':MAGIC,'fixed_parts':fixed_parts}
    old={k:getattr(base,k)for k in changes}
    try:
        for k,v in changes.items():setattr(base,k,v)
        return function(*args)
    finally:
        for k,v in old.items():setattr(base,k,v)
def source_program():
    return apply(base.source_program)
def reference_object(flats):
    return apply(base.reference_object,flats)
def main():
    tree=document(source_program(),'native_scalar_repr_packer')
    target=ROOT/'examples/hia_bootstrap/native_scalar_repr_packer.hepta'
    target.write_text(render_assembly(tree))
    print(target.name,target.stat().st_size,len(tree['functions']),sum(len(f['blocks'])for f in tree['functions']),sum(len(b['ops'])for f in tree['functions']for b in f['blocks']),flush=True)
if __name__=='__main__':main()

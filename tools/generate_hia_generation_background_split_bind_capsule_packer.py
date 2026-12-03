"""Fixed native BG binder and two installed product captures.

Five actual HIA policy leaves are recorded explicitly. Fixed parent imports
share the sole Value, SHA, mapping and complete stable-file native entries.
"""
from pathlib import Path
import struct
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_artifact_publication import document
from tools import generate_hia_multiversion_image_packer as common
from tools import generate_hia_multiversion_prepare_build_packer as generic
from tools import generate_hia_generation_background_rank_bind_capsule_packer as retained
from tools import generate_hia_program_llvm_engine_binding_packer as fd
ROOT=Path(__file__).resolve().parents[1]
MAGIC=int.from_bytes(b'HIAGBCP3','little')
ROLES=('bind','catalog','proof','proof_catalog','fd_loader')
OUTER=bytes.fromhex('535541544155415641574881eca80000004989fc4989f74989d54889cd4d89c64c89cb4d85e40f84910400004d85ed0f84880400004d85f60f847f04000049f7c6070000000f85720400004981ff80000000740d4981ffc00000000f855c0400004881fd000030000f824f0400004881fb000800000f85420400004c89e04c01f80f823604000048898424800000004c89e84801e80f822204000048898424880000004c89f04801d80f820e04000048898424900000004c3ba42488000000730e4c3bac24800000000f82ee0300004c3ba42490000000730e4c3bb424800000000f82d60300004c3bac2490000000730e4c3bb424880000000f82be03000048c70424000000004c897424084c896424104c896c241849c78580002000000000004d89b500022000488d05d1feffff49898508022000488d050000000049898510022000488d050000000049898518022000488d050000000049898520022000488d050000000049898528022000488d050000000049898530022000488d050000000049898538022000488d0500000000498985400220004c89e74c89fe4c89ea4889e94d89f04989d9e80000000085c00f84fd02000083f8010f849502000083f802746083f803746f83f807747983f8040f84f400000083f80a0f84f200000083f80b0f841601000083f80c0f84ae01000083f80d0f84d601000083f80e0f840202000083f80f0f841f02000083f8100f845901000083f8110f8418010000e99802000031c0b901000000f0410fb14e40f390e96f02000049c746400000000031c0e960020000498b8d200020004885c97471498b95000020004883fa030f8758020000498bb508002000480334d40f82470200004885f60f843e0200004889f04801c80f8232020000498b95100020004883fa030f8721020000498bbd1800200048033cd40f82100200004885ff0f84070200004889f84801c80f82fb010000fcf3a431c0e9dc01000031c0e9d5010000498dbd00102000be80000000498d9500402000b9004002004d89f041b900080000e80000000089c0e9a8010000498dbd00102000be80000000498d9500402000b9000002004d8b85200420004981c00010000041b900009001e80000000089c0e970010000498dbd00102000be80000000498d9500402000b9000002004d8b85200420004981c00000b00141b900009001e80000000089c0e938010000498dbd00102000be80000000498d9500402000b9000002004d8b857005200041b900008000e80000000089c0e907010000498dbd00102000be80000000498d9500402000b9002000004d8d860002000041b900010000e80000000089c0e9d6000000498dbd00102000498bb500002000498d9500402000b9004000004d8b852004200041b90002000041ff95c004200089c0e9a10000004c89e74c89fe4c89eab9000020004d8b852004200041b90002000041ff95b804200089c0eb7b4c89e7be800000004c89eab9000010004d8b852004200041b90002000041ff95c804200089c0eb534d8b950800200031c9498b84cd100020004d89d34183e3034a0304dc488944cc2049c1ea02ffc183f90672dd488b7c2420488b742428488b5424304c8b5424384c8b4424404c8b4c2448498b85000020000f0549898588002000e9e4fcffff418b85d8002000eb05b8fdffffff4881c4a8000000415f415e415d415c5d5bc3')
OUTER_HOLES={'root_address': 313, 'value_address': 327, 'global_address': 341, 'loader_address': 355, 'finalizer_address': 369, 'sidecar_address': 383, 'proof_address': 397, 'policy': 427, 'global_call': 757, 'loader_call': 813, 'rank_loader_call': 869, 'proof_call': 918, 'value_call': 967}
LOADER=fd.OUTER;LOADER_HOLES=fd.OUTER_HOLES
LOADER_RELOCATIONS=tuple(tuple(x)for x in fd.OUTER_RELOCATIONS)
PROOF=retained.PROOF;PROOF_HOLES=retained.PROOF_HOLES
PROOF_RELOCATIONS=retained.PROOF_RELOCATIONS
raw=bytearray(OUTER);raw.extend(bytes((-len(raw))%16));LOADER_AT=len(raw);raw.extend(LOADER)
for name in ('loader_address','loader_call','rank_loader_call'):
    off=OUTER_HOLES[name];struct.pack_into('<i',raw,off,LOADER_AT-off-4)
raw.extend(bytes((-len(raw))%16));PROOF_AT=len(raw);raw.extend(PROOF)
for name in ('proof_address','proof_call'):
    off=OUTER_HOLES[name];struct.pack_into('<i',raw,off,PROOF_AT-off-4)
BRIDGE=bytes(raw)
HOLES=dict(bind=[OUTER_HOLES['policy']],catalog=[LOADER_AT+LOADER_HOLES['catalog']],
 proof=[PROOF_AT+PROOF_HOLES['policy']],proof_catalog=[PROOF_AT+PROOF_HOLES['catalog']],
 fd_loader=[LOADER_AT+LOADER_HOLES['policy']])
FIXED_HOLES=dict(owner=[OUTER_HOLES['root_address']],
 sidecar_entry=[OUTER_HOLES['sidecar_address']],
 values=[OUTER_HOLES['value_address'],OUTER_HOLES['value_call']],
 global_entry=[OUTER_HOLES['global_address'],OUTER_HOLES['global_call']],
 finalizer=[OUTER_HOLES['finalizer_address']],
 stable=[LOADER_AT+LOADER_HOLES['stable'],PROOF_AT+PROOF_HOLES['stable']],
 sha=[LOADER_AT+LOADER_HOLES['sha'],PROOF_AT+PROOF_HOLES['sha']],
 mapping=[LOADER_AT+LOADER_HOLES['mapping']])
DYNAMIC_RELOCATIONS=tuple((LOADER_AT+at,name)for at,name in LOADER_RELOCATIONS)+tuple((PROOF_AT+at,name)for at,name in PROOF_RELOCATIONS)
IMPORTS=('dlopen','dlsym','dlclose',*('hia_bg_'+name for name in FIXED_HOLES))
RELOCATIONS=DYNAMIC_RELOCATIONS+tuple((at,'hia_bg_'+name)for name,holes in FIXED_HOLES.items()for at in holes)
assert all(BRIDGE[at:at+4]==bytes(4)for holes in HOLES.values()for at in holes)
assert all(BRIDGE[at:at+4]==bytes(4)for holes in FIXED_HOLES.values()for at in holes)
def fixed_parts():
    strings=bytearray(b'\0');positions={}
    for name in ('hia_generation_background_bind',*IMPORTS):
        positions[name]=len(strings);strings.extend(name.encode()+b'\0')
    symbols=[bytes(24),struct.pack('<IBBHQQ',0,3,0,1,0,0),struct.pack('<IBBHQQ',positions['hia_generation_background_bind'],18,0,1,0,len(OUTER))]
    symbols.extend(struct.pack('<IBBHQQ',positions[name],16,0,0,0,0)for name in IMPORTS);symbols=b''.join(symbols)
    relas=b''.join(struct.pack('<QQq',at,((3+IMPORTS.index(name))<<32)|4,-4)for at,name in RELOCATIONS)
    header=struct.pack('<16sHHIQQQIHHHHHH',b'\x7fELF\x02\x01\x01'+bytes(9),1,62,1,0,0,0,0,64,0,0,64,7,5)
    rows=[bytes(64)]
    for name,kind,flags,size,link,info,align,extent in [
      ('.text',1,6,0,0,0,16,0),('.rela.text',4,0,len(relas),3,1,8,24),
      ('.symtab',2,0,len(symbols),4,2,8,24),('.strtab',3,0,len(strings),0,0,1,0),
      ('.shstrtab',3,0,len(common.SECTIONS),0,0,1,0),('.note.GNU-stack',1,0,0,0,0,1,0)]:
        rows.append(struct.pack('<IIQQQQIIQQ',common.SECTIONS.index(name.encode()+b'\0'),kind,flags,0,0,size,link,info,align,extent))
    return header+BRIDGE,relas,symbols,bytes(strings),b''.join(rows)
def source_program():
    values=dict(ROLES=ROLES,MAGIC=MAGIC,BRIDGE=BRIDGE,HOLES=HOLES,fixed_parts=fixed_parts)
    saved={name:getattr(generic,name)for name in values}
    try:
        for name,value in values.items():setattr(generic,name,value)
        source=generic.source_program()
    finally:
        for name,value in saved.items():setattr(generic,name,value)
    for old,new in [('length(s)<48','length(s)<56'),('uint(s,8,8)!=4','uint(s,8,8)!=5'),
      ('total=48','total=56'),('while count<4:','while count<5:'),('at=48','at=56'),
      ('while i<4:','while i<5:'),('if i!=3:','if i!=4:'),
      ('get(w,256)-64>16777216','get(w,256)-64>4194304')]:
        assert old in source,old
        source=source.replace(old,new)
    return source
def reference_object(parts):
    if len(parts)!=5 or any(not part or len(part)>4194304 for part in parts):raise ValueError('five bounded HIA policy leaves')
    prefix,relas,symbols,strings,sections=fixed_parts();raw=bytearray(prefix)
    for role,part in zip(ROLES,parts):
        raw.extend(bytes((-len(raw))%16))
        for at in HOLES[role]:struct.pack_into('<i',raw,64+at,len(raw)-64-at-4)
        raw.extend(part)
    n=len(raw)-64
    if n>4194304:raise ValueError('original four MiB physical capsule bound')
    raw.extend(bytes((-len(raw))%8));offsets=[]
    for data in(relas,symbols,strings,common.SECTIONS):offsets.append(len(raw));raw.extend(data)
    offsets.append(len(raw));raw.extend(bytes((-len(raw))%8));sh=len(raw);raw.extend(sections)
    struct.pack_into('<Q',raw,40,sh);struct.pack_into('<QQ',raw,sh+88,64,n)
    for i,at in enumerate(offsets,2):struct.pack_into('<Q',raw,sh+64*i+24,at)
    return bytes(raw)
def main():
    name='generation_background_split_bind_capsule_packer'
    d=document(source_program(),name)
    assert len(d['functions'])<=128 and all(len(f['blocks'])<256 for f in d['functions'])
    assert sum(len(f['blocks'])for f in d['functions'])<=1536
    assert sum(len(b['ops'])for f in d['functions']for b in f['blocks'])<=8192
    p=ROOT/'examples/hia_bootstrap'/(name+'.hepta');p.write_text(render_assembly(d))
    print(p.name,p.stat().st_size,len(d['functions']),sum(len(f['blocks'])for f in d['functions']),
      sum(len(b['ops'])for f in d['functions']for b in f['blocks']),flush=True)
if __name__=='__main__':main()

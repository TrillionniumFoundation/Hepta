"""Native whole-module ELF/Mach-O author for original closed hosted module profile."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import ast,hashlib,json,sys
from pathlib import Path
R,O=map(lambda x:Path(x).resolve(),sys.argv[1:3]);sys.path.insert(0,str(R))
import subprocess
HEAD="93b90a8ec31ecfa0c1a95a1e2ff2e584f5b00ede"
TREE="4d6578c2aa6a3df253e675e6d3f53898c654e53b"
assert subprocess.check_output(["git","-C",str(R),"rev-parse",HEAD+"^{tree}"]).decode().strip()==TREE
ident={"source_head":HEAD,"tree":TREE}
from hepta.hia_agent_assembly import render_assembly,assemble_program
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
def literal(path,sha):
 raw=(R/path).read_bytes();assert hashlib.sha256(raw).hexdigest()==sha
 return next(ast.literal_eval(n.value) for n in ast.parse(raw).body if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id=='SOURCE' for x in n.targets))
M2=literal('experiments/hia_arm64_native_named_multiexport_elf_20261224/author.py','4e0609dd2ea3f02998867e436665f1110fd39af9f97f254c53e52d3f01abd115')
OLD=literal('tools/generate_hia_arm64_object_container.py','598882f3bef287b6ff660fbef1c1d54b22dbf5855e9184992603cb1d70ede47f')
MAGIC=int.from_bytes(b'HIAMODO1','little');ABI=0xfffffffd
# Preserve M2 lexical/rank/ELF field algorithm with separate module profile.
# Add exact actual per-symbol offsets, new module bounds derived from original
# 8*2464 maximum original hosted text (not widened ordinary writer bounds).
prefix,tail=M2.split('    sym=(64+text+7)&18446744073709551608\n',1)
elf,comparison=tail.split('def valid(',1)
prefix=prefix.replace('length(s)>4832','length(s)>20992').replace('length(o)!=4104','length(o)!=65544')
prefix=prefix.replace('if word(s,0)!=MAGIC or word(s,8)!=1:', 'if word(s,0)!=MAGIC:\n        return ABI\n    command=word(s,8)\n    if command!=1 and command!=2:')
prefix=prefix.replace('n>16','n>8').replace('text>2464','text>19712').replace('if al!=16 and al!=32 and al!=64:','if al!=16:')
prefix=prefix.replace('16*n','24*n').replace('16*i','24*i').replace('16*j','24*j')
prefix=prefix.replace('size<4 or size>text-total', 'size<4 or size>2464 or size>text-total')
prefix=prefix.replace('        if valid(s,start+nt,nl)==0:', '        if word(s,80+24*i)!=total:\n            return ABI\n        if valid(s,start+nt,nl)==0:')
prefix=prefix.replace('if valid(s,start+nt,nl)==0:', 'if valid(s,start+nt,nl)==0 or reserved(s,start+nt,nl)!=0:')
prefix+='''    if command==2:
        return macho_module(s,o,w,n,text,namebytes)
    return elf_module(s,o,w,n,text,namebytes)
def elf_module(s:readbuf,o:mutbuf,w:mutbuf,n:u64,text:u64,namebytes:u64)->u32:
    start=64+24*n
    al=16
    sym=(64+text+7)&18446744073709551608
'''
elf=elf.replace('extent>4096','extent>65536').replace('16*i','24*i').replace('16*j','24*j')
MACHO='''
def macho_module(s:readbuf,o:mutbuf,w:mutbuf,n:u64,text:u64,namebytes:u64)->u32:
    start=64+24*n
    symbol_at=(320+text+7)&18446744073709551608
    strings_at=symbol_at+16*n
    strsize=1+namebytes+2*n
    extent=strings_at+strsize
    if extent>65536:
        return ABI
    i=0
    while i<extent:
        store(o,8+i,0)
        i=i+1
    field(o,0,0xfeedfacf,4)
    field(o,4,0x0100000c,4)
    field(o,12,1,4)
    field(o,16,4,4)
    field(o,20,280,4)
    field(o,32,0x19,4)
    field(o,36,152,4)
    field(o,64,text,8)
    field(o,72,320,8)
    field(o,80,text,8)
    field(o,88,7,4)
    field(o,92,7,4)
    field(o,96,1,4)
    field(o,104,0x747865745f5f,6)
    field(o,120,0x545845545f5f,6)
    field(o,144,text,8)
    field(o,152,320,4)
    field(o,156,4,4)
    field(o,160,symbol_at,4)
    field(o,168,0x80000400,4)
    field(o,184,0x32,4)
    field(o,188,24,4)
    field(o,192,1,4)
    field(o,196,851968,4)
    field(o,208,2,4)
    field(o,212,24,4)
    field(o,216,symbol_at,4)
    field(o,220,n,4)
    field(o,224,strings_at,4)
    field(o,228,strsize,4)
    field(o,232,11,4)
    field(o,236,80,4)
    field(o,252,n,4)
    field(o,256,n,4)
    copy(s,o,start+namebytes,320,text)
    i=0
    np=start
    total=0
    while i<n:
        nl=word(s,64+24*i)
        size=word(s,72+24*i)
        rank=0
        nameoff=1
        other=start
        j=0
        while j<n:
            ml=word(s,64+24*j)
            if cmp(s,other,ml,np,nl)==1:
                rank=rank+1
                nameoff=nameoff+ml+2
            other=other+ml
            j=j+1
        symrow=symbol_at+16*rank
        field(o,symrow,nameoff,4)
        field(o,symrow+4,15,1)
        field(o,symrow+5,1,1)
        field(o,symrow+8,total,8)
        field(o,strings_at+nameoff,95,1)
        copy(s,o,np,strings_at+nameoff+1,nl)
        np=np+nl
        total=total+size
        i=i+1
    put(o,0,extent,8)
    put(w,0,8+extent,8)
    return 0
'''
RESERVED="""def reserved(s:readbuf,at:u64,n:u64)->u64:
    if n>=2:
        if byte(s,at)==95 and byte(s,at+1)==95:
            return 1
    if n>7:
        return 0
    wordval=0
    i=0
    while i<n:
        wordval=wordval|(byte(s,at+i)<<(i*8))
        i=i+1
"""+''.join(f'    if n=={len(x)} and wordval=={int.from_bytes(x.encode(),"little")}:\n        return 1\n' for x in ('main','start','_start','_init','_fini','abort','calloc','malloc','free','memcpy','memmove','memset'))+"    return 0\n"

# Compact separate source: historical B3 original 16 block/edge argument cap.
# Split geometry/header/rank/symbol/footer into small functions, no limit change.
COMPACT='''
def elf_module(s:readbuf,o:mutbuf,w:mutbuf,n:u64,text:u64,namebytes:u64)->u32:
    sym=(64+text+7)&18446744073709551608
    strs=sym+24*(n+3)
    headers=(strs+4+namebytes+n+60+7)&18446744073709551608
    extent=headers+448
    if extent>65536:
        return ABI
    clear_object(o,extent)
    elf_header(s,o,n,text,namebytes)
    elf_symbols(s,o,n,text)
    elf_footer(o,n,text,namebytes)
    put(o,0,extent,8)
    put(w,0,8+extent,8)
    return 0
def clear_object(o:mutbuf,extent:u64)->u64:
    i=0
    while i<extent:
        store(o,8+i,0)
        i=i+1
    return 0
def elf_header(s:readbuf,o:mutbuf,n:u64,text:u64,namebytes:u64)->u64:
    sym=(64+text+7)&18446744073709551608
    strs=sym+24*(n+3)
    headers=(strs+4+namebytes+n+60+7)&18446744073709551608
    field(o,0,0x00010102464c457f,8)
    field(o,16,1,2)
    field(o,18,183,2)
    field(o,20,1,4)
    field(o,40,headers,8)
    field(o,52,64,2)
    field(o,58,64,2)
    field(o,60,7,2)
    field(o,62,5,2)
    copy(s,o,64+24*n+namebytes,64,text)
    field(o,sym+28,3,1)
    field(o,sym+30,1,2)
    field(o,sym+48,1,4)
    field(o,sym+54,1,2)
    field(o,strs+1,0x7824,2)
    return 0
def name_rank(s:readbuf,n:u64,np:u64,nl:u64,command:u64)->u64:
    rank=0
    nameoff=4
    extra=1
    if command==2:
        nameoff=1
        extra=2
    other=64+24*n
    j=0
    while j<n:
        ml=word(s,64+24*j)
        if cmp(s,other,ml,np,nl)==1:
            rank=rank+1
            nameoff=nameoff+ml+extra
        other=other+ml
        j=j+1
    return (nameoff<<8)|rank
def elf_symbols(s:readbuf,o:mutbuf,n:u64,text:u64)->u64:
    sym=(64+text+7)&18446744073709551608
    strs=sym+24*(n+3)
    i=0
    np=64+24*n
    total=0
    while i<n:
        nl=word(s,64+24*i)
        size=word(s,72+24*i)
        pos=name_rank(s,n,np,nl,1)
        rank=pos&255
        nameoff=pos>>8
        symrow=sym+24*(3+rank)
        field(o,symrow,nameoff,4)
        field(o,symrow+4,18,1)
        field(o,symrow+6,1,2)
        field(o,symrow+8,total,8)
        field(o,symrow+16,size,8)
        copy(s,o,np,strs+nameoff,nl)
        np=np+nl
        total=total+size
        i=i+1
    return 0
def elf_footer(o:mutbuf,n:u64,text:u64,namebytes:u64)->u64:
    sym=(64+text+7)&18446744073709551608
    strs=sym+24*(n+3)
    strsize=4+namebytes+n
    names=strs+strsize
    note=names+60
    headers=(note+7)&18446744073709551608
    section_names(o,names)
    section(o,headers+64,1,1,6,64,text,0,0,16,0)
    section(o,headers+128,7,4,0,sym,0,3,1,8,24)
    section(o,headers+192,18,2,0,sym,24*(n+3),4,3,8,24)
    section(o,headers+256,26,3,0,strs,strsize,0,0,1,0)
    section(o,headers+320,34,3,0,names,60,0,0,1,0)
    section(o,headers+384,44,1,0,note,0,0,0,1,0)
    return 0
def macho_module(s:readbuf,o:mutbuf,w:mutbuf,n:u64,text:u64,namebytes:u64)->u32:
    symbol_at=(320+text+7)&18446744073709551608
    strings_at=symbol_at+16*n
    extent=strings_at+1+namebytes+2*n
    if extent>65536:
        return ABI
    clear_object(o,extent)
    macho_header(s,o,n,text,namebytes)
    macho_symbols(s,o,n,text)
    put(o,0,extent,8)
    put(w,0,8+extent,8)
    return 0
def macho_header(s:readbuf,o:mutbuf,n:u64,text:u64,namebytes:u64)->u64:
    symbol_at=(320+text+7)&18446744073709551608
    strings_at=symbol_at+16*n
    strsize=1+namebytes+2*n
    field(o,0,0xfeedfacf,4)
    field(o,4,0x0100000c,4)
    field(o,12,1,4)
    field(o,16,4,4)
    field(o,20,280,4)
    field(o,32,0x19,4)
    field(o,36,152,4)
    field(o,64,text,8)
    field(o,72,320,8)
    field(o,80,text,8)
    field(o,88,7,4)
    field(o,92,7,4)
    field(o,96,1,4)
    field(o,104,0x747865745f5f,6)
    field(o,120,0x545845545f5f,6)
    field(o,144,text,8)
    field(o,152,320,4)
    field(o,156,4,4)
    field(o,160,symbol_at,4)
    field(o,168,0x80000400,4)
    field(o,184,0x32,4)
    field(o,188,24,4)
    field(o,192,1,4)
    field(o,196,851968,4)
    field(o,208,2,4)
    field(o,212,24,4)
    field(o,216,symbol_at,4)
    field(o,220,n,4)
    field(o,224,strings_at,4)
    field(o,228,strsize,4)
    field(o,232,11,4)
    field(o,236,80,4)
    field(o,252,n,4)
    field(o,256,n,4)
    copy(s,o,64+24*n+namebytes,320,text)
    return 0
def macho_symbols(s:readbuf,o:mutbuf,n:u64,text:u64)->u64:
    symbol_at=(320+text+7)&18446744073709551608
    strings_at=symbol_at+16*n
    i=0
    np=64+24*n
    total=0
    while i<n:
        nl=word(s,64+24*i)
        size=word(s,72+24*i)
        pos=name_rank(s,n,np,nl,2)
        rank=pos&255
        nameoff=pos>>8
        symrow=symbol_at+16*rank
        field(o,symrow,nameoff,4)
        field(o,symrow+4,15,1)
        field(o,symrow+5,1,1)
        field(o,symrow+8,total,8)
        field(o,strings_at+nameoff,95,1)
        copy(s,o,np,strings_at+nameoff+1,nl)
        np=np+nl
        total=total+size
        i=i+1
    return 0
'''
SOURCE=prefix.split('def elf_module(',1)[0]+COMPACT+'def valid('+comparison+'\n'+RESERVED

nodes=ast.parse(SOURCE).body+[n for n in ast.parse(OLD).body if n.name in ('section','section_names','copy','field','put','word')]
class Expand(ast.NodeTransformer):
 def visit_Name(self,node):
  q={'ABI':ABI,'MAGIC':MAGIC};return ast.copy_location(ast.Constant(q[node.id]),node) if node.id in q else node
nodes=ast.fix_missing_locations(Expand().visit(ast.Module(body=nodes,type_ignores=[]))).body
names={n.name:'f'+str(i) for i,n in enumerate(nodes)};sig={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);func=[]
for n in nodes:
 b=Builder(n,names,sig,total);b.statements(n.body);func.append({'name':names[n.name],'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
doc=compact_authoring_cfg({'schema':'hepta.hia.program.v8','module':'native_hosted_arm64_module_container_compact16','functions':func})
assert all(len(f['params'])<=16 and all(len(b['params'])<=16 for b in f['blocks']) for f in doc['functions']);assert not O.exists();raw=render_assembly(doc).encode();O.write_bytes(raw);p=assemble_program(raw);assert subprocess.check_output(["git","-C",str(R),"rev-parse",HEAD+"^{tree}"]).decode().strip()==TREE
print(json.dumps({'source_sha256':hashlib.sha256(raw).hexdigest(),'core_sha256':p.sha256,'source_identity':ident},sort_keys=True))

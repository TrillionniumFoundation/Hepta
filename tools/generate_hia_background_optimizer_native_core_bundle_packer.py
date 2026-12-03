"""Independent BG core DSO: forty inputs, fifty-six actual algorithm leaves.

Rank is a separately loaded native product. This packer cannot accept any rank
body or fill the rank table entry; NI3 fills it from native loader custody.
"""
from pathlib import Path
import ast,struct,types
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_artifact_publication import document
from tools import generate_hia_background_optimizer_native_bundle_packer as original
from tools import generate_hia_background_optimizer_native_rank_context_packer as context
from tools import hia_background_managed_value_source as M
ROOT=Path(__file__).resolve().parents[1]
ROLES=tuple(name for name in original.ROLES if not name.startswith('rank_'))
assert len(ROLES)==40
MAGIC=int.from_bytes(b'HIABGBP3','little');HEADER=16+8*len(ROLES)
IMPORTS=original.IMPORTS;EXPORTS=original.EXPORTS
OBJECT_MASK=sum(1<<i for i,name in enumerate(ROLES)if name not in original.BARE)
BRIDGE=(b'\xe9'+bytes(15))*4
def run(fn,*args):
    values=dict(ROLES=ROLES,MAGIC=MAGIC,HEADER=HEADER,OBJECT_MASK=OBJECT_MASK,
                BRIDGE=BRIDGE,context=context,rank=types.SimpleNamespace(HOLES={}))
    saved={name:getattr(original,name)for name in values}
    try:
        for name,value in values.items():setattr(original,name,value)
        return fn(*args)
    finally:
        for name,value in saved.items():setattr(original,name,value)
def source_program():
    source=run(original.source_program)
    assert '!=61' in source and 'while i<61:' in source
    source=source.replace('!=61','!=40').replace('while i<61:','while i<40:')
    hole=context.REAPER_HOLE
    publicslot=1536+8*ROLES.index('public');contextslot=512+8*ROLES.index('context')
    source=M.replace(source,'    emit_relocations(s,o,w)',
        f'    write(o,context_at+{hole},get(w,{publicslot})+544-context_at-{hole+4},4)\n    emit_relocations(s,o,w)')
    node=next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef)and n.name=='fixed_holes')
    body=ast.get_source_segment(source,node)
    check=f'    if uint(s,get(w,{contextslot})+{hole-1},1)!=232 or uint(s,get(w,{contextslot})+{hole},4)!=0:\n        return 0\n'
    check+=f'    if uint(s,get(w,{contextslot})+{context.EMPTY_RANK_AT},7)!={int.from_bytes(context.EMPTY_RANK_BYTES,"little")}:\n        return 0\n'
    assert body.count('    return 1')==1
    return M.replace_def(source,'fixed_holes',body.replace('    return 1',check+'    return 1'))
def reference_object(parts):
    if len(parts)!=40 or any(not p or len(p)>4194304 for p in parts):raise ValueError('forty bounded actual inputs')
    bodies=[];relocations=[]
    for i,p in enumerate(parts):
        body,rels=original.inspect_object(p)if OBJECT_MASK>>i&1 else(p,[])
        bodies.append(body);relocations.append(rels)
    ctx=bodies[ROLES.index('context')]
    for off in context.TABLE_HOLES.values():
        if ctx[off-3:off]!=b'\x48\x8d\x05'or ctx[off:off+4]!=bytes(4):raise ValueError('fixed table hole')
    if ctx[context.EMPTY_RANK_AT:context.EMPTY_RANK_AT+7]!=context.EMPTY_RANK_BYTES:raise ValueError('rank must be native-bound')
    if ctx[context.REAPER_HOLE-1]!=232 or ctx[context.REAPER_HOLE:context.REAPER_HOLE+4]!=bytes(4):raise ValueError('fixed reaper hole')
    out=bytearray(original.ELF_HEADER+BRIDGE);starts=[]
    for body in bodies:
        out.extend(bytes((-len(out))%16));starts.append(len(out));out.extend(body)
    textn=len(out)-64
    if textn>16777216:raise ValueError('original text bound')
    targets=[starts[ROLES.index('public')],starts[ROLES.index('context')],starts[ROLES.index('public')]+528,starts[ROLES.index('registry')]]
    for (_,off),target in zip(EXPORTS,targets):struct.pack_into('<i',out,64+off+1,target-(64+off+5))
    at=starts[ROLES.index('context')]
    for name,hole in context.TABLE_HOLES.items():struct.pack_into('<i',out,at+hole,starts[ROLES.index(name)]-at-hole-4)
    struct.pack_into('<i',out,at+context.REAPER_HOLE,starts[ROLES.index('public')]+544-at-context.REAPER_HOLE-4)
    out.extend(bytes((-len(out))%8));relat=len(out)
    for start,rels in zip(starts,relocations):
        for off,name in rels:out.extend(struct.pack('<QQq',start-64+off,((6+IMPORTS.index(name))<<32)|4,-4))
    symbols,strings,sections=original.fixed_metadata()
    symat=len(out);out.extend(symbols);strat=len(out);out.extend(strings)
    namesat=len(out);out.extend(original.base.SECTIONS);noteat=len(out)
    out.extend(bytes((-len(out))%8));sh=len(out);out.extend(sections)
    struct.pack_into('<Q',out,40,sh)
    for i,off,n in [(1,64,textn),(2,relat,symat-relat),(3,symat,len(symbols)),(4,strat,len(strings)),(5,namesat,len(original.base.SECTIONS)),(6,noteat,0)]:
        struct.pack_into('<QQ',out,sh+64*i+24,off,n)
    return bytes(out)
def main():
    name='background_optimizer_native_core_bundle_packer'
    d=document(source_program(),name)
    assert len(d['functions'])<=128 and all(len(f['blocks'])<256 for f in d['functions'])
    assert sum(len(f['blocks'])for f in d['functions'])<=1536
    assert sum(len(b['ops'])for f in d['functions']for b in f['blocks'])<=8192
    p=ROOT/'examples/hia_bootstrap'/(name+'.hepta');p.write_text(render_assembly(d))
    print(p.name,p.stat().st_size,len(d['functions']),sum(len(f['blocks'])for f in d['functions']),
          sum(len(b['ops'])for f in d['functions']for b in f['blocks']),flush=True)
if __name__=='__main__':main()

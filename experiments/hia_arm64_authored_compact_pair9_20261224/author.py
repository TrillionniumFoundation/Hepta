"""Explicit native HCFG6405 compact pair9 internal body; fixed original geometry."""
import ast,hashlib,importlib.util,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
MAGIC=int.from_bytes(b'HCFG6405','little');ABI=0xfffffffd
BASE=HERE.parent/'hia_arm64_authored_unified_pure_20261224/author.py'
assert hashlib.sha256(BASE.read_bytes()).hexdigest()=='bfdd6e2fb306ff879bb9ccc930d97cc55b2fbee3b90cea5b272a20bbce755cf3'
EXTRA=r'''
def pair_shape(s:readbuf,nf:u64,f:u64) -> u64:
    if f == 0 or word(s,32+f*48+8) != 1 or word(s,32+f*48+16) != 9 or word(s,32+f*48+24) != 0 or word(s,32+f*48+32) != 2:
        return 0
    b = block_at(nf,word(s,32+f*48))
    if word(s,b) != 9 or word(s,b+8) != 4 or word(s,b+16) != 1 or word(s,b+24) != 10 or word(s,b+32) != 12:
        return 0
    rec = b+208
    if word(s,rec) != 3 or word(s,rec+8) != 8 or word(s,rec+16) != 1:
        return 0
    rec = rec+128
    if word(s,rec) != 2 or word(s,rec+8) != 9 or word(s,rec+16) != 4:
        return 0
    rec = rec+128
    if word(s,rec) != 2 or word(s,rec+8) != 0 or word(s,rec+16) != 7:
        return 0
    rec = rec+128
    if word(s,rec) != 3 or word(s,rec+8) != 11 or word(s,rec+16) != 6:
        return 0
    return 1

def pair_reg(slot:u64) -> u64:
    if slot < 8:
        return slot
    return slot+1

def pair_emit(s:readbuf,o:mutbuf,nf:u64,f:u64,at:u64) -> u64:
    b = block_at(nf,word(s,32+f*48))
    emit(o,at,0xf94003e9)
    at = at+4
    i = 0
    while i < 4:
        rec = b+208+i*128
        op = word(s,rec)
        a = pair_reg(word(s,rec+8))
        c = pair_reg(word(s,rec+16))
        dst = pair_reg(9+i)
        k = 0x8b000000
        if op == 3:
            k = 0xcb000000
        emit(o,at,k | (c << 16) | (a << 5) | dst)
        at = at+4
        i = i+1
    emit(o,at,0xaa0003e0 | (pair_reg(word(s,b+24)) << 16))
    emit(o,at+4,0xaa0003e1 | (pair_reg(word(s,b+32)) << 16))
    emit(o,at+8,0xd65f03c0)
    return 0
'''
def document():
    spec=importlib.util.spec_from_file_location('original_unified_author',BASE);old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
    # New author adds an exact preflight and a separate selected internal
    # entry. Existing lowerer and verifier source are never edited.
    source=old.SOURCE
    anchor='    size = nf*64+nb*416\n';assert source.count(anchor)==1
    pre='    count_compact = 0\n    f = 0\n    while f < nf:\n        if pair_shape(s,nf,f) == 1:\n            count_compact = count_compact+1\n        f = f+1\n    if count_compact != 1:\n        return ABI\n'
    source=source.replace(anchor,pre+anchor,1)
    a=source.index('        emit(o,at,0xd10283ff)');b=source.index('        f = f+1\n    put(o,0,size,8)',a);orig=source[a:b];assert 'emit_block(s,o,b,nf,f' in orig
    source=source[:a]+'        if pair_shape(s,nf,f) == 1:\n            pair_emit(s,o,nf,f,at)\n        else:\n'+''.join('    '+line+'\n' for line in orig.splitlines())+source[b:]
    class Expand(ast.NodeTransformer):
        def visit_Name(self,node):
            vals={'ABI':ABI,'MAGIC':MAGIC};return ast.copy_location(ast.Constant(vals[node.id]),node) if node.id in vals else node
    body=ast.parse(source+EXTRA).body+[n for n in ast.parse(old.old.old.old.SOURCE).body if n.name in {'valid_word','valid_cond','bword','ldr_slot','str_slot','emit','put','word'}]
    nodes=ast.fix_missing_locations(Expand().visit(ast.Module(body=body,type_ignores=[]))).body;names={n.name:'f'+str(i) for i,n in enumerate(nodes)};sig={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);fs=[]
    for n in nodes:
        b=Builder(n,names,sig,total);b.statements(n.body);fs.append({'name':names[n.name],'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
    return compact_authoring_cfg({'schema':'hepta.hia.program.v8','module':'arm64_authored_compact_pair9','functions':fs})
if __name__=='__main__':Path(sys.argv[1]).write_text(render_assembly(document()))

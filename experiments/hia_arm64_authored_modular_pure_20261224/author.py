"""Explicit native HIA two-object lowering and one CALL26 ELF writer; old profiles unchanged."""
import ast,hashlib,importlib.util,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
from tools import generate_hia_arm64_object_container as oc
BASE=HERE.parent/'hia_arm64_authored_calls_cfg_20261224/author.py'
assert hashlib.sha256(BASE.read_bytes()).hexdigest()=='91dcf41073e81305b0fad1e0e5e7abbd43096383138273cc0410f6735e7c0619'
assert hashlib.sha256(Path(oc.__file__).read_bytes()).hexdigest()=='598882f3bef287b6ff660fbef1c1d54b22dbf5855e9184992603cb1d70ede47f'
spec=importlib.util.spec_from_file_location('old_cfg2',BASE);old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
ABI=0xfffffffd
LOW=old.SOURCE.replace('length(s) < 448 or length(s) > 3232 or length(o) != 2480','length(s) != 864 or length(o) != 2480').replace('if nf < 1 or nf > 4 or nb < 1 or nb > 8 or length(s) != 32+nf*32+nb*384:','if nf != 2 or nb != 2:').replace('if first != nb:\n        return ABI\n    size = nf*32+nb*256','''if first != nb or word(s,40) != 1 or word(s,56) != 1 or word(s,72) != 1 or word(s,88) != 0:
        return ABI
    count = 0
    relocation = 0
    f = 0
    while f < 2:
        base = block_at(nf,f)
        if word(s,base+16) != 1:
            return ABI
        i = 0
        while i < word(s,base+8):
            rec = base+128+i*64
            op = word(s,rec)
            if op == 8:
                if f != 0 or word(s,rec+32) != 1:
                    return ABI
                count = count+1
                relocation = 48+i*24
            elif op > 4:
                return ABI
            i = i+1
        f = f+1
    if count != 1:
        return ABI
    size = 576''').replace('put(o,0,size,8)\n    put(o,8,80,8)\n    put(w,0,size+16,8)','put(o,0,288,8)\n    put(o,8,288,8)\n    put(o,16,relocation,8)\n    put(o,24,80,8)\n    put(w,0,size+32,8)').replace('emit(o,at+16,0x94000000 | (((target*32+word(s,32+target*32)*256-(at+16)) >> 2) & 0x03ffffff))','emit(o,at+16,0x94000000)')
LOW_NODES=ast.parse(LOW).body
LOW_NODES += [n for n in ast.parse(old.old.SOURCE.replace('put(o,16+at,value,4)','put(o,32+at,value,4)')).body if n.name in {'valid_word','valid_cond','zero_edge','bword','ldr_slot','str_slot','emit','put','word'}]
CONTAINER=r'''
def caller_object(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s) < 354 or length(s) > 736 or length(o) != 4104 or length(w) != 8:
        return ABI
    if word(s,0) != MAGIC or word(s,8) != 1 or word(s,32) != 288 or word(s,48) != 0 or word(s,56) != 0:
        return ABI
    n = word(s,16)
    m = word(s,24)
    site = word(s,40)
    if n < 1 or n > 192 or m < 1 or m > 192 or length(s) != 352+n+m:
        return ABI
    if site != 48 and site != 72 and site != 96 and site != 120:
        return ABI
    if valid_name_at(s,64,n) == 0 or valid_name_at(s,64+n,m) == 0:
        return ABI
    if n == m:
        same = 1
        i = 0
        while i < n:
            if byte(s,64+i) != byte(s,64+n+i):
                same = 0
            i = i+1
        if same == 1:
            return ABI
    at = 0
    while at < 288:
        off = 64+n+m+at
        top = byte(s,off+3)
        if at == site:
            if top != 148 or byte(s,off) != 0 or byte(s,off+1) != 0 or byte(s,off+2) != 0:
                return ABI
        elif (top & 252) == 148:
            return ABI
        at = at+4
    strings_at = 496
    section_names_at = strings_at+n+m+6
    note_at = section_names_at+60
    headers_at = (note_at+7) & 18446744073709551608
    size = headers_at+448
    if size > 4096:
        return ABI
    i = 0
    while i < size:
        store(o,8+i,0)
        i = i+1
    field(o,0,0x00010102464c457f,8)
    field(o,16,1,2)
    field(o,18,183,2)
    field(o,20,1,4)
    field(o,40,headers_at,8)
    field(o,52,64,2)
    field(o,58,64,2)
    field(o,60,7,2)
    field(o,62,5,2)
    copy(s,o,64+n+m,64,288)
    field(o,352,site,8)
    field(o,360,17179869467,8)
    symbol_at = 376
    field(o,symbol_at+28,3,1)
    field(o,symbol_at+30,1,2)
    field(o,symbol_at+48,1,4)
    field(o,symbol_at+54,1,2)
    field(o,symbol_at+72,4,4)
    field(o,symbol_at+76,18,1)
    field(o,symbol_at+78,1,2)
    field(o,symbol_at+88,288,8)
    field(o,symbol_at+96,n+5,4)
    field(o,symbol_at+100,18,1)
    field(o,strings_at+1,0x7824,2)
    copy(s,o,64,strings_at+4,n)
    copy(s,o,64+n,strings_at+n+5,m)
    section_names(o,section_names_at)
    section(o,headers_at+64,1,1,6,64,288,0,0,16,0)
    section(o,headers_at+128,7,4,0,352,24,3,1,8,24)
    section(o,headers_at+192,18,2,0,symbol_at,120,4,3,8,24)
    section(o,headers_at+256,26,3,0,strings_at,n+m+6,0,0,1,0)
    section(o,headers_at+320,34,3,0,section_names_at,60,0,0,1,0)
    section(o,headers_at+384,44,1,0,note_at,0,0,0,1,0)
    put(o,0,size,8)
    put(w,0,size+8,8)
    return 0

def valid_name_at(s:readbuf,base:u64,size:u64) -> u64:
    at = 0
    while at < size:
        char = byte(s,base+at)
        if char == 95 or (char >= 65 and char <= 90) or (char >= 97 and char <= 122):
            at = at+1
        elif at != 0 and char >= 48 and char <= 57:
            at = at+1
        else:
            return 0
    return 1
'''
CO_NODES=ast.parse(CONTAINER).body+[n for n in ast.parse(oc.SOURCE).body if n.name in {'section','section_names','copy','field','put','word'}]
def document(role):
    nodes=LOW_NODES if role=='lowerer' else CO_NODES
    magic=old.MAGIC if role=='lowerer' else int.from_bytes(b'HIAA64R1','little')
    class Expand(ast.NodeTransformer):
        def visit_Name(self,node):
            values={'ABI':ABI,'MAGIC':magic}
            return ast.copy_location(ast.Constant(values[node.id]),node) if node.id in values else node
    # AST is reconstructed for repeatability.
    nodes=ast.fix_missing_locations(Expand().visit(ast.parse(ast.unparse(ast.Module(body=nodes,type_ignores=[]))))).body
    names={n.name:'f'+str(i) for i,n in enumerate(nodes)};signatures={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);fs=[]
    for n in nodes:
        b=Builder(n,names,signatures,total);b.statements(n.body);fs.append({'name':names[n.name],'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
    return compact_authoring_cfg({'schema':'hepta.hia.program.v8','module':'arm64_modular_'+role,'functions':fs})
if __name__=='__main__':
    role=sys.argv[1];Path(sys.argv[2]).write_text(render_assembly(document(role)))

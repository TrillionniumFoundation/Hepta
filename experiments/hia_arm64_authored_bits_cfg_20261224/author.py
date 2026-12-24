"""Explicit HCFG6408 HIA A64 bitwise, Boolean/select and literal-proved checked shifts."""
import ast,hashlib,importlib.util,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
BASE=HERE.parent/'hia_arm64_authored_signed_cfg_20261224/author.py';assert hashlib.sha256(BASE.read_bytes()).hexdigest()=='74ce25a5f171cc36da69b6801d6291057f7a955d5bb3adc99b2c8c6e6e64ac6a'
spec=importlib.util.spec_from_file_location('prior_signed_machine',BASE);old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
MAGIC=int.from_bytes(b'HCFG6408','little');ABI=0xfffffffd
SOURCE=old.SOURCE.replace('ret = word(s,24)','decl = word(s,24)\n    ret = decl & 7\n    allow_shift = decl >> 4').replace('if n < 1 or n > 8','if decl != ret+allow_shift*16 or allow_shift > 1 or n < 1 or n > 8',1).replace('valid_block(s,b,n,ret)','valid_block(s,b,n,ret,allow_shift)').replace('def valid_block(s:readbuf,b:u64,n:u64,ret:u64)','def valid_block(s:readbuf,b:u64,n:u64,ret:u64,allow_shift:u64)').replace('op < 1 or op > 8','op < 1 or op > 18');st=SOURCE.index('            elif op == 8:');en=SOURCE.index('            types = types |',st)
SOURCE=SOURCE[:st]+r'''
            elif op == 8:
                t = slot_type(types,x,p+i)
                if typ == 4 or t < 1 or t == 4 or t > 7 or imm != 0 or y != 0:
                    return 0
            elif op == 12 or op == 16:
                if slot_type(types,x,p+i) != typ or imm != 0 or y != 0:
                    return 0
                if (op == 12 and typ == 4) or (op == 16 and typ != 4):
                    return 0
            elif op == 15:
                if slot_type(types,x,p+i) != 4 or slot_type(types,y,p+i) != typ or slot_type(types,imm,p+i) != typ:
                    return 0
            elif op >= 17:
                if typ != 4 or slot_type(types,x,p+i) != 4 or slot_type(types,y,p+i) != 4 or imm != 0:
                    return 0
            else:
                t = slot_type(types,x,p+i)
                if t < 1 or t == 4 or t > 7 or t != slot_type(types,y,p+i) or imm != 0:
                    return 0
                if op >= 5 and op <= 7:
                    if typ != 4:
                        return 0
                elif typ != t:
                    return 0
                if op == 13 or op == 14:
                    if allow_shift != 1 or y < p or y >= p+i:
                        return 0
                    record = base+160+(y-p)*40
                    if word(s,record) != 1 or word(s,record+32) != typ:
                        return 0
                    limit = 64
                    if typ == 1 or typ == 5:
                        limit = 8
                    elif typ == 2 or typ == 6:
                        limit = 32
                    if word(s,record+24) >= limit:
                        return 0
'''+SOURCE[en:]
S=old.S;st=S.index('        else:\n            emit(o,at,ldr_slot(9,x))');S=S[:st]+r'''
        elif op == 12:
            emit(o,at,ldr_slot(9,x))
            emit(o,at+4,0xaa2903eb)
            emit(o,at+8,normalize(11,typ))
            emit(o,at+16,str_slot(11,p+i))
        elif op == 16:
            emit(o,at,ldr_slot(9,x))
            emit(o,at+4,0xeb1f013f)
            emit(o,at+8,0x9a9f17eb)
            emit(o,at+16,str_slot(11,p+i))
        elif op == 15:
            emit(o,at,ldr_slot(9,x))
            emit(o,at+4,ldr_slot(10,y))
            emit(o,at+8,ldr_slot(11,imm))
            emit(o,at+12,0xeb1f013f)
            emit(o,at+16,0x9a8b114b)
            emit(o,at+20,str_slot(11,p+i))
        elif op >= 9:
            emit(o,at,ldr_slot(9,x))
            emit(o,at+4,ldr_slot(10,y))
            code = 0x8a0a012b
            if op == 10 or op == 18:
                code = 0xaa0a012b
            elif op == 11:
                code = 0xca0a012b
            elif op == 13:
                code = 0x9aca212b
            elif op == 14:
                code = 0x9aca252b
                if typ >= 5:
                    code = 0x9aca292b
            emit(o,at+8,code)
            emit(o,at+12,normalize(11,typ))
            emit(o,at+16,str_slot(11,p+i))
'''+S[st:]
NODES=ast.parse(SOURCE+S).body+[n for n in ast.parse(old.old.old.SOURCE).body if n.name=='zero_edge']
def document():
    class Expand(ast.NodeTransformer):
        def visit_Name(self,node):
            values={'ABI':ABI,'MAGIC':MAGIC};return ast.copy_location(ast.Constant(values[node.id]),node) if node.id in values else node
    nodes=ast.fix_missing_locations(Expand().visit(ast.parse(ast.unparse(ast.Module(body=NODES,type_ignores=[]))))).body;names={n.name:'f'+str(i) for i,n in enumerate(nodes)};signatures={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);fs=[]
    for n in nodes:
        b=Builder(n,names,signatures,total);b.statements(n.body);fs.append({'name':names[n.name],'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
    return compact_authoring_cfg({'schema':'hepta.hia.program.v8','module':'arm64_authored_bits_cfg','functions':fs})
if __name__=='__main__':Path(sys.argv[1]).write_text(render_assembly(document()))

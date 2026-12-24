"""Author actual expanded 9–32 row conditional typed entries and row28/header stream in native HIA."""
from pathlib import Path
import ast,sys
CORE=Path(sys.argv[1]).resolve();sys.path.insert(0,str(CORE))
from tools.generate_hia_selfhost import Builder,total_scalar_functions
from hepta.hia_agent_assembly import render_assembly,assemble_program
H=Path(__file__).resolve().parent
SOURCE='''
def value_entry(tag:u64,slot:u64)->u64:
    if tag!=46 or slot>35:
        return 0
    return 1|(slot<<3)
def uvalid(entry:u64,row:u64)->u64:
    if row>32 or (entry&7)!=1 or entry>>9!=0 or ((entry>>3)&63)>=row+4:
        return 0
    return 1
def cast_entry(tag:u64,row:u64,side:u64,entry:u64)->u64:
    if tag!=46 or row>31 or side>1 or uvalid(entry,row)==0:
        return 0
    return 2|(((entry>>3)&63)<<3)|(row<<9)|(side<<14)
def castvalid(entry:u64,row:u64,side:u64)->u64:
    if row>31 or side>1 or (entry&7)!=2 or entry>>15!=0 or ((entry>>9)&31)!=row or ((entry>>14)&1)!=side:
        return 0
    if ((entry>>3)&63)>=row+4:
        return 0
    return 1
def compare_entry(tag:u64,row:u64,opcode:u64,left:u64,right:u64)->u64:
    if tag!=46 or row>31:
        return 0
    if opcode==7:
        if uvalid(left,row)==0 or uvalid(right,row)==0:
            return 0
    else:
        if opcode!=8 or castvalid(left,row,0)==0 or castvalid(right,row,1)==0:
            return 0
    a=(left>>3)&63
    b=(right>>3)&63
    return 3|(a<<3)|(b<<9)|(row<<15)|((opcode-7)<<20)
def arith_row(tag:u64,row:u64,opcode:u64,left:u64,right:u64)->u64:
    if tag!=46 or row>31 or opcode==0 or opcode>6 or uvalid(left,row)==0 or uvalid(right,row)==0:
        return 0
    return opcode|(((left>>3)&63)<<4)|(((right>>3)&63)<<10)
def select_row(tag:u64,row:u64,cond:u64,yes:u64,no:u64)->u64:
    if tag!=46 or row>31 or (cond&7)!=3 or cond>>21!=0 or ((cond>>15)&31)!=row:
        return 0
    if ((cond>>3)&63)>=row+4 or ((cond>>9)&63)>=row+4 or uvalid(yes,row)==0 or uvalid(no,row)==0:
        return 0
    opcode=7+((cond>>20)&1)
    return opcode|(((cond>>3)&63)<<4)|(((cond>>9)&63)<<10)|(((yes>>3)&63)<<16)|(((no>>3)&63)<<22)
def stream_header(tag:u64,n:u64,ret:u64)->u64:
    if tag!=46 or n<9 or n>32 or uvalid(ret,n)==0:
        return 0
    return n|(((ret>>3)&63)<<6)
'''
nodes=ast.parse(SOURCE).body;names={n.name:n.name for n in nodes};types={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);functions=[]
for n in nodes:
 b=Builder(n,names,types,total);b.statements(n.body);functions.append({'name':n.name,'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['trap'],'entry':'b0','blocks':b.blocks})
doc={'schema':'hepta.hia.program.v8','module':'conditional_pressure_typed_rows','exports':['value_entry','cast_entry','compare_entry','arith_row','select_row','stream_header'],'functions':functions}
render=render_assembly(doc);prefix=(H/'raw-prefix.hia-fragment').read_text();s=prefix+render[render.index('fn '):];(H/'front.hepta').write_text(s);core=assemble_program(s.encode());print(core.sha256,len(s.encode()))

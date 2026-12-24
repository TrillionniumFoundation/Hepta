"""Author pure native typed conditional row semantics; no hosted target encoding."""
from pathlib import Path
import ast,sys
CORE=Path(sys.argv[1]).resolve();sys.path.insert(0,str(CORE))
from tools.generate_hia_selfhost import Builder,total_scalar_functions
from hepta.hia_agent_assembly import render_assembly,assemble_program
H=Path(__file__).resolve().parent
SOURCE='''
def value_entry(tag:u64,slot:u64)->u64:
    if tag!=38 or slot>6:
        return 0
    return 1|(slot<<3)
def uvalid(entry:u64,row:u64)->u64:
    if row>3 or (entry&7)!=1 or entry>>6!=0 or ((entry>>3)&7)>=row+4:
        return 0
    return 1
def cast_entry(tag:u64,row:u64,side:u64,entry:u64)->u64:
    if tag!=38 or row>2 or side>1 or uvalid(entry,row)==0:
        return 0
    return 2|(((entry>>3)&7)<<3)|(row<<6)|(side<<8)
def castvalid(entry:u64,row:u64,side:u64)->u64:
    if row>2 or side>1 or (entry&7)!=2 or entry>>9!=0 or ((entry>>6)&3)!=row or ((entry>>8)&1)!=side:
        return 0
    if ((entry>>3)&7)>=row+4:
        return 0
    return 1
def compare_entry(tag:u64,row:u64,opcode:u64,left:u64,right:u64)->u64:
    if tag!=38 or row>2:
        return 0
    if opcode==7:
        if uvalid(left,row)==0 or uvalid(right,row)==0:
            return 0
    else:
        if opcode!=8 or castvalid(left,row,0)==0 or castvalid(right,row,1)==0:
            return 0
    a=(left>>3)&7
    b=(right>>3)&7
    return 3|(a<<3)|(b<<6)|(row<<9)|((opcode-7)<<11)
def arith_row(tag:u64,row:u64,opcode:u64,left:u64,right:u64)->u64:
    if tag!=38 or row>2 or opcode==0 or opcode>6 or uvalid(left,row)==0 or uvalid(right,row)==0:
        return 0
    return opcode|(((left>>3)&7)<<4)|(((right>>3)&7)<<7)
def select_row(tag:u64,row:u64,cond:u64,yes:u64,no:u64)->u64:
    if tag!=38 or row>2 or (cond&7)!=3 or cond>>12!=0 or ((cond>>9)&3)!=row:
        return 0
    if ((cond>>3)&7)>=row+4 or ((cond>>6)&7)>=row+4 or uvalid(yes,row)==0 or uvalid(no,row)==0:
        return 0
    opcode=7+((cond>>11)&1)
    return opcode|(((cond>>3)&7)<<4)|(((cond>>6)&7)<<7)|(((yes>>3)&7)<<10)|(((no>>3)&7)<<13)
def valid_row(word:u64,index:u64,count:u64)->u64:
    if index>=count:
        if word==0:
            return 1
        return 0
    if word>>16!=0:
        return 0
    op=word&15
    a=(word>>4)&7
    b=(word>>7)&7
    c=(word>>10)&7
    d=(word>>13)&7
    if op==0 or op>8 or a>=index+4 or b>=index+4:
        return 0
    if op<=6:
        if c!=0 or d!=0:
            return 0
    else:
        if c>=index+4 or d>=index+4:
            return 0
    return 1
def descriptor_word(tag:u64,n:u64,ret:u64,r0:u64,r1:u64,r2:u64)->u64:
    if tag!=38 or n==0 or n>3 or uvalid(ret,n)==0:
        return 0
    if valid_row(r0,0,n)==0 or valid_row(r1,1,n)==0 or valid_row(r2,2,n)==0:
        return 0
    return n|(((ret>>3)&7)<<2)|(r0<<5)|(r1<<21)|(r2<<37)
'''
nodes=ast.parse(SOURCE).body;names={n.name:n.name for n in nodes};types={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);functions=[]
for n in nodes:
 b=Builder(n,names,types,total);b.statements(n.body);functions.append({'name':n.name,'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['trap'],'entry':'b0','blocks':b.blocks})
doc={'schema':'hepta.hia.program.v8','module':'conditional_typed_rows','exports':['value_entry','cast_entry','compare_entry','arith_row','select_row','descriptor_word'],'functions':functions}
render=render_assembly(doc);prefix=(H/'raw-prefix.hepta.fragment').read_text();# Parser remains pure; new typed queries are explicit trapping scalar author functions, no hidden effects granted to subject.
s=prefix+render[render.index('fn '):];(H/'front.hepta').write_text(s);core=assemble_program(s.encode());print(core.sha256,len(s.encode()))

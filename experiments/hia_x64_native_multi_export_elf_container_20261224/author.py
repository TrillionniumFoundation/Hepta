"""Author explicit pure bounded two-param SSA DAG byte planner in HIA."""
from pathlib import Path
import ast,sys
CORE,OUT=map(Path,sys.argv[1:3]);sys.path.insert(0,str(CORE.resolve()))
from tools.generate_hia_selfhost import Builder,total_scalar_functions
from hepta.hia_agent_assembly import render_assembly,assemble_program
SOURCE='''

def valid(total:u64,n:u64,d:u64,al:u64) -> u64:
    if total==0 or total>16384 or n==0 or n>16 or d==0 or d>4:
        return 0
    if al!=16 and al!=32 and al!=64:
        return 0
    return 1

def align8(n:u64) -> u64:
    return (n+7)&18446744073709551608

def u64byte(v:u64,i:u64) -> u64:
    return (v>>(8*i))&255

def shstr(i:u64) -> u64:
    w=i>>3
    v=0
    if w==0:
        v=3314777386191695360
    if w==1:
        v=8675467999750940018
    if w==2:
        v=7022358087368310900
    if w==3:
        v=7022363563451613282
    if w==4:
        v=8247343710068408418
    if w==5:
        v=8390045774668521844
    if w==6:
        v=8391100375130123877
    if w==7:
        v=7037793
    return u64byte(v,i&7)

def hbyte(shoff:u64,i:u64) -> u64:
    if i==0:
        return 127
    if i==1:
        return 69
    if i==2:
        return 76
    if i==3:
        return 70
    if i==4:
        return 2
    if i==5 or i==6 or i==16 or i==20:
        return 1
    if i==18:
        return 62
    if i>=40 and i<48:
        return u64byte(shoff,i-40)
    if i==52 or i==58:
        return 64
    if i==60:
        return 7
    if i==62:
        return 5
    return 0

def section_byte(total:u64,n:u64,d:u64,al:u64,s:u64,i:u64) -> u64:
    if s==0:
        return 0
    symoff=align8(64+total)
    symbytes=24*(n+2)
    stroff=symoff+symbytes
    strbytes=1+n*(5+d)
    shstroff=stroff+strbytes
    noteoff=shstroff+60
    name=1
    typ=1
    flags=0
    off=64
    size=total
    link=0
    info=0
    alignment=al
    entsize=0
    if s==1:
        flags=6
    if s==2:
        name=7
        typ=4
        off=symoff
        size=0
        link=3
        info=1
        alignment=8
        entsize=24
    if s==3:
        name=18
        typ=2
        off=symoff
        size=symbytes
        link=4
        info=2
        alignment=8
        entsize=24
    if s==4:
        name=26
        typ=3
        off=stroff
        size=strbytes
        alignment=1
    if s==5:
        name=34
        typ=3
        off=shstroff
        size=60
        alignment=1
    if s==6:
        name=44
        typ=1
        off=noteoff
        size=0
        alignment=1
    if i<4:
        return u64byte(name,i)
    if i<8:
        return u64byte(typ,i-4)
    if i<16:
        return u64byte(flags,i-8)
    if i<24:
        return 0
    if i<32:
        return u64byte(off,i-24)
    if i<40:
        return u64byte(size,i-32)
    if i<44:
        return u64byte(link,i-40)
    if i<48:
        return u64byte(info,i-44)
    if i<56:
        return u64byte(alignment,i-48)
    return u64byte(entsize,i-56)

def container_byte(total:u64,n:u64,d:u64,al:u64,q:u64) -> u64:
    if valid(total,n,d,al)==0:
        return 18446744073709551615
    sym=align8(64+total)
    st=sym+24*(n+2)
    shstr0=st+1+n*(5+d)
    note=shstr0+60
    shoff=align8(note)
    length=shoff+448
    if q==0:
        return length
    if q>length:
        return 18446744073709551615
    i=q-1
    if i<64:
        return hbyte(shoff,i)
    if i<64+total:
        return (1<<32)|(i-64)
    if i>=sym and i<st:
        rem=i-sym
        index=0
        while rem>=24:
            rem=rem-24
            index=index+1
        if index==0:
            return 0
        if index==1:
            if rem==4:
                return 3
            if rem==6:
                return 1
            return 0
        return (2<<32)|((index-2)<<16)|rem
    if i>=st and i<shstr0:
        if i==st:
            return 0
        rem=i-st-1
        index=0
        while rem>=5+d:
            rem=rem-(5+d)
            index=index+1
        return (3<<32)|(index<<16)|rem
    if i>=shstr0 and i<note:
        return shstr(i-shstr0)
    if i>=shoff:
        rel=i-shoff
        return section_byte(total,n,d,al,rel>>6,rel&63)
    return 0

def offset_step(total:u64,off:u64,size:u64) -> u64:
    if total==0 or total>16384 or off>=total or size==0 or size>total-off:
        return 18446744073709551615
    return off+size

def symbol_byte(ctrl:u64,total:u64,off:u64,size:u64,i:u64) -> u64:
    n=ctrl&255
    d=(ctrl>>8)&255
    index=(ctrl>>16)&255
    if (ctrl>>24)!=0 or valid(total,n,d,16)==0 or index>=n or i>=24:
        return 18446744073709551615
    if offset_step(total,off,size)==18446744073709551615:
        return 18446744073709551615
    if i<4:
        return u64byte(1+index*(5+d),i)
    if i==4:
        return 18
    if i==6:
        return 1
    if i<8:
        return 0
    if i<16:
        return u64byte(off,i-8)
    return u64byte(size,i-16)

def p10(k:u64) -> u64:
    p=1
    i=0
    while i<k:
        p=p*10
        i=i+1
    return p

def name_byte(id:u64,d:u64,q:u64) -> u64:
    if d==0 or d>4 or q>4+d or id>=p10(d):
        return 18446744073709551615
    if d>1 and id<p10(d-1):
        return 18446744073709551615
    if q==0:
        return 100
    if q==1:
        return 97
    if q==2:
        return 103
    if q==3:
        return 95
    if q==4+d:
        return 0
    rem=id
    pos=0
    while pos<=q-4:
        pow=p10(d-1-pos)
        digit=0
        while rem>=pow:
            rem=rem-pow
            digit=digit+1
        if pos==q-4:
            return 48+digit
        pos=pos+1
    return 18446744073709551615

'''
nodes=ast.parse(SOURCE).body;names={n.name:n.name for n in nodes};types={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);functions=[]
for n in nodes:
 b=Builder(n,names,types,total);b.statements(n.body);functions.append({'name':n.name,'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['trap'],'entry':'b0','blocks':b.blocks})
doc={'schema':'hepta.hia.program.v8','module':'native_x64_multi_export_elf_container','exports':['container_byte','offset_step','symbol_byte','name_byte'],'functions':functions}
OUT.write_text(render_assembly(doc));p=assemble_program(OUT.read_bytes());print(p.sha256)

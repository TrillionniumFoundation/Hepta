"""Author explicit pure bounded two-param SSA DAG byte planner in HIA."""
from pathlib import Path
import ast,sys
CORE,OUT=map(Path,sys.argv[1:3]);sys.path.insert(0,str(CORE.resolve()))
from tools.generate_hia_selfhost import Builder,total_scalar_functions
from hepta.hia_agent_assembly import render_assembly,assemble_program
SOURCE='''




def valid(total:u64,n:u64,strsize:u64,al:u64) -> u64:
    if total==0 or total>16384 or n==0 or n>16 or strsize<1+2*n or strsize>1+129*n:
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

def section_byte(total:u64,strsize:u64,ctrl:u64,s:u64,i:u64) -> u64:
    n=ctrl&255
    locals=(ctrl>>8)&255
    nr=(ctrl>>16)&255
    al=(ctrl>>24)&255
    nu=(ctrl>>32)&255
    if s==0:
        return 0
    relaoff=align8(64+total)
    symoff=relaoff+24*nr
    symbytes=24*(n+nu+2)
    stroff=symoff+symbytes
    strbytes=strsize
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
        off=relaoff
        size=24*nr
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
        info=2+locals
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

def container_byte(total:u64,strsize:u64,ctrl:u64,q:u64) -> u64:
    n=ctrl&255
    locals=(ctrl>>8)&255
    nr=(ctrl>>16)&255
    al=(ctrl>>24)&255
    nu=(ctrl>>32)&255
    if (ctrl>>40)!=0 or locals>n or nr>2 or nu>4 or n==0 or valid(total,n+nu,strsize,al)==0:
        return 18446744073709551615
    rela=align8(64+total)
    sym=rela+24*nr
    st=sym+24*(n+nu+2)
    shstr0=st+strsize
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
    if i>=rela and i<sym:
        rem=i-rela
        index=0
        while rem>=24:
            rem=rem-24
            index=index+1
        return (4<<32)|(index<<16)|rem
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
        return (3<<32)|(i-st)
    if i>=shstr0 and i<note:
        return shstr(i-shstr0)
    if i>=shoff:
        rel=i-shoff
        return section_byte(total,strsize,ctrl,rel>>6,rel&63)
    return 0

def offset_step(total:u64,off:u64,size:u64) -> u64:
    if total==0 or total>16384 or off>=total or size==0 or size>total-off:
        return 18446744073709551615
    return off+size

def str_step(limit:u64,off:u64,len:u64) -> u64:
    if limit<3 or limit>2065 or off==0 or off>=limit or len==0 or len>128 or len+1>limit-off:
        return 18446744073709551615
    return off+len+1

def symbol_byte(ctrl:u64,total:u64,off:u64,size:u64,nameoff:u64,i:u64) -> u64:
    n=ctrl&255
    index=(ctrl>>8)&255
    strsize=(ctrl>>16)&65535
    public=(ctrl>>32)&1
    if (ctrl>>33)!=0 or valid(total,n,strsize,16)==0 or index>=n or i>=24 or nameoff==0 or nameoff>=strsize:
        return 18446744073709551615
    if offset_step(total,off,size)==18446744073709551615:
        return 18446744073709551615
    if i<4:
        return u64byte(nameoff,i)
    if i==4:
        if public==1:
            return 18
        return 2
    if i==5 and public==0:
        return 2
    if i==6:
        return 1
    if i<8:
        return 0
    if i<16:
        return u64byte(off,i-8)
    return u64byte(size,i-16)

def letter(c:u64) -> u64:
    if (c>=65 and c<=90) or (c>=97 and c<=122) or c==95:
        return 1
    return 0

def namechar(c:u64,index:u64) -> u64:
    if letter(c)==1:
        return 1
    if index!=0 and c>=48 and c<=57:
        return 1
    return 0

def name_emit(len:u64,index:u64,raw:u64) -> u64:
    if len==0 or len>128 or index>len:
        return 18446744073709551615
    if index==len:
        if raw==256:
            return 0
        return 18446744073709551615
    if namechar(raw,index)==0:
        return 18446744073709551615
    return raw

def lex_next(state:u64,a:u64,b:u64) -> u64:
    if (state>>20)!=0 or a>256 or b>256:
        return 18446744073709551615
    na=state&255
    nb=(state>>8)&255
    ea=(state>>16)&1
    eb=(state>>17)&1
    order=(state>>18)&3
    if na>128 or nb>128 or order>2 or (ea==1 and na==0) or (eb==1 and nb==0) or (ea==1 and eb==1):
        return 18446744073709551615
    if ea==1:
        if a!=256:
            return 18446744073709551615
    else:
        if a==256:
            if na==0:
                return 18446744073709551615
            ea=1
        else:
            if na>=128 or namechar(a,na)==0:
                return 18446744073709551615
            na=na+1
    if eb==1:
        if b!=256:
            return 18446744073709551615
    else:
        if b==256:
            if nb==0:
                return 18446744073709551615
            eb=1
        else:
            if nb>=128 or namechar(b,nb)==0:
                return 18446744073709551615
            nb=nb+1
    if order==0 and a!=b:
        if a==256 or (b!=256 and a<b):
            order=1
        else:
            order=2
    return na|(nb<<8)|(ea<<16)|(eb<<17)|(order<<18)

def lex_finish(state:u64) -> u64:
    if (state>>20)!=0:
        return 18446744073709551615
    na=state&255
    nb=(state>>8)&255
    order=(state>>18)&3
    if na==0 or nb==0 or na>128 or nb>128 or order>2 or ((state>>16)&3)!=3:
        return 18446744073709551615
    return order

def rank_step(n:u64,rank:u64,order:u64,side:u64) -> u64:
    if n==0 or n>16 or rank>=n or order==0 or order>2 or side>1:
        return 18446744073709551615
    if (side==0 and order==2) or (side==1 and order==1):
        if rank+1>=n:
            return 18446744073709551615
        return rank+1
    return rank

def rank_mask(n:u64,mask:u64,rank:u64) -> u64:
    if n==0 or n>16 or rank>=n or (mask>>n)!=0 or ((mask>>rank)&1)!=0:
        return 18446744073709551615
    return mask|(1<<rank)

def symbol_rank(n:u64,flags:u64,rank:u64,q:u64) -> u64:
    if n==0 or n>16 or rank>=n or (flags>>n)!=0 or q>1:
        return 18446744073709551615
    locals=0
    same=0
    bit=(flags>>rank)&1
    i=0
    while i<n:
        other=(flags>>i)&1
        if other==0:
            locals=locals+1
        if i<rank and bit==other:
            same=same+1
        i=i+1
    if q==1:
        return locals
    if bit==1:
        return locals+same
    return same

def call_check(total:u64,pc:u64,word:u64,opcode:u64,target:u64) -> u64:
    if total==0 or total>16384 or pc>=total or total-pc<5 or target>=total or opcode!=232 or word>4294967295:
        return 0
    if ((target-pc-5)&4294967295)!=word:
        return 0
    return 1

def patch_byte(total:u64,pos:u64,raw:u64,pc0:u64,pc1:u64,count:u64) -> u64:
    if total==0 or total>16384 or pos>=total or raw>255 or count>2:
        return 18446744073709551615
    if count==0:
        if pc0!=0 or pc1!=0:
            return 18446744073709551615
        return raw
    if pc0>=total or total-pc0<5:
        return 18446744073709551615
    if count==1 and pc1!=0:
        return 18446744073709551615
    if count==2:
        if pc1>=total or total-pc1<5 or pc1<pc0+5:
            return 18446744073709551615
    if pos>pc0 and pos<=pc0+4:
        return 0
    if count==2 and pos>pc1 and pos<=pc1+4:
        return 0
    return raw

def rela_byte(n:u64,total:u64,off:u64,symidx:u64,i:u64) -> u64:
    if n==0 or n>16 or total==0 or total>16384 or off==0 or off>=total or total-off<4 or symidx<2 or symidx>n+1 or i>=24:
        return 18446744073709551615
    if i<8:
        return u64byte(off,i)
    if i<16:
        return u64byte((symidx<<32)|4,i-8)
    return u64byte(18446744073709551612,i-16)

def symbol_rank3(n:u64,localmask:u64,undefmask:u64,rank:u64,q:u64) -> u64:
    if n==0 or n>16 or rank>=n or (localmask>>n)!=0 or (undefmask>>n)!=0 or (localmask&undefmask)!=0 or q>2:
        return 18446744073709551615
    locals=0
    globals=0
    undef=0
    preceding=0
    group=1
    if ((localmask>>rank)&1)!=0:
        group=0
    if ((undefmask>>rank)&1)!=0:
        group=2
    i=0
    while i<n:
        other=1
        if ((localmask>>i)&1)!=0:
            other=0
            locals=locals+1
        else:
            if ((undefmask>>i)&1)!=0:
                other=2
                undef=undef+1
            else:
                globals=globals+1
        if i<rank and other==group:
            preceding=preceding+1
        i=i+1
    if q==1:
        return locals
    if q==2:
        return undef
    if group==0:
        return preceding
    if group==1:
        return locals+preceding
    return locals+globals+preceding

def undefined_byte(ctrl:u64,total:u64,nameoff:u64,q:u64) -> u64:
    n=ctrl&255
    idx=(ctrl>>8)&255
    strsize=(ctrl>>16)&65535
    if (ctrl>>32)!=0 or valid(total,n,strsize,16)==0 or idx>=n or nameoff==0 or nameoff>=strsize or q>=24:
        return 18446744073709551615
    if q<4:
        return u64byte(nameoff,q)
    if q==4:
        return 16
    return 0

'''
nodes=ast.parse(SOURCE).body;names={n.name:n.name for n in nodes};types={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes};total=total_scalar_functions(nodes);functions=[]
for n in nodes:
 b=Builder(n,names,types,total);b.statements(n.body);functions.append({'name':n.name,'params':[b.param(v) for v in b.params],'returns':[b.returns],'effects':['trap'],'entry':'b0','blocks':b.blocks})
doc={'schema':'hepta.hia.program.v8','module':'native_x64_undefined_relocation_elf_container','exports':['container_byte','offset_step','str_step','symbol_byte','name_emit','lex_next','lex_finish','rank_step','rank_mask','symbol_rank','call_check','patch_byte','rela_byte','symbol_rank3','undefined_byte'],'functions':functions}
OUT.write_text(render_assembly(doc));p=assemble_program(OUT.read_bytes());print(p.sha256)

"""Author bounded HIA structural diagnostic selection; no host row decisions."""
import ast
from pathlib import Path
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions

SOURCE = r'''
def select_rows(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    status=validate_wire(s,o,w)
    if status!=0:
        return status
    rows=load_word(s,8)
    if load_word(s,24)==0:
        store_word(o,0,0)
        store_word(o,8,0)
        store_word(o,16,0)
        return 24
    if prepare_paths(s,w)!=0:
        return 4294967295
    primary=choose_primary(s,w,rows)
    if primary==rows:
        store_word(o,0,1)
        store_word(o,8,0)
        store_word(o,16,0)
        return 24
    return write_related(s,o,w,rows,load_word(s,16),load_word(s,48),primary)

def validate_wire(s:readbuf,o:mutbuf,w:mutbuf) -> u64:
    if length(s) < 320 or length(s) > 1048576 or length(w) < 41088:
        return 4294967295
    if load_word(s,0) != MAGIC or load_word(s,32) != length(s) or load_word(s,40) != 0:
        return 4294967295
    rows = load_word(s,8)
    related = load_word(s,16)
    active = load_word(s,24)
    if rows > 1024 or related > 1024 or active > 1:
        return 4294967295
    rb = 320 + rows * 96
    db = rb + related * 16
    if load_word(s,48) != rb or load_word(s,56) != db or db > length(s):
        return 4294967295
    d = 64
    next_byte = db
    while d < db:
        off = load_word(s,d)
        size = load_word(s,d+8)
        if off == 0:
            if size > 1:
                return 4294967295
        elif off != next_byte or off > length(s) or size > 8192 or size > length(s)-off:
            return 4294967295
        else:
            next_byte=next_byte+size
        if d < 320:
            if off!=0 and size>4096:
                return 4294967295
            if active==0 and (off!=0 or size!=0):
                return 4294967295
        d = d+16
    if next_byte!=length(s):
        return 4294967295
    if numeric(s,176)==False or numeric(s,208)==False or numeric(s,224)==False or numeric(s,240)==False or numeric(s,256)==False or numeric(s,272)==False or numeric(s,288)==False:
        return 4294967295
    i = 0
    while i < rows:
        r = 320 + i*96
        if load_word(s,r) == 0 or load_word(s,r+16) == 0 or load_word(s,r+80) == 0 or load_word(s,r+88)==0:
            return 4294967295
        i = i+1
    if length(o) < 24 + rows*8:
        return 4294967294
    return 0

def prepare_paths(s:readbuf,w:mutbuf) -> u64:
    idx = present(s,176)
    fl = 0
    if idx:
        if load_word(s,176)==0:
            return 1
        fl = append(s,w,functions(w,0),176)
    kind = kind_code(s,96)
    mode = 7
    target = 8192
    finish = target
    previous = 16384
    pend = previous
    previous_on = False
    if load_word(s,112)!=0:
        mode=1
        finish=append(s,w,target,112)
    if present(s,144) and idx:
        if load_word(s,144)==0:
            return 1
        mode=1
        finish=append(s,w,append(s,w,functions(w,target),176),144)
    if load_word(s,128)!=0:
        previous_on=True
        pend=append(s,w,previous,128)
    if present(s,144) and idx and present(s,160):
        if load_word(s,160)==0:
            return 1
        previous_on=True
        pend=append(s,w,append(s,w,functions(w,previous),176),160)
    if mode!=1:
        if kind==1 and present(s,192) and idx:
            if load_word(s,192)==0 or load_word(s,208)==0:
                return 1
            mode=2
            finish=append(s,w,slash(w,append(s,w,append(s,w,functions(w,target),176),192)),208)
        elif kind==1:
            mode=3
        elif kind==4:
            if load_word(s,240)==0:
                return 1
            mode=4
            finish=append(s,w,ops(w,target),240)
        elif kind==2:
            mode=5
        elif kind==3 and idx:
            if load_word(s,256)==0:
                return 1
            mode=6
            finish=append(s,w,blocks(w,append(s,w,functions(w,target),176)),256)
    store_word(w,40960,0)
    if idx:
        store_word(w,40960,1)
    store_word(w,40968,fl)
    store_word(w,40976,kind)
    store_word(w,40984,mode)
    store_word(w,40992,finish-target)
    store_word(w,41000,0)
    if previous_on:
        store_word(w,41000,1)
    store_word(w,41008,pend-previous)
    return 0

def choose_primary(s:readbuf,w:mutbuf,rows:u64) -> u64:
    i=0
    while i<rows:
        if primary_match(s,w,i):
            return i
        i=i+1
    return rows

def primary_match(s:readbuf,w:mutbuf,i:u64) -> bool:
    mode=load_word(w,40984)
    r=320+i*96
    if mode==1:
        return equal_ws(s,r,w,8192,load_word(w,40992)) and structural_kind(s,r+16,load_word(w,40976))
    if mode==3:
        return duplicate_match(s,w,r,i)
    if matching(s,w,r,load_word(w,40960)!=0,load_word(w,40968))==False:
        return False
    if mode==2:
        return kind_code(s,r+16)==7 and equal_ws(s,r,w,8192,load_word(w,40992))
    if mode==4:
        return equal(s,r+16,96) and suffix_ws(s,r,w,8192,load_word(w,40992))
    if mode==5:
        return kind_code(s,r+16)==5
    if mode==6:
        return kind_code(s,r+16)==6 and equal_ws(s,r,w,8192,load_word(w,40992))
    return equal(s,r+16,96)

def duplicate_match(s:readbuf,w:mutbuf,r:u64,i:u64) -> bool:
    if function_match(s,w,r,load_word(w,40960)!=0,load_word(w,40968))==False or definition_kind(s,r+16)==False or equal(s,r+64,304)==False:
        return False
    at=blocks_at(s,r)
    if at==8193 or equal(s,r+48,80)==False:
        return False
    j=0
    while j<i:
        prior=320+j*96
        if function_match(s,w,prior,load_word(w,40960)!=0,load_word(w,40968)) and definition_kind(s,prior+16) and equal(s,prior+64,304):
            if blocks_at(s,prior)==at and prefix_equal(s,prior,r,at):
                return True
        j=j+1
    return False

def write_related(s:readbuf,o:mutbuf,w:mutbuf,rows:u64,related:u64,rb:u64,primary:u64) -> u32:
    if prepare_related(s,w,primary)!=0:
        return 4294967295
    n=0
    i=0
    while i<rows:
        if related_row(s,w,i,rb,related):
            store_word(o,24+n*8,i)
            n=n+1
        i=i+1
    store_word(o,0,2)
    store_word(o,8,primary+1)
    store_word(o,16,n)
    return 24+n*8

def prepare_related(s:readbuf,w:mutbuf,primary:u64) -> u64:
    mode=load_word(w,40984)
    p=320+primary*96
    store_word(w,41016,p)
    limit=primary
    prefix=0
    if mode==3:
        prefix=blocks_at(s,p)+1
        i=0
        while i<primary:
            if equal(s,320+i*96+80,p+80):
                limit=i
                i=primary
            else:
                i=i+1
    store_word(w,41024,limit)
    store_word(w,41032,prefix)
    previous=16384
    if mode==2:
        if load_word(s,224)==0:
            return 1
        pend=append(s,w,slash(w,append(s,w,append(s,w,functions(w,previous),176),192)),224)
        store_word(w,41008,pend-previous)
    if mode==5:
        if load_word(s,288)==0:
            return 1
        pend=append(s,w,functions(w,previous),288)
        store_word(w,41008,pend-previous)
    if mode==6:
        if load_word(s,272)==0:
            return 1
        pend=append(s,w,blocks(w,append(s,w,functions(w,previous),176)),272)
        store_word(w,41008,pend-previous)
    return 0

def related_row(s:readbuf,w:mutbuf,i:u64,rb:u64,related:u64) -> bool:
    r=320+i*96
    mode=load_word(w,40984)
    if mode==1 and load_word(w,41000)!=0:
        return equal_ws(s,r,w,16384,load_word(w,41008)) and structural_kind(s,r+16,load_word(w,40976))
    if mode==2:
        return function_match(s,w,r,load_word(w,40960)!=0,load_word(w,40968)) and kind_code(s,r+16)==7 and equal_ws(s,r,w,16384,load_word(w,41008))
    if mode==5:
        return kind_code(s,r+16)==5 and equal_ws(s,r,w,16384,load_word(w,41008)) and equal(s,r+32,64)
    if mode==6:
        return function_match(s,w,r,load_word(w,40960)!=0,load_word(w,40968)) and kind_code(s,r+16)==6 and equal_ws(s,r,w,16384,load_word(w,41008))
    if mode==3:
        return repeat_related(s,w,r,i,rb,related)
    return default_related(s,w,r,rb,related)

def repeat_related(s:readbuf,w:mutbuf,r:u64,i:u64,rb:u64,related:u64) -> bool:
    p=load_word(w,41016)
    return i<load_word(w,41024) and prefix_equal(s,r,p,load_word(w,41032)) and definition_kind(s,r+16) and equal(s,r+32,64) and related_value(s,r+64,rb,related) and equal(s,r+80,p+80)==False

def default_related(s:readbuf,w:mutbuf,r:u64,rb:u64,related:u64) -> bool:
    return function_match(s,w,r,load_word(w,40960)!=0,load_word(w,40968)) and kind_code(s,r+16)==7 and related_value(s,r+64,rb,related) and equal(s,r+80,load_word(w,41016)+80)==False

def numeric(s:readbuf,d:u64) -> bool:
    x=load_word(s,d)
    n=load_word(s,d+8)
    if x==0:
        return n==0
    if n==0 or n>10 or (n>1 and byte(s,x)==48):
        return False
    v=0
    i=0
    while i<n:
        z=byte(s,x+i)
        if z<48 or z>57:
            return False
        v=v*10+z-48
        i=i+1
    return v<=4294967295

def present(s:readbuf,d:u64) -> bool:
    return load_word(s,d)!=0 or load_word(s,d+8)!=0

def equal(s:readbuf,a:u64,b:u64) -> bool:
    x=load_word(s,a)
    y=load_word(s,b)
    if x==0 or y==0:
        return x==y
    n=load_word(s,a+8)
    if n!=load_word(s,b+8):
        return False
    return prefix_equal(s,a,b,n)

def prefix_equal(s:readbuf,a:u64,b:u64,n:u64) -> bool:
    x=load_word(s,a)
    y=load_word(s,b)
    if x==0 or y==0 or load_word(s,a+8)<n or load_word(s,b+8)<n:
        return False
    i=0
    while i<n:
        if byte(s,x+i)!=byte(s,y+i):
            return False
        i=i+1
    return True

def append(s:readbuf,w:mutbuf,at:u64,d:u64) -> u64:
    x=load_word(s,d)
    n=load_word(s,d+8)
    i=0
    while i<n:
        store(w,at+i,byte(s,x+i))
        i=i+1
    return at+n

def prefix_ws(s:readbuf,d:u64,w:mutbuf,at:u64,n:u64) -> bool:
    x=load_word(s,d)
    if x==0 or load_word(s,d+8)<n:
        return False
    i=0
    while i<n:
        if byte(s,x+i)!=byte(w,at+i):
            return False
        i=i+1
    return True

def equal_ws(s:readbuf,d:u64,w:mutbuf,at:u64,n:u64) -> bool:
    return load_word(s,d+8)==n and prefix_ws(s,d,w,at,n)

def suffix_ws(s:readbuf,d:u64,w:mutbuf,at:u64,n:u64) -> bool:
    x=load_word(s,d)
    size=load_word(s,d+8)
    if x==0 or size<n:
        return False
    i=0
    while i<n:
        if byte(s,x+size-n+i)!=byte(w,at+i):
            return False
        i=i+1
    return True

def function_match(s:readbuf,w:mutbuf,r:u64,idx:bool,fl:u64) -> bool:
    if equal(s,r+32,64)==False:
        return False
    if idx:
        if prefix_ws(s,r,w,0,fl)==False:
            return False
        if load_word(s,r+8)==fl:
            return True
        return byte(s,load_word(s,r)+fl)==47
    return True

def matching(s:readbuf,w:mutbuf,r:u64,idx:bool,fl:u64) -> bool:
    if function_match(s,w,r,idx,fl)==False:
        return False
    if present(s,80):
        return equal(s,r+48,80)
    return True

def definition_kind(s:readbuf,d:u64) -> bool:
    k=kind_code(s,d)
    return k==7 or k==8

def structural_kind(s:readbuf,d:u64,k:u64) -> bool:
    q=kind_code(s,d)
    if k==1 or k==7:
        return q==7 or q==8
    if k==2:
        return q==5
    if k==3:
        return q==6
    return equal(s,d,96)

def blocks_at(s:readbuf,d:u64) -> u64:
    x=load_word(s,d)
    n=load_word(s,d+8)
    i=0
    while i+8<=n:
        if load_word(s,x+i)==BLOCKS:
            return i
        i=i+1
    return 8193

def related_value(s:readbuf,d:u64,base:u64,n:u64) -> bool:
    i=0
    while i<n:
        if equal(s,d,base+i*16):
            return True
        i=i+1
    return False
'''

def author_source():
    s=SOURCE.replace('MAGIC',str(int.from_bytes(b'HIALOC01','little'))).replace('BLOCKS',str(int.from_bytes(b'/blocks/','little')))
    for name,raw in [('functions',b'/functions/'),('blocks',b'/blocks/'),('ops',b'/ops/'),('slash',b'/')]:
        s+=f'\ndef {name}(w:mutbuf,at:u64) -> u64:\n'
        for i,v in enumerate(raw):s+=f'    store(w,at+{i},{v})\n'
        s+=f'    return at+{len(raw)}\n'
    kinds=['duplicate_definition','duplicate_function','duplicate_block','instruction','function','block','value_definition','expanded_value_definition']
    s+='\ndef kind_code(s:readbuf,d:u64) -> u64:\n    x=load_word(s,d)\n    n=load_word(s,d+8)\n    if x==0:\n        return 0\n'
    for k,name in enumerate(kinds,1):
        raw=name.encode();parts=[]
        for i in range(0,len(raw)//8*8,8):parts.append(f'load_word(s,x+{i})=={int.from_bytes(raw[i:i+8],"little")}')
        for i in range(len(raw)//8*8,len(raw)):parts.append(f'byte(s,x+{i})=={raw[i]}')
        s+=f'    if n=={len(raw)}:\n        if '+' and '.join(parts)+f':\n            return {k}\n'
    s+='    return 0\n'
    return s

def document():
    nodes=ast.parse(author_source()).body
    names={node.name:'f'+str(i) for i,node in enumerate(nodes)}
    signatures={node.name:([a.annotation.id for a in node.args.args],node.returns.id) for node in nodes}
    total=total_scalar_functions(nodes);functions=[]
    for node in nodes:
        b=Builder(node,names,signatures,total);b.statements(node.body)
        functions.append({'name':names[node.name],'params':[b.param(v) for v in b.params],
          'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
    return compact_authoring_cfg({'schema':'hepta.hia.program.v9','module':'source_diagnostic_selection','functions':functions})

def main():
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');a=p.parse_args()
    root=Path(__file__).resolve().parents[1]
    relative=Path('examples/hia_bootstrap/source_diagnostic_selection.hepta')
    raw=render_assembly(document()).encode()
    for path in (root/relative,root/'hepta/_data'/relative):
        if a.check:
            if path.read_bytes()!=raw:raise ValueError('source diagnostic selector generation drift')
        else:
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(raw)
    print(relative.name,len(raw))
if __name__=='__main__':main()

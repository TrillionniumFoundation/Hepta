"""HIA structural index for the retained heap owner's lossless graph wire.

This private leaf validates representation before a foreign Value operation.
It grants no object, program, budget or public heap authority. The two modes
are the heap's binary-integer input and its reference/opaque output grammar.
All node and child bounds derive from the actual byte extent; the original
128-level representation depth remains unchanged.
"""
from pathlib import Path
from tools.generate_hia_program_llvm_common import document, render_assembly

ROOT = Path(__file__).resolve().parents[1]
SOURCE = r'''
def heap_index(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(o)<32 or length(w)<32:
        return 4294967294
    if length(s)<32 or word(s,0)!=3544429969918740808 or word(s,8)>1 or word(s,24)!=0:
        return 4294967295
    n=word(s,16)
    if n!=length(s)-32 or n==0:
        return 4294967295
    cap=n//16
    if cap>576460752303423389:
        return 4294967295
    need=3136+cap*32
    if length(w)<need:
        put(o,0,3554000119126903112)
        put(o,8,0)
        put(o,16,need)
        put(o,24,1)
        return 1
    put(w,0,0)
    put(w,8,n)
    put(w,16,need)
    put(w,32,n)
    put(w,40,1)
    depth=1
    at=0
    count=0
    while depth!=0:
        frame=32+(depth-1)*24
        stop=get(w,frame)
        remaining=get(w,frame+8)
        if remaining==0:
            if at!=stop:
                return 4294967295
            depth=depth-1
        else:
            if at>stop or stop-at<16:
                return 4294967295
            kind=word(s,32+at)
            size=word(s,40+at)
            allowed=kind<=7 or kind==12
            if word(s,8)==1 and kind<=13:
                allowed=True
            if allowed==False or size>stop-at-16:
                return 4294967295
            end=at+16+size
            put(w,frame+8,remaining-1)
            if count>=cap:
                return 4294967295
            row=3136+count*32
            put(w,row,at)
            put(w,row+8,kind)
            put(w,row+16,size)
            put(w,row+24,end)
            count=count+1
            if kind==5 or kind==6:
                if size<8 or depth>=129:
                    return 4294967295
                children=word(s,48+at)
                if kind==6:
                    if children>9223372036854775807:
                        return 4294967295
                    children=children*2
                if children>(size-8)//16:
                    return 4294967295
                frame=32+depth*24
                put(w,frame,end)
                put(w,frame+8,children)
                depth=depth+1
                at=at+24
            else:
                if scalar(s,at,kind,size,end)==False:
                    return 4294967295
                at=end
    if at!=n:
        return 4294967295
    put(w,0,count)
    put(o,0,3554000119126903112)
    put(o,8,count)
    put(o,16,need)
    put(o,24,0)
    return 0

def scalar(s:readbuf,at:u64,kind:u64,size:u64,end:u64) -> bool:
    if (kind==0 or kind==7) and size!=0:
        return False
    if kind==1 and (size!=1 or byte(s,48+at)>1):
        return False
    if (kind==8 or kind==10 or kind==13) and size!=8:
        return False
    if kind==9 or kind==11:
        if size<8 or size%8!=0:
            return False
        count=word(s,48+at)
        if count!=(size-8)//8:
            return False
    if kind==12:
        if size<1 or byte(s,48+at)>1:
            return False
        if size==1 and byte(s,48+at)!=0:
            return False
        if size>1 and byte(s,31+end)==0:
            return False
    return True

def word(s:readbuf,at:u64) -> u64:
    value=0
    i=0
    while i<8:
        value=value|(byte(s,at+i)<<(8*i))
        i=i+1
    return value

def get(w:mutbuf,at:u64) -> u64:
    value=0
    i=0
    while i<8:
        value=value|(byte(w,at+i)<<(8*i))
        i=i+1
    return value

def put(w:mutbuf,at:u64,value:u64) -> u64:
    i=0
    while i<8:
        store(w,at+i,(value>>(8*i))&255)
        i=i+1
    return 0
'''

def program():
    value = document(SOURCE, 'heap_native_index')
    functions = value['functions']
    blocks = [block for function in functions for block in function['blocks']]
    operations = [op for block in blocks for op in block['ops']]
    if not (len(functions) <= 128 and len(blocks) <= 1536 and len(operations) <= 8192
            and all(len(function['blocks']) <= 256 for function in functions)):
        raise ValueError('heap wire index exceeds original compiler limits')
    return value

def main():
    value = program()
    path = ROOT / 'examples/hia_bootstrap/heap_native_index.hepta'
    path.write_text(render_assembly(value))
    print(path.name, path.stat().st_size, flush=True)
    return value

if __name__ == '__main__':
    main()

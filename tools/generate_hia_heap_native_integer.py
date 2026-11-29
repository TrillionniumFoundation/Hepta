"""Lossless native integer representation for the complete heap Value bridge.

This leaf converts representation only.  It owns no heap/static policy and
does not apply the decimal-digit admission policy to already-held integers.
All scratch and output requirements derive from the actual input extent.
"""
from pathlib import Path
from tools.generate_hia_program_llvm_common import document, render_assembly

ROOT = Path(__file__).resolve().parents[1]
REQUEST = int.from_bytes(b'HIAHIN01', 'little')
REPLY = int.from_bytes(b'HIAHIR01', 'little')
SOURCE = r'''
def heap_integer(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(o)<64:
        return 4294967294
    if length(s)<32 or word(s,0)!=3544418983392397640 or word(s,8)>2 or word(s,24)!=0:
        return 4294967295
    n=word(s,16)
    if n!=length(s)-32 or n==0:
        return 4294967295
    if word(s,8)==1:
        return from_binary(s,o,w,n)
    return from_decimal(s,o,w,n)

def from_decimal(s:readbuf,o:mutbuf,w:mutbuf,n:u64) -> u32:
    at=32
    negative=0
    if byte(s,at)==45:
        negative=1
        at=at+1
    if at==length(s):
        return 4294967295
    if byte(s,at)==48:
        if negative!=0 or at+1!=length(s):
            return 4294967295
    elif byte(s,at)<49 or byte(s,at)>57:
        return 4294967295
    j=at
    while j<length(s):
        if byte(s,j)<48 or byte(s,j)>57:
            return 4294967295
        j=j+1
    cap=(length(s)-at)//9+2
    if cap>2305843009213693943:
        return 4294967295
    need=64+cap*8
    if length(w)<need:
        header(o,1,0,64,need,negative,0,0)
        return 1
    count=0
    while at<length(s):
        take=length(s)-at
        if take>9:
            take=9
        base=1
        value=0
        j=0
        while j<take:
            base=base*10
            value=value*10+byte(s,at+j)-48
            j=j+1
        carry=value
        i=0
        while i<count:
            value=get(w,64+i*8)*base+carry
            put(w,64+i*8,value&4294967295)
            carry=value>>32
            i=i+1
        if carry!=0:
            if count>=cap:
                return 4294967295
            put(w,64+count*8,carry)
            count=count+1
        at=at+take
    bits=0
    low=0
    if count!=0:
        if count>576460752303423487:
            return 4294967295
        top=get(w,64+(count-1)*8)
        while top!=0:
            bits=bits+1
            top=top>>1
        bits=bits+(count-1)*32
        low=get(w,64)
        if count>1:
            low=low|(get(w,72)<<32)
    if negative!=0:
        low=(0-low)&18446744073709551615
    payload=1+(bits+7)//8
    if word(s,8)==2:
        payload=0
    if payload>length(o)-64:
        header(o,2,0,64+payload,need,negative,bits,low)
        return 2
    if payload!=0:
        store(o,64,negative)
        i=0
        while i<payload-1:
            value=get(w,64+(i//4)*8)
            store(o,65+i,(value>>((i%4)*8))&255)
            i=i+1
    header(o,0,payload,64+payload,need,negative,bits,low)
    return 0

def from_binary(s:readbuf,o:mutbuf,w:mutbuf,n:u64) -> u32:
    if n>2305843009213693952:
        return 4294967295
    negative=byte(s,32)
    if negative>1 or (n==1 and negative!=0) or (n>1 and byte(s,length(s)-1)==0):
        return 4294967295
    cap=(n-1)//3+2
    if cap>2305843009213693943:
        return 4294967295
    need=64+cap*8
    if length(w)<need:
        header(o,1,0,64,need,negative,0,0)
        return 1
    count=0
    at=length(s)
    while at>33:
        at=at-1
        carry=byte(s,at)
        i=0
        while i<count:
            value=get(w,64+i*8)*256+carry
            put(w,64+i*8,value%1000000000)
            carry=value//1000000000
            i=i+1
        if carry!=0:
            if count>=cap:
                return 4294967295
            put(w,64+count*8,carry)
            count=count+1
    bits=0
    if n>1:
        top=byte(s,length(s)-1)
        while top!=0:
            bits=bits+1
            top=top>>1
        bits=bits+(n-2)*8
    low=0
    i=0
    while i<n-1 and i<8:
        low=low|(byte(s,33+i)<<(i*8))
        i=i+1
    if negative!=0:
        low=(0-low)&18446744073709551615
    digits=1
    if count!=0:
        top=get(w,64+(count-1)*8)
        digits=decimal_digits(top)+(count-1)*9
    payload=digits+negative
    if payload>length(o)-64:
        header(o,2,0,64+payload,need,negative,bits,low)
        return 2
    if negative!=0:
        store(o,64,45)
    cursor=64+negative
    if count==0:
        store(o,cursor,48)
    else:
        i=count
        while i!=0:
            i=i-1
            value=get(w,64+i*8)
            amount=9
            if i==count-1:
                amount=decimal_digits(value)
            j=amount
            while j!=0:
                j=j-1
                store(o,cursor+j,48+value%10)
                value=value//10
            cursor=cursor+amount
    header(o,0,payload,64+payload,need,negative,bits,low)
    return 0

def decimal_digits(value:u64) -> u64:
    n=1
    while value>=10:
        value=value//10
        n=n+1
    return n

def header(o:mutbuf,status:u64,n:u64,output:u64,work:u64,negative:u64,bits:u64,low:u64) -> u64:
    put(o,0,3544423381438908744)
    put(o,8,status)
    put(o,16,n)
    put(o,24,output)
    put(o,32,work)
    put(o,40,negative)
    put(o,48,bits)
    put(o,56,low)
    return 0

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
    assert str(REQUEST) in SOURCE and str(REPLY) in SOURCE
    result = document(SOURCE, 'heap_native_integer')
    functions = result['functions']
    blocks = [block for function in functions for block in function['blocks']]
    operations = [operation for block in blocks for operation in block['ops']]
    if not (len(functions) <= 128 and len(blocks) <= 1536 and len(operations) <= 8192
            and all(len(function['blocks']) <= 256 for function in functions)):
        raise ValueError('native heap integer representation exceeds original compiler bounds')
    return result


def main():
    result = program()
    path = ROOT/'examples/hia_bootstrap/heap_native_integer.hepta'
    path.write_text(render_assembly(result))
    print(path.name, path.stat().st_size, flush=True)
    return result


if __name__ == '__main__':
    main()

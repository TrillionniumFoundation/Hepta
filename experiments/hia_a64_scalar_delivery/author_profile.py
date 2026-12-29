"""Bind the result convention to a canonical admission, a source and a published image."""
from pathlib import Path
import sys
from types import FunctionType

HERE=Path(__file__).resolve().parent
SCALAR=HERE.parent/"hia_a64_scalar_cli"
sys.path[:0]=[str(HERE),str(SCALAR)]
import scalar_flow as previous
from scalar_adapter import ENTRY,render
from delivery_plan import job,author,need,pin,cold,canonical,json_wire,receipt


def gate(root,catalog):
    owner=job.gate
    return FunctionType(owner.__code__,dict(owner.__globals__,CATALOG=catalog))(root)


def message(label,source,config,catalog,**changes):
    args=dict(input_bytes=len(source),input_sha256=pin(source),request_key=label,target="arm64-v8a")
    args.update(changes)
    doc=dict(schema="hia-agent-worker-request-v1",arguments=args,profile_sha256=pin(config),
             catalog_sha256=pin(catalog),tool=author.COMPILE)
    body=json_wire(doc)
    return json_wire(dict(doc,request_sha256=pin(body))),body


# The approved table has four rows, each request digest, original digest and
# product digest. The two odd rows have an explicit result="u32le" argument.
POLICY="""
def matched(o:mutbuf, a:u64, b:u64, n:u64) -> bool:
    i = 0
    while i < n:
        if byte(o,a+i) != byte(o,b+i):
            return False
        i = i+1
    return True

def permit(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    if unsigned(s,3,3) != 0:
        return deny(o,45)
    op = byte(s,1)
    key = byte(s,2)
    if op != 114 and op != 115:
        return deny(o,46)
    if key < 97 or key > 100:
        return deny(o,46)
    sep = 6
    while sep < length(s):
        if byte(s,sep) == 0:
            return route(s,o,w,op,key,sep)
        sep = sep+1
    return deny(o,46)

def route(s:readbuf, o:mutbuf, w:mutbuf, op:u64, key:u64, sep:u64) -> u64:
    n = length(s)-sep-1
    if sep > 1024 or n > 4096 or sep <= 6 or n < 1:
        return deny(o,46)
    copy(s,6,o,0,sep-6)
    if widen(hash_sha256(o,w,sep-6)) != 32:
        return deny(o,46)
    hexdigest(o,4096,w)
    copy(s,sep+1,o,0,n)
    if widen(hash_sha256(o,w,n)) != 32:
        return deny(o,46)
    hexdigest(o,4160,w)
    table(o,4224)
    start = 4224+(key-97)*192
    if matched(o,4096,start,128) == False:
        return deny(o,46)
    store(o,0,choose(op == 114,82,67))
    store(o,1,key)
    i = 0
    while i < 128:
        store(o,i+2,byte(o,4096+i))
        i = i+1
    return 130

def authentic(s:readbuf, at:u64, o:mutbuf) -> bool:
    key = byte(s,at)
    if key < 97 or key > 100:
        return False
    table(o,0)
    return equal(s,at+1,o,(key-97)*192,128)

def claim(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    if length(s) <= 262 or length(s) > 4358:
        return deny(o,50)
    if same(s,4,133,129) == False or authentic(s,4,o) == False:
        return deny(o,50)
    if unsigned(s,1,3) != 0:
        return deny(o,47)
    n = length(s)-262
    copy(s,262,o,0,n)
    if widen(hash_sha256(o,w,n)) != 32:
        return deny(o,58)
    hexdigest(o,0,w)
    if equal(s,69,o,0,64) == False:
        return deny(o,58)
    store(o,0,66)
    if ((byte(s,4)-97) & 1) == 0:
        return copy(s,262,o,1,n)
    i = 262
    while i < length(s):
        if byte(s,i) == 10:
            return typed(s,o,i+1)
        i = i+1
    return deny(o,58)

def typed(s:readbuf, o:mutbuf, i:u64) -> u64:
    at = entry_prefix(o,1)
    changed = 0
    while i < length(s):
        c = byte(s,i)
        if byte(s,i-1) == 102 and (c == 48 or c == 49):
            c = c+2
            changed = changed+1
        store(o,at,c)
        at = at+1
        i = i+1
    if changed != 3:
        return deny(o,58)
    return at

def finalize(s:readbuf, o:mutbuf, w:mutbuf, command:u64, start:u64) -> u64:
    at = publish(s,o,w,command,2,start,0)
    if at < 128:
        return deny(o,52)
    hexdigest(o,1024,w)
    table(o,1088)
    pos = 1088+128+(byte(s,1)-97)*192
    if matched(o,1024,pos,64) == False:
        return deny(o,57)
    return at

def complete(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    if length(s) < 133:
        return deny(o,48)
    if authentic(s,1,o) == False or unsigned(s,130,3) != 0:
        return deny(o,48)
    return finalize(s,o,w,80,133)

def reopen(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    if length(s) < 268:
        return deny(o,50)
    if same(s,1,130,129) == False or authentic(s,1,o) == False:
        return deny(o,50)
    n = unsigned(s,259,6)
    if n > 512 or n+268 > length(s) or unsigned(s,265,3) != 0:
        return deny(o,51)
    at = finalize(s,o,w,76,n+268)
    if at < 128:
        return at
    if at != n+1:
        return deny(o,52)
    if equal(s,268,o,1,n) == False:
        return deny(o,52)
    return at

def pair(s:readbuf, o:mutbuf) -> u64:
    if length(s) != 257:
        return deny(o,59)
    table(o,128)
    i = 0
    while i < 2:
        at = 256+384*i
        if equal(s,1+i*128,o,at,64) and equal(s,65+i*128,o,at+192,64):
            copy(s,1+i*128,o,i*64,64)
        else:
            damaged(o,i*64)
        i = i+1
    return 128
"""


def program(rows,metadata,config,catalog):
    from tools.generate_hia_worker_request import hash_program
    need(tuple(rows)==("a","b","c","d"),"fixed profile order")
    originals=author.old.POLICY
    first=originals[:originals.index("def permit(")].replace("return claim(s,o)","return claim(s,o,w)")
    first=first.replace("    return deny(o,56)","    if tag == 86:\n        return pair(s,o)\n    return deny(o,56)")
    code=first+POLICY+originals[originals.index("def publish("):originals.index("def reopen(")]
    template=render(ENTRY)
    prefix=template[:template.index(b"fn f2(")]
    bindings=b""
    for key,(body,source,compiled,image) in rows.items():
        if key in "bd":
            need(compiled.startswith(prefix) and b'"result":"u32le"' in body,"unsigned result")
        else:
            need(compiled==source and b'"result"' not in body,"default result")
        bindings+=(pin(body)+pin(source)+pin(image)).encode()
    words=dict(table=bindings,damaged=pin(b"x"),load_profile=pin(metadata)+pin(config)+pin(catalog),
               entry_prefix=prefix,exit_head='{"cancelled":false,"exit_code":',bytes_head=',"output_bytes":',
               output_hash=',"output_complete":true,"output_sha256":"',request_hash='","request_sha256":"',
               ending='","timed_out":false}')
    for name,text in words.items():
        literal=text if isinstance(text,bytes) else text.encode("ascii")
        code+=f"\ndef {name}(o:mutbuf, at:u64) -> u64:\n"
        for i in range(0,len(literal),8):
            chunk=literal[i:i+8]
            code+=f"    word(o,at+{i},{int.from_bytes(chunk,'little')})\n"
        code+=f"    return at+{len(literal)}\n"
    return render(code+"\n"+hash_program())

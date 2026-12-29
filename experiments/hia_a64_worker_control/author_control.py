"""Verified HIA policy for a finite source-partition queue and its receipt journal."""
from hashlib import sha256
from pathlib import Path
import sys

# The checked-in utility authors also match 9c71ac0fb65b2c4dc3c2965a9e5e7d5714f9f8a8.
AUTHORS={
    "worker_request":"62ffc9c4fe9fb4c7764639cb075204a075be3b5de53edab428755ea6df6ee8cd",
    "sha256":"dd0e18170833b4e40f0719b69f015bcbf5683c5208213e61fc835faba7892b3a",
    "artifact_publication":"80f66021e7b3fdb97360bab5d2624561822937d3952a4d36972a17ffdffcf56b"
}

# Commands are single ASCII tags. The shell has no status table, expected job
# answers, JSON formatter, catalog parser, input digest policy or recovery rules.
POLICY="""
def supervise(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 1 or length(s) > 262144 or length(o) < 262144 or length(w) < 8192:
        return 4294967295
    tag = byte(s,0)
    if tag == 65 and length(s) >= 132:
        return profile(s,o,w)
    if tag == 81 and length(s) >= 6:
        return permit(s,o,w)
    if tag == 67 and length(s) >= 68:
        return claim(s,o)
    if tag == 68 and length(s) >= 69:
        return complete(s,o,w)
    if tag == 82 and length(s) >= 138:
        return reopen(s,o,w)
    return deny(o,56)

def widen(value:u32) -> u64:
    return value

def deny(o:mutbuf, reason:u64) -> u64:
    store(o,0,33)
    tens = 0
    while reason >= 10:
        tens = tens+1
        reason = reason-10
    store(o,1,48+tens)
    store(o,2,48+reason)
    return 3

def unsigned(s:readbuf, pos:u64, count:u64) -> u64:
    value = 0
    i = 0
    while i < count:
        c = byte(s,pos+i)
        if c < 48 or c > 57:
            return 1000000
        value = value*10+c-48
        i = i+1
    return value

def same(s:readbuf, a:u64, b:u64, n:u64) -> bool:
    i = 0
    while i < n:
        if byte(s,a+i) != byte(s,b+i):
            return False
        i = i+1
    return True

def equal(s:readbuf, pos:u64, o:mutbuf, at:u64, n:u64) -> bool:
    i = 0
    while i < n:
        if byte(s,pos+i) != byte(o,at+i):
            return False
        i = i+1
    return True

def copy(s:readbuf, pos:u64, o:mutbuf, at:u64, n:u64) -> u64:
    i = 0
    while i < n:
        store(o,at+i,byte(s,pos+i))
        i = i+1
    return at+n

def word(o:mutbuf, at:u64, value:u64) -> u64:
    i = 0
    while i < 8:
        store(o,at+i,value & 255)
        value = value >> 8
        i = i+1
    return 0

def digit(v:u64) -> u64:
    return choose(v < 10,48+v,87+v)

def number(o:mutbuf, at:u64, value:u64) -> u64:
    scale = 6
    started = False
    while scale > 0:
        scale = scale-1
        pos = 0
        power = 1
        while pos < scale:
            power = power*10
            pos = pos+1
        count = 0
        while value >= power:
            value = value-power
            count = count+1
        if started or count != 0 or scale == 0:
            started = True
            store(o,at,48+count)
            at = at+1
    return at

def hexdigest(o:mutbuf, at:u64, w:mutbuf) -> u64:
    i = 0
    while i < 32:
        v = byte(w,length(w)-3008+i)
        store(o,at+2*i,digit(v >> 4))
        store(o,at+2*i+1,digit(v & 15))
        i = i+1
    return at+64

def profile(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    if unsigned(s,1,3) != 0 or length(s) != 668:
        return deny(o,42)
    copy(s,132,o,0,536)
    if widen(hash_sha256(o,w,536)) != 32:
        return deny(o,42)
    a = hexdigest(o,0,w)
    a = copy(s,4,o,a,128)
    load_profile(o,a)
    i = 0
    while i < 192:
        if byte(o,i) != byte(o,a+i):
            return deny(o,42+(i >> 6))
        i = i+1
    store(o,0,81)
    return 1

def permit(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    if unsigned(s,3,3) != 0:
        return deny(o,45)
    op = byte(s,1)
    key = byte(s,2)
    if op != 114 and op != 115 and op != 105:
        return deny(o,46)
    if key != 97 and key != 98 and key != 115 and key != 105:
        return deny(o,46)
    sep = 6
    while sep < length(s):
        if byte(s,sep) == 0:
            return match_request(s,o,w,op,key,sep)
        sep = sep+1
    return deny(o,46)

def match_request(s:readbuf, o:mutbuf, w:mutbuf, op:u64, key:u64, sep:u64) -> u64:
    n = length(s)-sep-1
    if n < 2 or n > 250000:
        return deny(o,46)
    if byte(s,sep+1) != 4:
        return deny(o,46)
    copy(s,sep+1,o,0,n)
    if widen(hash_sha256(o,w,n)) != 32:
        return deny(o,46)
    at = prefix(o,0)
    at = number(o,at,n)
    at = input_hash(o,at)
    at = hexdigest(o,at,w)
    at = key_prefix(o,at)
    if key == 97:
        at = key_a(o,at)
    elif key == 98:
        at = key_b(o,at)
    elif key == 115:
        at = key_s(o,at)
    else:
        at = key_i(o,at)
    at = suffix(o,at)
    if at != sep-6:
        return deny(o,46)
    if equal(s,6,o,0,at) == False:
        return deny(o,46)
    if widen(hash_sha256(o,w,at)) != 32:
        return deny(o,46)
    store(o,0,choose(op == 114,82,67))
    return hexdigest(o,1,w)

def claim(s:readbuf, o:mutbuf) -> u64:
    if length(s) != 132:
        return deny(o,50)
    if same(s,4,68,64) == False:
        return deny(o,50)
    if unsigned(s,1,3) != 0:
        return deny(o,47)
    store(o,0,68)
    return 1

def complete(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    rc = unsigned(s,66,3)
    if rc != 0 and rc != 75 and rc != 2:
        return deny(o,48)
    if byte(s,1) == 105:
        return deny(o,49)
    if byte(s,1) != 115:
        return deny(o,48)
    return publish(s,o,w,80,2,69,rc)

def publish(s:readbuf, o:mutbuf, w:mutbuf, command:u64, request:u64, start:u64, rc:u64) -> u64:
    size = length(s)-start
    if (rc != 0 and size != 0) or (rc == 0 and size == 0):
        return deny(o,52)
    copy(s,start,o,0,size)
    if widen(hash_sha256(o,w,size)) != 32:
        return deny(o,52)
    store(o,0,command)
    at = exit_head(o,1)
    at = number(o,at,rc)
    at = bytes_head(o,at)
    at = number(o,at,size)
    at = output_hash(o,at)
    at = hexdigest(o,at,w)
    at = request_hash(o,at)
    at = copy(s,request,o,at,64)
    return ending(o,at)

def reopen(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    if same(s,1,65,64) == False:
        return deny(o,50)
    n = unsigned(s,129,6)
    if n > 512 or n+138 > length(s):
        return deny(o,50)
    if n == 0 and length(s) == 138:
        if byte(s,135) != 45 or byte(s,136) != 45 or byte(s,137) != 45:
            return deny(o,52)
        store(o,0,85)
        at = unknown(o,1)
        at = copy(s,1,o,at,64)
        return ending(o,at)
    rc = unsigned(s,135,3)
    if rc != 0 and rc != 75 and rc != 2:
        return deny(o,51)
    at = publish(s,o,w,84,1,n+138,rc)
    if at != n+1 or at < 128:
        return deny(o,52)
    if equal(s,138,o,1,n) == False:
        return deny(o,52)
    return at
"""


def build(metadata,profile,catalog):
    from tools.generate_hia_artifact_publication import document
    from hepta.hia_agent_assembly import render_assembly
    from tools.generate_hia_worker_request import hash_program
    for key,identity in AUTHORS.items():
        raw=Path(sys.modules["tools.generate_hia_"+key].__file__).read_bytes()
        if sha256(raw).hexdigest()!=identity:
            raise ValueError("unexpected author "+key)
    words={
        "load_profile":metadata+profile+catalog,
        "prefix":'{"arguments":{"input_bytes":',
        "input_hash":',"input_sha256":"',
        "key_prefix":'","parts":4,"request_key":"',
        "key_a":"alpha","key_b":"beta","key_s":"stopped","key_i":"invalid",
        "suffix":'"},"catalog_sha256":"'+catalog+'","profile_sha256":"'+profile+
                 '","schema":"hia-agent-worker-request-v1","tool":"fixture_partition"}',
        "exit_head":'{"cancelled":false,"exit_code":',
        "bytes_head":',"output_bytes":',
        "output_hash":',"output_complete":true,"output_sha256":"',
        "request_hash":'","request_sha256":"',
        "unknown":'{"cancelled":false,"effect_outcome":"unknown","exit_code":null,"output_complete":false,'+
                  '"output_durable":false,"request_sha256":"',
        "ending":'","timed_out":false}',
    }
    source=POLICY
    for name,word in words.items():
        source+=f"\ndef {name}(o:mutbuf, at:u64) -> u64:\n"
        for pos in range(0,len(word),8):
            chunk=word[pos:pos+8].encode("ascii")
            source+=f"    word(o,at+{pos},{int.from_bytes(chunk,'little')})\n"
        source+=f"    return at+{len(word)}\n"
    return render_assembly(document(source+"\n"+hash_program(),"selfhost_exec")).encode()

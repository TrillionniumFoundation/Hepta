"""Incremental HIA reader and serialized publication. The page is retained separately from the input chunk."""
from route import special,replace
import store_owner as old

SCAN = r'''
def private_root(o:mutbuf,w:mutbuf,phase:u64,result:u64) -> u32:
    if phase == 52:
        if result < 3 or result >= 65536:
            return 0
        put(w,ROOTFD,result)
        return call(o,w,53,80,result,STAT,0,0,0,0,0)
    if result != 0 or getn(w,STAT+16,4) != 16832 or getn(w,STAT+24,4) != get(w,UID):
        return 0
    return known_root(o,w)

def pull(o:mutbuf,w:mutbuf) -> u32:
    n = get(w,SIZE)-get(w,COUNT)+1
    if n > 65535:
        n = 65535
    return call(o,w,30,63,get(w,FD),CHUNK,n,0,0,0,0)

def clock_ns(w:mutbuf,at:u64) -> u64:
    return get(w,at)*1000000000+get(w,at+8)

def continuation(w:mutbuf,n:u64) -> bool:
    remaining = get(w,REMAINING)
    low = get(w,LOW)
    high = get(w,HIGH)
    i = 0
    while i < n:
        ch = byte(w,CHUNK+i)
        if remaining != 0:
            if ch < low or ch > high:
                return False
            low = 128
            high = 191
            remaining = remaining-1
        elif ch >= 128:
            low = 128
            high = 191
            if ch >= 194 and ch <= 223:
                remaining = 1
            elif ch >= 224 and ch <= 239:
                remaining = 2
                if ch == 224:
                    low = 160
                if ch == 237:
                    high = 159
            elif ch >= 240 and ch <= 244:
                remaining = 3
                if ch == 240:
                    low = 144
                if ch == 244:
                    high = 143
            else:
                return False
        i = i+1
    put(w,REMAINING,remaining)
    put(w,LOW,low)
    put(w,HIGH,high)
    return True

def capture_page(w:mutbuf,n:u64) -> u64:
    start = get(w,COUNT)
    offset = get(w,OFFSET)
    left = choose(start > offset,start,offset)
    right = start+n
    if right > offset+get(w,LIMIT):
        right = offset+get(w,LIMIT)
    if left < right:
        copy_state(w,CHUNK+(left-start),DATA+(left-offset),right-left)
        put(w,COPIED,get(w,COPIED)+(right-left))
    put(w,COUNT,start+n)
    put(w,BYTES,start+n)
    put(w,BLOCKS,get(w,BLOCKS)+1)
    return 0

def scan_phase(o:mutbuf,w:mutbuf,phase:u64,result:u64) -> u32:
    if phase == 30:
        if result == NEG4:
            return pull(o,w)
        if result > 65535 or result > get(w,SIZE)-get(w,COUNT):
            return 0
        if result == 0:
            if get(w,COUNT) != get(w,SIZE):
                return 0
            if get(w,REMAINING) != 0:
                put(w,BINARY,1)
            return sha(o,w,31,2,1)
        if get(w,BINARY) == 0 and continuation(w,result) == False:
            put(w,BINARY,1)
        capture_page(w,result)
        copy_state(w,CHUNK,SHA_INPUT+1,result)
        return sha(o,w,29,1,result+1)
    if phase == 31:
        if result != 32 or get(w,BLOCKS) != get(w,HASHES):
            return 0
        return call(o,w,9,80,get(w,FD),STAT+256,0,0,0,0,0)
    if result != 0:
        return 0
    if phase == 25 or phase == 26:
        return answer(o,w,choose(phase == 25,3,4))
    if phase == 27:
        put(w,BEGAN,clock_ns(w,TIME_BUF))
        put(w,BINARY,0)
        put(w,REMAINING,0)
        put(w,BLOCKS,0)
        put(w,HASHES,0)
        put(w,BYTES,0)
        put(w,COPIED,0)
        return sha(o,w,28,0,1)
    if phase == 29:
        put(w,HASHES,get(w,HASHES)+1)
    return pull(o,w)

def lock_phase(o:mutbuf,w:mutbuf,phase:u64,result:u64) -> u32:
    if phase == 32:
        if result < 3 or result >= 65536:
            return 0
        put(w,LOCKFD,result)
        return call(o,w,33,80,result,STAT,0,0,0,0,0)
    if phase == 34 and result == NEG4:
        return call(o,w,34,32,get(w,LOCKFD),2,0,0,0,0,0)
    if result != 0:
        return 0
    if phase == 33:
        if private_file(w,STAT) == False or get(w,STAT+48) != 0:
            return 0
        return call(o,w,36,113,1,TIME_BUF,0,0,0,0,0)
    if phase == 36:
        put(w,WAITING,clock_ns(w,TIME_BUF))
        return call(o,w,34,32,get(w,LOCKFD),2,0,0,0,0,0)
    if phase == 34:
        return call(o,w,35,113,1,TIME_BUF,0,0,0,0,0)
    if phase == 35:
        put(w,HELD,clock_ns(w,TIME_BUF))
        return call(o,w,40,56,get(w,ROOTFD),STAGE,559297,256,0,0,0)
    if phase == 37:
        put(w,DONE,clock_ns(w,TIME_BUF))
        return call(o,w,38,57,get(w,LOCKFD),0,0,0,0,0,0)
    if phase == 38:
        return answer(o,w,0)
    return 0
'''

BASE = 325<<20
LIMIT_ERROR = '"error":{"code":"E_HIA_ARTIFACT_LIMIT","details_artifact":null,"message":"artifact exceeds the 64 MiB limit","phase":"admission","retry_action":"correct_input"},'


def source():
    entry = replace(old.ENTRY,"    if phase >= 6 and phase <= 11:", """    if phase >= 25 and phase <= 31:
        return scan_phase(o,w,phase,result)
    if phase >= 32 and phase <= 38:
        return lock_phase(o,w,phase,result)
    if phase >= 6 and phase <= 11:""")
    entry = replace(entry,"        return open_read(o,w,0,NAME)", """        text_dir(w, DIR_NAME)
        return call(o,w,52,56,NEG100,DIR_NAME,573440,0,0,0,0)
    if phase == 52 or phase == 53:
        return private_root(o,w,phase,result)""")
    h = old.HASH
    cursor = h[h.index("        row = field(w,F_CURSOR)"):h.index("    if why == 3:")]
    h = h[:h.index("    if why == 2:")]+h[h.index("    if why == 3:"):]
    h = replace(h,"        return prepare(o,w)", "        return open_read(o,w,0,NAME)")
    h = replace(h,"        return call(o,w,40,56,NEG100,STAGE,559297,256,0,0,0)",
                "        text_lock(w, GATE)\n        return call(o,w,32,56,get(w,ROOTFD),GATE,559104,0,0,0,0)")
    cursor = cursor.replace("return prepare(o,w)", "return open_read(o,w,0,NAME)")
    entry += "\ndef known_root(o:mutbuf,w:mutbuf) -> u32:\n        put(w,LEN,MAX_FILE)\n"+cursor
    read = replace(old.READ,"        if n > MAX_FILE or (kind != 0 and n != 8):", """        if kind == 0:
            if n > MAX_FILE:
                return call(o,w,26,57,get(w,FD),0,0,0,0,0,0)
            if get(w,OFFSET) != 0 and get(w,OFFSET) >= n:
                return call(o,w,25,57,get(w,FD),0,0,0,0,0,0)
            put(w,COUNT,0)
            put(w,SIZE,n)
            put(w,LEN,n)
            return call(o,w,27,113,1,TIME_BUF,0,0,0,0,0)
        if n != 8:""")
    read = replace(read,"        put(w,LEN,get(w,SIZE))\n        return digest(o,w,2,DATA,get(w,SIZE))",
                   """        encode_hex(w,SHA_OUTPUT,OBSERVED)
        if equal(w,OBSERVED,EXPECTED,64) == False:
            return answer(o,w,2)
        return prepare(o,w)""")
    read = replace(read,"    return staged(w)","    put(w,RESUMED,1)\n    return staged(w)")
    write = replace(old.WRITE,"        return answer(o,w,0)","        return call(o,w,37,113,1,TIME_BUF,0,0,0,0,0)")
    page = replace(old.PAGE,"    valid = utf8(w,DATA,size)\n    put(w,BINARY,choose(valid,0,1))\n    src = DATA+offset",
                   "    if n != get(w,COPIED):\n        return 0\n    valid = get(w,BINARY) == 0\n    src = DATA")
    page = replace(page,"    at = text_identity(w, at)",
                   "    if status == 4:\n        at = text_err4(w, at)\n    at = text_identity(w, at)")
    read = read.replace("NEG100","get(w,ROOTFD)")
    write = write.replace("NEG100","get(w,ROOTFD)")
    write = replace(write,"text_dir(w, DIR_NAME)","text_current(w, DIR_NAME)")
    text = dict(old.TEXT,err4=LIMIT_ERROR,lock="publication.lock\0",dir="..\0",current=".\0")

    def bind(fn,**kw):
        original = special(fn,**kw)
        def emit(raw,*,text,extra):
            extra.update(MAX_FILE=67108864,CHUNK=326*1048576+131072,REMAINING=BASE+512,
                         LOW=BASE+520,HIGH=BASE+528,TIME_BUF=BASE+544,LOCKFD=BASE+576,ROOTFD=BASE+584,GATE=BASE+608,
                         BYTES=BASE+640,COPIED=BASE+648,BLOCKS=BASE+656,HASHES=BASE+664,
                         BEGAN=BASE+672,WAITING=BASE+680,HELD=BASE+688,DONE=BASE+696,RESUMED=BASE+704)
            return original(raw,text=text,extra=extra)
        return emit

    return special(old.source,ENTRY=entry+SCAN,HASH=h,READ=read,WRITE=write,PAGE=page,TEXT=text,special=bind)()

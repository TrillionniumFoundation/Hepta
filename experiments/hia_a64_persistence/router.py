"""Original archive owners under a strictly local HIA continuation and AArch64 syscall adapter."""
import re
import controller as legacy
from tools.generate_hia_mcp_service import document
from hepta.hia_agent_assembly import render_assembly
from packet import need

ROLES = {1:"files", 2:"records", 3:"archive", 4:"layout", 5:"retention", 6:"root", 7:"scan", 8:"write",
         11:"open", 16:"archive_query", 18:"index", 19:"json", 20:"index_tree"}
STATE = 32 << 20
MEM = STATE+4096
SYSCALLS = {17:[0], 26:[], 27:[1], 32:[], 34:[1], 35:[1], 276:[1,3], 38:[1,3], 56:[1], 57:[],
            61:[1], 63:[1], 64:[1], 67:[1], 68:[1], 79:[1,2], 80:[1], 82:[], 113:[1], 174:[], 278:[0]}
CONSTANTS = dict(MEM=MEM, PLAN=STATE, STATE=STATE, INPUT=262144, RECORD=278528, QUERY=16 << 20, TIME=271424,
                 NONE=2**64-1, NEG100=2**64-100, FAILED=2**64-4095, NFRAME=69632)
SOURCE = r'''
def control(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(o) != 1048576 or length(w) != MEM:
        return 0
    if get(o,64) == 11936128518282651045:
        if length(s) != 288:
            return 0
        fill_range(o,0,4096,0)
        mode = word_load(s,0)
        if mode < 1 or mode > 5:
            return 0
        put(o,272,mode)
        if mode <= 3:
            copy_in(s,w,32,RECORD,256)
            if hex64(w,RECORD) == False:
                return 0
            if mode != 3:
                if hex64(w,RECORD+64) == False or get(w,RECORD+200) > 2:
                    return 0
                n = get(w,RECORD+192)
                if n == 0 or n > 64:
                    return 0
                j = 0
                while j < n:
                    ch = byte(w,RECORD+128+j)
                    if (ch < 97 or ch > 122) and ch != 95:
                        return 0
                    j = j+1
        else:
            take = word_load(s,8)
            after = word_load(s,16)
            if take > 32 or (take == 0 and mode == 4) or (after != 0 and after != 64):
                return 0
            put(w,INPUT+88,take)
            put(w,INPUT+96,after)
            copy_in(s,w,32,INPUT+128,128)
            if hex64(w,INPUT+128) == False or (after == 64 and hex64(w,INPUT+192) == False):
                return 0
        put(w,312,mode)
        put(w,128,NONE)
        put(w,144,NONE)
        put(w,152,NONE)
        put(w,168,NONE)
        put(w,176,NONE)
        fill_range(w,524288,2048,255)
        return io(o,201,174,0,0,0,0,0)
    ticks = get(o,256)
    if ticks >= 30000:
        return finish(o,w,111)
    put(o,256,ticks+1)
    stage = get(o,96)
    rc = get(o,8)
    if stage != 0:
        put(o,96,0)
        if stage == 206:
            if rc == 0:
                put(w,PLAN+128,get(o,16))
                put(w,PLAN+136,get(o,24))
            else:
                put(o,296,276)
                put(o,304,rc)
            put(w,8,rc)
            return next_role(o,w)
        if stage == 207:
            if rc != 18446744073709551614:
                return finish(o,w,129)
            put(w,PLAN+128,0)
            put(w,PLAN+136,0)
            put(w,8,0)
            return next_role(o,w)
        if stage == 1:
            if rc == 0:
                if get(o,88) == 80:
                    stat(w,get(o,24))
                if get(o,88) == 79:
                    stat(w,get(o,32))
            if rc >= FAILED and rc != 18446744073709551614 and rc != 18446744073709551605 and rc != 18446744073709551599:
                put(o,296,get(o,88))
                put(o,304,rc)
            put(w,8,rc)
            return next_role(o,w)
        if rc >= FAILED:
            put(w,104,rc)
            return finish(o,w,stage)
        if stage == 201:
            put(w,24,rc)
            return io(o,202,17,INPUT+512,4096,0,0,0)
        if stage == 202:
            if rc < 2 or rc > 4096 or byte(w,INPUT+512+rc-1) != 0:
                return finish(o,w,112)
            put(w,INPUT+80,rc-1)
            put(w,16384,46)
            return io(o,203,56,NEG100,16384,573440,0,0)
        if stage == 203:
            if rc < 3:
                return finish(o,w,113)
            put(w,INPUT+32,rc)
            return io(o,204,32,rc,6,0,0,0)
        if stage == 204:
            put(w,240,1)
            if get(o,272) <= 3:
                return entry(o,w,11,0,1,0,0)
            return io(o,205,113,1,TIME,0,0,0)
        if stage == 205:
            if word_load(s,24) == 0:
                put(w,INPUT+256,get(w,TIME)+3)
                put(w,INPUT+264,get(w,TIME+8))
            put(w,16,16)
            return next_role(o,w)
        return finish(o,w,114)
    role = get(o,0)
    if role == 19 or role == 20:
        put(w,8,rc)
        return next_role(o,w)
    if rc == 1:
        return translate(o,w)
    if rc == 4 or rc == 8:
        target = choose(rc == 4,19,20)
        count_role(o,target)
        return request(o,target,get(w,PLAN),get(w,PLAN+8),get(w,PLAN+16),get(w,PLAN+24),get(w,PLAN+32),get(w,PLAN+40))
    if rc == 6:
        return next_role(o,w)
    return finish(o,w,115)

def next_role(o:mutbuf,w:mutbuf) -> u32:
    module = get(w,16)
    phase = get(w,0)
    mode = get(o,272)
    if module == 27:
        if get(w,48) == NONE or get(w,96) != 0:
            return finish(o,w,choose(get(w,96) == 0,116,get(w,96)))
        if phase == 1:
            if mode == 3:
                return entry(o,w,3,3,2,RECORD,278784)
            return entry(o,w,3,4,2,RECORD,choose(mode == 1,1,0))
        if phase == 2:
            if get(w,48) == 18446744073709551614:
                return finish(o,w,117)
            return finish(o,w,0)
        return finish(o,w,118)
    if module == 12 and mode >= 4:
        return finish(o,w,get(w,96))
    if (module < 1 or module > 8) and module != 11 and module != 16 and module != 18:
        return finish(o,w,119)
    count_role(o,module)
    pos = 2816+(get(o,256) & 63)*8
    put(o,pos,module*1024+phase)
    return request(o,module,0,0,PLAN,128,0,STATE)

def count_role(o:mutbuf,target:u64) -> u64:
    loc = 320+target*8
    put(o,loc,get(o,loc)+1)
    return 0

def entry(o:mutbuf,w:mutbuf,module:u64,op:u64,phase:u64,a:u64,b:u64) -> u32:
    fill_range(w,NFRAME,4096,0)
    put(w,NFRAME,27)
    put(w,NFRAME+8,phase)
    put(w,NFRAME+16,op)
    put(w,NFRAME+64,a)
    put(w,NFRAME+72,b)
    put(w,32,1)
    put(w,16,module)
    put(w,0,0)
    put(w,8,0)
    return next_role(o,w)

def finish(o:mutbuf,w:mutbuf,status:u64) -> u32:
    fill_range(o,0,256,0)
    put(o,264,status)
    put(o,280,get(w,104))
    put(o,288,get(w,96))
    if status != 0:
        return 4096
    fill_range(o,2816,512,0)
    mode = get(o,272)
    if mode == 3:
        send(w,o,278784,4096,256)
        return 4352
    if mode == 4 or mode == 5:
        n = get(w,400)
        if n < 66 or n > 65600:
            return 0
        send(w,o,QUERY+64,4096,n-64)
        return done_size(4032+n)
    return 4096

def done_size(n:u64) -> u32:
    return n

def hex64(w:mutbuf,p:u64) -> bool:
    i = 0
    while i < 64:
        ch = byte(w,p+i)
        if (ch < 48 or ch > 57) and (ch < 97 or ch > 102):
            return False
        i = i+1
    return True

def stat(w:mutbuf,p:u64) -> u64:
    mode = get(w,p+16) & 4294967295
    links = get(w,p+16) >> 32
    uid = get(w,p+24) & 4294967295
    gid = get(w,p+24) >> 32
    put(w,p+16,links)
    put(w,p+24,mode | (uid << 32))
    put(w,p+32,gid)
    return 0

def io(o:mutbuf,stage:u64,num:u64,a:u64,b:u64,c:u64,d:u64,e:u64) -> u32:
    put(o,16,a)
    put(o,24,b)
    put(o,32,c)
    put(o,40,d)
    put(o,48,e)
    put(o,56,0)
    put(o,88,num)
    put(o,96,stage)
    put(o,512+num*8,get(o,512+num*8)+1)
    return 2

def safe_leaf(w:mutbuf,p:u64) -> bool:
    if byte(w,p) == 0 or (byte(w,p) == 46 and byte(w,p+1) == 46 and byte(w,p+2) == 0):
        return False
    i = 0
    while i < 256:
        if byte(w,p+i) == 0:
            return True
        if byte(w,p+i) == 47:
            return False
        i = i+1
    return False
'''

TRANSLATE = r'''
def translate(o:mutbuf,w:mutbuf) -> u32:
    number = get(w,PLAN)
    a = get(w,PLAN+8)
    b = get(w,PLAN+16)
    c = get(w,PLAN+24)
    d = get(w,PLAN+32)
    e = get(w,PLAN+40)
    mask = get(w,PLAN+56)
    # The Android adapter publishes with RENAME_NOREPLACE. The staging
    # name has already been removed atomically. Verify that fact without
    # removing any file that could have appeared under the same name.
    if get(w,PLAN+128) != 0:
        if get(w,16) != 8 or get(w,0) != 9 or number != 263 or mask != 12 or c != 0 or a != get(w,PLAN+128) or b != get(w,PLAN+136):
            return finish(o,w,130)
        return io(o,207,79,a,b,20000,256,0)
    if get(w,PLAN+48) != 0:
        return finish(o,w,120)
    if number == 318 and mask == 3 and b > 0 and b <= 32 and c == 0:
        return io(o,1,278,a,b,0,0,0)
    if number == 228 and mask == 12 and a == 1:
        return io(o,1,113,1,b,0,0,0)
    if number == 294 and mask == 0 and a == 526336:
        return io(o,1,26,a,0,0,0,0)
    if number == 257 and a == NEG100 and mask == 12 and get(w,b) & 65535 == 47 and c == 2818048:
        return io(o,1,56,a,b,2670592,0,0)
    if a < 3 or a >= 65536:
        return finish(o,w,121)
    if number == 3 and mask == 0:
        return io(o,1,57,a,0,0,0,0)
    if number == 74 and mask == 0:
        return io(o,1,82,a,0,0,0,0)
    if number == 254 and mask == 12 and c == 16781262:
        if get(w,b) != PROC1 or get(w,b+6) != PROC2:
            return finish(o,w,122)
        i = 14
        while i < 20:
            ch = byte(w,b+i)
            if ch == 0 and i > 14:
                return io(o,1,27,a,b,c,0,0)
            if ch < 48 or ch > 57:
                return finish(o,w,123)
            i = i+1
        return finish(o,w,124)
    if number == 5 and mask == 12:
        return io(o,1,80,a,b,0,0,0)
    if mask == 12 and c > 0 and c <= 65537:
        if number == 0:
            return io(o,1,63,a,b,c,0,0)
        if number == 1:
            return io(o,1,64,a,b,c,0,0)
        if number == 17:
            return io(o,1,67,a,b,c,d,0)
        if number == 18:
            return io(o,1,68,a,b,c,d,0)
        if number == 217:
            return io(o,1,61,a,b,c,0,0)
    if safe_leaf(w,b) == False:
        return finish(o,w,125)
    if number == 257 and mask == 12:
        if c != 720896 and c != 2818048 and c != 657408 and c != 655553 and c != 4915202:
            return finish(o,w,126)
        if d != 0 and d != 384:
            return finish(o,w,127)
        flags = (c & 18446744073709355007) | ((c & 196608) >> 2)
        return io(o,1,56,a,b,flags,d,0)
    if number == 258 and mask == 12 and c == 448:
        return io(o,1,34,a,b,c,0,0)
    if number == 262 and mask == 60 and d == 256:
        return io(o,1,79,a,b,c,d,0)
    if number == 263 and mask == 12 and c == 0:
        return io(o,1,35,a,b,0,0,0)
    if (number == 264 or number == 265) and mask == 204 and a == c and e == 0:
        if safe_leaf(w,d):
            if number == 265:
                if get(w,16) != 8 or get(w,0) != 8:
                    return finish(o,w,131)
                return io(o,206,276,a,b,c,d,1)
            return io(o,1,38,a,b,c,d,0)
    return finish(o,w,128)
'''


def source():
    proc = b"/proc/self/fd/"
    values = dict(CONSTANTS, PROC1=int.from_bytes(proc[:8],"little"), PROC2=int.from_bytes(proc[6:],"little"))
    body = SOURCE+TRANSLATE+legacy.SOURCE[legacy.SOURCE.index("\ndef request("):]
    body = re.sub(r"(?m)^\s*#.*$", "", body)
    raw = re.sub(r"\b[A-Z][A-Z0-9_]*\b", lambda m:str(values[m[0]]), body)
    return render_assembly(document(raw, "android_archive_router")).encode()


def programs(root, r):
    corpus, _ = r.resume.roster(root)
    originals = {k:corpus["mcp_request_audit_"+role] for k,role in ROLES.items()}
    return {0:source(), **originals}

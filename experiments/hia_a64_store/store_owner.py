"""HIA file store for a private actor. No file identities or content are compiled into the owner."""
from tools import generate_hia_mcp_service_owner_common as common
from tools import generate_hia_mcp_request_audit_common as audit
from tools.generate_hia_mcp_service import document
from hepta.hia_agent_assembly import render_assembly
from route import special,replace
import read_owner

ERRORS = (
    ("E_HIA_ARTIFACT_IDENTITY","artifact reference was not issued in this runtime namespace"),
    ("E_HIA_ARTIFACT_CORRUPT","artifact bytes no longer match their recorded digest"),
    ("E_HIA_CURSOR","cursor is not bound to this exact artifact"),
)
TEXT = {k:read_owner.TEXT[k] for k in ("hash_head","hash_tail","begin","identity","end_error","success","content")}
TEXT.update(blob="blob-",uri="hia://artifacts/",id="a-",stage="stage-",page="page-",dir=".\0",
            key='{"artifact":',offset=',"offset":',
            utf=',"encoding":"utf8","next_cursor":',binary=',"encoding":"base64","next_cursor":',
            end='},"status":"completed"}')
for i,(code,msg) in enumerate(ERRORS,1):
    TEXT["err"+str(i)] = ('"error":{"code":"'+code+'","details_artifact":null,"message":"'+msg+
                          '","phase":"admission","retry_action":"correct_input"},')


ENTRY = r'''
def advance(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    phase = get(w,0)
    result = get(w,8)
    if phase == 0:
        if get(w,264) != 3 or get(w,528) != 20 or get(w,512) != 3 or get(w,520) != 4:
            return 0
        if get(w,456) != 1 or get(w,S_ARGUMENTS+8)>2048 or get(w,S_ORIGINAL+8)>2048:
            return 0
        return decode(o,w,1,get(w,S_ARGUMENTS),get(w,S_ARGUMENTS+8))
    if phase == 1:
        if result < 128 or result > ARENA_BYTES or get(w,ARENA+96)<2 or get(w,ARENA+96)>4:
            return 0
        if string_eq(w,field(w,F_CATALOG_SHA256),S_CATALOG_PIN) == False:
            return 0
        at = text_hash_head(w, BINDING)
        at = cp(w,S_ORIGINAL,at)
        at = text_hash_tail(w, at)
        return digest(o,w,1,BINDING,at-BINDING)
    if phase == 5:
        if result > 4294967295:
            return 0
        put(w,UID,result)
        return open_read(o,w,0,NAME)
    if phase >= 6 and phase <= 11:
        return read_phase(o,w,phase,result)
    if phase >= 20 and phase <= 22:
        return digest_phase(o,w,phase,result)
    if phase >= 40 and phase <= 48:
        return publish(o,w,phase,result)
    if phase == 50:
        if result != 0:
            return 0
        put(w,600,0)
        put(w,608,0)
        put(w,616,0)
        return enter(w,3,4)
    return 0

def hexadecimal(w:mutbuf,at:u64,size:u64) -> bool:
    i = 0
    while i < size:
        c = byte(w,at+i)
        if (c < 48 or c > 57) and (c < 97 or c > 102):
            return False
        i = i+1
    return True

def string_ptr(w:mutbuf,row:u64,n:u64) -> u64:
    if row == NONE or get(w,row) != 4 or get(w,row+32) != n or get(w,row+24) > ARENA_BYTES-n:
        return NONE
    return ARENA+get(w,row+24)

def begin(o:mutbuf,w:mutbuf) -> u32:
    item = field(w,F_ARTIFACT)
    if item == NONE or get(w,item) != 6 or get(w,item+32) != 3:
        return answer(o,w,1)
    if get(w,item+64)>1024 or get(w,item+56)+get(w,item+64)>get(w,S_ARGUMENTS+8):
        return 0
    put(w,ART,get(w,S_ARGUMENTS)+get(w,item+56))
    put(w,ART+8,get(w,item+64))
    id = string_ptr(w,lookup(w,item,F_ID),34)
    uri = string_ptr(w,lookup(w,item,F_URI),48)
    sha_ptr = string_ptr(w,lookup(w,item,F_SHA256),64)
    if id == NONE or uri == NONE or sha_ptr == NONE:
        return answer(o,w,1)
    text_id(w, PREFIX)
    text_uri(w, PREFIX+16)
    if equal(w,id,PREFIX,2) == False or equal(w,uri,PREFIX+16,16) == False:
        return answer(o,w,1)
    if hexadecimal(w,id+2,32) == False or hexadecimal(w,uri+16,32) == False or hexadecimal(w,sha_ptr,64) == False:
        return answer(o,w,1)
    copy_state(w,sha_ptr,EXPECTED,64)
    at = text_blob(w, NAME)
    at = copy_state(w,id+2,at,32)
    at = copy_state(w,uri+16,at,32)
    at = copy_state(w,sha_ptr,at,64)
    store(w,at,0)
    put(w,LIMIT,65536)
    row = field(w,F_MAX_BYTES)
    if row != NONE:
        limit = number(w,row)
        if limit < 512 or limit > 65536:
            return 0
        put(w,LIMIT,limit)
    put(w,OFFSET,0)
    return call(o,w,5,174,0,0,0,0,0,0,0)
'''

HASH = r'''
def digest(o:mutbuf,w:mutbuf,reason:u64,at:u64,n:u64) -> u32:
    put(w,WHY,reason)
    put(w,WHERE,at)
    put(w,LEFT,n)
    return sha(o,w,20,0,1)

def digest_phase(o:mutbuf,w:mutbuf,phase:u64,result:u64) -> u32:
    if phase == 20 or phase == 21:
        if result != 0:
            return 0
        n = get(w,LEFT)
        if n == 0:
            return sha(o,w,22,2,1)
        if n > 65535:
            n = 65535
        at = get(w,WHERE)
        copy_state(w,at,SHA_INPUT+1,n)
        put(w,WHERE,at+n)
        put(w,LEFT,get(w,LEFT)-n)
        return sha(o,w,21,1,n+1)
    if result != 32:
        return 0
    why = get(w,WHY)
    if why == 1:
        encode_hex(w,SHA_OUTPUT,REQUEST_ID)
        return begin(o,w)
    encode_hex(w,SHA_OUTPUT,OBSERVED)
    if why == 2:
        if equal(w,OBSERVED,EXPECTED,64) == False:
            return answer(o,w,2)
        row = field(w,F_CURSOR)
        if row == NONE:
            return prepare(o,w)
        at = string_ptr(w,row,69)
        text_page(w, IN_CURSOR)
        if at == NONE or equal(w,at,IN_CURSOR,5) == False or hexadecimal(w,at+5,64) == False:
            return answer(o,w,3)
        copy_state(w,at+5,IN_CURSOR+5,64)
        store(w,IN_CURSOR+69,0)
        return open_read(o,w,1,IN_CURSOR)
    if why == 3:
        if equal(w,OBSERVED,IN_CURSOR+5,64) == False:
            return answer(o,w,3)
        return prepare(o,w)
    if why == 4:
        text_page(w, OUT_CURSOR)
        copy_state(w,OBSERVED,OUT_CURSOR+5,64)
        store(w,OUT_CURSOR+69,0)
        text_stage(w, STAGE)
        copy_state(w,OBSERVED,STAGE+6,64)
        store(w,STAGE+70,0)
        return call(o,w,40,56,NEG100,STAGE,559297,256,0,0,0)
    return 0

def cursor_digest(o:mutbuf,w:mutbuf,reason:u64,offset:u64) -> u32:
    at = text_key(w, BINDING)
    at = copy_state(w,get(w,ART),at,get(w,ART+8))
    at = text_offset(w, at)
    at = decimal(w,at,offset)
    at = text_close(w, at)
    return digest(o,w,reason,BINDING,at-BINDING)
'''

READ = r'''
def open_read(o:mutbuf,w:mutbuf,kind:u64,path:u64) -> u32:
    put(w,KIND,kind)
    put(w,PATH,path)
    return call(o,w,6,56,NEG100,path,559104,0,0,0,0)

def private_file(w:mutbuf,p:u64) -> bool:
    return getn(w,p+16,4) == 33024 and getn(w,p+20,4) == 1 and getn(w,p+24,4) == get(w,UID)

def fetch(o:mutbuf,w:mutbuf) -> u32:
    count = get(w,COUNT)
    n = get(w,SIZE)-count+1
    if n > 65536:
        n = 65536
    dest = choose(get(w,KIND) == 0,DATA,TICKET)
    return call(o,w,8,63,get(w,FD),dest+count,n,0,0,0,0)

def read_phase(o:mutbuf,w:mutbuf,phase:u64,result:u64) -> u32:
    kind = get(w,KIND)
    if phase == 6:
        if result == NEG2 and kind != 2:
            return answer(o,w,choose(kind == 0,1,3))
        if result < 3 or result >= 65536:
            return 0
        put(w,FD,result)
        return call(o,w,7,80,result,STAT,0,0,0,0,0)
    if phase == 7:
        if result != 0 or private_file(w,STAT) == False:
            return 0
        n = get(w,STAT+48)
        if n > MAX_FILE or (kind != 0 and n != 8):
            return 0
        put(w,SIZE,n)
        put(w,COUNT,0)
        return fetch(o,w)
    if phase == 8:
        if result == NEG4:
            return fetch(o,w)
        if result > get(w,SIZE)-get(w,COUNT):
            return 0
        if result == 0:
            if get(w,COUNT) != get(w,SIZE):
                return 0
            return call(o,w,9,80,get(w,FD),STAT+256,0,0,0,0,0)
        put(w,COUNT,get(w,COUNT)+result)
        return fetch(o,w)
    if phase == 9:
        if result != 0 or equal(w,STAT,STAT+256,64) == False:
            return 0
        return call(o,w,10,79,NEG100,get(w,PATH),STAT+512,256,0,0,0)
    if phase == 10:
        if result != 0 or equal(w,STAT,STAT+512,64) == False:
            return 0
        return call(o,w,11,57,get(w,FD),0,0,0,0,0,0)
    if result != 0:
        return 0
    if kind == 0:
        put(w,LEN,get(w,SIZE))
        return digest(o,w,2,DATA,get(w,SIZE))
    if kind == 1:
        offset = get(w,TICKET)
        if offset == 0 or offset >= get(w,LEN):
            return answer(o,w,3)
        put(w,OFFSET,offset)
        return cursor_digest(o,w,3,offset)
    if get(w,TICKET) != get(w,NEXT):
        return 0
    return staged(w)
'''

WRITE = r'''
def staged(w:mutbuf) -> u32:
    put(w,0,44)
    return 7

def send_ticket(o:mutbuf,w:mutbuf) -> u32:
    n = get(w,COUNT)
    return call(o,w,41,64,get(w,FD),NEXT+n,8-n,0,0,0,0)

def publish(o:mutbuf,w:mutbuf,phase:u64,result:u64) -> u32:
    if phase == 40:
        if result == NEG17:
            return open_read(o,w,2,STAGE)
        if result < 3 or result >= 65536:
            return 0
        put(w,FD,result)
        put(w,COUNT,0)
        return send_ticket(o,w)
    if phase == 41:
        if result == NEG4:
            return send_ticket(o,w)
        if result == 0 or result > 8-get(w,COUNT):
            return 0
        put(w,COUNT,get(w,COUNT)+result)
        if get(w,COUNT) < 8:
            return send_ticket(o,w)
        return call(o,w,42,82,get(w,FD),0,0,0,0,0,0)
    if phase == 46:
        if result < 3 or result >= 65536:
            return 0
        put(w,FD,result)
        return call(o,w,47,82,result,0,0,0,0,0,0)
    if result != 0:
        return 0
    if phase == 42 or phase == 47:
        return call(o,w,phase+1,57,get(w,FD),0,0,0,0,0,0)
    if phase == 43:
        return staged(w)
    if phase == 44:
        return call(o,w,45,38,NEG100,STAGE,NEG100,OUT_CURSOR,0,0,0)
    if phase == 45:
        text_dir(w, DIR_NAME)
        return call(o,w,46,56,NEG100,DIR_NAME,573440,0,0,0,0)
    if phase == 48:
        return answer(o,w,0)
    return 0
'''

PAGE = r'''
def b64char(n:u64) -> u64:
    if n < 26:
        return n+65
    if n < 52:
        return n+71
    if n < 62:
        return n-4
    return choose(n == 62,43,47)

def encode64(w:mutbuf,src:u64,n:u64) -> u64:
    i = 0
    end = BUFFER
    while i < n:
        x = byte(w,src+i) << 16
        if i+1 < n:
            x = x | (byte(w,src+i+1) << 8)
        if i+2 < n:
            x = x | byte(w,src+i+2)
        store(w,end,b64char(x >> 18))
        store(w,end+1,b64char((x >> 12) & 63))
        store(w,end+2,choose(i+1 < n,b64char((x >> 6) & 63),61))
        store(w,end+3,choose(i+2 < n,b64char(x & 63),61))
        end = end+4
        i = i+3
    return end-BUFFER

def prepare(o:mutbuf,w:mutbuf) -> u32:
    size = get(w,LEN)
    offset = get(w,OFFSET)
    n = size-offset
    if n > get(w,LIMIT):
        n = get(w,LIMIT)
    valid = utf8(w,DATA,size)
    put(w,BINARY,choose(valid,0,1))
    src = DATA+offset
    while n <= 65536:
        if valid:
            while n > 0 and utf8(w,src,n) == False:
                n = n-1
            if n == 0 and offset < size:
                return answer(o,w,3)
            end = quoted(w,ENCODED,src,n)
        else:
            chars = encode64(w,src,n)
            end = quoted(w,ENCODED,BUFFER,chars)
        cost = end-ENCODED+quoted(w,DOUBLE,ENCODED,end-ENCODED)-DOUBLE
        if cost <= 230000:
            put(w,PAGE_LENGTH,end-ENCODED)
            put(w,NEXT,offset+n)
            if offset+n == size:
                return answer(o,w,0)
            return cursor_digest(o,w,4,offset+n)
        n = n >> 1
    return 0

def answer(o:mutbuf,w:mutbuf,status:u64) -> u32:
    at = text_begin(w, CHILD_OUT)
    if status == 1:
        at = text_err1(w, at)
    if status == 2:
        at = text_err2(w, at)
    if status == 3:
        at = text_err3(w, at)
    at = text_identity(w, at)
    at = copy_state(w,REQUEST_ID,at,64)
    if status == 0:
        at = text_success(w, at)
        at = copy_state(w,get(w,ART),at,get(w,ART+8))
        at = text_content(w, at)
        at = copy_state(w,ENCODED,at,get(w,PAGE_LENGTH))
        if get(w,BINARY) == 0:
            at = text_utf(w, at)
        else:
            at = text_binary(w, at)
        if get(w,NEXT) == get(w,LEN):
            at = text_null(w, at)
        else:
            at = quoted(w,at,OUT_CURSOR,69)
        at = text_end(w, at)
    else:
        at = text_end_error(w, at)
    n = at-CHILD_OUT
    if n > 524288:
        return 0
    put(w,624,n)
    put(w,PURE_WORK,3)
    cp(w,S_CATALOG_PIN,PURE_WORK+8)
    return pure(o,w,50,P_OUTPUT_SCHEMA,CHILD_OUT,n,PURE_INPUT,1048576,PURE_WORK,33554432)
'''


def source():
    fields = dict(common.FIELD,artifact=99,max_bytes=100,cursor=101)
    base = 325<<20
    constants = dict(MAX_FILE=1048576,NAME=base+256,LEN=base+32,ART=base+64,UID=base+88,FD=base+96,
                     COUNT=base+104,SIZE=base+112,OFFSET=base+120,LIMIT=base+128,NEXT=base+136,
                     KIND=base+144,PATH=base+152,WHY=base+160,WHERE=base+168,LEFT=base+176,
                     BINARY=base+184,PAGE_LENGTH=base+192,STAT=base+1024,EXPECTED=base+2048,
                     OBSERVED=base+2112,REQUEST_ID=base+2176,PREFIX=base+2240,IN_CURSOR=base+2304,
                     OUT_CURSOR=base+2432,STAGE=base+2560,TICKET=base+2688,DIR_NAME=base+2720,
                     BINDING=base+4096,DATA=326<<20,BUFFER=327<<20,ENCODED=(327<<20)+131072,
                     DOUBLE=328<<20)
    # The audit owner's UTF-8 helper disallows U+0000 in path strings.
    # JSON content can contain an escaped null character.
    utf = audit.COMMON[audit.COMMON.index("def utf8("):audit.COMMON.index("def json_decode(")]
    utf = replace(utf,"            if ch == 0:\n                return False\n","")
    body = special(common.authored,FIELD=fields)(ENTRY+HASH+READ+WRITE+PAGE+"\n"+utf,text=TEXT,extra=constants)
    return render_assembly(document(body,"local_store")).encode()

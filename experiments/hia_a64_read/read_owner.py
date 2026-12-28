"""Explicit local HIA read operation for two private regular files and one-page UTF-8 results."""
from tools import generate_hia_mcp_service_owner_common as common
from tools.generate_hia_mcp_service import document
from hepta.hia_agent_assembly import render_assembly
import read_cases as cases
from route import special

TEXT = dict(first="entry0\0",second="entry1\0",hash_head='{"arguments":',hash_tail=',"tool":"hia_read"}',
            begin='{"contract_version":"hepta.hia.agent-native.v1",',
            failure='"error":{"code":"E_HIA_ARTIFACT_CORRUPT","details_artifact":null,"message":"retained artifact digest changed","phase":"admission","retry_action":"stop"},',
            identity='"request_id":"r-',end_error='","status":"rejected"}',
            success='","result":{"artifact":',content=',"content":',
            end_ok=',"encoding":"utf8","next_cursor":null},"status":"completed"}')
CODE = r'''
def advance(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    phase = get(w,0)
    result = get(w,8)
    if phase == 0:
        if get(w,264) != 3 or get(w,528) != 20 or get(w,512) != 3 or get(w,520) != 4:
            return 0
        if get(w,456) != 1 or get(w,S_ARGUMENTS+8) > 2048 or get(w,S_ORIGINAL+8) > 2048:
            return 0
        return decode(o,w,1,get(w,S_ARGUMENTS),get(w,S_ARGUMENTS+8))
    if phase == 1:
        if result < 128 or result > ARENA_BYTES or get(w,ARENA+96) != 2:
            return 0
        item = field(w,F_ARTIFACT)
        if item == NONE or get(w,item) != 6 or get(w,item+32) != 3:
            return 0
        if string_eq(w,field(w,F_CATALOG_SHA256),S_CATALOG_PIN) == False:
            return 0
        id = lookup(w,item,F_ID)
        uri = lookup(w,item,F_URI)
        digest = lookup(w,item,F_SHA256)
        if str_is(w,id,0) and str_is(w,uri,1) and str_is(w,digest,2):
            text_first(w, NAME)
            put(w,LEN,FIRST_SIZE)
        elif str_is(w,id,3) and str_is(w,uri,4) and str_is(w,digest,5):
            text_second(w, NAME)
            put(w,LEN,SECOND_SIZE)
        else:
            return 0
        if get(w,item+64)>1024 or get(w,item+56)+get(w,item+64)>get(w,S_ARGUMENTS+8):
            return 0
        put(w,ART,get(w,S_ARGUMENTS)+get(w,item+56))
        put(w,ART+8,get(w,item+64))
        copy_state(w,ARENA+get(w,digest+24),EXPECTED,64)
        at = text_hash_head(w, BINDING)
        at = cp(w,S_ORIGINAL,at)
        at = text_hash_tail(w, at)
        put(w,BINDING_LEN,at-BINDING)
        return sha(o,w,2,0,1)
    if phase == 2:
        if result != 0:
            return 0
        copy_state(w,BINDING,SHA_INPUT+1,get(w,BINDING_LEN))
        return sha(o,w,3,1,1+get(w,BINDING_LEN))
    if phase == 3:
        if result != 0:
            return 0
        return sha(o,w,4,2,1)
    if phase == 4:
        if result != 32:
            return 0
        encode_hex(w,SHA_OUTPUT,REQUEST_ID)
        return call(o,w,5,174,0,0,0,0,0,0,0)
    if phase == 5:
        if result > 4294967295:
            return 0
        put(w,UID,result)
        return call(o,w,6,56,NEG100,NAME,559104,0,0,0,0)
    if phase == 6:
        if result < 3 or result >= 65536:
            return 0
        put(w,FD,result)
        return call(o,w,7,80,result,STAT,0,0,0,0,0)
    if phase == 7:
        if result != 0 or private_file(w,STAT) == False:
            return 0
        put(w,COUNT,0)
        return fetch(o,w)
    if phase == 8:
        if result == NEG4:
            return fetch(o,w)
        if result > get(w,LEN)-get(w,COUNT):
            return 0
        if result == 0:
            if get(w,COUNT) != get(w,LEN):
                return 0
            return call(o,w,9,80,get(w,FD),STAT+256,0,0,0,0,0)
        put(w,COUNT,get(w,COUNT)+result)
        return fetch(o,w)
    if phase == 9:
        if result != 0 or private_file(w,STAT+256) == False or equal(w,STAT,STAT+256,32) == False:
            return 0
        return call(o,w,10,79,NEG100,NAME,STAT+512,256,0,0,0)
    if phase == 10:
        if result != 0 or private_file(w,STAT+512) == False or equal(w,STAT,STAT+512,32) == False:
            return 0
        return call(o,w,11,57,get(w,FD),0,0,0,0,0,0)
    if phase == 11:
        if result != 0:
            return 0
        return sha(o,w,12,0,1)
    if phase == 12:
        if result != 0:
            return 0
        copy_state(w,DATA,SHA_INPUT+1,get(w,LEN))
        return sha(o,w,13,1,1+get(w,LEN))
    if phase == 13:
        if result != 0:
            return 0
        return sha(o,w,14,2,1)
    if phase == 14:
        if result != 32:
            return 0
        encode_hex(w,SHA_OUTPUT,OBSERVED)
        n = reply(w,equal(w,OBSERVED,EXPECTED,64))
        if n > 524288:
            return 0
        put(w,624,n)
        put(w,PURE_WORK,3)
        cp(w,S_CATALOG_PIN,PURE_WORK+8)
        return pure(o,w,15,P_OUTPUT_SCHEMA,CHILD_OUT,n,PURE_INPUT,1048576,PURE_WORK,33554432)
    if phase == 15:
        if result != 0:
            return 0
        put(w,600,0)
        put(w,608,0)
        put(w,616,0)
        return enter(w,3,4)
    return 0

def private_file(w:mutbuf,p:u64) -> bool:
    return getn(w,p+16,4) == 33024 and getn(w,p+20,4) == 1 and getn(w,p+24,4) == get(w,UID) and get(w,p+48) == get(w,LEN)

def fetch(o:mutbuf,w:mutbuf) -> u32:
    n = get(w,COUNT)
    return call(o,w,8,63,get(w,FD),DATA+n,get(w,LEN)-n+1,0,0,0,0)

def reply(w:mutbuf,ok:bool) -> u64:
    at = text_begin(w, CHILD_OUT)
    if ok == False:
        at = text_failure(w, at)
    at = text_identity(w, at)
    at = copy_state(w,REQUEST_ID,at,64)
    if ok:
        at = text_success(w, at)
        at = copy_state(w,get(w,ART),at,get(w,ART+8))
        at = text_content(w, at)
        at = quoted(w,at,DATA,get(w,LEN))
        at = text_end_ok(w, at)
    else:
        at = text_end_error(w, at)
    return at-CHILD_OUT
'''


def source():
    fields = dict(common.FIELD,artifact=99)
    literal = tuple(cases.reference(i)[k] for i in (0,1) for k in ("id","uri","sha256"))
    base = 325<<20
    constants = dict(FIRST_SIZE=cases.LENGTHS[0],SECOND_SIZE=cases.LENGTHS[1],
                     NAME=base,LEN=base+32,ART=base+64,BINDING_LEN=base+80,UID=base+88,FD=base+96,
                     COUNT=base+104,STAT=base+1024,EXPECTED=base+2048,OBSERVED=base+2112,
                     REQUEST_ID=base+2176,BINDING=base+4096,DATA=base+8192,_checks=literal)
    body = special(common.authored,FIELD=fields)(CODE,text=TEXT,extra=constants)
    return render_assembly(document(body,"local_read")).encode()

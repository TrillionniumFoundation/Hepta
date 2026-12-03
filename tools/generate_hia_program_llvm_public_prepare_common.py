"""Fixed public-only preparation hooks share the native Clang parent workspace."""
from tools import generate_hia_clang_origin_log_common as original
C=dict(original.C)
C.update(U_BASE=294<<20,U_RECORD=292<<20,U_MAGIC=int.from_bytes(b'HIAPUBW1','little'),
 U_REQUEST=int.from_bytes(b'HIACLBP1','little'),U_FRESH_REPLY=int.from_bytes(b'HIAPLFR1','little'),
 U_RECORD_REPLY=int.from_bytes(b'HIAPLRR1','little'),U_HOOK_REQUEST=int.from_bytes(b'HIAPUHQ1','little'),
 U_HOOK_REPLY=int.from_bytes(b'HIAPUHR1','little'),U_RECORD_SIZE=4194304,
 U_MODE=(294<<20)+72,U_STATE=(294<<20)+64,U_READY=(294<<20)+128,
 U_PRIMARY=(294<<20)+152,U_PENDING=(294<<20)+160,U_REFS=(294<<20)+1024,
 U_ACTIVE=(294<<20)+216,U_REJECT=(294<<20)+224,U_CORE_N=(294<<20)+232,U_ORIG_N=(294<<20)+240,
 U_R_FRESH=24,U_R_RECORD=25,U_R_HOOK=23,
 U_NEW_STRINGS=(294<<20)+368,U_NEW_CAP=(294<<20)+376,U_NEW_COMPILER=(294<<20)+384,U_NEW_INV=(294<<20)+392,
 U_OUTPUT_PTR=(294<<20)+400,U_OUTPUT_N=(294<<20)+408,U_RETIRE_RETURN=(294<<20)+416)
C.update(U_INVALID_FS=(294<<20)+680,PHASE=0,RESULT=8,ERROR=16,ERROR_NO=24)
COMMON=original.COMMON+r'''
def u_live(w:mutbuf) -> bool:
    return get(w,U_BASE)==U_MAGIC and get(w,U_STATE)==1 and get(w,U_READY)==1 and get(w,U_ACTIVE)==1

def u_capture(w:mutbuf,slot:u64,source:u64) -> bool:
    at=U_REFS+slot*32
    if get(w,at+24)!=0 or get(w,source)==0 or get(w,source+8)==0 or get(w,source+16)==0:
        return False
    p_saved_copy(w,source,at,24)
    put(w,at+24,1)
    return True

def u_record_call(w:mutbuf,next:u64,role:u64) -> u32:
    clear(w,P_SUBOUT,128)
    return p_invoke(w,next,role,p_at(w,0),536870912,p_at(w,P_SUBOUT),128,p_at(w,U_RECORD),U_RECORD_SIZE)

def u_hook(w:mutbuf,next:u64,op:u64) -> u32:
    clear(w,P_SMALL,64)
    clear(w,P_SUBOUT,128)
    put(w,P_SMALL,U_HOOK_REQUEST)
    put(w,P_SMALL+8,op)
    return p_invoke(w,next,U_R_HOOK,p_at(w,P_SMALL),64,p_at(w,P_SUBOUT),128,0,0)

def u_hook_valid(w:mutbuf) -> bool:
    return get(w,RESULT)==0 and get(w,P_SUBOUT)==U_HOOK_REPLY and get(w,P_SUBOUT+88)==1 and get(w,P_SUBOUT+80)<=1 and get(w,P_SUBOUT+96)==0

def u_bad(w:mutbuf,detail:u64) -> u32:
    put(w,P_UNKNOWN,1)
    return p_fail(w,E_CONTEXT,detail)
'''
def write_module(name,source,entry='advance'):
 original.original.origin.base.capture.C.update(C)
 return original.original.origin.base.capture.write_module(name,source+'\n'+COMMON,entry)

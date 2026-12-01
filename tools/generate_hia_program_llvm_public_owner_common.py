"""Native public LLVM parameters; all borrowed dependencies are fixed by the parent."""
from tools import generate_hia_clang_value_log_common as original
C=dict(original.C)
C.update(PU_REQUEST=int.from_bytes(b'HIACVPU1','little'),PU_REPLY=int.from_bytes(b'HIAPLUR1','little'),
 PU_BIND=int.from_bytes(b'HIAMVCB3','little'),PU_MAGIC=int.from_bytes(b'HIAPUBW1','little'),
 PU_INNER_REQUEST=int.from_bytes(b'HIACLBP1','little'),
 PU_RECORD_BIND=int.from_bytes(b'HIAPLRB2','little'),PU_RECORD_REQUEST=int.from_bytes(b'HIAPLRQ1','little'),
 PU_RECORD_REPLY=int.from_bytes(b'HIAPLRR1','little'),PU_DEFERRED=int.from_bytes(b'HIABVD01','little'),
 PU_BASE=2097152+(294<<20),PU_RECORD=2097152+(292<<20),PU_RECORD_N=4194304,
 PU_STATE=2097152+(294<<20)+64,PU_MODE=2097152+(294<<20)+72,
 PU_INDEX=2097152+(294<<20)+80,PU_NEXT=2097152+(294<<20)+88,
 PU_TARGET=2097152+(294<<20)+96,PU_LAYOUT=2097152+(294<<20)+104,PU_KIND=2097152+(294<<20)+112,
 PU_RECORD_STARTED=2097152+(294<<20)+120,PU_RECORD_READY=2097152+(294<<20)+128,
 PU_CLEAN_RETURN=2097152+(294<<20)+136,PU_CLEAN_PASS=2097152+(294<<20)+144,
 PU_PRIMARY=2097152+(294<<20)+152,PU_PENDING=2097152+(294<<20)+160,
 PU_UNKNOWN=2097152+(294<<20)+168,PU_ERR=2097152+(294<<20)+176,
 PU_TEMP=2097152+(294<<20)+184,PU_TEST_SLOT=2097152+(294<<20)+192,
 PU_MATCH=2097152+(294<<20)+200,PU_TEST_LIMIT=2097152+(294<<20)+208,
 PU_REFS=2097152+(294<<20)+1024,PU_INPUT=2097152+(294<<20)+4096,
 PU_LITERAL=2097152+(294<<20)+8192,
 PU_R_BIND=26,PU_R_RECORD=27,PU_R_ABSOLUTE=28,PU_R_GUARD=29,
 PU_GUARD=2097152+(294<<20)+16376,PU_GUARD_REQUEST=int.from_bytes(b'HIAPUGQ1','little'),PU_GUARD_REPLY=int.from_bytes(b'HIAPUGR1','little'),
 PU_HOOK_REQUEST=int.from_bytes(b'HIAPUHQ1','little'),PU_HOOK_REPLY=int.from_bytes(b'HIAPUHR1','little'),
 PU_HOOK=2097152+(294<<20)+248,PU_HOOK_OP=2097152+(294<<20)+256,
 PU_HOOK_PHASE=2097152+(294<<20)+264,PU_HOOK_RESULT=2097152+(294<<20)+272,
 PU_HOOK_ERROR=2097152+(294<<20)+280,PU_HOOK_ERRNO=2097152+(294<<20)+288,
 PU_HOOK_STATE=2097152+(294<<20)+296,PU_HOOK_SELECTOR=2097152+(294<<20)+304,
 PU_HOOK_STARTED=2097152+(294<<20)+312,PU_KIND_CHECKED=2097152+(294<<20)+320,
 PU_COMPILER_DONE=2097152+(294<<20)+328,PU_OUTPUT_DONE=2097152+(294<<20)+336,
 PU_PARTIAL_INDEX=2097152+(294<<20)+344,PU_PARTIAL_MAP=2097152+(294<<20)+352,
 PU_OUTPUT_STAGE=2097152+(294<<20)+360,
 PU_OUTPUT_FD=2097152+(294<<20)+432,PU_OUTPUT_HELD=2097152+(294<<20)+440,
 PU_OUTPUT_CLOSE=2097152+(294<<20)+448,PU_OUTPUT_UNKNOWN=2097152+(294<<20)+456,
 PU_OUTPUT_PENDING=2097152+(294<<20)+464,PU_OUTPUT_MAP=2097152+(294<<20)+472,
 PU_OUTPUT_MAP_N=2097152+(294<<20)+480,PU_OUTPUT_OLD=2097152+(294<<20)+488,
 PU_OUTPUT_OLD_N=2097152+(294<<20)+496,PU_OUTPUT_N=2097152+(294<<20)+504,
 PU_OUTPUT_OFFSET=2097152+(294<<20)+512,PU_OUTPUT_CWD_ACTIVE=2097152+(294<<20)+520,
 PU_OUTPUT_ERRNO=2097152+(294<<20)+536,PU_OUTPUT_NEXT=2097152+(294<<20)+544,
 PU_OUTPUT_BYTES=2097152+(294<<20)+552,PU_OUTPUT_CLOSE_NEXT=2097152+(294<<20)+560,
 PU_OUTPUT_CLEAN_NEXT=2097152+(294<<20)+568,
 PU_ABSOLUTE_WORK=2097152+(295<<20),PU_ABSOLUTE_N=200704,
 PU_ABSOLUTE=int.from_bytes(b'HIAGPAN1','little'),PU_ABSOLUTE_ABORT=int.from_bytes(b'HIAGPAQ1','little'),
 PU_ABSOLUTE_REPLY=int.from_bytes(b'HIAGPAR1','little'),
 A_V10=int.from_bytes(b'HIABVQ10','little'),PU_RECEIPT_MAP=2097152+(294<<20)+576,
 PU_RECEIPT_CAP=2097152+(294<<20)+584,PU_RECEIPT_N=2097152+(294<<20)+592,
 A_V11=int.from_bytes(b'HIABVQ11','little'),A_V13=int.from_bytes(b'HIABVQ13','little'))
C.update(A_V9=int.from_bytes(b'HIABVQ09','little'),
 PU_HASH_TOP_N=2097152+(294<<20)+600,PU_HASH_LEAF_N=2097152+(294<<20)+608,
 PU_HASH_KIND=2097152+(294<<20)+616,PU_HASH_COUNT=2097152+(294<<20)+624,
 PU_HASH_INDEX=2097152+(294<<20)+632,PU_HASH_TEXT_N=2097152+(294<<20)+640,
 PU_HASH_OFFSET=2097152+(294<<20)+648,PU_HASH_AMOUNT=2097152+(294<<20)+656,
 PU_HASH_PART=2097152+(294<<20)+664,PU_HASH_READ=2097152+(294<<20)+672)
C.update(PU_INVALID_FS=2097152+(294<<20)+680,PU_PARENT_RAW_N=2097152+(294<<20)+688,PU_PARENT_FS_N=2097152+(294<<20)+696,PU_INVALID_START=2097152+(294<<20)+704,PU_INVALID_END=2097152+(294<<20)+712,PU_INVALID_PARENT=2097152+(294<<20)+720)
COMMON=r'''
def pu_ref(w:mutbuf,slot:u64) -> u64:
    return PU_REFS+slot*32

def pu_arg(w:mutbuf,slot:u64,at:u64) -> u64:
    a_within(w,A_RQ+at,pu_ref(w,slot),24)
    return 0

def pu_capture(w:mutbuf,slot:u64,at:u64) -> bool:
    p=pu_ref(w,slot)
    if get(w,p+24)!=0 or get(w,at)==0 or get(w,at+8)==0 or get(w,at+16)==0:
        return False
    a_within(w,p,at,24)
    put(w,p+24,1)
    return True

def pu_request(w:mutbuf,magic:u64,op:u64,slot:u64) -> u64:
    a_request(w,magic,op)
    if slot!=NONE:
        pu_arg(w,slot,24)
    return 0

def pu_clone(w:mutbuf,next:u64,slot:u64) -> u32:
    pu_request(w,A_V5,91,slot)
    return a_value(w,next,128)

def pu_owned_reply(w:mutbuf,slot:u64,detail:u64) -> bool:
    if get(w,RESULT)!=0 or get(w,A_VR)!=A_R1 or get(w,A_VR+88)!=1 or get(w,A_VR+96)>1 or get(w,A_VR+120)!=1:
        put(w,PU_UNKNOWN,1)
        return False
    if get(w,A_VR+104)>1 or get(w,A_VR+112)>1:
        put(w,PU_UNKNOWN,1)
        return False
    if get(w,A_VR+112)!=0:
        put(w,PU_PENDING,1)
        put(w,A_TOKEN_PENDING,1)
    if get(w,A_VR+96)==1:
        if pu_capture(w,slot,A_VR+24)==False:
            put(w,PU_UNKNOWN,1)
            return False
    elif get(w,A_VR+24)!=0 or get(w,A_VR+32)!=0 or get(w,A_VR+40)!=0:
        put(w,PU_UNKNOWN,1)
        return False
    return get(w,A_VR+96)==1 and get(w,A_VR+104)==0 and (get(w,A_VR+8)==0 or (get(w,A_VR+8)==11 and get(w,A_VR+112)==1))

def pu_new_reply(w:mutbuf,slot:u64) -> bool:
    if get(w,RESULT)!=0 or get(w,A_VR)!=A_R1:
        put(w,PU_UNKNOWN,1)
        return False
    if get(w,A_VR+24)!=0:
        if pu_capture(w,slot,A_VR+24)==False:
            put(w,PU_UNKNOWN,1)
            return False
    return get(w,A_VR+8)==0 and get(w,pu_ref(w,slot)+24)==1

def pu_failure(w:mutbuf,detail:u64) -> u32:
    if get(w,PU_UNKNOWN)!=0:
        return a_unknown(w,detail)
    if get(w,A_VR+8)==5:
        return a_fail(w,18,12)
    return a_value_failed(w,detail)

def pu_simple(w:mutbuf,next:u64,magic:u64,op:u64,slot:u64) -> u32:
    pu_request(w,magic,op,slot)
    return a_value(w,next,128)

def pu_drop(w:mutbuf,next:u64,slot:u64) -> u32:
    put(w,PU_TEMP,slot)
    return pu_simple(w,next,A_V5,78,slot)

def pu_dropped(w:mutbuf) -> bool:
    if a_cap_drop_valid(w)==False:
        put(w,PU_UNKNOWN,1)
        return False
    if get(w,A_VR+112)!=0:
        put(w,PU_PENDING,1)
        put(w,A_TOKEN_PENDING,1)
    if get(w,A_VR+96)==1:
        clear(w,pu_ref(w,get(w,PU_TEMP)),32)
    return get(w,A_VR+96)==1 and get(w,A_VR+104)==0

def pu_record(w:mutbuf,next:u64,role:u64,n:u64) -> u32:
    return a_invoke(w,next,role,a_at(w,A_RQ),n,a_at(w,A_VR),128,a_at(w,PU_RECORD),PU_RECORD_N)

def pu_record_valid(w:mutbuf) -> bool:
    return get(w,RESULT)==0 and get(w,A_VR)==PU_RECORD_REPLY and get(w,A_VR+88)==1 and get(w,A_VR+72)==0 and get(w,A_VR+80)<=1 and get(w,A_VR+104)<=1 and get(w,A_VR+112)<=1

def pu_protocol(w:mutbuf) -> bool:
    if get(w,RESULT)!=0 or get(w,A_VR)!=A_R1 or get(w,A_VR+128)!=PU_DEFERRED or get(w,A_VR+136)!=1 or get(w,A_VR+144)>1 or get(w,A_VR+152)>1 or get(w,A_VR+160)!=1:
        put(w,PU_UNKNOWN,1)
        return False
    if get(w,A_VR+152)!=0:
        put(w,PU_PENDING,1)
        put(w,A_TOKEN_PENDING,1)
    return get(w,A_VR+144)==0

def pu_scalar(w:mutbuf,next:u64,index:u64) -> u32:
    pu_request(w,A_V6,2,NONE)
    n=pu_literal(w,index,A_RQ+128)
    put(w,A_RQ+96,n)
    put(w,A_RQ+104,choose(index==8,0,4))
    return a_value(w,next,128+n)

def pu_reject(w:mutbuf,index:u64) -> u32:
    put(w,ERROR,16)
    put(w,ERROR_NO,2600+index)
    put(w,A_ERROR_SELECTOR,2600+index)
    put(w,A_STATE,3)
    put(w,E_PLAN_COUNT,0)
    put(w,E_PLAN_INDEX,0)
    put(w,E_TEXT_N,0)
    put(w,E_BAD,0)
    put(w,E_STARTED,1)
    n=pu_literal(w,index,E_TEXT)
    put(w,E_TEXT_N,n)
    e_class(w,16,45)
    e_scalar(w,17,4,a_at(w,E_TEXT),n,0)
    e_list(w,18)
    e_append(w,18,17)
    e_tuple(w,19,18)
    e_exception(w,15,16,19,NONE)
    return jump(w,1600)
'''
LITERALS=[
 b'x86_64-unknown-linux-gnu',b'aarch64-unknown-linux-gnu',b'riscv64-unknown-linux-gnu',
 b'canonical',b'guarded-outline-v1',b'clang',b'shared',b'object',b'',
 b'E_HIA_PROGRAM_LLVM: unsupported 64-bit native target',
 b'E_HIA_PROGRAM_LAYOUT: unknown native entry layout',
 b'E_HIA_PROGRAM_LAYOUT: outlined entry layout currently requires x86_64 Linux',
 b'E_HIA_PROGRAM_ORIGIN: LLVM differs from independently reverified standalone program',
 b'E_HIA_PROGRAM_LLVM: only shared libraries and relocatable objects are supported',
 b'E_HIA_PROGRAM_LLVM: cross-target builds produce relocatable objects; execution requires a separate target runtime']
COMMON+='\ndef pu_literal(w:mutbuf,index:u64,at:u64) -> u64:\n'
for index,raw in enumerate(LITERALS):
 COMMON+=f'    if index=={index}:\n'
 for at in range(0,len(raw),8):
  piece=raw[at:at+8]
  if len(piece)==8:COMMON+=f'        put(w,at+{at},{int.from_bytes(piece,"little")})\n'
  else:
   for j,b in enumerate(piece):COMMON+=f'        store(w,at+{at+j},{b})\n'
 COMMON+=f'        return {len(raw)}\n'
COMMON+='    return 0\n'
def write_module(name,source,entry='advance'):
 original.C.update(C)
 return original.write_module(name,source+'\n'+COMMON,entry)

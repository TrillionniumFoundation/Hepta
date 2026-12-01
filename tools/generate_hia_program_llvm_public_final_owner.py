"""Public-only LLVM owner with a fixed source-bound engine borrow.

The existing public semantics are preserved.  The LLVM algorithm image is
loaded by the separately qualified native FD loader and remains strongly
borrowed until every native child operation has actually retired.
"""
from tools import generate_hia_program_llvm_public_owner as original
from tools import generate_hia_program_llvm_public_owner_common as common
from tools.generate_hia_program_llvm_public_owner_common import write_module
C=dict(common.C)
C.update(PE_BASE=2097152+(322<<20),PE_WORK=2097152+(296<<20),
 PE_WORK_N=25<<20,PE_OUT=2097152+(321<<20),PE_OUT_N=131072,
 PE_STATE=2097152+(322<<20),PE_SELF=2097152+(322<<20)+8,
 PE_ROOT=2097152+(322<<20)+16,PE_CAP=2097152+(322<<20)+24,
 PE_HELD=2097152+(322<<20)+48,PE_PENDING=2097152+(322<<20)+56,
 PE_MAIN=2097152+(322<<20)+64,PE_META=2097152+(322<<20)+72,
 PE_NONCE=2097152+(322<<20)+80,PE_COUNT=2097152+(322<<20)+88,
 PE_REQUEST=int.from_bytes(b'HIANLCF1','little'),PE_REPLY=int.from_bytes(b'HIANLCR1','little'))
SOURCE=original.SOURCE
def change(a,b):
 global SOURCE
 assert SOURCE.count(a)==1,(a,SOURCE.count(a))
 SOURCE=SOURCE.replace(a,b)
change('    phase=get(w,PHASE)\n','    phase=get(w,PHASE)\n    if phase>=3100 and phase<=3160:\n        return pe_advance(o,w,phase)\n')
change('def bound_success(o:mutbuf,w:mutbuf) -> u32:','def pe_bound_success(o:mutbuf,w:mutbuf) -> u32:')
change('    if get(w,A_STATE)==5 and get(w,PU_STATE)==4 and get(w,PU_GUARD)==1:\n        return pu_guard_call(w,2895,1)\n    return pu_reply(o,w)\n\ndef pu_discarded',
'''    if get(w,A_STATE)==5 and get(w,PU_STATE)==4 and get(w,PE_STATE)!=0 and get(w,PE_STATE)!=4:
        return jump(w,3150)
    if get(w,A_STATE)==5 and get(w,PU_STATE)==4 and get(w,PU_GUARD)==1:
        return pu_guard_call(w,2895,1)
    return pu_reply(o,w)

def pu_discarded''')
change('    retired=choose(get(w,A_STATE)==5,1,0)&choose(get(w,PU_STATE)==4,1,0)&choose(get(w,PU_GUARD)==0,1,0)',
'    retired=choose(get(w,A_STATE)==5,1,0)&choose(get(w,PU_STATE)==4,1,0)&choose(get(w,PU_GUARD)==0,1,0)&pe_done(w)')
change('''def pu_discarded(o:mutbuf,w:mutbuf) -> u32:
    if pu_dropped(w)==False:
        a_clean_error(w,16,2891)
    if get(w,A_STATE)==5 and get(w,PU_STATE)==4 and get(w,PU_GUARD)==1:
        return pu_guard_call(w,2895,1)
    return pu_reply(o,w)''','''def pu_discarded(o:mutbuf,w:mutbuf) -> u32:
    if pu_dropped(w)==False:
        a_clean_error(w,16,2891)
    return pu_terminal(o,w)''')
SOURCE+=r'''
def pe_done(w:mutbuf) -> u64:
    return choose(get(w,PE_STATE)==0,1,0)|choose(get(w,PE_STATE)==4,1,0)

def pe_call(w:mutbuf,phase:u64,op:u64) -> u32:
    clear(w,A_RQ,128)
    clear(w,A_VR,256)
    put(w,A_RQ,PE_REQUEST)
    put(w,A_RQ+8,op)
    if op==0:
        put(w,A_RQ+16,1)
        put(w,A_RQ+24,get(w,A_ORIGIN_FD))
    if op==3:
        a_within(w,A_RQ+24,PE_CAP,24)
    return a_invoke(w,phase,30,a_at(w,A_RQ),128,a_at(w,PE_OUT),PE_OUT_N,a_at(w,PE_WORK),PE_WORK_N)

def pe_valid(w:mutbuf) -> bool:
    return get(w,RESULT)==0 and get(w,A_VR)==PE_REPLY and get(w,A_VR+88)==1 and get(w,A_VR+80)<=1 and get(w,A_VR+96)<=1 and get(w,A_VR+104)<=1

def bound_success(o:mutbuf,w:mutbuf) -> u32:
    if get(w,PU_BASE)!=PU_MAGIC or get(w,PU_GUARD)!=1 or get(w,PE_STATE)!=0:
        put(w,A_UNKNOWN,1)
        return bound_error(o,w,19,3100)
    put(w,PE_STATE,1)
    put(w,PE_SELF,a_at(w,0))
    put(w,PE_ROOT,get(w,PU_BASE+8))
    put(w,PE_NONCE,get(w,64))
    return pe_call(w,3101,0)

def pe_bind_unknown(o:mutbuf,w:mutbuf,detail:u64) -> u32:
    put(w,A_UNKNOWN,1)
    return bound_error(o,w,19,detail)

def pe_pending(o:mutbuf,w:mutbuf,detail:u64) -> u32:
    put(w,PE_PENDING,1)
    a_clean_error(w,11,detail)
    return pu_reply(o,w)

def pe_advance(o:mutbuf,w:mutbuf,phase:u64) -> u32:
    if phase==3101:
        if pe_valid(w)==False:
            return pe_bind_unknown(o,w,3101)
        if get(w,A_VR+104)==1 and get(w,A_VR+16)==4 and get(w,A_VR+80)==0:
            put(w,PE_STATE,4)
            return bound_error(o,w,choose(get(w,A_VR+8)==0,11,get(w,A_VR+8)),3101)
        if get(w,A_VR+8)!=0 or get(w,A_VR+16)!=2 or get(w,A_VR+80)!=0 or get(w,A_VR+104)!=0:
            return bound_error(o,w,11,3102)
        return pe_call(w,3102,2)
    if phase==3102:
        if get(w,RESULT)!=0 or get(w,A_VR)!=PE_REPLY:
            return pe_bind_unknown(o,w,3103)
        if get(w,A_VR+96)==1:
            if get(w,PE_HELD)!=0 or get(w,A_VR+24)==0 or get(w,A_VR+32)==0 or get(w,A_VR+40)==0:
                return pe_bind_unknown(o,w,3104)
            a_within(w,PE_CAP,A_VR+24,24)
            put(w,PE_HELD,1)
            put(w,PE_MAIN,get(w,A_VR+128))
            put(w,PE_META,get(w,A_VR+136))
            put(w,PE_COUNT,get(w,A_VR+48))
        elif get(w,A_VR+24)!=0 or get(w,A_VR+32)!=0 or get(w,A_VR+40)!=0:
            return pe_bind_unknown(o,w,3105)
        if pe_valid(w)==False:
            return pe_bind_unknown(o,w,3106)
        if get(w,A_VR+8)!=0 or get(w,A_VR+80)!=0 or get(w,PE_HELD)!=1 or get(w,PE_COUNT)!=2 or get(w,PE_MAIN)==0 or get(w,PE_META)==0:
            return bound_error(o,w,11,3107)
        put(w,PE_STATE,2)
        return pe_bound_success(o,w)
    if phase==3150:
        if get(w,PE_HELD)==1:
            return pe_call(w,3151,3)
        return pe_call(w,3152,4)
    if phase==3151:
        if get(w,RESULT)!=0 or get(w,A_VR)!=PE_REPLY or get(w,A_VR+96)>1:
            return a_unknown(w,3151)
        if get(w,A_VR+96)==1:
            clear(w,PE_CAP,24)
            put(w,PE_HELD,0)
            put(w,PE_MAIN,0)
            put(w,PE_META,0)
        if pe_valid(w)==False:
            return a_unknown(w,3151)
        if get(w,PE_HELD)!=0:
            return pe_pending(o,w,3151)
        return pe_call(w,3152,4)
    if phase==3152:
        if pe_valid(w)==False:
            return a_unknown(w,3152)
        if get(w,A_VR+80)!=0:
            return pe_pending(o,w,3152)
        if get(w,A_VR+104)==1 and get(w,A_VR+16)==4:
            put(w,PE_STATE,4)
            put(w,PE_PENDING,0)
            return pu_terminal(o,w)
        if get(w,A_VR+16)!=2:
            return pe_pending(o,w,3153)
        return pe_call(w,3153,1)
    if phase==3153:
        if pe_valid(w)==False:
            return a_unknown(w,3154)
        if get(w,A_VR+80)!=0 or get(w,A_VR+104)!=1 or get(w,A_VR+16)!=4:
            return pe_pending(o,w,3155)
        put(w,PE_STATE,4)
        put(w,PE_PENDING,0)
        return pu_terminal(o,w)
    return 4294967293
'''
def main():
 common.C.update(C)
 return write_module('program_llvm_public_final_owner',SOURCE)
if __name__=='__main__':main()

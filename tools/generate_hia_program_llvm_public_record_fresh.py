"""Fixed original-input verification and LLVM-record capture in one HIA role."""
from tools import generate_hia_program_llvm_public_record as original
from tools.generate_hia_program_llvm_public_record_fresh_common import write_module
SOURCE=original.SOURCE
def replace(old,new):
 global SOURCE
 assert SOURCE.count(old)==1,(old,SOURCE.count(old))
 SOURCE=SOURCE.replace(old,new)
replace('''    phase=get(w,PHASE)
    r=get(w,RESULT)''','''    phase=get(w,PHASE)
    r=get(w,RESULT)
    if phase>=800 and phase<900:
        return fresh(s,o,w,phase)''')
replace('''            store(w,R_RQ+24+i,byte(s,64+i))''','''            store(w,R_RQ+24+i,byte(s,choose(get(w,F_VERSION)==2,120,64)+i))''')
replace('''            store(w,R_RQ+24+i,byte(s,88+i))''','''            store(w,R_RQ+24+i,byte(s,choose(get(w,F_VERSION)==2,144,88)+i))''')
replace('''    if phase==12:
        if r_hold(w,1)==False:
            return r_failure(w)
        put(w,R_STATE,1)
        return r_reply(o,w)''','''    if phase==12:
        if r_hold(w,1)==False:
            return r_failure(w)
        if get(w,F_VERSION)==2:
            r_request(w,R_Q5,91)
            i=0
            while i<24:
                store(w,R_RQ+24+i,byte(s,96+i))
                i=i+1
            return r_value(w,13,get(w,R_BASE)+R_RQ,128)
        put(w,R_STATE,1)
        return r_reply(o,w)
    if phase==13:
        if r_hold(w,2)==False:
            return r_failure(w)
        if get(w,F_MODE)==1:
            r_request(w,R_Q5,91)
            i=0
            while i<24:
                store(w,R_RQ+24+i,byte(s,168+i))
                i=i+1
            return r_value(w,14,get(w,R_BASE)+R_RQ,128)
        return jump(w,800)
    if phase==14:
        if r_hold(w,3)==False:
            return r_failure(w)
        return jump(w,800)''')
replace('''keep=(i==29 and get(w,R_PRIMARY)!=0) or (i<2 and get(w,R_RETIRING)==0)''','''keep=(i==29 and get(w,R_PRIMARY)!=0) or (i<choose(get(w,F_VERSION)==2,4,2) and get(w,R_RETIRING)==0)''')
replace('''    if length(s)==128 and word(s,0)==R_REQUEST:''','''    if get(w,F_VERSION)==2:
        if length(s)==R_INNER and get(w,R_SOURCE)==get(w,R_PARENT) and word(s,64)==get(w,R_PARENT) and word(s,0)==4001:
            if get(w,R_STATE)!=1 or get(w,R_TOKEN_HELD)!=1:
                return 4294967293
            return jump(w,810)
        if length(s)==128 and word(s,0)==F_REQUEST:
            if word(s,8)!=1:
                return 4294967293
            i=16
            while i<128:
                if word(s,i)!=0:
                    return 4294967293
                i=i+8
            put(w,F_FLOW,2)
            return jump(w,880)
    if length(s)==128 and word(s,0)==R_REQUEST:''')
replace('''        if get(w,R_REFS+i*32+24)!=choose(i<2,1,0):''','''        required=i<2 or (get(w,F_VERSION)==2 and (i==2 or (i==3 and get(w,F_MODE)==1)))
        if get(w,R_REFS+i*32+24)!=choose(required,1,0):''')
replace('''    if phase==60:
        held=r_hold(w,29)
        if get(w,R_REFS+29*32+24)==1:
            put(w,R_PRIMARY,1)
        if held==False:
            return r_failure(w)
        put(w,R_STATE,1)
        return r_clean(w)''','''    if phase==60:
        held=r_hold(w,29)
        if get(w,R_REFS+29*32+24)==1:
            put(w,R_PRIMARY,1)
        if held==False:
            return r_failure(w)
        if get(w,F_VERSION)==2 and get(w,F_MODE)==1:
            if get(w,R_REFS+3*32+24)!=1:
                return r_unknown(w)
            r_request(w,R_Q13,62)
            r_argument(w,24,3)
            r_argument(w,48,29)
            return r_value(w,61,get(w,R_BASE)+R_RQ,128)
        put(w,R_STATE,1)
        return r_clean(w)
    if phase==61:
        if r_valid(w,R_V1)==False or get(w,R_VR+128)!=0x3130445642414948 or get(w,R_VR+136)!=1 or get(w,R_VR+144)>1 or get(w,R_VR+152)>1 or get(w,R_VR+160)!=1:
            return r_unknown(w)
        put(w,R_MAP_PENDING,get(w,R_VR+144))
        put(w,R_QUEUE_PENDING,get(w,R_VR+152))
        if get(w,R_VR+8)!=0:
            put(w,R_PRIMARY,0)
            return r_fail(w,get(w,R_VR+8),4001)
        if get(w,R_VR+16)!=1 or get(w,R_VR+48)>1:
            return r_unknown(w)
        if get(w,R_VR+48)==0:
            put(w,R_PRIMARY,0)
            return r_fail(w,2,4000)
        put(w,R_STATE,1)
        return r_clean(w)''')
SOURCE+="\ndef fresh(s:readbuf,o:mutbuf,w:mutbuf,phase:u64) -> u32:\n    if phase==800:\n        put(w,F_FLOW,0)\n        return f_front(w,801,0)\n    if phase==801:\n        if f_front_valid(w)==False:\n            return f_unknown(w,801)\n        if get(w,F_FRONT+1032)!=0 or f_front_live(w)==False:\n            if get(w,F_FRONT+1112)!=1:\n                return f_unknown(w,802)\n            return r_fail(w,11,get(w,F_FRONT+1032))\n        put(w,F_FRONT_BOUND,1)\n        put(w,F_PAYLOAD_ENTRY,get(w,F_FRONT+16384+40))\n        put(w,F_PAYLOAD_CONTEXT,get(w,F_FRONT+16384+48))\n        put(w,R_STATE,1)\n        return r_reply(o,w)\n    if phase==810:\n        if get(w,F_VERSION)!=2 or get(w,F_FRONT_BOUND)!=1 or f_front_live(w)==False:\n            return f_unknown(w,810)\n        if get(w,F_PAYLOAD)!=0 or get(w,F_VFY_ACTIVE)!=0 or get(w,F_XQ_ACTIVE)!=0 or get(w,F_UNKNOWN)!=0:\n            return f_error(w,6,810)\n        if get(w,R_REFS+2*32+24)!=1:\n            return f_unknown(w,811)\n        put(w,F_FLOW,1)\n        put(w,F_ERROR,0)\n        put(w,F_DETAIL,0)\n        put(w,F_PENDING,0)\n        put(w,F_FORMAT,0)\n        put(w,F_INPUT_HASH,0)\n        put(w,F_VFY_ACTIVE,1)\n        f_request(w,F_VERIFY_REQUEST,0)\n        r_argument(w,24,2)\n        return f_verify(w,811)\n    if phase==811:\n        at=F_VERIFY_OUT\n        if get(w,RESULT)!=0 or get(w,at)!=F_VERIFY_REPLY:\n            return f_unknown(w,812)\n        if get(w,at+24)!=0:\n            if get(w,F_PAYLOAD)!=0 or get(w,at+32)==0 or get(w,at+40)==0:\n                return f_unknown(w,813)\n            copy_within(w,at+24,F_PAYLOAD,24)\n            put(w,F_PAYLOAD_N,get(w,at+48))\n        put(w,F_PENDING,get(w,at+96))\n        put(w,F_FORMAT,get(w,at+16))\n        if get(w,at+88)!=1 or get(w,at+80)>1 or get(w,at+96)>1:\n            return f_unknown(w,814)\n        if get(w,at+80)!=0:\n            return f_error(w,11,get(w,at+120))\n        if get(w,at+8)!=0:\n            if get(w,at+16)>=1 and get(w,at+16)<=2 and get(w,F_PAYLOAD)!=0:\n                put(w,F_XQ_ACTIVE,1)\n                f_request(w,F_ERROR_REQUEST,0)\n                put(w,R_RQ+16,get(w,F_FORMAT))\n                copy_within(w,F_PAYLOAD,R_RQ+24,24)\n                return f_verify(w,820)\n            return f_error(w,get(w,at+8),get(w,at+120))\n        if get(w,F_PAYLOAD)==0 or get(w,F_PAYLOAD_N)<64 or get(w,F_FORMAT)!=0:\n            return f_unknown(w,815)\n        return f_payload(w,812,6)\n    if phase==812:\n        if get(w,RESULT)!=0 or get(w,R_VR)!=F_PAYLOAD_REPLY or get(w,R_VR+8)!=0 or get(w,R_VR+40)!=get(w,F_PAYLOAD_N) or get(w,R_VR+64)==0:\n            return f_unknown(w,816)\n        put(w,F_PAYLOAD_PTR,get(w,R_VR+64))\n        return r_copy(w,813,get(w,F_PAYLOAD_PTR),get(w,R_BASE)+R_TEXT,64)\n    if phase==813:\n        if get(w,RESULT)!=0:\n            return f_unknown(w,817)\n        if get(w,R_TEXT)!=F_NORM or get(w,R_TEXT+8)!=0 or get(w,R_TEXT+16)!=0 or get(w,R_TEXT+24)>4 or get(w,R_TEXT+48)!=0 or get(w,R_TEXT+56)!=0:\n            return f_unknown(w,818)\n        on=get(w,R_TEXT+32)\n        cn=get(w,R_TEXT+40)\n        if on==0 or on>8388608 or cn==0 or cn>8388608 or on>get(w,F_PAYLOAD_N)-64 or cn!=get(w,F_PAYLOAD_N)-64-on:\n            return f_unknown(w,819)\n        put(w,F_ORIGINAL_N,on)\n        put(w,F_CORE_N,cn)\n        put(w,F_PROFILE,get(w,R_TEXT+24))\n        put(w,F_ORIGINAL_PTR,get(w,F_PAYLOAD_PTR)+64)\n        put(w,F_CORE_PTR,get(w,F_PAYLOAD_PTR)+64+on)\n        put(w,F_INPUT_HASH,1)\n        return r_copy(w,814,get(w,F_CORE_PTR),get(w,R_PARENT)+4194304,get(w,F_CORE_N))\n    if phase==814:\n        if get(w,RESULT)!=0:\n            return f_unknown(w,824)\n        return r_copy(w,815,get(w,F_ORIGINAL_PTR),get(w,R_PARENT)+20971520,get(w,F_ORIGINAL_N))\n    if phase==815:\n        if get(w,RESULT)!=0:\n            return f_unknown(w,825)\n        return f_reply(o,w)\n    if phase==820:\n        at=F_VERIFY_OUT\n        if get(w,RESULT)!=0 or get(w,at)!=F_ERROR_REPLY:\n            return f_unknown(w,820)\n        if get(w,at+96)==1:\n            if get(w,at+24)==0 or get(w,at+32)==0 or get(w,at+40)==0 or get(w,R_REFS+30*32+24)!=0:\n                return f_unknown(w,821)\n            copy_within(w,at+24,R_REFS+30*32,24)\n            put(w,R_REFS+30*32+24,1)\n            put(w,F_XDELIVER,1)\n        elif get(w,at+96)!=0 or get(w,at+24)!=0 or get(w,at+32)!=0 or get(w,at+40)!=0:\n            return f_unknown(w,822)\n        put(w,F_PENDING,get(w,F_PENDING)|get(w,at+80))\n        if get(w,at+88)!=1 or get(w,at+80)>1 or get(w,at+104)>1:\n            return f_unknown(w,823)\n        if get(w,at+16)!=2 or get(w,F_XDELIVER)!=1:\n            return f_error(w,choose(get(w,at+8)==0,11,get(w,at+8)),get(w,at+112))\n        put(w,F_ERROR,1)\n        put(w,F_DETAIL,get(w,at+112))\n        if get(w,at+104)!=0:\n            put(w,F_PENDING,1)\n        return f_reply(o,w)\n    if phase==849:\n        return f_reply(o,w)\n    if phase>=880:\n        return fresh_cleanup(o,w,phase)\n    return 4294967293\n\ndef fresh_cleanup(o:mutbuf,w:mutbuf,phase:u64) -> u32:\n    if phase==880:\n        if get(w,F_UNKNOWN)!=0 or get(w,R_UNKNOWN)!=0:\n            return f_unknown(w,880)\n        if get(w,F_PAYLOAD)!=0:\n            return f_payload(w,881,3)\n        return jump(w,882)\n    if phase==881:\n        if get(w,RESULT)!=0 or get(w,R_VR)!=F_PAYLOAD_REPLY or get(w,R_VR+8)!=0:\n            return f_unknown(w,881)\n        clear(w,F_PAYLOAD,24)\n        put(w,F_PAYLOAD_N,0)\n        put(w,F_PAYLOAD_PTR,0)\n        put(w,F_CORE_PTR,0)\n        put(w,F_CORE_N,0)\n        put(w,F_ORIGINAL_PTR,0)\n        put(w,F_ORIGINAL_N,0)\n        return jump(w,882)\n    if phase==882:\n        if get(w,F_XQ_ACTIVE)!=0:\n            f_request(w,F_ERROR_REQUEST,1)\n            return f_verify(w,883)\n        return jump(w,884)\n    if phase==883:\n        at=F_VERIFY_OUT\n        if get(w,RESULT)!=0 or get(w,at)!=F_ERROR_REPLY or get(w,at+88)!=1 or get(w,at+96)!=0 or get(w,at+24)!=0 or get(w,at+104)>1:\n            return f_unknown(w,883)\n        put(w,F_PENDING,get(w,at+80))\n        if get(w,at+8)!=0 or get(w,at+104)!=0:\n            return f_stop(w,883)\n        put(w,F_XQ_ACTIVE,0)\n        return jump(w,884)\n    if phase==884:\n        if get(w,F_VFY_ACTIVE)!=0:\n            f_request(w,F_VERIFY_REQUEST,1)\n            return f_verify(w,885)\n        return jump(w,886)\n    if phase==885:\n        at=F_VERIFY_OUT\n        if get(w,RESULT)!=0 or get(w,at)!=F_VERIFY_REPLY or get(w,at+88)!=1 or get(w,at+24)!=0 or get(w,at+80)>1 or get(w,at+96)>1:\n            return f_unknown(w,885)\n        put(w,F_PENDING,get(w,at+96))\n        if get(w,at+8)!=0 or get(w,at+80)!=0:\n            return f_stop(w,885)\n        put(w,F_VFY_ACTIVE,0)\n        return jump(w,886)\n    if phase==886:\n        if get(w,F_FLOW)!=3:\n            put(w,F_ERROR,0)\n            put(w,F_DETAIL,0)\n            put(w,R_CLEAN_ERROR,0)\n            return f_reply(o,w)\n        if get(w,F_FRONT_STARTED)!=0 and get(w,F_FRONT_RETIRED)==0:\n            return f_front(w,887,1)\n        put(w,F_CLEANED,1)\n        return r_clean(w)\n    if phase==887:\n        if f_front_valid(w)==False:\n            return f_unknown(w,887)\n        if get(w,F_FRONT+1120)!=1 or get(w,F_FRONT+1128)!=1 or get(w,F_FRONT+1104)!=0:\n            return f_stop(w,887)\n        if get(w,F_FRONT+128)!=3:\n            return f_unknown(w,888)\n        put(w,F_FRONT_RETIRED,1)\n        put(w,F_FRONT_BOUND,0)\n        put(w,F_CLEANED,1)\n        return r_clean(w)\n    return 4294967293\n"
def main():return write_module('program_llvm_public_record_fresh',SOURCE+'\n'+original.strings())
if __name__=='__main__':main()

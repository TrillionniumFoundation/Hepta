"""Public parameter coercion borrows its actual bytes without reentering the producer."""
from tools import generate_hia_clang_value_transport_error as original
from tools.generate_hia_program_llvm_public_owner_common import write_module
SOURCE=original.SOURCE
def change(old,new):
 global SOURCE
 assert SOURCE.count(old)==1,old
 SOURCE=SOURCE.replace(old,new)
change('''    if phase==508:
        return a_newmap(o,w,505,128+get(w,A_RAW_N))''','''    if phase==508:
        if get(w,PU_HOOK)==1 and get(w,PU_HOOK_OP)==2 and get(w,PU_OUTPUT_STAGE)==0:
            return jump(w,2400)
        return a_newmap(o,w,505,128+get(w,A_RAW_N))''')
change('''def frame_begin(o:mutbuf,w:mutbuf) -> u32:
    total=256+get(w,A_CORE_N)+get(w,A_ABI_N)''','''def frame_begin(o:mutbuf,w:mutbuf) -> u32:
    if get(w,PU_HOOK)==1:
        return jump(w,2860)
    total=256+get(w,A_CORE_N)+get(w,A_ABI_N)''')

change('''    if phase==513:
        if r!=0 or get(w,A_INNER_OUT)!=A_RAW_REPLY:''','''    if phase==513:
        if get(w,PU_STATE)!=0:
            if get(w,pu_ref(w,30)+24)==1:
                if get(w,A_REFS+15*32+24)!=0:
                    return a_unknown(w,2875)
                a_within(w,A_REFS+15*32,pu_ref(w,30),32)
                clear(w,pu_ref(w,30),32)
                put(w,E_STARTED,1)
            if get(w,PU_BASE+224)==12:
                return pu_reject(w,12)
        if r!=0 or get(w,A_INNER_OUT)!=A_RAW_REPLY:''')
change('''        return jump(w,700)
    return 4294967293

def a_buffer''','''        if get(w,PU_STATE)!=0 and get(w,PU_MODE)==1:
            return jump(w,2870)
        return jump(w,700)
    return 4294967293

def a_buffer''')

if __name__=='__main__':write_module('program_llvm_public_transport',SOURCE)

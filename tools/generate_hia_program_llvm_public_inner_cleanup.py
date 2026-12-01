"""Actual unfinished destination-growth mappings remain in native cleanup custody."""
from tools import generate_hia_clang_origin_log_cleanup as original
from tools.generate_hia_program_llvm_public_prepare_common import write_module
SOURCE=original.SOURCE
old='    phase=get(w,PHASE)'
assert SOURCE.count(old)==1
SOURCE=SOURCE.replace(old,'''    phase=get(w,PHASE)
    if phase==4600:
        if get(w,RESULT)!=0:
            return cleanup_failed(o,w,errno(get(w,RESULT)))
        clear(w,U_NEW_STRINGS,16)
        return jump(w,get(w,U_RETIRE_RETURN))
    if get(w,U_BASE)==U_MAGIC and get(w,U_NEW_STRINGS)!=0 and get(w,P_UNKNOWN)==0:
        put(w,U_RETIRE_RETURN,phase)
        return call(o,w,4600,11,get(w,U_NEW_STRINGS),get(w,U_NEW_CAP),0,0,0,0,0)''')
old='    children=get(w,P_WHICH_ACTIVE)|get(w,P_PATH_ACTIVE)|get(w,P_FILE_ACTIVE)|get(w,P_CAPTURE_ACTIVE)|get(w,P_ID_ACTIVE)|get(w,P_RMT_ACTIVE)'
assert SOURCE.count(old)==1
SOURCE=SOURCE.replace(old,'''    if get(w,U_BASE)==U_MAGIC and get(w,U_NEW_STRINGS)!=0:
        maps=maps+1
'''+old)
if __name__=='__main__':write_module('program_llvm_public_inner_cleanup',SOURCE)

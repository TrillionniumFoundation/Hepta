"""Actual publication attempts preserve Python path encoding error order."""
from tools import generate_hia_clang_compile_publish as original
from tools.generate_hia_program_llvm_public_prepare_common import write_module
SOURCE=original.SOURCE
def _public_fs_replace(old,new):
 global SOURCE
 assert SOURCE.count(old)==1,old
 SOURCE=SOURCE.replace(old,new)
_public_fs_replace('    r=get(w,RESULT)\n    if phase==500:','    r=get(w,RESULT)\n    if phase==4700:\n        return public_invalid_publication(w)\n    if phase==500:')
_public_fs_replace('        p_saved_copy(w,P_FILE_RESULT+64,P_STAGE_ID,64)\n        return call(o,w,512,','        p_saved_copy(w,P_FILE_RESULT+64,P_STAGE_ID,64)\n        if u_live(w) and get(w,U_INVALID_FS)!=0:\n            return call(o,w,514,4,get(w,P_STRINGS)+get(w,P_PARENT_OFF),P_STAT,0,0,0,0,12)\n        return call(o,w,512,')
_public_fs_replace('        return call(o,w,515,86,','        if u_live(w) and get(w,U_INVALID_FS)!=0:\n            return u_hook(w,4700,3)\n        return call(o,w,515,86,')
SOURCE+='\ndef public_invalid_publication(w:mutbuf) -> u32:\n    if u_hook_valid(w)==False:\n        return u_bad(w,4700)\n    if get(w,P_SUBOUT+80)!=0:\n        put(w,U_PENDING,1)\n    if get(w,P_SUBOUT+8)==0:\n        return u_bad(w,4701)\n    return p_fail(w,E_PUBLICATION,get(w,P_SUBOUT+16))\n'
if __name__=='__main__':write_module('program_llvm_public_publish',SOURCE)

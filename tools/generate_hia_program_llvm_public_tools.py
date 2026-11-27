"""Actual public compiler and destination coercion retain original observable ordering."""
from tools import generate_hia_clang_compile_tools as original
from tools.generate_hia_program_llvm_public_prepare_common import write_module
SOURCE=original.SOURCE
def change(old,new):
 global SOURCE
 assert SOURCE.count(old)==1,old
 SOURCE=SOURCE.replace(old,new)
change('''    r=get(w,RESULT)
    if phase==200:''','''    r=get(w,RESULT)
    if phase==4500:
        return public_tool(w,phase)
    if phase>=4501 and phase<=4505:
        return public_destination(o,w,phase)
    if phase==4507:
        return p_frame(o,w,32+get(w,P_TOOL_N),203)
    if phase==200:''')
change('''        put(w,P_HOST,0)
        return p_frame(o,w,32+get(w,P_TOOL_N),203)''','''        put(w,P_HOST,0)
        if u_live(w):
            return u_hook(w,4500,1)
        return p_frame(o,w,32+get(w,P_TOOL_N),203)''')
change('''        return p_buffer(w,249,3,get(w,P_SOURCE)+get(w,P_PATH_AT),get(w,P_PATH_N),get(w,P_STRINGS),get(w,P_STRINGS_CAP))
    if phase==249:''','''        if u_live(w):
            return u_hook(w,4501,2)
        return p_buffer(w,249,3,get(w,P_SOURCE)+get(w,P_PATH_AT),get(w,P_PATH_N),get(w,P_STRINGS),get(w,P_STRINGS_CAP))
    if phase==249:''')
SOURCE+="\ndef public_tool(w:mutbuf,phase:u64) -> u32:\n    if phase==4500:\n        if u_hook_valid(w)==False:\n            return u_bad(w,4500)\n        if get(w,P_SUBOUT+80)!=0:\n            put(w,U_PENDING,1)\n        if get(w,P_SUBOUT+8)!=0:\n            return p_fail(w,E_TOOL,get(w,P_SUBOUT+16))\n        n=get(w,P_SUBOUT+32)\n        if get(w,P_SUBOUT+24)==0 or n>9223372036854771712-32:\n            return u_bad(w,4501)\n        put(w,P_SOURCE,get(w,P_SUBOUT+24))\n        put(w,P_SOURCE_N,n)\n        put(w,P_TOOL_AT,0)\n        put(w,P_TOOL_N,n)\n        return jump(w,4507)\n    return 4294967293\n\ndef public_destination(o:mutbuf,w:mutbuf,phase:u64) -> u32:\n    if phase==4501:\n        if u_hook_valid(w)==False:\n            return u_bad(w,4510)\n        if get(w,P_SUBOUT+80)!=0:\n            put(w,U_PENDING,1)\n        if get(w,P_SUBOUT+8)!=0:\n            return p_fail(w,E_DESTINATION,get(w,P_SUBOUT+16))\n        n=get(w,P_SUBOUT+32)\n        if get(w,P_SUBOUT+24)==0 or n==0:\n            return u_bad(w,4511)\n        put(w,U_OUTPUT_PTR,get(w,P_SUBOUT+24))\n        put(w,U_OUTPUT_N,n)\n        cn=get(w,P_COMPILER_N)\n        if n>(9223372036854771712-65792)//5 or cn>9223372036854771712-65792-5*n:\n            return p_fail(w,E_MEMORY,12)\n        off=5*(n+8)+96\n        inv=(off+cn+8)&18446744073709551608\n        need=(inv+65536+4095)&18446744073709547520\n        put(w,U_NEW_COMPILER,off)\n        put(w,U_NEW_INV,inv)\n        put(w,U_NEW_CAP,need)\n        return call(o,w,4502,9,0,need,3,34,NONE,0,0)\n    if phase==4502:\n        if failed(get(w,RESULT)):\n            put(w,U_NEW_CAP,0)\n            return p_fail(w,E_MEMORY,errno(get(w,RESULT)))\n        if get(w,U_NEW_STRINGS)!=0 or get(w,P_STRINGS)==0:\n            return u_bad(w,4512)\n        put(w,U_NEW_STRINGS,get(w,RESULT))\n        return p_copy(w,4503,get(w,P_STRINGS)+get(w,P_COMPILER_OFF),get(w,U_NEW_STRINGS)+get(w,U_NEW_COMPILER),get(w,P_COMPILER_N)+1)\n    if phase==4503:\n        if get(w,RESULT)!=0:\n            return u_bad(w,4513)\n        return p_copy(w,4504,get(w,P_STRINGS)+get(w,P_INV_OFF),get(w,U_NEW_STRINGS)+get(w,U_NEW_INV),65536)\n    if phase==4504:\n        if get(w,RESULT)!=0:\n            return u_bad(w,4514)\n        return call(o,w,4505,11,get(w,P_STRINGS),get(w,P_STRINGS_CAP),0,0,0,0,0)\n    if phase==4505:\n        if get(w,RESULT)!=0:\n            return p_fail(w,E_MEMORY,errno(get(w,RESULT)))\n        put(w,P_STRINGS,get(w,U_NEW_STRINGS))\n        put(w,P_STRINGS_CAP,get(w,U_NEW_CAP))\n        put(w,P_COMPILER_OFF,get(w,U_NEW_COMPILER))\n        put(w,P_INV_OFF,get(w,U_NEW_INV))\n        clear(w,U_NEW_STRINGS,16)\n        put(w,P_SOURCE,get(w,U_OUTPUT_PTR))\n        put(w,P_SOURCE_N,get(w,U_OUTPUT_N))\n        put(w,P_PATH_AT,0)\n        put(w,P_PATH_N,get(w,U_OUTPUT_N))\n        return p_buffer(w,249,3,get(w,U_OUTPUT_PTR),get(w,U_OUTPUT_N),get(w,P_STRINGS),get(w,P_STRINGS_CAP))\n    return 4294967293\n"
def _public_fs_replace(old,new):
 global SOURCE
 assert SOURCE.count(old)==1,old
 SOURCE=SOURCE.replace(old,new)
_public_fs_replace('        return p_buffer(w,249,3,get(w,U_OUTPUT_PTR),get(w,U_OUTPUT_N),get(w,P_STRINGS),get(w,P_STRINGS_CAP))','        return p_buffer(w,249,choose(get(w,U_INVALID_FS)!=0,13,3),get(w,U_OUTPUT_PTR),get(w,U_OUTPUT_N),get(w,P_STRINGS),get(w,P_STRINGS_CAP))')
_public_fs_replace('    if phase==249:\n        if r!=0:\n            return p_fail(w,E_DESTINATION,22)\n        return call','    if phase==249:\n        if r!=0:\n            return p_fail(w,E_DESTINATION,22)\n        if u_live(w) and get(w,U_INVALID_FS)!=0:\n            return call(o,w,252,4,get(w,P_STRINGS)+get(w,P_PARENT_OFF),P_STAT,0,0,0,0,12)\n        return call')

if __name__=='__main__':write_module('program_llvm_public_tools',SOURCE)

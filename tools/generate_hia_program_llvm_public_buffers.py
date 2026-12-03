"""Public parent-only filesystem view after actual destination encoding rejection."""
from tools import generate_hia_clang_origin_buffers as original
from tools.generate_hia_program_llvm_public_prepare_common import write_module
SOURCE=original.SOURCE
def _public_fs_replace(old,new):
 global SOURCE
 assert SOURCE.count(old)==1,old
 SOURCE=SOURCE.replace(old,new)
_public_fs_replace('    op=get(w,P_BUF_OP)\n    if op==0:','    op=get(w,P_BUF_OP)\n    if op==13:\n        return public_parent_only(s,o,w)\n    if op==0:')
SOURCE+='\ndef public_parent_only(s:readbuf,o:mutbuf,w:mutbuf) -> u32:\n    n=length(s)\n    if u_live(w)==False or (get(w,U_INVALID_FS)!=2 and get(w,U_INVALID_FS)!=22) or n==0 or byte(s,0)!=47 or n>9223372036854771712//4 or length(o)<4*(n+8)+96:\n        return 4294967293\n    i=0\n    while i<n:\n        if byte(s,i)==0:\n            return 4294967293\n        store(o,i,byte(s,i))\n        i=i+1\n    store(o,n,0)\n    put(w,P_DEST_OFF,0)\n    put(w,P_DEST_N,0)\n    put(w,P_PARENT_OFF,0)\n    put(w,P_PARENT_N,n)\n    put(w,P_DIR_OFF,n+8)\n    put(w,P_SOURCE_OFF,2*(n+8)+32)\n    put(w,P_ART_OFF,3*(n+8)+64)\n    return 0\n'
if __name__=='__main__':write_module('program_llvm_public_buffers',SOURCE)
